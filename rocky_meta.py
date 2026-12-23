"""Thumbnail + title/description/tags for every Rocky video (Alex 2026-12-23).

Prottek video-te: boro text thumbnail (3-4 word), hook title, description
(summary + chapter timestamps long-e + hashtags + subscribe line), tags.
Files: title.txt, notes.txt, tags.txt, thumbnail.jpg, meta.json
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf"
BASE_TAGS = ["rocky", "bangla cartoon", "bengali cartoon story",
             "cartoon golpo", "moral story bangla", "kids story",
             "animated story", "rocky bangla cartoon"]
BASE_HASHTAGS = ["#Rocky", "#BanglaCartoon", "#CartoonGolpo"]  # viral: 3 hashtag


def _font(sz):
    return ImageFont.truetype(FONT, sz)


def fmt_ts(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def build_meta(story, kind="short", chapters=None):
    """chapters: [(seconds, chapter_name)] for long videos."""
    emoji = story.get("emoji", "🌿")
    title_core = story["title_bn"].strip()
    from viral_plan import viral_title
    title = viral_title(title_core, emoji, kind)
    hashtags = (["#Shorts"] + BASE_HASHTAGS) if kind == "short" else BASE_HASHTAGS
    if len(title) > 100:
        title = title[:100].rstrip()

    lines = [story["summary_bn"].strip(), ""]
    lines.append(f"🌿 শিক্ষা: {story['moral_bn']}")
    if kind == "long" and chapters:
        lines += ["", "⏰ অধ্যায়:"]
        titles = story.get("chapter_titles", {})
        for at, name in chapters:
            lines.append(f"{fmt_ts(at)} {titles.get(name, name)}")
    lines += ["",
              "প্রতিদিন নতুন Rocky Bangla cartoon golpo পেতে "
              "Rocky Bangla Cartoon চ্যানেলটি Subscribe করে পাশে থাকো! ❤️",
              "",
              "Playlist: Rocky Shorts | Rocky Long Golpo",
              "",
              " ".join(hashtags),
              "",
              "AI-generated animated cartoon story."]
    description = "\n".join(lines)
    tags = list(BASE_TAGS)
    if kind == "short":
        tags = ["shorts"] + tags
    from viral_plan import pinned_comment as _pinned
    return {"title": title, "description": description, "tags": tags,
            "pinned_comment": _pinned(),
            "hashtags": hashtags, "thumb_text": story["thumb_text"],
            "kind": kind, "story_id": story.get("id", "")}


def make_thumbnail(story, path="thumbnail.jpg", size=(1280, 720)):
    """Bright thumbnail: big Rocky face right, 3-4 word bold text left."""
    W, H = size
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im, "RGBA")
    # bright sky gradient + sun + hills
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)],
               fill=(int(70 + 90 * t), int(170 + 40 * t), int(235 - 60 * t)))
    d.ellipse([W//2 - 60, 30, W//2 + 90, 180], fill=(255, 222, 92))
    d.polygon([(0, H), (0, 500), (340, 420), (700, 520), (1040, 440),
               (W, 520), (W, H)], fill=(74, 160, 78))
    d.polygon([(0, H), (0, 600), (420, 540), (860, 620), (W, 570), (W, H)],
              fill=(52, 132, 60))
    # big Rocky (reuse animated character, large scale, right side)
    try:
        import make_rocky_animated as anim
        anim.rocky(d, W - 270, H - 6, 2.0, 1.3, "wave", -1)
    except Exception as e:  # thumbnail jeno kokhono video na atkay
        print("WARN thumbnail rocky draw:", str(e)[:120])
    # bold thumb text, wrapped, white with dark stroke + yellow highlight
    text = story["thumb_text"].strip()
    words, rows, cur = text.split(), [], ""
    for w in words:
        if len((cur + " " + w).strip()) <= 12 or not cur:
            cur = (cur + " " + w).strip()
        else:
            rows.append(cur)
            cur = w
    if cur:
        rows.append(cur)
    size_f = 118 if len(rows) <= 2 else 96
    f = _font(size_f)
    y = 120
    for row in rows[:3]:
        d.text((56, y), row, font=f, fill=(255, 255, 255),
               stroke_width=10, stroke_fill=(24, 40, 90))
        y += int(size_f * 1.22)
    # channel pill
    pill = "ROCKY"
    try:
        pf = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
    except OSError:
        pf = _font(54)
    tw = d.textlength(pill, font=pf)
    d.rounded_rectangle([52, H - 118, 52 + tw + 56, H - 36], 40,
                        fill=(214, 48, 49))
    d.text((80, H - 108), pill, font=pf, fill=(255, 255, 255))
    im.save(path, "JPEG", quality=92)
    return path


def write_meta_files(story, kind="short", chapters=None, out_dir="."):
    meta = build_meta(story, kind, chapters)
    thumb = os.path.join(out_dir, "thumbnail.jpg")
    try:
        make_thumbnail(story, thumb)
        meta["thumbnail"] = "thumbnail.jpg"
    except Exception as e:
        print("WARN thumbnail fail:", str(e)[:150])
        meta["thumbnail"] = ""
    files = {"title.txt": meta["title"], "notes.txt": meta["description"],
             "tags.txt": "\n".join(meta["tags"]),
             "pinned_comment.txt": meta.get("pinned_comment", "")}
    for name, content in files.items():
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
            f.write(content)
    with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("TITLE:", meta["title"])
    print("THUMBNAIL:", meta["thumbnail"])
    return meta
