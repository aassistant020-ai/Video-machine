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
CAPTION_Y = 1480
WORDS_PER_CAPTION = 4
BG_ZOOM = 1.35
DEFAULT_PLACE = {"ground_y": 0.82, "hero_x": 0.5, "hero_h": 0.55}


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


def chunk_words(text, n=4):
    words = text.split()
    chunks = [words[k:k + n] for k in range(0, len(words), n)]
    if len(chunks) > 1 and len(chunks[-1]) <= 1:  # ekla shobdo age-r sathe jure dei
        chunks[-2] += chunks[-1]
        chunks.pop()
    return [" ".join(c) for c in chunks]


def prepare_hero(hero0, small_bg, hx, gy):
    """background-er rong ar alo onujayi hero ke ektu tint kori, edge norom kori"""
    sw, sh = small_bg.size
    x0, x1 = int(max(hx - 0.18, 0) * sw), int(min(hx + 0.18, 1) * sw)
    y0, y1 = int(max(gy - 0.14, 0) * sh), int(min(gy + 0.05, 1) * sh)
    region = np.array(small_bg.crop((x0, y0, max(x1, x0 + 1), max(y1, y0 + 1))), dtype=np.float32)
    amb = region.reshape(-1, 3).mean(axis=0) + 1e-3
    lum = np.array(small_bg, dtype=np.float32).mean() / 255.0
    cast = amb / amb.mean()
    f = 1 + 0.35 * (cast - 1)
    b = float(np.clip(0.62 + 0.75 * lum, 0.72, 1.05))
    arr = np.array(hero0, dtype=np.float32)
    arr[:, :, :3] = np.clip(arr[:, :, :3] * f * b, 0, 255)
    out = Image.fromarray(arr.astype("uint8"), "RGBA")
    alpha = out.getchannel("A").filter(ImageFilter.GaussianBlur(0.8))
    out.putalpha(alpha)
    return out


def hero_motion(action, t, d):
    m = {"scale": 1.0, "u": None, "dv": 0.0, "bob": 0.0, "rot": 0.0, "flip": False}
    breathe = 1 + 0.008 * math.sin(2 * math.pi * t / 2.4)
    sway = 0.8 * math.sin(2 * math.pi * t / 3.1)
    if action == "walk_toward":
        k = ease(t / max(d * 0.7, 0.1))
        m["scale"] = 0.7 + 0.3 * k
        m["dv"] = -0.07 * (1 - k)
        if k < 1:
            m["bob"] = abs(math.sin(2 * math.pi * t * 2.2)) * 16
            m["rot"] = 1.6 * math.sin(2 * math.pi * t * 1.1)
        else:
            m["rot"] = sway
            m["scale"] *= breathe
    elif action in ("walk_in_left", "walk_in_right"):
        k = ease(t / max(d * 0.55, 0.1))
        m["u"] = ("L", k) if action == "walk_in_left" else ("R", k)
        m["flip"] = action == "walk_in_right"
        if k < 1:
            m["bob"] = abs(math.sin(2 * math.pi * t * 2.4)) * 18
            m["rot"] = 1.8 * math.sin(2 * math.pi * t * 1.2)
        else:
            m["rot"] = sway
            m["scale"] = breathe
    elif action == "run":
        k = t / max(d, 0.1)
        m["u"] = ("RUN", k)
        m["bob"] = abs(math.sin(2 * math.pi * t * 3.6)) * 30
        m["rot"] = 4.0
    elif action == "surprise":
        m["scale"] = 1 + 0.14 * math.exp(-5 * t)
        m["bob"] = abs(math.sin(min(t, 0.5) * math.pi * 2)) * 60 * math.exp(-4 * t)
        m["rot"] = sway
    else:
        m["scale"] = breathe
        m["rot"] = sway
    return m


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
    ImageDraw.Draw(shadow0).ellipse((20, 20, 380, 60), fill=(0, 0, 0, 120))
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
        orig = Image.open(img).convert("RGB")
        bw, bh = int(W * BG_ZOOM), int(H * BG_ZOOM)
        scale = max(bw / orig.width, bh / orig.height)
        rw, rh = int(orig.width * scale), int(orig.height * scale)
        cropx, cropy = (rw - bw) // 2, (rh - bh) // 2
        bg = orig.resize((rw, rh), Image.LANCZOS).crop((cropx, cropy, cropx + bw, cropy + bh))
        small_bg = orig.resize((96, 170), Image.BILINEAR)

        action = sc.get("hero", "stand")
        shot = sc.get("shot", "medium")
        effect = sc.get("effect", "none")
        cam = sc.get("camera", "push_in")
        place = dict(DEFAULT_PLACE)
        place.update(sc.get("place") or {})
        gy, hx, hfrac = place["ground_y"], place["hero_x"], place["hero_h"]
        hero_img = prepare_hero(hero0, small_bg, hx, gy) if action != "none" else None
        parts = Particles(effect, si) if effect in ("sparkle", "dust") else None

        caps, tt = [], 0.0
        chunks = chunk_words(sc["narration_bn"], WORDS_PER_CAPTION)
        clen = float(sum(len(c) for c in chunks)) or 1.0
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

            if hero_img is not None:
                m = hero_motion(action, t, d)
                u = hx
                if m["u"] is not None:
                    kind, k = m["u"]
                    if kind == "L":
                        u = -0.15 + (hx + 0.15) * k
                    elif kind == "R":
                        u = 1.15 - (1.15 - hx) * k
                    else:
                        u = -0.2 + 1.4 * k
                v = gy + m["dv"]
                # world (background) position -> screen position
                sx = ((u * rw - cropx) - x0) / vw * W
                sy = ((v * rh - cropy) - y0) / vh * H
                if shot == "close":
                    hh = int(1780 * m["scale"])
                    sx = W * (0.5 + (hx - 0.5) * 0.4)
                    sy = 360 + hh
                else:
                    hh = int(hfrac * rh * (H / vh) * m["scale"])
                hh = max(hh, 8)
                hw = max(int(hero_img.width * hh / hero_img.height), 2)
                hi = hero_img.resize((hw, hh), Image.BILINEAR)
                if m["flip"]:
                    hi = hi.transpose(Image.FLIP_LEFT_RIGHT)
                if abs(m["rot"]) > 0.05:
                    hi = hi.rotate(m["rot"], resample=Image.BICUBIC, expand=True)
                feet = sy - m["bob"]
                if feet < H + 60:
                    sh_w = max(int(hw * 1.15), 4)
                    sh = shadow0.resize((sh_w, max(int(sh_w * 0.2), 2)), Image.BILINEAR)
                    frame.paste(sh, (int(sx - sh.width / 2), int(sy - sh.height / 2)), sh)
                frame.paste(hi, (int(sx - hi.width / 2), int(feet - hi.height)), hi)

            if parts:
                parts.draw(frame, t)
            if effect == "flash" and t < 0.35:
                fl = Image.new("RGB", (W, H), (255, 255, 255))
                frame = Image.blend(frame, fl, 0.85 * (1 - t / 0.35))

            frame = ImageChops.multiply(frame, vignette)

            # age scene-er crossfade, tarpor caption (jate caption bhoot na dekhay)
            if prev_last is not None and fi < 6:
                frame = Image.blend(prev_last, frame, (fi + 1) / 7.0)
            if fi == n - 1:
                prev_last = frame.copy()

            for (a, b, cimg) in caps:
                if a <= t < b:
                    frame.paste(cimg, (0, CAPTION_Y), cimg)
                    break

            proc.stdin.write(frame.tobytes())
            written += 1
        print(f"OK: scene {si+1}/{len(scenes)} ({n} frame, hero={action}, shot={shot}, effect={effect}, camera={cam}, ground_y={gy}, hero_x={hx})")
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
