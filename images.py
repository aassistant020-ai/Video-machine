import os
import sys
import json
import time
import urllib.parse
import requests

try:
    from config import STYLE
except Exception:
    STYLE = "cinematic lighting, vivid colors, vertical composition, highly detailed"

WIDTH, HEIGHT = 1080, 1920
SEED = 7  # ek e seed, jate character prai ek e thake
MODELS = ["flux", "flux", None, None]  # shesh duto te model parameter chhara


def fetch_image(prompt, path, seed, model):
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt)
        + f"?width={WIDTH}&height={HEIGHT}&seed={seed}&nologo=true"
    )
    if model:
        url += f"&model={model}"
    r = requests.get(url, timeout=180)
    ctype = r.headers.get("content-type", "")
    if r.status_code != 200 or "image" not in ctype or len(r.content) < 10000:
        info = r.text[:200] if "image" not in ctype else ""
        raise RuntimeError(f"HTTP {r.status_code} {ctype} {len(r.content)} bytes {info}")
    with open(path, "wb") as f:
        f.write(r.content)


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei. Age story.py chalate hobe.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        scenes = json.load(f)["scenes"]

    os.makedirs("images", exist_ok=True)
    failed = []

    for i, scene in enumerate(scenes, start=1):
        prompt = f"{scene['full_image_prompt']}, {STYLE}, no text, no watermark"
        path = f"images/scene_{i:02d}.jpg"
        ok = False
        for attempt, model in enumerate(MODELS):
            seed = SEED if attempt < 2 else SEED + attempt
            try:
                fetch_image(prompt, path, seed, model)
                print(f"OK: scene {i}/{len(scenes)} ({os.path.getsize(path)//1024} KB, try {attempt+1})")
                ok = True
                break
            except Exception as e:
                print(f"WARN: scene {i} try {attempt+1} fail: {str(e)[:250]}")
                time.sleep(15 * (attempt + 1))
        if not ok:
            failed.append(i)
        time.sleep(5)  # free server ke chap na deoar jonno

    if failed:
        print("ERROR: ei scene gulo hoyni:", failed)
        sys.exit(1)
    print("DONE: shob image toiri")


if __name__ == "__main__":
    main()
