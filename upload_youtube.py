"""Direct YouTube upload for Rocky Video-machine (replaces Zapier/Make).

Zapier shared YouTube quota-te 429 Too Many Requests diye run hold
hochilo (Zapier Support, 18 Dec 2026). Direct API upload-e sei shared
quota nei, 5MB Make limit-o nei — tai final.mp4 (bhalo quality) jay.

Secrets env theke: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Optional: YT_VIDEO_PATH (default final.mp4, na thakle short.mp4),
YT_PRIVACY (default public). Title/description title.txt/notes.txt theke.
Manual/test run-e upload skip: YT_UPLOAD=0.
"""
import os
import sys

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = ("https://www.googleapis.com/upload/youtube/v3/videos"
              "?uploadType=resumable&part=snippet,status")


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


def read_text(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip() or default
    except OSError:
        return default


def metadata():
    title = read_text("title.txt", "রকির অ্যাডভেঞ্চার #Shorts")[:100]
    desc = read_text("notes.txt", "Rocky Bangla cartoon adventure.\n\n#shorts")
    tags = [t.strip() for t in read_text("tags.txt", "").splitlines()
            if t.strip()]
    if not tags:
        tags = ["shorts", "rocky", "bangla cartoon", "cartoon golpo",
                "moral story bangla"]
    return title, desc, tags[:30]


def access_token(session, cid, secret, refresh):
    r = session.post(TOKEN_URL, data={
        "client_id": cid, "client_secret": secret,
        "refresh_token": refresh, "grant_type": "refresh_token"}, timeout=60)
    if r.status_code >= 400:
        code = ""
        try:
            code = r.json().get("error", "")
        except ValueError:
            pass
        fail(f"OAuth refresh fail ({r.status_code} {code}). "
             "YT secret check koro, token expire hole notun banao.")
    tok = r.json().get("access_token")
    if not tok:
        fail("Access token pawa jayni.")
    return tok


def upload(session, tok, path, title, desc, tags, privacy):
    size = os.path.getsize(path)
    body = {"snippet": {"title": title, "description": desc, "tags": tags,
                        "categoryId": "24"},
            "status": {"privacyStatus": privacy,
                       "selfDeclaredMadeForKids": False}}
    init = session.post(UPLOAD_URL, json=body, headers={
        "Authorization": f"Bearer {tok}",
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(size),
        "X-Upload-Content-Type": "video/mp4"}, timeout=60)
    if init.status_code >= 400:
        fail(f"Upload session fail ({init.status_code}): {init.text[:300]}")
    url = init.headers.get("Location")
    if not url:
        fail("Resumable upload URL pawa jayni.")
    with open(path, "rb") as fh:
        data = fh.read()
    put = session.put(url, data=data, headers={
        "Content-Type": "video/mp4", "Content-Length": str(size)},
        timeout=900)
    if put.status_code >= 400:
        fail(f"Upload fail ({put.status_code}): {put.text[:300]}")
    vid = put.json().get("id")
    if not vid:
        fail("Upload holo kintu video ID nei.")
    return vid


def set_thumbnail(session, tok, vid, path="thumbnail.jpg"):
    """Custom thumbnail try; fail hole video upload atkabe na (warn only).

    Scope youtube.upload diye na hole channel-e custom thumbnail permission
    ba boro scope lagte pare - tokhon thumbnail.jpg release/artifact-e thake.
    """
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        print("WARN: thumbnail.jpg nei, thumbnail skip")
        return False
    try:
        with open(path, "rb") as fh:
            data = fh.read()
        r = session.post(
            "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"
            f"?videoId={vid}",
            data=data,
            headers={"Authorization": f"Bearer {tok}",
                     "Content-Type": "image/jpeg",
                     "Content-Length": str(len(data))}, timeout=120)
        if r.status_code >= 400:
            print(f"WARN: thumbnail set fail ({r.status_code}): "
                  f"{r.text[:200]} (video upload hoyeche, thumbnail "
                  "release/artifact-e ache)")
            return False
        print("Thumbnail set hoyeche.")
        return True
    except Exception as e:
        print("WARN: thumbnail error:", str(e)[:150])
        return False


def main(session=None):
    if os.environ.get("YT_UPLOAD", "1") == "0":
        print("YT_UPLOAD=0, upload skip (manual/test run).")
        return
    cid = os.environ.get("YT_CLIENT_ID", "").strip()
    secret = os.environ.get("YT_CLIENT_SECRET", "").strip()
    refresh = os.environ.get("YT_REFRESH_TOKEN", "").strip()
    if not (cid and secret and refresh):
        fail("YT_CLIENT_ID/YT_CLIENT_SECRET/YT_REFRESH_TOKEN secret nei. "
             "Repo Settings > Secrets > Actions-e add koro.")
    path = os.environ.get("YT_VIDEO_PATH", "").strip()
    if not path:
        path = "final.mp4" if os.path.isfile("final.mp4") else "short.mp4"
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        fail(f"Video file nei/khali: {path}")
    privacy = os.environ.get("YT_PRIVACY", "public").strip().lower()
    if privacy not in ("public", "unlisted", "private"):
        fail("YT_PRIVACY: public/unlisted/private")
    title, desc, tags = metadata()
    session = session or requests.Session()
    print(f"YouTube upload: {title} ({path})")
    tok = access_token(session, cid, secret, refresh)
    vid = upload(session, tok, path, title, desc, tags, privacy)
    print(f"Uploaded: https://www.youtube.com/watch?v={vid}")
    set_thumbnail(session, tok, vid,
                  os.environ.get("YT_THUMBNAIL", "thumbnail.jpg"))
    print("Private dekhale API project unverified — audit lagte pare.")


if __name__ == "__main__":
    main()
