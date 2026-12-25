import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import make_rocky_animated as anim
import rocky_meta
import rocky_stories as stories


class AnimatedShortTest(unittest.TestCase):
    def test_short_bank_shape(self):
        self.assertGreaterEqual(len(stories.SHORT_STORIES), 5)
        for s in stories.SHORT_STORIES:
            self.assertEqual(len(s["lines"]), 10)
            self.assertTrue(2 <= len(s["thumb_text"].split()) <= 5)
            for scene, speaker, text, ents in s["lines"]:
                self.assertIn(scene, anim.BGS)
                self.assertIn(speaker, ("narr", "rocky", "old"))
                self.assertTrue(text.strip())
        dur = stories.SHORT_SLOT * 10
        self.assertTrue(58 <= dur <= 60)

    def test_daily_rotation(self):
        import datetime
        a = stories.pick_short(day=datetime.date(2026, 12, 24))
        b = stories.pick_short(day=datetime.date(2026, 12, 25))
        self.assertNotEqual(a["id"], b["id"])
        self.assertEqual(stories.pick_short(0)["id"],
                         stories.SHORT_STORIES[0]["id"])

    def test_vertical_frame(self):
        story = stories.SHORT_STORIES[1]
        lines = stories.line_times(story["lines"], stories.SHORT_SLOT)
        im = anim.frame(15, lines, 59, vertical=True,
                        moral=story["moral_bn"])
        self.assertEqual(im.size, (720, 1280))
        im2 = anim.frame(57, lines, 59, vertical=True,
                         moral=story["moral_bn"])
        self.assertEqual(im2.size, (720, 1280))

    def test_no_caption_call(self):
        src = open(os.path.join(os.path.dirname(__file__), "..",
                                "make_rocky_animated.py"),
                   encoding="utf-8").read()
        self.assertIn("caption bad", src)
        self.assertNotIn("caption(d,", src)


class AnimatedLongTest(unittest.TestCase):
    def test_long_shape(self):
        story = stories.LONG_STORY
        self.assertEqual(len(story["lines"]), 60)
        dur = stories.LONG_SLOT * len(story["lines"])
        self.assertTrue(540 <= dur <= 600)  # 9-10 min
        chapters = []
        for ch in story["line_chapters"]:
            if not chapters or chapters[-1] != ch:
                chapters.append(ch)
        self.assertEqual(chapters, story["chapters"])
        for scene, speaker, *_ in story["lines"]:
            self.assertIn(scene, anim.BGS)
            self.assertIn(speaker, ("narr", "rocky", "old"))

    def test_long_bank_three_stories(self):
        self.assertEqual(len(stories.LONG_STORIES), 3)
        # Existing story first + backward-compat alias, unchanged.
        self.assertEqual(stories.LONG_STORIES[0]["id"], "nodir-gaan-long")
        self.assertIs(stories.LONG_STORY, stories.LONG_STORIES[0])
        ids = [s["id"] for s in stories.LONG_STORIES]
        self.assertEqual(len(set(ids)), 3)
        for story in stories.LONG_STORIES:
            self.assertTrue(54 <= len(story["lines"]) <= 60, story["id"])
            dur = stories.LONG_SLOT * len(story["lines"])
            self.assertTrue(510 <= dur <= 600, (story["id"], dur))  # 8.5-10m
            self.assertEqual(len(story["line_chapters"]),
                             len(story["lines"]))
            chapters = []
            for ch in story["line_chapters"]:
                if not chapters or chapters[-1] != ch:
                    chapters.append(ch)
            self.assertEqual(
                chapters,
                ["hook", "problem", "journey", "climax", "moral"],
                story["id"])
            self.assertEqual(story["chapters"], chapters)
            self.assertEqual(set(story["chapter_titles"]), set(chapters))
            for field in ("title_bn", "thumb_text", "summary_bn",
                          "moral_bn", "emoji"):
                self.assertTrue(story[field].strip(), (story["id"], field))
            self.assertTrue(2 <= len(story["thumb_text"].split()) <= 5)
            for scene, speaker, text, ents in story["lines"]:
                self.assertIn(scene, anim.BGS)
                self.assertIn(speaker, ("narr", "rocky", "old"))
                self.assertTrue(text.strip())

    def test_new_long_story_line_lengths(self):
        # Notun 2 story: prottek line voice-e ~9-10s (140-200 char).
        for story in stories.LONG_STORIES[1:]:
            for _scene, _speaker, text, _ents in story["lines"]:
                self.assertTrue(140 <= len(text) <= 200,
                                (story["id"], len(text), text))

    def test_pick_long_weekly_rotation(self):
        import datetime
        mon = datetime.date(2026, 12, 21)  # Monday
        self.assertEqual(mon.isoweekday(), 1)
        week = [stories.pick_long(mon + datetime.timedelta(days=i))["id"]
                for i in range(7)]  # Mon-Sun: same story
        self.assertEqual(len(set(week)), 1)
        cycle = [stories.pick_long(mon + datetime.timedelta(days=7 * i))["id"]
                 for i in range(3)]  # porer 2 week: alada story
        self.assertEqual(len(set(cycle)), 3)
        self.assertEqual(
            stories.pick_long(mon + datetime.timedelta(days=21))["id"],
            cycle[0])  # 3 week por cycle abar shuru

    def test_long_mode_env_index_and_rotation(self):
        import json
        from unittest import mock
        for env, want in (({"ROCKY_LONG_INDEX": "1"}, "shukno-pukur-long"),
                          ({"ROCKY_LONG_INDEX": "5"}, "bhanga-nouka-long"),
                          ({}, stories.pick_long()["id"])):
            with tempfile.TemporaryDirectory() as td:
                argv = ["make_rocky_animated.py", "--mode", "long",
                        "--dry-plan", "--meta-dir", td]
                with mock.patch.dict(os.environ, env, clear=False), \
                        mock.patch.object(sys, "argv", argv):
                    if not env:
                        os.environ.pop("ROCKY_LONG_INDEX", None)
                    anim.main()
                with open(os.path.join(td, "story.json"),
                          encoding="utf-8") as f:
                    self.assertEqual(json.load(f)["story_id"], want)

    def test_landscape_frame(self):
        story = stories.LONG_STORY
        lines = stories.line_times(story["lines"], stories.LONG_SLOT)
        im = anim.frame(100, lines, 570, vertical=False)
        self.assertEqual(im.size, (1280, 720))


class MetaThumbnailTest(unittest.TestCase):
    def test_short_meta(self):
        meta = rocky_meta.build_meta(stories.SHORT_STORIES[0], "short")
        self.assertIn("#Shorts", meta["title"])
        self.assertLessEqual(len(meta["title"]), 100)
        self.assertIn("Subscribe", meta["description"])
        self.assertIn("#Rocky", meta["description"])
        self.assertIn("shorts", meta["tags"])

    def test_long_meta_chapters(self):
        chapters = [(0, "hook"), (114, "problem"), (228, "journey"),
                    (418, "climax"), (532, "moral")]
        meta = rocky_meta.build_meta(stories.LONG_STORY, "long", chapters)
        self.assertIn("0:00", meta["description"])
        self.assertIn("6:58", meta["description"])
        self.assertIn("অধ্যায়", meta["description"])

    def test_thumbnail_and_files(self):
        with tempfile.TemporaryDirectory() as td:
            meta = rocky_meta.write_meta_files(
                stories.SHORT_STORIES[2], "short", None, td)
            for name in ("title.txt", "notes.txt", "tags.txt",
                         "thumbnail.jpg", "meta.json"):
                self.assertTrue(os.path.getsize(os.path.join(td, name)) > 0)
            from PIL import Image
            self.assertEqual(
                Image.open(os.path.join(td, "thumbnail.jpg")).size,
                (1280, 720))
            self.assertEqual(meta["thumbnail"], "thumbnail.jpg")

    def test_upload_thumbnail_nonfatal(self):
        import upload_youtube as up

        class Resp:
            status_code = 403
            text = "forbidden"

        class Sess:
            def post(self, *a, **k):
                return Resp()

        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "thumbnail.jpg")
            with open(p, "wb") as f:
                f.write(b"x" * 100)
            self.assertFalse(up.set_thumbnail(Sess(), "tok", "vid", p))
            self.assertFalse(up.set_thumbnail(
                Sess(), "tok", "vid", os.path.join(td, "nei.jpg")))


if __name__ == "__main__":
    unittest.main()


class VisualEntityGateTest(unittest.TestCase):
    """Alex 2026-12-25: jeta bolbe, seta dekhabe (fail-closed)."""

    def test_bank_all_stories_pass_gate(self):
        for story in stories.SHORT_STORIES:
            lines = stories.line_times(story["lines"], stories.SHORT_SLOT)
            anim.validate_lines(lines)
        for story in stories.LONG_STORIES:
            lines = stories.line_times(story["lines"], stories.LONG_SLOT)
            anim.validate_lines(lines)

    def test_mention_without_entity_rejected(self):
        lines = [(0, 5.9, "forest", "rocky",
                  "ওই তো ছাগলছানা কাঁদছে!", [])]
        with self.assertRaises(ValueError):
            anim.validate_lines(lines)

    def test_goat_visible_every_line(self):
        story = [s for s in stories.SHORT_STORIES
                 if s["id"] == "hariye-jawa-chagol"][0]
        for _scene, _sp, _text, ents in story["lines"]:
            self.assertIn("goat_kid", ents)
