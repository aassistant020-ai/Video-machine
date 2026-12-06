import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
from rembg import remove, new_session

SRC = "1795614227747.png"
OUT = "hero.png"
HEIGHT = 1600  # video er jonno jothesto


def main():
    im = Image.open(SRC).convert("RGB")
    print("INFO: source size", im.size)
    try:
        sess = new_session("isnet-general-use")
    except Exception as e:
        print("WARN: isnet model paoa gelo na, u2net e jachchi:", str(e)[:150])
        sess = new_session("u2net")
    cut = remove(im, session=sess)

    # sob theke boro tukro-i rakhi (kone r Gemini sparkle chinho muche jay)
    a = np.array(cut)[:, :, 3]
    labels, n = ndimage.label(a > 20)
    if n == 0:
        print("ERROR: kono manush paoa jayni")
        sys.exit(1)
    sizes = ndimage.sum(np.ones_like(a), labels, range(1, n + 1))
    keep = labels == (1 + int(np.argmax(sizes)))
    keep = ndimage.binary_dilation(keep, iterations=3)
    arr = np.array(cut)
    mask = Image.fromarray((keep * 255).astype("uint8"))
    alpha = Image.fromarray(arr[:, :, 3]).filter(ImageFilter.MinFilter(1))
    alpha = Image.fromarray((np.minimum(np.array(alpha), np.array(mask))).astype("uint8"))
    cut.putalpha(alpha)

    cut = cut.crop(cut.getbbox())
    w = int(cut.width * HEIGHT / cut.height)
    cut = cut.resize((w, HEIGHT), Image.LANCZOS)
    cut.save(OUT, optimize=True)
    print(f"OK: {OUT} toiri ({cut.width}x{cut.height})")


if __name__ == "__main__":
    main()
