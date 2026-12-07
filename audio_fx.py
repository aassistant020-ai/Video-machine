import os
import sys
import json
import glob
import random
import subprocess
import wave

import numpy as np
from scipy.signal import lfilter, fftconvolve

SR = 44100
rng = np.random.default_rng()


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ERROR: command fail:", " ".join(cmd[:10]))
        print(r.stderr[-1500:])
        sys.exit(1)
    return r.stdout


def vid_duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "default=nw=1:nk=1", path]).strip())


def norm(x):
    return x / (np.abs(x).max() + 1e-9)


def lowpass(x, alpha):
    return lfilter([alpha], [1, -(1 - alpha)], x)


def tvec(sec):
    return np.arange(int(sec * SR)) / SR


def env_ar(n, attack, release):
    e = np.ones(n)
    a, r = int(attack * SR), int(release * SR)
    if a > 0:
        e[:a] = np.linspace(0, 1, a) ** 2
    if r > 0:
        e[-r:] = np.minimum(e[-r:], np.linspace(1, 0, r) ** 2)
    return e


def reverb(x, tail=1.8, wet=0.3):
    n = int(tail * SR)
    ir = rng.standard_normal(n) * np.exp(-np.linspace(0, 6, n))
    ir = lowpass(ir, 0.25)
    ir /= np.abs(ir).sum() + 1e-9
    y = fftconvolve(x, ir)[: len(x)]
    return (1 - wet) * x + wet * y * 6


def add(track, sig, start):
    s = int(start * SR)
    if s >= len(track) or s + len(sig) <= 0:
        return
    a = max(0, -s)
    e = min(len(sig), len(track) - s)
    track[s + a: s + e] += sig[a:e]


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


PROGS = [
    [(57, [0, 3, 7]), (53, [0, 4, 7]), (60, [0, 4, 7]), (55, [0, 4, 7])],  # Am F C G
    [(50, [0, 3, 7]), (58, [0, 4, 7]), (53, [0, 4, 7]), (57, [0, 4, 7])],  # Dm Bb F A
    [(52, [0, 3, 7]), (60, [0, 4, 7]), (55, [0, 4, 7]), (59, [0, 3, 7])],  # Em C G Bm
]


def pad(freq, sec):
    t = tvec(sec)
    y = np.zeros_like(t)
    for k in range(1, 6):
        y += np.sin(2 * np.pi * freq * k * t) / k
        y += np.sin(2 * np.pi * freq * 1.004 * k * t + 0.5) / k
    return y * (1 + 0.08 * np.sin(2 * np.pi * 0.3 * t))


def make_music(total):
    prog = random.choice(PROGS)
    seg = 5.5
    music = np.zeros(int(total * SR))
    i, t0 = 0, 0.0
    while t0 < total:
        root, iv = prog[i % len(prog)]
        L = seg + 1.5
        chord = np.zeros(int(L * SR))
        for k in iv:
            chord += pad(midi(root + 12 + k), L)
        chord += 1.2 * np.sin(2 * np.pi * midi(root - 12) * tvec(L))
        chord *= env_ar(len(chord), 1.6, 1.6)
        add(music, chord * 0.12, t0)
        # halka pluck arpeggio
        step = 0.6
        tt = t0
        while tt < t0 + seg:
            f = midi(root + 24 + random.choice(iv))
            n = tvec(1.4)
            pl = np.sin(2 * np.pi * f * n) * np.exp(-5 * n) + 0.3 * np.sin(2 * np.pi * 2 * f * n) * np.exp(-8 * n)
            add(music, pl * 0.05, tt)
            tt += step
        t0 += seg
        i += 1
    music = reverb(music, 2.0, 0.35)
    music *= env_ar(len(music), 1.5, 2.0)
    music /= (np.abs(music).max() + 1e-9)
    return music * 0.5


# ---------- sound effects ----------
def whoosh(sec=0.55):
    n = int(sec * SR)
    x = rng.standard_normal(n)
    x = lowpass(x, 0.35) - lowpass(x, 0.02)
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    return norm(x * e)


def thump(f=70, sec=0.5):
    t = tvec(sec)
    return np.sin(2 * np.pi * (f + 60 * np.exp(-30 * t)) * t) * np.exp(-9 * t)


def rumble(sec=2.4):
    n = int(sec * SR)
    x = lowpass(rng.standard_normal(n), 0.012) * 40
    t = tvec(sec)
    x += 0.5 * np.sin(2 * np.pi * 45 * t)
    x = norm(x * env_ar(n, 0.05, 1.2)) * 0.6
    th = thump(60, 0.6)
    x[: len(th)] += norm(th)
    return norm(x)


def magic_hit(sec=1.8):
    t = tvec(sec)
    riser_n = int(0.4 * SR)
    sweep = np.sin(2 * np.pi * np.cumsum(np.linspace(400, 1800, riser_n)) / SR) * np.linspace(0, 0.5, riser_n)
    chime = sum(np.sin(2 * np.pi * f * t) * np.exp(-2.5 * t) for f in (880, 1320, 1760, 2640)) * 0.25
    out = np.zeros(riser_n + len(t))
    out[:riser_n] += sweep
    out[riser_n:] += chime
    return norm(out)


def twinkle():
    t = tvec(0.5)
    f = random.choice([2093, 2637, 3136, 3520])
    return np.sin(2 * np.pi * f * t) * np.exp(-9 * t)


def swell(sec=3.0):
    t = tvec(sec)
    y = sum(np.sin(2 * np.pi * f * t) for f in (220, 330, 440, 660)) * 0.15
    return norm(y * env_ar(len(t), 1.8, 1.0))


def wind(sec):
    n = int(sec * SR)
    x = lowpass(rng.standard_normal(n), 0.04) * 10
    t = tvec(sec)
    x *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * t)
    return norm(x * env_ar(n, 0.8, 0.8))


def footstep():
    n = int(0.12 * SR)
    noise = lowpass(rng.standard_normal(n), 0.2) * np.exp(-np.linspace(0, 12, n)) * 3
    t = tvec(0.12)
    return norm(noise + np.sin(2 * np.pi * 85 * t) * np.exp(-30 * t))


def make_sfx(total, scenes, durs):
    sfx = np.zeros(int(total * SR))
    t0 = 0.0
    for i, (sc, d) in enumerate(zip(scenes, durs)):
        if i > 0:
            add(sfx, whoosh() * 0.35, t0 - 0.1)
        eff = sc.get("effect", "none")
        act = sc.get("hero", "none")
        if eff == "shake":
            add(sfx, rumble(min(2.6, d + 0.5)) * 0.8, t0)
        elif eff == "flash":
            add(sfx, magic_hit() * 0.5, t0 - 0.35)
        elif eff == "sparkle":
            tt = t0 + 0.2
            while tt < t0 + d - 0.3:
                add(sfx, twinkle() * 0.22, tt)
                tt += random.uniform(0.15, 0.5)
        elif eff == "light_beam":
            add(sfx, swell(min(3.0, d + 0.5)) * 0.3, t0)
        elif eff == "dust":
            add(sfx, wind(d) * 0.16, t0)
        if act in ("walk_toward", "walk_in_left", "walk_in_right", "run"):
            span = d * (0.7 if act == "walk_toward" else 0.55 if act != "run" else 1.0)
            step = 0.26 if act == "run" else 0.5
            tt = t0 + 0.1
            while tt < t0 + span:
                add(sfx, footstep() * 0.4, tt)
                tt += step
        t0 += d
    return np.tanh(sfx * 1.2) * 0.9


def write_wav(path, mono):
    st = np.clip(mono, -1, 1)
    data = (np.stack([st, st], axis=1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def pick_music_file():
    files = []
    for ext in ("mp3", "wav", "m4a", "ogg"):
        files += glob.glob(f"music/*.{ext}")
    return random.choice(files) if files else None


def main():
    src = "video.mp4"
    out = "final.mp4"
    if not os.path.exists(src):
        print("ERROR: video.mp4 nei.")
        sys.exit(1)
    total = vid_duration(src)
    with open("story.json", encoding="utf-8") as f:
        scenes = json.load(f)["scenes"]
    weights = None
    if os.path.exists("audio/timing.json"):
        with open("audio/timing.json", encoding="utf-8") as f:
            weights = json.load(f).get("weights")
    if not weights or len(weights) != len(scenes):
        weights = [max(len(s["narration_bn"]), 1) for s in scenes]
    ws = float(sum(weights))
    durs = [total * w / ws for w in weights]

    os.makedirs("tmp", exist_ok=True)
    music_file = pick_music_file()
    if music_file:
        print("INFO: music file use hochche:", music_file)
        music_in = music_file
    else:
        print("INFO: music/ folder e kono file nei, nijei toiri korchi")
        write_wav("tmp/music.wav", make_music(total))
        music_in = "tmp/music.wav"
    write_wav("tmp/sfx.wav", make_sfx(total, scenes, durs))

    fc = (
        f"[1:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.55,"
        f"atrim=0:{total:.2f},afade=t=in:d=1.5,afade=t=out:st={max(total-2.5,0):.2f}:d=2.5[m];"
        "[0:a]aformat=channel_layouts=stereo,asplit=2[v1][v2];"
        "[m][v1]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=400:makeup=1[md];"
        "[2:a]volume=0.6[sf];"
        "[v2][md][sf]amix=inputs=3:duration=first:normalize=0:dropout_transition=0,"
        "alimiter=limit=0.89[aout]"
    )
    cmd = ["ffmpeg", "-y", "-i", src, "-stream_loop", "-1", "-i", music_in, "-i", "tmp/sfx.wav",
           "-filter_complex", fc, "-map", "0:v", "-map", "[aout]",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}",
           "-movflags", "+faststart", out]
    run(cmd)
    print(f"DONE: {out} ({os.path.getsize(out)//1024} KB, {total:.1f} second)")


if __name__ == "__main__":
    main()
