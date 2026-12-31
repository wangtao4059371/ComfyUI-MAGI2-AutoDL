"""Localize video API responses per request without changing the shared job state."""


def request_lang(request):
    value = request.headers.get("X-Magi-Lang", "zh")
    return "en" if value.lower().startswith("en") else "zh"


ENGLISH = {
    "未连接 GPU": "No GPU connected",
    "预览": "Preview",
    "本地界面预览，未连接推理服务": "Preview mode. Connect a GPU instance to generate video.",
    "无法连接 ComfyUI 或读写数据盘，请检查后端日志。": "Check the ComfyUI connection and storage permissions in the server logs.",
    "仅接受本机访问": "This panel accepts local connections only.",
    "ComfyUI 未能启动，请查看终端日志": "ComfyUI could not start. Check the terminal log.",
    "ComfyUI 已停止，请查看终端日志。": "ComfyUI stopped. Check the terminal log.",
    "ComfyUI 就绪检查超时，请查看终端日志并重启": "ComfyUI timed out. Check the terminal log and restart.",
    "首帧需为有效的 PNG、JPG 或 WebP，最多 3200 万像素": "Choose a valid PNG, JPG or WebP of up to 32 megapixels.",
    "请使用 2–30 秒、不超过 4K 的 MP4、MOV 或 WebM 参考视频": "Choose a 2–30 second MP4, MOV or WebM up to 4K.",
    "需要 multipart 表单": "Send a multipart form.",
    "缺少视频参数": "Missing video settings.",
    "请求过长": "The request is too long.",
    "参数格式错误": "Invalid parameter format.",
    "请先上传素材": "Upload a source file first.",
    "不支持该素材类型": "Unsupported media type.",
    "素材不能超过 96 MiB": "The upload limit is 96 MiB.",
    "每次只接受一份有效素材": "Choose one valid source file.",
    "未找到输出 MP4，请检查数据盘。": "No output MP4 found. Check the data disk.",
    "显存不足，请降低分辨率、帧率或时长。": "Out of GPU memory. Reduce the resolution, frame rate or duration.",
    "生成失败，请检查 ComfyUI 终端日志。": "Generation failed. Check the ComfyUI log.",
    "队列中找不到该任务，请检查后端状态。": "The job left the queue. Check the backend status.",
    "推理服务尚未就绪": "The inference server is not ready.",
    "已有视频任务，请等它完成。": "Please wait for the current video to finish.",
    "后端没有确认该任务，请核对 ComfyUI 版本": "The server did not acknowledge this job. Check your ComfyUI version.",
    "未知的视频模式": "Unknown video mode.",
    "视频、音轨或帧率连线有误": "Invalid video, audio or frame rate connection.",
    "缺少 MP4 输出": "The workflow needs an MP4 output.",
    "缺少输入素材节点": "The workflow is missing a media input node.",
    "请选择视频模式，并填写 1 至 6000 字的提示词": "Choose a video mode and write a prompt of 1 to 6,000 characters.",
    "画幅不在支持范围内": "Unsupported frame size.",
    "时长、帧率或种子的格式错误": "Invalid duration, frame rate or seed.",
    "支持 3/5/8/10 秒、12.5/25 fps 和 0–4294967295 的种子": "Use 3, 5, 8 or 10 seconds, 12.5 or 25 fps and a seed from 0 to 4294967295.",
    "无效的任务编号": "Invalid job ID.",
    "请上传与当前视频模式对应的素材": "Upload a source file that matches this mode.",
    "文生视频无需输入文件": "Text to video takes a prompt only.",
}


def localize(message, lang):
    if lang != "en" or not message:
        return message
    if message.startswith("未注册节点 "):
        name = message.split(" ", 1)[1].split("，")[0]
        return f"Missing node {name}. Check the version and dependencies."
    for prefix, translated in (
        ("ComfyUI 拒绝任务：", "ComfyUI rejected the job: "),
        ("未预期的工作流节点：", "Unexpected workflow node: "),
        ("节点连线缺失：", "Missing node link: "),
        ("缺少视频节点：", "Missing video node: "),
    ):
        if message.startswith(prefix):
            return translated + message[len(prefix):]
    return ENGLISH.get(message, message)
