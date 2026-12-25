#!/usr/bin/env python3
"""Rocky rich painted 2D pipeline (Alex locked style 2026-12-24).

STYLE LOCK (Alex, 2026-12-25): "erokom same style short upload hobe
daily. J gulo daily changes korte bolechi segulo change korbe just.
R erokom style ei rakho."
Mane FIXED thakbe: rich painted 2D style, locked voice, no captions,
one speaker per scene (sudhu speaker-er mukh norbe), visual-entity
gate (dialogue-e ja bolbe visual-e tai dekhabe).
Daily CHANGE hobe sudhu: topic, place, side character, lesson.
Alex notun sample pass na kora porjonto keu style bodlabe na.

Rich painterly Indian-village cartoon: layered textured backgrounds
(brush-dab foliage/sky/ground, detailed houses/stall/river), shaded
expressive characters, camera pan/zoom, walk/gesture/wave acting.
One speaker per scene: only the speaker's mouth moves; listeners
react (blink/nod/head-tilt) with mouths closed. Narrator lines:
nobody's mouth moves. NO captions (caption bad), NO in-video text,
NO moral card.
Modes: short 720x1280 ~59s / long 1280x720 / sample 1280x720 60s.
Voice: locked edge-tts Bengali (Rocky Tanishaa / dadu Bashkar /
narrator Pradeep), Muse tts local fallback, gTTS last fallback.
Honest note: this is a rich 2D cartoon renderer, not AI video
generation; it cannot pixel-match an AI-generated sample.
"""
import argparse, math, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1280, 720, 24
BGS = {"road", "road2", "chai", "home", "forest", "forest_edge",
       "river", "courtyard", "field", "school", "market"}
FONT = "/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf"
LINES = [
 (0.5, 6.0, "road", "narr", "ঝমঝম বৃষ্টি! রকি গ্রামের কাদা রাস্তা দিয়ে হেঁটে চলেছে।", ["rain"]),
 (6.0, 12.0, "road", "rocky", "উফ! বৃষ্টিতে পুরো ভিজে গেলাম। সামনে একটা চায়ের দোকান দেখছি!", ["rain", "tea_stall"]),
 (12.0, 18.0, "chai", "old", "এসো বাবা, এসো! এই বৃষ্টিতে কোথায় যাচ্ছ তুমি?", ["rain"]),
 (18.0, 24.0, "chai", "rocky", "দাদু, আমি রকি। নদীর ওপারের গ্রামে যাব, কিন্তু রাস্তা ডুবে গেছে।"),
 (24.0, 30.0, "chai", "old", "চিন্তা করো না। আগে গরম চা খাও, তারপর আমি পথ দেখিয়ে দেব।"),
 (30.0, 36.0, "home", "narr", "দাদু রকিকে নিজের ঘরে নিয়ে গেলেন, শুকনো কাপড় আর খাবার দিলেন।"),
 (36.0, 42.0, "home", "rocky", "দাদু, আপনি এত গরিব হয়েও আমাকে সব দিলেন কেন?"),
 (42.0, 48.0, "home", "old", "বাবা, মানুষের আসল সম্পদ টাকা নয়, মানুষের পাশে দাঁড়ানো।"),
 (48.0, 54.0, "road2", "narr", "বৃষ্টি থামলে দাদু রকিকে নদীর ঘাট পর্যন্ত এগিয়ে দিলেন।", ["rain"]),
 (54.0, 60.0, "road2", "rocky", "ধন্যবাদ দাদু! আমিও একদিন অন্যের পাশে দাঁড়াব। এটাই আমার প্রতিজ্ঞা।"),
]
DUR = 60.0

def lerp(a, b, t): return a + (b - a) * max(0.0, min(1.0, t))
def mix(c1, c2, t): return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))
def shade(c, f): return tuple(max(0, min(255, int(v * f))) for v in c)

# ---------- painterly helpers ----------
def vgrad(d, box, top, bot):
    x0, y0, x1, y1 = box
    for y in range(int(y0), int(y1)):
        d.line([(x0, y), (x1, y)], fill=mix(top, bot, (y - y0) / max(y1 - y0, 1)))

def dabs(d, rng, box, colors, n, rmin, rmax, alpha=255):
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        r = rng.uniform(rmin, rmax)
        c = rng.choice(colors)
        if alpha < 255: c = c + (alpha,)
        d.ellipse([x - r, y - r * 0.55, x + r, y + r * 0.55], fill=c)

def brush(d, rng, box, colors, n, length=46, width=7):
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        ln = rng.uniform(length * 0.4, length)
        d.line([(x, y), (x + ln, y + rng.uniform(-4, 4))],
               fill=rng.choice(colors), width=max(2, int(rng.uniform(2, width))))

_GRAIN = {}
def grain(im, strength=14):
    if im.size not in _GRAIN:
        rng = random.Random(42)
        g = Image.new("L", im.size)
        g.putdata([128 + rng.randint(-strength, strength)
                   for _ in range(im.size[0] * im.size[1])])
        _GRAIN[im.size] = g.filter(ImageFilter.GaussianBlur(0.6)).convert("RGB")
    return Image.blend(im, _GRAIN[im.size], 0.07)

_VIG = {}
def vignette(im):
    if im.size not in _VIG:
        w, h = im.size
        v = Image.new("L", (w // 4, h // 4), 0)
        d = ImageDraw.Draw(v)
        d.ellipse([-w // 8, -h // 8, w // 4 + w // 8, h // 4 + h // 8],
                  fill=255)
        v = v.resize((w, h)).filter(ImageFilter.GaussianBlur(60))
        dark = Image.new("RGB", (w, h), (24, 20, 16))
        _VIG[im.size] = (dark, v)
    dark, v = _VIG[im.size]
    return Image.composite(im, Image.blend(im, dark, 0.42), v)

# ---------- scenery pieces (design space: width Wc, horizon hy) ----------
def tree_rich(d, rng, x, y, s, dark=False):
    # trunk with bark strokes + roots
    d.polygon([(x - 16*s, y), (x + 16*s, y), (x + 7*s, y - 170*s),
               (x - 7*s, y - 170*s)], fill=(96, 66, 42))
    for i in range(7):
        bx = x + rng.uniform(-11, 11) * s
        d.line([(bx, y - 6*s), (bx + rng.uniform(-5, 5)*s, y - 160*s)],
               fill=rng.choice([(74, 50, 32), (122, 88, 56)]), width=max(2, int(3*s)))
    for dx in (-1, 1):
        d.polygon([(x, y - 26*s), (x + dx*44*s, y), (x + dx*10*s, y)],
                  fill=(86, 58, 38))
    # branches
    for dx, dy in [(-70, -210), (66, -226), (-30, -252), (34, -258)]:
        d.line([(x, y - 150*s), (x + dx*s, y + dy*s)], fill=(90, 62, 40),
               width=max(3, int(9*s)))
    greens = ([(34, 92, 44), (44, 112, 50), (58, 132, 58), (76, 150, 66),
               (104, 168, 80)] if not dark else
              [(26, 74, 38), (36, 94, 44), (48, 112, 50), (64, 128, 58)])
    # canopy: layered dabs, dark base -> light top
    for layer, (cy, spread, cols) in enumerate([
            (-215, 120, greens[:2]), (-238, 104, greens[1:3]),
            (-262, 82, greens[2:4]), (-282, 54, greens[3:])]):
        dabs(d, rng, (x - spread*s, y + (cy - 52)*s, x + spread*s,
                      y + (cy + 52)*s), cols, 90, 13*s, 30*s)
    # hanging vines + fruit dots
    for i in range(6):
        vx = x + rng.uniform(-95, 95) * s
        d.line([(vx, y - 205*s), (vx + rng.uniform(-8, 8)*s, y - 140*s)],
               fill=(52, 116, 56), width=max(2, int(3*s)))
    for i in range(10):
        fx, fy = x + rng.uniform(-100, 100)*s, y + rng.uniform(-290, -190)*s
        d.ellipse([fx-5*s, fy-5*s, fx+5*s, fy+5*s], fill=(240, 170, 60))

def house_rich(d, rng, x, y, s, wall=(214, 182, 138), roof=(166, 84, 58),
               lit=True, tin=False):
    # side wall (depth) + front wall with plaster texture
    d.polygon([(x + 300*s, y), (x + 356*s, y - 34*s), (x + 356*s, y - 184*s),
               (x + 300*s, y - 150*s)], fill=shade(wall, 0.82))
    d.rectangle([x, y - 150*s, x + 300*s, y], fill=wall)
    brush(d, rng, (x, y - 148*s, x + 298*s, y - 4*s),
          [shade(wall, 0.92), shade(wall, 1.06), shade(wall, 0.86)], 60, 40*s, 6*s)
    d.rectangle([x, y - 150*s, x + 300*s, y], outline=(122, 94, 62),
                width=max(2, int(3*s)))
    # roof: tiled rows or tin sheets, ridge + shadow eave
    d.polygon([(x - 42*s, y - 148*s), (x + 398*s, y - 182*s),
               (x + 330*s, y - 262*s), (x + 30*s, y - 238*s)], fill=roof)
    for r in range(5):
        yy = y - (158 + r * 17) * s
        d.line([(x - 34*s + r*13*s, yy), (x + 388*s - r*14*s, yy - 30*s)],
               fill=shade(roof, 0.78), width=max(2, int(4*s)))
        for i in range(12):
            tx = x - 20*s + i * 34*s + r * 12*s
            d.arc([tx, yy - 16*s, tx + 30*s, yy + 4*s], 0, 180,
                  fill=shade(roof, 1.12), width=max(2, int(3*s)))
    d.line([(x + 30*s, y - 238*s), (x + 330*s, y - 262*s)],
           fill=shade(roof, 1.25), width=max(3, int(7*s)))
    d.rectangle([x - 6*s, y - 152*s, x + 306*s, y - 138*s],
                fill=(0, 0, 0))
    # door with planks + step
    d.rectangle([x + 122*s, y - 118*s, x + 188*s, y], fill=(104, 68, 40),
                outline=(72, 46, 26), width=max(2, int(3*s)))
    for i in range(4):
        d.line([(x + (136 + i*14)*s, y - 116*s), (x + (136 + i*14)*s, y - 2*s)],
               fill=(84, 54, 32), width=max(2, int(3*s)))
    d.ellipse([x + 168*s, y - 64*s, x + 182*s, y - 50*s], fill=(226, 186, 96))
    d.rectangle([x + 108*s, y - 8*s, x + 202*s, y + 4*s], fill=(150, 138, 122))
    # windows: frame, glow/curtain, sill plants
    for wx in (x + 34*s, x + 222*s):
        d.rectangle([wx - 6*s, y - 128*s, wx + 62*s, y - 54*s],
                    fill=(96, 68, 42))
        d.rectangle([wx, y - 122*s, wx + 56*s, y - 60*s],
                    fill=(255, 202, 100) if lit else (96, 140, 168))
        if lit:
            dabs(d, rng, (wx, y - 122*s, wx + 56*s, y - 60*s),
                 [(255, 222, 140), (250, 190, 92)], 16, 6*s, 13*s)
        d.polygon([(wx, y - 122*s), (wx + 20*s, y - 122*s), (wx + 12*s, y - 60*s),
                   (wx, y - 60*s)], fill=(178, 74, 84))
        d.polygon([(wx + 56*s, y - 122*s), (wx + 36*s, y - 122*s),
                   (wx + 44*s, y - 60*s), (wx + 56*s, y - 60*s)],
                  fill=(178, 74, 84))
        d.line([(wx + 28*s, y - 122*s), (wx + 28*s, y - 60*s)],
               fill=(96, 68, 42), width=max(2, int(3*s)))
        d.rectangle([wx - 8*s, y - 56*s, wx + 64*s, y - 46*s],
                    fill=(140, 102, 64))
        for i in range(5):
            px = wx + rng.uniform(0, 52) * s
            d.ellipse([px, y - 66*s, px + 13*s, y - 52*s],
                      fill=rng.choice([(66, 140, 70), (230, 120, 140),
                                       (245, 180, 80)]))
    # hay stack / pots beside house
    for i, (px, pr) in enumerate([(x - 34*s, 20*s), (x - 8*s, 15*s)]):
        d.polygon([(px - pr, y), (px + pr, y), (px + pr*0.6, y - pr*1.7),
                   (px - pr*0.6, y - pr*1.7)], fill=(176, 104, 70))
        d.ellipse([px - pr*0.62, y - pr*1.85, px + pr*0.62, y - pr*1.55],
                  fill=(150, 86, 56))

def bush(d, rng, x, y, s, flowers=True):
    greens = [(40, 104, 50), (56, 128, 60), (76, 150, 70), (104, 172, 86)]
    for layer, (cy, spread) in enumerate([(0, 74), (-26, 58), (-48, 38)]):
        dabs(d, rng, (x - spread*s, y + (cy - 30)*s, x + spread*s,
                      y + (cy + 26)*s), greens[layer:layer+2], 60, 11*s, 24*s)
    if flowers:
        for i in range(16):
            fx = x + rng.uniform(-66, 66) * s
            fy = y + rng.uniform(-62, 4) * s
            c = rng.choice([(240, 120, 150), (252, 200, 84), (255, 255, 255),
                            (226, 96, 96), (196, 140, 240)])
            for dx, dy in [(0, -6), (6, 0), (0, 6), (-6, 0)]:
                d.ellipse([fx + (dx-5)*s, fy + (dy-5)*s, fx + (dx+5)*s,
                           fy + (dy+5)*s], fill=c)
            d.ellipse([fx-3.5*s, fy-3.5*s, fx+3.5*s, fy+3.5*s],
                      fill=(250, 190, 60))

def grass_fg(d, rng, Wc, Hc, y0):
    for i in range(240):
        x = rng.uniform(0, Wc); y = rng.uniform(y0, Hc)
        hgt = rng.uniform(16, 44) * (0.5 + (y - y0) / max(Hc - y0, 1))
        c = rng.choice([(52, 122, 56), (70, 146, 64), (92, 166, 76),
                        (44, 106, 50)])
        for dx in (-7, 0, 7):
            d.line([(x, y), (x + dx + rng.uniform(-4, 4), y - hgt)],
                   fill=c, width=3)
    for i in range(36):
        x, y = rng.uniform(0, Wc), rng.uniform(y0 + 30, Hc - 8)
        c = rng.choice([(245, 130, 160), (255, 208, 90), (255, 255, 255)])
        d.ellipse([x-6, y-6, x+6, y+6], fill=c)
        d.ellipse([x-2.5, y-2.5, x+2.5, y+2.5], fill=(250, 190, 60))

# ---------- rich backgrounds (static painted, cached) ----------
def _sky_paint(d, rng, Wc, hy, top, bot, sun=None, dark=False):
    vgrad(d, (0, 0, Wc, hy), top, bot)
    brush(d, rng, (0, 0, Wc, hy * 0.8),
          [mix(top, bot, 0.3), mix(top, bot, 0.6)], 90, 90, 9)
    if sun:
        sx, sy = sun
        for r, a in [(150, 36), (104, 52), (70, 80)]:
            d.ellipse([sx-r, sy-r, sx+r, sy+r], fill=(255, 226, 140, a))
        d.ellipse([sx-46, sy-46, sx+46, sy+46], fill=(255, 232, 150))
    # clouds: soft dab clusters
    for i in range(7):
        cx, cy = rng.uniform(0, Wc), rng.uniform(26, hy * 0.42)
        base = (92, 104, 128) if dark else (248, 250, 252)
        for layer, cols in enumerate([[shade(base, 0.86)], [base],
                                      [shade(base, 1.05)]]):
            dabs(d, rng, (cx - 120 + layer*16, cy - 26 + layer*10,
                          cx + 120 - layer*16, cy + 26 - layer*6),
                 cols, 42, 18, 40)
    # distant hills + tree line
    for (col, base_y, amp, seed) in [((116, 168, 128), hy - 66, 54, 3),
                                     ((88, 148, 96), hy - 30, 40, 5)]:
        pts = [(0, hy)]
        for x in range(0, Wc + 40, 40):
            pts.append((x, base_y - abs(math.sin(x / 190.0 + seed)) * amp))
        pts.append((Wc, hy))
        d.polygon(pts, fill=col)
        brush(d, rng, (0, base_y - amp, Wc, hy), [shade(col, 0.9),
              shade(col, 1.1)], 70, 60, 7)
    for i in range(16):
        tx = rng.uniform(0, Wc)
        dabs(d, rng, (tx - 34, hy - 92, tx + 34, hy - 26),
             [(62, 130, 76), (80, 150, 88)], 26, 12, 24)

def _ground_paint(d, rng, Wc, Hc, hy, path=True, wet=False):
    vgrad(d, (0, hy, Wc, Hc), (96, 156, 82), (62, 122, 58))
    brush(d, rng, (0, hy, Wc, Hc), [(84, 146, 74), (110, 170, 90),
          (70, 132, 64)], 260, 70, 8)
    # paddy / field patches left+right
    for (x0, x1, col) in [(0, Wc*0.30, (128, 188, 96)),
                          (Wc*0.72, Wc, (142, 196, 102))]:
        d.polygon([(x0, hy + 26), (x1, hy + 10), (x1, hy + 150),
                   (x0, hy + 190)], fill=col)
        for i in range(9):
            yy = hy + 22 + i * 18
            d.line([(x0, yy), (x1, yy - 14)], fill=shade(col, 0.86), width=3)
        brush(d, rng, (x0, hy + 16, x1, hy + 170),
              [shade(col, 1.08), shade(col, 0.94)], 60, 44, 6)
    if path:
        pw_top, pw_bot = Wc * 0.085, Wc * 0.34
        cx = Wc * 0.52
        d.polygon([(cx - pw_bot, Hc), (cx + pw_bot, Hc), (cx + pw_top, hy + 8),
                   (cx - pw_top, hy + 8)], fill=(196, 164, 116))
        d.polygon([(cx - pw_bot*0.72, Hc), (cx + pw_bot*0.72, Hc),
                   (cx + pw_top*0.7, hy + 8), (cx - pw_top*0.7, hy + 8)],
                  fill=(210, 180, 132))
        brush(d, rng, (cx - pw_bot, hy + 60, cx + pw_bot, Hc),
              [(186, 152, 104), (222, 192, 146), (172, 140, 96)], 200, 56, 8)
        for i in range(46):  # stones on path
            yy = rng.uniform(hy + 40, Hc - 10)
            sc = 0.35 + (yy - hy) / max(Hc - hy, 1)
            xx = cx + rng.uniform(-1, 1) * pw_bot * sc
            r = rng.uniform(7, 20) * sc + 4
            d.ellipse([xx-r, yy-r*0.45, xx+r, yy+r*0.45],
                      fill=rng.choice([(168, 158, 142), (188, 176, 158),
                                       (150, 142, 128)]))
        # path edge grass tufts
        for i in range(70):
            yy = rng.uniform(hy + 30, Hc)
            sc = 0.3 + (yy - hy) / max(Hc - hy, 1)
            xx = cx + rng.choice([-1, 1]) * pw_bot * sc * rng.uniform(0.95, 1.25)
            for dx in (-6, 0, 6):
                d.line([(xx, yy), (xx + dx, yy - rng.uniform(14, 34)*sc - 8)],
                       fill=(64, 138, 62), width=3)
    if wet:
        for i in range(16):
            x, y = rng.uniform(30, Wc - 130), rng.uniform(hy + 90, Hc - 30)
            r = rng.uniform(34, 86)
            d.ellipse([x-r, y-r*0.22, x+r, y+r*0.22], fill=(158, 186, 208))
            d.ellipse([x-r*0.7, y-r*0.14, x+r*0.7, y+r*0.14],
                      fill=(186, 210, 228))

def bg_rich(scene, Wc, Hc):
    rng = random.Random(hash(scene) & 0xffff)
    im = Image.new("RGBA", (Wc, Hc))
    d = ImageDraw.Draw(im, "RGBA")
    hy = int(Hc * (0.46 if Hc > Wc else 0.58))
    u = Wc / 720.0  # design unit
    if scene == "road":
        _sky_paint(d, rng, Wc, hy, (86, 102, 132), (168, 178, 188), dark=True)
        _ground_paint(d, rng, Wc, Hc, hy, wet=True)
        house_rich(d, rng, Wc*0.02, hy + 96*u, 0.78*u, lit=True)
        house_rich(d, rng, Wc*0.74, hy + 84*u, 0.66*u,
                   wall=(224, 196, 156), roof=(140, 96, 72))
        tree_rich(d, rng, Wc*0.40, hy + 108*u, 0.92*u, dark=True)
        tree_rich(d, rng, Wc*0.94, hy + 130*u, 0.8*u, dark=True)
        bush(d, rng, Wc*0.10, Hc*0.80, 1.0*u)
        bush(d, rng, Wc*0.92, Hc*0.84, 1.15*u)
    elif scene == "road2":
        _sky_paint(d, rng, Wc, hy, (96, 168, 226), (214, 238, 244),
                   sun=(Wc*0.82, Hc*0.10))
        _ground_paint(d, rng, Wc, Hc, hy)
        house_rich(d, rng, Wc*0.04, hy + 92*u, 0.74*u, lit=False)
        house_rich(d, rng, Wc*0.72, hy + 80*u, 0.62*u,
                   wall=(230, 204, 166), roof=(120, 140, 160), lit=False)
        tree_rich(d, rng, Wc*0.36, hy + 104*u, 0.95*u)
        tree_rich(d, rng, Wc*0.97, hy + 124*u, 0.85*u)
        # fence along path
        for i in range(6):
            fx = Wc*0.16 + i * Wc*0.045
            fy = hy + 150*u + i * 26*u
            d.rectangle([fx, fy - 64*u, fx + 10*u, fy], fill=(128, 94, 58))
            if i:
                d.line([(fx - Wc*0.045, fy - 52*u), (fx, fy - 52*u)],
                       fill=(142, 106, 66), width=max(3, int(6*u)))
        bush(d, rng, Wc*0.08, Hc*0.82, 1.05*u)
        bush(d, rng, Wc*0.94, Hc*0.86, 1.2*u)
    elif scene in ("forest", "forest_edge"):
        _sky_paint(d, rng, Wc, hy, (104, 178, 224), (216, 240, 230),
                   sun=(Wc*0.16, Hc*0.09))
        _ground_paint(d, rng, Wc, Hc, hy)
        for (tx, ts) in [(0.06, 1.25), (0.30, 0.95), (0.58, 1.35),
                         (0.82, 1.0), (1.02, 1.3)]:
            tree_rich(d, rng, Wc*tx, hy + 120*u, ts*u)
        # sun rays through canopy (soft overlay, alpha-composited)
        overlay = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        for i in range(5):
            rx = Wc * (0.2 + i * 0.16)
            od.polygon([(rx, 0), (rx + 44*u, 0), (rx + 160*u, Hc*0.72),
                        (rx + 80*u, Hc*0.72)], fill=(255, 240, 180, 30))
        im.alpha_composite(overlay.filter(ImageFilter.GaussianBlur(18)))
        d = ImageDraw.Draw(im, "RGBA")
        bush(d, rng, Wc*0.12, Hc*0.80, 1.2*u)
        bush(d, rng, Wc*0.90, Hc*0.83, 1.3*u)
        # mushrooms + log
        d.rounded_rectangle([Wc*0.06, Hc*0.90, Wc*0.30, Hc*0.945], 18,
                            fill=(122, 88, 56))
        for i in range(4):
            mx = Wc * (0.68 + i * 0.05); my = Hc * 0.93
            d.rectangle([mx - 5*u, my - 22*u, mx + 5*u, my], fill=(240, 232, 214))
            d.pieslice([mx - 20*u, my - 44*u, mx + 20*u, my - 8*u], 180, 360,
                       fill=(214, 84, 72))
            d.ellipse([mx - 8*u, my - 36*u, mx + 2*u, my - 28*u],
                      fill=(255, 244, 230))
    elif scene == "river":
        _sky_paint(d, rng, Wc, hy, (96, 170, 228), (218, 240, 246),
                   sun=(Wc*0.14, Hc*0.10))
        vgrad(d, (0, hy, Wc, Hc), (100, 160, 86), (66, 128, 62))
        brush(d, rng, (0, hy, Wc, hy + 130*u), [(88, 150, 78),
              (116, 176, 94)], 120, 60, 8)
        tree_rich(d, rng, Wc*0.08, hy + 104*u, 1.0*u)
        tree_rich(d, rng, Wc*0.95, hy + 96*u, 0.9*u)
        house_rich(d, rng, Wc*0.70, hy + 76*u, 0.58*u, lit=False)
        # river band foreground with painted water
        ry = hy + 170*u
        d.polygon([(0, ry + 40*u), (Wc, ry - 20*u), (Wc, Hc), (0, Hc)],
                  fill=(72, 156, 208))
        vgrad(d, (0, int(ry), Wc, Hc), (92, 172, 220), (52, 128, 188))
        brush(d, rng, (0, ry, Wc, Hc), [(120, 192, 232), (66, 142, 200),
              (170, 216, 244)], 240, 74, 7)
        for i in range(26):  # sparkle dashes
            x, y = rng.uniform(0, Wc), rng.uniform(ry + 30*u, Hc - 16)
            d.line([(x, y), (x + rng.uniform(22, 54), y)],
                   fill=(226, 246, 252), width=4)
        # stepping stones + reeds + boat
        for i, fx in enumerate([0.24, 0.46, 0.68, 0.88]):
            sx, sy = Wc*fx, ry + (120 + i * 36) * u
            d.ellipse([sx - 74*u, sy - 22*u, sx + 74*u, sy + 26*u],
                      fill=(158, 154, 144))
            d.ellipse([sx - 58*u, sy - 20*u, sx + 58*u, sy + 10*u],
                      fill=(182, 178, 166))
            brush(d, rng, (sx - 56*u, sy - 18*u, sx + 56*u, sy + 8*u),
                  [(146, 142, 132), (196, 192, 180)], 18, 30*u, 5*u)
        bx, by = Wc*0.16, ry + 210*u
        d.polygon([(bx - 150*u, by), (bx + 170*u, by), (bx + 110*u, by + 58*u),
                   (bx - 96*u, by + 58*u)], fill=(128, 90, 56))
        for i in range(4):
            d.line([(bx - 140*u, by + (12 + i*13)*u),
                    (bx + 158*u, by + (12 + i*13)*u)],
                   fill=(104, 70, 42), width=max(2, int(4*u)))
        d.polygon([(bx - 150*u, by), (bx + 170*u, by), (bx + 150*u, by + 16*u),
                   (bx - 130*u, by + 16*u)], fill=(150, 108, 68))
        for i in range(40):
            x = rng.choice([rng.uniform(0, Wc*0.2), rng.uniform(Wc*0.8, Wc)])
            y = rng.uniform(ry + 20*u, Hc)
            d.line([(x, y), (x + rng.uniform(-8, 8), y - rng.uniform(40, 90)*u)],
                   fill=(58, 132, 66), width=4)
        bush(d, rng, Wc*0.90, hy + 150*u, 0.95*u)
    elif scene == "chai":
        _sky_paint(d, rng, Wc, hy, (84, 100, 130), (166, 176, 186), dark=True)
        _ground_paint(d, rng, Wc, Hc, hy, wet=True)
        tree_rich(d, rng, Wc*0.96, hy + 110*u, 0.95*u, dark=True)
        house_rich(d, rng, Wc*0.0, hy + 80*u, 0.6*u, lit=True)
        # big chai stall centre-back
        x, y, s = Wc*0.16, hy + 330*u, 1.25*u
        d.polygon([(x + 520*s, y), (x + 576*s, y - 40*s), (x + 576*s, y - 300*s),
                   (x + 520*s, y - 260*s)], fill=(150, 112, 74))
        d.rectangle([x, y - 260*s, x + 520*s, y], fill=(186, 144, 96))
        brush(d, rng, (x, y - 258*s, x + 518*s, y), [(172, 130, 84),
              (200, 158, 108)], 90, 50*s, 7*s)
        # thatch roof layers
        d.polygon([(x - 56*s, y - 256*s), (x + 632*s, y - 296*s),
                   (x + 520*s, y - 392*s), (x + 36*s, y - 356*s)],
                  fill=(150, 118, 76))
        for r in range(6):
            yy = y - (268 + r * 19) * s
            for i in range(26):
                tx = x - 44*s + i * 26*s + r * 10*s
                d.line([(tx, yy), (tx + 12*s, yy + 22*s)],
                       fill=rng.choice([(128, 98, 60), (172, 140, 92),
                                        (110, 84, 50)]),
                       width=max(2, int(4*s)))
        # interior glow + shelves + jars + hanging snacks
        d.rectangle([x + 36*s, y - 232*s, x + 484*s, y - 118*s],
                    fill=(104, 70, 42))
        vgrad(d, (int(x + 36*s), int(y - 232*s), int(x + 484*s),
                  int(y - 118*s)), (140, 96, 54), (92, 60, 36))
        for shelf_y in (y - 196*s, y - 156*s):
            d.rectangle([x + 52*s, shelf_y, x + 468*s, shelf_y + 9*s],
                        fill=(122, 86, 52))
            for i in range(9):
                jx = x + (66 + i * 46) * s
                c = rng.choice([(222, 96, 76), (244, 184, 84), (126, 186, 114),
                                (96, 156, 224), (238, 226, 200)])
                d.rectangle([jx, shelf_y - 34*s, jx + 34*s, shelf_y], fill=c)
                d.rectangle([jx + 4*s, shelf_y - 42*s, jx + 30*s, shelf_y - 34*s],
                            fill=(96, 68, 44))
                d.rectangle([jx + 6*s, shelf_y - 28*s, jx + 15*s, shelf_y - 8*s],
                            fill=(255, 255, 255, 90))
        for i in range(7):  # hanging packets
            hx2 = x + (80 + i * 58) * s
            d.line([(hx2, y - 256*s), (hx2, y - 228*s)], fill=(80, 60, 40),
                   width=3)
            d.rectangle([hx2 - 15*s, y - 228*s, hx2 + 15*s, y - 196*s],
                        fill=rng.choice([(240, 160, 60), (96, 180, 110),
                                         (230, 100, 100), (110, 160, 230)]))
        # counter, kettle, cups, stove flame (static base; steam animated)
        d.rectangle([x + 16*s, y - 122*s, x + 504*s, y - 92*s],
                    fill=(152, 112, 68))
        brush(d, rng, (x + 16*s, y - 122*s, x + 504*s, y - 92*s),
              [(138, 100, 58), (168, 126, 80)], 40, 44*s, 6*s)
        d.rectangle([x + 30*s, y - 92*s, x + 490*s, y], fill=(164, 124, 82))
        for i in range(10):
            d.line([(x + (56 + i*46)*s, y - 90*s), (x + (56 + i*46)*s, y - 4*s)],
                   fill=(140, 104, 66), width=max(2, int(4*s)))
        kx, ky = x + 120*s, y - 122*s
        d.ellipse([kx - 42*s, ky - 52*s, kx + 42*s, ky], fill=(196, 202, 212))
        d.ellipse([kx - 30*s, ky - 48*s, kx + 6*s, ky - 16*s],
                  fill=(226, 232, 240))
        d.polygon([(kx + 36*s, ky - 38*s), (kx + 82*s, ky - 56*s),
                   (kx + 44*s, ky - 14*s)], fill=(176, 182, 194))
        d.arc([kx - 30*s, ky - 84*s, kx + 34*s, ky - 30*s], 180, 360,
              fill=(90, 70, 54), width=max(3, int(6*s)))
        for i in range(4):
            cx2 = x + (250 + i * 52) * s
            d.polygon([(cx2 - 16*s, y - 122*s), (cx2 + 16*s, y - 122*s),
                       (cx2 + 11*s, y - 96*s), (cx2 - 11*s, y - 96*s)],
                      fill=(244, 240, 232))
            d.ellipse([cx2 - 16*s, y - 128*s, cx2 + 16*s, y - 116*s],
                      fill=(196, 128, 70))
        # bench + crates + bicycle-ish wheel
        d.rectangle([x + 60*s, y - 52*s, x + 460*s, y - 34*s], fill=(132, 96, 58))
        d.rectangle([x + 86*s, y - 34*s, x + 106*s, y], fill=(108, 76, 46))
        d.rectangle([x + 414*s, y - 34*s, x + 434*s, y], fill=(108, 76, 46))
        for i, (cx3, cy3) in enumerate([(x - 66*s, y), (x - 66*s, y - 58*s)]):
            d.rectangle([cx3, cy3 - 56*s, cx3 + 62*s, cy3], fill=(170, 130, 84),
                        outline=(120, 88, 54), width=3)
            d.line([(cx3, cy3 - 56*s), (cx3 + 62*s, cy3)], fill=(120, 88, 54),
                   width=3)
        bush(d, rng, Wc*0.06, Hc*0.84, 1.0*u)
        bush(d, rng, Wc*0.95, Hc*0.86, 1.1*u)
    elif scene == "home":
        _sky_paint(d, rng, Wc, hy, (88, 104, 134), (170, 180, 190), dark=True)
        _ground_paint(d, rng, Wc, Hc, hy, path=False, wet=True)
        tree_rich(d, rng, Wc*0.97, hy + 116*u, 1.05*u, dark=True)
        tree_rich(d, rng, Wc*0.03, hy + 100*u, 0.8*u, dark=True)
        # big house with veranda centre-back
        x, y, s = Wc*0.10, hy + 360*u, 1.55*u
        d.polygon([(x + 400*s, y), (x + 452*s, y - 36*s), (x + 452*s, y - 236*s),
                   (x + 400*s, y - 200*s)], fill=(182, 150, 108))
        d.rectangle([x, y - 200*s, x + 400*s, y], fill=(212, 178, 132))
        brush(d, rng, (x, y - 198*s, x + 398*s, y),
              [(198, 164, 118), (226, 194, 148)], 90, 48*s, 7*s)
        d.polygon([(x - 52*s, y - 196*s), (x + 504*s, y - 232*s),
                   (x + 420*s, y - 322*s), (x + 40*s, y - 290*s)],
                  fill=(164, 84, 58))
        for r in range(5):
            yy = y - (208 + r * 19) * s
            d.line([(x - 42*s + r*14*s, yy), (x + 494*s - r*15*s, yy - 32*s)],
                   fill=(138, 68, 46), width=max(2, int(4*s)))
            for i in range(13):
                tx = x - 26*s + i * 38*s + r * 13*s
                d.arc([tx, yy - 18*s, tx + 34*s, yy + 4*s], 0, 180,
                      fill=(188, 104, 74), width=max(2, int(3*s)))
        # veranda: platform, pillars, hanging lamp glow
        d.rectangle([x - 26*s, y - 34*s, x + 428*s, y], fill=(178, 146, 104))
        brush(d, rng, (x - 26*s, y - 34*s, x + 428*s, y),
              [(164, 132, 92), (192, 160, 118)], 40, 44*s, 6*s)
        for px in (x + 6*s, x + 196*s, x + 382*s):
            d.rectangle([px, y - 196*s, px + 20*s, y - 34*s], fill=(130, 96, 60))
            d.rectangle([px, y - 196*s, px + 7*s, y - 34*s], fill=(152, 116, 74))
        d.rectangle([x - 20*s, y - 210*s, x + 424*s, y - 192*s],
                    fill=(120, 86, 54))
        # door + windows (warm)
        d.rectangle([x + 158*s, y - 168*s, x + 242*s, y - 34*s],
                    fill=(108, 70, 42), outline=(76, 48, 28),
                    width=max(2, int(3*s)))
        for i in range(4):
            d.line([(x + (174 + i*18)*s, y - 164*s),
                    (x + (174 + i*18)*s, y - 38*s)], fill=(88, 56, 34),
                   width=max(2, int(3*s)))
        d.ellipse([x + 218*s, y - 108*s, x + 234*s, y - 92*s],
                  fill=(230, 190, 100))
        for wx in (x + 44*s, x + 292*s):
            d.rectangle([wx - 6*s, y - 176*s, wx + 76*s, y - 92*s],
                        fill=(100, 70, 44))
            d.rectangle([wx, y - 170*s, wx + 70*s, y - 98*s],
                        fill=(255, 204, 102))
            dabs(d, rng, (wx, y - 170*s, wx + 70*s, y - 98*s),
                 [(255, 226, 148), (250, 192, 94)], 20, 7*s, 14*s)
            d.polygon([(wx, y - 170*s), (wx + 24*s, y - 170*s),
                       (wx + 15*s, y - 98*s), (wx, y - 98*s)],
                      fill=(186, 80, 92))
            d.polygon([(wx + 70*s, y - 170*s), (wx + 46*s, y - 170*s),
                       (wx + 55*s, y - 98*s), (wx + 70*s, y - 98*s)],
                      fill=(186, 80, 92))
            d.line([(wx + 35*s, y - 170*s), (wx + 35*s, y - 98*s)],
                   fill=(100, 70, 44), width=max(2, int(3*s)))
        # clay stove + pots on veranda (flame animated later)
        sx, sy = x + 96*s, y - 34*s
        d.polygon([(sx - 44*s, sy), (sx + 44*s, sy), (sx + 30*s, sy - 52*s),
                   (sx - 30*s, sy - 52*s)], fill=(158, 106, 74))
        d.ellipse([sx - 36*s, sy - 122*s, sx + 36*s, sy - 92*s],
                  fill=(96, 96, 104))
        d.ellipse([sx - 36*s, sy - 122*s, sx + 36*s, sy - 104*s],
                  fill=(124, 124, 132))
        # clothes line
        d.line([(x + 250*s, y - 188*s), (x + 400*s, y - 176*s)],
               fill=(70, 60, 52), width=3)
        for i, c in enumerate([(232, 120, 130), (110, 170, 220),
                               (250, 210, 110)]):
            cx4 = x + (268 + i * 46) * s
            d.polygon([(cx4, y - 186*s + i*3*s), (cx4 + 38*s, y - 183*s + i*3*s),
                       (cx4 + 34*s, y - 128*s), (cx4 + 4*s, y - 128*s)], fill=c)
        bush(d, rng, Wc*0.07, Hc*0.85, 1.05*u)
        bush(d, rng, Wc*0.94, Hc*0.87, 1.15*u)

    elif scene in ("courtyard", "field", "school", "market"):
        _sky_paint(d, rng, Wc, hy, (96, 170, 228), (218, 240, 246),
                   sun=(Wc*0.84, Hc*0.09))
        if scene == "courtyard":
            _ground_paint(d, rng, Wc, Hc, hy, path=False)
            # earthen uthon yard
            d.ellipse([Wc*0.04, hy + 150*u, Wc*0.96, Hc*0.98],
                      fill=(206, 176, 128))
            brush(d, rng, (Wc*0.08, hy + 180*u, Wc*0.92, Hc*0.96),
                  [(192, 160, 112), (220, 192, 146)], 160, 56*u, 8*u)
            house_rich(d, rng, Wc*0.06, hy + 150*u, 1.02*u, lit=False)
            tree_rich(d, rng, Wc*0.94, hy + 150*u, 0.95*u)
            # bamboo fence + clay pots + haystack
            for i in range(9):
                fx = Wc*0.55 + i * Wc*0.05
                d.rectangle([fx, hy + 196*u, fx + 9*u, hy + 268*u],
                            fill=(150, 118, 72))
            d.line([(Wc*0.54, hy + 222*u), (Wc*0.98, hy + 222*u)],
                   fill=(132, 102, 60), width=max(3, int(6*u)))
            for i in range(3):
                px = Wc*(0.12 + i*0.09); py = hy + 300*u
                d.polygon([(px-26*u, py), (px+26*u, py), (px+17*u, py-48*u),
                           (px-17*u, py-48*u)], fill=(178, 106, 72))
                d.ellipse([px-18*u, py-56*u, px+18*u, py-42*u],
                          fill=(152, 88, 58))
            d.polygon([(Wc*0.78, hy+320*u), (Wc*0.98, hy+320*u),
                       (Wc*0.88, hy+190*u)], fill=(226, 192, 104))
            brush(d, rng, (Wc*0.80, hy+220*u, Wc*0.96, hy+315*u),
                  [(204, 168, 84), (240, 210, 130)], 70, 40*u, 6*u)
            bush(d, rng, Wc*0.08, Hc*0.84, 1.0*u)
        elif scene == "field":
            _ground_paint(d, rng, Wc, Hc, hy, path=True)
            # big paddy/golden patches + scarecrow + haystacks
            for (x0, x1, col) in [(0, Wc*0.42, (150, 204, 104)),
                                  (Wc*0.60, Wc, (232, 202, 110))]:
                d.polygon([(x0, hy+40*u), (x1, hy+24*u), (x1, hy+300*u),
                           (x0, hy+340*u)], fill=col)
                for i in range(12):
                    yy = hy + (44 + i*24)*u
                    d.line([(x0, yy), (x1, yy-14*u)],
                           fill=shade(col, 0.86), width=3)
                brush(d, rng, (x0, hy+40*u, x1, hy+320*u),
                      [shade(col, 1.08), shade(col, 0.94)], 90, 44*u, 6*u)
            house_rich(d, rng, Wc*0.02, hy + 84*u, 0.55*u, lit=False)
            tree_rich(d, rng, Wc*0.97, hy + 110*u, 0.9*u)
            sx, sy = Wc*0.80, hy + 300*u
            d.line([(sx, sy), (sx, sy-170*u)], fill=(120, 90, 54),
                   width=max(4, int(9*u)))
            d.line([(sx-72*u, sy-128*u), (sx+72*u, sy-140*u)],
                   fill=(120, 90, 54), width=max(4, int(8*u)))
            d.polygon([(sx-46*u, sy-96*u), (sx+46*u, sy-96*u),
                       (sx+30*u, sy-160*u), (sx-30*u, sy-160*u)],
                      fill=(214, 110, 84))
            d.ellipse([sx-26*u, sy-206*u, sx+26*u, sy-154*u],
                      fill=(240, 214, 160))
            d.polygon([(sx-44*u, sy-196*u), (sx+44*u, sy-196*u),
                       (sx, sy-240*u)], fill=(226, 192, 104))
            for hx in (0.14, 0.30):
                d.polygon([(Wc*hx, hy+330*u), (Wc*(hx+0.16), hy+330*u),
                           (Wc*(hx+0.08), hy+216*u)], fill=(230, 198, 112))
            bush(d, rng, Wc*0.90, Hc*0.85, 1.1*u)
        elif scene == "school":
            _ground_paint(d, rng, Wc, Hc, hy, path=True)
            x, y, sc = Wc*0.08, hy + 300*u, 1.35*u
            d.rectangle([x, y-190*sc, x+520*sc, y], fill=(244, 226, 188))
            brush(d, rng, (x, y-188*sc, x+518*sc, y),
                  [(232, 210, 168), (252, 238, 206)], 80, 48*sc, 7*sc)
            d.polygon([(x-40*sc, y-186*sc), (x+560*sc, y-186*sc),
                       (x+470*sc, y-272*sc), (x+50*sc, y-272*sc)],
                      fill=(178, 92, 64))
            for i in range(5):
                wx = x + (36 + i*100)*sc
                d.rectangle([wx, y-150*sc, wx+62*sc, y-70*sc],
                            fill=(120, 176, 214), outline=(110, 84, 58),
                            width=max(2, int(4*sc)))
                d.line([(wx+31*sc, y-150*sc), (wx+31*sc, y-70*sc)],
                       fill=(110, 84, 58), width=max(2, int(3*sc)))
            d.rectangle([x+228*sc, y-96*sc, x+292*sc, y], fill=(122, 84, 52))
            # flag pole (no text anywhere)
            d.line([(Wc*0.90, hy+300*u), (Wc*0.90, hy-60*u)],
                   fill=(120, 120, 128), width=max(3, int(6*u)))
            d.polygon([(Wc*0.90, hy-60*u), (Wc*0.90+86*u, hy-38*u),
                       (Wc*0.90, hy-14*u)], fill=(240, 140, 60))
            tree_rich(d, rng, Wc*0.04, hy + 140*u, 0.85*u)
            bush(d, rng, Wc*0.92, Hc*0.85, 1.05*u)
        else:  # market / haat-bazar
            _ground_paint(d, rng, Wc, Hc, hy, path=False)
            d.rectangle([0, hy+170*u, Wc, Hc], fill=(202, 172, 124))
            brush(d, rng, (0, hy+180*u, Wc, Hc),
                  [(188, 156, 108), (218, 190, 142)], 170, 56*u, 8*u)
            for si, (sx, awn) in enumerate([(0.02, (226, 96, 84)),
                                            (0.52, (84, 150, 200))]):
                x, y, sc = Wc*sx, hy + 320*u, 1.05*u
                d.rectangle([x, y-170*sc, x+330*sc, y], fill=(196, 156, 104))
                for i in range(6):  # striped awning
                    c = awn if i % 2 == 0 else (248, 244, 232)
                    d.polygon([(x-24*sc+i*66*sc, y-196*sc),
                               (x+42*sc+i*66*sc, y-196*sc),
                               (x+26*sc+i*66*sc, y-150*sc),
                               (x-40*sc+i*66*sc, y-150*sc)], fill=c)
                d.rectangle([x+14*sc, y-96*sc, x+316*sc, y-66*sc],
                            fill=(150, 112, 68))
                for i in range(8):  # fruit/veg piles
                    fx = x + (40 + i*36)*sc; fy = y - 104*sc
                    col = rng.choice([(240, 150, 60), (220, 70, 60),
                                      (110, 190, 90), (250, 210, 80)])
                    for dx, dy in [(0,0), (-13,4), (13,4), (0,-13)]:
                        d.ellipse([fx+(dx-13)*sc, fy+(dy-13)*sc,
                                   fx+(dx+13)*sc, fy+(dy+13)*sc], fill=col)
                for i in range(3):  # crates
                    cx = x + (30 + i*104)*sc
                    d.rectangle([cx, y-58*sc, cx+88*sc, y], fill=(170, 130, 84),
                                outline=(120, 88, 54), width=3)
            tree_rich(d, rng, Wc*0.98, hy + 130*u, 0.8*u)
            bush(d, rng, Wc*0.06, Hc*0.86, 0.95*u)
    else:
        _sky_paint(d, rng, Wc, hy, (100, 172, 228), (216, 240, 246),
                   sun=(Wc*0.8, Hc*0.1))
        _ground_paint(d, rng, Wc, Hc, hy)
        tree_rich(d, rng, Wc*0.12, hy + 110*u, 1.0*u)
        bush(d, rng, Wc*0.9, Hc*0.84, 1.1*u)
    grass_fg(d, rng, Wc, Hc, int(Hc * 0.86))
    return im.convert("RGB")

_BG = {}
def bg_cached(scene, Wc, Hc):
    key = (scene, Wc, Hc)
    if key not in _BG:
        _BG[key] = bg_rich(scene, Wc, Hc)
    return _BG[key]

# ---------- expressive shaded characters ----------
def _limb(d, x, y, ang, length, width, color, skin=None):
    ex, ey = x + math.sin(ang) * length, y + math.cos(ang) * length
    d.line([(x, y), (ex, ey)], fill=shade(color, 0.82), width=int(width * 1.18))
    d.line([(x, y), (ex, ey)], fill=color, width=int(width))
    d.line([(x - width*0.18, y), (ex - width*0.18, ey)],
           fill=shade(color, 1.18), width=max(2, int(width * 0.34)))
    if skin:
        d.ellipse([ex - width*0.52, ey - width*0.52, ex + width*0.52,
                   ey + width*0.52], fill=skin)
    return ex, ey

def _eye(d, cx, cy, s, blink=0.0, look=0.0):
    if blink > 0.55:
        d.arc([cx - 11*s, cy - 7*s, cx + 11*s, cy + 9*s], 10, 170,
              fill=(52, 40, 34), width=max(2, int(4*s)))
        return
    hgt = 15*s * (1 - blink * 0.8)
    d.ellipse([cx - 11*s, cy - hgt, cx + 11*s, cy + hgt], fill=(255, 255, 255))
    d.ellipse([cx - 7.5*s + look*s, cy - 10*s, cx + 7.5*s + look*s, cy + 11*s],
              fill=(74, 48, 30))
    d.ellipse([cx - 4.5*s + look*s, cy - 6*s, cx + 4.5*s + look*s, cy + 7*s],
              fill=(30, 22, 20))
    d.ellipse([cx - 3*s + look*s, cy - 8*s, cx + 2*s + look*s, cy - 3*s],
              fill=(255, 255, 255))
    d.ellipse([cx + 2*s + look*s, cy + 3*s, cx + 5.5*s + look*s, cy + 6.5*s],
              fill=(255, 255, 255, 200))
    d.arc([cx - 12*s, cy - hgt - 2*s, cx + 12*s, cy + hgt], 190, 350,
          fill=(52, 40, 34), width=max(2, int(4.5*s)))

def _mouth(d, cx, cy, s, speaking, t, smile=1.0):
    if speaking:
        mo = (0.45 + 0.55 * abs(math.sin(t * 9.5))) * 15*s + 3*s
        d.ellipse([cx - 12*s, cy - mo/2, cx + 12*s, cy + mo/2],
                  fill=(146, 66, 58))
        d.ellipse([cx - 8*s, cy + mo*0.08, cx + 8*s, cy + mo/2],
                  fill=(214, 110, 104))
        d.rectangle([cx - 10*s, cy - mo/2, cx + 10*s, cy - mo/2 + 5*s],
                    fill=(255, 255, 255))
    else:  # closed smile (listener / narrator scenes)
        d.arc([cx - 14*s, cy - 9*s, cx + 14*s, cy + 12*s], 18, 162,
              fill=(156, 84, 66), width=max(2, int(4.5*s)))

def rocky(d, x, y, s, t, mode, face=1):
    """Rocky: big-head explorer boy. mode walk/talk/idle/wave.
    Talk = speaking (mouth moves); idle/walk = mouth closed."""
    speaking = mode in ("talk", "wave")
    bob = abs(math.sin(t * 7.5)) * 8*s if mode == "walk" else math.sin(t * 2.3) * 2.2*s
    hip_y = y - 126*s - bob
    sh_y = y - 218*s - bob
    swing = math.sin(t * 7.5) * 0.72 if mode == "walk" else 0.07
    # soft shadow
    d.ellipse([x - 74*s, y - 13*s, x + 74*s, y + 13*s], fill=(30, 60, 34, 90))
    # backpack with flap, pocket, bedroll
    bx = x - 62*s*face
    d.rounded_rectangle([bx - 34*s, sh_y + 2*s, bx + 34*s, hip_y + 22*s],
                        18*s, fill=(158, 104, 58), outline=(110, 70, 38),
                        width=max(2, int(3*s)))
    d.rounded_rectangle([bx - 34*s, sh_y + 2*s, bx + 34*s, sh_y + 44*s],
                        16*s, fill=(176, 120, 68))
    d.rounded_rectangle([bx - 22*s, hip_y - 34*s, bx + 22*s, hip_y + 14*s],
                        10*s, fill=(140, 92, 50), outline=(104, 66, 36),
                        width=max(2, int(3*s)))
    d.rounded_rectangle([bx - 38*s, sh_y - 26*s, bx + 38*s, sh_y + 4*s],
                        14*s, fill=(96, 140, 110), outline=(66, 104, 80),
                        width=max(2, int(3*s)))
    # far limbs
    fx, fy = _limb(d, x - 8*s, hip_y, -swing*face, 118*s, 27*s, (104, 96, 70))
    d.rounded_rectangle([fx - 24*s, fy - 11*s, fx + 30*s, fy + 10*s], 9*s,
                        fill=(92, 62, 40))
    d.rectangle([fx - 24*s, fy + 4*s, fx + 30*s, fy + 10*s], fill=(64, 42, 28))
    _limb(d, x - 34*s*face, sh_y + 16*s, swing*0.85*face, 96*s, 23*s,
          (100, 114, 62), skin=(238, 186, 146))
    # torso: jacket shading, shirt, zip, pockets, belt
    d.polygon([(x - 46*s, sh_y), (x + 46*s, sh_y), (x + 40*s, hip_y + 10*s),
               (x - 40*s, hip_y + 10*s)], fill=(118, 134, 70))
    d.polygon([(x + 8*s, sh_y), (x + 46*s, sh_y), (x + 40*s, hip_y + 10*s),
               (x + 6*s, hip_y + 10*s)], fill=(102, 118, 60))
    d.polygon([(x - 46*s, sh_y), (x - 16*s, sh_y), (x - 14*s, hip_y + 10*s),
               (x - 40*s, hip_y + 10*s)], fill=(134, 150, 82))
    d.polygon([(x - 17*s, sh_y + 4*s), (x + 18*s, sh_y + 4*s),
               (x + 14*s, hip_y), (x - 14*s, hip_y)], fill=(48, 48, 54))
    d.polygon([(x - 17*s, sh_y + 4*s), (x, sh_y + 30*s), (x + 18*s, sh_y + 4*s),
               (x + 8*s, sh_y - 6*s), (x - 8*s, sh_y - 6*s)],
              fill=(238, 186, 146))
    for px in (-34, 20):
        d.rounded_rectangle([x + px*s, hip_y - 52*s, x + (px + 26)*s,
                             hip_y - 20*s], 6*s, fill=(106, 122, 64),
                            outline=(84, 98, 48), width=max(2, int(3*s)))
    d.rectangle([x - 42*s, hip_y - 2*s, x + 42*s, hip_y + 14*s],
                fill=(118, 82, 46))
    d.rectangle([x - 11*s, hip_y, x + 11*s, hip_y + 12*s],
                outline=(230, 196, 110), width=max(2, int(4*s)))
    # compass pendant
    cx, cy = x + 24*s*face, sh_y + 64*s
    d.line([(x + 4*s, sh_y + 26*s), (cx, cy - 14*s)], fill=(90, 66, 40),
           width=max(2, int(3*s)))
    d.ellipse([cx - 17*s, cy - 17*s, cx + 17*s, cy + 17*s],
              fill=(238, 204, 118), outline=(154, 120, 54),
              width=max(2, int(3.5*s)))
    d.ellipse([cx - 12*s, cy - 12*s, cx + 12*s, cy + 12*s],
              fill=(250, 242, 218))
    d.polygon([(cx, cy - 11*s), (cx + 4*s, cy), (cx, cy + 11*s),
               (cx - 4*s, cy)], fill=(204, 64, 54))
    # near leg + shoe
    nx, ny = _limb(d, x + 10*s, hip_y + 6*s, swing*face, 114*s, 29*s,
                    (132, 120, 86))
    d.rounded_rectangle([nx - 26*s, ny - 12*s, nx + 34*s, ny + 11*s], 10*s,
                        fill=(112, 76, 48))
    d.rectangle([nx - 26*s, ny + 5*s, nx + 34*s, ny + 11*s], fill=(72, 48, 32))
    d.line([(nx - 12*s, ny - 10*s), (nx + 16*s, ny - 10*s)],
           fill=(240, 230, 210), width=max(2, int(4*s)))
    # near arm: gesture when speaking
    if mode == "wave":
        ang = 2.38*face + math.sin(t * 9) * 0.34
    elif mode == "talk":
        ang = (0.60 + math.sin(t * 5.2) * 0.26) * face
    else:
        ang = -swing * 0.85 * face
    ax, ay = _limb(d, x + 38*s*face, sh_y + 16*s, ang, 96*s, 25*s,
                   (118, 134, 70), skin=(242, 192, 152))
    # head: shaded skin, ears, spiky hair, expressive face
    nod = math.sin(t * 6) * 3*s if speaking else math.sin(t * 1.7) * 1.6*s
    tilt = (math.sin(t * 1.3) * 3*s) if mode == "idle" else 0
    hx, hy = x + 5*s*face + tilt, sh_y - 62*s + nod
    d.ellipse([hx - 58*s, hy - 14*s, hx - 40*s, hy + 16*s], fill=(238, 182, 140))
    d.ellipse([hx + 40*s, hy - 14*s, hx + 58*s, hy + 16*s], fill=(238, 182, 140))
    d.ellipse([hx - 52*s, hy - 56*s, hx + 52*s, hy + 56*s],
              fill=(246, 200, 158))
    d.pieslice([hx - 52*s, hy - 56*s, hx + 52*s, hy + 56*s], 300, 80,
               fill=(238, 186, 142))
    d.ellipse([hx - 44*s, hy - 50*s, hx + 10*s, hy + 6*s],
              fill=(252, 214, 176))
    # spiky hair
    hair = (46, 34, 26)
    spikes = [(-52, -18), (-56, -52), (-34, -40), (-36, -74), (-14, -52),
              (-8, -82), (8, -56), (24, -80), (30, -50), (52, -66),
              (50, -34), (56, -8), (40, -26), (18, -38), (-6, -34),
              (-30, -30), (-46, -34)]
    d.polygon([(hx + dx*s, hy + dy*s) for dx, dy in spikes], fill=hair)
    d.polygon([(hx - 40*s, hy - 44*s), (hx - 12*s, hy - 66*s),
               (hx + 6*s, hy - 44*s), (hx - 16*s, hy - 36*s)],
              fill=(76, 58, 42))
    blink = 1.0 if (t % 3.7) < 0.12 else 0.0
    look = 3.5 * face if mode != "walk" else 2.0 * face
    brow_y = hy - 24*s - (5*s if speaking else 0)
    for exx in (hx - 22*s, hx + 22*s):
        d.line([(exx - 13*s, brow_y + 3*s), (exx + 13*s, brow_y - 3*s*face)],
               fill=hair, width=max(2, int(5.5*s)))
        _eye(d, exx, hy - 4*s, s, blink, look)
    d.line([(hx + 3*s*face, hy + 6*s), (hx + 8*s*face, hy + 18*s)],
           fill=(214, 156, 116), width=max(2, int(4*s)))
    for chx in (hx - 36*s, hx + 36*s):
        d.ellipse([chx - 13*s, hy + 14*s, chx + 13*s, hy + 30*s],
                   fill=(248, 168, 146, 150))
    _mouth(d, hx + 6*s*face, hy + 34*s, s, speaking, t)

def old_man(d, x, y, s, t, mode, face=-1):
    """Dadu: white kurta, beard, glasses, stick. Talk = mouth moves."""
    speaking = mode == "talk"
    bob = abs(math.sin(t * 4.6)) * 4.5*s if mode == "walk" else math.sin(t * 1.8) * 1.6*s
    hip_y = y - 116*s - bob
    sh_y = y - 206*s - bob
    swing = math.sin(t * 4.6) * 0.42 if mode == "walk" else 0.05
    d.ellipse([x - 70*s, y - 12*s, x + 70*s, y + 12*s], fill=(30, 60, 34, 90))
    fx, fy = _limb(d, x - 8*s, hip_y + 22*s, -swing*face, 92*s, 25*s,
                   (228, 222, 206))
    d.rounded_rectangle([fx - 22*s, fy - 10*s, fx + 28*s, fy + 9*s], 8*s,
                        fill=(128, 92, 62))
    _limb(d, x - 36*s*face, sh_y + 14*s, swing*0.7*face, 90*s, 22*s,
          (222, 214, 196), skin=(228, 174, 134))
    # kurta with shading + folds + buttons + pocket
    d.polygon([(x - 48*s, sh_y), (x + 48*s, sh_y), (x + 56*s, hip_y + 40*s),
               (x - 56*s, hip_y + 40*s)], fill=(242, 236, 220))
    d.polygon([(x + 10*s, sh_y), (x + 48*s, sh_y), (x + 56*s, hip_y + 40*s),
               (x + 12*s, hip_y + 40*s)], fill=(228, 220, 200))
    d.polygon([(x - 48*s, sh_y), (x - 20*s, sh_y), (x - 22*s, hip_y + 40*s),
               (x - 56*s, hip_y + 40*s)], fill=(250, 246, 234))
    for i in range(5):
        fx2 = x + (-34 + i * 17) * s
        d.line([(fx2, sh_y + 40*s), (fx2 + (i - 2) * 4*s, hip_y + 36*s)],
               fill=(214, 204, 184), width=max(2, int(3.5*s)))
    d.line([(x, sh_y + 10*s), (x, hip_y + 36*s)], fill=(204, 194, 172),
           width=max(2, int(3.5*s)))
    for i in range(4):
        by = sh_y + (34 + i * 30) * s
        d.ellipse([x - 4.5*s, by - 4.5*s, x + 4.5*s, by + 4.5*s],
                  fill=(150, 128, 96))
    d.rounded_rectangle([x + 18*s, sh_y + 74*s, x + 44*s, sh_y + 104*s], 5*s,
                        outline=(204, 194, 172), width=max(2, int(3*s)))
    # scarf over shoulder
    d.polygon([(x - 44*s, sh_y + 2*s), (x - 18*s, sh_y - 4*s),
               (x - 26*s, hip_y + 30*s), (x - 50*s, hip_y + 22*s)],
              fill=(196, 84, 76))
    d.polygon([(x - 44*s, sh_y + 2*s), (x - 30*s, sh_y - 2*s),
               (x - 38*s, hip_y + 26*s), (x - 50*s, hip_y + 22*s)],
              fill=(216, 104, 94))
    nx, ny = _limb(d, x + 10*s, hip_y + 30*s, swing*face, 84*s, 26*s,
                   (236, 230, 214))
    d.rounded_rectangle([nx - 24*s, ny - 10*s, nx + 30*s, ny + 10*s], 8*s,
                        fill=(142, 102, 68))
    if mode == "talk":
        ang = (0.58 + math.sin(t * 4.2) * 0.24) * face
    elif mode == "wave":
        ang = 2.36*face + math.sin(t * 8) * 0.32
    else:
        ang = -swing * 0.7 * face
    ax, ay = _limb(d, x + 40*s*face, sh_y + 14*s, ang, 90*s, 23*s,
                   (242, 236, 220), skin=(232, 180, 140))
    if mode not in ("talk", "wave"):
        d.line([(ax, ay), (ax + 20*s*face, y)], fill=(116, 82, 48),
               width=max(3, int(8*s)))
        d.arc([ax - 14*s, ay - 26*s, ax + 16*s, ay + 4*s], 180, 360,
              fill=(116, 82, 48), width=max(3, int(7*s)))
    # head: bald shine, white side hair, beard, glasses, wrinkles
    nod = math.sin(t * 5) * 3*s if speaking else math.sin(t * 1.5) * 1.5*s
    tilt = math.sin(t * 1.15) * 3*s if mode == "idle" else 0
    hx, hy = x + 4*s*face + tilt, sh_y - 58*s + nod
    d.ellipse([hx - 54*s, hy - 12*s, hx - 38*s, hy + 16*s], fill=(230, 176, 136))
    d.ellipse([hx + 38*s, hy - 12*s, hx + 54*s, hy + 16*s], fill=(230, 176, 136))
    d.ellipse([hx - 48*s, hy - 54*s, hx + 48*s, hy + 54*s],
              fill=(236, 184, 144))
    d.ellipse([hx - 38*s, hy - 50*s, hx + 8*s, hy - 2*s], fill=(246, 202, 164))
    # beard (layered) below mouth line
    for (dy, wd, col) in [(16, 44, (226, 226, 226)), (30, 40, (240, 240, 240)),
                          (46, 30, (248, 248, 248))]:
        d.pieslice([hx - wd*s, hy - 6*s, hx + wd*s, hy + (dy + 52)*s], 0, 180,
                   fill=col)
    for i in range(9):
        bx2 = hx + (-34 + i * 8.5) * s
        d.line([(bx2, hy + 40*s), (bx2 + (i - 4) * 2.2*s, hy + 78*s)],
               fill=(214, 214, 214), width=max(2, int(3*s)))
    # side hair puffs + eyebrows
    for sx2 in (-46, 46):
        for i in range(5):
            d.ellipse([hx + (sx2 - 12)*s, hy + (-34 + i * 13)*s,
                       hx + (sx2 + 12)*s, hy + (-12 + i * 13)*s],
                      fill=(242, 242, 242))
    blink = 1.0 if (t % 4.3) < 0.12 else 0.0
    look = 3.0 * face
    for exx in (hx - 21*s, hx + 21*s):
        d.line([(exx - 13*s, hy - 26*s), (exx + 13*s, hy - 29*s)],
               fill=(240, 240, 240), width=max(2, int(7*s)))
        _eye(d, exx, hy - 8*s, s * 0.92, blink, look)
        d.ellipse([exx - 17*s, hy - 27*s, exx + 17*s, hy + 11*s],
                  outline=(76, 64, 54), width=max(2, int(3.5*s)))
    d.line([(hx - 4*s, hy - 10*s), (hx + 4*s, hy - 10*s)],
           fill=(76, 64, 54), width=max(2, int(3.5*s)))
    d.line([(hx + 2*s*face, hy + 2*s), (hx + 8*s*face, hy + 16*s)],
           fill=(208, 150, 110), width=max(2, int(4*s)))
    for wy in (hy - 40*s, hy - 34*s):
        d.arc([hx - 26*s, wy - 8*s, hx + 26*s, wy + 10*s], 200, 340,
              fill=(210, 158, 118), width=max(2, int(3*s)))
    _mouth(d, hx + 5*s*face, hy + 30*s, s, speaking, t)

# ---------- animated overlays ----------
def _rain_overlay(d, t, Wc, Hc):
    rng = random.Random(int(t * 24))
    for i in range(240):
        x, y = rng.uniform(-30, Wc), rng.uniform(0, Hc)
        ln = rng.uniform(20, 38)
        d.line([(x, y), (x - 8, y + ln)], fill=(196, 218, 238, 170), width=2)
    rng2 = random.Random(99)
    for i in range(18):
        x, y = rng2.uniform(40, Wc - 60), rng2.uniform(Hc * 0.62, Hc * 0.97)
        r = (t * 34 + i * 9) % 26
        d.ellipse([x - r, y - r*0.3, x + r, y + r*0.3],
                  outline=(205, 226, 242, 150), width=2)

def _steam(d, x, y, s, t):
    for i in range(3):
        ph = (t * 0.55 + i * 0.33) % 1.0
        sx = x + math.sin(t * 3 + i * 2.1) * 9*s
        sy = y - ph * 74*s
        r = (9 + ph * 17) * s
        d.ellipse([sx - r, sy - r*0.7, sx + r, sy + r*0.7],
                  fill=(240, 246, 250, int(120 * (1 - ph))))

def _flame(d, x, y, s, t):
    fl = math.sin(t * 13) * 6*s
    for (wd, hgt, col) in [(20, 58, (244, 132, 46)), (13, 42, (252, 182, 66)),
                           (7, 26, (255, 226, 130))]:
        d.polygon([(x - wd*s, y), (x + wd*s, y), (x + fl, y - hgt*s)], fill=col)

def _birds(d, t, Wc, Hc):
    for i in range(5):
        bx = ((t * 26 + i * 190) % (Wc + 220)) - 110
        by = Hc * 0.10 + i * 26 + math.sin(t * 2 + i) * 8
        flap = math.sin(t * 9 + i * 1.7) * 7
        d.arc([bx - 17, by - 8 - flap, bx, by + 8], 200, 340,
              fill=(52, 66, 84), width=3)
        d.arc([bx, by - 8 - flap, bx + 17, by + 8], 200, 340,
              fill=(52, 66, 84), width=3)


# ---------- story entities: jeta bolbe, seta dekhabe (Alex 2026-12-25) ----------
# Prottek scene line-e visual_entities list thakbe. Dialogue-e niche-r
# keyword mention hole oi entity list-e thaktei hobe, na hole script
# reject (fail-closed). Renderer declared entity na akle render fail.
ENTITY_KEYWORDS = {
    "goat_kid": ["ছাগলছানা", "ছানাটি", "ছানাটিকে", "ছানা"],
    "goat_mother": ["মা ছাগল", "ছাগল মা"],
    "goat": ["ছাগল"],
    "cow": ["গরু", "বাছুর"],
    "mango_tree": ["আমগাছ", "আম গাছ"],
    "kite": ["ঘুড়ি"],
    "boat": ["নৌকা", "নৌকো"],
    "school": ["স্কুল", "ইশকুল"],
    "market": ["বাজার", "হাট"],
    "rain": ["বৃষ্টি"],
    "lamp": ["লণ্ঠন", "বাতি", "প্রদীপ"],
    "bridge": ["সেতু", "ব্রিজ"],
    "bamboo": ["বাঁশ"],
    "dog": ["কুকুর"],
    "cat": ["বিড়াল"],
    "hen": ["মুরগি"],
    "bicycle": ["সাইকেল"],
    "book": ["বই"],
    "umbrella": ["ছাতা"],
    "basket": ["ঝুড়ি"],
    "fish": ["মাছ"],
    "tea_stall": ["চায়ের দোকান"],
    "bird": ["পাখি"],
    "money_bag": ["থলি", "টাকার থলি"],
}

def _unpack(line):
    """Line: (start,end,scene,speaker,text[,visual_entities])."""
    if len(line) == 6:
        return tuple(line[:5]) + (list(line[5]),)
    return tuple(line) + ([],)

def mentioned_entities(text):
    found = []
    for name, kws in ENTITY_KEYWORDS.items():
        if any(k in text for k in kws):
            found.append(name)
    # goat_kid/goat_mother mention hole generic goat alada kore lagbe na
    if "goat" in found and ("goat_kid" in found or "goat_mother" in found):
        found.remove("goat")
    return found

def validate_lines(lines):
    """Fail-closed gate: mention thakle visual-e thaktei hobe."""
    errors = []
    for i, line in enumerate(lines):
        start, end, scene, speaker, text, ents = _unpack(line)
        for e in ents:
            if e not in ENTITY_KEYWORDS:
                errors.append(f"line{i}: unknown visual_entity {e!r}")
        for m in mentioned_entities(text):
            if m not in ents:
                errors.append(
                    f"line{i} ({scene}): dialogue-e {m} mention ache "
                    f"kintu visual_entities-e nai -> script reject. "
                    f"text={text!r}")
    if errors:
        raise ValueError("VISUAL ENTITY GATE FAIL:\n" + "\n".join(errors))
    places = [ _unpack(l)[2] for l in lines ]
    return {"lines": len(lines), "places": places,
            "distinct_places": sorted(set(places))}

def _quadruped(d, x, y, s, t, body, patch, face=1, horns=0.0,
               udder=False, bell=True, hop=0.0, ear_long=True):
    """Rich 2D animal: shaded body, animated legs/tail/ears, big eye."""
    bob = abs(math.sin(t * 6.5)) * hop * s
    y = y - bob
    d.ellipse([x-78*s, y+52*s, x+84*s, y+72*s], fill=(30, 60, 34, 90))
    # legs (trot)
    for i, lx in enumerate((-52, -34, 38, 56)):
        sw = math.sin(t * 6.5 + (0 if i % 2 == 0 else math.pi)) * 14*s
        d.line([(x+lx*s, y+18*s), (x+lx*s+sw, y+62*s)],
               fill=shade(body, 0.86), width=max(3, int(13*s)))
        d.rounded_rectangle([x+lx*s+sw-9*s, y+56*s, x+lx*s+sw+13*s, y+68*s],
                            3*s, fill=(90, 70, 58))
    # tail wag
    wag = math.sin(t * 7) * 16*s
    d.line([(x-72*s*face, y-22*s), (x-96*s*face, y-52*s+wag)],
           fill=shade(body, 0.9), width=max(3, int(11*s)))
    d.ellipse([x-104*s*face-10*s, y-62*s+wag, x-104*s*face+10*s,
               y-42*s+wag], fill=patch)
    # body shaded + patch + belly
    d.ellipse([x-80*s, y-46*s, x+82*s, y+34*s], fill=body)
    d.ellipse([x-80*s, y-46*s, x+82*s, y+10*s], fill=shade(body, 1.05))
    d.ellipse([x-46*s, y-40*s, x+6*s, y+2*s], fill=patch)
    d.ellipse([x-60*s, y+8*s, x+62*s, y+34*s], fill=shade(body, 0.94))
    if udder:
        d.ellipse([x-30*s, y+22*s, x+8*s, y+52*s], fill=(244, 196, 196))
    # neck + head
    hx, hy = x + 84*s*face, y - 52*s + math.sin(t * 3.2) * 3*s
    d.line([(x+58*s*face, y-18*s), (hx-8*s*face, hy+16*s)],
           fill=body, width=max(4, int(34*s)))
    # ears
    for sgn in (-1, 1):
        ex = hx + sgn*20*s
        flap = math.sin(t * 5 + sgn) * 5*s
        if ear_long:
            d.polygon([(ex, hy-24*s), (ex+sgn*34*s, hy-6*s+flap),
                       (ex+sgn*8*s, hy+22*s)], fill=shade(body, 0.92))
            d.polygon([(ex+sgn*4*s, hy-16*s), (ex+sgn*26*s, hy-4*s+flap),
                       (ex+sgn*8*s, hy+12*s)], fill=(246, 196, 196))
        else:
            d.polygon([(ex, hy-22*s), (ex+sgn*16*s, hy-46*s),
                       (ex+sgn*20*s, hy-14*s)], fill=shade(body, 0.92))
    if horns:
        for sgn in (-1, 1):
            d.arc([hx+sgn*8*s-horns*s, hy-58*s, hx+sgn*8*s+horns*s, hy-6*s],
                  200 if sgn < 0 else 290, 340 if sgn < 0 else 70,
                  fill=(196, 172, 140), width=max(3, int(8*s)))
    d.ellipse([hx-36*s, hy-38*s, hx+38*s, hy+40*s], fill=body)
    d.ellipse([hx-36*s, hy-38*s, hx+14*s, hy+6*s], fill=shade(body, 1.06))
    # muzzle
    mx = hx + 22*s*face
    d.ellipse([mx-20*s, hy+8*s, mx+22*s, hy+40*s], fill=(250, 236, 224))
    d.ellipse([mx+8*s*face-4*s, hy+18*s, mx+8*s*face+4*s, hy+26*s],
              fill=(150, 100, 96))
    d.arc([mx-12*s, hy+16*s, mx+14*s, hy+38*s], 15, 150,
          fill=(150, 100, 96), width=max(2, int(4*s)))
    # big eye + lashes + cheek
    blink = 1.0 if (t % 3.9) < 0.12 else 0.0
    _eye(d, hx+6*s*face, hy-8*s, s*0.95, blink, 2.5*face)
    for i in range(3):
        d.line([(hx+(16+i*5)*s*face, hy-24*s),
                (hx+(22+i*6)*s*face, hy-32*s)], fill=(60, 46, 38),
               width=max(2, int(3.5*s)))
    d.ellipse([hx-28*s, hy+10*s, hx-4*s, hy+28*s], fill=(248, 178, 160, 160))
    if bell:
        bx, by = x + 62*s*face, y + 6*s
        d.line([(bx-14*s, by-22*s), (bx+12*s, by-14*s)],
               fill=(204, 64, 54), width=max(3, int(8*s)))
        d.ellipse([bx-11*s, by-8*s, bx+11*s, by+14*s],
                  fill=(248, 204, 84), outline=(190, 148, 44),
                  width=max(2, int(3*s)))
        d.ellipse([bx-3*s, by+6*s, bx+3*s, by+12*s], fill=(150, 112, 40))

def draw_entity(d, name, t, Wc, Hc, gy, scene, p):
    """Draw one declared entity. Returns True if drawn."""
    u = Wc / 720.0
    if name == "goat_kid":
        # scene onujayi jayga: uthon-e kache, math-e dure, bon-e jhop pase
        if scene == "field":
            x, s = Wc*0.86, 0.78*u
        elif scene in ("forest", "forest_edge"):
            x, s = Wc*0.74, 0.95*u
        else:
            x, s = Wc*0.58, 1.0*u
        _quadruped(d, x, gy-64*s, s, t, (252, 248, 240), (214, 164, 120),
                   face=-1, horns=10, hop=10)
    elif name in ("goat_mother", "goat"):
        _quadruped(d, Wc*0.82, gy-84*u, 1.28*u, t, (240, 232, 220),
                   (150, 110, 84), face=-1, horns=26, hop=3)
    elif name == "cow":
        _quadruped(d, Wc*0.72, gy-96*u, 1.5*u, t, (252, 250, 246),
                   (120, 84, 64), face=-1, horns=30, udder=True, hop=2)
    elif name == "dog":
        _quadruped(d, Wc*0.70, gy-56*u, 0.85*u, t, (214, 164, 110),
                   (150, 104, 66), face=-1, hop=8)
    elif name == "cat":
        _quadruped(d, Wc*0.70, gy-44*u, 0.62*u, t, (246, 178, 104),
                   (220, 130, 70), face=-1, hop=6, ear_long=False)
    elif name == "hen":
        x, y, s = Wc*0.72, gy-30*u, u
        d.ellipse([x-52*s, y-46*s, x+54*s, y+26*s], fill=(250, 246, 238))
        d.ellipse([x+30*s, y-78*s, x+76*s, y-34*s], fill=(250, 246, 238))
        d.polygon([(x+72*s, y-58*s), (x+100*s, y-48*s), (x+72*s, y-40*s)],
                  fill=(248, 178, 60))
        for i in range(3):
            d.ellipse([x+(38+i*13)*s, y-96*s, x+(56+i*13)*s, y-72*s],
                      fill=(224, 70, 64))
        _eye(d, x+54*s, y-58*s, s*0.7, 0, 2)
        for lx in (-20, 16):
            d.line([(x+lx*s, y+24*s), (x+lx*s, y+52*s)],
                   fill=(248, 178, 60), width=max(3, int(6*s)))
    elif name == "mango_tree":
        rng = random.Random(5)
        tree_rich(d, rng, Wc*0.80, gy, 1.15*u)
        for i in range(14):
            fx = Wc*0.80 + rng.uniform(-105, 105)*u
            fy = gy + rng.uniform(-330, -215)*u
            d.ellipse([fx-13*u, fy-16*u, fx+13*u, fy+16*u],
                      fill=rng.choice([(250, 190, 70), (244, 160, 60),
                                       (160, 200, 90)]))
    elif name == "kite":
        kx = Wc*(0.62 + 0.10*math.sin(t*0.9)); ky = Hc*0.20 + math.sin(t*1.7)*18*u
        s = u
        d.polygon([(kx, ky-86*s), (kx+64*s, ky), (kx, ky+96*s),
                   (kx-64*s, ky)], fill=(226, 64, 54))
        d.polygon([(kx, ky-86*s), (kx+64*s, ky), (kx, ky)],
                  fill=(246, 120, 70))
        d.line([(kx, ky-86*s), (kx, ky+96*s)], fill=(160, 44, 40),
               width=max(2, int(4*s)))
        d.line([(kx-64*s, ky), (kx+64*s, ky)], fill=(160, 44, 40),
               width=max(2, int(4*s)))
        pts = [(kx + math.sin(t*3+i)*14*s, ky+96*s+i*26*s) for i in range(7)]
        d.line(pts, fill=(90, 70, 54), width=max(2, int(3.5*s)))
        for i, (px, py) in enumerate(pts[1:]):
            c = [(250, 200, 70), (90, 180, 220), (240, 130, 170)][i % 3]
            d.polygon([(px-16*s, py), (px+16*s, py), (px, py+20*s)], fill=c)
        d.line([(kx, ky+40*s), (Wc*0.38, gy-210*u)],
               fill=(120, 110, 100), width=2)
    elif name == "boat":
        bx, by, s = Wc*0.70, gy-40*u, u
        d.polygon([(bx-170*s, by), (bx+190*s, by), (bx+120*s, by+66*s),
                   (bx-110*s, by+66*s)], fill=(128, 90, 56))
        for i in range(4):
            d.line([(bx-156*s, by+(14+i*14)*s), (bx+174*s, by+(14+i*14)*s)],
                   fill=(104, 70, 42), width=max(2, int(4*s)))
        d.line([(bx, by), (bx, by-170*s)], fill=(100, 72, 46),
               width=max(3, int(8*s)))
        d.polygon([(bx+6*s, by-168*s), (bx+6*s, by-16*s), (bx+118*s, by-16*s)],
                  fill=(250, 244, 226))
        d.polygon([(bx-6*s, by-150*s), (bx-6*s, by-16*s), (bx-92*s, by-16*s)],
                  fill=(240, 180, 90))
    elif name == "school":
        # school scene bg-tei building ache; onno scene-e choto building
        if scene != "school":
            x, y, sc = Wc*0.58, gy, 0.62*u
            d.rectangle([x, y-190*sc, x+520*sc, y], fill=(244, 226, 188))
            d.polygon([(x-40*sc, y-186*sc), (x+560*sc, y-186*sc),
                       (x+470*sc, y-272*sc), (x+50*sc, y-272*sc)],
                      fill=(178, 92, 64))
            for i in range(4):
                wx = x + (40 + i*120)*sc
                d.rectangle([wx, y-150*sc, wx+66*sc, y-70*sc],
                            fill=(120, 176, 214))
    elif name == "market":
        if scene != "market":
            x, y, sc = Wc*0.56, gy, 0.8*u
            d.rectangle([x, y-170*sc, x+330*sc, y], fill=(196, 156, 104))
            for i in range(6):
                c = (226, 96, 84) if i % 2 == 0 else (248, 244, 232)
                d.polygon([(x-24*sc+i*66*sc, y-196*sc),
                           (x+42*sc+i*66*sc, y-196*sc),
                           (x+26*sc+i*66*sc, y-150*sc),
                           (x-40*sc+i*66*sc, y-150*sc)], fill=c)
            for i in range(7):
                fx = x + (44 + i*40)*sc
                d.ellipse([fx-16*sc, y-122*sc, fx+16*sc, y-90*sc],
                          fill=[(240,150,60),(220,70,60),(110,190,90)][i%3])
    elif name == "rain":
        _rain_overlay(d, t, Wc, Hc)
    elif name == "lamp":
        x, y, s = Wc*0.74, gy-120*u, u
        for r, a in [(120, 40), (82, 60), (52, 84)]:
            d.ellipse([x-r*s, y-r*s, x+r*s, y+r*s], fill=(255, 220, 130, a))
        d.arc([x-30*s, y-96*s, x+30*s, y-40*s], 180, 360,
              fill=(80, 66, 54), width=max(3, int(6*s)))
        d.polygon([(x-34*s, y-44*s), (x+34*s, y-44*s), (x+24*s, y-72*s),
                   (x-24*s, y-72*s)], fill=(96, 80, 64))
        d.rectangle([x-30*s, y-44*s, x+30*s, y+34*s], fill=(255, 226, 150))
        _flame(d, x, y+26*s, s*0.8, t)
        d.rectangle([x-38*s, y+34*s, x+38*s, y+52*s], fill=(80, 66, 54))
    elif name == "bridge":
        y, s = gy-30*u, u
        for i in range(9):
            bx = Wc*0.34 + i*Wc*0.075
            by = y - math.sin(i/8*math.pi)*70*s
            d.rectangle([bx, by, bx+Wc*0.07, by+20*s], fill=(150, 112, 70),
                        outline=(110, 80, 48), width=2)
        for i in range(5):
            bx = Wc*0.36 + i*Wc*0.15
            by = y - math.sin(i/4*math.pi)*70*s
            d.line([(bx, by), (bx, by-64*s)], fill=(120, 88, 54),
                   width=max(3, int(8*s)))
        pts = [(Wc*0.36+i*Wc*0.15, y-math.sin(i/4*math.pi)*70*s-64*s)
               for i in range(5)]
        d.line(pts, fill=(132, 98, 60), width=max(3, int(7*s)))
    elif name == "bamboo":
        for i in range(5):
            bx = Wc*(0.66+i*0.07); bh = (300+i*36)*u
            d.line([(bx, gy), (bx+math.sin(t*1.4+i)*8*u, gy-bh)],
                   fill=(96, 164, 84), width=max(4, int(15*u)))
            for j in range(4):
                yy = gy - bh*(0.25+j*0.2)
                d.line([(bx-11*u, yy), (bx+11*u, yy)], fill=(70, 130, 62),
                       width=max(2, int(4*u)))
            for j in range(6):
                lx = bx + (30 if j % 2 else -30)*u
                ly = gy - bh + j*26*u
                d.polygon([(bx, ly), (lx, ly-16*u), (bx, ly+14*u)],
                          fill=(110, 186, 96))
    elif name == "bicycle":
        x, y, s = Wc*0.70, gy-52*u, u
        for wx in (x-86*s, x+86*s):
            d.ellipse([wx-52*s, y-52*s, wx+52*s, y+52*s],
                      outline=(60, 60, 66), width=max(3, int(7*s)))
            for a in range(0, 360, 45):
                d.line([(wx, y), (wx+50*s*math.cos(math.radians(a)),
                        y+50*s*math.sin(math.radians(a)))],
                       fill=(150, 150, 158), width=2)
        d.line([(x-86*s, y), (x-16*s, y-78*s), (x+62*s, y-82*s), (x+86*s, y),
                (x+4*s, y), (x-86*s, y)], fill=(214, 70, 60),
               width=max(3, int(8*s)))
        d.line([(x-34*s, y-92*s), (x+2*s, y-92*s)], fill=(80, 60, 44),
               width=max(3, int(9*s)))
        d.line([(x+62*s, y-82*s), (x+78*s, y-116*s)], fill=(60, 60, 66),
               width=max(3, int(7*s)))
    elif name == "book":
        x, y, s = Wc*0.72, gy-90*u, u
        d.polygon([(x, y-60*s), (x-84*s, y-84*s), (x-84*s, y+52*s),
                   (x, y+76*s)], fill=(250, 246, 232))
        d.polygon([(x, y-60*s), (x+84*s, y-84*s), (x+84*s, y+52*s),
                   (x, y+76*s)], fill=(244, 238, 220))
        d.polygon([(x, y-60*s), (x-92*s, y-88*s), (x-92*s, y+58*s),
                   (x, y+84*s)], outline=(180, 70, 70), width=max(3, int(7*s)))
        for i in range(5):
            yy = y + (-44+i*24)*s
            d.line([(x-68*s, yy), (x-14*s, yy+12*s)], fill=(160, 160, 170),
                   width=3)
            d.line([(x+14*s, yy+12*s), (x+68*s, yy)], fill=(160, 160, 170),
                   width=3)
    elif name == "umbrella":
        x, y, s = Wc*0.70, gy-260*u, u
        for i, c in enumerate([(226,80,80),(250,200,80),(90,170,220),
                               (120,200,120)]):
            d.pieslice([x-150*s, y-40*s, x+150*s, y+150*s],
                       180+i*45, 225+i*45, fill=c)
        d.line([(x, y+52*s), (x, y+240*s)], fill=(100, 76, 52),
               width=max(3, int(8*s)))
        d.arc([x-30*s, y+212*s, x+4*s, y+262*s], 0, 180,
              fill=(100, 76, 52), width=max(3, int(7*s)))
    elif name == "basket":
        x, y, s = Wc*0.72, gy, u
        d.polygon([(x-86*s, y-96*s), (x+86*s, y-96*s), (x+62*s, y),
                   (x-62*s, y)], fill=(196, 152, 92))
        for i in range(5):
            yy = y - (78-i*18)*s
            d.line([(x-80*s+i*4*s, yy), (x+80*s-i*4*s, yy)],
                   fill=(162, 122, 68), width=max(2, int(5*s)))
        for i in range(7):
            fx = x + (-60+i*20)*s
            d.ellipse([fx-17*s, y-132*s, fx+17*s, y-96*s],
                      fill=[(240,150,60),(220,70,60),(250,210,80)][i%3])
        d.arc([x-70*s, y-190*s, x+70*s, y-80*s], 180, 360,
              fill=(150, 112, 64), width=max(3, int(7*s)))
    elif name == "fish":
        x, y, s = Wc*0.70, gy-70*u, u
        d.ellipse([x-96*s, y-42*s, x+70*s, y+42*s], fill=(110, 190, 226))
        d.polygon([(x+58*s, y), (x+128*s, y-52*s), (x+128*s, y+52*s)],
                  fill=(80, 160, 210))
        d.polygon([(x-16*s, y-40*s), (x+26*s, y-76*s), (x+40*s, y-34*s)],
                  fill=(80, 160, 210))
        _eye(d, x-58*s, y-10*s, s*0.8, 0, -2)
        d.arc([x-96*s, y-8*s, x-56*s, y+30*s], 300, 60,
              fill=(60, 130, 180), width=max(2, int(4*s)))
        for i in range(4):
            bx = x - (110+i*30)*s
            by = y - (50+i*34)*s + math.sin(t*4+i)*6*s
            d.ellipse([bx-11*s, by-11*s, bx+11*s, by+11*s],
                      outline=(200, 238, 252), width=3)
    elif name == "tea_stall":
        if scene != "chai":
            x, y, sc = Wc*0.56, gy, 0.72*u
            d.rectangle([x, y-220*sc, x+440*sc, y], fill=(186, 144, 96))
            d.polygon([(x-40*sc, y-216*sc), (x+480*sc, y-216*sc),
                       (x+400*sc, y-300*sc), (x+40*sc, y-300*sc)],
                      fill=(150, 118, 76))
            d.rectangle([x+30*sc, y-190*sc, x+410*sc, y-110*sc],
                        fill=(120, 82, 48))
            d.rectangle([x+16*sc, y-110*sc, x+424*sc, y-82*sc],
                        fill=(152, 112, 68))
    elif name == "bird":
        # ahoto/sustho pakhi: matite bosha, dana nare, sesh-e ore
        fly = max(0.0, p - 0.55) * 2.2 if scene == "road2" else 0.0
        x = Wc*0.66 + fly*Wc*0.22
        y = gy - 26*u - fly*Hc*0.42 + math.sin(t*6)*4*u
        s = u
        flap = math.sin(t*10) * (26 if fly else 8) * s
        d.polygon([(x-58*s, y-6*s), (x-104*s, y-34*s-flap),
                   (x-40*s, y+16*s)], fill=(70, 140, 196))
        d.ellipse([x-56*s, y-34*s, x+58*s, y+30*s], fill=(96, 176, 232))
        d.ellipse([x-56*s, y-34*s, x+58*s, y-2*s], fill=(126, 198, 244))
        d.ellipse([x-30*s, y-6*s, x+34*s, y+30*s], fill=(240, 248, 252))
        d.polygon([(x-6*s, y-16*s), (x-58*s, y-52*s-flap),
                   (x+30*s, y-2*s)], fill=(56, 120, 180))
        d.ellipse([x+34*s, y-58*s, x+88*s, y-8*s], fill=(110, 188, 238))
        d.polygon([(x+84*s, y-38*s), (x+118*s, y-28*s), (x+84*s, y-20*s)],
                  fill=(248, 178, 60))
        _eye(d, x+62*s, y-36*s, s*0.75, 0, 2)
        if not fly:
            for lx in (-14, 16):
                d.line([(x+lx*s, y+28*s), (x+lx*s, y+52*s)],
                       fill=(248, 178, 60), width=max(3, int(5*s)))
    elif name == "money_bag":
        x, y, s = Wc*0.60, gy-8*u, u
        d.ellipse([x-64*s, y-24*s, x+64*s, y+6*s], fill=(30, 60, 34, 90))
        d.ellipse([x-58*s, y-104*s, x+58*s, y+2*s], fill=(196, 152, 92))
        d.ellipse([x-58*s, y-104*s, x+58*s, y-52*s], fill=(214, 172, 112))
        d.polygon([(x-26*s, y-96*s), (x+26*s, y-96*s), (x+14*s, y-140*s),
                   (x-14*s, y-140*s)], fill=(176, 132, 76))
        d.rectangle([x-30*s, y-104*s, x+30*s, y-88*s], fill=(140, 96, 52))
        for cx, cy in [(-30, -58), (2, -44), (30, -62), (-8, -72)]:
            d.ellipse([x+(cx-15)*s, y+(cy-15)*s, x+(cx+15)*s, y+(cy+15)*s],
                      fill=(250, 206, 84), outline=(196, 150, 44),
                      width=max(2, int(3*s)))
    else:
        return False
    return True

def frame(t, lines=None, dur=None, vertical=False, moral=""):
    lines = lines or LINES
    dur = dur or DUR
    seg = next((L for L in lines if L[0] <= t < L[1]), lines[-1])
    start, end, scene, speaker, text, visual_entities = _unpack(seg)
    p = (t - start) / max(end - start, 0.01)
    Wc, Hc = (720, 1280) if vertical else (W, H)
    # camera: slow push-in + pan per line on oversized painted bg
    big = bg_cached(scene, int(Wc * 1.14), int(Hc * 1.14))
    zoom = 1.0 + 0.055 * p
    cw, ch = int(Wc / zoom), int(Hc / zoom)
    max_x, max_y = big.size[0] - cw, big.size[1] - ch
    pan = 0.5 + 0.28 * math.sin((start / max(dur, 1)) * 6.28)
    ox = int(max_x * min(1.0, max(0.0, pan + (p - 0.5) * 0.16)))
    oy = int(max_y * (0.42 + 0.1 * p))
    im = big.crop((ox, oy, ox + cw, oy + ch)).resize((Wc, Hc),
                                                     Image.LANCZOS)
    d = ImageDraw.Draw(im, "RGBA")
    gy = int(Hc * (0.80 if (vertical and scene == "river") else 0.905 if vertical else 0.92))
    cs = 1.62 if vertical else 1.12
    os_ = 1.52 if vertical else 1.06
    if vertical:
        rx_walk, rx_talk, ox2 = (86, 452), 228, 528
    else:
        rx_walk, rx_talk, ox2 = (120, 800), 452, 856
    first = start == lines[0][0]
    last = end >= dur - 0.01
    # acting: speaker talks (mouth moves), listener reacts mouth-closed,
    # narrator: walking/looking, no mouth moves.
    if scene in ("road", "forest", "forest_edge", "river") and speaker in ("narr", "rocky"):
        if first:
            rx = lerp(rx_walk[0], rx_walk[1], p)
            mode = "walk"
        elif speaker == "rocky":
            rx = rx_talk + math.sin(t * 0.8) * 22
            mode = "talk"
        else:
            rx = lerp(rx_walk[1] - 160, rx_walk[1], p) if scene != "river" \
                else rx_talk + math.sin(t * 0.8) * 26
            mode = "walk" if scene != "river" else "idle"
        rocky(d, rx, gy, cs, t, mode, 1)
        if scene == "river":
            old_man(d, ox2, gy, os_, t, "idle", -1)
    elif scene in ("forest", "forest_edge", "river") and speaker == "old":
        rocky(d, rx_talk, gy, cs, t, "idle", 1)
        old_man(d, ox2, gy, os_, t, "talk", -1)
    elif scene == "road2":
        if not last:
            rocky(d, lerp(rx_talk - 120, rx_talk + 40, p), gy, cs, t,
                  "talk" if speaker == "rocky" else "walk", 1)
            old_man(d, lerp(ox2 - 280, ox2 - 40, p), gy, os_, t,
                    "talk" if speaker == "old" else "walk", 1)
        else:
            rocky(d, lerp(rx_talk + 40, rx_talk + (175 if vertical else 235), p),
                  gy, cs, t,
                  "talk" if speaker == "rocky" and p < 0.6 else
                  ("wave" if p < 0.6 else "walk"), 1)
            old_man(d, 196 if vertical else ox2 - 40, gy, os_, t,
                    "talk" if speaker == "old" else
                    ("wave" if p < 0.6 else "idle"), 1)
    elif scene in ("courtyard", "field", "school", "market"):
        # topic place: Rocky + (dadu thakle) dialogue, entity pase visible
        if speaker == "narr":
            rocky(d, lerp(rx_talk - 60, rx_talk + 30, p), gy, cs, t,
                  "walk", 1)
        else:
            rocky(d, rx_talk, gy, cs, t,
                  "talk" if speaker == "rocky" else "idle", 1)
        if speaker == "old" or (scene == "courtyard" and end >= dur - 0.01):
            old_man(d, ox2, gy, os_, t,
                    "talk" if speaker == "old" else "idle", -1)
    else:  # chai / home dialogue
        if p < 0.25 and scene == "chai" and speaker == "old":
            rocky(d, lerp(86 if vertical else 120, rx_talk, p / 0.25),
                  gy, cs, t, "walk", 1)
        else:
            rocky(d, rx_talk, gy, cs, t,
                  "talk" if speaker == "rocky" else "idle", 1)
        old_man(d, ox2, gy, os_, t, "talk" if speaker == "old" else "idle", -1)
    # story entities: declared sob entity screen-e thaktei hobe
    drawn = set()
    for ent in visual_entities:
        if draw_entity(d, ent, t, Wc, Hc, gy, scene, p):
            drawn.add(ent)
    missing = [e for e in visual_entities if e not in drawn]
    if missing:
        raise RuntimeError(f"entity render fail: {missing} scene={scene}")
    # scene life overlays
    if scene in ("road", "chai", "home"):
        _rain_overlay(d, t, Wc, Hc)
    else:
        _birds(d, t, Wc, Hc)
    u = Wc / 720.0
    if scene == "chai":
        _steam(d, Wc*0.16 + 120*1.25*u, int(Hc*(0.46 if vertical else 0.58))
               + (330 - 122 - 60) * 1.25 * u, 1.25*u, t)
    if scene == "river":
        rng = random.Random(int(t * 8))
        for i in range(22):
            x, y = rng.uniform(0, Wc), rng.uniform(Hc * 0.66, Hc * 0.97)
            d.line([(x, y), (x + rng.uniform(24, 52), y)],
                   fill=(235, 250, 255, 170), width=3)
    # foreground leaves top corners (depth)
    rngf = random.Random(7)
    for (cx3, cy3) in [(-30, -24), (Wc + 30, -30)]:
        for i in range(26):
            lx = cx3 + rngf.uniform(-70, 150) * (1 if cx3 < Wc/2 else -1)
            ly = cy3 + rngf.uniform(0, 120)
            r = rngf.uniform(20, 46)
            d.ellipse([lx - r, ly - r*0.6, lx + r, ly + r*0.6],
                      fill=rngf.choice([(44, 112, 54, 235), (62, 134, 66, 235),
                                        (84, 156, 78, 235)]))
    im = vignette(grain(im.convert("RGB")))
    return im

# ---------- audio (locked voices) ----------
def synth_voice(work, lines=None):
    lines = lines or LINES
    clips = []
    for i, _line in enumerate(lines):
        start, end, scene, speaker, text, _ents = _unpack(_line)
        raw = os.path.join(work, f"line{i}.mp3")
        ok = os.path.exists(raw) and os.path.getsize(raw) > 3000
        edge = {"rocky": ("bn-IN-TanishaaNeural", "+3%", "+3Hz"),
                "old": ("bn-IN-BashkarNeural", "-9%", "-9Hz"),
                "narr": ("bn-BD-PradeepNeural", "-2%", "-2Hz")}[speaker]
        if not ok:
            import time as _time
            for rate, pitch in [(edge[1], edge[2]), (edge[1], "+0Hz"),
                                ("+0%", "+0Hz")]:
                for attempt in range(2):
                    try:
                        r = subprocess.run(
                            [sys.executable, "-m", "edge_tts", "--voice",
                             edge[0], f"--rate={rate}", f"--pitch={pitch}",
                             "--text", text, "--write-media", raw],
                            timeout=60, capture_output=True, text=True)
                        ok = (r.returncode == 0 and os.path.exists(raw)
                              and os.path.getsize(raw) > 3000)
                        if ok:
                            print(f"voice line{i}: edge-tts {edge[0]}")
                            break
                    except Exception as e:
                        print(f"WARN edge-tts line{i}: {e}")
                    _time.sleep(2)
                if ok:
                    break
        if not ok and os.path.exists("/opt/hatch/bin/tts"):
            muse = {"rocky": ("avocado_v2:ronan", "105"),
                    "old": ("avocado_v2:TruthTeller", "90"),
                    "narr": ("avocado_v2:miles", "98")}[speaker]
            try:
                subprocess.run(["/opt/hatch/bin/tts", "speak", "--language",
                                "bn", "--voice", muse[0], "--speed", muse[1],
                                "--output", raw, "--text", text],
                               check=True, timeout=120, capture_output=True)
                ok = os.path.getsize(raw) > 3000
                if ok: print(f"voice line{i}: muse-tts {muse[0]}")
            except Exception as e:
                print("WARN muse tts", str(e)[:150]); ok = False
        if not ok:
            from gtts import gTTS
            gTTS(text, lang="bn").save(raw)
            print(f"voice line{i}: gTTS fallback")
        slot = end - start - 0.3
        dur = float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", raw]))
        tempo = max(0.9, min(1.15, dur / slot))
        out = os.path.join(work, f"line{i}.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                        f"atempo={tempo:.3f},loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "44100", out], check=True)
        clips.append((start, out))
    return clips

def build_audio(work, clips, dur=60.0, rain_scene=True):
    rain_wav = os.path.join(work, "rain.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", f"anoisesrc=color=pink:amplitude=0.5:duration={dur}",
                    "-af", f"lowpass=f=900,volume={0.13 if rain_scene else 0.05},"
                           f"afade=t=out:st={max(dur-8,0)}:d=8",
                    "-ar", "44100", rain_wav], check=True)
    music = os.path.join(work, "music.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error",
                    "-f", "lavfi", "-i", f"sine=frequency=261.6:duration={dur}",
                    "-f", "lavfi", "-i", f"sine=frequency=329.6:duration={dur}",
                    "-f", "lavfi", "-i", f"sine=frequency=392:duration={dur}",
                    "-filter_complex",
                    "[0][1][2]amix=inputs=3,tremolo=f=0.4:d=0.6,volume=0.05,"
                    f"afade=t=in:d=3,afade=t=out:st={max(dur-6,0)}:d=6[m]",
                    "-map", "[m]", "-ar", "44100", music], check=True)
    inputs, filt = [], []
    for i, (start, path) in enumerate(clips):
        inputs += ["-i", path]
        filt.append(f"[{i}]adelay={int(start*1000)}|{int(start*1000)}[v{i}]")
    inputs += ["-i", rain_wav, "-i", music]
    n = len(clips)
    filt.append("".join(f"[v{i}]" for i in range(n)) +
                f"amix=inputs={n}:normalize=0[voice]")
    filt.append(f"[voice][{n}][{n+1}]amix=inputs=3:normalize=0,"
                "loudnorm=I=-15:TP=-2[a]")
    out = os.path.join(work, "audio.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + inputs +
                   ["-filter_complex", ";".join(filt), "-map", "[a]",
                    "-t", str(dur), "-ar", "44100", out], check=True)
    return out

def render(out, lines, dur, vertical=False, moral="", work=None):
    info = validate_lines(lines)
    print("visual entity gate ok:", info)
    work = work or tempfile.mkdtemp(prefix="rocky_rich_")
    os.makedirs(work, exist_ok=True)
    clips = synth_voice(work, lines)
    rain_scene = any(L[2] in ("road", "chai", "home") for L in lines)
    audio = build_audio(work, clips, dur, rain_scene=rain_scene)
    w, h = (720, 1280) if vertical else (W, H)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-i", audio,
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
         "-preset", "veryfast",
         "-c:a", "aac", "-b:a", "160k", "-t", str(dur), "-shortest", out],
        stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        proc.stdin.write(frame(i / FPS, lines, dur, vertical, moral).tobytes())
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg render fail ({proc.returncode})")
    print("done", out)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sample", "short", "long"],
                    default="sample")
    ap.add_argument("--out", default=None)
    ap.add_argument("--work", default=None)
    ap.add_argument("--story-index", type=int, default=None)
    ap.add_argument("--meta-dir", default=".")
    ap.add_argument("--dry-plan", action="store_true")
    a = ap.parse_args()
    import rocky_stories as stories
    import rocky_meta
    if a.mode == "short":
        story = stories.pick_short(a.story_index)
        lines = stories.line_times(story["lines"], stories.SHORT_SLOT)
        dur = stories.SHORT_SLOT * len(lines)
        out = a.out or "final.mp4"
        chapters = None
    elif a.mode == "long":
        idx = os.environ.get("ROCKY_LONG_INDEX")
        story = (stories.LONG_STORIES[int(idx) % len(stories.LONG_STORIES)]
                 if idx not in (None, "") else stories.pick_long())
        lines = stories.line_times(story["lines"], stories.LONG_SLOT)
        dur = stories.LONG_SLOT * len(lines)
        out = a.out or "rocky_long_animated.mp4"
        chapters, seen = [], set()
        for (start, *_), ch in zip(lines, story["line_chapters"]):
            if ch not in seen:
                seen.add(ch)
                chapters.append((start, ch))
    else:
        story = stories.SHORT_STORIES[0]
        lines, dur = LINES, DUR
        out = a.out or "rocky-animated-sample.mp4"
        chapters = None
    print(f"mode={a.mode} story={story['id']} lines={len(lines)} dur={dur:.0f}s")
    if a.mode in ("short", "long"):
        import script_rules
        script_rules.check_or_raise(story)
        print("script rules ok")
        rocky_meta.write_meta_files(story, a.mode, chapters, a.meta_dir)
        import json
        with open(os.path.join(a.meta_dir, "story.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"title_bn": story["title_bn"],
                       "description_bn": story["summary_bn"],
                       "story_id": story["id"], "kind": a.mode},
                      f, ensure_ascii=False, indent=1)
    if a.dry_plan:
        print("dry-plan ok, render skip")
        return
    render(out, lines, dur, vertical=(a.mode == "short"),
           moral=story.get("moral_bn", ""), work=a.work)

if __name__ == "__main__":
    main()
