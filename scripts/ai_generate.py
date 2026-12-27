"""AI script & shotlist generator for hindi-shorts-autopilot using the official google-genai SDK."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from pydantic import BaseModel, Field


class ScriptLine(BaseModel):
    text: str = Field(description="Conversational Hindi line in Devanagari with numbers spelled out as words.")
    caps: str = Field(description="Short 1-3 word caption chunks separated by '|', marking key words with '*word'.")
    gap: float | None = Field(default=None, description="Optional pause in seconds after sentence.")


class StoryPlan(BaseModel):
    title: str = Field(description="Internal Hindi title of the story.")
    youtube_title: str = Field(description="Catchy YouTube Shorts title in Hindi/Hinglish (<= 90 chars) with #Shorts.")
    youtube_description: str = Field(description="3-5 line YouTube description in Hindi with relevant hashtags.")
    youtube_tags: list[str] = Field(description="8-12 SEO tags in Hindi & English.")
    music: str = Field(description="Music bed key: 'bounce' or 'bed' or 'tension'.")
    lines: list[ScriptLine] = Field(description="Ordered shot narration lines matching target word count.")


def load_skill_context(skill_dir: Path, style: str) -> dict:
    """Read skill style guide, kit signatures, and working reference files."""
    sdir = skill_dir / "styles" / style
    tmpl = sdir / "template"
    style_md = (sdir / "STYLE.md").read_text(encoding="utf-8")
    ref_script = (tmpl / "script.json").read_text(encoding="utf-8")
    ref_shots = (tmpl / "src/shots.js").read_text(encoding="utf-8")
    kit_parts = []
    for rel in ("src/core/kit.js", "src/core/toon.js", "src/core/world.js", "src/core/props.js", "src/core/lib.js"):
        f = tmpl / rel
        if f.exists():
            kit_parts.append(f"--- {rel} ---\n{f.read_text(encoding='utf-8')[:4500]}")
    return {
        "style_md": style_md,
        "ref_script": ref_script,
        "ref_shots": ref_shots,
        "kit_doc": "\n".join(kit_parts),
    }


def extract_js(raw: str) -> str:
    """Strip markdown fences if Gemini wraps shots.js code."""
    m = re.search(r"```(?:javascript|js)?\s*\n(.*?)```", raw, flags=re.DOTALL | re.IGNORECASE)
    return (m.group(1) if m else raw).strip() + "\n"


def run_checked(cmd: list[str], cwd: Path) -> tuple[bool, str]:
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (p.stdout or "") + ("\n" + p.stderr if p.stderr else "")
    return p.returncode == 0, out.strip()


def generate_story_and_shots(
    project_dir: Path,
    skill_dir: Path,
    topic: str,
    style: str,
    duration_sec: int,
    voice: str,
    model_id: str,
):
    """Generate script.json -> synthesize Hindi voice timing -> generate & verify src/shots.js."""
    from google import genai
    from google.genai import types

    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")

    ctx = load_skill_context(skill_dir, style)
    client = genai.Client(api_key=api_key)

    target_words = 185 if duration_sec >= 55 else 100
    target_lines = 20 if duration_sec >= 55 else 10
    default_music = "bounce" if style == "tall-tale-hindi" else "bed"
    rate = "+12%" if style == "tall-tale-hindi" else "+10%"

    prompt_story = f"""You are a viral Hindi YouTube Shorts writer & director creating a video in style `{style}`.

TOPIC: {topic}
TARGET SPOKEN WORDS: ~{target_words} Hindi words across ~{target_lines} lines (target duration ~{duration_sec} seconds).
MUSIC DEFAULT: {default_music}

Follow these style rules carefully:
{ctx['style_md']}

Reference script style & pacing (`script.json`):
{ctx['ref_script']}

STRICT RULES:
1. Open immediately with a 0-3s hook (NEVER say नमस्कार दोस्तों or आज हम जानेंगे).
2. Write natural conversational Hindi in pure Devanagari.
3. In `"text"`, write ALL numbers as Hindi words (`सौ`, `बीस`, `छह`, `एक सौ तीस`). In `"caps"`, use crisp short chunks split by `|` (keep numbers as digits inside caps, mark key words with `*word`, preserving spoken word order!).
4. Keep sentences flowing smoothly across cuts (only put `।` or `?` or `!` at sentence ends, use commas inside multi-line sentences).
"""

    print(f"[AI 1/2] Generating Hindi story script via {model_id}...", flush=True)
    resp = client.models.generate_content(
        model=model_id,
        contents=prompt_story,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=StoryPlan.model_json_schema(),
        ),
    )
    plan = StoryPlan.model_validate_json(resp.text)

    script_obj = {
        "title": plan.title,
        "voice": voice,
        "rate": rate,
        "pitch": "+0Hz",
        "lead": 0.3,
        "outro": 1.0,
        "gap": 0.2,
        "music": plan.music or default_music,
        "lines": [
            {k: v for k, v in ln.model_dump().items() if v is not None}
            for ln in plan.lines
        ],
    }
    (project_dir / "script.json").write_text(
        json.dumps(script_obj, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    seo_meta = {
        "title": plan.youtube_title[:95],
        "description": plan.youtube_description,
        "tags": plan.youtube_tags[:15],
    }
    (project_dir / "youtube_meta.json").write_text(
        json.dumps(seo_meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("[TTS] Synthesizing Hindi narration & WordBoundary timings...", flush=True)
    ok_vo, vo_out = run_checked([sys.executable, "tools/voice_hi.py", "."], project_dir)
    if not ok_vo:
        raise RuntimeError(f"voice_hi.py failed:\n{vo_out}")
    print(vo_out, flush=True)

    lines_json = (project_dir / "data/lines.json").read_text(encoding="utf-8")
    words_txt = (project_dir / "data/words.txt").read_text(encoding="utf-8")

    prompt_shots = f"""Now write ONLY the complete ES module code for `src/shots.js` matching the EXACT synthesized timings and tokens below.

STYLE: `{style}`
STYLE GUIDE:
{ctx['style_md']}

CORE API HELPERS:
{ctx['kit_doc']}

REFERENCE WORKING `src/shots.js`:
{ctx['ref_shots']}

EXACT GENERATED LINE TIMINGS (`data/lines.json`):
{lines_json}

EXACT AVAILABLE WORDS FOR `Wd('word', lineIdx)` (`data/words.txt`):
{words_txt}

STRICT REQUIREMENTS FOR `src/shots.js`:
- Export `export function buildShots({{'E' if style == 'tall-tale-hindi' else ''}})`.
- Create one shot per line index `0..len(lines)-1` (`cut(0) = 0`, `cut(i) = L(i) - 0.06` or `-0.08`).
- ONLY call `Wd('prefix', lineIdx)` with exact root words that exist on that `lineIdx` in `data/words.txt`!
- Keep `draw(...)` a pure function of `(lt, d, t{', blit' if style == 'tall-tale-hindi' else ''})`: never use `performance.now()` and explicitly position `.at(...)` / `.visible` on EVERY scene character in every shot!
- Never draw objects/labels below `y = 1230` where captions sit, keep 9:16 two-shot spacing tight (`x = ±0.48`), and keep `letterSpacing = '0px'` on any Hindi canvas text.
- Output raw valid JavaScript only (inside ```js ... ```).
"""

    print("[AI 2/2] Writing src/shots.js...", flush=True)
    shots_resp = client.models.generate_content(model=model_id, contents=prompt_shots)
    shots_code = extract_js(shots_resp.text)
    (project_dir / "src/shots.js").write_text(shots_code, encoding="utf-8")

    for attempt in range(4):
        ok_chk, chk_out = run_checked(["node", "tools/capture.mjs", "check"], project_dir)
        if ok_chk and "CHECK OK" in chk_out:
            print(f"[CHECK] capture.mjs CHECK OK (attempt {attempt + 1})", flush=True)
            return seo_meta
        print(f"[CHECK] Attempt {attempt + 1} failed, repairing via Gemini...\n{chk_out[:800]}", flush=True)
        if attempt == 3:
            raise RuntimeError(f"shots.js failed capture.mjs check after retries:\n{chk_out}")
        fix_prompt = (
            f"Your previous `src/shots.js` failed `node tools/capture.mjs check` with:\n{chk_out[:2500]}\n\n"
            f"Fix ONLY the bug(s) in `src/shots.js` (checking `data/words.txt` for any Wd mismatch) and output the full corrected `src/shots.js`:\n"
            f"```js\n{shots_code}\n```"
        )
        fix_resp = client.models.generate_content(model=model_id, contents=fix_prompt)
        shots_code = extract_js(fix_resp.text)
        (project_dir / "src/shots.js").write_text(shots_code, encoding="utf-8")

    return seo_meta
