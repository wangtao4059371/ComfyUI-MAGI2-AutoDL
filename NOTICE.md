# 上游依赖和使用范围

这里维护的是非官方部署脚本、中文操作面板、工作流适配和测试。独立维护这些工具不改变任何第三方组件的许可。当前仓库没有代用户为其自有代码选择对外开源许可。

| 组件 | 来源与作用 |
| --- | --- |
| [ComfyUI v0.50.0](https://github.com/Comfy-Org/ComfyUI/tree/908b255d84823bcd8449ce149bdd1ef3706a6490) | 推理服务器和原生工作流，遵守 [GPL-3.0](https://github.com/Comfy-Org/ComfyUI/blob/master/LICENSE) |
| [MAGI-2](https://github.com/SandAI-org/MAGI-2) | Sand.ai 的 482B 音视频生成模型，适用 [MAGI Model Community License Agreement v1.0](https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE) |
| [ComfyUI-MAGI2-Mamad 2.9.2](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/tree/033c5b4d2a3d5825029f5384ae1b9203c663b3fe) | 推理节点、CUDA 内核及工作流。运行时在本地修改中文标题、提示词、尺寸和视频输出命名。请查看上游 [NOTICE](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/blob/033c5b4d2a3d5825029f5384ae1b9203c663b3fe/NOTICE) |
| [Mamad 文件索引](https://github.com/mamad8c/ComfyUI-MAGI2-Mamad/blob/033c5b4d2a3d5825029f5384ae1b9203c663b3fe/engine/download.py) | 用于核对模型名称、字节数、文件摘要、来源和修订号。Art 公共路径为 2026-12-31 查询到的候选位置，可能发生变化 |
| [Mamad8](https://huggingface.co/Mamad8/MAGI-2-experts-1-2-4-bit) 和 [Alissonerdx](https://huggingface.co/Alissonerdx/MAGI-2-ComfyUI) | 社区量化权重和文本编码器，未打包到本项目 |
| [Wan 2.2 视频 VAE](https://huggingface.co/Comfy-Org/Wan-2.2) 和 [EAR VAE](https://huggingface.co/earlab/EAR_VAE) | 配套解码组件，各自条款继续适用 |

MAGI-2 模型版权归 SANDAI PTE. LIMITED 所有。下载、使用、修改和分发请遵守模型社区协议、上游 NOTICE 及可接受使用政策。模型量化、挂载或另行下载不产生额外商业权利。需商业授权时请联系上游 opensource@sand.ai。

如果未来分发已安装运行环境的镜像，应另行核对完整依赖和素材清单、保留各组件的许可证和通知，标注修改并按适用条款提供对应源码。请使用自己有权处理的素材，并遵守平台的内容、安全及使用规则。
