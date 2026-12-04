import os
import re
import sys
import json
import time
import shutil
import urllib.parse
import requests

try:
    from config import CHARACTER, STYLE
except Exception:
    CHARACTER = "semi-realistic 3D rendered character, young Indian man explorer"
    STYLE = "sharp focus, highly detailed realistic face, cinematic lighting, 3D render"

POLL_KEY = os.environ.get("POLLINATIONS_API_KEY", "").strip()

WIDTH, HEIGHT = 768, 1344
SEED = 7
MAX_TRIES = 8
GAP = 3 if POLL_KEY else 47

FACE_BOOST = "medium shot, hero's face large, clear and sharp, looking toward camera or in clear side profile"
FAR_WORDS = r"(extreme wide shot|wide shot|wide angle|long shot|full body shot|full body|aerial view|bird'?s[- ]eye view|distant|tiny figure|silhouette)"


def safe(text):
    text = str(text)
    if POLL_KEY:
        text = text.replace(POLL_KEY, "***")
    return text[:250]


def fetch_image(prompt, path, seed, use_key, use_model):
    enc = urllib.parse.quote(prompt)
    params = f"width={WIDTH}&height={HEIGHT}&seed={seed}&nologo=true"
    if use_model:
        params += "&model=flux"
    if use_key and POLL_KEY:
        url = f"https://gen.pollinations.ai/image/{enc}?{params}&key={POLL_KEY}"
    else:
        url = f"https://image.pollinations.ai/prompt/{enc}?{params}"
    r = requests.get(url, timeout=180)
    ctype = r.headers.get("content-type", "")
    if r.status_code != 200 or "image" not in ctype or len(r.content) < 10000:
        body = r.text[:300] if "image" not in ctype else ""
        raise RuntimeError(f"HTTP {r.status_code} {body}")
    with open(path, "wb") as f:
        f.write(r.content)


def wait_time(msg, attempt):
    m = re.search(r"[Rr]etry after (\d+)\s*s", msg)
    if m:
        return int(m.group(1)) + 4
    return 12 * (attempt + 1)


def build_prompt(scene):
    place = re.sub(FAR_WORDS, "medium shot", scene.get("image_prompt_en", ""), flags=re.I)
    return f"{FACE_BOOST}, {CHARACTER}, {place}, {STYLE}, no text, no watermark"


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei. Age story.py chalate hobe.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        scenes = json.load(f)["scenes"]

    print("INFO: Pollinations key", "ache" if POLL_KEY else "nei (anonymous mode, protita image 47 sec gap)")
    os.makedirs("images", exist_ok=True)
    failed, reused = [], []
    use_key = bool(POLL_KEY)

    for i, scene in enumerate(scenes, start=1):
        prompt = build_prompt(scene)
        path = f"images/scene_{i:02d}.jpg"
        ok = False
        for attempt in range(MAX_TRIES):
            use_model = attempt < 4
            try:
                fetch_image(prompt, path, SEED, use_key, use_model)
                print(f"OK: scene {i}/{len(scenes)} ({os.path.getsize(path)//1024} KB, try {attempt+1})")
                ok = True
                break
            except Exception as e:
                msg = safe(e)
                print(f"WARN: scene {i} try {attempt+1}: {msg}")
                if use_key and ("401" in msg or "403" in msg):
                    print("WARN: key kaj korlo na, anonymous mode e jachchi")
                    use_key = False
                time.sleep(wait_time(msg, attempt))

        if not ok:
            prev = None
            for j in range(i - 1, 0, -1):
                p = f"images/scene_{j:02d}.jpg"
                if os.path.exists(p):
                    prev = p
                    break
            if prev:
                shutil.copy(prev, path)
                reused.append(i)
                print(f"WARN: scene {i} hoyni, ager scene er image reuse korlam")
            else:
                failed.append(i)

        time.sleep(GAP if use_key else 47)

    if reused:
        print("INFO: reuse hoyeche ei scene gulo:", reused)
    if failed:
        print("ERROR: ei scene gulo hoyni:", failed)
        sys.exit(1)
    print("DONE: shob image toiri")


if __name__ == "__main__":
    main()
