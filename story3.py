import json
import sys
import story

HERO = "Rocky"

NEW_PROMPT = """
You are a scriptwriter and storyboard artist for a YouTube Shorts animated adventure series.
Hero: HERO_NAME, a brave young explorer with a compass and a backpack.
Write his name in Bengali script as রকি. He wears an olive green utility jacket and a black t-shirt.

Write ONE brand new, original adventure story (jungle, mountain, cave, island, desert,
ancient ruins, etc). Pick a fresh location and a fresh problem each time.
The story must have: a mystery or goal, a danger, a clever solution, a satisfying ending.
Every scene must SHOW what its narration says.

Rules:
- Narration language: Bengali (Bangla script), simple spoken style, short sentences
- Total narration about 100 to 130 words (45 to 60 seconds)
- 7 to 9 scenes
- type: every scene has exactly one type:
  "world"  = nothing human. A place, creature, monster, magic, weather or event is the star.
  "action" = shows what HERO_NAME DOES with his hands or body: taking a key out of his pocket,
             turning a key in a lock, pushing a heavy gate, lighting a torch, climbing, stepping
             through a glowing doorway. Use it for EVERY moment where he handles an object or
             enters or leaves a place. It is shown as a close-up of his hands and sleeve, or
             as a view of his back. His face is never visible.
  "hero"   = a standing cut-out of HERO_NAME is pasted on the picture. Use it ONLY for the
             moment he arrives, stands and looks around, gets surprised, or runs. Maximum 2
             scenes of this type, and never for a moment where he handles an object.
- hero: for type "hero" choose one of walk_toward, walk_in_left, walk_in_right, stand, run,
  surprise. For type "world" and "action" always "none".
- image_prompt_en: English description of the picture of that scene.
  type world: empty uninhabited scene, no human at all, a dramatic close or low-angle view
  where the star (monster, door, treasure, magic, place) fills most of the picture.
  type action: a cinematic close-up of the action, for example "close-up of a hand with an
  olive green jacket sleeve and black wristwatch pulling a glowing golden key out of a jacket
  pocket" or "view from behind of an explorer with a dark backpack stepping into a glowing
  doorway". Only one person, never show a face.
  type hero: show the place with a clear flat open walkable ground in the lower third,
  keep the center-bottom ground empty, no human, main subject to one side or in the distance.
  Keep one consistent world style across scenes.
- shot: wide, medium or close (only for type hero; close = big face view, max 1 time)
- effect: one of none, sparkle, dust, shake, flash, light_beam
  (use shake for heavy gates or monsters, flash or sparkle for magic, light_beam for glowing light)
- camera: one of push_in, pull_out, pan_left, pan_right

Return only JSON in exactly this format:
{
  "title_bn": "short catchy Bengali title",
  "description_bn": "2 line Bengali description",
  "hashtags": ["#shorts", "#adventure"],
  "scenes": [
    {"narration_bn": "...", "type": "world", "image_prompt_en": "...", "hero": "none",
     "shot": "wide", "effect": "none", "camera": "push_in"}
  ]
}
""".replace("HERO_NAME", HERO)

ALLOWED = {
    "type": ["world", "action", "hero"],
    "hero": ["walk_toward", "walk_in_left", "walk_in_right", "stand", "run", "surprise", "none"],
    "shot": ["wide", "medium", "close"],
    "effect": ["none", "sparkle", "dust", "shake", "flash", "light_beam"],
    "camera": ["push_in", "pull_out", "pan_left", "pan_right"],
}
DEFAULT = {"type": "world", "hero": "none", "shot": "wide", "effect": "none", "camera": "push_in"}


def validate(data):
    scenes = data["scenes"]
    hero_count, close_count = 0, 0
    for sc in scenes:
        for k, allowed in ALLOWED.items():
            if sc.get(k) not in allowed:
                sc[k] = DEFAULT[k]
        if sc["type"] == "hero":
            if sc["hero"] == "none":
                sc["hero"] = "stand"
            hero_count += 1
            if hero_count > 2:
                sc["type"], sc["hero"] = "world", "none"
        else:
            sc["hero"] = "none"
        if sc["type"] != "hero":
            sc["shot"] = "wide"
        elif sc["shot"] == "close":
            close_count += 1
            if close_count > 1:
                sc["shot"] = "medium"
    if hero_count == 0:  # hero ekbar-o na dekha gele prothom scene e dekhai
        scenes[0]["type"], scenes[0]["hero"], scenes[0]["shot"] = "hero", "walk_toward", "medium"
    return data


def main():
    story.PROMPT = NEW_PROMPT
    data = validate(story.make_story())
    with open("story.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    for i, sc in enumerate(data["scenes"], start=1):
        print(f"scene {i}: type={sc['type']} hero={sc['hero']} shot={sc['shot']} effect={sc['effect']} camera={sc['camera']}")
    print("DONE: story.json toiri")


if __name__ == "__main__":
    main()
