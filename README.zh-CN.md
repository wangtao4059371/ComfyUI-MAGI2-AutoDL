<div align="center">

# ComfyUI + MAGI-2 有声视频工作台

**Windows、Linux 和 AutoDL 单卡有声视频生成**

文生视频 · 首帧视频 · 动作参考 · 原版 ComfyUI 画布

[English](README.md) · **简体中文** · [下载 ZIP](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/archive/refs/heads/main.zip) · [提交问题](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/issues)

[![Windows launcher](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/actions/workflows/windows.yml/badge.svg)](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/actions/workflows/windows.yml)

</div>

写一段提示词，或上传已有首帧、参考视频，直接在浏览器里生成有声视频。想调整节点时，可以打开同一台机器上的原版 ComfyUI。项目只提供视频生成流程。

**Windows 用户下载 ZIP 后全部解压，双击 `Start-Windows.bat` 即可开始。** 本机无需 AutoDL 账号。

[Windows 一键启动](#windows-一键启动) · [显卡要求](#本地电脑与显卡选型) · [Linux 本地安装](#linux-个人电脑安装步骤) · [AutoDL 安装](#autodl-安装步骤)

[![中文版视频工作台的本地预览，包含提示词、参数、空白播放器和最近生成列表](preview.png)](preview.png)

> **验证进度**　[Windows x64 自动测试](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/actions/runs/52930165819)通过了 26 项测试，实际启动中英文预览、安装 PyTorch 2.11.0 + CUDA 12.8，并在 CPU 模式下启动 ComfyUI、检查 13 个工作流节点。测试未下载模型权重，**尚未在 NVIDIA 显卡上实测生成视频**。

[本地预览](#本地预览) · [Linux 与 AutoDL](#linux-与-autodl) · [选择权重](#选择权重) · [生成第一条视频](#生成第一条视频) · [故障排查](#故障排查)

## Windows 一键启动

1. [下载项目 ZIP](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/archive/refs/heads/main.zip)，右键选择「全部解压」。建议使用本地 NTFS 固态盘上的简短路径，例如 `D:\MAGI2`。请从解压后的目录运行。
2. 双击 **`Start-Windows.bat`**。启动器会准备独立的 Python 3.12 环境，检查 NVIDIA 显卡，列出缺少的模型文件。无需预先安装 Git、Python、CUDA Toolkit 或 ComfyUI。
3. 缺少权重时，先核对下载量和 [MAGI 社区许可](https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE)。输入大写 `DOWNLOAD` 并回车才会下载，直接按回车取消。首次默认的 `mix` 权重约 **133.37GB**。算上运行环境、缓存和成片，建议固态盘留出 **180GB 可用空间**。
4. 安装和校验完成后，浏览器会打开[视频面板](http://127.0.0.1:6006/)，也可以使用[原版 ComfyUI 画布](http://127.0.0.1:8188/)。请保持终端窗口开启。以后仍然双击同一个文件启动，按 Ctrl+C 停止。

**只想看界面？** 双击 **`Preview-Windows.bat`**，只准备轻量 Python 环境和预览依赖，不下载 CUDA 包或模型权重。预览模式禁用生成按钮，正式启动前请先关闭预览。

生成视频建议使用 Windows 10 或 11 x64、[符合要求的 NVIDIA 显卡](#本地电脑与显卡选型)以及 580 或更新驱动，首次安装需联网。Windows 启动器仅监听本机，不支持 `--web`。启动器使用 PyTorch 2.11.0 和 CUDA 12.8 构建。独立运行环境在 `.magi-win`，个人数据在 `magi-data`。安装后请保留项目路径。

<details>
<summary>已有权重、其他硬盘和可选命令</summary>

Windows 默认在本地读取文件。可按[清单](models.json)中的文件名把权重放在 `magi-data\weights` 下，也可以在 `magi-data\paths.json` 写入绝对路径映射，例如 `{"ear_vae.pyt":"D:/Models/ear_vae_44k.pyt"}`。首次 SHA-256 校验可能需要几分钟。为避免复制大文件，启动器优先使用 NTFS 硬链接。请让权重与 `MAGI_DATA` 位于同一个 NTFS 卷。

在解压目录中打开 PowerShell，按需使用下列命令。前两行是可选设置，仅在当前终端有效。

~~~powershell
$env:MAGI_LANG = 'zh'
$env:MAGI_DATA = 'D:\MAGI2-Data'
.\Start-Windows.bat --check
.\Start-Windows.bat --install-only
.\Start-Windows.bat --pack qtip
~~~

- `--check` 在准备轻量环境后检查显卡、文件位置和磁盘空间。
- `--install-only` 仅安装 GPU 运行环境，不下载模型权重。
- `--pack` 可指定 `mix`、`qtip`、`split` 或 `full`，请先查看[各方案大小](#选择权重)。加 `--verify` 可强制重新计算模型哈希。
- 若缺少 DLL，请检查 [Microsoft Visual C++ x64 运行库](https://learn.microsoft.com/zh-cn/cpp/windows/latest-supported-vc-redist)和 NVIDIA 驱动。端口被占用时请先关闭之前的本地服务。
- 更新时请另解压一份，在新目录通过 `MAGI_DATA` 指向旧数据，或停服后移动 `magi-data`。确认权重和作品都可用后再处理旧目录。

</details>

## 本地电脑与显卡选型

**本机生成视频**需要 Windows x64 或 Linux x86_64 和一张符合条件的 NVIDIA 显卡。Windows 可原生运行，无需 WSL2。macOS 只提供界面预览。没有合适显卡时，可先[预览操作界面](#本地预览)，也可以用浏览器操作远程 Linux 实例。

| 桌面显卡示例 | 显存 | 建议系统内存 | 文生视频或首帧视频首次试跑 |
| --- | ---: | ---: | --- |
| RTX 3060 **12GB 版**、3080 Ti、4070、5070 | 12GB | 32GB 以上 | 640 × 368，3 秒 |
| RTX 4060 Ti **16GB 版**、4080、5060 Ti **16GB 版**、5070 Ti、5080 | 16GB | 32–64GB | 640 × 368，3–5 秒 |
| RTX 3090、4090 | 24GB | 64GB 以上 | 848 × 480，5 秒 |
| RTX 5090 | 32GB | 64–128GB | 896 × 512，5 秒 |
| NVIDIA A40、RTX PRO 6000 Blackwell | 48–96GB | 64–128GB | 先试 896 × 512，再升至 1280 × 720 |

表中为 **12.5 fps、16 步的试跑建议**。[上游 Mamad 测试记录](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/blob/033c5b4d2a3d5825029f5384ae1b9203c663b3fe/docs/results.md)包含 RTX 4090 和 5090 完整出片案例。其余机型按 [NVIDIA 规格](https://www.nvidia.com/en-us/geforce/graphics-cards/compare/)和[本项目启动检查](deploy.py)列为候选，未逐卡验证。动作参考在所有显卡上默认从 640 × 368 起步。

- **看实际显存和[计算能力](https://developer.nvidia.com/cuda/gpus)**，尤其要区分笔记本和不同显存版本。启动程序只放行 SM 8.6、8.9、12.0，要求总显存至少 11 GiB、可用系统内存至少 14 GiB。通过检查不保证能出片。8GB、10GB 显卡以及 A100（SM 8.0）、H100（SM 9.0）无法通过。此版不支持 AMD、苹果芯片或纯 CPU 推理。
- **硬盘也会影响速度。** 即使选择最小的权重组合，也建议在高速本地 NVMe 上预留约 **160GB 可用空间**，另留运行环境空间。显存和内存装不下的权重会反复从硬盘读取。完整大小见[选择权重](#选择权重)。

## 三种视频模式

| 模式 | 上传内容 | 提示词写法 |
| --- | --- | --- |
| **文生视频** | 无需素材 | 描述主体、运镜、对白和环境音 |
| **首帧视频** | PNG、JPEG 或 WebP | 描述从这张图开始，镜头与主体接下来怎样运动 |
| **动作参考** | 2–30 秒的 MP4、MOV 或 WebM | 用 `ref_1` 指代参考视频的动作，描述新角色与场景。声音会重新生成 |

右上角可切换 **中文 / EN**，提示词、已选素材和参数会保留。浏览器会记住语言偏好。每次可上传一份不超过 96 MiB 的文件。首帧最高 3200 万像素，参考视频最高 4K。

## 本地预览

没有显卡也能试用操作界面。建议使用 Python 3.11–3.13。下方命令适用于 Linux 或 macOS 的 Bash 终端。预览只依赖 `aiohttp`，不启动推理，也不会下载权重。

~~~bash
git clone https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL.git
cd ComfyUI-MAGI2-AutoDL
python3 -m venv .venv
.venv/bin/python -m pip install 'aiohttp>=3.11.8,<4'
.venv/bin/python studio.py --preview
~~~

打开 [本地面板](http://127.0.0.1:6006/)，选一个模式并点击「填入示例」。预览时生成按钮不可用。正式启动服务前先按 Ctrl+C 结束预览。

## Linux 与 AutoDL

这个非官方项目基于 [ComfyUI v0.50.0](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.50.0) 和 [Mamad 2.9.2 节点](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/tree/033c5b4d2a3d5825029f5384ae1b9203c663b3fe)，使用 **482B 版 MAGI-2** 的社区量化权重。下载或运行前请阅读[第三方说明](NOTICE.md)。[MAGI 社区许可](https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE)要求在商业使用或向他人提供托管推理服务前另行取得书面授权。

| 项目 | 建议起步配置 |
| --- | --- |
| 主机 | Linux x86_64、Git、Python 3.12 和 venv |
| 显卡 | 单张 RTX 4090 24GB 或 RTX 5090 32GB。启动脚本仅放行 SM 8.6、8.9、12.0 |
| 系统 | 内存 64GB 以上、高速本地 NVMe、NVIDIA 580 或更新驱动 |
| 框架 | PyTorch 2.8 以上，CUDA 构建版本至少 12.8，配套 torchvision |

### Linux 个人电脑安装步骤

在装有显卡的 Linux 电脑上，准备带 [CUDA 版 PyTorch](https://pytorch.org/get-started/locally/)、匹配的 torchvision 和 psutil 的 Python 环境。首次使用请先执行上方克隆仓库和进入项目目录的两条命令，可跳过界面预览。每次打开新终端都要重新设置下面的路径，让程序使用个人目录。

~~~bash
export MAGI_LANG=zh
export MAGI_ROOT="$HOME/magi-video-runtime"
export MAGI_DATA="$HOME/magi-video-data"
python3 -c 'from deploy import device; print(device())'
bash check_env.sh --offline
python3 deploy.py plan --pack mix
bash install.sh
~~~

设备检查会在下载权重前执行。如提示缺少依赖，请将其安装在同一 Python 环境。接着按[选择权重](#选择权重)中的手动下载步骤准备 `mix`，或映射已有模型。启动后本机可直接打开[视频面板](http://127.0.0.1:6006/)，无需 SSH 隧道或 `--web`。

### AutoDL 安装步骤

在 GPU 实例上进入项目根目录。若在另一台电脑预览过，请先在实例上执行上面的 `git clone` 和 `cd` 两条命令。

~~~bash
export MAGI_LANG=zh
bash check_env.sh --offline
python3 deploy.py plan --pack split
bash install.sh
~~~

### 运行目录

安装脚本会获取指定版本的 ComfyUI 和节点，另建虚拟环境并复用基础镜像里的 PyTorch。模型权重需另行准备。上游节点包含预编译 CUDA 内核。实际安装版本记录在 `$MAGI_ROOT/environment.txt`。

| 环境变量 | 默认值 | 用途 |
| --- | --- | --- |
| `MAGI_ROOT` | `/root/magi-video-runtime` | ComfyUI、视频节点及运行环境 |
| `MAGI_DATA` | `/root/autodl-tmp/magi-video` | 权重、软链接、输入输出和用户工作流 |
| `MAGI_PACK` | `auto` | 权重方案，命令行 `--pack` 优先 |
| `MAGI_LANG` | `zh` | 部署提示，可选 `en`。浏览器内可单独切换 |

修改路径时，请在安装前设置可写的绝对路径，并在后续终端保持相同设置。非 AutoDL 主机可改为自己的目录。

## 选择权重

四选一即可。表中为十进制 GB，已包含文本编码器、视频 VAE 和音频 VAE，下载缓存与成片需另留空间。

| 方案 | 总大小 | 内容 |
| --- | ---: | --- |
| `split` | 218.90 GB | Mamad 1bit、2bit 专家权重与 INT8 主干。提供 AutoDL.Art 公共挂载候选路径 |
| `mix` | 133.37 GB | QTIP 1.5 Mix，下载量最小，细节可能损失 |
| `qtip` | 157.53 GB | QTIP 2bit 单文件及配套模型 |
| `full` | 338.27 GB | Mamad 1/2/4bit 混合量化合并包 |

Windows 请用上方[一键启动](#windows-一键启动)选择方案。下面的 Bash 命令适用于 Linux 与 AutoDL。

**已有本地文件或公共挂载**　对照[模型清单](models.json)检查文件。启动时依次查找手动映射、本地权重和 [AutoDL.Art 公共挂载](https://www.autodl.art/docs/app_model/)。普通 AutoDL 实例可能没有相同挂载。首次启动需完整读取并校验 SHA-256，再建立软链接。加 `--verify` 可忽略缓存并重新校验。

~~~bash
python3 deploy.py plan --pack split
bash start.sh --pack split
~~~

本地权重可放到数据目录下的 `weights/`。文件在其他位置时，可在数据目录新建 `paths.json`，键为清单中的文件名，值为实际文件绝对路径。

~~~json
{
  "ear_vae.pyt": "/mnt/models/ear_vae_44k.pyt",
  "wan2.2_vae.safetensors": "/mnt/models/wan2.2_vae.safetensors"
}
~~~

**没有挂载，手动下载**　用 `mix` 建议预留约 160GB 可用空间。默认 50GB 数据盘放不下任何一整套权重。先检查计划和实例费用，下方带 `--download` 的命令会下载缺少的文件。

~~~bash
python3 deploy.py plan --pack mix
PY="${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python"
"$PY" deploy.py prepare --pack mix --download
bash start.sh --pack mix
~~~

未指定 `--pack` 时按 `split`、`mix`、`qtip`、`full` 顺序选择完整方案。缺文件或校验失败会停止启动。请勿将访问令牌放进仓库或共享镜像。

## 生成第一条视频

1. 在自己的电脑上直接打开[面板](http://127.0.0.1:6006/)。远程实例请通过 [AutoDL SSH 隧道](https://www.autodl.com/docs/ssh_proxy/)转发 **6006** 端口，再用同一地址访问。
2. 选择「文生视频 → 填入示例」，先试推荐分辨率、5 秒、12.5 fps。默认 16 步，实际时长会按模型支持的帧数取整。
3. 点击「生成有声视频」。成片可播放、下载，保存在 `$MAGI_DATA/output/video/`。面板显示最近的 20 个文件。

**原版 ComfyUI 画布**　本地直接访问 [8188 端口](http://127.0.0.1:8188/)，远程实例需单独转发。从工作流浏览器的 `MAGI-2` 打开中文模板，`MAGI-2/English` 下是英文模板。后续启动会保留手动改过的副本，面板独立使用锁定版本的 API 模板。

**AutoDL.Art WebUI（仅 Linux）**　仅在有 HTTPS 和可信 IP 白名单的入口使用 `bash start.sh --pack split --web`。此单用户模式会将 6006 绑定到所有网卡，启用 HTTP Basic 认证。用户名 `magi`，随机密码保存在 `$MAGI_DATA/panel.password`，权限为 600。请勿将 8188 暴露到公网。按 Ctrl+C 停止服务后，还需在控制台关闭租用的实例。

## 故障排查

| 现象 | 先检查 |
| --- | --- |
| 启动时提示显卡不匹配 | Windows 运行 `.\Start-Windows.bat --check`，Linux 运行 `bash check_env.sh --pack split`，核对 GPU 计算能力、CUDA 构建版本、驱动和可用内存 |
| 显存不足 | 先试单任务、640 × 368、3 秒、12.5 fps。动作参考默认使用该分辨率 |
| 采样慢 | 检查可用内存及磁盘吞吐，远程挂载反复读取大文件可能影响速度 |
| 找不到模型 | 对照 `plan` 和 `models.json` 检查路径与读取权限。公共库能查到的文件仍需确认挂载 |
| 版本冲突 | Windows 解压到新目录，Linux 指定新的 `MAGI_ROOT`。保留原数据目录。 |

## 测试与反馈

Windows 可在 PowerShell 中运行 `.\Start-Windows.bat --smoke`，会下载轻量依赖和上游源码，检查完整依赖清单并运行模拟测试，不下载模型。Linux 运行 `bash check_env.sh --offline` 做基础检查。安装指定节点后，以下命令可运行完整的模拟测试，无需模型权重。

~~~bash
"${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python" -B -m unittest -v test_video test_windows
~~~

欢迎用中文或英文[反馈问题与显卡实测](CONTRIBUTING.md)，注明显卡、系统内存、驱动、权重方案、视频参数和音轨情况。公开前请移除凭据及个人素材。

如果这个工具对你有帮助，可以点击 GitHub 页面右上角的 **Star** 收藏项目。

[English](README.md) · [第三方说明](NOTICE.md) · [提交问题](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/issues)
