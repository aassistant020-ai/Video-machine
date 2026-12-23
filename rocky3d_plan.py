"""Rocky 3D plan: story.json scenes -> 3D set/action/duration mapping.

Pure Python (no bpy) so it can be unit-tested anywhere.
Photo-animation path (backgrounds/placement/animate) is legacy fallback;
default pipeline is true 3D: story3 -> voice -> render_rocky3d -> captions.
"""
import json
import os

FPS = 20
TARGET_SECONDS = 59.0  # Alex: video ~60s (58-60)

def target_total(audio_duration):
    """Total video seconds: hold scenes to 59s, never cut voice."""
    return max(TARGET_SECONDS, float(audio_duration) + 0.6)

SET_KEYWORDS = [
    ("volcano", ["volcano", "lava", "volcanic"]),
    ("space", ["space station", "orbit", "planet", "astronaut", "rocket"]),
    ("cave", ["cave", "crystal", "underground", "tunnel"]),
    ("desert", ["desert", "sand", "dune", "fort", "rajasthan"]),
    ("mountain", ["mountain", "snow", "himalaya", "ice", "arctic", "cliff", "monastery"]),
    ("river", ["river", "lake", "ocean", "sea", "water", "flood", "reef", "whale", "market boat", "floating river"]),
    ("city", ["city", "town", "clock tower", "factory", "station", "carnival", "library"]),
    ("village", ["village", "house", "rice-field", "tea-garden", "rooftop", "scarecrow"]),
    ("night", ["night", "moon", "fireflies", "swamp", "mushroom", "lighthouse", "storm"]),
    ("forest", ["forest", "jungle", "tree", "bamboo", "mangrove", "dinosaur", "garden", "island", "valley", "canyon", "plateau", "sky island"]),
]

# sky, ground, accent (linear-ish RGB tuples for Blender materials)
SET_COLORS = {
    "forest":   ((0.45, 0.80, 1.00), (0.25, 0.65, 0.30), (1.00, 0.55, 0.20)),
    "village":  ((0.55, 0.85, 1.00), (0.55, 0.75, 0.35), (0.95, 0.45, 0.25)),
    "city":     ((0.60, 0.75, 0.95), (0.45, 0.48, 0.55), (1.00, 0.80, 0.25)),
    "river":    ((0.50, 0.85, 1.00), (0.20, 0.60, 0.85), (1.00, 0.90, 0.40)),
    "mountain": ((0.70, 0.85, 1.00), (0.92, 0.95, 1.00), (0.30, 0.60, 0.95)),
    "desert":   ((1.00, 0.80, 0.50), (0.95, 0.75, 0.40), (0.85, 0.35, 0.20)),
    "cave":     ((0.16, 0.14, 0.32), (0.30, 0.26, 0.42), (0.45, 0.95, 1.00)),
    "night":    ((0.10, 0.14, 0.38), (0.16, 0.35, 0.30), (1.00, 0.85, 0.35)),
    "space":    ((0.05, 0.06, 0.20), (0.35, 0.38, 0.50), (0.60, 0.90, 1.00)),
    "volcano":  ((0.45, 0.20, 0.25), (0.25, 0.18, 0.18), (1.00, 0.45, 0.10)),
}


def detect_set(scene):
    text = (scene.get("image_prompt_en", "") + " " + scene.get("narration_bn", "")).lower()
    for name, words in SET_KEYWORDS:
        if any(w in text for w in words):
            return name
    return "forest"


def detect_action(scene, index, total):
    hero = scene.get("hero", "none")
    if hero in ("walk_toward", "walk_in_left", "walk_in_right", "run", "surprise", "stand"):
        return hero
    if scene.get("type") == "action":
        return "jump" if index % 2 else "reach"
    if scene.get("effect") in ("shake", "flash"):
        return "surprise"
    if index == total - 1:
        return "celebrate"
    return "walk" if index % 2 else "stand"


def build_plan(story, total_duration):
    scenes = story["scenes"]
    weights = [max(len(s.get("narration_bn", "")), 1) for s in scenes]
    if os.path.exists("audio/timing.json"):
        try:
            w = json.load(open("audio/timing.json", encoding="utf-8")).get("weights")
            if w and len(w) == len(scenes):
                weights = w
        except Exception:
            pass
    total = max(float(total_duration), 10.0)
    wsum = float(sum(weights))
    plan, t = [], 0.0
    for i, sc in enumerate(scenes):
        dur = total * weights[i] / wsum
        plan.append({
            "index": i, "start": round(t, 3), "duration": round(dur, 3),
            "end": round(t + dur, 3), "set": detect_set(sc),
            "action": detect_action(sc, i, len(scenes)),
            "camera": sc.get("camera", "push_in"),
            "effect": sc.get("effect", "none"),
            "narration_bn": sc.get("narration_bn", ""),
        })
        t += dur
    return {"title_bn": story.get("title_bn", "Rocky"), "total_duration": round(total, 3),
            "fps": FPS, "frames": int(round(total * FPS)), "scenes": plan}
