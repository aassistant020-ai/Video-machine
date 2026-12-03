import os
import sys
import json
import time
import wave
import base64
import asyncio
import requests

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
VOICE_NAME = os.environ.get("GEMINI_VOICE", "Puck").strip() or "Puck"
BASE = "https://generativelanguage.googleapis.com/v1beta"
HEADERS = {"x-goog-api-key": API_KEY, "Content-Type": "application/json"}

EDGE_VOICES = [
    "bn-IN-BashkarNeural",
    "bn-IN-TanishaaNeural",
    "bn-BD-PradeepNeural",
    "bn-BD-NabanitaNeural",
]


def tts_models():
    names = []
    try:
        r = requests.get(f"{BASE}/models?pageSize=200", headers=HEADERS, timeout=30)
        if r.status_code == 200:
            for m in r.json().get("models", []):
                n = m.get("name", "").replace("models/", "")
                if "tts" in n and "generateContent" in m.get("supportedGenerationMethods", []):
                    names.append(n)
        else:
            print("WARN: model list ana gelo na:", r.status_code, r.text[:200])
    except Exception as e:
        print("WARN: model list error:", str(e)[:200])
    print("INFO: tts models:", names)
    names = sorted(names, reverse=True)
    return [n for n in names if "flash" in n] + [n for n in names if "flash" not in n]


def gemini_tts(text, path):
    prompt = (
        "Say this Bengali adventure story for a YouTube Short in a warm, exciting "
        "storyteller voice, clear pronunciation, medium pace:\n\n" + text
    )
    last = "kono model paoa gelo na"
    for model in tts_models():
        for attempt in range(3):
            try:
                r = requests.post(
                    f"{BASE}/models/{model}:generateContent",
                    headers=HEADERS,
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "responseModalities": ["AUDIO"],
                            "speechConfig": {
                                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE_NAME}}
                            },
                        },
                    },
                    timeout=120,
                )
            except Exception as e:
                last = f"{model}: network {str(e)[:150]}"
                print("WARN:", last)
                time.sleep(10)
                continue

            if r.status_code != 200:
                last = f"{model}: HTTP {r.status_code} {r.text[:300]}"
                print("WARN:", last)
                if r.status_code in (429, 500, 503):
                    time.sleep(15 * (attempt + 1))
                    continue
                break

            try:
                part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                pcm = base64.b64decode(part["data"])
                rate = 24000
                if "rate=" in part.get("mimeType", ""):
                    rate = int(part["mimeType"].split("rate=")[1].split(";")[0])
                with wave.open(path, "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(rate)
                    w.writeframes(pcm)
                print(f"OK: Gemini voice toiri ({model}, voice={VOICE_NAME})")
                return model
            except Exception as e:
                last = f"{model}: parse error {e} | {r.text[:200]}"
                print("WARN:", last)
    raise RuntimeError(last)


async def _edge_save(text, path, voice):
    import edge_tts
    await edge_tts.Communicate(text, voice).save(path)


def edge_all(scenes):
    chosen = None
    for v in EDGE_VOICES:
        try:
            asyncio.run(_edge_save(scenes[0], "audio/scene_01.mp3", v))
            if os.path.getsize("audio/scene_01.mp3") > 1000:
                chosen = v
                break
        except Exception as e:
            print("WARN: edge", v, str(e)[:150])
    if not chosen:
        raise RuntimeError("edge-tts fail")
    for i, t in enumerate(scenes[1:], start=2):
        asyncio.run(_edge_save(t, f"audio/scene_{i:02d}.mp3", chosen))
    return chosen


def gtts_all(scenes):
    from gtts import gTTS
    for i, t in enumerate(scenes, start=1):
        gTTS(text=t, lang="bn").save(f"audio/scene_{i:02d}.mp3")


def join_mp3(n, out_path):
    with open(out_path, "wb") as out:
        for i in range(1, n + 1):
            with open(f"audio/scene_{i:02d}.mp3", "rb") as p:
                out.write(p.read())


def main():
    if not os.path.exists("story.json"):
        print("ERROR: story.json nei. Age story.py chalate hobe.")
        sys.exit(1)
    with open("story.json", encoding="utf-8") as f:
        scenes = [s["narration_bn"].strip() for s in json.load(f)["scenes"]]

    os.makedirs("audio", exist_ok=True)
    # scene timing er jonno: protita scene er akkhor sonkhya
    with open("audio/timing.json", "w", encoding="utf-8") as f:
        json.dump({"weights": [len(s) for s in scenes]}, f)

    try:
        if not API_KEY:
            raise RuntimeError("GEMINI_API_KEY nei")
        gemini_tts(" ".join(scenes), "audio/full.wav")
        print("DONE: audio/full.wav")
        return
    except Exception as e:
        print("WARN: Gemini voice fail:", str(e)[:400])

    try:
        v = edge_all(scenes)
        join_mp3(len(scenes), "audio/full.mp3")
        print("OK: Edge-TTS fallback,", v)
        return
    except Exception as e:
        print("WARN: Edge fail:", str(e)[:200])

    try:
        gtts_all(scenes)
        join_mp3(len(scenes), "audio/full.mp3")
        print("OK: gTTS fallback")
    except Exception as e:
        print("ERROR: shob voice fail:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
