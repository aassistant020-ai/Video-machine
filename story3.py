import json
import os
import random
import sys
import datetime
import story

HERO = "Rocky"
HISTORY_FILE = "story_history.json"
AVOID_LAST = 12  # shesh koyta golper element repeat korbo na

SETTINGS = [
    "a misty tea-garden hill station with a haunted old railway",
    "the Sundarbans mangrove forest at night with glowing fireflies",
    "a snowy Himalayan valley with giant ice caves",
    "a Rajasthan desert with a half-buried ancient fort",
    "a sunken city on the deep ocean floor with glowing jellyfish",
    "a volcanic island with rivers of lava and black beaches",
    "floating sky islands connected by rope bridges above the clouds",
    "a giant bamboo forest with huge hollow bamboo towers",
    "an underground river cave with glowing crystals",
    "an abandoned space station orbiting a colourful planet",
    "a monsoon-flooded village where the river has risen to the rooftops",
    "a coral reef garden where the sea animals are in trouble",
    "an arctic ice sheet with a frozen shipwreck",
    "a crystal canyon where the rocks hum and glow",
    "a lonely lighthouse on a stormy cliff",
    "a town built around a giant broken clock tower",
    "a bioluminescent swamp full of giant mushrooms",
    "a floating river market at dawn that has gone silent",
    "a dinosaur valley hidden inside a crater",
    "a steampunk factory in the sky full of cogs and pipes",
    "a thunderstorm plateau with giant metal lightning rods",
    "a rice-field village with a giant sleeping scarecrow robot",
    "a candy-coloured jungle where the animals are made of paper",
    "a sandstorm canyon with huge wind-carved statues",
    "a magical library inside a giant hollow tree",
    "a night carnival on a frozen lake",
    "a mountain monastery where the bells have stopped ringing",
    "a mirror lake that shows another world",
]
GOALS = [
    "rescue a lost baby animal and bring it home",
    "deliver an important message before the sun rises",
    "find the source of a mysterious sound that keeps everyone awake",
    "bring back the water to a dried-up river",
    "stop a giant monster that turns out to be scared, not angry",
    "win a dangerous race against a rival explorer",
    "repair a broken magical machine that powers the whole place",
    "find the lost lights that used to shine at night",
    "return a stolen treasure to its rightful owner",
    "cross a collapsing bridge to reach people who are trapped",
    "solve the riddle of a circle of talking statues",
    "find a rare flower that can cure a sick friend",
    "free a lonely spirit that is trapped in an old object",
    "escape from a place that is slowly filling with water",
    "find the missing piece of a giant map",
]
DANGERS = [
    "rising floodwater", "a huge spider guarding a bridge", "walls that move and close in",
    "thick fog hiding a deep cliff", "a violent storm with lightning", "a stone golem that wakes up",
    "a swarm of glowing bats", "quicksand", "a bridge that is breaking", "a wall of fire",
    "cracking ice over dark water", "a giant whirlpool", "a rolling giant boulder",
    "shifting sand dunes that swallow the path", "a sleeping giant that must not be woken",
    "a rival who wants the same prize",
]
FRIENDS = [
    "a tiny glowing firefly swarm", "a wise old tortoise", "a baby dragon", "a clever fox spirit",
    "a giant friendly owl", "a small rusty robot", "a shy yeti", "a talking parrot",
    "a family of monkeys", "a gentle whale", "no helper, he is alone",
]
TOOLS = [
    "a long rope", "a lantern", "a mirror", "a flute", "a map", "a whistle", "a fishing net",
    "a kite", "a magnet", "a telescope", "a torch", "his compass",
]
TONES = [
    "funny and light-hearted", "spooky and mysterious", "warm and emotional about friendship",
    "fast and thrilling like a race", "full of magical wonder", "a clever puzzle that he solves by thinking",
    "a sneaky mission where he must stay quiet", "an exciting rescue",
]
PALETTES = [
    "warm golden sunset light, orange and pink sky",
    "cold blue moonlight with silver mist",
    "fresh green jungle sunlight with bright flowers",
    "hot red and orange volcanic glow with dark rocks",
    "deep teal underwater light with glowing blue creatures",
    "pastel dawn mist, soft purple and peach colours",
    "amber desert daylight with long shadows",
    "neon purple and cyan magical night",
    "stormy grey sky with sudden bright lightning",
    "bright clear daylight with rich saturated colours",
]
CHOICES = {
    "setting": SETTINGS, "goal": GOALS, "danger": DANGERS,
    "friend": FRIENDS, "tool": TOOLS, "tone": TONES, "palette": PALETTES,
}


def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []


def pick_brief(history):
    recent = history[-AVOID_LAST:]
    brief = {}
    for key, options in CHOICES.items():
        used = {h.get("brief", {}).get(key) for h in recent}
        fresh = [o for o in options if o not in used]
        brief[key] = random.choice(fresh or options)
    return brief


BASE_PROMPT = """
You are a scriptwriter and storyboard artist for a YouTube Shorts animated adventure series.
Hero: HERO_NAME, a cute chibi 3D cartoon boy explorer (Pixar-style animated movie look,
NOT a photograph, NOT 2D). He always wears an olive green utility jacket over a black
t-shirt, a brown backpack, and holds a round brass compass. Write his name in Bengali
script as রকি.

Write ONE brand new, original adventure story that follows THIS creative brief exactly:
- Setting: {setting}
- Goal: {goal}
- Danger: {danger}
- Friend or creature: {friend}
- Hero's useful tool: {tool}
- Tone: {tone}
- Colour palette and lighting for EVERY picture: {palette}

Important: do NOT write the usual story of a hidden temple, a stone door, a golden key or an
ancient gate, and do not make a compass the solution, unless the brief says so.
Make the story feel completely different from the recent stories listed here: {recent}
The story must have: a clear goal, a danger, a clever or kind solution, a satisfying ending
(a small surprise or twist is welcome), and a clear kind moral in the last scene
(helping others, honesty, courage or friendship - said simply, not preachy).
Dialogue: most scenes are characters speaking directly (short, fun,
lively lines). ONE speaker per scene - only that character talks in
that scene, never two voices in one narration line, and never quoted
dialogue inside a narrator line.
Every scene must SHOW what its narration says.

Rules:
- Narration language: Bengali (Bangla script), simple spoken style, short sentences
- Total narration about 125 to 140 words, so the spoken video is 58 to 60 seconds. Do not write less.
- 8 to 9 scenes
- type: every scene has exactly one type:
  "hero"   = Rocky is clearly visible full-body in the 3D cartoon scene, doing the
             story action (arriving, running, helping, celebrating). Use for MOST scenes.
  "action" = close-up of Rocky doing something with his hands/body (holding the tool,
             climbing, grabbing, opening). His face may be partly visible.
  "world"  = establishing or creature/danger scene where the place or creature is the
             star and Rocky is small at the edge looking in wonder. Maximum 2 scenes.
- hero: for type "hero" choose one of walk_toward, walk_in_left, walk_in_right, stand, run,
  surprise. For type "world" and "action" always "none".
- image_prompt_en: English description of the 3D cartoon picture of that scene. Describe
  what Rocky is DOING and his expression, the friend/creature, the danger or place, and
  always include the colour palette and lighting from the brief. Never say "no people",
  "empty scene" or "face not visible" - Rocky must be in the picture.
- shot: wide, medium or close (close = big face view, max 1 time)
- effect: one of none, sparkle, dust, shake, flash, light_beam
  (use shake for heavy things or monsters, flash or sparkle for magic, light_beam for glowing light)
- camera: one of push_in, pull_out, pan_left, pan_right

Return only JSON in exactly this format:
{{
  "title_bn": "short catchy Bengali title",
  "description_bn": "2 line Bengali description",
  "hashtags": ["#shorts", "#adventure"],
  "scenes": [
    {{"narration_bn": "...", "type": "world", "image_prompt_en": "...", "hero": "none",
     "shot": "wide", "effect": "none", "camera": "push_in"}}
  ]
}}
"""


from script_rules import SCRIPT_RULES  # noqa: E402


def build_prompt(brief, history):
    titles = [h.get("title", "") for h in history[-15:] if h.get("title")]
    recent = "; ".join(titles) if titles else "none yet"
    text = BASE_PROMPT.format(recent=recent, **brief) + "\n" + SCRIPT_RULES
    return text.replace("HERO_NAME", HERO)


from validation import validate_story as validate  # noqa: E402


def main():
    history = load_history()
    brief = pick_brief(history)
    print("BRIEF:")
    for k, v in brief.items():
        print(f"  {k}: {v}")
    story.PROMPT = build_prompt(brief, history)
    data = validate(story.make_story())
    with open("story.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    history.append({
        "date": datetime.date.today().isoformat(),
        "title": data.get("title_bn", ""),
        "brief": brief,
    })
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-60:], f, ensure_ascii=False, indent=1)
    for i, sc in enumerate(data["scenes"], start=1):
        print(f"scene {i}: type={sc['type']} hero={sc['hero']} shot={sc['shot']} effect={sc['effect']} camera={sc['camera']}")
    print("DONE: story.json toiri")


if __name__ == "__main__":
    main()
