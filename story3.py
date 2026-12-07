import json
import sys
import story

NEW_PROMPT = """
You are a scriptwriter and storyboard artist for a YouTube Shorts animated adventure series.
Hero: HERO_NAME, a brave young explorer with a compass and a backpack.
The hero is added later as a separate cut-out character, only in scenes where you say so.

Write ONE brand new, original adventure story (jungle, mountain, cave, island, desert,
ancient ruins, etc). Pick a fresh location and a fresh problem each time.
The story must have: a mystery or goal, a danger, a clever solution, a satisfying ending.
Every scene must SHOW what its narration says (creatures, objects, places, events).

Rules:
- Narration language: Bengali (Bangla script), simple spoken style, short sentences
- Total narration about 100 to 130 words (45 to 60 seconds)
- 7 to 8 scenes
- hero: decide for EACH scene whether the hero is visible.
  Use hero "none" when the narration is about a place, a creature, magic, weather or an event
  and does not say what the hero himself does. Hero must appear in only 3 or 4 scenes
  (never more than 5), only where the narration clearly talks about him.
  When he appears choose one of: walk_toward, walk_in_left, walk_in_right, stand, run, surprise.
- image_prompt_en: English description of the background picture of that scene.
  NEVER include any human, face or the hero in it. Write: empty uninhabited scene.
  If hero is "none": make the story element (monster, door, treasure, magic, place) the star:
  a dramatic close or low-angle view where it fills most of the picture.
  If the hero appears: show the place with a clear flat open walkable ground in the lower third,
  keep the center-bottom ground empty, and put the main subject to one side or in the distance.
  Keep one consistent world style across scenes.
- shot: wide, medium or close (close = big face view of the hero, only when he appears, max 2 times)
- effect: one of none, sparkle, dust, shake, flash, light_beam
- camera: one of push_in, pull_out, pan_left, pan_right

Return only JSON in exactly this format:
{
  "title_bn": "short catchy Bengali title",
  "description_bn": "2 line Bengali description",
  "hashtags": ["#shorts", "#adventure"],
  "scenes": [
    {"narration_bn": "...", "image_prompt_en": "...", "hero": "none",
     "shot": "wide", "effect": "none", "camera": "push_in"}
  ]
}
""".replace("HERO_NAME", story.HERO_NAME)

ALLOWED = {
    "hero": ["walk_toward", "walk_in_left", "walk_in_right", "stand", "run", "surprise", "none"],
    "shot": ["wide", "medium", "close"],
    "effect": ["none", "sparkle", "dust", "shake", "flash", "light_beam"],
    "camera": ["push_in", "pull_out", "pan_left", "pan_right"],
}
DEFAULT = {"hero": "none", "shot": "wide", "effect": "none", "camera": "push_in"}


def validate(data):
    scenes = data["scenes"]
    close_count, hero_count = 0, 0
    for sc in scenes:
        for k, allowed in ALLOWED.items():
            if sc.get(k) not in allowed:
                sc[k] = DEFAULT[k]
        if sc["hero"] != "none":
            hero_count += 1
            if hero_count > 5:
                sc["hero"] = "none"
        if sc["hero"] == "none" and sc["shot"] == "close":
            sc["shot"] = "wide"
        if sc["shot"] == "close":
            close_count += 1
            if close_count > 2:
                sc["shot"] = "medium"
    if hero_count < 2:  # hero ekdom na dekha gele opore-niche duto scene e rakhi
        for idx in (0, len(scenes) - 1):
            if scenes[idx]["hero"] == "none":
                scenes[idx]["hero"] = "walk_toward" if idx == 0 else "stand"
                if scenes[idx]["shot"] == "close":
                    scenes[idx]["shot"] = "medium"
    return data


def main():
    story.PROMPT = NEW_PROMPT
    data = validate(story.make_story())
    with open("story.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    for i, sc in enumerate(data["scenes"], start=1):
        print(f"scene {i}: hero={sc['hero']} shot={sc['shot']} effect={sc['effect']} camera={sc['camera']}")
    print("DONE: story.json toiri")


if __name__ == "__main__":
    main()
