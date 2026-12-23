import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import make_rocky_long as m


class LongVideoTest(unittest.TestCase):
    def test_story_shape(self):
        self.assertTrue(30 <= len(m.SCENES) <= 40)
        self.assertTrue(1250 <= m.word_count() <= 1450)
        chapters = []
        for s in m.SCENES:
            if not chapters or chapters[-1] != s[0]:
                chapters.append(s[0])
        self.assertEqual(chapters, m.CHAPTERS)

    def test_prompt_lock(self):
        for s in m.SCENES:
            p = m.scene_prompt(s)
            self.assertIn("olive green utility jacket", p)
            self.assertIn("brass compass", p)
            self.assertIn("NOT a photograph", p)
            self.assertIn("16:9", p)

    def test_plan(self):
        durs = m.plan_durations([17.0] * 32)
        self.assertTrue(540 <= sum(durs) <= 620)  # 9-10.3 min

    def test_camera_two_moves_differ(self):
        a = m.camera_vf("push_in", 200, second=False)
        b = m.camera_vf("push_in", 200, second=True)
        self.assertNotEqual(a, b)
        self.assertIn("1280x720", a)

    def test_no_secret_in_code(self):
        src = open(os.path.join(os.path.dirname(__file__), "..",
                                "make_rocky_long.py"), encoding="utf-8").read()
        self.assertNotIn("sk-", src)
        self.assertIn("POLLINATIONS_API_KEY", src)  # env thekei


if __name__ == "__main__":
    unittest.main()
