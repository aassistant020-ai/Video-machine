import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from make_rocky_video import ROCKY_LOCK, STYLE_3D, clip_filter, placeholder_image, scene_prompt
from validation import validate_story

def scene(**kw):
    d = {"narration_bn": "রকি বনে গেল আর বন্ধুকে সাহায্য করল", "type": "hero",
         "hero": "stand", "shot": "wide", "effect": "none", "camera": "push_in",
         "image_prompt_en": "Rocky crosses a rope bridge over a glowing river at sunset"}
    d.update(kw); return d

class TestRocky3DCartoon(unittest.TestCase):
    def test_rocky_locked_every_scene(self):
        for kind in ("hero", "action", "world"):
            p = scene_prompt(scene(type=kind), 1, 8)
            self.assertIn("olive green utility jacket", p)
            self.assertIn("brass compass", p)
            self.assertIn("chibi 3D cartoon", p)
    def test_style_not_photo_not_2d(self):
        p = scene_prompt(scene(), 0, 8)
        self.assertIn("Pixar-style 3D", p)
        self.assertIn("NOT a photograph", p)
        self.assertIn("NOT 2D", p)
        self.assertNotIn("empty uninhabited", p)
    def test_world_capped_hero_majority(self):
        d = validate_story({"title_bn": "t", "scenes": [scene(type="world") for _ in range(8)]})
        types = [s["type"] for s in d["scenes"]]
        self.assertLessEqual(types.count("world"), 2)
        self.assertGreaterEqual(types.count("hero"), 6)
    def test_camera_filters(self):
        for cam in ("push_in", "pull_out", "pan_left", "pan_right"):
            self.assertIn("zoompan", clip_filter(cam, "none", 144))
        self.assertIn("sin", clip_filter("push_in", "shake", 144))
        self.assertIn("fade", clip_filter("push_in", "flash", 144))
    def test_placeholder_never_fails(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "x.jpg")
            placeholder_image(scene(), p, 1)
            self.assertGreater(os.path.getsize(p), 3000)
    def test_no_watermark_strip_no_secret(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        src = open(os.path.join(root, "make_rocky_video.py")).read()
        self.assertNotIn("crop", src.split("def placeholder")[0].lower().replace("cover-crop", ""))
        for bad in ("sk-", "ghp_", "AIza"):
            self.assertNotIn(bad, src)

if __name__ == "__main__":
    unittest.main()

class TestSixtySecondTarget(unittest.TestCase):
    def test_target_total_holds_to_59_never_cuts_voice(self):
        from rocky3d_plan import TARGET_SECONDS, target_total, build_plan
        self.assertEqual(TARGET_SECONDS, 59.0)
        self.assertEqual(target_total(45), 59.0)      # short voice -> scene hold
        self.assertEqual(target_total(58), 59.0)
        self.assertAlmostEqual(target_total(62), 62.6)  # long voice never cut
        plan = build_plan({"title_bn": "t", "scenes": [scene() for _ in range(8)]}, target_total(45))
        self.assertAlmostEqual(plan["total_duration"], 59.0)
        self.assertAlmostEqual(sum(s["duration"] for s in plan["scenes"]), 59.0, places=2)
    def test_story_prompt_asks_58_60s(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "story3.py")).read()
        self.assertIn("125 to 140 words", src)
        self.assertIn("58 to 60 seconds", src)
