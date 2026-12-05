import os
import sys
import glob
import requests
from PIL import Image, ImageDraw, ImageFont, features

W = 1080
FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/hindsiliguri/HindSiliguri-Bold.ttf"


def need_raqm():
    feats = {k: features.check(k) for k in ("raqm", "fribidi", "harfbuzz")}
    print("INFO: Pillow features:", feats)
    if not feats["raqm"]:
        print("ERROR: Bengali shaping (raqm) chalu nei. Bhul caption chhapbe, tai thamchi.")
        sys.exit(1)


def find_font():
    path = "hind_bold.ttf"
    try:
        if not os.path.exists(path):
            r = requests.get(FONT_URL, timeout=60)
            r.raise_for_status()
            with open(path, "wb") as f:
                f.write(r.content)
        return path
    except Exception as e:
        print("WARN: font download hoyni:", str(e)[:150])
    paths = sorted(glob.glob("/usr/share/fonts/**/NotoSansBengali*.ttf", recursive=True))
    if not paths:
        print("ERROR: kono Bengali font paoa jayni")
        sys.exit(1)
    bold = [p for p in paths if "Bold" in p and "Semi" not in p and "Extra" not in p and "Condensed" not in p]
    return (bold or paths)[0]


def load_font(size):
    need_raqm()
    path = find_font()
    print("INFO: font =", path)
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)


def split_chunks(text, n=4):
    words = text.split()
    return [" ".join(words[k:k + n]) for k in range(0, len(words), n)]


def make_caption_png(text, path, font, maxw=940):
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if probe.textlength(t, font=font) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    lh = int(font.size * 1.5)
    img = Image.new("RGBA", (W, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = 20
    for ln in lines:
        tw = probe.textlength(ln, font=font)
        d.text(((W - tw) / 2, y), ln, font=font, fill=(255, 255, 255, 255),
               stroke_width=7, stroke_fill=(0, 0, 0, 255))
        y += lh
    img.save(path)
