import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import script_rules as sr

GOOD = {
 "summary_bn": "বৃষ্টিতে ভিজে রকি দাদুর কাছে আশ্রয় পেল।",
 "moral_bn": "বিপদে মানুষের পাশে দাঁড়াও",
 "lines": [
  ("road", "narr", "ঝমঝম বৃষ্টি! রকি কাদা রাস্তায় হাঁটছে, কিন্তু যাবে কোথায়?"),
  ("road", "rocky", "উফ! পুরো ভিজে গেলাম। সামনে চায়ের দোকান!"),
  ("chai", "old", "এসো বাবা! এই বৃষ্টিতে কোথায় যাচ্ছ?"),
  ("chai", "rocky", "দাদু, রাস্তা ডুবে গেছে, তাই আপনার কাছে এলাম।"),
  ("chai", "old", "চিন্তা করো না, আগে গরম চা খাও।"),
  ("home", "narr", "তারপর দাদু রকিকে শুকনো কাপড় আর খাবার দিলেন।"),
  ("home", "rocky", "দাদু, আপনি গরিব হয়েও সব দিলেন কেন?"),
  ("home", "old", "বাবা, আসল সম্পদ মানুষের পাশে দাঁড়ানো।"),
  ("road2", "narr", "বৃষ্টি থামলে দাদু রকিকে ঘাট পর্যন্ত এগিয়ে দিলেন।"),
  ("road2", "rocky", "ধন্যবাদ দাদু! আমিও বিপদে মানুষের পাশে দাঁড়াব।"),
 ],
}

def test_good_script_passes():
    assert sr.validate_script(GOOD) == []

def test_narrator_quoted_dialogue_fails():
    bad = dict(GOOD, lines=[("road","narr",'রকি বলল, "ভয় পেয়ো না!"')] + GOOD["lines"][1:])
    assert any("ekjon" in p for p in sr.validate_script(bad))

def test_no_hook_fails():
    bad = dict(GOOD, lines=[("road","narr","রকি হাঁটছিল।"),
                            ("road","narr","সে গ্রামে গেল।")] + GOOD["lines"][2:])
    assert any("hook" in p for p in sr.validate_script(bad))

def test_narration_only_fails():
    bad = dict(GOOD, lines=[(s,"narr",t) for s,_sp,t in GOOD["lines"]])
    assert any("dialogue kom" in p for p in sr.validate_script(bad))

def test_rules_text_covers_alex_points():
    for word in ["HOOK","ONE MAIN POINT","CAUSE-EFFECT","FUN DIALOGUE",
                 "EMOTIONAL PAYOFF","NATURAL MORAL","CONTINUITY",
                 "ONE speaker"]:
        assert word in sr.SCRIPT_RULES
