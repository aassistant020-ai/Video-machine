"""Rocky script rules (Alex, 2026-12-24).

Alex-er kotha: script bhalo kore likhte hobe - shuru theke sesh
porjonto moja thakbe, ekta mill/continuity thakbe, ekta main point
theke shuru hobe.

Tai prottek Rocky script (short + long, bank hok ba AI-generated):
1. Strong hook prothom 2 second-e (prothom 1-2 line-ei proshno,
   bhoy, obak ba moja - dorshok jeno theme jay).
2. Ekta-i main conflict/problem - golpo ek point theke shuru,
   sei problem ghirei egobe, majhkhane notun alada golpo na.
3. Cause-effect scene chain: prottek scene ager scene-er fol,
   "tarpor hothat onno kichu" na. Connector diye mill bojha jabe
   (tai / karon / kintu / tarpor / tokhon / fole).
4. Moja dialogue: beshir bhag line character-der mukhe, choto,
   pranobonto, majhe majhe hashi/obak reaction. Sudhu narration-e
   golpo bola na.
5. Emotional payoff: sesh-e mon chhuye jawa muhurto (dhonnobad,
   khoma, bhalobasha, sahos) - problem-er somadhan thekei asbe.
6. Moral natural: sesh line-e golper bhetor thekei moral berobe,
   alada lecture na.
7. Continuity: jaiga/character hothat bodle jabe na; bodol hole
   narration-e karon thakbe. Ek scene-e ekjon-i kotha bolbe,
   sudhu speaker-er mukh norbe, listener mukh bondho rekhe
   reaction debe. Narrator line-e quoted dialogue thakbe na.
"""

SCRIPT_RULES = """SCRIPT RULES (must follow, no exception):
- HOOK: first line itself must grab attention in 2 seconds - a question,
  danger, surprise or funny moment. No slow introduction.
- ONE MAIN POINT: the whole story starts from ONE clear problem/conflict
  and every scene serves that same problem. No side story, no new
  unrelated problem in the middle.
- CAUSE-EFFECT CHAIN: each scene happens BECAUSE of the previous scene.
  Use connectors (tai/karon/kintu/tarpor/tokhon/fole) so the mill
  (continuity) is clear from start to end.
- FUN DIALOGUE: most lines are spoken by characters, short and lively,
  with humour, surprise and reactions. Narration only bridges scenes.
- EMOTIONAL PAYOFF: the ending pays off the opening problem with a
  heartfelt moment (thanks, forgiveness, love, courage).
- NATURAL MORAL: the moral grows out of the story's last moment,
  said simply by a character or narrator - never a lecture.
- CONTINUITY: place and characters never change without a reason told
  in narration. ONE speaker per scene/line: only the speaker talks
  (only their mouth moves), listeners react with mouths closed.
  Narrator lines never contain quoted dialogue."""

SPEAKERS = {"narr", "rocky", "old"}
CONNECTORS = ["তাই", "কারণ", "কিন্তু", "তারপর", "তখন", "ফলে", "হঠাৎ",
              "এদিকে", "জন্য", "এরপর", "শেষে", "অবশেষে"]
HOOK_MARKS = ["!", "?", "হঠাৎ", "আরে", "ওরে", "বাঁচাও", "কী", "কেন"]
FUN_MARKS = ["!", "হা হা", "আরে", "ওরে", "উফ", "বাহ", "হে হে"]
PAYOFF_WORDS = ["ধন্যবাদ", "ভালোবাসা", "ক্ষমা", "সাহস", "প্রতিজ্ঞা",
                "শিখল", "বুঝল", "খুশি", "হাসি", "হাসে", "আনন্দ", "পাশে"]


def validate_script(story):
    """Return list of problems (empty = script Alex-er rule meneche).

    story: dict with lines=[(scene, speaker, text[, visual_entities]), ...] and
    optional moral_bn / summary_bn.
    """
    problems = []
    lines = story.get("lines") or []
    if len(lines) < 5:
        return ["script khub choto: kompokkhe 5 line lagbe"]

    # 1. Ek scene-e ek speaker, narrator-e quoted dialogue na
    for i, _line in enumerate(lines, 1):
        _scene, speaker, text = _line[:3]
        if speaker not in SPEAKERS:
            problems.append(f"line {i}: ajana speaker '{speaker}'")
        if speaker == "narr" and any(q in text for q in ('"', "“", "”")):
            problems.append(
                f"line {i}: narrator line-e quoted dialogue ache - "
                "ek scene-e ekjon-i kotha bolbe")
        if ("বলল," in text or "বললেন," in text) and speaker != "narr":
            problems.append(f"line {i}: dialogue-er bhetore onno "
                            "speaker-er kotha dhukeche")

    # 2. Strong hook prothom 2 line-e
    head = " ".join(l[2] for l in lines[:2])
    if not any(m in head for m in HOOK_MARKS):
        problems.append("hook nei: prothom 2 line-e proshno/bhoy/obak/"
                        "moja kichu nei")

    # 3. Ek main point: summary/moral thakbe, problem agei asbe
    if not (story.get("summary_bn") or story.get("moral_bn")):
        problems.append("main point clear na: summary_bn/moral_bn nei")

    # 4. Cause-effect chain: connector choriye thakbe
    joined = [l[2] for l in lines]
    hits = sum(1 for t in joined if any(c in t for c in CONNECTORS))
    if hits < max(2, len(lines) // 6):
        problems.append("cause-effect mill kom: connector (tai/karon/"
                        "kintu/tarpor) diye scene jora nei")

    # 5. Moja dialogue: beshir bhag line character-er mukhe
    dialogue = [l[2] for l in lines if l[1] != "narr"]
    if len(dialogue) < len(lines) * 0.4:
        problems.append("dialogue kom: golpo sudhu narration-e bola "
                        "hochhe, character-der moja kotha lagbe")
    if not any(m in t for t in dialogue for m in FUN_MARKS):
        problems.append("moja nei: dialogue-e hashi/obak reaction nei")

    # 6. Emotional payoff + natural moral sesh-e
    tail = " ".join(joined[-3:])
    if not any(w in tail for w in PAYOFF_WORDS):
        problems.append("emotional payoff nei: sesh-e mon chhuye jawa "
                        "muhurto (dhonnobad/khoma/sahos) nei")
    moral = story.get("moral_bn", "")
    if moral:
        words = [w for w in moral.split() if len(w) > 2]
        if words and not any(w in tail for w in words):
            problems.append("moral golper sesh-er sathe mile na: moral "
                            "sesh muhurto thekei berote hobe")

    # 7. Continuity: jaiga ghono ghono lafabe na
    scenes = [l[0] for l in lines]
    changes = sum(1 for a, b in zip(scenes, scenes[1:]) if a != b)
    if changes > len(lines) // 2 + 2:
        problems.append("continuity bhangche: jaiga khub ghono ghono "
                        "bodle jachhe, mill thakche na")
    return problems


def check_or_raise(story):
    """Render/upload-er age gate: rule na mille theme jao, bhul
    script-er video upload hobe na."""
    problems = validate_script(story)
    if problems:
        raise ValueError("Rocky script rule fail:\n- " +
                         "\n- ".join(problems))
    return True
