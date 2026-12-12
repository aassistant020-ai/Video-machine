import os
import re
import io
import sys
import json
import time
import base64
import shutil
import urllib.parse

import requests
from PIL import Image

WIDTH, HEIGHT = 768, 1344
SEED = 7
DEADLINE_MIN = 35  # puro background step e maximum koto minute

POLL_KEY = os.environ.get("POLLINATIONS_API_KEY", "").strip()
CF_ACCOUNT = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
CF_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()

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
NEG_NOPEOPLE = "person, people, human, man, woman, child, face, hands, crowd, text, letters, watermark, logo, blurry, deformed"
NEG_ACTION = "face, text, letters, watermark, logo, blurry, deformed, extra fingers, crowd"


def safe(text):
    text = str(text)
    for secret in (POLL_KEY, CF_TOKEN):
        if secret:
            text = text.replace(secret, "***")
    return text[:260]


def wait_time(msg, attempt):
    m = re.search(r"[Rr]etry after (\d+)\s*s", msg)
    if m:
        return min(int(m.group(1)) + 4, 60)
    return min(10 * (attempt + 1), 40)


def pollinations(prompt, path, seed, use_key, use_model):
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
    if not (use_key and POLL_KEY):
        strip_watermark(path)  # anonymous mode e "pollinations.ai" lekha thake, seta kete dei


def strip_watermark(path):
    """niche theke 6% kete (ekhane watermark thake), tarpor ager size-e boro kori"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    new_h = int(h * 0.94)
    new_w = int(new_h * w / h)
    x0 = (w - new_w) // 2
    im = im.crop((x0, 0, x0 + new_w, new_h)).resize((w, h), Image.LANCZOS)
    im.save(path, "JPEG", quality=92)


def short_prompt(prompt, words=55):
    # SDXL er prompt limit chhoto (~77 token), tai shurur dike-r gurutwopurno ongsho rakhi
    return " ".join(prompt.replace("\n", " ").split()[:words])


def cloudflare(prompt, negative, path, seed):
    url = (f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}"
           "/ai/run/@cf/bytedance/stable-diffusion-xl-lightning")
    r = requests.post(
        url,
        headers={"Authorization": f"Bearer {CF_TOKEN}"},
        json={"prompt": short_prompt(prompt), "negative_prompt": negative,
              "width": WIDTH, "height": HEIGHT, "num_steps": 8, "guidance": 2, "seed": seed},
        timeout=120,
    )
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code} {r.text[:300]}")
    if r.headers.get("content-type", "").startswith("image/"):
        data = r.content
    else:
        j = r.json()
        b64 = (j.get("result") or {}).get("image") or j.get("image")
        if not b64:
            raise RuntimeError("Cloudflare response e image nei: " + str(j)[:200])
        data = base64.b64decode(b64)
    if len(data) < 5000:
        raise RuntimeError(f"image khub chhoto ({len(data)} bytes)")
    Image.open(io.BytesIO(data)).convert("RGB").save(path, "JPEG", quality=92)


def build_providers():
    p = []
    if POLL_KEY:
        p.append("poll_key")
    if CF_ACCOUNT and CF_TOKEN:
        p.append("cloudflare")
    p.append("poll_anon")
    return p


ATTEMPTS = {"poll_key": 2, "cloudflare": 3, "poll_anon": 5}


def generate(prompt, negative, path, seed, providers, dead, deadline):
    """kon provider diye holo seta return kore, na hole None"""
    for prov in providers:
        if prov in dead:
            continue
        for attempt in range(ATTEMPTS[prov]):
            if time.time() > deadline:
                print("WARN: somoy-seema shesh, ar try korchi na")
                return None
            try:
                if prov == "poll_key":
                    pollinations(prompt, path, seed, True, attempt < 1)
                elif prov == "cloudflare":
                    cloudflare(prompt, negative, path, seed)
                else:
                    pollinations(prompt, path, seed, False, attempt < 3)
                return prov
            except Exception as e:
                msg = safe(e)
                low = msg.lower()
                print(f"WARN: {prov} try {attempt+1}: {msg}")
                if prov == "poll_key" and any(x in low for x in ("402", "401", "403", "balance")):
                    print("INFO: Pollinations key kaj korche na (balance shesh?), porer provider e jachchi")
                    dead.add(prov)
                    break
                if prov == "cloudflare" and any(x in low for x in ("401", "403", "neurons", "quota", "limit exceeded", "authentication")):
                    print("INFO: Cloudflare kaj korche na, porer provider e jachchi")
                    dead.add(prov)
                    break
                time.sleep(wait_time(msg, attempt))
    return None


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        scenes = json.load(f)["scenes"]

    providers = build_providers()
    print("INFO: provider order:", providers)
    os.makedirs("images", exist_ok=True)
    deadline = time.time() + DEADLINE_MIN * 60
    dead, failed, reused, used = set(), [], [], []

    for i, sc in enumerate(scenes, start=1):
        kind = sc.get("type") or ("hero" if sc.get("hero", "none") != "none" else "world")
        style = {"hero": STYLE_HERO, "action": STYLE_ACTION}.get(kind, STYLE_STORY)
        neg = NEG_ACTION if kind == "action" else NEG_NOPEOPLE
        prompt = f"{sc.get('image_prompt_en', '')}, {style}"
        path = f"images/scene_{i:02d}.jpg"
        prov = generate(prompt, neg, path, SEED + i * 11, providers, dead, deadline)
        if prov:
            used.append(prov)
            print(f"OK: background {i}/{len(scenes)} ({kind}, {os.path.getsize(path)//1024} KB, {prov})")
        else:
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
        time.sleep(47 if prov == "poll_anon" else 2)

    if reused:
        print("INFO: reuse hoyeche:", reused)
    if failed:
        print("ERROR: hoyni:", failed)
        sys.exit(1)
    print("DONE: shob background toiri. provider-gulo:", sorted(set(used)))


if __name__ == "__main__":
    main()
