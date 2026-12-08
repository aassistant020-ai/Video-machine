import os
import sys
import json
import requests

BASE = os.environ.get("NTFY_BASE", "https://ntfy.sh").rstrip("/")
TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
HOOK = os.environ.get("MAKE_WEBHOOK_URL", "").strip()
TAG = os.environ.get("RELEASE_TAG", "").strip()
REPO = os.environ.get("GITHUB_REPOSITORY", "").strip()

if not TOPIC:
    print("INFO: NTFY_TOPIC secret nei, phone e notification pathalam na")
    sys.exit(0)

with open("title.txt", encoding="utf-8") as f:
    title = f.read().strip()
with open("notes.txt", encoding="utf-8") as f:
    notes = f.read().strip()

actions = []
if HOOK and TAG:
    actions.append({
        "action": "http",
        "label": "Upload to YouTube",
        "url": HOOK,
        "method": "POST",
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"tag": TAG}),
        "clear": True,
    })
if REPO and TAG:
    actions.append({"action": "view", "label": "Open release",
                    "url": f"https://github.com/{REPO}/releases/tag/{TAG}"})

params = {
    "title": f"Video ready: {title}"[:200],
    "message": notes[:700],
    "priority": "4",
    "tags": "movie_camera",
}
if actions:
    params["actions"] = json.dumps(actions, ensure_ascii=False)

ok = False
if os.path.exists("short.mp4") and os.path.getsize("short.mp4") < 15 * 1024 * 1024:
    try:
        with open("short.mp4", "rb") as f:
            r = requests.put(f"{BASE}/{TOPIC}", params=dict(params, filename="video.mp4"),
                             data=f, timeout=180)
        print("INFO: video shoho notification:", r.status_code)
        ok = r.status_code == 200
        if not ok:
            print("WARN:", r.text[:300])
    except Exception as e:
        print("WARN: video shoho pathano gelo na:", str(e)[:200])

if not ok:
    try:
        r = requests.post(f"{BASE}/{TOPIC}", params=params, data=b"", timeout=60)
        print("INFO: video chhara notification:", r.status_code)
        ok = r.status_code == 200
    except Exception as e:
        print("WARN: notification pathano gelo na:", str(e)[:200])

print("DONE: notification pathano hoyeche" if ok else "WARN: notification jaini, kintu video release e ache")
