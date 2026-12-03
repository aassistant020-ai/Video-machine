import os
import sys
import json
import asyncio

VOICES = [
    "bn-IN-BashkarNeural",    # purush kontho
    "bn-IN-TanishaaNeural",   # mohila kontho
    "bn-BD-PradeepNeural",
    "bn-BD-NabanitaNeural",
]


async def _edge_save(text, path, voice):
    import edge_tts
    await edge_tts.Communicate(text, voice).save(path)


def try_edge(text, path):
    """Prothom scene e kon voice kaj kore seta khuje ber kore."""
    for voice in VOICES:
        try:
            asyncio.run(_edge_save(text, path, voice))
            if os.path.exists(path) and os.path.getsize(path) > 1000:
                return voice
        except Exception as e:
            print("WARN: edge-tts", voice, "fail:", str(e)[:200])
    return None


def gtts_save(text, path):
    from gtts import gTTS
    gTTS(text=text, lang="bn").save(path)


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei. Age story.py chalate hobe.")
        sys.exit(1)

    with open("story.json", encoding="utf-8") as f:
        story = json.load(f)

    os.makedirs("audio", exist_ok=True)
    scenes = story["scenes"]
    engine = None  # "edge" ba "gtts"
    voice = None

    for i, scene in enumerate(scenes, start=1):
        text = scene["narration_bn"].strip()
        path = f"audio/scene_{i:02d}.mp3"

        if engine is None:
            voice = try_edge(text, path)
            if voice:
                engine = "edge"
                print(f"OK: Edge-TTS cholche, voice = {voice}")
            else:
                print("WARN: Edge-TTS kaj korlo na, gTTS e jachchi")
                try:
                    gtts_save(text, path)
                    engine = "gtts"
                    print("OK: gTTS cholche")
                except Exception as e:
                    print("ERROR: duto-i fail korlo:", e)
                    sys.exit(1)
        elif engine == "edge":
            asyncio.run(_edge_save(text, path, voice))
        else:
            gtts_save(text, path)

        print(f"scene {i}/{len(scenes)} ready ({os.path.getsize(path)} bytes)")

    # shob scene ek file e joro, shunte subidha hobe
    with open("audio/full.mp3", "wb") as out:
        for i in range(1, len(scenes) + 1):
            with open(f"audio/scene_{i:02d}.mp3", "rb") as part:
                out.write(part.read())
    print("DONE: audio/full.mp3 toiri hoyeche")


if __name__ == "__main__":
    main()
