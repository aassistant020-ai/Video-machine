"""Pure validation helpers (no network, no secrets) for story/voice data."""
import json, re

ALLOWED = {
    "type": ["world", "action", "hero"],
    "hero": ["walk_toward", "walk_in_left", "walk_in_right", "stand", "run", "surprise", "none"],
    "shot": ["wide", "medium", "close"],
    "effect": ["none", "sparkle", "dust", "shake", "flash", "light_beam"],
    "camera": ["push_in", "pull_out", "pan_left", "pan_right"],
}
DEFAULT = {"type": "world", "hero": "none", "shot": "wide", "effect": "none", "camera": "push_in"}

def clean_json(text):
    """Extract JSON object from model text, tolerating code fences / prose."""
    if not isinstance(text, str):
        raise ValueError("model response is not text")
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.I)
    t = re.sub(r"\s*```$", "", t)
    start, end = t.find("{"), t.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in model response")
    return t[start:end+1]

def parse_story_json(text):
    data = json.loads(clean_json(text))
    return validate_story(data)

def validate_narrations(scenes):
    if not isinstance(scenes, list) or not (3 <= len(scenes) <= 12):
        raise ValueError("story must have 3-12 scenes")
    out=[]
    for i, sc in enumerate(scenes, 1):
        if not isinstance(sc, dict):
            raise ValueError(f"scene {i} is not an object")
        text = str(sc.get("narration_bn") or "").strip()
        if len(text) < 5:
            raise ValueError(f"scene {i} narration too short")
        if len(text) > 500:
            raise ValueError(f"scene {i} narration too long")
        out.append(text)
    return out

def validate_story(data):
    if not isinstance(data, dict):
        raise ValueError("story is not an object")
    data = dict(data)
    data["title_bn"] = str(data.get("title_bn") or "Rocky Adventure").strip()[:120]
    data["description_bn"] = str(data.get("description_bn") or "").strip()[:500]
    tags = data.get("hashtags") or ["#shorts", "#adventure"]
    data["hashtags"] = [str(t)[:50] for t in tags if str(t).strip()][:10]
    scenes = data.get("scenes")
    validate_narrations(scenes)
    scenes = [dict(s) for s in scenes]
    hero_count = world_count = close_count = 0
    for sc in scenes:
        sc["narration_bn"] = str(sc["narration_bn"]).strip()
        sc["image_prompt_en"] = str(sc.get("image_prompt_en") or "adventure scene").strip()[:1000]
        for k, allowed in ALLOWED.items():
            if sc.get(k) not in allowed:
                sc[k] = DEFAULT[k]
        # 3D-cartoon pipeline: Rocky visible in most scenes; world max 2
        if sc["type"] == "world":
            world_count += 1
            if world_count > 2: sc["type"] = "hero"
        if sc["type"] == "hero":
            if sc["hero"] == "none": sc["hero"] = "stand"
            hero_count += 1
        else:
            sc["hero"] = "none"
        if sc["shot"] == "close":
            close_count += 1
            if close_count > 1: sc["shot"] = "medium"
    if scenes[0]["type"] != "hero":  # opening scene-e Rocky thakbei
        scenes[0].update(type="hero", hero="walk_toward", shot="medium")
    data["scenes"] = scenes
    return data
