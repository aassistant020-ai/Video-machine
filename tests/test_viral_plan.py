import os, sys, datetime, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import viral_plan as vp
import rocky_meta

class ViralPlanTest(unittest.TestCase):
    def test_calendars(self):
        self.assertEqual(len(vp.SHORT_CALENDAR_30), 30)
        self.assertEqual(len(set(vp.SHORT_CALENDAR_30)), 30)
        self.assertEqual(len(vp.LONG_CALENDAR_8), 8)
        self.assertTrue(vp.short_topic_for_date(datetime.date(2026,12,24))["topic"])
        self.assertTrue(vp.long_topic_for_week(datetime.date(2026,12,24))["topic"])
    def test_meta_formula(self):
        story = {"title_bn":"ছাগলছানা ফিরল কীভাবে?","summary_bn":"গল্প","moral_bn":"দয়া",
                 "thumb_text":"ছাগলছানা কোথায়?","emoji":"🐐","id":"x"}
        m = rocky_meta.build_meta(story, "short")
        self.assertLessEqual(len(m["title"]), 100)
        self.assertIn("Rocky Bangla Cartoon", m["title"])
        self.assertIn("Playlist:", m["description"])
        self.assertTrue(m["pinned_comment"])
        self.assertLessEqual(m["description"].count("#"), 4)
if __name__ == "__main__":
    unittest.main()
