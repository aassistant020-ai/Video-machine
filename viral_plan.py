# viral_plan.py — Rocky calendar/meta/analytics (Alex approved 2026-12-23)
"""Sudhu calendar + meta formula + analytics. Render/style/voice code
ekhane nei, chhoya-o hoy na. Rocky style jemon ache temon-i.
"""
import datetime

POSTING = {"shorts_ist": "09:07", "shorts_test_ist": ["07:07", "17:00"],
           "long_days_ist": ["Sunday 10:00", "Wednesday 10:00"],
           "note": "2 saptah data dekhe shorts time bodlano"}
PLAYLISTS = ["Rocky Shorts", "Rocky Long Golpo"]
HOOK_RULES = [
    "Prothom 2 second-e proshno ba bipod: 'Taka-ta kothay gelo?!'",
    "Mukh close-up, boro emotion",
    "Logo/title card na, prothom frame-i golpo",
    "Sesh line loop: moral + porer golpo-r ishara",
]
THUMBNAIL_RULES = ["3-4 word boro Bangla text", "Rocky mukh boro",
                   "bright background, sada/holud text kalo outline",
                   "thumbnail proshno, title uttor-er ishara"]
ANALYTICS_CHECKLIST = [
    ("Prothom 3s retention <60%", "Hook durbol", "Hook bodol, close-up age"),
    ("Avg view duration <70%", "Majhkhane boring", "Scene chhoto, proti 5s twist"),
    ("CTR <4% (long)", "Thumbnail/title durbol", "Mukh boro, text kom, proshno title"),
    ("Share beshi view kom", "Golpo bhalo packaging kharap", "Title/thumbnail A/B"),
    ("Comment-e Part 2 chawa", "Series kaj korche", "Oi topic-e aro episode"),
    ("Ek video 5x view", "Winning formula", "7 dine eki type 3 sequel"),
    ("Robibar review", "Top 3 / bottom 3 + karon", "Porer saptah-er bodol thik"),
]
SHORT_CALENDAR_30 = [
 "chagolchana","bhanga setu","ahoto pakhi","takar tholi","lanthan","brishti",
 "lobhi shiyal","jadur aam","hariye jawa kukur","nodi-r machh",
 "bura dadu-r choshma","moumachhi-r modhu","bhut-er bhoy (rohosyo)",
 "school-er tiffin bhag","gachh lagano","khora pukur","rail line-e bachcha",
 "mitthe kotha","bondhu-r bipod","chand dhora","sap-er bondhutto",
 "haatir snan","pakhi-r basa","chor dhora","brishti-te school",
 "dadu-r golpo","chhoto nouka","agun laglo","hariye jawa chabi",
 "Rocky-r jonmodin"]
LONG_CALENDAR_8 = [
 "nodir gaan","shukno pukur","bhanga nouka","pahar-er jadur ful",
 "gram-er mela rohosyo","bon-er hariye jawa haati","chand-er desh (shopno)",
 "bura bot gachh-er golpo"]

def short_topic_for_date(today=None):
    today = today or datetime.date.today()
    i = today.toordinal() % 30
    return {"day": i + 1, "topic": SHORT_CALENDAR_30[i]}

def long_topic_for_week(today=None):
    today = today or datetime.date.today()
    monday = today - datetime.timedelta(days=today.weekday())
    i = (monday.toordinal() // 7) % len(LONG_CALENDAR_8)
    return {"week_index": i + 1, "topic": LONG_CALENDAR_8[i]}

def viral_title(title_bn, emoji="🐐", kind="short"):
    if kind == "short":
        t = f"{title_bn} {emoji} | Rocky Bangla Cartoon #Shorts"
    else:
        t = f"{title_bn} {emoji} | Rocky Bangla Cartoon Golpo"
    return t[:100]

def pinned_comment(topic=""):
    return "Tumi hole ki korte? 👇 Comment-e bolo!"

def playlist_line():
    return "Playlist: " + " | ".join(PLAYLISTS)
