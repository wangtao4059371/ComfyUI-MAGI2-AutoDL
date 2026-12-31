"""No model download, no GPU allocation. Run extended checks with a local MAGI_NODE path."""
import asyncio
import hashlib
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
import uuid
from unittest.mock import patch

import deploy
import pipeline as wf

try:
    import aiohttp
    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer
    from studio import Studio
except ModuleNotFoundError as exc:
    if exc.name != "aiohttp":
        raise
    aiohttp = None

NODE = Path(os.environ.get("MAGI_NODE", deploy.NODE))
WITH_NODE = (NODE / "workflows" / "api" / "magi2_home_t2v_api.json").is_file()
GPU = {"name":"Offline", "vram":32, "free":31, "ram":64}
HEADER = {"X-Magi-Panel": "video"}


class Offline(unittest.TestCase):
    def test_catalog(self):
        for pack in deploy.PACKS:
            keys = deploy.keys(pack)
            self.assertIn("sound", keys)
            for key in keys:
                info = deploy.FILES[key]
                self.assertRegex(info["sha256"], r"^[0-9a-f]{64}$")
                self.assertRegex(info["revision"], r"^[0-9a-f]{40}$")
                self.assertGreater(info["size"], 100_000_000)
                if pack == "split":
                    self.assertTrue(info["public"].startswith("/.autodl/"))
            self.assertLess(sum(deploy.FILES[k]["size"] for k in keys), 340_000_000_000)

    def test_auto_and_verify(self):
        fixture = {k:dict(v, size=3, public=None, sha256=hashlib.sha256(b"abc").hexdigest())
                   for k,v in deploy.FILES.items()}
        with tempfile.TemporaryDirectory() as td, patch.object(deploy, "FILES", fixture):
            root = Path(td)
            self.assertEqual(deploy.plan("auto", root)[0], "mix")
            for k in deploy.keys("split"):
                dest = deploy.dest(fixture[k], root)
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.write_bytes(b"abc")
            pack, paths = deploy.plan("auto", root)
            self.assertEqual(pack, "split")
            models = deploy.prepare(pack, paths, root)
            self.assertEqual((models/"magi2"/"ear_vae.pyt").read_bytes(), b"abc")
            deploy.prepare(pack, paths, root)
            dest.write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"SHA-256"):
                deploy.prepare(pack, paths, root, force=True)
            dest.write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError,"大小|file size"):
                deploy.plan("split", root)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p/"file").write_text("keep")
            with self.assertRaises(ValueError):
                deploy.link(p/"source", p/"file")
            self.assertEqual((p/"file").read_text(), "keep")

    def test_public_mapping(self):
        # Simulate the Linux AutoDL mount regardless of the test host.
        with tempfile.TemporaryDirectory() as td, patch.object(deploy, "WINDOWS", False):
            base=Path(td)
            public=base/"unused-name"
            public.write_bytes(b"abc")
            entry=dict(name="example", folder="magi2",size=3,public=str(public))
            self.assertEqual(deploy.locate(entry,base,{}),public)
            with self.assertRaises(ValueError):
                deploy.locate(entry,base,{"example":"../forbidden"})
            self.assertEqual(deploy.locate(entry,base,{"example":str(public)}),public)

    def test_localized_plan(self):
        for language, line in (("zh", "缺少"), ("en", "Missing")):
            with patch.dict(os.environ, MAGI_LANG=language), redirect_stdout(io.StringIO()) as out:
                path_map={k: None for k in deploy.keys("mix")}
                self.assertGreater(deploy.report("mix",path_map), 133_000_000_000)
            self.assertIn(line,out.getvalue())

    def test_modes_match(self):
        self.assertEqual(set(wf.MODES),set(wf.MODES_EN))
        self.assertEqual(set(wf.TITLES),set(wf.TITLES_EN))
        for mode in wf.MODES:
            self.assertNotEqual(wf.EXAMPLES[mode], wf.EXAMPLES_EN[mode])
        en=wf.parse(dict(mode="references",prompt="A little boat."), lang="en")
        self.assertTrue(en["prompt"].startswith("Follow the motion of ref_1."))

    def test_presets(self):
        self.assertEqual(wf.recommend(GPU), "512p")
        self.assertEqual(wf.recommend(GPU,"references"), "368p")
        self.assertEqual(wf.recommend(dict(GPU,free=22)), "480p")
        self.assertEqual(wf.recommend(dict(GPU,free=80,vram=96)), "720p")
        self.assertEqual(wf.recommend(dict(GPU,ram=21)), "368p")

    def test_no_stills(self):
        for field, value in (("seconds","0"), ("mode","t2i"), ("prompt"," "), ("fps","nan"),
                             ("seed","-1"), ("ratio","square"), ("size","4k")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                wf.parse({"prompt":"天色渐亮。",field:value})
        p = wf.parse({"mode":"references","prompt":"舞者","ratio":"tall","size":"720p"})
        self.assertIn("ref_1",p["prompt"])
        self.assertEqual((p["width"],p["height"]), (720,1280))

    @unittest.skipUnless(WITH_NODE, "Needs the pinned Mamad package")
    def test_bilingual_graphs(self):
        with tempfile.TemporaryDirectory() as td:
            wf.install_graphs(NODE,td,GPU)
            wf.install_graphs(NODE,td,GPU,"en")
            root=Path(td)/"default"/"workflows"/"MAGI-2"
            self.assertEqual(len(list(root.rglob("*.json"))),6)
            for mode,label in wf.MODES_EN.items():
                data=json.loads((root/"English"/(label+".json")).read_text(encoding="utf8"))
                cn=json.loads((root/(wf.MODES[mode]+".json")).read_text(encoding="utf8"))
                self.assertEqual(data["links"],cn["links"])
                encoder=next(n for n in data["nodes"] if n["type"]=="MAGI2HomeTextEncode")
                self.assertEqual(encoder["widgets_values"][1],wf.EXAMPLES_EN[mode])

    @unittest.skipUnless(WITH_NODE,"Needs the pinned Mamad package")
    def test_pinned_video_templates(self):
        wf.validate(NODE)
        with tempfile.TemporaryDirectory() as td:
            wf.install_graphs(NODE, td, GPU)
            files = list(Path(td).rglob("*.json"))
            self.assertEqual(len(files),3)
            files[0].write_text("custom")
            wf.install_graphs(NODE, td, GPU)
            self.assertEqual(files[0].read_text(), "custom")
        for mode in wf.MODES:
            media = {"first_frame":"start.png","references":"ref.mp4","t2v":None}[mode]
            for size in wf.SIZES:
                for ratio in ("tall","wide"):
                    data=wf.parse(dict(mode=mode,size=size,ratio=ratio,prompt="雷声",seed="7"))
                    g=wf.graph_for(NODE,data,media,"a"*32)
                    ids=wf.check_chain(g)
                    self.assertNotIn("SaveImage",ids)
                    z=g[ids["MAGI2HomeEmptyLatent"]]["inputs"]
                    self.assertEqual(z["width"],data["width"])
                    self.assertEqual(z["seconds"],5)
                    self.assertEqual(g[ids["MAGI2HomeKSampler"]]["inputs"]["seed"],7)
                    self.assertEqual(g[ids["SaveVideo"]]["inputs"]["format"],"mp4")
            if media:
                with self.assertRaises(ValueError):
                    wf.graph_for(NODE, data, "../"+media,"a"*32)
            g[ids["CreateVideo"]]["inputs"].pop("audio")
            with self.assertRaises(ValueError):
                wf.check_chain(g)


@unittest.skipUnless(aiohttp and WITH_NODE, "需要 aiohttp 与 Mamad 模板")
class VideoAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        (self.root/"input").mkdir()
        (self.root/"output"/"video").mkdir(parents=True)
        self.pid=None
        self.history={}
        async def backend(req):
            path=req.path
            if path.startswith("/object_info/"):
                return web.json_response({path.split("/")[-1]:{}})
            if path=="/prompt":
                item=await req.json()
                self.pid=item["prompt_id"]
                self.graph=item["prompt"]
                wf.check_chain(self.graph)
                return web.json_response({"prompt_id":self.pid})
            if path=="/queue":
                return web.json_response({"queue_running":[[1,self.pid]] if self.pid else []})
            if path.startswith("/history/"):
                return web.json_response(self.history)
            if path=="/api/jobs/"+str(self.pid)+"/cancel":
                self.pid=None
                return web.json_response({"cancelled":True})
            if path=="/system_stats":
                return web.json_response({})
            raise web.HTTPNotFound()
        app=web.Application()
        app.router.add_route("*","/{rest:.*}",backend)
        self.engine=TestServer(app)
        await self.engine.start_server()
        self.s=Studio(self.root,NODE,GPU,"split",str(self.engine.make_url("/")).rstrip("/"))
        self.c=TestClient(TestServer(self.s.app()))
        await self.c.start_server()
        for _ in range(150):
            if self.s.ready:
                break
            await asyncio.sleep(.01)
        self.assertTrue(self.s.ready)

    async def asyncTearDown(self):
        await self.c.close()
        await self.engine.close()
        self.temp.cleanup()

    async def post(self,mode="t2v",suffix=None,content=b""):
        form=aiohttp.FormData()
        form.add_field("params",json.dumps({"mode":mode,"prompt":"江面微风"}),content_type="text/plain")
        if suffix:
            form.add_field("media",content,filename="sample"+suffix)
        return await self.c.post("/generate",data=form,headers=HEADER)

    async def test_generate(self):
        self.assertEqual((await self.c.post("/generate")).status,403)
        r=await self.post()
        task=await r.json()
        self.assertEqual(r.status,202,task)
        self.assertEqual(uuid.UUID(self.pid).hex,task["id"])
        self.assertEqual((await self.post()).status,409)
        self.assertEqual((await (await self.c.get("/status")).json())["task"]["state"],"running")
        name="MAGI2_"+task["id"]+"_00001_.mp4"
        (self.root/"output"/"video"/name).write_bytes(b"fixture")
        self.history[self.pid]={"status":{"completed":True,"status_str":"success"}}
        body=await (await self.c.get("/status")).json()
        self.assertEqual(body["task"]["state"],"done")
        self.assertEqual(body["clips"],[name])
        self.assertEqual(await (await self.c.get("/clips/"+name)).read(),b"fixture")
        self.assertEqual((await self.c.get("/clips/unrelated.mp4")).status,404)

    async def test_request_language_isolation(self):
        self.s.active={"state":"error","error":"未找到输出 MP4，请检查数据盘。"}
        headers={"X-Magi-Lang":"en"}
        en=await (await self.c.get("/status", headers=headers)).json()
        cn=await (await self.c.get("/status")).json()
        self.assertEqual(en["examples"],wf.EXAMPLES_EN)
        self.assertIn("No output MP4",en["task"]["error"])
        self.assertEqual(cn["examples"],wf.EXAMPLES)
        self.assertIn("未找到",cn["task"]["error"])
        self.s.ready=False
        r=await self.c.post("/generate", headers={**HEADER,**headers})
        self.assertEqual(r.status,503)
        self.assertIn("not ready",(await r.json())["error"])

    async def test_preview_never_submits(self):
        self.s.ready = False
        self.assertEqual((await self.post()).status,503)
        self.assertIsNone(self.pid)

    async def test_cancel_and_auth(self):
        task=await (await self.post()).json()
        self.assertEqual((await self.c.post("/cancel/"+"0"*32,headers=HEADER)).status,404)
        r=await self.c.post("/cancel/"+task["id"],headers=HEADER)
        self.assertTrue((await r.json())["cancelled"])
        for _ in range(3):
            body=await (await self.c.get("/status")).json()
        self.assertEqual(body["task"]["state"],"cancelled")
        self.s.password=uuid.uuid4().hex
        self.assertEqual((await self.c.get("/status")).status,401)
        auth=aiohttp.BasicAuth("magi",self.s.password)
        self.assertEqual((await self.c.get("/status",auth=auth)).status,200)

    async def test_uploaded_first_frame(self):
        from PIL import Image
        for args in [("t2v",".txt",b"wrong"), ("first_frame",), ("first_frame",".png",b"broken")]:
            self.assertEqual((await self.post(*args)).status,400)
        self.assertFalse(list((self.root/"input").iterdir()))
        with io.BytesIO() as buf:
            Image.new("RGB",(8,8)).save(buf,format="PNG")
            r=await self.post("first_frame",".png",buf.getvalue())
        self.assertEqual(r.status,202,await r.text())
        name=next(n["inputs"]["image"] for n in self.graph.values() if n["class_type"]=="LoadImage")
        self.assertTrue((self.root/"input"/name).exists())
        self.history[self.pid]={"status":{"status_str":"error","messages":[["execution_error",{"exception_message":"CUDA out of memory"}]]}}
        task=(await (await self.c.get("/status")).json())["task"]
        self.assertIn("显存",task["error"])
        self.assertFalse((self.root/"input"/name).exists())

    async def test_reference_clip(self):
        import av
        with io.BytesIO() as buf:
            with av.open(buf,"w",format="mp4") as f:
                stream=f.add_stream("mpeg4",rate=4)
                stream.width=32
                stream.height=32
                for _ in range(12):
                    frame=av.VideoFrame(32,32,"yuv420p")
                    for plane in frame.planes:
                        plane.update(bytes(plane.buffer_size))
                    for pkt in stream.encode(frame):
                        f.mux(pkt)
                for pkt in stream.encode():
                    f.mux(pkt)
            r=await self.post("references",".mp4",buf.getvalue())
        self.assertEqual(r.status,202,await r.text())
        self.assertIn("MAGI2HomeEncodeReferences",wf.check_chain(self.graph))


if __name__ == "__main__":
    unittest.main()
