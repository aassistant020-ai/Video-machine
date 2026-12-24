#!/usr/bin/env python3
"""Rocky animated pipeline (Alex approved style 2026-12-23): 2D village
cartoon, characters act + dialogue, NO burned captions, good Bengali voice.
Modes:
  --mode short   720x1280 vertical, ~59s, daily story rotation, meta+thumbnail
  --mode long    1280x720, ~9-9:30, chapters, meta+thumbnail, weekly
                 story rotation (ROCKY_LONG_INDEX diye override)
  --mode sample  1280x720, 60s fixed sample story (default, ager moto)
Voice: edge-tts Bengali natural (Rocky young / dadu old / narrator calm),
else Muse tts CLI if present, else gTTS last fallback.
"""
import argparse, math, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 24
FONT = "/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf"

# (start, end, scene, speaker, bengali line)
LINES = [
 (0.5, 6.0, "road", "narr", "ঝমঝম বৃষ্টি! রকি গ্রামের কাদা রাস্তা দিয়ে হেঁটে চলেছে।"),
 (6.0, 12.0, "road", "rocky", "উফ! বৃষ্টিতে পুরো ভিজে গেলাম। সামনে একটা চায়ের দোকান দেখছি!"),
 (12.0, 18.0, "chai", "old", "এসো বাবা, এসো! এই বৃষ্টিতে কোথায় যাচ্ছ তুমি?"),
 (18.0, 24.0, "chai", "rocky", "দাদু, আমি রকি। নদীর ওপারের গ্রামে যাব, কিন্তু রাস্তা ডুবে গেছে।"),
 (24.0, 30.0, "chai", "old", "চিন্তা করো না। আগে গরম চা খাও, তারপর আমি পথ দেখিয়ে দেব।"),
 (30.0, 36.0, "home", "narr", "দাদু রকিকে নিজের ঘরে নিয়ে গেলেন, শুকনো কাপড় আর খাবার দিলেন।"),
 (36.0, 42.0, "home", "rocky", "দাদু, আপনি এত গরিব হয়েও আমাকে সব দিলেন কেন?"),
 (42.0, 48.0, "home", "old", "বাবা, মানুষের আসল সম্পদ টাকা নয়, মানুষের পাশে দাঁড়ানো।"),
 (48.0, 54.0, "road2", "narr", "বৃষ্টি থামলে দাদু রকিকে নদীর ঘাট পর্যন্ত এগিয়ে দিলেন।"),
 (54.0, 60.0, "road2", "rocky", "ধন্যবাদ দাদু! আমিও একদিন অন্যের পাশে দাঁড়াব। এটাই আমার প্রতিজ্ঞা।"),
]
DUR = 60.0

def font(sz, bold=True):
    return ImageFont.truetype(FONT if bold else FONT_R, sz)

def lerp(a, b, t): return a + (b - a) * max(0.0, min(1.0, t))

# ---------- painted backgrounds ----------
def sky(d, top=(70,85,110), bot=(150,160,170)):
    for y in range(430):
        t = y / 430
        d.line([(0, y), (W, y)], fill=tuple(int(lerp(top[i], bot[i], t)) for i in range(3)))

def clouds(d, t, dark=True):
    rng = random.Random(7)
    for i in range(9):
        x = (rng.randint(-100, W) + t * (12 + i * 3)) % (W + 300) - 150
        y = rng.randint(10, 110); r = rng.randint(45, 95)
        c = (88, 98, 118) if dark else (200, 205, 215)
        for dx, dy, rr in [(0,0,r),(-r,10,r*0.7),(r,8,r*0.75),(0,-r*0.4,r*0.6)]:
            d.ellipse([x+dx-rr, y+dy-rr*0.45, x+dx+rr, y+dy+rr*0.45], fill=c)

def tree(d, x, y, s, t, seed=1):
    sway = math.sin(t * 1.6 + seed) * 6 * s
    d.polygon([(x-14*s, y), (x+14*s, y), (x+6*s+sway*0.3, y-150*s), (x-6*s+sway*0.3, y-150*s)], fill=(92,64,40))
    rng = random.Random(seed)
    for i in range(26):
        a = rng.uniform(0, 6.28); rr = rng.uniform(20, 95) * s
        cx = x + math.cos(a)*rr + sway; cy = y - 185*s + math.sin(a)*rr*0.55
        r = rng.uniform(26, 48) * s
        g = rng.choice([(46,110,52),(58,128,60),(38,96,48),(70,140,66)])
        d.ellipse([cx-r, cy-r*0.8, cx+r, cy+r*0.8], fill=g)

def house(d, x, y, s, wall=(196,164,120), roof=(150,74,52), lit=True):
    d.rectangle([x, y-150*s, x+300*s, y], fill=wall, outline=(120,92,60), width=3)
    d.polygon([(x-35*s, y-150*s), (x+335*s, y-150*s), (x+260*s, y-235*s), (x+40*s, y-235*s)], fill=roof, outline=(110,54,38))
    for i in range(6):
        d.line([(x-20*s+i*58*s, y-158*s), (x+55*s+i*42*s, y-228*s)], fill=(128,62,44), width=3)
    d.rectangle([x+120*s, y-115*s, x+185*s, y], fill=(96,62,36), outline=(70,44,24), width=3)
    for wx in (x+35*s, x+220*s):
        d.rectangle([wx, y-120*s, wx+55*s, y-60*s], fill=(255,196,92) if lit else (70,80,95), outline=(90,64,36), width=3)
        d.line([(wx+27*s, y-120*s), (wx+27*s, y-60*s)], fill=(90,64,36), width=3)

def ground(d, road=True):
    d.rectangle([0, 430, W, H], fill=(86,128,66))
    d.rectangle([0, 430, W, 470], fill=(74,114,58))
    if road:
        d.polygon([(430, H), (850, H), (700, 450), (590, 450)], fill=(150,116,80))
        d.polygon([(520, H), (760, H), (685, 450), (610, 450)], fill=(166,130,92))
    rng = random.Random(3)
    for i in range(14):  # puddles
        x, y = rng.randint(40, W-140), rng.randint(500, 680)
        d.ellipse([x, y, x+rng.randint(60,150), y+16], fill=(140,165,185))

def bg_road(t, clearing=False):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    if clearing: sky(d, (120,160,205), (215,228,235))
    else: sky(d)
    clouds(d, t, dark=not clearing)
    d.rectangle([0, 400, W, 450], fill=(70,108,62))
    house(d, 60, 470, 0.85); house(d, 950, 465, 0.75, wall=(205,178,138))
    tree(d, 420, 480, 1.0, t, 1); tree(d, 880, 475, 0.8, t, 2); tree(d, 120, 500, 0.65, t, 3)
    ground(d)
    if clearing:
        d.ellipse([1080, 40, 1180, 140], fill=(255,214,92))
    return im

def bg_chai(t):
    im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im, "RGBA")
    sky(d, (66,80,104), (140,150,160)); clouds(d, t)
    d.rectangle([0, 400, W, 450], fill=(68,104,60))
    tree(d, 1130, 480, 0.95, t, 5); house(d, 30, 465, 0.7)
    ground(d, road=False)
    # chai stall
    x, y = 380, 620
    d.rectangle([x, y-260, x+520, y], fill=(172,132,88), outline=(110,82,50), width=4)
    d.polygon([(x-50, y-260), (x+570, y-260), (x+480, y-350), (x+40, y-350)], fill=(128,96,70), outline=(96,70,48))
    for i in range(9):
        d.line([(x-40+i*68, y-264), (x+48+i*54, y-346)], fill=(108,80,58), width=4)
    d.rectangle([x+40, y-230, x+480, y-120], fill=(96,66,40))          # dark interior
    d.rectangle([x+40, y-230, x+480, y-120], outline=(70,48,28), width=4)
    d.rectangle([x+20, y-120, x+500, y-95], fill=(140,102,62))          # counter
    # kettle + cups + jars
    d.ellipse([x+90, y-165, x+160, y-118], fill=(180,185,195), outline=(110,115,125), width=3)
    d.polygon([(x+155, y-150), (x+195, y-165), (x+160, y-128)], fill=(160,165,175))
    steam = math.sin(t*3)*4
    for i in range(3):
        sx = x+115+i*14+steam*(i-1)
        d.arc([sx-10, y-215-i*16, sx+14, y-178-i*16], 300, 140, fill=(230,235,240), width=4)
    for i, c in enumerate([(220,90,70),(240,180,80),(120,180,110),(90,150,220)]):
        jx = x+300+i*48
        d.rectangle([jx, y-158, jx+36, y-120], fill=c, outline=(90,70,50), width=2)
    # hanging lantern (flicker)
    fl = 0.85 + 0.15*math.sin(t*11) * math.sin(t*5.3)
    lx, ly = x+260, y-205
    d.line([(lx, y-260), (lx, ly-22)], fill=(60,45,30), width=3)
    glow = int(46*fl)
    d.ellipse([lx-glow, ly-glow, lx+glow, ly+glow], fill=(255,214,130,70))
    d.ellipse([lx-16, ly-22, lx+16, ly+22], fill=(255,190,80), outline=(150,100,40), width=3)
    # bench
    d.rectangle([x+60, y-55, x+460, y-38], fill=(120,86,52))
    d.rectangle([x+85, y-38, x+105, y], fill=(96,66,40)); d.rectangle([x+415, y-38, x+435, y], fill=(96,66,40))
    # sign board
    d.rectangle([x+150, y-335, x+370, y-292], fill=(250,240,210), outline=(140,100,60), width=3)
    d.text((x+260, y-314), "চায়ের দোকান", font=font(30), fill=(160,60,40), anchor="mm")
    return im.convert("RGB")

def bg_home(t):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    sky(d, (72,86,110), (148,156,164)); clouds(d, t)
    d.rectangle([0, 400, W, 450], fill=(70,108,62))
    tree(d, 1150, 490, 1.05, t, 8); tree(d, 90, 485, 0.8, t, 9)
    ground(d, road=False)
    x, y = 300, 640
    d.rectangle([x, y-300, x+640, y], fill=(198,166,122), outline=(124,96,62), width=4)
    d.polygon([(x-60, y-300), (x+700, y-300), (x+580, y-405), (x+60, y-405)], fill=(152,76,54), outline=(112,54,38))
    for i in range(11):
        d.line([(x-45+i*68, y-306), (x+70+i*52, y-398)], fill=(130,64,46), width=4)
    # veranda pillars + platform
    d.rectangle([x-30, y-40, x+670, y], fill=(168,138,98))
    for px in (x+10, x+300, x+600):
        d.rectangle([px, y-300, px+22, y-40], fill=(120,88,54))
    d.rectangle([x+250, y-240, x+390, y-40], fill=(100,64,36), outline=(72,46,24), width=4)  # door
    d.ellipse([x+355, y-150, x+372, y-133], fill=(220,180,90))
    for wx in (x+70, x+470):
        d.rectangle([wx, y-250, wx+110, y-150], fill=(255,198,96), outline=(96,68,38), width=4)
        d.line([(wx+55, y-250), (wx+55, y-150)], fill=(96,68,38), width=3)
        d.line([(wx, y-200), (wx+110, y-200)], fill=(96,68,38), width=3)
    # clay stove with fire on veranda
    sx, sy = x+120, y-40
    d.polygon([(sx-45, sy), (sx+45, sy), (sx+30, sy-55), (sx-30, sy-55)], fill=(150,100,70))
    fl = math.sin(t*13)*5
    d.polygon([(sx-18, sy-50), (sx+18, sy-50), (sx+fl, sy-105)], fill=(245,140,50))
    d.polygon([(sx-9, sy-50), (sx+9, sy-50), (sx-fl, sy-82)], fill=(255,205,80))
    d.ellipse([sx-38, sy-128, sx+38, sy-100], fill=(90,90,98))
    return im


def bg_forest(t):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    sky(d, (110, 175, 215), (205, 232, 225)); clouds(d, t, dark=False)
    d.ellipse([1080, 36, 1180, 136], fill=(255, 220, 100))
    d.rectangle([0, 390, W, 450], fill=(58, 116, 60))
    for x, s, sd in [(90,1.15,11),(300,0.9,12),(560,1.25,13),(840,0.95,14),(1120,1.2,15)]:
        tree(d, x, 500, s, t, sd)
    ground(d)
    rng = random.Random(21)
    for i in range(26):  # flowers
        x, y = rng.randint(20, W-20), rng.randint(540, 700)
        d.ellipse([x, y, x+12, y+12], fill=rng.choice([(245,120,150),(255,205,80),(200,140,240),(255,255,255)]))
    return im

def bg_river(t):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im, "RGBA")
    sky(d, (105, 170, 220), (215, 235, 240)); clouds(d, t, dark=False)
    d.ellipse([90, 36, 190, 136], fill=(255, 220, 100))
    d.rectangle([0, 380, W, 450], fill=(66, 124, 64))
    tree(d, 150, 480, 1.0, t, 16); tree(d, 1140, 475, 0.9, t, 17)
    house(d, 950, 465, 0.7)
    d.rectangle([0, 450, W, H], fill=(86, 140, 80))
    # river band with moving sparkle
    d.polygon([(0, 560), (W, 520), (W, H), (0, H)], fill=(74, 156, 205))
    rng = random.Random(31)
    for i in range(40):
        x = (rng.randint(0, W) + int(t*40)) % W
        y = rng.randint(560, 700)
        d.line([(x, y), (x+34, y)], fill=(200, 232, 248), width=3)
    # stepping stones
    for x in (300, 520, 740, 960):
        d.ellipse([x-70, 600, x+70, 648], fill=(150, 148, 140), outline=(110,108,100), width=3)
    return im.convert("RGB")

BGS = {"forest": bg_forest, "river": bg_river, "road": lambda t: bg_road(t), "road2": lambda t: bg_road(t, clearing=True),
       "chai": bg_chai, "home": bg_home}

# ---------- articulated characters ----------
def limb(d, x, y, ang, length, width, color):
    ex, ey = x + math.sin(ang)*length, y + math.cos(ang)*length
    d.line([(x, y), (ex, ey)], fill=color, width=int(width))
    d.ellipse([ex-width/2, ey-width/2, ex+width/2, ey+width/2], fill=color)
    return ex, ey

def rocky(d, x, y, s, t, mode, face=1):
    """y = ground. mode: walk/talk/idle/wave"""
    bob = abs(math.sin(t*7))*7*s if mode == "walk" else math.sin(t*2.2)*2*s
    hip_y = y - 118*s - bob; sh_y = y - 205*s - bob
    swing = math.sin(t*7)*0.75 if mode == "walk" else 0.06
    # backpack behind
    d.rounded_rectangle([x-58*s*face-28*s, sh_y+6*s, x-58*s*face+28*s, hip_y+16*s], 16*s, fill=(146,96,54), outline=(104,66,36), width=3)
    # far leg/arm (darker)
    fx, fy = limb(d, x, hip_y, -swing*face, 112*s, 26*s, (96,88,64))
    d.ellipse([fx-20*s, fy-10*s, fx+24*s, fy+8*s], fill=(84,58,38))
    limb(d, x, sh_y+14*s, swing*0.8*face, 92*s, 22*s, (92,104,58))
    # torso jacket
    d.polygon([(x-40*s, sh_y), (x+40*s, sh_y), (x+34*s, hip_y+8*s), (x-34*s, hip_y+8*s)], fill=(112,126,66), outline=(80,92,46))
    d.polygon([(x-14*s, sh_y), (x+16*s, sh_y), (x+12*s, hip_y), (x-12*s, hip_y)], fill=(44,44,48))
    d.rectangle([x-36*s, hip_y-4*s, x+36*s, hip_y+12*s], fill=(110,76,44))  # belt
    # compass on chest
    cx, cy = x+20*s*face, sh_y+58*s
    d.ellipse([cx-15*s, cy-15*s, cx+15*s, cy+15*s], fill=(232,196,110), outline=(150,116,52), width=3)
    d.polygon([(cx, cy-11*s), (cx+4*s, cy), (cx, cy+11*s), (cx-4*s, cy)], fill=(200,60,50))
    # near leg
    nx, ny = limb(d, x, hip_y, swing*face, 112*s, 28*s, (122,112,80))
    d.ellipse([nx-22*s, ny-11*s, nx+27*s, ny+9*s], fill=(104,70,44))
    # near arm
    if mode == "wave":
        ax, ay = limb(d, x+30*s*face, sh_y+14*s, 2.6*face + math.sin(t*9)*0.35, 92*s, 24*s, (112,126,66))
    elif mode == "talk":
        ax, ay = limb(d, x+30*s*face, sh_y+14*s, (0.85+math.sin(t*5)*0.3)*face, 92*s, 24*s, (112,126,66))
    else:
        ax, ay = limb(d, x+30*s*face, sh_y+14*s, -swing*0.8*face, 92*s, 24*s, (112,126,66))
    d.ellipse([ax-13*s, ay-13*s, ax+13*s, ay+13*s], fill=(240,190,150))
    # head
    hx, hy = x + 4*s*face, sh_y - 52*s + (math.sin(t*6)*3*s if mode == "talk" else 0)
    d.ellipse([hx-42*s, hy-46*s, hx+42*s, hy+46*s], fill=(244,196,156), outline=(196,148,110), width=2)
    d.pieslice([hx-44*s, hy-52*s, hx+44*s, hy+22*s], 180, 360, fill=(52,38,28))  # hair
    d.ellipse([hx-44*s, hy-30*s, hx-28*s, hy+2*s], fill=(52,38,28))
    ex = hx + 16*s*face
    d.ellipse([ex-6*s, hy-8*s, ex+6*s, hy+8*s], fill=(40,32,28))
    d.ellipse([hx-20*s*face-5*s, hy-8*s, hx-20*s*face+5*s, hy+8*s], fill=(40,32,28))
    d.arc([ex-14*s, hy-22*s, ex+16*s, hy-2*s], 200, 340, fill=(52,38,28), width=max(2,int(4*s)))
    d.ellipse([hx+22*s*face-11*s, hy+8*s, hx+22*s*face+11*s, hy+24*s], fill=(244,160,140))
    mx, my = hx + 14*s*face, hy + 26*s
    if mode in ("talk", "wave"):
        mo = (0.5 + 0.5*math.sin(t*16)) * 13*s + 3*s
        d.ellipse([mx-11*s, my-mo/2, mx+11*s, my+mo/2], fill=(150,70,60))
    else:
        d.arc([mx-13*s, my-8*s, mx+13*s, my+10*s], 15, 165, fill=(150,80,64), width=max(2,int(4*s)))

def old_man(d, x, y, s, t, mode, face=-1):
    bob = abs(math.sin(t*4.5))*4*s if mode == "walk" else math.sin(t*1.8)*1.5*s
    hip_y = y - 108*s - bob; sh_y = y - 192*s - bob
    swing = math.sin(t*4.5)*0.45 if mode == "walk" else 0.05
    fx, fy = limb(d, x, hip_y, -swing*face, 104*s, 24*s, (226,220,204))
    d.ellipse([fx-18*s, fy-8*s, fx+22*s, fy+7*s], fill=(120,86,58))
    limb(d, x, sh_y+12*s, swing*0.7*face, 86*s, 21*s, (214,206,188))
    # kurta
    d.polygon([(x-42*s, sh_y), (x+42*s, sh_y), (x+48*s, hip_y+34*s), (x-48*s, hip_y+34*s)], fill=(238,232,216), outline=(196,188,168))
    d.line([(x, sh_y+8*s), (x, hip_y+30*s)], fill=(196,188,168), width=3)
    nx, ny = limb(d, x, hip_y+26*s, swing*face, 82*s, 25*s, (232,226,210))
    d.ellipse([nx-20*s, ny-9*s, nx+25*s, ny+8*s], fill=(136,98,66))
    # near arm + stick
    if mode == "talk":
        ax, ay = limb(d, x+32*s*face, sh_y+12*s, (0.8+math.sin(t*4)*0.28)*face, 86*s, 22*s, (238,232,216))
    else:
        ax, ay = limb(d, x+32*s*face, sh_y+12*s, -swing*0.7*face, 86*s, 22*s, (238,232,216))
    d.ellipse([ax-12*s, ay-12*s, ax+12*s, ay+12*s], fill=(226,172,132))
    if mode != "talk":
        d.line([(ax, ay), (ax+16*s*face, y)], fill=(110,78,46), width=max(3,int(7*s)))
    # head, white hair + beard, glasses
    hx, hy = x + 4*s*face, sh_y - 48*s + (math.sin(t*5)*3*s if mode == "talk" else 0)
    d.ellipse([hx-40*s, hy-44*s, hx+40*s, hy+44*s], fill=(232,178,138), outline=(190,142,104), width=2)
    d.pieslice([hx-42*s, hy-50*s, hx+42*s, hy+14*s], 180, 360, fill=(238,238,238))
    d.pieslice([hx-36*s, hy-6*s, hx+38*s, hy+78*s], 0, 180, fill=(240,240,240))  # beard
    ex = hx + 15*s*face
    ex2 = hx - 17*s*face
    for exx in (ex, ex2):
        d.ellipse([exx-14*s, hy-16*s, exx+14*s, hy+12*s], outline=(70,60,50), width=max(2,int(3*s)))
        d.ellipse([exx-5*s, hy-7*s, exx+5*s, hy+7*s], fill=(40,32,28))
    d.line([(ex-14*s, hy-4*s), (ex2+14*s, hy-4*s)], fill=(70,60,50), width=max(2,int(3*s)))
    mx, my = hx + 12*s*face, hy + 24*s
    if mode == "talk":
        mo = (0.5 + 0.5*math.sin(t*13)) * 11*s + 3*s
        d.ellipse([mx-10*s, my-mo/2, mx+10*s, my+mo/2], fill=(140,66,58))
    else:
        d.arc([mx-12*s, my-6*s, mx+12*s, my+10*s], 15, 165, fill=(150,90,70), width=max(2,int(4*s)))

def rain(d, t, amount=1.0):
    rng = random.Random(int(t*24))
    n = int(260 * amount)
    for i in range(n):
        x = rng.randint(-40, W); y = rng.randint(0, H)
        d.line([(x, y), (x-7, y+26)], fill=(185,205,225), width=2)
    rng2 = random.Random(99)
    for i in range(16):  # ripples
        x, y = rng2.randint(40, W-80), rng2.randint(540, 690)
        r = ((t*30 + i*7) % 22)
        d.ellipse([x-r, y-r*0.3, x+r, y+r*0.3], outline=(190,210,228), width=2)

_BG_CACHE = {}

def _bg(scene, t, vertical):
    key = (scene, int(t * 6), vertical)
    if key in _BG_CACHE:
        return _BG_CACHE[key].copy()
    im = BGS[scene](t)
    if vertical:
        # 720x1280: painted bg upore, boro ground foreground niche
        small = im.resize((720, 405))
        canvas = Image.new("RGB", (720, 1280), (86, 140, 80))
        d = ImageDraw.Draw(canvas)
        for y in range(300):  # sky gradient extension
            t = y / 300
            d.line([(0, y), (720, y)],
                   fill=(int(96 + 30 * t), int(165 + 25 * t), int(222 - 10 * t)))
        canvas.paste(small, (0, 290))
        d.rectangle([0, 690, 720, 1280], fill=(84, 138, 72))
        d.polygon([(180, 1280), (560, 1280), (440, 700), (320, 700)],
                  fill=(156, 122, 84))
        rng = random.Random(5)
        for i in range(30):
            x, y = rng.randint(10, 700), rng.randint(760, 1240)
            d.ellipse([x, y, x+13, y+13],
                      fill=rng.choice([(245,120,150),(255,205,80),(255,255,255)]))
        im = canvas
    if len(_BG_CACHE) > 240:
        _BG_CACHE.clear()
    _BG_CACHE[key] = im
    return im.copy()

def frame(t, lines=None, dur=None, vertical=False, moral=""):
    lines = lines or LINES
    dur = dur or DUR
    seg = next((L for L in lines if L[0] <= t < L[1]), lines[-1])
    start, end, scene, speaker, text = seg
    p = (t - start) / max(end - start, 0.01)
    im = _bg(scene, t, vertical)
    d = ImageDraw.Draw(im, "RGBA")
    Wc, Hc = im.size
    gy = 1150 if vertical else 648
    cs = 1.55 if vertical else 1.05          # character scale
    os_ = 1.45 if vertical else 1.0
    # positions (fraction of width): rocky left, old right
    if vertical:
        rx_walk = (70, 430); rx_talk, ox = 215, 520
    else:
        rx_walk = (90, 760); rx_talk, ox = 430, 830
    first = start == lines[0][0]
    last = end >= dur - 0.01
    if scene in ("road", "forest", "river") and speaker in ("narr", "rocky") \
            and not (scene == "river" and speaker == "old"):
        # walking / acting scene; old joins in later half of some lines
        rx = lerp(rx_walk[0], rx_walk[1], p) if first else \
            lerp(rx_walk[1], rx_walk[1] + (120 if not vertical else 60), p) \
            if scene == "road" else rx_talk + math.sin(t * 0.9) * 30
        mode = "walk" if speaker == "narr" else "talk"
        if scene == "river" and speaker == "rocky":
            mode = "talk" if p > 0.4 else "walk"
        rocky(d, rx, gy, cs, t, mode, 1)
        if scene == "road" and first and 2.2 < t < 2.45:
            d.rectangle([0, 0, Wc, Hc], fill=(255, 255, 240, 110))
    elif scene == "road2":
        if not last:
            rocky(d, lerp(rx_talk - 130, rx_talk + 60, p), gy, cs, t, "walk", 1)
            old_man(d, lerp(ox - 300, ox - 60, p), gy, os_, t, "walk", 1)
        else:
            rocky(d, lerp(rx_talk + 60, rx_talk + (285 if vertical else 260), p),
                  gy, cs, t, "walk" if p > 0.55 else "wave", 1)
            old_man(d, (185 if vertical else ox - 60), gy, os_, t,
                    "wave" if p < 0.55 else "idle", 1)
    else:  # chai / home / dialogue scenes
        if p < 0.25 and scene == "chai" and speaker == "old":
            rocky(d, lerp(90 if not vertical else 70, rx_talk, p / 0.25),
                  gy, cs, t, "walk", 1)
        else:
            rocky(d, rx_talk, gy, cs, t,
                  "talk" if speaker == "rocky" else "idle", 1)
        old_man(d, ox, gy, os_, t, "talk" if speaker == "old" else "idle", -1)
    # weather: rain only on road/chai/home early scenes of rain story feel;
    # forest/river/road2 = clear. Sample story keeps rain till road2.
    if scene in ("road", "chai", "home"):
        # scale rain to canvas
        if vertical:
            rng = random.Random(int(t * 24))
            for i in range(200):
                x, y = rng.randint(-30, Wc), rng.randint(0, Hc)
                d.line([(x, y), (x - 7, y + 26)], fill=(185, 205, 225), width=2)
        else:
            rain(d, t, 1.0)
    if moral and t > dur - 3.0:
        label = "শিক্ষা: " + moral
        f = font(34 if vertical else 36)
        tw = d.textlength(label, font=f)
        if tw > Wc - 60:
            f = font(28)
            tw = d.textlength(label, font=f)
        y0 = 90 if vertical else 60
        d.rounded_rectangle([(Wc - tw) / 2 - 24, y0, (Wc + tw) / 2 + 24, y0 + 84],
                            20, fill=(20, 26, 40, 215))
        d.text((Wc / 2, y0 + 42), label, font=f, fill=(255, 224, 140),
               anchor="mm")
    # caption bad (Alex)
    return im

# ---------- audio ----------
def synth_voice(work, lines=None):
    """Per-line TTS placed at line start; edge-tts first, gTTS fallback."""
    lines = lines or LINES
    clips = []
    for i, (start, end, scene, speaker, text) in enumerate(lines):
        raw = os.path.join(work, f"line{i}.mp3")
        ok = os.path.exists(raw) and os.path.getsize(raw) > 3000  # resume
        # Matching natural voices (Alex 2026-12-24: ager pitch/rate-e
        # chipmunk/robotic lagchilo). Rocky young boy = Tanishaa halka
        # pitch, dadu = Bashkar slow/low, narrator = Pradeep calm.
        edge = {"rocky": ("bn-IN-TanishaaNeural", "+3%", "+3Hz"),
                "old": ("bn-IN-BashkarNeural", "-9%", "-9Hz"),
                "narr": ("bn-BD-PradeepNeural", "-2%", "-2Hz")}[speaker]
        if not ok:
            # Voice lock: eki voice thakbe. Kichu voice-e pitch/rate
            # adjustment fail kore (2026-12-24 long run: Bashkar/Pradeep
            # sob line gTTS fallback), tai age locked pitch/rate, tarpor
            # no-pitch, tarpor plain — voice kokhono bodlabe na.
            import time as _time
            variants = [(edge[1], edge[2]), (edge[1], "+0Hz"),
                        ("+0%", "+0Hz")]
            for rate, pitch in variants:
                for attempt in range(2):
                    try:
                        # --rate=-9% form: alada arg hole argparse
                        # negative value-ke option bhebe error dey
                        # (2026-12-24 long run #2 log-e dhora poreche).
                        r = subprocess.run(
                            [sys.executable, "-m", "edge_tts", "--voice",
                             edge[0], f"--rate={rate}", f"--pitch={pitch}",
                             "--text", text, "--write-media", raw],
                            timeout=60, capture_output=True, text=True)
                        ok = (r.returncode == 0 and os.path.exists(raw)
                              and os.path.getsize(raw) > 3000)
                        if ok:
                            print(f"voice line{i}: edge-tts {edge[0]}"
                                  f" rate={rate} pitch={pitch}")
                            break
                        err = (r.stderr or r.stdout or "").strip()[-200:]
                        print(f"WARN edge-tts line{i} {edge[0]} rate={rate}"
                              f" pitch={pitch} rc={r.returncode}: {err}")
                    except Exception as e:
                        print(f"WARN edge-tts line{i} {edge[0]}: {e}")
                    _time.sleep(2)
                if ok:
                    break
        if not ok and os.path.exists("/opt/hatch/bin/tts"):
            muse = {"rocky": ("avocado_v2:ronan", "105"),
                    "old": ("avocado_v2:TruthTeller", "90"),
                    "narr": ("avocado_v2:miles", "98")}[speaker]
            try:
                subprocess.run(["/opt/hatch/bin/tts", "speak", "--language", "bn",
                                "--voice", muse[0], "--speed", muse[1],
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
        tempo = max(0.9, min(1.15, dur / slot))  # beshi speed = robotic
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
    # amix with many inputs: chunk to avoid filter limits on long videos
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
    work = work or tempfile.mkdtemp(prefix="rocky_anim_")
    os.makedirs(work, exist_ok=True)
    clips = synth_voice(work, lines)
    audio = build_audio(work, clips, dur)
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
    ap.add_argument("--story-index", type=int, default=None,
                    help="short story bank index (default: daily rotation)")
    ap.add_argument("--meta-dir", default=".",
                    help="title/notes/tags/thumbnail/meta.json ekhane")
    ap.add_argument("--dry-plan", action="store_true",
                    help="render na kore plan/meta check")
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
        # Weekly rotation; ROCKY_LONG_INDEX thakle sei story-i (test/debug).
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
        # Alex 2026-12-24 script rules gate: hook/main point/mill/
        # moja/payoff/moral/continuity/one-speaker na mille render na.
        import script_rules
        script_rules.check_or_raise(story)
        print("script rules ok")
    if a.mode in ("short", "long"):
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
