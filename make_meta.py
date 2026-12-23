"""Title/description/tags/thumbnail banau.

Animated pipeline meta.json likhe dey (rocky_meta); thakle setai use kore
file-gulo abar likhe dey. Na thakle legacy story.json theke banay +
thumbnail try kore (fail hole video atkabe na).
"""
import json
import os


def clean(s):
    return str(s).replace("<", "").replace(">", "").strip()


def from_meta_json():
    if not os.path.exists("meta.json"):
        return False
    with open("meta.json", encoding="utf-8") as f:
        meta = json.load(f)
    with open("title.txt", "w", encoding="utf-8") as f:
        f.write(meta["title"][:100])
    with open("notes.txt", "w", encoding="utf-8") as f:
        f.write(meta["description"])
    with open("tags.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(meta.get("tags", [])))
    if not os.path.exists("thumbnail.jpg"):
        print("WARN: thumbnail.jpg nei, upload-e thumbnail jabe na")
    print("TITLE:", meta["title"])
    return True


def legacy():
    with open("story.json", encoding="utf-8") as f:
        data = json.load(f)
    title = clean(data.get("title_bn") or "রকির অ্যাডভেঞ্চার")
    if len(title) > 85:
        title = title[:85].rstrip()
    title = f"🌿 {title} | Rocky #Shorts"
    tags = [clean(t) for t in data.get("hashtags", [])
            if isinstance(t, str) and t.strip().startswith("#")]
    if "#shorts" not in [t.lower() for t in tags]:
        tags.append("#shorts")
    desc = clean(data.get("description_bn") or "")
    notes = (f"{desc}\n\nপ্রতিদিন নতুন Rocky Bangla cartoon golpo পেতে "
             f"Subscribe করে পাশে থাকো! ❤️\n\n{' '.join(tags[:8])} "
             f"#Rocky #BanglaCartoon\n\nAI-generated animated adventure story.")
    with open("title.txt", "w", encoding="utf-8") as f:
        f.write(title)
    with open("notes.txt", "w", encoding="utf-8") as f:
        f.write(notes)
    with open("tags.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(["shorts", "rocky", "bangla cartoon",
                           "bengali cartoon story", "moral story bangla"]))
    try:
        import rocky_meta
        rocky_meta.make_thumbnail(
            {"thumb_text": clean(data.get("title_bn") or "রকির অভিযান")},
            "thumbnail.jpg")
        print("THUMBNAIL: thumbnail.jpg")
    except Exception as e:
        print("WARN thumbnail fail:", str(e)[:150])
    print("TITLE:", title)


if __name__ == "__main__":
    if not from_meta_json():
        legacy()
