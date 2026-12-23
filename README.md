# Video-machine — Rocky Bengali Adventure Shorts

## Benglish
Eta protidin ekta Bengali adventure Short banay: Gemini golpo (`story3.py`) → Bengali voice (`voice.py`, Edge/gTTS fallback) → **3D cartoon render** (`render_rocky3d.py`, Blender low-poly Rocky + 3D set, photo animation na) → Bengali caption (`add_captions.py`) → music/SFX (`audio_fx.py`) → upload-size encode + title/description (`make_upload.py`, `make_meta.py`) → GitHub Release + RSS feed (`make_feed.py`), tarpor Make/Zapier diye YouTube upload.

**Main workflow:** `.github/workflows/daily-video.yml` — roj IST ~9:07 AM start, dupur 12-tar age ready/upload target. Manual run-e draft release hoy, auto upload hoy na.
**Note:** Ekhon true 3D cartoon (Blender primitive diye banano chibi Rocky, 10 rokom 3D set). Purono AI-image + hero cutout path (`backgrounds.py`/`placement.py`/`animate.py`) legacy fallback hisebe ache, daily workflow-te chole na. Dogesh machine (`dogesh_vai-reels`) alada.

### Secrets (GitHub Settings → Secrets and variables → Actions)
`GEMINI_API_KEY`, `POLLINATIONS_API_KEY`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `NTFY_TOPIC`, `MAKE_WEBHOOK_URL`; variable `AUTO_UPLOAD=true` hole schedule run-e Make webhook-e auto upload. Secret kokhono code/chat-e likhbe na.

### Local test
```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
```
Asol video banate `ffmpeg` + uporer secret lagbe. Purono code/workflow `legacy/`-te archive kora ache — daily path-e lage na.

## English
Daily Bengali adventure Shorts pipeline: Gemini story → Bengali TTS (Edge/gTTS fallback) → Blender 3D cartoon render (low-poly Rocky + sets) → Bengali captions → music/SFX → upload encode + metadata → GitHub Release + RSS feed → Make/Zapier YouTube upload. Main workflow: `.github/workflows/daily-video.yml` (starts ~09:07 IST, targets noon upload; manual runs create draft releases only). True 3D cartoon; the old AI-image + hero-cutout path is legacy fallback only. Secrets are listed above; never commit them. Legacy code/workflows are archived under `legacy/`.
