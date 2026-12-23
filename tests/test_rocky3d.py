import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rocky3d_plan import build_plan, detect_action, detect_set

def scene(prompt, **kw):
    d = {"narration_bn": "রকি এগিয়ে গেল আর অবাক হয়ে তাকাল",
         "type": "hero", "hero": "stand", "shot": "wide",
         "effect": "none", "camera": "push_in", "image_prompt_en": prompt}
    d.update(kw); return d

class TestRocky3D(unittest.TestCase):
    def test_set_mapping(self):
        cases = {"misty jungle forest": "forest", "village rooftops": "village",
                 "town clock tower": "city", "river flood water": "river",
                 "snowy himalayan mountain": "mountain", "desert dunes": "desert",
                 "crystal cave": "cave", "night fireflies swamp": "night",
                 "space station orbit": "space", "volcano lava": "volcano"}
        for prompt, expected in cases.items():
            self.assertEqual(detect_set(scene(prompt)), expected, prompt)
    def test_action_mapping(self):
        self.assertEqual(detect_action(scene("x", hero="run"), 0, 8), "run")
        self.assertEqual(detect_action(scene("x", type="action", hero="none"), 0, 8), "reach")
        self.assertEqual(detect_action(scene("x", hero="none", effect="shake"), 1, 8), "surprise")
        self.assertEqual(detect_action(scene("x", hero="none"), 7, 8), "celebrate")
    def test_plan_timing(self):
        story = {"title_bn": "t", "scenes": [scene("forest") for _ in range(8)]}
        plan = build_plan(story, 48)
        self.assertEqual(plan["frames"], 960)
        self.assertAlmostEqual(plan["scenes"][-1]["end"], 48, places=2)
        starts = [s["start"] for s in plan["scenes"]]
        self.assertEqual(starts, sorted(starts))
    def test_no_photo_path_in_render(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        src = open(os.path.join(root, "render_rocky3d.py")).read()
        self.assertNotIn("hero.png", src)
        self.assertIn("primitive_uv_sphere_add", src)

if __name__ == "__main__":
    unittest.main()
