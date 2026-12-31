<div align="center">

# ComfyUI + MAGI-2 for AutoDL

**Single-GPU video generation with synchronized sound**

中文和英文双语视频工作台 · 文生视频 · 首帧视频 · 动作参考

**English** · [简体中文](README.zh-CN.md) · [Download ZIP](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/archive/refs/heads/main.zip) · [Report an issue](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/issues)

</div>

Start with a prompt, an existing first frame or a motion reference. Export an MP4 with sound from a browser panel, or edit the workflow in the original ComfyUI canvas. The panel runs on the same machine as ComfyUI.

[![English video studio in preview mode, showing the prompt, video controls and an empty player](preview-en.png)](preview-en.png)

> **Validation status** · The local test suite covers all three pinned workflow graphs and the panel’s interaction with a simulated ComfyUI server. A full render on an AutoDL GPU and the performance of public storage mounts are still unverified.

[Preview without a GPU](#preview-without-a-gpu) · [GPU setup](#gpu-setup) · [Model packs](#model-packs) · [First clip](#first-clip) · [Troubleshooting](#troubleshooting)

## Three video workflows

| Mode | Supply | What to describe |
| --- | --- | --- |
| **Text to video** | A prompt | Camera movement, action, dialogue and ambient sound |
| **First frame** | PNG, JPEG or WebP | What moves after the opening frame |
| **Motion guide** | A 2–30 second MP4, MOV or WebM | Refer to the source movement as `ref_1`. The workflow generates a new soundtrack. |

Switch between **中文** and **EN** in the header. Changing language keeps the current text, source file and video settings. The panel remembers your language in the browser. Each job accepts one upload of up to 96 MiB. First frames can be up to 32 megapixels, reference clips up to 4K.

## Preview without a GPU

Try the interface on a local machine with Python 3.11–3.13. Preview mode needs only `aiohttp`. It never starts inference or downloads weights.

~~~bash
git clone https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL.git
cd ComfyUI-MAGI2-AutoDL
python3 -m venv .venv
.venv/bin/python -m pip install 'aiohttp>=3.11.8,<4'
.venv/bin/python studio.py --preview
~~~

Open [localhost on port 6006](http://127.0.0.1:6006/). Select a mode and click **Use example**. Generation stays disabled until you start the GPU service. Stop the preview with Ctrl+C before continuing.

## GPU setup

This unofficial project uses [ComfyUI v0.50.0](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.50.0) and the [Mamad 2.9.2 nodes](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/tree/033c5b4d2a3d5825029f5384ae1b9203c663b3fe) for the **482B MAGI-2** model. Review [third-party terms](NOTICE.md) before downloading or running dependencies. The [MAGI community license](https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE) requires separate written authorization for commercial use, including hosted generation for others.

| Component | Recommended starting configuration |
| --- | --- |
| Host | Linux x86_64, Git, Python 3.12 with venv |
| GPU | One RTX 4090 24 GB or RTX 5090 32 GB. The launcher accepts SM 8.6, 8.9 and 12.0 only. |
| System | 64 GB RAM or more, fast local NVMe, NVIDIA driver 580 or newer |
| Framework | PyTorch 2.8 or newer built for CUDA 12.8 or newer, with matching torchvision |

Run these commands **on your GPU instance** from the repository root. Clone the repository there first if you tried the preview on a separate computer.

~~~bash
export MAGI_LANG=en
bash check_env.sh --offline
python3 deploy.py plan --pack split
bash install.sh
~~~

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

1. Forward port **6006** using an [SSH tunnel](https://www.autodl.com/docs/ssh_proxy/) and open [the panel](http://127.0.0.1:6006/). The default listener is local.
2. Choose **Text to video → Use example**. Start with the suggested resolution, 5 seconds and 12.5 fps. The sampler uses 16 steps. Duration rounds to the available frame count.
3. Click **Generate video with sound**. Play the result or download the MP4. The panel lists the 20 most recent clips in `$MAGI_DATA/output/video/`.

**Original ComfyUI canvas** · Forward port **8188** separately. Open the workflow browser and choose `MAGI-2/English` or the Chinese templates in `MAGI-2`. The installer preserves edited copies on subsequent launches. The panel uses the pinned API templates independently.

**AutoDL.Art WebUI** · Only use `bash start.sh --pack split --web` behind HTTPS with access restricted to trusted IPs. This single-user mode exposes port 6006 on all interfaces with HTTP Basic authentication. Username `magi`, generated password in `$MAGI_DATA/panel.password` with mode 600. Keep port 8188 private. Stop the service with Ctrl+C, then shut down the rented instance separately.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| GPU rejected | Run `bash check_env.sh --pack split`. Check compute capability, CUDA build, driver and available RAM. |
| Insufficient VRAM | Try 640 × 368, 3 seconds, 12.5 fps and one job. Motion guide starts at this resolution. |
| Slow sampling | Check disk throughput and available RAM. A remote mount can slow down repeated weight reads. |
| Missing files | Compare `plan` with `models.json` and check permissions. A path in the public catalog does not guarantee a mount. |
| Version conflict | Use a fresh `MAGI_ROOT`. Preserve your existing data directory. |

## Testing and feedback

Run `bash check_env.sh --offline` for local checks. With the pinned nodes installed, run the full suite without model weights.

~~~bash
"${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python" -B -m unittest -v test_video
~~~

[Send a bug report or GPU result](CONTRIBUTING.md) in English or Chinese. Please include the GPU, available RAM, driver, pack, clip settings and whether the MP4 contains sound. Remove secrets and personal material before posting.

If the project helps, **Star** the repository on GitHub to find it again.

[简体中文](README.zh-CN.md) · [Credits and terms](NOTICE.md) · [Issues](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/issues)
