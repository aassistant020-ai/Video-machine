import os
import sys
import json
import time
import shutil
import images as im

STYLE_HERO = (
    "semi-realistic 3D animated movie environment, cinematic lighting, vivid colors, "
    "highly detailed, vertical composition, eye-level camera, "
    "clear flat open walkable ground in the lower third, empty center-bottom ground, "
    "empty uninhabited scene, nobody present, no people, no humans, no text, no watermark"
)
STYLE_ACTION = (
    "semi-realistic 3D animated movie scene, cinematic dramatic lighting, vivid colors, "
    "highly detailed, vertical composition, close-up or over-the-shoulder view, "
    "only one person, his face is not visible, he wears an olive green utility jacket, "
    "black t-shirt, black wristwatch, dark brown backpack straps, short wavy black hair, "
    "no other people, no text, no watermark"
)
STYLE_STORY = (
    "semi-realistic 3D animated movie scene, cinematic dramatic lighting, vivid colors, "
    "highly detailed, vertical composition, dramatic close or low-angle view, "
    "the main subject fills most of the picture, "
    "empty uninhabited scene, nobody present, no people, no humans, no text, no watermark"
)


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        scenes = json.load(f)["scenes"]

    print("INFO: Pollinations key", "ache" if im.POLL_KEY else "nei (protita image 47 sec gap)")
    os.makedirs("images", exist_ok=True)
    failed, reused = [], []
    use_key = bool(im.POLL_KEY)

    for i, sc in enumerate(scenes, start=1):
        kind = sc.get("type") or ("hero" if sc.get("hero", "none") != "none" else "world")
        style = {"hero": STYLE_HERO, "action": STYLE_ACTION}.get(kind, STYLE_STORY)
        prompt = f"{sc.get('image_prompt_en', '')}, {style}"
        path = f"images/scene_{i:02d}.jpg"
        seed = im.SEED + i * 11
        ok = False
        for attempt in range(im.MAX_TRIES):
            try:
                im.fetch_image(prompt, path, seed, use_key, attempt < 4)
                print(f"OK: background {i}/{len(scenes)} ({kind}, {os.path.getsize(path)//1024} KB, try {attempt+1})")
                ok = True
                break
            except Exception as e:
                msg = im.safe(e)
                print(f"WARN: scene {i} try {attempt+1}: {msg}")
                if use_key and ("401" in msg or "403" in msg):
                    print("WARN: key kaj korlo na, anonymous mode e jachchi")
                    use_key = False
                time.sleep(im.wait_time(msg, attempt))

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
                print(f"WARN: scene {i} hoyni, ager background reuse korlam")
            else:
                failed.append(i)
        time.sleep(im.GAP if use_key else 47)

    if reused:
        print("INFO: reuse hoyeche:", reused)
    if failed:
        print("ERROR: hoyni:", failed)
        sys.exit(1)
    print("DONE: shob background toiri")


if __name__ == "__main__":
    main()
