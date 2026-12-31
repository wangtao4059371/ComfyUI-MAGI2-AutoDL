"""MAGI-2 deployment and model management. Planning uses the standard library only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

def tr(zh, en):
    return en if os.environ.get("MAGI_LANG", "zh").lower().startswith("en") else zh


BASE = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
STACK = Path(os.environ.get("MAGI_ROOT", BASE / ".magi-win" if WINDOWS else "/root/magi-video-runtime")).expanduser().absolute()
DATA = Path(os.environ.get("MAGI_DATA", BASE / "magi-data" if WINDOWS else "/root/autodl-tmp/magi-video")).expanduser().absolute()
SUPPORTED_CC = ((8, 6), (8, 9), (12, 0))
COMFY = STACK / "ComfyUI"
NODE = COMFY / "custom_nodes" / "ComfyUI-MAGI2-Mamad"
FILES = json.loads((BASE / "models.json").read_text(encoding="utf8"))
PACKS = {"split": ("1bit", "2bit", "trunk"), "mix": ("mix",), "qtip": ("qtip",), "full": ("ours",)}
COMMON = ("text", "vae", "sound")
GIB = 1 << 30


def keys(pack):
    return PACKS[pack] + COMMON


def dest(item, data):
    return data / "weights" / item["folder"] / item["name"]


def atomic_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf8", delete=False) as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(f.name, path)


def locate(item, data, overrides):
    name = item["name"]
    if name in overrides:
        p = Path(overrides[name])
        if not p.is_absolute():
            raise ValueError(tr("映射必须是绝对路径：", "Use an absolute path for ") + name)
        candidates = [p]
    else:
        candidates = [dest(item, data), data / "weights" / name]
        if not WINDOWS and item.get("public"):
            candidates.append(Path(item["public"]))
    wrong = []
    for path in candidates:
        if path.is_file() and os.access(path, os.R_OK):
            if path.stat().st_size == item["size"]:
                return path.absolute()
            wrong.append(str(path))
    if wrong:
        raise ValueError(tr("文件大小不符，请核对版本，程序不会覆盖：", "Incorrect file size. Check the revision. Leaving these files in place: ") + ", ".join(wrong))
    if name in overrides:
        raise ValueError(tr("指定文件不可读：", "Cannot read the configured file for ") + name)
    return None


def plan(pack="auto", data=DATA):
    config = data / "paths.json"
    mapping = json.loads(config.read_text("utf-8-sig")) if config.is_file() else {}
    if (not isinstance(mapping, dict) or not set(mapping) <= {v["name"] for v in FILES.values()}
            or not all(isinstance(path, str) for path in mapping.values())):
        raise ValueError(tr("paths.json 应为文件名到绝对路径的映射，文件名须见 models.json", "Use file names from models.json and absolute paths in paths.json."))
    def make(p):
        return {k: locate(FILES[k], data, mapping) for k in keys(p)}
    if pack != "auto":
        return pack, make(pack)
    # Only auto-select an entire working set. Never download to fill an auto selection.
    problems = []
    for p in PACKS:
        try:
            paths = make(p)
            if all(paths.values()):
                return p, paths
        except ValueError as e:
            problems.append(str(e))
    if problems:
        raise ValueError(problems[0])
    pack = "split" if any(locate(FILES[k], data, mapping) for k in PACKS["split"]) else "mix"
    return pack, make(pack)


def report(pack, paths):
    print(tr("权重方案", "Weight pack"), pack)
    absent = tr("缺少", "Missing")
    for key, src in paths.items():
        item = FILES[key]
        print(f"{item['size']/1e9:7.2f} GB  {item['name']}  {src or absent}")
    missing = sum(FILES[k]["size"] for k, src in paths.items() if not src)
    total = sum(FILES[k]["size"] for k in paths) / 1e9
    print(tr(f"合计 {total:.2f} GB，缺少 {missing/1e9:.2f} GB",
             f"Total {total:.2f} GB, missing {missing/1e9:.2f} GB"))
    return missing


def signature(path, item):
    st = path.stat()
    return [str(path.resolve()), st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, item["sha256"]]


def check_hash(path, item, cache, force=False):
    marker = signature(path, item)
    if not force and cache.get(item["name"]) == marker:
        return
    print(tr("校验 SHA-256", "Checking SHA-256"), item["name"], flush=True)
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 << 20), b""):
            digest.update(chunk)
    if signature(path, item) != marker or digest.hexdigest() != item["sha256"]:
        raise ValueError(tr("SHA-256 不匹配，未加载：", "SHA-256 mismatch. Skipping ") + item["name"] + tr("。请换用对应版本。", ". Use the pinned version."))
    cache[item["name"]] = marker


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_symlink():
        if dst.resolve() == src.resolve():
            return
        dst.unlink()
    elif dst.exists():
        if src.is_file() and dst.samefile(src):
            return
        raise ValueError(tr(f"保留已有文件，无法建立链接：{dst}",
                      f"Leaving the existing file in place. Cannot link {dst}"))
    if WINDOWS:
        # NTFS hard links need no elevated privileges and allocate no second copy.
        try:
            os.link(src.resolve(strict=True), dst)
            return
        except OSError:
            try:
                dst.symlink_to(src.absolute())
                return
            except OSError as exc:
                raise ValueError(tr(
                    f"无法链接 {src.name}。请让模型和 MAGI_DATA 位于同一个 NTFS 卷。不会自动复制权重。",
                    f"Cannot link {src.name}. Keep the weights and MAGI_DATA on one NTFS volume. No copy was made."
                )) from exc
    dst.symlink_to(src.absolute())


def prepare(pack, paths, data=DATA, download=False, force=False):
    if not all(paths.values()) and not download:
        raise ValueError(tr("模型不完整。请检查公共挂载、paths.json 或按 README 手动下载。", "Missing weights. Check mounts and paths.json or follow the manual download instructions."))
    data.mkdir(parents=True, exist_ok=True)
    needed = sum(FILES[k]["size"] for k, src in paths.items() if src is None)
    disk = shutil.disk_usage(data).free
    if disk < needed + 3 * GIB:
        raise ValueError(tr(f"数据盘空间不足，至少再留 {(needed+3*GIB-disk)/GIB:.1f} GiB。请扩容或使用挂载。",
                      f"Insufficient space. Free at least {(needed+3*GIB-disk)/GIB:.1f} GiB or mount weights instead."))
    state = data / ".verified.json"
    cache = json.loads(state.read_text("utf8")) if state.is_file() else {}
    for key, src in paths.items():
        item = FILES[key]
        if src is None:
            from huggingface_hub import hf_hub_download
            target = dest(item, data)
            if target.is_symlink() or target.exists():
                raise ValueError(tr("请检查目标位置，拒绝覆盖 ", "Destination exists. Leaving it in place: ") + str(target))
            target.parent.mkdir(parents=True, exist_ok=True)
            temp = Path(hf_hub_download(repo_id=item["repo"], filename=item["file"],
                                        revision=item["revision"], local_dir=data / "staging" / key))
            check_hash(temp, item, {}, force=True)
            temp.replace(target)
            src = paths[key] = target
            # Save verification for the renamed file using its new identity.
            cache[item["name"]] = signature(src, item)
        else:
            check_hash(src, item, cache, force)
        atomic_json(state, cache)
    # Each pack has its own ComfyUI search root. 'auto' in the loader sees only this pack.
    root = data / "active" / pack / "models"
    for key, src in paths.items():
        item = FILES[key]
        link(src, root / item["folder"] / item["name"])
    return root


def device():
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError(tr("当前 PyTorch 无法访问 CUDA。请检查 NVIDIA 显卡和驱动。", "PyTorch cannot access CUDA. Check your NVIDIA GPU and driver."))
    props = torch.cuda.get_device_properties(0)
    cc = torch.cuda.get_device_capability(0)
    if cc not in SUPPORTED_CC:
        raise RuntimeError(tr(f"当前显卡 {props.name} sm_{cc[0]}{cc[1]} 未列入此版 Mamad 部署支持范围。",
                      f"This build does not support {props.name} sm_{cc[0]}{cc[1]}."))
    free, total = torch.cuda.mem_get_info(0)
    import psutil
    ram = psutil.virtual_memory().available
    for root, limit, current in [("/sys/fs/cgroup", "memory.max", "memory.current"),
                                 ("/sys/fs/cgroup/memory", "memory.limit_in_bytes", "memory.usage_in_bytes")]:
        try:
            ram = min(ram, max(0, int((Path(root)/limit).read_text()) - int((Path(root)/current).read_text())))
        except (ValueError, OSError):
            pass
    if total < 11 * GIB or ram < 14 * GIB:
        raise RuntimeError(tr("本项目建议至少 12GB 显存、16GB 可用内存，优先 24GB 显存和 64GB 内存。", "Start with a 12 GB card and 16 GB of available RAM. A 24 GB card and 64 GB of RAM are preferable."))
    return dict(name=props.name, vram=round(total/GIB, 1), free=round(free/GIB, 1),
                ram=round(ram/GIB, 1), torch=str(torch.__version__), cuda=torch.version.cuda)


def doctor(pack, paths):
    from pipeline import validate
    gpu = device()
    print(tr("设备", "Device"), gpu)
    if not (NODE / "__init__.py").is_file():
        installer = "Start-Windows.bat" if WINDOWS else "bash install.sh"
        raise ValueError(tr(f"缺少视频节点，请先执行 {installer}", f"Missing video nodes. Run {installer} first."))
    validate(NODE)
    print(tr("三个视频工作流结构检查通过", "All three video graphs passed structural validation."))
    if not all(paths.values()):
        raise ValueError(tr("当前方案还有缺少的模型", "The selected pack is incomplete."))
    for k, path in paths.items():
        if not (DATA / "active" / pack / "models" / FILES[k]["folder"] / FILES[k]["name"]).is_file():
            print(tr("尚未建立运行链接，首次启动会校验和准备。", "The first launch will check the files and create model links."))
            break


def main():
    parser = argparse.ArgumentParser(description=tr("ComfyUI + MAGI-2 视频部署检查", "ComfyUI + MAGI-2 video deployment"))
    parser.add_argument("command", choices=("plan", "prepare", "doctor", "start"))
    parser.add_argument("--pack", choices=("auto", *PACKS), default=os.getenv("MAGI_PACK", "auto"))
    parser.add_argument("--download", action="store_true", help=tr("仅限 prepare，按清单下载缺少的文件", "Only with prepare. Download missing files from the pinned catalog."))
    parser.add_argument("--verify", action="store_true", help=tr("忽略本地校验记录，重新计算哈希", "Recheck hashes, ignoring cached results."))
    parser.add_argument("--web", action="store_true", help=tr("启动受密码保护的 6006 面板，默认仅本机", "Start a network-facing, password-protected panel on port 6006. Default is loopback."))
    opt = parser.parse_args()
    if opt.download and (opt.command != "prepare" or opt.pack == "auto"):
        parser.error(tr("下载时请明确指定 prepare --pack mix|qtip|split|full --download", "Choose a pack explicitly with prepare --pack mix|qtip|split|full --download"))
    if opt.web and WINDOWS:
        parser.error(tr("Windows 版只支持本机访问，请去掉 --web", "Windows is local only. Remove --web."))
    if opt.web and opt.command != "start":
        parser.error(tr("--web 仅用于 start", "Use --web with start."))
    if opt.pack not in ("auto", *PACKS):
        parser.error(tr("MAGI_PACK 值不正确", "Invalid MAGI_PACK value"))
    pack, paths = plan(opt.pack)
    report(pack, paths)
    if opt.command == "plan":
        return
    if opt.command == "doctor":
        return doctor(pack, paths)
    if opt.command == "start":
        gpu = device()
        print(tr("设备", "Device"), gpu)
    root = prepare(pack, paths, download=opt.download, force=opt.verify)
    if opt.command == "start":
        from studio import run
        run(root, pack, gpu, opt.web)
    else:
        print(tr("已准备", "Prepared"), root)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        raise SystemExit(tr(f"部署检查未通过：{exc}",
                      f"Deployment check failed: {exc}")) from None
