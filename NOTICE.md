# Credits and usage terms · 项目来源与使用范围

This independent project contains deployment scripts, a bilingual panel, workflow adapters and tests. It includes no model weights. The project has no affiliation with Sand.ai, ComfyUI, Mamad or AutoDL. No separate open-source license has been granted for the original code in this repository.

本仓库包含自主维护的部署脚本、双语面板、工作流适配和测试，不包含模型权重。项目与 Sand.ai、ComfyUI、Mamad 和 AutoDL 无官方隶属关系。仓库自有代码暂未另行授予开源许可。

| Component · 组件 | Purpose · 用途 |
| --- | --- |
| [ComfyUI v0.50.0](https://github.com/Comfy-Org/ComfyUI/tree/908b255d84823bcd8449ce149bdd1ef3706a6490) | Inference server and canvas · 推理服务与节点画布 · [GPL-3.0](https://github.com/Comfy-Org/ComfyUI/blob/master/LICENSE) |
| [Sand.ai MAGI-2](https://github.com/SandAI-org/MAGI-2) | 482B audio-video model · 482B 音视频生成模型 · [MAGI Model Community License v1.0](https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE) |
| [Mamad 2.9.2](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/tree/033c5b4d2a3d5825029f5384ae1b9203c663b3fe) | Nodes, CUDA kernels and video templates · 节点、CUDA 内核与工作流模板 · [NOTICE](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/blob/033c5b4d2a3d5825029f5384ae1b9203c663b3fe/NOTICE) |
| [Mamad file index](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/blob/033c5b4d2a3d5825029f5384ae1b9203c663b3fe/engine/download.py) | Model names, byte sizes, checksums, source and revision · 模型名、大小、校验值、来源及修订号 |
| [Mamad8](https://huggingface.co/Mamad8/MAGI-2-experts-1-2-4-bit) · [Alissonerdx](https://huggingface.co/Alissonerdx/MAGI-2-ComfyUI) | Quantized weights and text encoder · 量化权重与文本编码器 |
| [Wan 2.2](https://huggingface.co/Comfy-Org/Wan-2.2) · [EAR VAE](https://huggingface.co/earlab/EAR_VAE) | Video and audio decoders · 视频与音频解码器 |

### Windows

[uv 0.14.0](https://pypi.org/project/uv/0.14.0/) bootstraps [managed CPython](https://docs.astral.sh/uv/concepts/python-versions/). [requirements-win.txt](requirements-win.txt) pins package versions and Windows wheel SHA-256 values, including the [PyTorch CUDA 12.8 builds](https://pytorch.org/get-started/previous-versions/). The launcher checks source archives and packages before use. The runtime binaries and weights are downloaded separately under their respective terms.

Windows 启动器通过 uv 准备专用的 CPython 环境。依赖清单固定版本与 Windows 安装包 SHA-256 校验值。启动器会在使用前校验源码包和依赖。仓库中没有打包运行环境或模型权重，另行下载的文件遵循各自许可。

## English

The launcher builds local copies of Mamad templates with translated labels, example prompts, suggested dimensions and output names. The public mount paths in [models.json](models.json) are candidates observed on 2026-12-31 and can change.

Copyright in MAGI-2 belongs to SANDAI PTE. LIMITED. Quantization or use of a mounted copy grants no additional commercial rights. Review the MAGI community license, its acceptable use policy, and each dependency's license before use. Contact opensource@sand.ai for commercial authorization.

Before redistributing a configured machine image, check the licenses of all included code, models and assets. Preserve applicable notices, mark modifications and provide corresponding source where required. Use only media you have rights to process.

## 简体中文

启动脚本依据 Mamad 的模板创建本地副本，调整双语标题、示例提示词、推荐尺寸及输出文件名。[models.json](models.json) 中的公共挂载路径来自 2026 年 12 月 31 日查询的候选位置，可能变化。

MAGI-2 模型版权归 SANDAI PTE. LIMITED 所有。采用量化版本或挂载模型文件不会增加商业权利。请在使用前查阅 MAGI 社区协议、可接受使用政策和各组件的许可。商业授权可联系 opensource@sand.ai。

如需分发配置好的镜像，请逐项核对代码、模型和素材的授权，保留许可证与通知，标明修改，按要求提供对应源码。请仅使用自己有权处理的素材。
