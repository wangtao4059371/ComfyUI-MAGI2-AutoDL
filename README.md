<div align="center">

# ComfyUI + MAGI-2 for local PCs and AutoDL

**Single-GPU video with sound on Windows, Linux and AutoDL**

Windows 双击启动 · Linux 与 AutoDL 部署 · 文生视频 · 首帧视频 · 动作参考

**English** · [简体中文](README.zh-CN.md) · [Download ZIP](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/archive/refs/heads/main.zip) · [Report an issue](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/issues)

[![Windows launcher](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/actions/workflows/windows.yml/badge.svg)](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/actions/workflows/windows.yml)

</div>

Start with a prompt, an existing first frame or a motion reference. Export an MP4 with sound from a browser panel, or edit the workflow in the original ComfyUI canvas. The panel runs on the same machine as ComfyUI.

**Windows users can extract the ZIP and double-click `Start-Windows.bat`.** No AutoDL account required.

[Windows quick start](#windows-quick-start) · [GPU guide](#local-pc-and-gpu-guide) · [Local Linux](#local-linux-setup) · [AutoDL](#autodl-setup)

[![English video studio in preview mode, showing the prompt, video controls and an empty player](preview-en.png)](preview-en.png)

> **Validation status** · The [Windows x64 test run](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/actions/runs/52930165819) passed 26 tests, served the bilingual preview, installed PyTorch 2.11.0 with CUDA 12.8, started ComfyUI in CPU mode and verified 13 nodes. No model weights were downloaded. **End-to-end generation on an NVIDIA GPU remains unverified.**

[Preview without a GPU](#preview-without-a-gpu) · [Linux and AutoDL](#linux-and-autodl) · [Model packs](#model-packs) · [First clip](#first-clip) · [Troubleshooting](#troubleshooting)

## Windows quick start

1. [Download the ZIP](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/archive/refs/heads/main.zip), choose **Extract All**, then open a short, writable folder on your local NTFS drive, for example `D:\MAGI2`. Run the launchers from the extracted folder.
2. Double-click **`Start-Windows.bat`** for generation. It prepares an isolated Python 3.12 environment, checks your NVIDIA card and shows which model files are missing. No separate Git, Python, CUDA Toolkit or existing ComfyUI installation is needed.
3. If weights are missing, check the size and [MAGI community license](https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE). Type `DOWNLOAD` and press Enter to fetch them. Press Enter without typing to cancel. On a fresh machine the `mix` pack is about **133.37 GB**. Allow **180 GB free** on an SSD for this pack, the runtime, caches and output.
4. After checks and setup, the [panel](http://127.0.0.1:6006/) opens in your browser. Keep the terminal open. The [original ComfyUI canvas](http://127.0.0.1:8188/) runs locally as well. Next time, double-click the same launcher. Stop with Ctrl+C.

**Just looking around?** Double-click **`Preview-Windows.bat`**. It installs a small Python runtime and preview dependencies, then opens the interface without CUDA packages or model weights. The generation button stays disabled. Close the preview before launching the full service.

For generation, use 64-bit Windows 10 or 11, a [compatible NVIDIA GPU](#local-pc-and-gpu-guide), a 580-series or newer driver and an internet connection for setup. The Windows launcher listens on localhost only. It does not accept `--web`. It pins PyTorch 2.11.0 with CUDA 12.8. It keeps its own installation in `.magi-win` and user assets in `magi-data`. Keep the project in the same location after installation.

<details>
<summary>Existing weights, other drives and optional commands</summary>

The Windows launchers use local files. Put weights under `magi-data\weights` with the names from [models.json](models.json). Alternatively, create `magi-data\paths.json` with absolute paths. For example, `{"ear_vae.pyt":"D:/Models/ear_vae_44k.pyt"}`. SHA-256 verification can take several minutes. The launcher prefers NTFS hard links to avoid copying large weights. Keep `MAGI_DATA` and the source weights on the same NTFS volume.

Run one of these commands in PowerShell from the extracted folder. The first two variables are optional and last only for the current terminal.

~~~powershell
$env:MAGI_LANG = 'en'
$env:MAGI_DATA = 'D:\MAGI2-Data'
.\Start-Windows.bat --check
.\Start-Windows.bat --install-only
.\Start-Windows.bat --pack qtip
~~~

- `--check` checks the card, file locations and free space after the small bootstrap.
- `--install-only` prepares the GPU runtime without downloading weights.
- `--pack` selects `mix`, `qtip`, `split` or `full`. See [pack sizes](#model-packs). `--verify` forces fresh model hashes.
- If a DLL fails to load, check the [Microsoft Visual C++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) and NVIDIA driver. If a port is busy, close the earlier local service first.
- To update, extract a clean copy. Reuse the old `magi-data` via `MAGI_DATA` or move it to the new folder after stopping the services. Keep the original until your weights and videos are available.

</details>

## Local PC and GPU guide

For **local video generation**, use Windows x64 or Linux x86_64 with one compatible NVIDIA card. Windows runs natively without WSL2. macOS supports the interface preview only. You can [preview the interface](#preview-without-a-gpu) without a GPU or use a browser on another computer to control a Linux instance.

| Desktop GPU examples | VRAM | Suggested system RAM | First text or first-frame test |
| --- | ---: | ---: | --- |
| RTX 3060 **12 GB**, 3080 Ti, 4070, 5070 | 12 GB | 32 GB+ | 640 × 368, 3 s |
| RTX 4060 Ti **16 GB**, 4080, 5060 Ti **16 GB**, 5070 Ti, 5080 | 16 GB | 32–64 GB | 640 × 368, 3–5 s |
| RTX 3090, 4090 | 24 GB | 64 GB+ | 848 × 480, 5 s |
| RTX 5090 | 32 GB | 64–128 GB | 896 × 512, 5 s |
| NVIDIA A40, RTX PRO 6000 Blackwell | 48–96 GB | 64–128 GB | Try 896 × 512 before 1280 × 720 |

These are **candidate configurations** for 12.5 fps and 16 steps. [Mamad’s published tests](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/blob/033c5b4d2a3d5825029f5384ae1b9203c663b3fe/docs/results.md) include completed clips on the RTX 4090 and 5090. Other entries are starting suggestions based on [NVIDIA specifications](https://www.nvidia.com/en-us/geforce/graphics-cards/compare/) and the [launcher checks](deploy.py). Motion guide defaults to 640 × 368 on every card.

- Check the **actual VRAM** and [CUDA compute capability](https://developer.nvidia.com/cuda/gpus), especially for laptops and cards with several variants. The launcher accepts SM 8.6, 8.9 or 12.0 and checks for at least 11 GiB total VRAM and 14 GiB available system RAM. These are startup checks only. Cards with 8 or 10 GB, A100 (SM 8.0) and H100 (SM 9.0) fail those checks. AMD, Apple Silicon and CPU-only inference are unsupported by this build.
- **Storage matters.** For the smallest pack, reserve about **160 GB free** for model data on fast local NVMe, plus space for the runtime. Larger packs need more. Weights stream repeatedly from storage when they exceed combined RAM and VRAM. See [pack sizes](#model-packs).

## Three video workflows

| Mode | Supply | What to describe |
| --- | --- | --- |
| **Text to video** | A prompt | Camera movement, action, dialogue and ambient sound |
| **First frame** | PNG, JPEG or WebP | What moves after the opening frame |
| **Motion guide** | A 2–30 second MP4, MOV or WebM | Refer to the source movement as `ref_1`. The workflow generates a new soundtrack. |

Switch between **中文** and **EN** in the header. Changing language keeps the current text, source file and video settings. The panel remembers your language in the browser. Each job accepts one upload of up to 96 MiB. First frames can be up to 32 megapixels, reference clips up to 4K.

## Preview without a GPU

Try the interface on a local machine with Python 3.11–3.13. The following commands use Bash on Linux or macOS. Preview mode needs only `aiohttp`. It never starts inference or downloads weights.

~~~bash
git clone https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL.git
cd ComfyUI-MAGI2-AutoDL
python3 -m venv .venv
.venv/bin/python -m pip install 'aiohttp>=3.11.8,<4'
.venv/bin/python studio.py --preview
~~~

Open [localhost on port 6006](http://127.0.0.1:6006/). Select a mode and click **Use example**. Generation stays disabled until you start the GPU service. Stop the preview with Ctrl+C before continuing.

## Linux and AutoDL

This unofficial project uses [ComfyUI v0.50.0](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.50.0) and the [Mamad 2.9.2 nodes](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/tree/033c5b4d2a3d5825029f5384ae1b9203c663b3fe) for the **482B MAGI-2** model. Review [third-party terms](NOTICE.md) before downloading or running dependencies. The [MAGI community license](https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE) requires separate written authorization for commercial use, including hosted generation for others.

| Component | Recommended starting configuration |
| --- | --- |
| Host | Linux x86_64, Git, Python 3.12 with venv |
| GPU | One RTX 4090 24 GB or RTX 5090 32 GB. The launcher accepts SM 8.6, 8.9 and 12.0 only. |
| System | 64 GB RAM or more, fast local NVMe, NVIDIA driver 580 or newer |
| Framework | PyTorch 2.8 or newer built for CUDA 12.8 or newer, with matching torchvision |

### Local Linux setup

From the project folder on the Linux computer with your GPU, use a Python environment with [CUDA-enabled PyTorch](https://pytorch.org/get-started/locally/), matching torchvision and psutil. Clone the repository as shown above if needed. Skip the preview commands. Set these variables in each new terminal so the launcher uses your own writable directories.

~~~bash
export MAGI_LANG=en
export MAGI_ROOT="$HOME/magi-video-runtime"
export MAGI_DATA="$HOME/magi-video-data"
python3 -c 'from deploy import device; print(device())'
bash check_env.sh --offline
python3 deploy.py plan --pack mix
bash install.sh
~~~

The device check runs before any model download. If it reports a missing package, install it into the same Python environment. Then follow [the model download instructions](#model-packs) for `mix`, or map existing files. With the service running locally, open [the video panel](http://127.0.0.1:6006/) directly. No SSH tunnel or `--web` flag is required.

### AutoDL setup

Run these commands on the GPU instance from the repository root. Clone the repository there first if you tried the preview on a separate computer.

~~~bash
export MAGI_LANG=en
bash check_env.sh --offline
python3 deploy.py plan --pack split
bash install.sh
~~~

### Runtime directories

The installer checks out pinned revisions and builds a dedicated virtual environment using the host’s PyTorch. It leaves model downloads to a separate step. The upstream node package contains compiled CUDA kernels. The installer records installed Python versions in `$MAGI_ROOT/environment.txt`.

| Variable | Default | Contents |
| --- | --- | --- |
| `MAGI_ROOT` | `/root/magi-video-runtime` | ComfyUI, nodes and runtime environment |
| `MAGI_DATA` | `/root/autodl-tmp/magi-video` | Model files, links, inputs, outputs and user workflows |
| `MAGI_PACK` | `auto` | Weight selection, overridable with `--pack` |
| `MAGI_LANG` | `zh` | Deployment messages. Use `en` for English. The browser has its own switch. |

To change paths, set absolute paths **before installation** and reuse them in every shell. Outside AutoDL, choose writable directories on your own machine.

## Model packs

Choose one. Sizes include the text encoder and both decoders, in decimal GB. Leave extra room for downloads, caches and video output.

| Pack | Total | Contents |
| --- | ---: | --- |
| `split` | 218.90 GB | Mamad 1-bit and 2-bit experts plus INT8 trunk. Includes candidate AutoDL.Art mount paths. |
| `mix` | 133.37 GB | QTIP 1.5 Mix. Smallest download, with a detail tradeoff. |
| `qtip` | 157.53 GB | QTIP 2-bit single-file model |
| `full` | 338.27 GB | Combined Mamad 1/2/4-bit quantization |

On Windows use the [Windows launcher](#windows-quick-start) to choose a pack. The Bash commands below apply to Linux and AutoDL.

**Already have the files?** Check the [model catalog](models.json). The launcher looks for explicit mappings, then local weights and finally candidate [AutoDL.Art public mounts](https://www.autodl.art/docs/app_model/). Public files may be missing on a standard AutoDL instance. First launch checks SHA-256 before linking files and can take time. Pass `--verify` to ignore the verification cache.

~~~bash
python3 deploy.py plan --pack split
bash start.sh --pack split
~~~

Put local weights in the data directory under `weights/`. For files stored elsewhere, create `paths.json` in the data directory. Use catalog names as keys and absolute file paths as values.

~~~json
{
  "ear_vae.pyt": "/mnt/models/ear_vae_44k.pyt",
  "wan2.2_vae.safetensors": "/mnt/models/wan2.2_vae.safetensors"
}
~~~

**Need to download?** For `mix`, budget about 160 GB free on the data disk. An empty 50 GB data disk cannot hold any complete pack. The next command with `--download` explicitly fetches missing weights. Check the plan and any instance charges first.

~~~bash
python3 deploy.py plan --pack mix
PY="${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python"
"$PY" deploy.py prepare --pack mix --download
bash start.sh --pack mix
~~~

Starting without `--pack` selects a complete pack in the order `split`, `mix`, `qtip`, `full`. Missing or inconsistent files stop startup. Never put access tokens in the project or a shared image.

## First clip

1. On a remote instance, forward port **6006** using an [SSH tunnel](https://www.autodl.com/docs/ssh_proxy/) and open [the panel](http://127.0.0.1:6006/). On your own PC, open the same URL directly.
2. Choose **Text to video → Use example**. Start with the suggested resolution, 5 seconds and 12.5 fps. The sampler uses 16 steps. Duration rounds to the available frame count.
3. Click **Generate video with sound**. Play the result or download the MP4. The panel lists the 20 most recent clips in `$MAGI_DATA/output/video/`.

**Original ComfyUI canvas** · Open [port 8188](http://127.0.0.1:8188/) locally. On a remote instance, forward it separately. Open the workflow browser and choose `MAGI-2/English` or the Chinese templates in `MAGI-2`. The installer preserves edited copies on subsequent launches. The panel uses the pinned API templates independently.

**AutoDL.Art WebUI (Linux only)** · Only use `bash start.sh --pack split --web` behind HTTPS with access restricted to trusted IPs. This single-user mode exposes port 6006 on all interfaces with HTTP Basic authentication. Username `magi`, generated password in `$MAGI_DATA/panel.password` with mode 600. Keep port 8188 private. Stop the service with Ctrl+C, then shut down the rented instance separately.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| GPU rejected | Run `.\Start-Windows.bat --check` on Windows or `bash check_env.sh --pack split` on Linux. Check compute capability, CUDA build, driver and available RAM. |
| Insufficient VRAM | Try 640 × 368, 3 seconds, 12.5 fps and one job. Motion guide starts at this resolution. |
| Slow sampling | Check disk throughput and available RAM. A remote mount can slow down repeated weight reads. |
| Missing files | Compare `plan` with `models.json` and check permissions. A path in the public catalog does not guarantee a mount. |
| Version conflict | Extract a fresh folder on Windows or set a new `MAGI_ROOT` on Linux. Keep the existing data directory. |

## Testing and feedback

On Windows run `.\Start-Windows.bat --smoke` from PowerShell. It downloads the preview packages and pinned source archives, checks the GPU lock and runs simulated tests without model weights. On Linux run `bash check_env.sh --offline` for local checks. With the pinned nodes installed, run the full suite without model weights.

~~~bash
"${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python" -B -m unittest -v test_video test_windows
~~~

[Send a bug report or GPU result](CONTRIBUTING.md) in English or Chinese. Please include the GPU, available RAM, driver, pack, clip settings and whether the MP4 contains sound. Remove secrets and personal material before posting.

If the project helps, **Star** the repository on GitHub to find it again.

[简体中文](README.zh-CN.md) · [Credits and terms](NOTICE.md) · [Issues](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/issues)
