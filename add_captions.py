"""Burn Bengali captions + voice onto rocky_raw.mp4 -> video.mp4 (720x1280).
Input path as argv[1] (default rocky_raw.mp4, falls back to legacy raw3d.mp4).

Caption PNGs via Pillow+raqm (video.py helpers) so Bengali shaping is
correct - Blender text would break conjuncts. Timing from rocky3d_plan.
"""
import json
import os
import subprocess
import sys

from rocky3d_plan import build_plan, target_total
from video import duration, find_audio, load_font, make_caption_png

W, H = 720, 1280


def chunk_words(text, n=4):
    words, chunks = text.split(), []
    for k in range(0, len(words), n):
        chunks.append(" ".join(words[k:k + n]))
    if len(chunks) > 1 and len(chunks[-1].split()) <= 1:
        chunks[-2] += " " + chunks[-1]
        chunks.pop()
    return chunks or [text]


def caption_events(plan):
    events = []
    for s in plan["scenes"]:
        chunks = chunk_words(s["narration_bn"])
        step = s["duration"] / max(len(chunks), 1)
        for i, c in enumerate(chunks):
            events.append((s["start"] + i * step, s["start"] + (i + 1) * step, c))
    return events


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else (
        "rocky_raw.mp4" if os.path.exists("rocky_raw.mp4") else "raw3d.mp4")
    if not os.path.exists(src):
        print(f"ERROR: {src} nei, age make_rocky_video chalao")
        sys.exit(1)
    story = json.load(open("story.json", encoding="utf-8"))
    audio = find_audio()
    total = target_total(duration(audio))
    plan = build_plan(story, total)
    events = caption_events(plan)
    os.makedirs("tmp/caps", exist_ok=True)
    font = load_font(44)
    inputs = ["-i", src, "-i", audio]
    filters = [f"[0:v]scale={W}:{H}:flags=lanczos,fps=24[v0]"]
    for i, (t0, t1, text) in enumerate(events):
        path = f"tmp/caps/cap_{i:03d}.png"
        make_caption_png(text, path, font, maxw=640)
        inputs += ["-i", path]
        filters.append(f"[{i+2}:v]scale=720:-1[cap{i}]")
        filters.append(
            f"[v{i}][cap{i}]overlay=(W-w)/2:H-h-110:enable='between(t,{t0:.2f},{t1:.2f})'[v{i+1}]")
    title = str(story.get("title_bn") or "").strip()
    if title:
        tpath = "tmp/caps/title.png"
        make_caption_png(title, tpath, load_font(40), maxw=640)
        inputs += ["-i", tpath]
        ti = len(events) + 2
        filters.append(f"[{ti}:v]scale=720:-1[title]")
        filters.append(f"[v{len(events)}][title]overlay=(W-w)/2:70:enable='between(t,0,2.5)'[v{len(events)+1}]")
        events = events + [None]  # map index shift only
    filters.append(f"[1:a]apad=whole_dur={total:.2f},loudnorm=I=-16:TP=-2:LRA=11,aresample=44100[aud]")
    cmd = (["ffmpeg", "-y"] + inputs +
           ["-filter_complex", ";".join(filters),
            "-map", f"[v{len(events)}]", "-map", "[aud]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            "-t", f"{total:.2f}", "-movflags", "+faststart", "video.mp4"])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        sys.exit(1)
    print(f"DONE video.mp4 captions={len(events)} {total:.1f}s")


if __name__ == "__main__":
    main()
