import os
import sys
import json
import glob
import subprocess

import requests
from PIL import Image, ImageDraw, ImageFont, features

W, H, FPS = 1080, 1920, 30
OUT = "video.mp4"
CAPTION_Y = 1330
WORDS_PER_CAPTION = 4
FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/hindsiliguri/HindSiliguri-Bold.ttf"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ERROR: command fail:", " ".join(cmd[:8]))
        print(r.stderr[-1500:])
        sys.exit(1)
    return r.stdout


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nw=1:nk=1", path])
    return float(out.strip())


def find_audio():
    for p in ["audio/full.wav", "audio/full.mp3"]:
        if os.path.exists(p):
            return p
    print("ERROR: audio/full.wav ba audio/full.mp3 nei.")
    sys.exit(1)


# ---------- Bengali caption ----------
def load_font(size):
    feats = {k: features.check(k) for k in ("raqm", "fribidi", "harfbuzz")}
    print("INFO: Pillow features:", feats)
    if not feats["raqm"]:
        print("ERROR: Bengali shaping (raqm) chalu nei. Bhul caption chhapbe, tai thamchi.")
        sys.exit(1)
    path = "hind_bold.ttf"
    try:
        if not os.path.exists(path):
            r = requests.get(FONT_URL, timeout=60)
            r.raise_for_status()
            with open(path, "wb") as f:
                f.write(r.content)
    except Exception as e:
        print("WARN: font download hoyni:", str(e)[:150])
        paths = sorted(glob.glob("/usr/share/fonts/**/NotoSansBengali*.ttf", recursive=True))
        if not paths:
            print("ERROR: kono Bengali font paoa jayni")
            sys.exit(1)
        bold = [p for p in paths if "Bold" in p and "Semi" not in p and "Extra" not in p and "Condensed" not in p]
        path = (bold or paths)[0]
    print("INFO: font =", path)
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)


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


# ---------- video ----------
def make_clip(i, img, dur, out):
    frames = max(int(round(dur * FPS)), 2)
    if i % 2 == 1:
        z = f"min(1+0.18*on/{frames},1.18)"
    else:
        z = f"max(1.18-0.18*on/{frames},1.0)"
    vf = (
        f"scale=1620:2880:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop=1620:2880,"
        f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}"
    )
    run(["ffmpeg", "-y", "-i", img, "-vf", vf, "-frames:v", str(frames),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", "-r", str(FPS), out])


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        scenes = json.load(f)["scenes"]

    font = load_font(68)  # age font check, jate bhul caption e video na bane

    audio = find_audio()
    adur = duration(audio)
    total = adur + 0.6
    print(f"INFO: audio = {audio}, {adur:.1f} second")

    weights = None
    if os.path.exists("audio/timing.json"):
        with open("audio/timing.json", encoding="utf-8") as f:
            weights = json.load(f).get("weights")
    if not weights or len(weights) != len(scenes):
        weights = [max(len(s["narration_bn"]), 1) for s in scenes]
    wsum = float(sum(weights))
    durs = [total * w / wsum for w in weights]

    os.makedirs("tmp", exist_ok=True)
    clips = []
    for i, d in enumerate(durs, start=1):
        img = f"images/scene_{i:02d}.jpg"
        if not os.path.exists(img):
            print("ERROR: image nei:", img)
            sys.exit(1)
        out = f"tmp/clip_{i:02d}.mp4"
        make_clip(i, img, d, out)
        clips.append(out)
        print(f"OK: clip {i}/{len(scenes)} ({d:.1f} sec)")

    with open("tmp/list.txt", "w") as f:
        for c in clips:
            f.write(f"file '{os.path.basename(c)}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "tmp/list.txt",
         "-c", "copy", "tmp/silent.mp4"])

    caps = []
    t0 = 0.0
    for i, s in enumerate(scenes):
        words = s["narration_bn"].split()
        chunks = [" ".join(words[k:k + WORDS_PER_CAPTION])
                  for k in range(0, len(words), WORDS_PER_CAPTION)]
        clen = float(sum(len(c) for c in chunks)) or 1.0
        t = t0
        for c in chunks:
            cd = durs[i] * len(c) / clen
            p = f"tmp/cap_{len(caps):03d}.png"
            make_caption_png(c, p, font)
            caps.append((t, t + cd, p))
            t += cd
        t0 += durs[i]
    print(f"OK: {len(caps)} ta caption toiri")

    inputs = ["-i", "tmp/silent.mp4"]
    for _, _, p in caps:
        inputs += ["-i", p]
    inputs += ["-i", audio]
    aidx = len(caps) + 1

    fc, last = [], "0:v"
    for k, (a, b, _) in enumerate(caps, start=1):
        out = f"v{k}"
        fc.append(f"[{last}][{k}:v]overlay=x=(W-w)/2:y={CAPTION_Y}:"
                  f"enable='between(t,{a:.3f},{b:.3f})'[{out}]")
        last = out
    fc.append(f"[{aidx}:a]loudnorm=I=-16:TP=-2:LRA=11,aresample=44100[aud]")

    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "[aud]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.2f}", "-movflags", "+faststart", OUT]
    run(cmd)
    print(f"DONE: {OUT} ({os.path.getsize(OUT)//1024} KB, {total:.1f} second)")


if __name__ == "__main__":
    main()
