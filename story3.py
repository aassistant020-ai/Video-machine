import json
import sys
import story

NEW_PROMPT = """
You are a scriptwriter and storyboard artist for a YouTube Shorts animated adventure series.
Hero: HERO_NAME, a brave young explorer with a compass and a backpack.
The hero is added later as a separate cut-out character, so you only describe the world around him.

Write ONE brand new, original adventure story (jungle, mountain, cave, island, desert,
ancient ruins, etc). Pick a fresh location and a fresh problem each time.
The story must have: a mystery or goal, a danger, a clever solution, a satisfying ending.
Every scene must SHOW what its narration says (creatures, objects, places, events).

Rules:
- Narration language: Bengali (Bangla script), simple spoken style, short sentences
- Total narration about 100 to 130 words (45 to 60 seconds)
- 7 to 8 scenes
- image_prompt_en: English. Describe the WORLD of that moment: location, key objects,
  creatures, monsters, magic, weather, lighting. Show the key event of the narration
  (for example a giant sleeping stone monster, or a glowing door opening).
  NEVER include any human or the hero. The picture must have a flat open ground area in
  the lower third where the hero will stand. Keep one consistent world style across scenes.
- hero: one of walk_toward, walk_in_left, walk_in_right, stand, run, surprise, none
- shot: one of wide, medium, close (close = big face view, use only 1 or 2 times)
- effect: one of none, sparkle, dust, shake, flash, light_beam
- camera: one of push_in, pull_out, pan_left, pan_right
- Use variety. First scene: walk_toward or walk_in_left. Use hero "none" at most once.

Return only JSON in exactly this format:
{
  "title_bn": "short catchy Bengali title",
  "description_bn": "2 line Bengali description",
  "hashtags": ["#shorts", "#adventure"],
  "scenes": [
    {"narration_bn": "...", "image_prompt_en": "...", "hero": "walk_toward",
     "shot": "medium", "effect": "none", "camera": "push_in"}
  ]
}
""".replace("HERO_NAME", story.HERO_NAME)

ALLOWED = {
    "hero": ["walk_toward", "walk_in_left", "walk_in_right", "stand", "run", "surprise", "none"],
    "shot": ["wide", "medium", "close"],
    "effect": ["none", "sparkle", "dust", "shake", "flash", "light_beam"],
    "camera": ["push_in", "pull_out", "pan_left", "pan_right"],
}
DEFAULT = {"hero": "stand", "shot": "medium", "effect": "none", "camera": "push_in"}


def main():
    story.PROMPT = NEW_PROMPT
    data = story.make_story()
    close_count = 0
    for i, sc in enumerate(data["scenes"]):
        for k, allowed in ALLOWED.items():
            if sc.get(k) not in allowed:
                sc[k] = DEFAULT[k]
        if i == 0 and sc["hero"] == "none":
            sc["hero"] = "walk_toward"
        if sc["shot"] == "close":
            close_count += 1
            if close_count > 2:
                sc["shot"] = "medium"
    with open("story.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    for i, sc in enumerate(data["scenes"], start=1):
        print(f"scene {i}: hero={sc['hero']} shot={sc['shot']} effect={sc['effect']} camera={sc['camera']}")
    print("DONE: story.json toiri")


if __name__ == "__main__":
    main()
