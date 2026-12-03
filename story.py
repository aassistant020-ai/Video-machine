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

BASE = "https://generativelanguage.googleapis.com/v1beta"
HEADERS = {"x-goog-api-key": API_KEY, "Content-Type": "application/json"}

# Prothome ei gulo try korbo, tarpor Google er list theke bakigulo
PREFERRED = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-flash-latest",
    "gemini-flash-lite-latest",
]
SKIP_WORDS = ["image", "tts", "audio", "live", "embedding", "robotics", "computer-use", "vision"]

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


def get_models():
    """Google theke ekhon available flash model er list ane."""
    found = []
    try:
        r = requests.get(f"{BASE}/models?pageSize=200", headers=HEADERS, timeout=30)
        if r.status_code != 200:
            print("WARN: model list ana gelo na:", r.status_code, r.text[:300])
        else:
            for m in r.json().get("models", []):
                name = m.get("name", "").replace("models/", "")
                methods = m.get("supportedGenerationMethods", [])
                if "generateContent" in methods and "flash" in name:
                    if not any(w in name for w in SKIP_WORDS):
                        found.append(name)
            print("INFO: available flash models:", found)
    except Exception as e:
        print("WARN: model list error:", e)

    order = []
    for name in PREFERRED + sorted(found, reverse=True):
        if name not in order:
            order.append(name)
    return order


def make_story():
    last_error = "unknown"
    for model in get_models():
        url = f"{BASE}/models/{model}:generateContent"
        for attempt in range(3):
            try:
                resp = requests.post(
                    url,
                    headers=HEADERS,
                    json={
                        "contents": [{"parts": [{"text": PROMPT}]}],
                        "generationConfig": {
                            "responseMimeType": "application/json",
                            "temperature": 1.0,
                        },
                    },
                    timeout=90,
                )
            except Exception as e:
                last_error = f"{model}: network error {str(e)[:200]}"
                print("WARN:", last_error)
                time.sleep(10)
                continue

            if resp.status_code != 200:
                last_error = f"{model}: HTTP {resp.status_code} {resp.text[:300]}"
                print("WARN:", last_error)
                if resp.status_code in (429, 500, 503):
                    time.sleep(10 * (attempt + 1))
                    continue
                break  # 404/400 hole onno model try korbo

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
