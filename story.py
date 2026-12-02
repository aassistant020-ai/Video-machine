import os
import json
import requests
from config import CHARACTER

HERO_NAME = "Arjun"  # character er naam, pore bodle nite paro

API_KEY = os.environ["GEMINI_API_KEY"]
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"

PROMPT = """
You are a scriptwriter for a YouTube Shorts adventure cartoon series.
Hero: HERO_NAME, a brave young explorer with a compass and a backpack.

Write ONE brand new, original adventure story (jungle, mountain, cave, island,
desert, ancient ruins, etc). Pick a fresh location and a fresh problem each time.
The story must have: a mystery or goal, a danger, a clever solution, a satisfying ending.

Rules:
- Narration language: Bengali (Bangla script), simple spoken style, short sentences
- Total narration about 100 to 130 words (45 to 60 seconds)
- 7 to 8 scenes
- image_prompt_en: English, describe ONLY the place, action, mood and camera angle.
  Do NOT describe the hero's clothes or face (added automatically).

Return only JSON in exactly this format:
{
  "title_bn": "short catchy Bengali title",
  "description_bn": "2 line Bengali description",
  "hashtags": ["#shorts", "#adventure"],
  "scenes": [
    {"narration_bn": "...", "image_prompt_en": "..."}
  ]
}
""".replace("HERO_NAME", HERO_NAME)


def make_story():
    resp = requests.post(
        URL,
        headers={"x-goog-api-key": API_KEY, "Content-Type": "application/json"},
        json={
            "contents": [{"parts": [{"text": PROMPT}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0},
        },
        timeout=120,
    )
    resp.raise_for_status()
    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    story = json.loads(text)
    for scene in story["scenes"]:
        scene["full_image_prompt"] = f"{CHARACTER}, {scene['image_prompt_en']}"
    return story


if __name__ == "__main__":
    story = make_story()
    with open("story.json", "w", encoding="utf-8") as f:
        json.dump(story, f, ensure_ascii=False, indent=2)
    print(json.dumps(story, ensure_ascii=False, indent=2))
