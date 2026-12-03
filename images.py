import os
import re
import sys
import json
import time
import urllib.parse
import requests

try:
    from config import CHARACTER, STYLE
except Exception:
    CHARACTER = "semi-realistic 3D rendered character, young Indian man explorer"
    STYLE = "sharp focus, highly detailed realistic face, cinematic lighting, 3D render"

# chhoto size e shuru kori, mukh beshi sharp ashe. Video te upscale korbo.
WIDTH, HEIGHT = 768, 1344
SEED = 7
MODELS = ["flux", "flux", None, None]

FACE_BOOST = "medium shot, hero's face large, clear and sharp, looking toward camera or in clear side profile"
# dure/chhoto manush hole mukh blur hoy, tai ei shobdo gulo bodle dei
FAR_WORDS = r"(extreme wide shot|wide shot|wide angle|long shot|full body shot|full body|aerial view|bird'?s[- ]eye view|distant|tiny figure|silhouette)"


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


def build_prompt(scene):
    place = re.sub(FAR_WORDS, "medium shot", scene.get("image_prompt_en", ""), flags=re.I)
    return f"{FACE_BOOST}, {CHARACTER}, {place}, {STYLE}, no text, no watermark"


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei. Age story.py chalate hobe.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        scenes = json.load(f)["scenes"]

    os.makedirs("images", exist_ok=True)
    failed = []

    for i, scene in enumerate(scenes, start=1):
        prompt = build_prompt(scene)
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
        time.sleep(5)

    if failed:
        print("ERROR: ei scene gulo hoyni:", failed)
        sys.exit(1)
    print("DONE: shob image toiri")


if __name__ == "__main__":
    main()
