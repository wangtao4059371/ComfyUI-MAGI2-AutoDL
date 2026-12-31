"""Windows x64 launcher for the single-user MAGI-2 panel. Standard library at bootstrap."""
import argparse
import csv
import hashlib
import io
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

import deploy
from deploy import BASE, COMFY, DATA, GIB, NODE, STACK, tr

LOCK = BASE / "requirements-win.txt"
UV = STACK / "uv.exe"
PINS = (
    ("Comfy-Org/ComfyUI", "908b255d84823bcd8449ce149bdd1ef3706a6490",
     "11a897eaa27da43692b21d76e5374c9100a4d15d991425cb481d231816490130", COMFY, "main.py"),
    ("mamad8c/ComfyUI-MAGI2-Mamad", "033c5b4d2a3d5825029f5384ae1b9203c663b3fe",
     "2816ceae9fa29279fb9bb226ecd6c8e1a66bb180977945cabda80741b1f0b3ff", NODE, "nodes.py"),
)
PIN_FILE = ".magi-upstream-revision"
GPU_MARKER = "# GPU runtime"


def unpack(archive, destination, revision, expected):
    """Check the entire source tree, independently of ZIP timestamps and compression."""
    with zipfile.ZipFile(archive) as z:
        names = sorted(n for n in z.namelist() if not n.endswith("/"))
        if not names or z.comment != revision.encode() or len(set(names)) != len(names):
            raise ValueError("Unexpected GitHub archive or revision")
        prefix = names[0].split("/")[0] + "/"
        digest = hashlib.sha256()
        for name in names:
            parts = name.split("/")
            if (not name.startswith(prefix) or len(parts) < 2 or "\\" in name or ":" in name
                    or any(p in ("", ".", "..") for p in parts)):
                raise ValueError("Unsafe archive path")
            digest.update(name[len(prefix):].encode() + b"\0" + hashlib.sha256(z.read(name)).digest())
        if digest.hexdigest() != expected:
            raise ValueError(tr("源码校验失败，已停止安装。", "Source verification failed. Installation stopped."))
        for name in names:
            rel = name[len(prefix):]
            if rel.split("/")[0] in {".github", ".ci", "samples", "tests", "tests-unit", "docs", "notebooks"}:
                continue
            target = destination / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, target.open("xb") as out:
                shutil.copyfileobj(src, out)
    (destination / PIN_FILE).write_text(revision, encoding="ascii")


def install_source(repo, revision, expected, target, entry):
    if target.exists() or target.is_symlink():
        marker = target / PIN_FILE
        if (not target.is_symlink() and marker.is_file() and marker.read_text("ascii") == revision
                and (target / entry).is_file()):
            return
        raise ValueError(tr(f"保留已有目录 {target}。请解压到新目录。", f"Leaving {target} in place. Use a fresh folder."))
    print(tr("下载并校验源码", "Downloading and verifying"), repo, revision[:8], flush=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix="install-") as td:
        archive = Path(td) / "source.zip"
        url = f"https://codeload.github.com/{repo}/zip/{revision}"
        with urllib.request.urlopen(url, timeout=180) as response, archive.open("xb") as out:
            shutil.copyfileobj(response, out, length=1 << 20)
        folder = Path(td) / "source"
        unpack(archive, folder, revision, expected)
        if not (folder / entry).is_file():
            raise ValueError(f"Missing {repo}/{entry}")
        folder.rename(target)


def dependency_args(uv, python, lock, gpu=False, dry=False):
    cmd = [str(uv), "pip", "install", "--python", str(python), "--no-config",
           "--only-binary", ":all:", "--require-hashes", "-r", str(lock)]
    if gpu:
        cmd.extend(["--torch-backend", "cu128"])
    if dry:
        cmd.append("--dry-run")
    return cmd


def packages(gpu=False, dry=False):
    content = LOCK.read_text("utf8").replace("\r\n", "\n")
    if GPU_MARKER not in content:
        raise ValueError("Incomplete requirements-win.txt")
    role = "cuda" if gpu else "preview"
    lock = LOCK
    if not gpu:
        content = content.split(GPU_MARKER)[0]
        lock = STACK / "preview.txt"
        lock.write_text(content, encoding="utf8")
    marker = STACK / "venv" / (role + ".ready")
    fingerprint = hashlib.sha256(content.encode()).hexdigest()
    if not dry and marker.exists() and marker.read_text("ascii") == fingerprint:
        return
    print(tr("检查依赖", "Checking packages"), role, flush=True)
    subprocess.run(dependency_args(UV, sys.executable, lock, gpu, dry), check=True)
    if not dry:
        marker.write_text(fingerprint, encoding="ascii")


def inspect_card(row):
    """Parse one nvidia-smi record. PyTorch makes the final check after installation."""
    index, name, mib, driver, cc = [s.strip() for s in row]
    if int(driver.split(".")[0]) < 580:
        raise ValueError(tr("请先把 NVIDIA 驱动更新到 580 或更新版本。", "Update to NVIDIA driver 580 or later."))
    if tuple(map(int, cc.split("."))) not in deploy.SUPPORTED_CC:
        raise ValueError(tr(f"{name} 的 SM {cc} 不在支持范围内。", f"{name} has unsupported SM {cc}."))
    if int(mib) < 11 * 1024:
        raise ValueError(tr("显存不够，建议至少 12GB 显卡。", "Insufficient VRAM. Use a 12 GB or larger GPU."))
    return index, name, int(mib), driver, cc


def hardware():
    exe = shutil.which("nvidia-smi.exe")
    if not exe:
        raise ValueError(tr("未找到 NVIDIA 驱动。仅看界面请双击 Preview-Windows.bat。",
                            "NVIDIA driver unavailable. Use Preview-Windows.bat for the interface."))
    out = subprocess.run([exe, "--query-gpu=index,name,memory.total,driver_version,compute_cap",
                          "--format=csv,noheader,nounits"], check=True, capture_output=True, timeout=30)
    rows = list(csv.reader(io.StringIO(out.stdout.decode("utf8", "replace").strip())))
    if not rows:
        raise ValueError("No NVIDIA GPU detected.")
    if "CUDA_VISIBLE_DEVICES" not in os.environ:
        options = []
        errors = []
        for row in rows:
            try:
                options.append(inspect_card(row))
            except ValueError as e:
                errors.append(str(e))
        if not options:
            raise ValueError(" / ".join(errors))
        index, name, mib, driver, cc = max(options, key=lambda x: x[2])
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        os.environ["CUDA_VISIBLE_DEVICES"] = index
        print(f"GPU {index}: {name}  |  {mib / 1024:.1f} GiB  |  SM {cc}  |  NVIDIA {driver}")
    else:
        print(tr("沿用指定的 CUDA_VISIBLE_DEVICES，安装后由 PyTorch 检查。",
                 "Using CUDA_VISIBLE_DEVICES. PyTorch will check this device after installation."))


def check_ports(preview):
    for port in ((6006,) if preview else (6006, 8188)):
        try:
            with socket.socket() as s:
                s.bind(("127.0.0.1", port))
        except OSError as exc:
            raise ValueError(tr(f"端口 {port} 已占用。请先关闭冲突的程序。",
                                f"Port {port} is busy. Close the other service first.")) from exc


def confirm(pack, missing, read=input):
    print(tr("请先阅读 MAGI 社区许可。商用需另获书面许可。",
             "Review the MAGI community license. Commercial use needs separate written permission."))
    print("https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE")
    gb = missing / 1e9
    prompt = tr(f"下载 {pack} 缺少的 {gb:.2f} GB 权重并启动？输入 DOWNLOAD 确认，回车取消：",
                f"Download {gb:.2f} GB for {pack} and start? Type DOWNLOAD to confirm, Enter to cancel: ")
    try:
        return read(prompt).strip() == "DOWNLOAD"
    except EOFError:
        return False


def space_check(needed, runtime_gib):
    data_free = shutil.disk_usage(DATA).free
    shared = DATA.stat().st_dev == STACK.stat().st_dev
    required = needed + 3 * GIB + (runtime_gib * GIB if shared else 0)
    print(f"{DATA}  |  {data_free / 1e9:.1f} GB " + tr("可用", "free"))
    if data_free < required:
        raise ValueError(tr(f"空间不足。请在数据盘再腾出 {(required-data_free)/1e9:.1f} GB。",
                            f"Free another {(required-data_free)/1e9:.1f} GB on the data drive."))
    if not shared and shutil.disk_usage(STACK).free < runtime_gib * GIB:
        raise ValueError(tr("运行环境所在磁盘空间不足。", "Not enough space on the runtime drive."))


def start():
    if not os.environ.get("MAGI_LANG"):
        import locale
        os.environ["MAGI_LANG"] = "zh" if (locale.getlocale()[0] or "").lower().startswith(("zh","chinese")) else "en"
    parser = argparse.ArgumentParser(description="MAGI-2 Windows x64 · Start-Windows.bat")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--preview", action="store_true", help="Open the video panel without GPU packages or models")
    actions.add_argument("--check", action="store_true", help="Check the GPU, weight paths and free space")
    actions.add_argument("--install-only", action="store_true", help="Prepare the runtime without model downloads")
    actions.add_argument("--smoke", action="store_true", help="Check Windows setup and run simulated tests without a GPU")
    parser.add_argument("--pack", choices=["auto", *deploy.PACKS], default=os.getenv("MAGI_PACK", "auto"))
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().lower() not in ("amd64", "x86_64"):
        raise ValueError("Use Start-Windows.bat on Windows x64.")
    if not UV.is_file() or sys.version_info[:2] != (3, 12):
        raise ValueError("Start this project through Start-Windows.bat.")
    if args.pack not in ("auto", *deploy.PACKS):
        raise ValueError("Invalid MAGI_PACK")
    os.environ["MAGI_OPEN_BROWSER"] = "1"
    if args.preview:
        check_ports(True)
        packages()
        subprocess.run([sys.executable, "-B", str(BASE / "studio.py"), "--preview"], check=True)
        return
    if args.smoke:
        packages()
        packages(gpu=True, dry=True)
        for pin in PINS:
            install_source(*pin)
        os.environ["MAGI_NODE"] = str(NODE)
        subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", "test_video", "test_windows"],
                       cwd=BASE, check=True)
        return
    launch_gpu(args.pack, args.install_only, args.check, args.verify)


def launch_gpu(selection, install_only, check, verify):
    hardware()
    if not install_only and not check:
        check_ports(False)
    pack, paths = deploy.plan(selection)
    missing = deploy.report(pack, paths)
    DATA.mkdir(parents=True, exist_ok=True)
    costs = 0 if (STACK / "venv" / "cuda.ready").is_file() else 16
    space_check(0 if install_only else missing, costs)
    if check:
        return
    if not install_only and missing and not confirm(pack, missing):
        print(tr("已取消。未下载模型。", "Cancelled. No model weights downloaded."))
        return
    for pin in PINS:
        install_source(*pin)
    packages(gpu=True)
    from pipeline import validate
    validate(NODE)
    try:
        gpu = deploy.device()
        import av, aiohttp, torchvision, huggingface_hub  # fail before a large download
    except (OSError, ImportError) as exc:
        raise RuntimeError(tr("请检查微软 VC++ x64 运行库和 NVIDIA 驱动。", "Check the Microsoft VC++ x64 runtime and NVIDIA driver.")) from exc
    print(gpu)
    if install_only:
        print(tr("环境已安装，未下载权重。", "Runtime installed. No weights downloaded."))
        return
    root = deploy.prepare(pack, paths, DATA, download=bool(missing), force=verify)
    from studio import run
    run(root, pack, gpu, public=False)


if __name__ == "__main__":
    try:
        start()
    except KeyboardInterrupt:
        print("\n" + tr("已停止。", "Stopped."))
    except (ImportError, OSError, ValueError, RuntimeError, subprocess.SubprocessError, zipfile.BadZipFile) as e:
        print(tr("启动失败", "Startup failed"), str(e), file=sys.stderr)
        sys.exit(1)
