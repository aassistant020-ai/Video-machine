# Video-machine — Rocky Bangla Cartoon Shorts

## Benglish
Protidin ekta Bangla adventure/moral Short: Gemini golpo (`story3.py`, Rocky-r dialogue + moral ending) → Bengali voice (`voice.py`, Gemini → Edge-TTS → gTTS fallback) → **3D cartoon scene video** (`make_rocky_video.py`: Pixar-style 3D cartoon scene image, prottek scene-e ek-i Rocky — chibi explorer, olive jacket, backpack, brass compass; cinematic camera move + effect; photo animation na, 2D na) → Bengali caption + title card (`add_captions.py`) → music/SFX (`audio_fx.py`) → title/description (`make_meta.py`) → schedule run-e **direct YouTube upload** (`upload_youtube.py`, Zapier/Make na).

**Main workflow:** `.github/workflows/daily-video.yml` — roj IST ~9:07 AM start. Manual run-e draft release hoy, public upload hoy na; upload shudhu schedule run-e.
**Note:** Blender primitive render (`render_rocky3d.py`) ekhon legacy — low-poly chilo, golper creature/danger dekha jeto na, slow chilo. Notun pipeline-e AI 3D-cartoon scene still + camera movement; true character animation/lip-sync na, Rocky-r look description-lock kora thakleo scene-e scene-e ektu bodlate pare. Image fail hole fallback chain-e video toiri hoy-i (ager scene / placeholder).

### Secrets (GitHub Settings → Secrets and variables → Actions)
`GEMINI_API_KEY`, `POLLINATIONS_API_KEY`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, `NTFY_TOPIC` (optional: `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`). Secret kokhono code/chat-e likhbe na.

### Local test
```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python make_rocky_video.py --offline   # placeholder diye dry render
```

## English
Daily Bangla adventure/moral Shorts: Gemini story (Rocky dialogue + moral) → Bengali TTS with fallbacks → Pixar-style 3D-cartoon scene images with a locked Rocky character description in every prompt + cinematic camera movement/effects → Bengali captions/title card → music/SFX → metadata → direct YouTube upload on scheduled runs only. Blender primitive render is legacy. Honest limit: AI scene stills + camera movement, not true animation/lip-sync.
