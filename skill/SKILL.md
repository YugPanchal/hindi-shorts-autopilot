---
name: hindi-story-shorts
description: >-
  Self-contained end-to-end production kit and generator for vertical 9:16 Hindi storytelling YouTube Shorts in two confirmed visual styles: Tall Tale 3D (2D expressive Indian cartoon characters inside sunlit/moody 3D Three.js worlds) and Inside Out 2D (crisp flat vector explainers with X-ray cutaways, brain/heart/organ diagrams, and fast kinetic pacing). Use whenever asked to create a Hindi historical, mythological, karma, spiritual wisdom, or "What happens inside?" animated Short, or when using the bundled templates on any coding agent.
---

# Hindi Story Shorts — Complete Production Skill & Self-Contained Kit

Read this manual carefully before creating a project. Everything required—Three.js vendor bundles, Devanagari fonts, Microsoft Neural Hindi voice + exact WordBoundary sync (`voice_hi.py`), procedural soundtrack & 16+ SFX (`mix.py`), headless browser MP4 capture (`capture.mjs`), and tested reference projects—lives inside this skill directory.

---

## 1. Choose the Right Visual Style

Select one of the two confirmed styles (or propose the stronger match for the user's topic):

| Style | Visual Aesthetic | Best Hindi Topics | Spec & Render Speed (GPU) | Deep Guide |
|---|---|---|---|---|
| **`tall-tale-hindi`** *(3D + 2D Hybrid)* | Expressive ink-outlined 2D characters (turbans, pagdis, beards, tilaks, 12 facial moods, held props) acting inside rich 3D Three.js worlds with soft shadows, bloom & depth of field | Folklore, Akbar–Birbal, Tenali Rama, royal courts, village tales, humorous/karma parables, historical dramas | `1080×1920`, `24 fps`, `h264+aac`, ~`3–4s/shot` (`~2 min` for 36s; `~3.5 min` for 60s) | [`styles/tall-tale-hindi/STYLE.md`](./styles/tall-tale-hindi/STYLE.md) |
| **`inside-out-hindi`** *(Flat 2D Vector)* | Crisp flat vector world (no gradients), Gita/spiritual symbols, cyan X-ray skeleton cutaways, macro brain/heart/organs, stopwatches, fast camera punch + yellow/white bold captions | Bhagavad Gita / ancient wisdom + science, *"गुस्सा / डर शरीर में क्या करता है?"*, habit/health myth-busting, fast explainers | `1080×1920`, `30 fps`, `h264+aac`, ultra-fast (`~55 s` for 34s; `~95 s` for 60s) | [`styles/inside-out-hindi/STYLE.md`](./styles/inside-out-hindi/STYLE.md) |

Visual previews:
- [`styles/tall-tale-hindi/style-sheet.jpg`](./styles/tall-tale-hindi/style-sheet.jpg)
- [`styles/inside-out-hindi/style-sheet.jpg`](./styles/inside-out-hindi/style-sheet.jpg)

---

## 2. Story Length, Pacing & Scripting Contract

Match the user's target duration cleanly:
- **Standard full YouTube Short (`>= 60.0 s`, e.g. 62–80 s):** Write **18–24 visual cut lines** and **~165–205 spoken Hindi words** at `"rate": "+10%"` or `"+12%"`.
- **Short sample / fast reel (`~25–40 s`):** Write **9–13 visual cut lines** and **~85–115 spoken Hindi words**.

### Mandatory Script Rules (`script.json`)
1. **0–3s Curiosity Hook:** Open directly with tension, a puzzle, or a provocative question — never `"नमस्कार दोस्तों"`, `"आज हम जानेंगे"`, or slow greetings.
2. **Spoken Numbers as Words (`text` vs `caps`):** Write numerals in spelled-out Hindi inside `"text"` so `edge-tts` pronounces them naturally (`सौ`, `बीस`, `एक सौ तीस`, `छह`), while showing punchy numerals in `"caps"` (`100`, `20 फीट`, `130+`, `6 सेकंड`).
3. **One Sentence Across Multiple Cuts:** `voice_hi.py` synthesizes complete sentences up to `।`, `.`, `?`, or `!` in one pass for smooth intonation, then splits timings accurately at every `"text"` line boundary. End non-final lines without full stops (use comma `,` or nothing) so cuts flow without awkward mid-sentence resets.
4. **Caption Chunking (`caps`):**
   - Separate caption beats with `|` (`2–4` short Hindi words per beat, `tall-tale-hindi` supports crisp white single-beat chunks; `inside-out-hindi` highlights **one** `*word` per chunk in `#FFD43B` yellow!).
   - Keep caption words in the same spoken order as `"text"`, especially the first word of each chunk, so word alignment lands on the exact spoken millisecond (`-0.03s` to `-0.05s` early pop).

---

## 3. Hindi Fonts, Voiceover & Audio Architecture (Already Pre-Wired in Templates)

Do **not** reinvent these subsystems—understand these 5 critical engineering invariants already built into `template/`:

1. **Zero-Cost Hindi Neural TTS (`tools/voice_hi.py`):**
   - Uses Python **`edge-tts`** (`hi-IN-MadhurNeural` male narrator by default, or `hi-IN-SwaraNeural` female narrator) with `boundary="WordBoundary"` and 15s asyncio retry timeouts.
   - Applies clean broadcast EQ (`highpass=f=85,equalizer=f=3000:t=q:w=1.2:g=2.0`), trims dead air, and aligns every spoken Devanagari word via `unicodedata.normalize("NFC")` + `SequenceMatcher`.
   - Outputs `data/narration.wav` (`24 kHz` mono), `data/lines.json`, `data/words.json`, and `data/words.txt`.

2. **Bundled Devanagari Typography (`fonts/` + `index.html`):**
   - Both templates bundle `NotoSansDevanagari-Bold.ttf` (`HindiBold`, weight `700`) and `NotoSansDevanagari-ExtraBold.ttf` (`HindiSans`, weight `800`) alongside `Inter` and `Caladea`.
   - **CRITICAL RULE:** Always keep `ctx.letterSpacing = '0px'` before any Devanagari `fillText`/`strokeText`/`measureText`. Even `-1px` or `2px` detaches Hindi vowel signs (*matras* like `ि`, `ी`, `ो`, `ं`) in Chromium Skia!
   - Wait for `document.fonts.load('800 100px HindiSans')` & `('700 100px HindiBold')` in `src/main.js` before frame 0.

3. **Unicode-Safe Timing & Word Lookup (`src/core/timing.js`, `captions.js`):**
   - Uses `normalize('NFC').replace(/[^\p{L}\p{M}\p{N}]+/gu, '')` so `Wd('दीये', 4)` and Hindi captions match cleanly without stripping Devanagari characters.
   - Always pick **exact Hindi root words present inside `script.json` line `i`** for `Wd('word', i)`. Verify `data/words.txt` after running `voice_hi.py`.

4. **Procedural Zero-Copyright Soundtrack & SFX (`tools/mix.py`):**
   - Built strictly with `numpy` + `scipy` (`48 kHz` stereo WAV): `"bounce"` (playful plucked comedy/story), `"bed"` (curious ambient explainer), `"tension"` (dramatic low pulse), or `"none"` / `"audio/custom.mp3"`.
   - Voice leveled to `-19 dBFS`, music ducked automatically under narration.
   - Supported SFX cue types: `whoosh`, `pop`, `plop`, `gulp`, `boing`, `bubbles`, `sizzle`, `sparkle`, `thud`, `slam`, `tock`, `zip`, `alarm`, `inhale`, `heartbeat`, `ding`, `chirp`, `chug`, `slide`.

5. **Headless Browser Frame Pipeline (`tools/capture.mjs`):**
   - Serves project locally on `127.0.0.1` and drives Chrome/Edge CDP (`image2pipe` → `ffmpeg`). Zero intermediate PNG sequences on disk.
   - Supports `check`, `cues`, `sheet`, `frames`, `video`, and `preview`.

---

## 4. Environment Check & Step-by-Step Build Workflow

### Step 0: Verify Prerequisites
Run the bundled environment checker before building:
```bash
python "<path_to_this_skill>/scripts/verify_env.py"
```
Needs: **Python 3.10+** (`edge-tts`, `numpy`, `scipy`), **Node.js 22+**, **`ffmpeg` + `ffprobe`** on `PATH`, and **Google Chrome / Microsoft Edge / Chromium** (`CHROME=/path/to/browser` overrides if non-standard).

*If running inside an offline container without network (`edge-tts` blocked) or Chrome, author the full project + Python/JS code cleanly and clearly notify the user which environment binary/network step to execute locally.*

### Step 1: Create Isolated Working Project (Never Edit Inside This Skill Folder!)
Copy either template into a **new** project directory (on workspace root or scratch folder):
- **Tall Tale 3D:** copy `./styles/tall-tale-hindi/template/` → `<project_dir>/`
- **Inside Out 2D:** copy `./styles/inside-out-hindi/template/` → `<project_dir>/`

Clear old `data/*`, `renders/*`, `review/*` inside `<project_dir>/` if re-using a copy.

### Step 2: Author `script.json` & Synthesize Hindi Audio
1. Write `<project_dir>/script.json` following the Section 2 contract (`voice`, `rate`, `music`, `lines` with `text` + `caps`).
2. Run voice generation from inside `<project_dir>/`:
   ```bash
   python tools/voice_hi.py .
   ```
3. Confirm total duration reported by `voice_hi.py` matches your target (`>= 60.0 s` for full Shorts, or `~30–40 s` for short previews), and verify exact word spellings in `data/words.txt`.

### Step 3: Build Visuals in `src/shots.js` (and `toon.js`/`world.js`/`kit.js` as Needed)
Read the chosen style's **`STYLE.md`** before coding visuals:
- **Safe Zones:** Keep main character faces, props, pills, and labels cleanly **above `y = 1280`** (especially avoiding caption overlap at `y = 1340` in Tall Tale or `y = 1410` in Inside Out).
- **Word Cues:** Use `cut(i)` (`L(i) - 0.06` or `-0.08`) and exact `Wd('word', lineIdx)` timestamps for reveals, emotion shifts, and `cue(...)` sound triggers.

### Step 4: Mandatory Verification & Visual QA Before Rendering MP4
Run these checks inside `<project_dir>/`:
```bash
node tools/capture.mjs check
node tools/capture.mjs cues
python tools/mix.py .
node tools/capture.mjs sheet review/all.jpg 1.5 6
```
- **Inspect `review/all.jpg` visually!** (Read/view the image directly!)
- Check for:
  - Characters clipped at the narrow 9:16 left/right frame borders (`tall-tale-hindi`)
  - Held props clipped at the `512×1024` `Toon` canvas edge (bend elbow inward `[70, 130]`, never stretch far sideways)
  - Unused actors left at `(0, 0, 0)` blocking camera (explicitly `.at(...)` every scene actor in every `draw()`)
  - Broken Devanagari matras or caption overlaps with labels/pills
- Fix any visual defects and re-check keyframes (`node tools/capture.mjs frames review/fix "t1,t2"`).

### Step 5: Render Final MP4 & Verify Streams
Run from inside `<project_dir>/`:
- **For `tall-tale-hindi` (3D @ 24 fps):**
  - Windows PowerShell: `$env:FPS='24'; node tools/capture.mjs video renders/out.mp4`
  - Linux / macOS bash: `FPS=24 node tools/capture.mjs video renders/out.mp4`
  - *No GPU / Software WebGL fallback:* `SOFTWARE_GL=1 QS='&res=0.6&aa=0&shadow=1024' FPS=24 node tools/capture.mjs video renders/out.mp4`
- **For `inside-out-hindi` (2D @ 30 fps):**
  - `node tools/capture.mjs video renders/out.mp4`

Verify output integrity before delivering:
```bash
ffprobe -v error -show_entries format=duration -show_entries stream=codec_name,width,height,r_frame_rate -of json renders/out.mp4
ffmpeg -v error -y -ss <midpoint_s> -i renders/out.mp4 -frames:v 1 -q:v 2 review/final_verify.jpg
```
Inspect `review/final_verify.jpg` visually to confirm the encoded MP4 decodes cleanly.

### Optional: High-CTR Thumbnail Concept
If creating a cover thumbnail alongside the Short, avoid plain text-only stills: showcase the **peak dramatic beat + exaggerated emotion + iconic prop** (e.g., Birbal's suspended 20-ft pot over a tiny *diya* flame with shocked Akbar, or glowing red Amygdala brain alarm beside hero) with high contrast and 2–3 bold Hindi trigger words (`"एक दीये से खिचड़ी?!"`, `"6 सेकंड में दिमाग़ बंद!"`).

---

## 5. Platform Quirks (Windows vs Linux/macOS)
- **Windows Python command:** Always invoke `python` (not `python3`, which triggers Windows Store alias error).
- **Windows PowerShell 5.1:** Do not use `&&`; set `$ErrorActionPreference = 'Stop'` and separate statements on lines or `;`.
- **Browser Auto-Detection:** `tools/capture.mjs` checks Chrome, Chromium, and Microsoft Edge paths across Windows, macOS, and Linux. If using Playwright Chromium or another custom binary, set `CHROME=/full/path/to/chrome` (or `$env:CHROME=...`).
