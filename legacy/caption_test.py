import json
from PIL import Image
import captions

font = captions.load_font(68)
with open("story.json", encoding="utf-8") as f:
    scenes = json.load(f)["scenes"]

texts = []
for s in scenes[:3]:
    texts += captions.split_chunks(s["narration_bn"])[:2]
texts = texts[:5]

sheet = Image.new("RGB", (1080, 260 * len(texts)), (40, 40, 40))
for i, t in enumerate(texts):
    p = f"cap_{i}.png"
    captions.make_caption_png(t, p, font)
    im = Image.open(p)
    sheet.paste(im, (0, i * 260 + 30), im)
sheet.save("caption_test.png")
print("OK: caption_test.png toiri hoyeche")
for t in texts:
    print(t)
