import os
import sys
import json
import time
import requests

try:
    from config import CHARACTER
except Exception:
    CHARACTER = (
        "3D animated movie style character, young Indian man explorer in late twenties, "
        "short wavy black hair, thin mustache, olive green utility jacket with rolled sleeves "
        "and shoulder patches, black t-shirt, dark brown cargo jogger pants, tan lace-up boots, "
        "dark backpack straps, brass compass hanging on jacket chest, black wristwatch, silver bracelet"
    )

HERO_NAME = "Arjun"  # character er naam, pore bodle nite paro

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
if not API_KEY:
    print("ERROR: GEMINI_API_KEY secret paoa jayni. Secret er naam hubohu GEMINI_API_KEY ache kina dekho.")
    sys.exit(1)

MODELS = [
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]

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


def clean_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return text.strip()


def make_story():
    last_error = "unknown"
    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(2):
            try:
                resp = requests.post(
                    url,
                    headers={"x-goog-api-key": API_KEY, "Content-Type": "application/json"},
                    json={
                        "contents": [{"parts": [{"text": PROMPT}]}],
                        "generationConfig": {
                            "responseMimeType": "application/json",
                            "temperature": 1.0,
                        },
                    },
                    timeout=120,
                )
            except Exception as e:
                last_error = f"{model}: network error {e}"
                print("WARN:", last_error)
                time.sleep(5)
                continue

            if resp.status_code != 200:
                last_error = f"{model}: HTTP {resp.status_code} {resp.text[:400]}"
                print("WARN:", last_error)
                if resp.status_code in (429, 500, 503):
                    time.sleep(15)
                    continue
                break  # onno model try korbo

            try:
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                story = json.loads(clean_json(text))
                assert len(story["scenes"]) >= 3
                for scene in story["scenes"]:
                    scene["full_image_prompt"] = f"{CHARACTER}, {scene['image_prompt_en']}"
                print(f"OK: story toiri hoyeche ({model})")
                return story
            except Exception as e:
                last_error = f"{model}: response parse error {e} | {resp.text[:300]}"
                print("WARN:", last_error)

    print("ERROR: shob model fail korlo. Shesh error:", last_error)
    sys.exit(1)


if __name__ == "__main__":
    story = make_story()
    with open("story.json", "w", encoding="utf-8") as f:
        json.dump(story, f, ensure_ascii=False, indent=2)
    print(json.dumps(story, ensure_ascii=False, indent=2))
