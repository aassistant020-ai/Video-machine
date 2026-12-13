import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

REPO = os.environ.get("GITHUB_REPOSITORY", "aassistant020-ai/Video-machine")
TAG = os.environ.get("RELEASE_TAG", "").strip()
FEED = "feed.xml"
MAX_ITEMS = 10

if not TAG:
    print("ERROR: RELEASE_TAG nei")
    sys.exit(1)

with open("title.txt", encoding="utf-8") as f:
    title = f.read().strip()
with open("notes.txt", encoding="utf-8") as f:
    notes = f.read().strip()
size = os.path.getsize("short.mp4") if os.path.exists("short.mp4") else 0
ist = timezone(timedelta(hours=5, minutes=30))

new_item = {
    "title": title,
    "link": f"https://github.com/{REPO}/releases/download/{TAG}/short.mp4",
    "guid": TAG,
    "pub": format_datetime(datetime.now(ist)),
    "desc": notes,
    "size": str(size),
}

items = [new_item]
if os.path.exists(FEED):
    try:
        old = ET.parse(FEED).getroot().find("channel")
        for it in old.findall("item"):
            guid = (it.findtext("guid") or "").strip()
            if guid and guid != TAG:
                enc = it.find("enclosure")
                items.append({
                    "title": it.findtext("title") or "",
                    "link": it.findtext("link") or "",
                    "guid": guid,
                    "pub": it.findtext("pubDate") or "",
                    "desc": it.findtext("description") or "",
                    "size": enc.get("length", "0") if enc is not None else "0",
                })
    except Exception as e:
        print("WARN: purono feed porte parlam na, notun kore shuru korchi:", e)
items = items[:MAX_ITEMS]

rss = ET.Element("rss", {"version": "2.0"})
ch = ET.SubElement(rss, "channel")
ET.SubElement(ch, "title").text = "Rocky Adventure Shorts"
ET.SubElement(ch, "link").text = f"https://github.com/{REPO}"
ET.SubElement(ch, "description").text = "Daily AI animated adventure Shorts"
for it in items:
    e = ET.SubElement(ch, "item")
    ET.SubElement(e, "title").text = it["title"]
    ET.SubElement(e, "link").text = it["link"]
    ET.SubElement(e, "guid", {"isPermaLink": "false"}).text = it["guid"]
    ET.SubElement(e, "pubDate").text = it["pub"]
    ET.SubElement(e, "description").text = it["desc"]
    ET.SubElement(e, "enclosure", {"url": it["link"], "length": it["size"], "type": "video/mp4"})
ET.indent(rss)
ET.ElementTree(rss).write(FEED, encoding="utf-8", xml_declaration=True)
print(f"OK: {FEED} toiri/update hoyeche, {len(items)} ta item, notun: {TAG}")
