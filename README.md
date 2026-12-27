# Hindi Shorts Autopilot (`$0` Cloud + Local Phone/PC)

Generate 60s+ Hindi YouTube Shorts in **Inside Out 2D** or **Tall Tale 3D** directly from your phone and auto-upload them to YouTube—either in the **$0 Cloud (laptop completely off)** OR **locally on your Android phone / PC** with **zero AI API quota** if you paste your own Hindi lines.

---

## Two Parallel Modes (Same Mobile UI)

1. **Cloud Mode (Laptop Off, `$0`)**
   - **Phone Frontend ([`docs/index.html`](./docs/index.html)):** Installable Mobile Web App (PWA on GitHub Pages) with Hindi microphone speech input, preset chips, custom script paste box, and style selector.
   - **Cloud Worker ([`.github/workflows/generate_and_upload.yml`](./.github/workflows/generate_and_upload.yml)):** GitHub Actions `ubuntu-latest` (unlimited free minutes on public repos; 2,000 free mins/month on private repos).
   - **Flexible Script Engine ([`scripts/ai_generate.py`](./scripts/ai_generate.py)):**
     - **Gemini Free Tier (`GEMINI_API_KEY`)** (`gemini-3.8-flash`), OR
     - **Any OpenAI-Compatible Free/Paid API (`GROQ_API_KEY`, `OPENAI_API_KEY`, `LLM_API_KEY` + optional `LLM_BASE_URL` & `LLM_MODEL`)**, OR
     - **Zero-API Offline Storyboard:** Paste your own Hindi script lines inside the UI (`raw_story`) to skip LLM API limits completely.
2. **Local Phone / PC Mode (No Cloud Waiting, Zero GitHub Token Needed)**
   - **On Android Phone (Termux):** Install **Termux** from F-Droid or GitHub Releases (not outdated Play Store build), clone this repo, and run:
     ```bash
     bash TERMUX_SETUP.sh
     ```
     Then open `http://127.0.0.1:8787/` in your phone browser and switch the top toggle to **Local Phone / PC**.
     *(Recommended on phone: **Inside Out 2D**, which renders smoothly with Chromium Canvas; use Cloud or PC for heavy 3D **Tall Tale**.)*
   - **On Windows / Mac / Linux PC (controlled from phone on same Wi-Fi):**
     ```powershell
     python scripts/local_server.py --host 0.0.0.0 --port 8787
     ```
     Open `http://<your-pc-ip>:8787/` on your phone browser.

---

## 5-Minute Cloud Setup

### 1. Sign in to GitHub & Deploy
First verify GitHub login on your computer:
```powershell
gh auth status
```
If not logged in yet, run:
```powershell
gh auth login --web
```
Complete the 1-time code check in your browser, then run:
```powershell
.\DEPLOY.ps1
```
*(Or `./deploy.sh` on Mac/Linux. Creates a public repo with zero secrets committed so GitHub Pages and unlimited Actions minutes work at `$0`. Pass `-Private` if using GitHub Pro.)*

### 2. Add Secrets in GitHub (`Repo -> Settings -> Secrets and variables -> Actions`)
1. **Optional AI Script Key** (add any ONE, or skip completely when pasting your own script):
   - **`GEMINI_API_KEY`**: Free key from [Google AI Studio](https://aistudio.google.com/) (`gemini-3.8-flash`).
   - **`GROQ_API_KEY`** or **`OPENAI_API_KEY`** or **`LLM_API_KEY`** (+ optional **`LLM_BASE_URL`**, **`LLM_MODEL`**).
2. **YouTube Auto-Upload Secrets (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`)**:
   - In Google Cloud Console, enable **YouTube Data API v3**, create an **OAuth Client ID (Desktop App)**, and save it as `client_secrets.json` inside this folder.
   - Run once:
     ```powershell
     pip install -r requirements.txt
     python scripts/setup_youtube_token.py
     ```
   - Copy the 3 printed values into GitHub Repository Secrets (also keep `client_secrets.json` + local token if uploading from Local Phone/PC mode, or toggle **Render Only / Save MP4** in Local mode).

### 3. Use on Your Phone
- **Cloud PWA:** Open `https://<username>.github.io/hindi-shorts-autopilot/`, tap **Add to Home Screen**, expand **Setup**, paste your GitHub Fine-Grained Token (**Actions: Read & Write** scoped to this repo), speak/type a topic or paste lines, and tap **Make Video & Upload to YouTube**.
- **GitHub Mobile App:** Open this repo -> **Actions -> Generate & Upload Hindi Short -> Run workflow**.
- **Local Phone / PC:** Tap **Local Phone / PC** at the top of the PWA and preview the rendered MP4 inline inside the page.
