# Video-machine — Rocky Bengali Adventure Shorts

## Benglish
Eta protidin ekta Bengali adventure Short banay: Gemini golpo (`story3.py`) → Bengali voice (`voice.py`, Edge/gTTS fallback) → AI background (`backgrounds.py`, Pollinations/Cloudflare) → hero placement + animation (`placement.py`, `animate.py`) → music/SFX (`audio_fx.py`) → upload-size encode + title/description (`make_upload.py`, `make_meta.py`) → GitHub Release + RSS feed (`make_feed.py`), tarpor Make/Zapier diye YouTube upload.

**Main workflow:** `.github/workflows/daily-video.yml` — roj IST ~9:07 AM start, dupur 12-tar age ready/upload target. Manual run-e draft release hoy, auto upload hoy na.
**Note:** Eta true 3D cartoon na — AI image background + hero cutout animation. Dogesh machine (`dogesh_vai-reels`) alada.

### Secrets (GitHub Settings → Secrets and variables → Actions)
`GEMINI_API_KEY`, `POLLINATIONS_API_KEY`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `NTFY_TOPIC`, `MAKE_WEBHOOK_URL`; variable `AUTO_UPLOAD=true` hole schedule run-e Make webhook-e auto upload. Secret kokhono code/chat-e likhbe na.

### Local test
```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
```
Asol video banate `ffmpeg` + uporer secret lagbe. Purono code/workflow `legacy/`-te archive kora ache — daily path-e lage na.

## English
Daily Bengali adventure Shorts pipeline: Gemini story → Bengali TTS (Edge/gTTS fallback) → AI backgrounds (Pollinations/Cloudflare) → hero placement/animation → music/SFX → upload encode + metadata → GitHub Release + RSS feed → Make/Zapier YouTube upload. Main workflow: `.github/workflows/daily-video.yml` (starts ~09:07 IST, targets noon upload; manual runs create draft releases only). This is AI-image + hero-cutout animation, not true 3D. Secrets are listed above; never commit them. Legacy code/workflows are archived under `legacy/`.
