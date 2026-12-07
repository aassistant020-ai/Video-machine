import json


def clean(s):
    return str(s).replace("<", "").replace(">", "").strip()


with open("story.json", encoding="utf-8") as f:
    data = json.load(f)

title = clean(data.get("title_bn") or "রকির অ্যাডভেঞ্চার")
if len(title) > 85:
    title = title[:85].rstrip()
title = f"{title} #Shorts"

tags = [clean(t) for t in data.get("hashtags", []) if isinstance(t, str) and t.strip().startswith("#")]
if "#shorts" not in [t.lower() for t in tags]:
    tags.append("#shorts")
desc = clean(data.get("description_bn") or "")
notes = f"{desc}\n\n{' '.join(tags[:8])}\n\nAI-generated animated adventure story."

with open("title.txt", "w", encoding="utf-8") as f:
    f.write(title)
with open("notes.txt", "w", encoding="utf-8") as f:
    f.write(notes)
print("TITLE:", title)
print("NOTES:", notes)
