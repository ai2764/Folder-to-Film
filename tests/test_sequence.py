import tempfile, unittest, shutil, json
from pathlib import Path
from PIL import Image
from unittest.mock import patch
import film


class Sequence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.out = self.d / "output"
        self.out.mkdir()
        for n, text in [
            (3, "Sam says “Stop now!”"),
            (1, "Sam watches"),
            (7, "The lights flash"),
        ]:
            Image.new("RGB", (32, 24), (33, 50, n)).save(self.d / f"{n:02d}_{text}.png")

    def collect(self, ends):
        class Mock:
            def call(_, m, spec, validate):
                self.assertEqual(len(m[0]["content"]), 7)
                c = {
                    "shots": [{"last": e, "camera": "Follow the action."} for e in ends]
                }
                validate(c)
                return c

        return film.split_story(film.scan(self.d), self.out, Mock(), "Film it")

    def test_order(self):
        x = self.collect([1, 3])
        self.assertEqual([len(s.paths) for s in x], [1, 2])
        self.assertEqual(x[1].line, "Stop now!")

    def test_coverage(self):
        for ends in [[0], [3, 2], [2], [1, 1], [4]]:
            with self.assertRaises(ValueError):
                self.collect(ends)

    def test_duplicate(self):
        Image.new("RGB", (16, 16)).save(self.d / "1_Retry.png")
        with self.assertRaises(ValueError):
            film.scan(self.d)

    def test_single_without_character_sheet(self):
        shot = self.collect([1, 3])[0]
        shot.frames = 90
        graph, uploads = film.workflow(
            shot, {"motion": "Drift", "sound": "Wind"}, {}, "test"
        )
        inputs = graph["136"]["inputs"]
        images = [k for k, v in graph.items() if v["class_type"] == "LoadImage"]
        self.assertEqual(images, list(uploads))
        self.assertEqual(inputs["ref_images.ref_image_0"], [images[0], 0])
        self.assertNotIn("ref_images.ref_image_1", inputs)

    def test_single(self):
        s = self.collect([1, 3])[0]
        s.frames = 90
        (self.d / "references").mkdir()
        Image.new("RGB", (16, 16)).save(self.d / "references/Sam.png")
        graph, files = film.workflow(
            s, {"motion": "Open", "sound": "wind"}, film.cast(self.d), "abc"
        )
        p = json.loads(graph["136"]["inputs"]["prompt"])["subject_definitions"]
        self.assertIn("<Picture 2> defines the identity of Sam", p)
        self.assertNotIn("ending composition", p)

    def test_reject(self):
        for t in [
            "...",
            "Finalize JSON with render_h3 arguments",
            "Inspect the layout images for shot",
        ]:
            with self.assertRaises(ValueError):
                film.validate_directions(
                    dict(
                        opening=t,
                        middle="She turns back.",
                        ending="She looks up.",
                        sound="Wind",
                    )
                )

    def test_three(self):
        s = self.collect([3])[0]

        class Mock:
            def call(_, messages, tool, validate):
                x = dict(
                    opening="A train moves.",
                    middle="He looks up.",
                    ending="The train stops.",
                    sound="Wind",
                    duration_seconds=4,
                )
                validate(x)
                return x

        c = film.direct(s, "", self.out, Mock(), "Film it", {})
        self.assertIn("<Picture 2>", c["motion"])
        self.assertIn("<Picture 3>", c["motion"])
        self.assertEqual(c["line"], "Stop now!")

    def test_long_story(self):
        for n in range(10, 22):
            Image.new("RGB", (30, 30)).save(self.d / f"{n}_More.png")

        class Mock:
            def call(_, messages, tool, validate):
                count = (len(messages[0]["content"]) - 1) // 2
                c = {
                    "shots": [
                        {"last": j, "camera": "Follow."} for j in range(1, count + 1)
                    ]
                }
                validate(c)
                return c

        shots = film.split_story(film.scan(self.d), self.out, Mock(), "Film it")
        self.assertEqual(len(shots), 15)

    def test_last_group_is_reconsidered_across_windows(self):
        for n in range(10, 22):
            Image.new("RGB", (30, 30)).save(self.d / f"{n}_Image {n}.png")
        frames = film.scan(self.d)
        windows = []

        class Mock:
            def call(_, messages, tool, validate):
                texts = [p["text"].split("Rough idea: ")[1]
                         for p in messages[0]["content"][1:] if p["type"] == "text"]
                windows.append(texts)
                ends = [1, 2, 3, 4, 5, 6, 7, 9] if len(windows) == 1 else [3, 6, 8]
                result = {"shots": [{"last": n, "camera": "Track forward."} for n in ends]}
                validate(result)
                return result

        shots = film.split_story(frames, self.out, Mock(), "Film it")
        self.assertEqual(windows, [[x.text for x in frames[:9]], [x.text for x in frames[7:]]])
        self.assertEqual(shots[7].paths, [x.paths[0] for x in frames[7:10]])
        self.assertEqual([p for s in shots for p in s.paths], [x.paths[0] for x in frames])
