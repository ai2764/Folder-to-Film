import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import film
from provider import Provider


class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "My film 测试"
        self.folder.mkdir()
        self.line = "4.46s. Alex turns. Alex asks “Where are you？”"
        for side in "BA":
            self.frame("12_" + side, self.line)
            self.frame("03_" + side, "3s. Clouds drift. No dialogue.")
        env = patch.dict(os.environ, {}, clear=False)
        env.start()
        self.addCleanup(env.stop)
        for k in [
            "OPENAI_API_KEY",
            "OPENAI_BASE_URL",
            "OPENAI_MODEL",
            "FTF_KEY_ENV",
            "COMFY_URL",
        ]:
            os.environ.pop(k, None)
        self.config = self.root / "settings.json"
        self.config.write_text("{}")

    def frame(self, prefix, text):
        Image.new("RGB", (16, 16)).save(self.folder / (prefix + "_" + text + ".png"))

    def test_inputs(self):
        a, b = film.scan(self.folder)
        self.assertEqual([a.number, b.number], ["03", "12"])
        self.assertEqual((b.frames, b.speaker, b.line), (107, "Alex", "Where are you?"))
        with patch("requests.post") as post, patch("requests.get") as get:
            film.make_film(self.folder, check=True, config=self.config)
            post.assert_not_called()
            get.assert_not_called()

    def test_invalid(self):
        self.frame("04_A", "2s. Water.")
        self.frame("12_A", "2s. Other.")
        self.frame("07_B", "2s. Left.")
        self.frame("07_A", "2s. Right.")
        with self.assertRaises(ValueError) as e:
            film.scan(self.folder)
        for word in ["Missing", "Duplicate", "conflicting"]:
            self.assertIn(word, str(e.exception))

    def test_cast_and_endpoints(self):
        _, s = film.scan(self.folder)
        Image.new("RGB", (16, 16)).save(self.folder / "identity.png")
        import wave

        with wave.open(str(self.folder / "actor.wav"), "wb") as w:
            w.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            w.writeframes(bytes(48000))
        film.save(
            self.folder / "cast.json",
            {"Alex": dict(image="identity.png", voice="actor.wav")},
        )
        people = film.cast(self.folder)
        g, items = film.workflow(
            s, dict(motion="Turn. <LINE>", sound="Water"), people, "test"
        )
        h = g[film.node(g, "MiniMaxH3ReferenceToVideo")]["inputs"]
        self.assertIn("ref_images.ref_image_2", h)
        self.assertIn("ref_audios.ref_audio_0", h)
        self.assertNotIn("first_frame", h)
        self.assertEqual(len(items), 4)
        self.assertIn("<d>[English] Where are you?</d>", h["prompt"])
        self.assertNotIn("<LINE>", h["prompt"])
        self.assertEqual(g["123"]["inputs"]["sampler_name"], "lcm")
        self.assertEqual(len(g["124"]["inputs"]["sigmas"].split(",")), 7)
        self.assertEqual(
            g["131"]["inputs"]["lora_name"], "pika_h3_flex_ref2va_v1_bf16.safetensors"
        )
        self.assertEqual(g["131"]["inputs"]["strength_model"], 1)
        self.assertNotIn("ref_images.ref_image_2", film.pika_graph()["136"]["inputs"])

    def test_fixed_only(self):
        for option in ("workflow", "weights", "graph"):
            film.save(self.config, {option: "other"})
            with self.assertRaisesRegex(ValueError, "Unknown"):
                film.settings(self.config)

    def test_outside_cast(self):
        film.save(self.folder / "cast.json", {"Alex": dict(image="../settings.json")})
        with self.assertRaisesRegex(ValueError, "outside"):
            film.cast(self.folder)

    def server(self, status=200):
        records = []
        folder = self.folder.name

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                records.append((self.path, self.headers.get("Authorization"), req))
                visual = isinstance(req["messages"][0]["content"], list)
                name = "render_h3" if visual else "make_film"
                args = (
                    dict(opening="A", middle="B", ending="C", sound="Wind")
                    if visual
                    else dict(folder=folder, order=["03", "12"])
                )
                if visual and "duration_seconds" in json.dumps(req):
                    args["duration_seconds"] = 4.5
                if "tools" in req:
                    msg = dict(
                        tool_calls=[
                            dict(
                                type="function",
                                function=dict(name=name, arguments=json.dumps(args)),
                            )
                        ]
                    )
                else:
                    msg = dict(content=json.dumps(args))
                data = json.dumps(dict(choices=[dict(message=msg)])).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(data)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        os.environ.update(
            OPENAI_BASE_URL=f"http://127.0.0.1:{server.server_port}/proxy/v1/",
            OPENAI_API_KEY="test-bearer-abc",
            OPENAI_MODEL="any-vision",
        )
        return records

    def exercise(self, mode):
        records = self.server()
        result = film.make_film(
            self.folder, config=self.config, mode=mode, plan_only=True
        )
        self.assertEqual(len(records), 3)
        for path, auth, req in records:
            self.assertEqual(
                (path, auth, req["model"]),
                ("/proxy/v1/chat/completions", "Bearer test-bearer-abc", "any-vision"),
            )
            self.assertEqual("tools" in req, mode == "tools")
            self.assertNotIn("chat_template_kwargs", req)
        parts = records[1][2]["messages"][0]["content"]
        imgs = [v["image_url"]["url"] for v in parts if v["type"] == "image_url"]
        self.assertEqual(len(imgs), 2)
        self.assertTrue(all(x.startswith("data:image/png;base64,") for x in imgs))
        self.assertEqual(film.load(result)[1]["speaker"], "Alex")
        for number in ("03", "12"):
            folder = result.parent / number
            graph = film.load(folder / "plan.json")
            field = graph[film.node(graph, "MiniMaxH3ReferenceToVideo")]["inputs"]["prompt"]
            self.assertEqual(film.load(folder / "prompt.json"), json.loads(field))
        shot = film.load(result.parent / "12" / "prompt.json")
        self.assertIn("Where are you?", shot["detailed_description"])
        self.assertNotIn("<LINE>", shot["detailed_description"])
        for p in result.parent.rglob("*.json"):
            self.assertNotIn(os.environ["OPENAI_API_KEY"], p.read_text(encoding="utf8"))
        film.make_film(self.folder, config=self.config, mode=mode, plan_only=True)
        self.assertEqual(len(records), 3)

    def test_references_both_stages(self):
        import base64
        import wave

        records = self.server()
        d = self.folder / "references"
        d.mkdir()
        img = d / "alex.png"
        Image.new("RGB", (9, 9), "red").save(img)
        Image.new("RGB", (9, 9), "blue").save(d / "Al.png")
        with wave.open(str(d / "Alex.wav"), "wb") as w:
            w.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            w.writeframes(bytes(48000))
        folder = film.make_film(self.folder, config=self.config, plan_only=True).parent

        def images(index):
            return [
                base64.b64decode(x["image_url"]["url"].split(",")[1])
                for x in records[index][2]["messages"][0]["content"]
                if x["type"] == "image_url"
            ]

        self.assertEqual(len(images(1)), 2)
        self.assertEqual(len(images(2)), 3)
        self.assertEqual(images(2)[-1], img.read_bytes())
        g = film.load(folder / "12" / "plan.json")
        node = g["136"]["inputs"]
        self.assertIn("ref_audios.ref_audio_0", node)
        self.assertNotIn("ref_images.ref_image_3", node)
        self.assertIn(
            film.digest(img.read_bytes())[:24],
            g[node["ref_images.ref_image_2"][0]]["inputs"]["image"],
        )
        self.assertNotIn("Alex.wav", str(records))
        Image.new("RGB", (9, 9), "green").save(img)
        other = film.make_film(self.folder, config=self.config, plan_only=True).parent
        self.assertNotEqual(other, folder)

    def test_ambiguous_sheets(self):
        d = self.folder / "references"
        d.mkdir()
        for suffix in ["jpg", "png"]:
            Image.new("RGB", (16, 16)).save(d / ("Alex." + suffix))
        with self.assertRaisesRegex(ValueError, "Duplicate image"):
            film.cast(self.folder)

    def short_names(self):
        for p in self.folder.glob("12_*.png"):
            p.rename(p.with_name(p.name.replace("4.46s. ", "")))

    def test_agent_timing(self):
        self.short_names()
        shots = film.scan(self.folder)
        self.assertIsNone(shots[1].frames)
        with patch("requests.post") as post, patch("requests.get") as get:
            film.make_film(self.folder, check=True, config=self.config)
            post.assert_not_called()
            get.assert_not_called()
        calls = self.server()
        for mode in ("tools", "json"):
            path = film.make_film(
                self.folder, plan_only=True, config=self.config, mode=mode
            )
            self.assertEqual(len(calls), 3)
            fixed, auto = film.load(path)
            self.assertIsNone(fixed["estimated_seconds"])
            self.assertEqual(fixed["frames"], 73)
            self.assertEqual(auto["estimated_seconds"], 4.5)
            self.assertEqual(auto["frames"], 107)
            self.assertEqual(auto["seconds"], round(107 / 24, 3))
            settings = film.load(path.parent / "12" / "plan.json")["136"]["inputs"]
            self.assertEqual(settings["length"], 107)
            self.assertIn("4.46s", settings["prompt"])
            self.assertEqual(settings["prompt"].count("Where are you?"), 1)
            self.assertNotIn("duration_seconds", json.dumps(calls[1][2]))
            self.assertIn("duration_seconds", json.dumps(calls[2][2]))
            film.make_film(self.folder, plan_only=True, config=self.config, mode=mode)
            self.assertEqual(len(calls), 3)
            calls.clear()

    def test_timing_range(self):
        for x in (None, False, True, "3.0", -1, 0, 99, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                film.duration_frames(x)
        self.assertEqual(film.duration_frames(1), 22)
        self.assertEqual(film.duration_frames(15), 362)
        self.assertEqual(film.duration_frames(4.46), 107)

    def test_agent_timing_in_render_path(self):
        self.short_names()
        self.server()
        with (
            patch("film.preflight"),
            patch("film.render_h3", return_value=self.root / "test.mp4") as submit,
            patch("film.assemble") as join,
        ):
            film.make_film(self.folder, config=self.config)
        self.assertEqual(submit.call_count, 2)
        pair, graph = submit.call_args.args[:2]
        self.assertEqual(pair.frames, 107)
        self.assertEqual(graph["136"]["inputs"]["length"], 107)
        self.assertEqual([s.frames for s in join.call_args.args[1]], [73, 107])

    def test_release_order(self):
        self.short_names()
        self.server()
        events = []
        def release(provider):
            self.assertTrue(list(self.root.rglob("directions.json")))
            self.assertEqual(len(list(self.root.rglob("plan.json"))), 2)
            events.append("release")
            return "released"
        with (
            patch("film.preflight"),
            patch("bridge.unload_lm",side_effect=release),
            patch("film.render_h3", side_effect=lambda *args: events.append("render")),
            patch("film.assemble"),
        ):
            film.make_film(self.folder,config=self.config,unload_lm=True,plan_only=True)
            self.assertFalse(events)
            film.make_film(self.folder,config=self.config,unload_lm=True)
            self.assertEqual(events,["release","render","render"])

    def test_unload_failure_stops_submission(self):
        self.short_names()
        self.server()
        with (
            patch("film.preflight"),
            patch("bridge.unload_lm",side_effect=RuntimeError('timeout')),
            patch("film.render_h3") as submit,
            self.assertRaises(RuntimeError),
        ):
            film.make_film(self.folder,config=self.config,unload_lm=True)
        submit.assert_not_called()

    def test_compatible_tools(self):
        self.exercise("tools")

    def test_compatible_json(self):
        self.exercise("json")

    def test_401(self):
        records = self.server(401)
        with self.assertRaisesRegex(RuntimeError, "HTTP 401"):
            film.make_film(self.folder, config=self.config, plan_only=True)
        self.assertEqual(len(records), 1)

    def test_endpoint(self):
        u = "http://localhost:1234/v1/chat/completions"
        self.assertEqual(Provider(u, "example").url, u)
        with self.assertRaises(ValueError):
            Provider("http://localhost/v1?token=bad", "example")

    def test_reject_wrong_tool(self):
        mock = {
            "choices": [
                {
                    "message": {
                        "tool_calls": [
                            {"function": {"name": "unexpected", "arguments": "{}"}}
                        ]
                    }
                }
            ]
        }
        with patch("requests.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = mock
            with self.assertRaisesRegex(ValueError, "Three invalid"):
                film.director(
                    self.folder,
                    film.scan(self.folder),
                    self.root,
                    "Film",
                    Provider("http://localhost/v1", "test", key_env=""),
                )
            self.assertEqual(post.call_count, 3)


if __name__ == "__main__":
    unittest.main()
