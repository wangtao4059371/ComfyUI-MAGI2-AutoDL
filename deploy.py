"""MAGI-2 deployment and model management. Planning uses the standard library only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

BASE = Path(__file__).resolve().parent
STACK = Path(os.environ.get("MAGI_ROOT", "/root/magi-video-runtime")).expanduser().absolute()
DATA = Path(os.environ.get("MAGI_DATA", "/root/autodl-tmp/magi-video")).expanduser().absolute()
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
            raise ValueError("映射必须是绝对路径：" + name)
        candidates = [p]
    else:
        candidates = [dest(item, data), data / "weights" / name]
        if item.get("public"):
            candidates.append(Path(item["public"]))
    wrong = []
    for path in candidates:
        if path.is_file() and os.access(path, os.R_OK):
            if path.stat().st_size == item["size"]:
                return path.absolute()
            wrong.append(str(path))
    if wrong:
        raise ValueError("文件大小不符，请核对版本，程序不会覆盖：" + ", ".join(wrong))
    if name in overrides:
        raise ValueError("指定文件不可读：" + name)
    return None


def plan(pack="auto", data=DATA):
    config = data / "paths.json"
    mapping = json.loads(config.read_text("utf8")) if config.is_file() else {}
    if not isinstance(mapping, dict) or not set(mapping) <= {v["name"] for v in FILES.values()}:
        raise ValueError("paths.json 应为文件名到绝对路径的映射，文件名须见 models.json")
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
    print("权重方案", pack)
    for key, src in paths.items():
        item = FILES[key]
        print(f"{item['size']/1e9:7.2f} GB  {item['name']}  {src or '缺少'}")
    missing = sum(FILES[k]["size"] for k, src in paths.items() if not src)
    print(f"合计 {sum(FILES[k]['size'] for k in paths)/1e9:.2f} GB，缺少 {missing/1e9:.2f} GB")
    return missing


def check_hash(path, item, cache, force=False):
    st = path.stat()
    marker = [str(path.resolve()), st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, item["sha256"]]
    if not force and cache.get(item["name"]) == marker:
        return
    print("校验 SHA-256", item["name"], flush=True)
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 << 20), b""):
            digest.update(chunk)
    if digest.hexdigest() != item["sha256"]:
        raise ValueError("SHA-256 不匹配，未加载：" + item["name"] + "。请换用对应版本。")
    cache[item["name"]] = marker


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_symlink():
        if dst.resolve() == src.resolve():
            return
        dst.unlink()
    elif dst.exists():
        raise ValueError(f"保留已有文件，无法建立链接：{dst}")
    dst.symlink_to(src.absolute())


def prepare(pack, paths, data=DATA, download=False, force=False):
    if not all(paths.values()) and not download:
        raise ValueError("模型不完整。请检查公共挂载、paths.json 或按 README 手动下载。")
    data.mkdir(parents=True, exist_ok=True)
    needed = sum(FILES[k]["size"] for k, src in paths.items() if src is None)
    disk = shutil.disk_usage(data).free
    if disk < needed + 3 * GIB:
        raise ValueError(f"数据盘空间不足，至少再留 {(needed+3*GIB-disk)/GIB:.1f} GiB。请扩容或使用挂载。")
    state = data / ".verified.json"
    cache = json.loads(state.read_text("utf8")) if state.is_file() else {}
    for key, src in paths.items():
        item = FILES[key]
        if src is None:
            from huggingface_hub import hf_hub_download
            target = dest(item, data)
            if target.is_symlink() or target.exists():
                raise ValueError("请检查目标位置，拒绝覆盖 " + str(target))
            target.parent.mkdir(parents=True, exist_ok=True)
            temp = Path(hf_hub_download(repo_id=item["repo"], filename=item["file"],
                                        revision=item["revision"], local_dir=data / "staging" / key))
            check_hash(temp, item, {}, force=True)
            temp.replace(target)
            src = paths[key] = target
            # Save verification for the renamed file using its new identity.
            st = src.stat()
            cache[item["name"]] = [str(src.resolve()), st.st_dev, st.st_ino, st.st_size,
                                    st.st_mtime_ns, st.st_ctime_ns, item["sha256"]]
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
        raise RuntimeError("当前 PyTorch 无法访问 CUDA。请使用带卡的 NVIDIA 实例。")
    props = torch.cuda.get_device_properties(0)
    cc = torch.cuda.get_device_capability(0)
    if cc not in ((8, 6), (8, 9), (12, 0)):
        raise RuntimeError(f"当前显卡 {props.name} sm_{cc[0]}{cc[1]} 未列入此版 Mamad 部署支持范围。")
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
        raise RuntimeError("本项目建议至少 12GB 显存、16GB 可用内存，优先 24GB 显存和 64GB 内存。")
    return dict(name=props.name, vram=round(total/GIB, 1), free=round(free/GIB, 1),
                ram=round(ram/GIB, 1), torch=str(torch.__version__), cuda=torch.version.cuda)


def doctor(pack, paths):
    from pipeline import validate
    gpu = device()
    print("设备", gpu)
    if not (NODE / "__init__.py").is_file():
        raise ValueError("缺少视频节点，请先执行 bash install.sh")
    validate(NODE)
    print("三个视频工作流结构检查通过")
    if not all(paths.values()):
        raise ValueError("当前方案还有缺少的模型")
    for k, path in paths.items():
        if not (DATA / "active" / pack / "models" / FILES[k]["folder"] / FILES[k]["name"]).is_file():
            print("尚未建立运行链接，首次启动会校验和准备。")
            break


def main():
    parser = argparse.ArgumentParser(description="ComfyUI + MAGI-2 视频部署检查")
    parser.add_argument("command", choices=("plan", "prepare", "doctor", "start"))
    parser.add_argument("--pack", choices=("auto", *PACKS), default=os.getenv("MAGI_PACK", "auto"))
    parser.add_argument("--download", action="store_true", help="仅限 prepare，按清单下载缺少的文件")
    parser.add_argument("--verify", action="store_true", help="忽略本地校验记录，重新计算哈希")
    parser.add_argument("--web", action="store_true", help="启动受密码保护的 6006 面板，默认仅本机")
    opt = parser.parse_args()
    if opt.download and (opt.command != "prepare" or opt.pack == "auto"):
        parser.error("下载时请明确指定 prepare --pack mix|qtip|split|full --download")
    if opt.web and opt.command != "start":
        parser.error("--web 仅用于 start")
    if opt.pack not in ("auto", *PACKS):
        parser.error("MAGI_PACK 值不正确")
    pack, paths = plan(opt.pack)
    report(pack, paths)
    if opt.command == "plan":
        return
    if opt.command == "doctor":
        return doctor(pack, paths)
    if opt.command == "start":
        gpu = device()
        print("设备", gpu)
    root = prepare(pack, paths, download=opt.download, force=opt.verify)
    if opt.command == "start":
        from studio import run
        run(root, pack, gpu, opt.web)
    else:
        print("已准备", root)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        raise SystemExit(f"部署检查未通过：{exc}") from None
