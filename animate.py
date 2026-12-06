import os
import sys
import json
import math
import random
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

from video import load_font, make_caption_png, duration, find_audio

W, H, FPS = 1080, 1920, 30
OUT = "video.mp4"
CAPTION_Y = 200
WORDS_PER_CAPTION = 4
FEET_Y = 1560
HERO_H = 1150
SHOT_SCALE = {"wide": 0.75, "medium": 1.0, "close": 1.55}
BG_ZOOM = 1.35


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def make_glow(size, color, alpha):
    s = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    c = size / 2
    for r in range(int(c), 0, -1):
        a = int(alpha * (1 - r / c) ** 2)
        d.ellipse((c - r, c - r, c + r, c + r), fill=color + (a,))
    return s


def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    v = 1 - np.clip(d - 0.55, 0, 1) * 0.45
    return Image.fromarray((np.dstack([v, v, v]) * 255).astype("uint8"), "RGB")


def make_beam():
    beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(beam)
    d.polygon([(W * 0.55, 0), (W * 0.95, 0), (W * 0.45, H * 0.85), (W * 0.05, H * 0.85)],
              fill=(255, 235, 170, 120))
    return beam.filter(ImageFilter.GaussianBlur(60))


class Particles:
    def __init__(self, kind, seed):
        r = random.Random(seed)
        self.kind = kind
        self.items = [(r.random(), r.random(), 0.05 + r.random() * 0.12, r.random() * 6.28,
                       r.randint(0, 2)) for _ in range(45)]
        col = (255, 225, 130) if kind == "sparkle" else (215, 195, 165)
        self.sprites = [make_glow(s, col, 230 if kind == "sparkle" else 140) for s in (18, 28, 40)]

    def draw(self, frame, t):
        for (x, y, sp, ph, si) in self.items:
            if self.kind == "sparkle":
                px = (x + 0.03 * math.sin(t * 1.3 + ph)) * W
                py = ((y - sp * t * 1.5) % 1.0) * H
                tw = 0.5 + 0.5 * math.sin(t * 5 + ph)
                spr = self.sprites[si] if tw > 0.35 else self.sprites[0]
            else:
                px = ((x + sp * t * 1.2) % 1.0) * W
                py = (y + 0.02 * math.sin(t * 2 + ph)) * H
                spr = self.sprites[si]
            frame.paste(spr, (int(px - spr.width / 2), int(py - spr.height / 2)), spr)


def camera_params(cam, p):
    if cam == "pull_out":
        return 1.0 + 0.30 * (1 - ease(p)), 0.5, 0.5
    if cam == "pan_left":
        return 1.2, 0.62 - 0.24 * p, 0.5
    if cam == "pan_right":
        return 1.2, 0.38 + 0.24 * p, 0.5
    return 1.05 + 0.25 * ease(p), 0.5, 0.5


def hero_state(action, t, p, d, shot_scale):
    bob, rot, flip, sc, cx, fy = 0.0, 0.0, False, 1.0, W / 2, 0.0
    breathe = 1 + 0.008 * math.sin(2 * math.pi * t / 2.4)
    sway = 0.8 * math.sin(2 * math.pi * t / 3.1)
    if action == "none":
        return None
    if action == "walk_toward":
        k = ease(t / max(d * 0.7, 0.1))
        sc = 0.55 + 0.45 * k
        fy = -260 * (1 - k)
        if k < 1:
            bob = abs(math.sin(2 * math.pi * t * 2.2)) * 18 * sc
            rot = 1.6 * math.sin(2 * math.pi * t * 1.1)
        else:
            rot = sway
            sc *= breathe
    elif action in ("walk_in_left", "walk_in_right"):
        k = ease(t / max(d * 0.55, 0.1))
        if action == "walk_in_left":
            cx = -0.2 * W + 0.7 * W * k
        else:
            cx = 1.2 * W - 0.7 * W * k
            flip = True
        if k < 1:
            bob = abs(math.sin(2 * math.pi * t * 2.4)) * 20
            rot = 1.8 * math.sin(2 * math.pi * t * 1.2)
        else:
            rot = sway
            sc = breathe
    elif action == "run":
        k = t / max(d, 0.1)
        cx = -0.2 * W + 1.4 * W * k
        bob = abs(math.sin(2 * math.pi * t * 3.6)) * 34
        rot = 4.0
    elif action == "surprise":
        sc = 1 + 0.14 * math.exp(-5 * t)
        bob = abs(math.sin(min(t, 0.5) * math.pi * 2)) * 70 * math.exp(-4 * t)
        rot = sway
    else:
        sc = breathe
        rot = sway
    return sc * shot_scale, cx, fy, bob, rot, flip


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        scenes = json.load(f)["scenes"]
    if not os.path.exists("hero.png"):
        print("ERROR: hero.png nei. Age Make hero workflow chalao.")
        sys.exit(1)

    font = load_font(62)
    audio = find_audio()
    adur = duration(audio)
    total = adur + 0.6
    print(f"INFO: audio {adur:.1f} sec, scene {len(scenes)} ta")

    weights = None
    if os.path.exists("audio/timing.json"):
        with open("audio/timing.json", encoding="utf-8") as f:
            weights = json.load(f).get("weights")
    if not weights or len(weights) != len(scenes):
        weights = [max(len(s["narration_bn"]), 1) for s in scenes]
    wsum = float(sum(weights))
    durs = [total * w / wsum for w in weights]
    total_frames = int(round(total * FPS))

    hero0 = Image.open("hero.png").convert("RGBA")
    shadow0 = Image.new("RGBA", (400, 80), (0, 0, 0, 0))
    ImageDraw.Draw(shadow0).ellipse((20, 20, 380, 60), fill=(0, 0, 0, 110))
    shadow0 = shadow0.filter(ImageFilter.GaussianBlur(10))
    vignette = make_vignette()
    beam = make_beam()

    os.makedirs("tmp", exist_ok=True)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", audio,
           "-filter_complex", "[1:a]loudnorm=I=-16:TP=-2:LRA=11,aresample=44100[aud]",
           "-map", "0:v", "-map", "[aud]",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.2f}", "-movflags", "+faststart", OUT]
    log = open("tmp/ffmpeg.log", "w")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=log, stderr=log)

    written = 0
    prev_last = None
    t_start = 0.0
    for si, sc in enumerate(scenes):
        d = durs[si]
        t_end = t_start + d
        f0, f1 = int(round(t_start * FPS)), int(round(t_end * FPS))
        if si == len(scenes) - 1:
            f1 = total_frames
        n = max(f1 - f0, 1)

        img = f"images/scene_{si+1:02d}.jpg"
        if not os.path.exists(img):
            print("ERROR: background nei:", img)
            proc.kill()
            sys.exit(1)
        bg = Image.open(img).convert("RGB")
        bw, bh = int(W * BG_ZOOM), int(H * BG_ZOOM)
        scale = max(bw / bg.width, bh / bg.height)
        bg = bg.resize((int(bg.width * scale), int(bg.height * scale)), Image.LANCZOS)
        bg = bg.crop(((bg.width - bw) // 2, (bg.height - bh) // 2,
                      (bg.width - bw) // 2 + bw, (bg.height - bh) // 2 + bh))

        action = sc.get("hero", "stand")
        shot = sc.get("shot", "medium")
        effect = sc.get("effect", "none")
        cam = sc.get("camera", "push_in")
        shot_scale = SHOT_SCALE.get(shot, 1.0)
        parts = Particles(effect, si) if effect in ("sparkle", "dust") else None

        words = sc["narration_bn"].split()
        chunks = [" ".join(words[k:k + WORDS_PER_CAPTION]) for k in range(0, len(words), WORDS_PER_CAPTION)]
        clen = float(sum(len(c) for c in chunks)) or 1.0
        caps, tt = [], 0.0
        for ci, c in enumerate(chunks):
            cd = d * len(c) / clen
            p = f"tmp/cap_{si}_{ci}.png"
            make_caption_png(c, p, font, maxw=960)
            caps.append((tt, tt + cd, Image.open(p).convert("RGBA")))
            tt += cd

        for fi in range(n):
            t = fi / FPS
            p = fi / n
            z, cxf, cyf = camera_params(cam, p)
            vw, vh = bw / z, bh / z
            cx, cy = bw * cxf, bh * cyf
            if effect == "shake":
                amp = 16 * math.exp(-2.2 * t)
                cx += amp * math.sin(t * 47)
                cy += amp * math.cos(t * 39)
            x0 = min(max(cx - vw / 2, 0), bw - vw)
            y0 = min(max(cy - vh / 2, 0), bh - vh)
            frame = bg.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + vw, y0 + vh))

            if effect == "light_beam":
                a = 0.55 + 0.25 * math.sin(t * 2.0)
                b = beam.copy()
                b.putalpha(b.getchannel("A").point(lambda v: int(v * a)))
                frame = frame.convert("RGBA")
                frame.alpha_composite(b)
                frame = frame.convert("RGB")

            st = hero_state(action, t, p, d, shot_scale)
            if st is not None:
                hs, hx, hfy, bob, rot, flip = st
                hh = int(HERO_H * hs)
                hw = int(hero0.width * hh / hero0.height)
                hi = hero0.resize((max(hw, 2), max(hh, 2)), Image.BILINEAR)
                if flip:
                    hi = hi.transpose(Image.FLIP_LEFT_RIGHT)
                if abs(rot) > 0.05:
                    hi = hi.rotate(rot, resample=Image.BICUBIC, expand=True)
                feet = (360 + hh) if shot == "close" else FEET_Y
                feet = feet + hfy - bob
                if feet < H + 60:
                    sh_w = int(hw * 1.1)
                    sh = shadow0.resize((max(sh_w, 2), max(int(sh_w * 0.2), 2)), Image.BILINEAR)
                    frame.paste(sh, (int(hx - sh.width / 2), int(feet + bob - sh.height / 2)), sh)
                frame.paste(hi, (int(hx - hi.width / 2), int(feet - hi.height)), hi)

            if parts:
                parts.draw(frame, t)
            if effect == "flash" and t < 0.35:
                fl = Image.new("RGB", (W, H), (255, 255, 255))
                frame = Image.blend(frame, fl, 0.85 * (1 - t / 0.35))

            frame = ImageChops.multiply(frame, vignette)

            for (a, b, cimg) in caps:
                if a <= t < b:
                    frame.paste(cimg, (0, CAPTION_Y), cimg)
                    break

            if prev_last is not None and fi < 6:
                frame = Image.blend(prev_last, frame, (fi + 1) / 7.0)
            proc.stdin.write(frame.tobytes())
            written += 1
            if fi == n - 1:
                prev_last = frame.copy()
        print(f"OK: scene {si+1}/{len(scenes)} ({n} frame, hero={action}, shot={shot}, effect={effect}, camera={cam})")
        t_start = t_end

    proc.stdin.close()
    proc.wait()
    log.close()
    if proc.returncode != 0:
        print("ERROR: ffmpeg fail")
        print(open("tmp/ffmpeg.log").read()[-1500:])
        sys.exit(1)
    print(f"DONE: {OUT} ({os.path.getsize(OUT)//1024} KB, {total:.1f} second, {written} frame)")


if __name__ == "__main__":
    main()
