# Hindi Shorts Autopilot (`$0` Cloud + Mobile App)

Generate 60s+ Hindi YouTube Shorts in **Inside Out 2D** or **Tall Tale 3D** directly from your phone and auto-upload them to YouTube—with **your laptop completely off** and **$0 monthly server bills**.

---

## Architecture
- **Phone Frontend ([`docs/index.html`](./docs/index.html)):** Installable Mobile Web App (PWA on GitHub Pages) with Hindi microphone speech input + style selector — or trigger straight from the free **GitHub Mobile App** (`Actions → Run workflow`).
- **Cloud Worker ([`.github/workflows/generate_and_upload.yml`](./.github/workflows/generate_and_upload.yml)):** GitHub Actions `ubuntu-latest` (unlimited free minutes on public repos; 2,000 free mins/month on private repos).
- **Preloaded Skill Engine ([`skill/`](./skill/)):** Full `hindi-story-shorts` templates, Devanagari fonts, Three.js bundle, Edge-TTS Hindi WordBoundary sync, procedural music/SFX, and headless MP4 rendering.
- **Auto YouTube Upload ([`scripts/upload_youtube.py`](./scripts/upload_youtube.py)):** Direct free YouTube Data API v3 uploader (`YT_REFRESH_TOKEN`) or optional `ZAPIER_WEBHOOK_URL`.

---

## 5-Minute One-Time Setup

### 1. Push & Enable Mobile PWA
From this folder on Windows PowerShell:
```powershell
.\DEPLOY.ps1
```
*(Or `./deploy.sh` on Mac/Linux. Creates a public repo with zero secrets committed so GitHub Pages and unlimited Actions minutes work at `$0`. Pass `-Private` if using GitHub Pro.)*

### 2. Add Free API Secrets in GitHub (`Repo → Settings → Secrets and variables → Actions`)
1. **`GEMINI_API_KEY`**: Get a free key at [Google AI Studio](https://aistudio.google.com/) (uses `gemini-3.8-flash` Free Tier).
2. **YouTube Auto-Upload Secrets (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`)**:
   - In Google Cloud Console, enable **YouTube Data API v3**, create an **OAuth Client ID (Desktop App)**, and download it as `client_secrets.json` inside this folder.
   - Run once:
     ```powershell
     pip install -r requirements.txt
     python scripts/setup_youtube_token.py
     ```
   - Copy the 3 printed values into GitHub Repository Secrets.

### 3. Open on Your Phone
- **Option 1 (Zero extra setup):** Install the free **GitHub Mobile App** → open this repo → **Actions → Generate & Upload Hindi Short → Run workflow** → type your Hindi topic & run.
- **Option 2 (1-Screen Mobile PWA):** Open your GitHub Pages URL (`https://<username>.github.io/hindi-shorts-autopilot/`), tap **Add to Home Screen**, open **Setup** once and paste a GitHub Fine-Grained Token (with **Actions: Read & Write** scoped only to this repo). Speak or type any prompt and tap **Make Video & Upload to YouTube**!
