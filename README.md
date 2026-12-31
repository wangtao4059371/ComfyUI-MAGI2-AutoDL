# ComfyUI + MAGI-2  ·  有声视频工作台

面向 AutoDL 单张 NVIDIA 显卡的中文部署工具。使用 482B 版 MAGI-2 的社区量化权重，输出带声音的 MP4。只提供三条视频工作流。

| 模式 | 输入 | 用途 |
| --- | --- | --- |
| 文生视频 | 中文或英文提示词 | 描述主体、镜头、环境音和对白 |
| 首帧视频 | 一张已有的 PNG、JPG 或 WebP | 从这张画面开始，描述接下来的动作 |
| 动作参考 | 2–30 秒的 MP4、MOV 或 WebM | 用 `ref_1` 表示参考视频，重新生成画面和声音 |

![中文视频面板，本地预览，未连接 GPU](preview.png)

**验证状态**　已用锁定版本的真实工作流 JSON 完成结构检查，并用模拟 ComfyUI 服务验证上传、提交、轮询、取消和文件读取。没有在 AutoDL 上实测 GPU 推理、公共盘速度或成片质量。截图为界面预览。

> 非官方项目，未获得 Sand.ai、ComfyUI、Mamad 或 AutoDL 背书。此仓库仅提供部署与操作工具，未附带模型和上游推理代码。开始前请阅读 [MAGI 模型社区许可](https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE) 和 [Mamad 节点许可](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/blob/033c5b4d2a3d5825029f5384ae1b9203c663b3fe/LICENSE)。商业使用、为他人提供托管推理、以 MAGI-2 部署获取平台奖励等需事先取得相应书面授权。本工具不会自动发布镜像或报名激励。

## 1　选择环境

- Linux x86_64，建议 Python 3.12，预装能正常调用 GPU 的 PyTorch ≥ 2.8、匹配的 torchvision 和 CUDA 12.8 以上构建。建议 NVIDIA 580 以上驱动。需要 Git、venv 及可用的软件源。
- 首次测试建议 4090 / 4090D 24GB 或 5090 32GB，系统内存 64GB 以上，单卡、单任务。此版仅尝试 SM 8.6、8.9、12.0，不按显存数字推断 H100 等其他架构兼容性。
- 模型持续读取磁盘。优先使用本地 NVMe。应用实例存在公共挂载时可以少下载大量文件，速度取决于实际存储吞吐。只有 50GB 数据盘且没有现成挂载，无法完整下载最小的权重组合。
- 安装脚本将 ComfyUI v0.50.0 和 Mamad 2.9.2 固定到指定提交，另建 venv 并复用现有 PyTorch，不升级驱动。上游节点包括编译好的 CUDA 内核，请先核对来源。Python 的间接依赖由安装环境解析，实际版本写入运行目录的 `environment.txt`。

## 2　准备代码和环境

私有仓库可从 GitHub 的 **Code → Download ZIP** 下载，在实例的 JupyterLab 中上传到 `/root` 并解压。在解压后的项目根目录打开终端。也可以使用已获授权的 Git 凭据克隆私有仓库，不要在命令、镜像或仓库里保存令牌。

~~~bash
# 先做只读检查，不下载权重
bash check_env.sh --offline
python3 deploy.py plan --pack split

# 确认要在所选实例安装运行环境后执行
bash install.sh
~~~

默认安装目录为 `/root/magi-video-runtime`。权重、链接、工作流和成片位于 `/root/autodl-tmp/magi-video`。可以在运行以上命令前设置 `MAGI_ROOT` 和 `MAGI_DATA` 两个绝对路径，同一部署的所有命令都应保持相同设置。

## 3　选择一种权重方案

| 参数 | 总大小（十进制） | 说明 |
| --- | ---: | --- |
| `split` | 218.90 GB | Mamad 1bit、2bit 和 INT8 主干，配套三文件。优先检查 Art 公共挂载 |
| `mix` | 133.37 GB | QTIP 1.5 Mix，下载体积最小，有细节损失 |
| `qtip` | 157.53 GB | QTIP 2bit 单文件和配套模型 |
| `full` | 338.27 GB | Mamad 1/2/4 bit 合并量化包，仍属于量化版本 |

每一项都已计入 Qwen3.5-27B 文本编码器、Wan2.2 视频 VAE 和 EAR 音频 VAE。无需另外下载原版 965GB 主模型。磁盘空间还要预留缓存与输出。

### A　已有 AutoDL.Art 公共挂载或本地文件

~~~bash
python3 deploy.py plan --pack split
bash start.sh --pack split
~~~

`plan` 按路径和文件大小列出准备情况。首次启动会读取完整文件校验 SHA-256，可能需要较长时间。校验记录按文件路径、设备、大小和修改时间等缓存。需要重新校验时加 `--verify`。没有指定 `--pack` 时，自动选择完整的 split、mix、qtip 或 full，缺文件直接退出。

[models.json](models.json) 记录了从 [AutoDL.Art 公共模型库](https://www.autodl.art/app/common/model) 查到的候选路径和锁定版本的哈希。不同地区和普通容器不保证具备相同挂载。若文件不可读或校验失败，换成可访问且匹配的副本。可直接将文件放到 `$MAGI_DATA/weights/`，或在数据目录新建 `paths.json`，例如：

~~~json
{
  "ear_vae.pyt": "/mnt/models/ear_vae_44k.pyt",
  "wan2.2_vae.safetensors": "/mnt/models/wan2.2_vae.safetensors"
}
~~~

映射键使用清单的 `name`，值为源文件绝对路径。显式映射优先，其次检查本地权重和公共路径。只有文件校验成功后才在 `active/<pack>/models` 下建链接。

### B　没有公共挂载，手动下载到数据盘

先确认数据盘空间、网络、许可及实例计费。以下下载示例需要约 133GB，建议预留至少 160GB 可用空间。已挂载的匹配文件会被复用。

~~~bash
python3 deploy.py plan --pack mix
PY="${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python"
"$PY" deploy.py prepare --pack mix --download
bash start.sh --pack mix
~~~

只有 `prepare --download` 显式下载模型。普通启动不会为缺失的权重发起下载。下载时可按需设置 Hugging Face 的官方客户端环境变量。不要把密钥写进项目。

## 4　打开中文工作台

默认 `bash start.sh` 只监听实例回环地址。通过 [AutoDL SSH 隧道](https://www.autodl.com/docs/ssh_proxy/) 将实例的 6006 端口转发到本地，浏览器打开 http://127.0.0.1:6006/ 。原生节点画布可单独转发 8188 端口，在工作流列表的 MAGI-2 文件夹内选择中文模板。请勿将 8188 暴露到公网。

如果有受保护的 AutoDL.Art WebUI-6006 入口、HTTPS 和 IP 白名单，可改用以下命令启动单用户面板。

~~~bash
bash start.sh --pack split --web
~~~

此模式将 6006 绑定到所有网卡并启用 HTTP Basic 认证。用户名为 `magi`，首次随机密码仅存放在数据目录的 `panel.password`，权限为 600。通过自己的文件管理器查看，不要分享。请勿在明文公网连接上使用。按 Ctrl+C 结束服务，随后在平台控制台关机或释放以停止相应计费。

**第一条视频**　选文生视频，点「填入示例」，使用推荐分辨率、5 秒、12.5 fps、16 步。生成结束后可播放或下载。在当前数据目录的 `output/video/` 中保留成片。最近列表只显示面板生成的 20 个文件。上传限制为单个素材 96 MiB，首帧最多 3200 万像素。动作参考只参考画面动作。生成内容的真实帧数和时长会按模型规则取整。

## 5　诊断与工作流

~~~bash
# 检查 GPU、依赖、工作流及权重路径，不生成视频
bash check_env.sh --pack split
# 安装后执行完整模拟测试，无需下载模型
"${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python" -B -m unittest -v test_video
~~~

- [deploy.py](deploy.py) 检查 GPU、容器可用内存、磁盘及权重完整性。推荐分辨率按启动时余量选取，动作参考默认 640×368，显存紧张时优先降低时长和分辨率。
- [pipeline.py](pipeline.py) 从固定版本读取 API 和原生模板，检查音轨、视频、帧率与 MP4 输出连接。中文模板首次写入 `user/default/workflows/MAGI-2/`，以后保留用户修改。面板始终使用锁定的 API 模板。
- [studio.py](studio.py) 管理本地 ComfyUI 子进程、受限任务接口和成片列表。仅转发固定视频任务。取消请求按任务 ID 操作。面板轮询到任务终态后清理临时素材，进程中断时请检查数据盘残留文件。
- 需要仅预览界面时，在安装了 `aiohttp` 的 Python 环境运行 `python studio.py --preview`。预览模式没有生成能力。
- 出现显存不足时先尝试 640×368、3 秒、12.5 fps。如果遇到版本冲突，请指定新的运行目录重新安装。不要手动覆盖生产环境依赖或删除个人工作流。

## 6　发布前

环境自检和服务启动都不能代替出片验收。建议在目标实例逐项验证冷启动、文生视频、首帧视频、动作参考、MP4 音轨、重复运行和取消，再记录驱动、峰值显存、耗时和分辨率。封装前清除个人素材、密钥、Git 凭据、日志和缓存，确认许可及平台发布资格。[第三方说明](NOTICE.md)
