import os
import sys
import subprocess

MAX_BYTES = int(4.6 * 1024 * 1024)  # Make free plan e 5 MB limit
AUDIO_K = 96


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ERROR: command fail:", " ".join(cmd[:10]))
        print(r.stderr[-1500:])
        sys.exit(1)
    return r.stdout


def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "default=nw=1:nk=1", path]).strip())


def encode(src, out, vbr):
    log = "tmp/pass"
    os.makedirs("tmp", exist_ok=True)
    common = ["-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-preset", "slow",
              "-b:v", f"{vbr}k", "-maxrate", f"{int(vbr * 1.4)}k", "-bufsize", f"{int(vbr * 2)}k",
              "-pix_fmt", "yuv420p", "-passlogfile", log]
    run(["ffmpeg", "-y", "-i", src] + common + ["-pass", "1", "-an", "-f", "null", "/dev/null"])
    run(["ffmpeg", "-y", "-i", src] + common + ["-pass", "2", "-c:a", "aac", "-b:a", f"{AUDIO_K}k",
                                               "-ac", "2", "-movflags", "+faststart", out])


def main():
    src, out = "final.mp4", "short.mp4"
    if not os.path.exists(src):
        print("ERROR: final.mp4 nei.")
        sys.exit(1)
    dur = duration(src)
    vbr = int(MAX_BYTES * 8 / dur / 1000 - AUDIO_K - 20)
    vbr = max(min(vbr, 3500), 250)
    for attempt in range(4):
        encode(src, out, vbr)
        size = os.path.getsize(out)
        print(f"INFO: try {attempt+1}: video {vbr} kbps, {size/1024/1024:.2f} MB")
        if size <= MAX_BYTES:
            break
        vbr = int(vbr * 0.82)
    if os.path.getsize(out) > 5 * 1024 * 1024:
        print("WARN: ekhono 5 MB er beshi, Make free plan e upload fail korte pare")
    print(f"DONE: {out} ({os.path.getsize(out)/1024/1024:.2f} MB, {dur:.1f} second)")


if __name__ == "__main__":
    main()
