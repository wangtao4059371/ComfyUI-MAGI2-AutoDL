# Feedback · 测试反馈

[Open an issue / 提交问题](https://github.com/wangtao4059371/ComfyUI-MAGI2-AutoDL/issues/new) · [English guide](README.md) · [中文文档](README.zh-CN.md)

We welcome reports in English or Chinese. Search existing issues first. Include enough detail to distinguish a successful installation, a running service and a completed video with a working audio track.

欢迎用中文或英文提交反馈。请先搜索已有问题，再按下表说明安装、启动、出片和音轨分别是否正常。

| Field · 字段 | What to include · 建议内容 |
| --- | --- |
| Version · 版本 | Commit ID, Python, PyTorch, CUDA build and driver · 提交号、软件版本与显卡驱动 |
| Hardware · 硬件 | GPU, VRAM, available RAM, NVMe or network mount · 显卡、显存、可用内存、存储方式 |
| Job · 任务 | Pack, mode, width × height, seconds, fps and seed · 权重方案、模式、尺寸、时长、帧率与种子 |
| Result · 结果 | Startup, elapsed time, MP4 playback and audio · 启动情况、耗时、视频与音轨 |
| Error · 报错 | Steps to reproduce and the first relevant error · 复现步骤与第一条相关错误 |

**Privacy** · Remove personal media, usernames, credentials, private URLs, prompts and private file paths before posting. Never upload a model file, password file or full server log. Avoid posting details of unpatched security problems in public.

**隐私** · 提交前请删除私人素材、用户名、凭据、私有链接、敏感提示词和私人路径。请勿上传模型、密码文件或完整服务日志。不要在公开区披露未修复的安全问题细节。

### Windows x64

Run the following from PowerShell in the extracted folder. It bootstraps Python and light dependencies, verifies both upstream archives and resolves the Windows CUDA lock without installing the CUDA packages or downloading model weights.

在解压目录中打开 PowerShell。以下命令会准备 Python 和轻量依赖，校验两个上游源码包并解析 Windows CUDA 依赖清单，不安装 CUDA 包或下载模型权重。

~~~powershell
.\Start-Windows.bat --smoke
~~~

[Windows CI](.github/workflows/windows.yml) runs these checks and tests the bilingual preview. Manual workflow runs also install the full Windows dependencies and validate the actual ComfyUI nodes using CPU mode. Please distinguish these checks from a completed GPU render.

[Windows 自动测试](.github/workflows/windows.yml)还会启动双语面板。手动触发的测试会额外安装完整依赖，以 CPU 模式检查原版 ComfyUI 是否能加载视频节点。请在反馈中区分启动检查和实际 GPU 出片。

### Linux

~~~bash
bash check_env.sh --offline
~~~

Tests requiring the pinned templates or additional dependencies are skipped when unavailable. To check the full suite after installation, use the runtime Python. For a separate node checkout, set `MAGI_NODE` to its root directory.

未安装固定模板或额外依赖时，部分测试会跳过。完成安装后可使用运行环境的 Python 检查全部测试。若已有独立的节点仓库，可将 `MAGI_NODE` 设为对应根目录。

~~~bash
"${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python" -B -m unittest -v test_video test_windows
~~~

A simulated pass verifies the integration code. For GPU performance reports, state whether the run was cold or warm and separate first-time download and checksum time from sampling time.

模拟测试验证的是接口逻辑。反馈真实 GPU 性能时，请注明是否已经预热，把首次下载和校验用时与采样用时分开。
