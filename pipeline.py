"""Adapt the three pinned Mamad video templates at runtime. No arbitrary graph input."""
from copy import deepcopy
import json
from pathlib import Path
import re

MODES = {"t2v": "文生有声视频", "first_frame": "首帧生成视频", "references": "视频动作参考"}
EXAMPLES = {
    "t2v": "清晨的江边，一艘木船从雾里驶过。镜头贴着水面平稳跟拍，船桨划开波纹，阳光落在船舷上。近处是划水声，远处传来两声鸟鸣。连续镜头，无字幕。",
    "first_frame": "从上传的第一帧开始，镜头向前缓慢推进，主体外观保持稳定，暖光从左侧轻轻掠过，背景有轻微风声。连续镜头，无字幕。",
    "references": "一个白色陶瓷小机器人模仿 ref_1 中主体的动作和节奏，背景是明亮的木地板舞台。全身入镜，镜头固定，脚步声随动作同步。",
}
SIZES = {"368p": (640, 368), "480p": (848, 480), "512p": (896, 512), "720p": (1280, 720)}
TITLES = {"MAGI2HomeLoadModel": "载入 MAGI-2", "MAGI2HomeTextEncode": "画面与声音描述",
          "MAGI2HomeEmptyLatent": "画幅、时长与帧率", "MAGI2HomeKSampler": "音视频联合采样",
          "MAGI2HomeDecode": "解码画面和声音", "LoadImage": "选择首帧", "LoadVideo": "选择参考视频",
          "MAGI2HomeReferences": "参考素材", "MAGI2HomeEncodeReferences": "参考编码",
          "VAELoader": "载入视频解码器", "CreateVideo": "合成视频和音轨", "SaveVideo": "导出 MP4",
          "PreviewAny": "耗时与显存"}

MODES_EN = {"t2v": "Text to video", "first_frame": "First frame", "references": "Motion reference"}
EXAMPLES_EN = {
    "t2v": "At dawn, a wooden boat glides out of mist on a quiet river. Track it just above the water as its oars ripple the surface and sunlight touches the bow. Close splashes and two distant bird calls. One continuous shot, no captions.",
    "first_frame": "Start on the supplied frame and slowly push in. Keep the subject unchanged. A band of warm light moves across it from the left. A gentle breeze rustles in the background. One shot, no captions.",
    "references": "A small white ceramic robot follows the movements and rhythm of ref_1 on a brightly lit wooden stage. Keep the whole robot in frame with a fixed camera. Time the sound of its footsteps to each movement.",
}
TITLES_EN = {
    "MAGI2HomeLoadModel": "Load MAGI-2", "MAGI2HomeTextEncode": "Describe the scene and sound",
    "MAGI2HomeEmptyLatent": "Frame size, duration and frame rate", "MAGI2HomeKSampler": "Sample video and sound",
    "MAGI2HomeDecode": "Decode video and sound", "LoadImage": "Choose a first frame",
    "LoadVideo": "Choose a motion reference", "MAGI2HomeReferences": "Reference media",
    "MAGI2HomeEncodeReferences": "Encode references", "VAELoader": "Load the video VAE",
    "CreateVideo": "Combine video and sound", "SaveVideo": "Save MP4", "PreviewAny": "Timing and memory",
}
MEDIA = {"first_frame": {".jpg", ".jpeg", ".png", ".webp"}, "references": {".mp4", ".webm", ".mov"}}


def recommend(gpu, mode="t2v"):
    headroom = min(gpu["free"], gpu["vram"])
    if mode == "references" or gpu["ram"] < 25 or headroom < 20:
        return "368p"
    if headroom < 28:
        return "480p"
    if headroom < 44 or gpu["ram"] < 48:
        return "512p"
    return "720p"


def template(node, mode, api=True):
    if mode not in MODES:
        raise ValueError("未知的视频模式")
    path = Path(node) / "workflows"
    name = "magi2_home_" + mode
    file = path / "api" / (name + "_api.json") if api else path / (name + ".json")
    return json.loads(file.read_text("utf8"))


def check_chain(graph):
    found = {}
    for key, spec in graph.items():
        cls = spec["class_type"]
        if cls not in TITLES or cls in found:
            raise ValueError("未预期的工作流节点：" + cls)
        found[cls] = key
        for v in spec["inputs"].values():
            if isinstance(v, list) and (len(v) != 2 or v[0] not in graph):
                raise ValueError("节点连线缺失：" + cls)
    for cls in ("MAGI2HomeLoadModel", "MAGI2HomeTextEncode", "MAGI2HomeEmptyLatent", "MAGI2HomeKSampler",
                "MAGI2HomeDecode", "CreateVideo", "SaveVideo", "VAELoader"):
        if cls not in found:
            raise ValueError("缺少视频节点：" + cls)
    video = graph[found["CreateVideo"]]["inputs"]
    save = graph[found["SaveVideo"]]["inputs"]
    if any(video.get(k) != [found["MAGI2HomeDecode"], i] for i, k in enumerate(("images", "audio", "fps"))):
        raise ValueError("视频、音轨或帧率连线有误")
    if save.get("video") != [found["CreateVideo"], 0] or save.get("format") != "mp4":
        raise ValueError("缺少 MP4 输出")
    return found


def validate(node):
    for mode in MODES:
        graph = template(node, mode)
        found = check_chain(graph)
        if mode in MEDIA and ("LoadVideo" if mode == "references" else "LoadImage") not in found:
            raise ValueError("缺少输入素材节点")
        template(node, mode, False)


def parse(params, lang="zh"):
    mode = params.get("mode", "t2v")
    prompt = params.get("prompt", "").strip()
    if mode not in MODES or not 1 <= len(prompt) <= 6000:
        raise ValueError("请选择视频模式，并填写 1 至 6000 字的提示词")
    size = params.get("size", "480p")
    ratio = params.get("ratio", "wide")
    if size not in SIZES or ratio not in ("wide", "tall"):
        raise ValueError("画幅不在支持范围内")
    width, height = SIZES[size]
    if ratio == "tall":
        width, height = height, width
    try:
        seconds = int(params.get("seconds", "5"))
        fps = float(params.get("fps", "12.5"))
        seed = int(params.get("seed", "42"))
    except (TypeError, ValueError):
        raise ValueError("时长、帧率或种子的格式错误") from None
    if seconds not in (3, 5, 8, 10) or fps not in (12.5, 25) or not 0 <= seed <= 4294967295:
        raise ValueError("支持 3/5/8/10 秒、12.5/25 fps 和 0–4294967295 的种子")
    if mode == "references" and "ref_1" not in prompt:
        prompt = ("Follow the motion of ref_1. " if lang == "en" else "模仿 ref_1 中的动作。") + prompt
    return dict(mode=mode, prompt=prompt, width=width, height=height, seconds=seconds, fps=fps, seed=seed)


def graph_for(node, options, media, job, graph=None):
    mode = options["mode"]
    if not re.fullmatch(r"[a-f0-9]{32}", job):
        raise ValueError("无效的任务编号")
    graph = template(node, mode) if graph is None else deepcopy(graph)
    ids = check_chain(graph)
    def inputs(cls):
        return graph[ids[cls]]["inputs"]
    if mode in MEDIA:
        if not media or Path(media).name != media or Path(media).suffix not in MEDIA[mode]:
            raise ValueError("请上传与当前视频模式对应的素材")
        if mode == "first_frame":
            inputs("LoadImage")["image"] = media
        else:
            inputs("LoadVideo")["file"] = media
    elif media:
        raise ValueError("文生视频无需输入文件")
    inputs("MAGI2HomeTextEncode")["prompt"] = options["prompt"]
    inputs("MAGI2HomeEmptyLatent").update({k: options[k] for k in ("width", "height", "seconds", "fps")})
    inputs("MAGI2HomeKSampler").update(seed=options["seed"], steps=16)
    inputs("SaveVideo").update(filename_prefix="video/MAGI2_" + job, format="mp4")
    return graph


def install_graphs(node, user, gpu, lang="zh"):
    """Install editable canvas graphs in a new user's workspace without replacing edits."""
    dest = Path(user) / "default" / "workflows" / "MAGI-2"
    modes, titles, examples = MODES, TITLES, EXAMPLES
    if lang == "en":
        dest = dest / "English"
        modes, titles, examples = MODES_EN, TITLES_EN, EXAMPLES_EN
    dest.mkdir(parents=True, exist_ok=True)
    for mode, title in modes.items():
        path = dest / (title + ".json")
        if path.exists():
            continue
        g = template(node, mode, False)
        for n in g["nodes"]:
            kind = n["type"]
            if kind in titles:
                n["title"] = titles[kind]
            vals = n.get("widgets_values", [])
            if kind == "MAGI2HomeTextEncode":
                vals[1] = examples[mode]
            elif kind == "MAGI2HomeEmptyLatent":
                vals[:4] = [*SIZES[recommend(gpu, mode)], 5, 12.5]
            elif kind == "MarkdownNote":
                n["title"] = title
                vals[0] = ("**" + title + "**  ·  16 步，输出带声音的 MP4。先试 5 秒。\n\n"
                           + {"t2v": "填写动作、镜头和环境声音。", "first_frame": "选择已有首帧，再描述接下来的动作。",
                              "references": "上传参考视频，在提示词中使用 ref_1。"}[mode]
                           + "\n\n基于 Mamad 2.9.2 模板调整了中文标题、提示词和推荐参数。请遵守 MAGI 社区许可。")
                if lang == "en":
                    tip = {"t2v": "Describe the action, camera and ambient sounds.",
                           "first_frame": "Choose a source image, then describe what happens next.",
                           "references": "Choose a reference video and refer to it as ref_1."}[mode]
                    vals[0] = (f"**{title}** · 16 steps, MP4 with sound. Start with 5 seconds.\n\n"
                               f"{tip}\n\nAdapted from Mamad 2.9.2 with new titles, prompts and defaults. "
                               "The MAGI community license applies.")
        with path.open("x", encoding="utf8") as f:
            json.dump(g, f, indent=2, ensure_ascii=False)
