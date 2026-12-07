import os
import sys
import json
import time
import base64
import requests
import story  # get_models, BASE, HEADERS, clean_json ekhan theke nei

DEFAULT = {"ground_y": 0.82, "hero_x": 0.5, "hero_h": 0.55}

PROMPT = """
Each image above is the 9:16 background of one scene of an animated adventure Short.
A cut-out hero (a standing man, full body) will be placed on the ground in these scenes.
For EACH image decide where he should stand so that he looks naturally standing on the floor:
- ground_y: vertical position of the spot where his feet touch the ground, as a fraction
  of the image height from the top (0 = top, 1 = bottom). It must be on flat walkable ground
  (floor, grass, sand, stone path), never in the sky, water or on a wall.
- hero_x: horizontal position of his center as a fraction of image width (0 = left, 1 = right).
  Choose a spot on walkable ground that does NOT hide the main subject
  (monster, door, treasure, magic object).
- hero_h: his full height as a fraction of image height, matching the perspective:
  about 0.50-0.60 if the ground spot is close to the camera (low in the image),
  about 0.30-0.42 if it is far away (higher up). Never more than 0.62.
Return only JSON in exactly this format:
{"scenes": [{"scene": 1, "ground_y": 0.8, "hero_x": 0.4, "hero_h": 0.52}]}
Use the scene numbers given before each image.
"""


def clamp(v, lo, hi, default):
    try:
        return max(lo, min(hi, float(v)))
    except Exception:
        return default


def parse_places(text):
    data = json.loads(story.clean_json(text))
    items = data["scenes"] if isinstance(data, dict) else data
    out = {}
    for it in items:
        k = int(it["scene"])
        out[k] = {
            "ground_y": clamp(it.get("ground_y"), 0.55, 0.95, DEFAULT["ground_y"]),
            "hero_x": clamp(it.get("hero_x"), 0.2, 0.8, DEFAULT["hero_x"]),
            "hero_h": clamp(it.get("hero_h"), 0.28, 0.62, DEFAULT["hero_h"]),
        }
    return out


def ask(ids):
    parts = []
    for k in ids:
        with open(f"images/scene_{k:02d}.jpg", "rb") as f:
            data = base64.b64encode(f.read()).decode()
        parts.append({"text": f"Scene {k}:"})
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": data}})
    parts.append({"text": PROMPT})
    last = "kono model paoa gelo na"
    for model in story.get_models():
        for attempt in range(3):
            try:
                r = requests.post(
                    f"{story.BASE}/models/{model}:generateContent",
                    headers=story.HEADERS,
                    json={"contents": [{"parts": parts}],
                          "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}},
                    timeout=120,
                )
            except Exception as e:
                last = f"{model}: network {str(e)[:150]}"
                print("WARN:", last)
                time.sleep(10)
                continue
            if r.status_code != 200:
                last = f"{model}: HTTP {r.status_code} {r.text[:250]}"
                print("WARN:", last)
                if r.status_code in (429, 500, 503):
                    time.sleep(12 * (attempt + 1))
                    continue
                break
            try:
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                res = parse_places(text)
                print(f"OK: placement paoa gelo ({model})")
                return res
            except Exception as e:
                last = f"{model}: parse error {e}"
                print("WARN:", last)
    raise RuntimeError(last)


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        data = json.load(f)
    ids = [i for i, sc in enumerate(data["scenes"], start=1)
           if sc.get("hero", "none") != "none" and os.path.exists(f"images/scene_{i:02d}.jpg")]
    if not ids:
        print("INFO: kono scene e hero nei, placement lagbe na")
        return
    try:
        res = ask(ids)
    except Exception as e:
        print("WARN: placement paoa gelo na, default position e jachchi:", str(e)[:300])
        res = {}
    for i in ids:
        place = res.get(i, dict(DEFAULT))
        data["scenes"][i - 1]["place"] = place
        print(f"scene {i}: ground_y={place['ground_y']:.2f} hero_x={place['hero_x']:.2f} hero_h={place['hero_h']:.2f}")
    with open("story.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("DONE: placement story.json e likha holo")


if __name__ == "__main__":
    main()
