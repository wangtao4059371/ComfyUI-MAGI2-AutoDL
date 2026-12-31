"""Single-user, video-only control surface. ComfyUI stays on loopback."""
import asyncio
import contextlib
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sys
import time
import uuid

from aiohttp import BasicAuth, ClientError, ClientSession, ClientTimeout, web

from deploy import BASE, COMFY, NODE, DATA
from pipeline import (EXAMPLES, MODES, EXAMPLES_EN, MODES_EN, MEDIA, parse,
                      graph_for, install_graphs, recommend, validate)
from messages import localize, request_lang

LIMIT = 96 * 1024 * 1024
UI = BASE / "index.html"
LOCAL = "http://127.0.0.1:8188"
ID = re.compile(r"[a-f0-9]{32}")
VIDEO = re.compile(r"MAGI2_([a-f0-9]{32})_[0-9]+_\.mp4")


def output_files(data):
    folder = data / "output" / "video"
    return sorted((p for p in folder.glob("MAGI2_*.mp4")
                   if VIDEO.fullmatch(p.name) and not p.is_symlink() and p.is_file() and p.stat().st_size),
                  key=lambda p: p.stat().st_mtime, reverse=True)


def validate_file(path, mode):
    if mode == "first_frame":
        from PIL import Image
        try:
            with Image.open(path) as image:
                if image.format not in ("PNG", "JPEG", "WEBP") or image.width * image.height > 32_000_000:
                    raise ValueError
                image.verify()
        except Exception as e:
            raise ValueError("首帧需为有效的 PNG、JPG 或 WebP，最多 3200 万像素") from e
    else:
        import av
        try:
            with av.open(str(path), options={"protocol_whitelist": "file", "format_whitelist": "mov,matroska,webm"}) as video:
                stream = video.streams.video[0]
                seconds = (float(stream.duration * stream.time_base) if stream.duration
                           else float(video.duration or 0) / av.time_base)
                if not 2 <= seconds <= 30 or stream.width * stream.height > 4096 * 2160:
                    raise ValueError
                next(video.decode(video=0))
        except Exception as e:
            raise ValueError("请使用 2–30 秒、不超过 4K 的 MP4、MOV 或 WebM 参考视频") from e


async def receive(request, data, job):
    # The browser sends parameters first. Never trust a client path or image type.
    if request.content_type != "multipart/form-data":
        raise ValueError("需要 multipart 表单")
    reader = await request.multipart()
    head = await reader.next()
    if head is None or head.name != "params":
        raise ValueError("缺少视频参数")
    raw = bytearray()
    while not head.at_eof():
        raw.extend(await head.read_chunk(8192))
        if len(raw) > 30000:
            raise ValueError("请求过长")
    params = json.loads(raw)
    if not isinstance(params, dict) or not all(isinstance(v, str) for v in params.values()):
        raise ValueError("参数格式错误")
    options = parse(params, request_lang(request))
    mode = options["mode"]
    part = await reader.next()
    if part is None:
        if mode in MEDIA:
            raise ValueError("请先上传素材")
        return options, None
    suffix = Path(part.filename or "").suffix.lower()
    if part.name != "media" or suffix not in MEDIA.get(mode, ()):
        raise ValueError("不支持该素材类型")
    path = data / "input" / (job + suffix)
    with path.open("xb") as f:
        size = 0
        while True:
            chunk = await part.read_chunk(512 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > LIMIT:
                raise ValueError("素材不能超过 96 MiB")
            f.write(chunk)
    if not size or await reader.next() is not None:
        raise ValueError("每次只接受一份有效素材")
    await asyncio.to_thread(validate_file, path, mode)
    return options, path.name


class Studio:
    def __init__(self, data, node, gpu, pack, endpoint=LOCAL, password=None, command=None):
        self.data, self.node, self.gpu, self.pack = data, node, gpu, pack
        self.endpoint, self.password, self.command = endpoint, password, command
        self.lock = asyncio.Lock()
        self.active, self.ready, self.problem = None, False, ""
        self.client = self.proc = None

    @web.middleware
    async def guard(self, request, handler):
        if self.password:
            try:
                auth = BasicAuth.decode(request.headers.get("Authorization", ""))
            except (ValueError, UnicodeError):
                auth = None
            if not auth or auth.login != "magi" or not secrets.compare_digest(
                    auth.password.encode(), self.password.encode()):
                raise web.HTTPUnauthorized(headers={"WWW-Authenticate": 'Basic realm="MAGI video"'})
        elif request.host.split(":")[0] not in ("localhost", "127.0.0.1"):
            raise web.HTTPForbidden(text=localize("仅接受本机访问", request_lang(request)))
        if request.method == "POST" and request.headers.get("X-Magi-Panel") != "video":
            raise web.HTTPForbidden()
        try:
            response = await handler(request)
        except (ValueError, UnicodeError) as e:
            return web.json_response({"error": localize(str(e), request_lang(request))[:360]}, status=400)
        except (ClientError, OSError, asyncio.TimeoutError):
            return web.json_response({"error": localize("无法连接 ComfyUI 或读写数据盘，请检查后端日志。", request_lang(request))}, status=503)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    async def request(self, route, payload=None):
        async with self.client.request("POST" if payload is not None else "GET",
                                       self.endpoint + route, json=payload) as r:
            if r.status == 400:
                err = await r.json()
                msg = err.get("error", {})
                raise ValueError("ComfyUI 拒绝任务：" + str(msg.get("message", msg) if isinstance(msg, dict) else msg))
            r.raise_for_status()
            return await r.json()

    async def probe(self):
        if not self.endpoint:
            self.problem = "本地界面预览，未连接推理服务"
            return
        for _ in range(180):
            if self.proc and self.proc.returncode is not None:
                self.problem = "ComfyUI 未能启动，请查看终端日志"
                return
            try:
                await self.request("/system_stats")
                for name in ("MAGI2HomeLoadModel", "MAGI2HomeTextEncode", "MAGI2HomeKSampler",
                             "MAGI2HomeDecode", "MAGI2HomeEmptyLatent", "MAGI2HomeReferences",
                             "MAGI2HomeEncodeReferences", "SaveVideo", "CreateVideo", "LoadVideo"):
                    if name not in await self.request("/object_info/" + name):
                        self.problem = "未注册节点 " + name + "，请检查版本或依赖"
                        return
                self.ready = True
                return
            except (ClientError, OSError, asyncio.TimeoutError, ValueError):
                await asyncio.sleep(2)
        self.problem = "ComfyUI 就绪检查超时，请查看终端日志并重启"

    async def lifecycle(self, app):
        if self.command:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 8188))
            self.proc = await asyncio.create_subprocess_exec(*self.command, cwd=str(COMFY))
        async with ClientSession(timeout=ClientTimeout(total=90)) as client:
            self.client = client
            probe = asyncio.create_task(self.probe())
            try:
                yield
            finally:
                probe.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await probe
                if self.proc and self.proc.returncode is None:
                    self.proc.terminate()
                    try:
                        await asyncio.wait_for(self.proc.wait(), timeout=12)
                    except asyncio.TimeoutError:
                        self.proc.kill()
                        await self.proc.wait()

    def app(self):
        app = web.Application(middlewares=[self.guard], client_max_size=LIMIT + 65536)
        app.cleanup_ctx.append(self.lifecycle)
        app.add_routes([web.get("/", self.index), web.get("/status", self.status),
                        web.post("/generate", self.generate), web.post("/cancel/{job}", self.cancel),
                        web.get("/clips/{file}", self.clip)])
        return app

    async def index(self, request):
        return web.FileResponse(UI)

    def clean(self, job):
        for suffix in MEDIA["references"] | MEDIA["first_frame"]:
            (self.data / "input" / (job + suffix)).unlink(missing_ok=True)

    async def poll(self):
        job = self.active
        if not job or job["state"] not in ("waiting", "running", "cancelling"):
            return
        pid = str(uuid.UUID(hex=job["id"]))
        history = (await self.request("/history/" + pid)).get(pid)
        if history is not None:
            status = history.get("status") or {}
            if status.get("completed") or status.get("status_str") == "success":
                exists = any(p.name.startswith("MAGI2_" + job["id"] + "_") for p in output_files(self.data))
                job.update(state="done" if exists else "error", error="" if exists else "未找到输出 MP4，请检查数据盘。")
            elif job["state"] == "cancelling":
                job.update(state="cancelled")
            else:
                reasons = [d.get("exception_message", "") for k, d in status.get("messages", []) if k == "execution_error"]
                reason = " ".join(reasons).lower()
                oom = "out of memory" in reason or "cuda error: memory" in reason
                job.update(state="error", error="显存不足，请降低分辨率、帧率或时长。" if oom else "生成失败，请检查 ComfyUI 终端日志。")
        else:
            q = await self.request("/queue")
            running = any(x[1] == pid for x in q.get("queue_running", []))
            waiting = any(x[1] == pid for x in q.get("queue_pending", []))
            if running or waiting:
                job["misses"] = 0
                if job["state"] != "cancelling":
                    job["state"] = "running" if running else "waiting"
                return
            # The history can be written between the two GET requests.
            job["misses"] = job.get("misses", 0) + 1
            if job["misses"] < 3:
                return
            if job["state"] == "cancelling":
                job["state"] = "cancelled"
            else:
                job.update(state="error", error="队列中找不到该任务，请检查后端状态。")
        job["elapsed"] = round(time.time() - job["start"])
        self.clean(job["id"])

    async def status(self, request):
        if self.proc and self.proc.returncode is not None:
            self.ready, self.problem = False, "ComfyUI 已停止，请查看终端日志。"
        if self.ready:
            async with self.lock:
                await self.poll()
        live = self.is_busy()
        clips = [] if not self.endpoint else [p.name for p in output_files(self.data)
                 if not live or not p.name.startswith("MAGI2_" + self.active["id"] + "_")][:20]
        lang = request_lang(request)
        task = self.active.copy() if self.active else None
        if task and task.get("error"):
            task["error"] = localize(task["error"], lang)
        gpu = dict(self.gpu)
        if not self.endpoint:
            gpu["name"] = localize(gpu["name"], lang)
        return web.json_response(dict(ready=self.ready, problem=localize(self.problem, lang), gpu=gpu,
                                      pack=localize(self.pack, lang), lang=lang,
                                      examples=EXAMPLES_EN if lang == "en" else EXAMPLES,
                                      modes=MODES_EN if lang == "en" else MODES, task=task, clips=clips,
                                      suggested={m: recommend(self.gpu, m) for m in MODES}))

    def is_busy(self):
        return bool(self.active and self.active["state"] in ("waiting", "running", "cancelling"))

    async def generate(self, request):
        if not self.ready:
            return web.json_response({"error": localize("推理服务尚未就绪", request_lang(request))}, status=503)
        async with self.lock:
            await self.poll()
            if self.is_busy():
                return web.json_response({"error": localize("已有视频任务，请等它完成。", request_lang(request))}, status=409)
            key = uuid.uuid4()
            try:
                opt, media = await receive(request, self.data, key.hex)
                graph = graph_for(self.node, opt, media, key.hex)
                try:
                    result = await self.request("/prompt", {"prompt": graph, "prompt_id": str(key)})
                except (ClientError, asyncio.TimeoutError):
                    # An uncertain response may follow a successful submission. Reconcile by ID.
                    self.active = dict(id=key.hex, state="waiting", start=time.time())
                    raise
                if result.get("prompt_id") != str(key):
                    raise ValueError("后端没有确认该任务，请核对 ComfyUI 版本")
            except Exception:
                if not self.active or self.active["id"] != key.hex:
                    self.clean(key.hex)
                raise
            self.active = dict(id=key.hex, state="waiting", start=time.time(), seed=opt["seed"])
            return web.json_response(self.active, status=202)

    async def cancel(self, request):
        job = request.match_info["job"]
        async with self.lock:
            if not ID.fullmatch(job) or not self.is_busy() or self.active["id"] != job:
                raise web.HTTPNotFound()
            result = await self.request("/api/jobs/" + str(uuid.UUID(hex=job)) + "/cancel", {})
            if result.get("cancelled"):
                self.active["state"] = "cancelling"
            return web.json_response(result)

    async def clip(self, request):
        name = request.match_info["file"]
        path = self.data / "output" / "video" / name
        if not VIDEO.fullmatch(name) or path.is_symlink() or not path.is_file():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Content-Type": "video/mp4"})


def announce(message):
    """aiohttp calls this after the listening socket has been bound."""
    print(message, flush=True)
    if os.environ.get("MAGI_OPEN_BROWSER") == "1" and not os.environ.get("MAGI_NO_BROWSER"):
        import webbrowser
        with contextlib.suppress(OSError, webbrowser.Error):
            webbrowser.open("http://127.0.0.1:6006/")


def run(root, pack, gpu, public):
    validate(NODE)
    for name in ("user", "input", "output", "scratch"):
        (DATA / name).mkdir(parents=True, exist_ok=True)
    for lang in ("zh", "en"):
        install_graphs(NODE, DATA / "user", gpu, lang)
    password = None
    if public:
        path = DATA / "panel.password"
        if not path.exists():
            with path.open("x") as f:
                os.fchmod(f.fileno(), 0o600)
                f.write(secrets.token_urlsafe(24) + "\n")
        if path.is_symlink() or path.stat().st_mode & 0o077:
            raise ValueError("请确认面板密码文件是独立文件，权限为 600 / Use a regular password file with mode 600.")
        password = path.read_text().strip()
        if len(password) < 16 or not password.isascii():
            raise ValueError("面板密码需至少 16 位 ASCII 字符 / Use at least 16 ASCII characters.")
        print(f"请限制访问 IP 并通过 HTTPS 打开面板。用户名 magi，密码文件 / Use an IP allowlist and HTTPS. Login as magi. Password file: {path}")
    cmd = [sys.executable, "main.py", "--listen", "127.0.0.1", "--port", "8188", "--disable-auto-launch",
           "--offline", "--disable-metadata", "--models-directory", str(root),
           "--user-directory", str(DATA/"user"), "--input-directory", str(DATA/"input"),
           "--output-directory", str(DATA/"output"), "--temp-directory", str(DATA/"scratch")]
    studio = Studio(DATA, NODE, gpu, pack, command=cmd, password=password)
    web.run_app(studio.app(), host="0.0.0.0" if public else "127.0.0.1", port=6006, access_log=None, print=announce)


if __name__ == "__main__":
    if sys.argv[1:] != ["--preview"]:
        raise SystemExit("本地只读预览用 python studio.py --preview，实际部署请用 bash start.sh / Use --preview for a UI preview or bash start.sh for generation.")
    web.run_app(Studio(DATA, NODE, {"name":"未连接 GPU", "vram":0, "free":0, "ram":0},
                       "预览", endpoint=None).app(), host="127.0.0.1", port=6006, access_log=None, print=announce)
