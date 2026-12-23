import os
import sys
import json
import math
import subprocess

FPS = 30
W, H = 1080, 1920
FONT = "Noto Sans Bengali"


def run(cmd, fatal=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ERROR: command fail:", " ".join(cmd[:8]), "...")
        print(r.stderr[-1500:])
        if fatal:
            sys.exit(1)
    return r


def audio_duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path])
    return float(r.stdout.strip())


def find_audio():
    for p in ("audio/full.wav", "audio/full.mp3"):
        if os.path.exists(p):
            return p
    print("ERROR: audio/full.wav ba full.mp3 paoa jayni. Age voice.py chalate hobe.")
    sys.exit(1)


def make_clip(img, out, dur, zoom_in):
    frames = max(int(math.ceil(dur * FPS)), 1)
    if zoom_in:
        z = f"1+0.15*on/{frames}"
    else:
        z = f"1.15-0.15*on/{frames}"
    vf = (
        "scale=1620:2880:force_original_aspect_ratio=increase:flags=lanczos,"
        "crop=1620:2880,"
        f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
        "unsharp=5:5:0.7:5:5:0.0"
    )
    run(["ffmpeg", "-y", "-i", img, "-vf", vf, "-frames:v", str(frames),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", str(FPS), out])


def ts(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def clean(text):
    return text.replace("{", "").replace("}", "").replace("\n", " ").strip()


def write_ass(scenes, durs, path):
    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{FONT},74,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,"
        "1,0,0,0,100,100,0,0,1,6,2,2,70,70,360,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = []
    t = 0.0
    for text, dur in zip(scenes, durs):
        words = clean(text).split()
        chunks = [" ".join(words[i:i + 4]) for i in range(0, len(words), 4)] or [""]
        total_chars = sum(len(c) for c in chunks) or 1
        cs = t
        for c in chunks:
            cd = dur * len(c) / total_chars
            lines.append(f"Dialogue: 0,{ts(cs)},{ts(cs + cd)},Default,,0,0,0,,{c}")
            cs += cd
        t += dur
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(lines) + "\n")


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        scenes = [s["narration_bn"].strip() for s in json.load(f)["scenes"]]

    audio = find_audio()
    total = audio_duration(audio)
    print(f"INFO: audio {audio}, {total:.1f} second")

    weights = [len(s) for s in scenes]
    if os.path.exists("audio/timing.json"):
        try:
            with open("audio/timing.json", encoding="utf-8") as f:
                w = json.load(f)["weights"]
            if len(w) == len(scenes):
                weights = w
        except Exception:
            pass
    sw = sum(weights) or 1
    durs = [total * w / sw for w in weights]
    durs[-1] += 0.5  # shesh e ektu pause

    os.makedirs("clips", exist_ok=True)
    clips = []
    for i, d in enumerate(durs, start=1):
        img = f"images/scene_{i:02d}.jpg"
        if not os.path.exists(img):
            print("ERROR: image nei:", img)
            sys.exit(1)
        out = f"clips/clip_{i:02d}.mp4"
        make_clip(img, out, d, zoom_in=(i % 2 == 1))
        clips.append(out)
        print(f"OK: clip {i}/{len(durs)} ({d:.1f}s)")

    with open("clips/list.txt", "w") as f:
        for c in clips:
            f.write(f"file '{os.path.basename(c)}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "clips/list.txt",
         "-c", "copy", "silent.mp4"])

    write_ass(scenes, durs, "captions.ass")

    base = ["ffmpeg", "-y", "-i", "silent.mp4", "-i", audio]
    enc = ["-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", "-shortest", "video.mp4"]
    r = run(base + ["-vf", "subtitles=captions.ass"] + enc, fatal=False)
    if r.returncode != 0:
        print("WARN: caption chhara video banachchi")
        run(base + enc)

    size = os.path.getsize("video.mp4") / 1024 / 1024
    print(f"DONE: video.mp4 toiri ({size:.1f} MB)")


if __name__ == "__main__":
    main()
