import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from validation import clean_json, parse_story_json, validate_narrations, validate_story

def story(n=7):
    return {"title_bn":"t","description_bn":"d","hashtags":["#shorts"],
      "scenes":[{"narration_bn":f"scene {i} narration text","type":"bad","hero":"x",
                 "shot":"x","effect":"x","camera":"x","image_prompt_en":"jungle"} for i in range(n)]}

class TestValidation(unittest.TestCase):
    def test_clean_json_fence_and_prose(self):
        self.assertEqual(json.loads(clean_json('hi ```json\n{"a":1}\n``` bye')), {"a":1})
    def test_parse_and_defaults(self):
        d=parse_story_json(json.dumps(story()))
        self.assertEqual(d["scenes"][0]["type"],"hero")
        self.assertTrue(all(s["effect"]=="none" for s in d["scenes"]))
    def test_hero_majority_world_cap(self):
        # 3D-cartoon pipeline: Rocky most scene-e, world max 2
        s=story(); [sc.update(type="world",hero="none") for sc in s["scenes"]]
        d=validate_story(s)
        self.assertLessEqual(sum(sc["type"]=="world" for sc in d["scenes"]),2)
        self.assertEqual(d["scenes"][0]["type"],"hero")
    def test_bad_narration(self):
        with self.assertRaises(ValueError): validate_narrations([{"narration_bn":"x"}]*7)
        with self.assertRaises(ValueError): validate_narrations([])
    def test_no_watermark_strip_or_webhook_in_notify(self):
        root=os.path.join(os.path.dirname(__file__),"..")
        self.assertNotIn("strip_watermark", open(os.path.join(root,"backgrounds.py")).read())
        self.assertNotIn("MAKE_WEBHOOK_URL", open(os.path.join(root,"notify.py")).read())
        self.assertIn("Authorization", open(os.path.join(root,"backgrounds.py")).read())
if __name__=="__main__": unittest.main()
