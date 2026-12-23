"""Rocky 3D-cartoon story video: scene images -> cinematic clips -> rocky_raw.mp4.

Why not Blender primitives: the primitive Rocky/sets looked low-poly, ignored
the actual story (friend, danger, place), and took ~19 min on a CPU runner.
This pipeline renders each story scene as a Pixar-like 3D cartoon still with a
locked Rocky character description in EVERY prompt, then adds cinematic
camera movement (push/pull/pan), scene effects, Bengali voice (voice.py),
burned Bengali captions (add_captions.py) and music/SFX (audio_fx.py).

Honest limit: AI scene stills + camera movement, not true character
animation or lip-sync. Rocky's look is locked by description + fixed seed
family, but may vary slightly scene to scene.

Fallback chain so a video is ALWAYS produced:
Pollinations (key) -> Cloudflare SDXL -> Pollinations anon -> previous scene
image -> drawn placeholder scene. No watermark stripping. Secrets only from
environment (see backgrounds.py).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

from PIL import Image, ImageDraw

from rocky3d_plan import SET_COLORS, build_plan, detect_set, target_total
from video import duration, find_audio

W, H, FPS = 720, 1280, 24
OUT = "rocky_raw.mp4"
IMG_DIR = "images"
DEADLINE_MIN = 25

# Locked character: same words in every scene prompt = consistent Rocky.
ROCKY_LOCK = (
    "Rocky, the same cute chibi 3D cartoon boy explorer in every scene: "
    "big round head, very short neat wavy black hair (not long hair), big expressive brown eyes, "
    "olive green utility jacket over black t-shirt, brown backpack, "
    "holding up a shiny round brass compass in one hand, khaki shorts, brown boots"
)
STYLE_3D = (
    "Pixar-style 3D animated movie render, cute chibi characters, soft "
    "cinematic lighting, vivid saturated colours, highly detailed, "
    "vertical 9:16 composition, full scene with depth, "
    "NOT a photograph, NOT realistic human, NOT 2D cartoon, NOT anime, "
    "no text, no letters, no watermark, no logo"
)
NEGATIVE = (
    "photograph, photorealistic, realistic human, 2d cartoon, anime, "
    "flat illustration, text, letters, watermark, logo, blurry, deformed, "
    "extra fingers, extra limbs, duplicate character, crowd"
)


def scene_prompt(scene, index, total):
    """Build the locked 3D-cartoon prompt for one story scene."""
    action = str(scene.get("image_prompt_en") or "Rocky explores an adventure place").strip()
    kind = scene.get("type", "hero")
    if kind == "world" and index not in (0, total - 1):
        # Establishing / creature scene: Rocky small in frame, subject is star.
        subject = f"{action}. {ROCKY_LOCK}, seen small from behind at the edge of the scene, looking at it in wonder"
    elif kind == "action":
        subject = f"{ROCKY_LOCK}, close-up action shot: {action}"
    else:
        subject = f"{ROCKY_LOCK}, hero shot, clearly visible full body: {action}"
    return f"{subject}, {STYLE_3D}"


def placeholder_image(scene, path, index):
    """Drawn fallback scene (gradient sky, sun/moon, hills) - never fails."""
    sky, ground, accent = SET_COLORS.get(detect_set(scene), SET_COLORS["forest"])
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(255 * (sky[i] * (1 - t) + ground[i] * t)) for i in range(3)))
    d.ellipse([W * 0.62, H * 0.08, W * 0.62 + 150, H * 0.08 + 150],
              fill=tuple(int(255 * c) for c in accent) + (255,))
    for k, (base, alpha) in enumerate([(0.62, 120), (0.74, 170), (0.86, 230)]):
        pts = [(0, H)]
        for x in range(0, W + 60, 60):
            pts.append((x, H * base + ((x // 60 + k * 3 + index) % 3 - 1) * 45))
        pts.append((W, H))
        d.polygon(pts, fill=tuple(int(255 * c) for c in ground) + (alpha,))
    img.save(path, "JPEG", quality=90)
    return path


def fetch_images(scenes, offline=False):
    os.makedirs(IMG_DIR, exist_ok=True)
    paths, prev = [], None
    if offline:
        for i, sc in enumerate(scenes, 1):
            p = f"{IMG_DIR}/scene_{i:02d}.jpg"
            placeholder_image(sc, p, i)
            paths.append(p)
        print(f"INFO: offline placeholder images {len(paths)}")
        return paths
    import backgrounds  # providers + secret handling live there
    providers = backgrounds.build_providers()
    print("INFO: image provider order:", providers)
    deadline = time.time() + DEADLINE_MIN * 60
    dead = set()
    for i, sc in enumerate(scenes, 1):
        p = f"{IMG_DIR}/scene_{i:02d}.jpg"
        prompt = scene_prompt(sc, i - 1, len(scenes))
        prov = backgrounds.generate(prompt, NEGATIVE, p, 4200 + i * 11,
                                    providers, dead, deadline)
        if prov and os.path.exists(p) and os.path.getsize(p) > 5000:
            print(f"OK: scene {i}/{len(scenes)} image ({prov}, {os.path.getsize(p)//1024} KB)")
            prev = p
        elif prev:
            shutil.copy(prev, p)
            print(f"WARN: scene {i} image hoyni, ager scene reuse")
        else:
            placeholder_image(sc, p, i)
            prev = p
            print(f"WARN: scene {i} image hoyni, placeholder dilam")
        paths.append(p)
        if prov == "poll_anon":
            time.sleep(20)  # anon rate limit respect
    return paths


def clip_filter(camera, effect, frames):
    """ffmpeg vf: cover-crop, cinematic zoompan, optional shake/flash."""
    if camera == "pull_out":
        z = f"max(1.20-0.20*on/{frames},1.0)"
        x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif camera == "pan_left":
        z = "1.12"
        x, y = f"(iw-iw/zoom)*(1-on/{frames})", "ih/2-(ih/zoom/2)"
    elif camera == "pan_right":
        z = "1.12"
        x, y = f"(iw-iw/zoom)*(on/{frames})", "ih/2-(ih/zoom/2)"
    else:  # push_in
        z = f"min(1+0.20*on/{frames},1.20)"
        x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    vf = (f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop=1080:1920,"
          f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={FPS}")
    if effect == "shake":
        vf += ",crop=700:1244:x='10+6*sin(2*PI*t*9)':y='18+6*cos(2*PI*t*11)',scale=720:1280"
    elif effect == "flash":
        vf += ",fade=t=in:st=0:d=0.35:color=white"
    elif effect in ("sparkle", "light_beam"):
        vf += ",eq=brightness=0.04:saturation=1.15,vignette=PI/5"
    return vf


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        raise SystemExit(1)
    return r


def render(scenes, plan, images, out=OUT):
    os.makedirs("tmp/clips", exist_ok=True)
    clips = []
    for i, (sc, ps) in enumerate(zip(scenes, plan["scenes"]), 1):
        frames = max(int(round(ps["duration"] * FPS)), 2)
        clip = f"tmp/clips/clip_{i:02d}.mp4"
        run(["ffmpeg", "-y", "-i", images[i - 1],
             "-vf", clip_filter(sc.get("camera", "push_in"), sc.get("effect", "none"), frames),
             "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS), clip])
        clips.append(clip)
        print(f"OK: clip {i}/{len(scenes)} {ps['duration']:.1f}s {sc.get('camera')} {sc.get('effect')}")
    with open("tmp/clips/list.txt", "w") as f:
        for c in clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "tmp/clips/list.txt",
         "-c", "copy", out])
    print(f"DONE {out} {duration(out):.1f}s")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="placeholder images only (dry render)")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--seconds", type=float, default=0, help="force total duration (tests)")
    args = ap.parse_args()
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei, age story3.py chalao")
        sys.exit(1)
    story = json.load(open("story.json", encoding="utf-8"))
    scenes = story["scenes"]
    total = args.seconds or target_total(duration(find_audio()))
    plan = build_plan(story, total)
    images = fetch_images(scenes, offline=args.offline or os.environ.get("ROCKY_OFFLINE") == "1")
    render(scenes, plan, images, out=args.out)


if __name__ == "__main__":
    main()
