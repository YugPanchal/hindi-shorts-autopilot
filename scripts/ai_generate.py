"""AI & smart-storyboard script + shotlist generator for hindi-shorts-autopilot.

Supports 3 generation paths automatically:
1. Google Gemini API (`GEMINI_API_KEY` or `GOOGLE_API_KEY`, free tier `gemini-3.8-flash`).
2. Any OpenAI-compatible API (`LLM_API_KEY`, optional `LLM_BASE_URL` for Groq / OpenRouter / OpenAI / Ollama).
3. Offline / Unlimited Pasted-Story Storyboard (`raw_story` text -> auto-build animated `script.json` & `src/shots.js` with zero API limits).
"""
import json
import os
import re
import subprocess
import sys
import time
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
    m = re.search(r"```(?:javascript|js)?\s*\n(.*?)```", raw, flags=re.DOTALL | re.IGNORECASE)
    return (m.group(1) if m else raw).strip() + "\n"


def run_checked(cmd: list[str], cwd: Path) -> tuple[bool, str]:
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (p.stdout or "") + ("\n" + p.stderr if p.stderr else "")
    return p.returncode == 0, out.strip()


def _auto_caps(text: str) -> str:
    words = [w for w in text.strip().split() if w]
    chunks = []
    for i in range(0, len(words), 3):
        grp = words[i : i + 3]
        if not grp:
            continue
        best = max(range(len(grp)), key=lambda k: len(grp[k]))
        grp[best] = "*" + grp[best]
        chunks.append(" ".join(grp))
    return " | ".join(chunks) if chunks else ("*" + text[:20])


def build_offline_storyboard(
    project_dir: Path, topic: str, raw_story: str, style: str, voice: str
) -> dict:
    """Compile plain pasted Hindi lines/paragraphs into synchronized script.json + animated src/shots.js without LLM calls."""
    text_src = (raw_story or topic).strip()
    raw_lines = [s.strip() for s in re.split(r"(?<=[।.?!])\s+|\n+", text_src) if s.strip()]
    if len(raw_lines) < 3:
        tl = topic.lower()
        if "अकबर" in topic or "बीरबल" in topic or "akbar" in tl or "birbal" in tl:
            raw_lines = [
                "एक दिन बादशाह अकबर ने दरबार में एक टेढ़ी लकीर खींची,",
                "और बोले इसे बिना छुए और बिना मिटाए छोटा करके दिखाओ!",
                "पूरे दरबार के बड़े-बड़े ज्ञानी सोच में पड़ गए और हार मान ली।",
                "तभी बीरबल मुस्कुराते हुए आगे आए और पेंसिल से उसके बगल में एक बड़ी लकीर खींच दी!",
                "बड़ी लकीर खींचते ही अकबर की लकीर अपने आप छोटी पड़ गई।",
                "सीख यही है दोस्तों किसी की बुराई करके बड़े मत बनो,",
                "अपनी मेहनत और काबिलियत की लकीर इतनी बड़ी करो कि दुनिया देखती रह जाए!",
                "अच्छा लगा हो तो वीडियो को लाइक और सब्सक्राइब जरूर करें।",
            ]
        elif "चाणक्य" in topic or "chanakya" in tl or "दोस्त" in topic:
            raw_lines = [
                "आचार्य चाणक्य कहते हैं इंसान की सबसे बड़ी परीक्षा बुरे समय में होती है।",
                "जब पैसा और ताकत पास होती है तो हर कोई मुस्कुरा कर हाथ मिलाता है,",
                "लेकिन जिस दिन मुश्किल घड़ी आती है असली चेहरे सामने आ जाते हैं।",
                "सच्चा मित्र वही है जो सुख के साथ आपके दुख में भी कंधे से कंधा मिलाकर खड़ा रहे।",
                "मीठे बोलने वाले से ज्यादा हमेशा उसका भरोसा करो जो सच कहे और साथ निभाए।",
                "सीख पसंद आई हो तो अपनों के साथ शेयर जरूर करें।",
            ]
        elif "गुस्से" in topic or "डर" in topic or "तनाव" in topic or "दिमाग" in topic:
            raw_lines = [
                "जब कोई आपको ताना मारे या अचानक गुस्सा आए तो शरीर के अंदर क्या होता है?",
                "दिमाग का खतरा बताने वाला हिस्सा तुरंत अलर्ट हो जाता है और दिल तेज धड़कने लगता है।",
                "यही वजह है कि गुस्से में इंसान अक्सर ऐसे फैसले ले लेता है जिस पर बाद में पछतावा होता है।",
                "भगवद्गीता में श्रीकृष्ण कहते हैं क्रोध से बुद्धि का नाश होता है,",
                "लेकिन तीन गहरी सांस लेते ही दिमाग शांत होता है और कंट्रोल वापस आपके हाथ में आ जाता है।",
                "अगली बार गुस्सा आए तो बस तीन सांस रुककर देखें और अंतर महसूस करें।",
            ]
        else:
            raw_lines = [
                f"क्या आप जानते हैं {topic} से जुड़ी यह अनमोल सीख जीवन बदल सकती है?",
                "भगवद्गीता और हमारे प्राचीन शास्त्र बताते हैं कि शांत मन में ही सबसे बड़ी शक्ति होती है।",
                "अक्सर लोग बाहर खुशियां ढूंढते हैं जबकि असली सुकून हमारे अपने अच्छे कर्मों में छिपा है।",
                "जब इंसान अहंकार छोड़कर पूरी ईमानदारी और प्रेम से अपना कर्तव्य निभाता है,",
                "तो कठिन से कठिन रास्ता भी आसान हो जाता है और ईश्वर का आशीर्वाद मिलता है।",
                "इस सुंदर विचार को अपने परिवार और दोस्तों के साथ जरूर शेयर करें।",
            ]

    lines_obj = [{"text": ln, "caps": _auto_caps(ln)} for ln in raw_lines]
    lines_obj[-1]["gap"] = 0.25
    title = topic[:60].strip() or raw_lines[0][:60]
    default_music = "bounce" if style == "tall-tale-hindi" else "bed"
    script_obj = {
        "title": title,
        "voice": voice,
        "rate": "+12%" if style == "tall-tale-hindi" else "+10%",
        "pitch": "+0Hz",
        "lead": 0.3,
        "outro": 1.0,
        "gap": 0.2,
        "music": default_music,
        "lines": lines_obj,
    }
    (project_dir / "script.json").write_text(json.dumps(script_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    seo_meta = {
        "title": f"{title} #Shorts"[:95],
        "description": f"{title}\n\n#HindiStories #Shorts #MoralStories",
        "tags": ["HindiStories", "MoralStory", "Shorts", "IndianHistory"],
    }
    return _render_offline_from_script(project_dir, script_obj, seo_meta, style)


def _apply_offline_revision(prev_script: dict, notes: str) -> dict:
    """Deterministically apply requested Hindi/English changes to an existing script.json without LLM calls."""
    sc = json.loads(json.dumps(prev_script, ensure_ascii=False))
    nl = notes.lower()
    if any(k in nl or k in notes for k in ("female", "swara", "लड़की", "महिला", "औरत", "स्वर")):
        sc["voice"] = "hi-IN-SwaraNeural"
    elif any(k in nl or k in notes for k in ("male", "madhur", "लड़का", "पुरुष", "मर्द", "मधुर")):
        sc["voice"] = "hi-IN-MadhurNeural"

    if any(k in nl or k in notes for k in ("slow", "धीरे", "धीमी", "धीमे")):
        sc["rate"] = "+2%"
    elif any(k in nl or k in notes for k in ("fast", "तेज", "तेज़")):
        sc["rate"] = "+18%"

    lines = list(sc.get("lines") or [])
    # Strip English/Hindi directive prefixes so only actual spoken phrases remain
    spoken_req = re.sub(
        r"(?i)\b(?:use\s+(?:female|male|swara|madhur)\s+voice|make\s+it\s+(?:slower|faster)|at\s+the\s+(?:end|beginning|start)|(?:and\s+)?add)\b",
        " ",
        notes,
    )
    spoken_req = re.sub(
        r"(?:आवा[जज़]\s*(?:लड़की|महिला|लड़का|पुरुष)\s*की\s*(?:रखें|करें)|अंत\s*में|आखिर\s*में|शुरू\s*में|जोड़ें|लगाएं)",
        " ",
        spoken_req,
    )
    spoken_req = re.sub(r"^\s*(?:और|तथा)\s+", " ", re.sub(r"\s+", " ", spoken_req)).strip(" ,:.-")
    if spoken_req:
        add_parts = [s.strip() for s in re.split(r"(?<=[।.?!])\s+|\n+", spoken_req) if s.strip()]
        new_objs = [{"text": p, "caps": _auto_caps(p)} for p in add_parts]
        if any(k in nl or k in notes for k in ("शुरू", "start", "पहल", "opening", "intro")):
            lines = new_objs + lines
        elif any(k in nl or k in notes for k in ("अंत", "आखिर", "आख़िर", "end", "last", "ending")) and len(lines) >= 2:
            lines = lines[:-1] + new_objs
        elif len(lines) >= 2:
            lines = lines[:-1] + new_objs + [lines[-1]]
        else:
            lines.extend(new_objs)
    if lines:
        lines[-1]["gap"] = 0.25
    sc["lines"] = lines
    return sc


def _render_offline_from_script(project_dir: Path, script_obj: dict, seo_meta: dict, style: str) -> dict:
    """Write script.json + youtube_meta.json, synthesize voice, and generate checked offline src/shots.js."""
    (project_dir / "script.json").write_text(json.dumps(script_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    (project_dir / "youtube_meta.json").write_text(json.dumps(seo_meta, ensure_ascii=False, indent=2), encoding="utf-8")

    ok_vo, vo_out = run_checked([sys.executable, "tools/voice_hi.py", "."], project_dir)
    if not ok_vo:
        raise RuntimeError(f"voice_hi.py failed:\n{vo_out}")
    print(vo_out, flush=True)
    _write_offline_shots_and_check(project_dir, len(script_obj["lines"]), style)
    return seo_meta


def _write_offline_shots_and_check(project_dir: Path, n: int, style: str):
    """Write animated template src/shots.js for `n` synced lines and verify via capture.mjs check."""
    if style == "inside-out-hindi":
        shots_js = f"""// Smart Hindi Storyboard (Inside Out 2D)
import {{ ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, fillAll, circle, bigText }} from './core/lib.js';
import {{ L }} from './core/timing.js';
import * as K from './core/kit.js';

export function buildShots() {{
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {{}}) => CUES.push({{ t: +t.toFixed(3), type, ...o }});
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.06);
  const MODES = ['room_shock', 'gita', 'xray', 'brain', 'heart', 'calm', 'win'];

  for (let i = 0; i < {n}; i++) {{
    const st = cut(i);
    const mode = i === 0 ? 'room_shock' : i === {n - 1} ? 'win' : MODES[(i % (MODES.length - 2)) + 1];
    add({{
      id: 'S' + String(i + 1).padStart(2, '0'),
      at: st,
      cam: [540, 780],
      zoom: i % 2 ? 0.14 : 0.08,
      note: 'auto storyboard shot ' + (i + 1) + ' (' + mode + ')',
      draw(lt, d, t) {{
        if (mode === 'room_shock') {{
          K.room();
          K.man({{ x: 540, y: 1180, s: 1.65, tilak: true, eyes: 'wide', mouth: 'o', brow: 0.9, arm: K.armPose(K.ARM.down, K.ARM.wave, eo(seg(lt, 0, 0.5))) }});
          K.shockLines(540, 600, 310, clamp(lt * 3));
        }} else if (mode === 'gita') {{
          fillAll('#181F36');
          K.gitaBook(540, lerp(850, 690, eo(seg(lt, 0, 0.45))), 1.45, 1, t);
        }} else if (mode === 'xray') {{
          K.xray(t);
          K.man({{ x: 540, y: 1120, s: 1.48, xray: true, eyes: 'wide', mouth: 'o', tilak: true, pulse: 0.4 + 0.4 * Math.sin(lt * 5) }});
          K.brain(540, 535, 0.34, 0.8, 0, t);
        }} else if (mode === 'brain') {{
          K.xray(t);
          K.brain(540, 780, 1.72, 1, lt > d * 0.4 ? 1 : 0, t);
          if (lt > d * 0.4) K.warning(360, 640, eob(seg(lt, d * 0.4, d * 0.4 + 0.25)));
        }} else if (mode === 'heart') {{
          fillAll('#521625');
          const beat = Math.pow(Math.abs(Math.sin(lt * 7.2)), 4);
          circle(540, 700, 310 + beat * 35, 'rgba(214,40,57,0.3)');
          K.heart(540, 700, 2.2, beat);
        }} else if (mode === 'calm') {{
          K.xray(t);
          K.breathWaves(540, 340, 1.25, t);
          K.man({{ x: 540, y: 1130, s: 1.42, xray: true, eyes: 'closed', mouth: 'smile', tilak: true, arm: K.armPose(K.ARM.down, K.ARM.wave, eo(seg(lt, 0, 0.5))) }});
        }} else {{
          K.room();
          K.man({{ x: 540, y: 1260, s: 1.9, tilak: true, arm: K.armPose(K.ARM.down, K.ARM.point, eio(seg(lt, 0, 0.4))), finger: Math.sin(lt * 10) * 0.25, mouth: 'grin' }});
        }}
      }}
    }});
    if (i > 0) cue(st, 'whoosh');
    if (mode === 'gita' || mode === 'win') cue(st + 0.15, 'sparkle', {{ dur: 1.0 }});
    if (mode === 'heart') cue(st + 0.2, 'heartbeat');
    if (mode === 'brain') cue(st + 0.2, 'pop');
  }}
  return {{ shots: S, cues: CUES }};
}}
"""
    else:
        shots_js = f"""// Smart Hindi Storyboard (Tall Tale 3D)
import * as THREE from 'three';
import {{ clamp, lerp, seg, eo, eio }} from './core/lib.js';
import {{ L }} from './core/timing.js';
import {{ camera }} from './core/engine.js';
import * as WD from './core/world.js';
import * as PR from './core/props.js';
import {{ Toon, PROPS }} from './core/toon.js';

const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const mix = (a, b, k) => a.clone().lerp(b, k);
const talk = (t) => 0.25 + 0.75 * Math.abs(Math.sin(t * 13));
const blink = (t) => ((t % 3.3) < 0.12 ? 1 : 0);

const LOOK = {{
  king:   {{ body: '#A8323B', pattern: 'vest', patCol: '#C9A13B', hat: 'turban', hatCol: '#C93838', band: '#F2C230', neck: 'mala', extra: ['mustache', 'beard'] }},
  sage:   {{ body: '#2C6FA3', hat: 'turban', hatCol: '#E57A35', band: '#F2C230', neck: 'shawl', neckCol: '#E2B33C', extra: ['mustache', 'tilak'] }},
  hero:   {{ body: '#7A5A3E', hat: 'pagdi', hatCol: '#D8C7A8', neck: 'shawl', neckCol: '#C9A13B' }},
}};
const person = (k, opts) => new Toon({{ ...LOOK[k], extra: [...(LOOK[k].extra || [])] }}, opts);

export function buildShots(E) {{
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {{}}) => CUES.push({{ t: +t.toFixed(3), type, ...o }});
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.06);
  const cam = camera(36);
  const LOOKS = {{
    street: {{ bloom: 0.16, aperture: 0.0012, maxblur: 0.008 }},
    room:   {{ bloom: 0.28, aperture: 0.001, maxblur: 0.007 }},
    field:  {{ bloom: 0.25, aperture: 0.001, maxblur: 0.007 }},
  }};
  const shoot = (scene, people, from, to, at, k, look) => {{
    cam.position.copy(mix(from, to, k));
    cam.lookAt(at);
    people.forEach((p) => p.face(cam));
    E.render(scene, cam, {{ ...look, focus: cam.position.distanceTo(at) }});
  }};

  const BAZAAR = [['शाही दरबार', '#D4956A', 'brick', '#A8323B'], ['बाज़ार', '#E3C16F', 'wood', '#2C6FA3'], ['हवेली', '#C9603F', 'brick', '#E2B33C']];
  const CRT = WD.mainStreet(E, {{ shops: BAZAAR, people: false, cars: false, dusk: false }});
  const crtK = person('king'), crtS = person('sage'); CRT.scene.add(crtK.group, crtS.group);

  const DRB = WD.interior(E, {{ wall: '#8C2D36', motif: '#C9A13B', floor: '#7A4226', ceiling: '#4A1B1D', signText: 'शाही दरबार', counterOn: false, litter: false }});
  const drbK = person('king'), drbS = person('sage'), drbH = person('hero'); DRB.scene.add(drbK.group, drbS.group, drbH.group);

  const MD = WD.meadow(E, {{ sunset: false, flowers: true, fenceOn: true }});
  const home = PR.house({{ wall: '#E8B87D', roof: '#8A2B2E', door: '#C9A13B' }}); home.position.set(0, 0, -7); MD.scene.add(home);
  const mdS = person('sage'), mdH = person('hero'); MD.scene.add(mdS.group, mdH.group);

  for (let i = 0; i < {n}; i++) {{
    const st = cut(i);
    const kind = i % 3;
    add({{
      id: 'S' + String(i + 1).padStart(2, '0'),
      at: st,
      note: 'tall tale shot ' + (i + 1),
      draw(lt, d, t, blit) {{
        const k = eio(clamp(lt / d));
        if (kind === 0) {{
          crtK.at(-0.45, 0, -2.3); crtS.at(0.45, 0, -2.4);
          crtK.set({{ mood: i === 0 ? 'proud' : 'laugh', armR: [70, 125], holdR: PROPS.scroll, talk: talk(t), blink: blink(t) }});
          crtS.set({{ mood: 'sly', armL: [35, 35], look: [-0.6, 0] }});
          shoot(CRT.scene, [crtK, crtS], V3(0.1, 1.65, 2.2), V3(-0.1, 1.5, 1.1), V3(0, 1.3, -2.3), k, LOOKS.street);
        }} else if (kind === 1) {{
          drbK.at(0, 0, -4.4); drbS.at(0.55, 0, -2.6); drbH.at(-0.5, 0, -2.5);
          drbK.set({{ mood: 'smug', armR: [45, 50], talk: talk(t) }});
          drbS.set({{ mood: 'proud', armL: [65, 125], holdL: PROPS.diya, blink: blink(t) }});
          drbH.set({{ mood: i === {n - 1} ? 'happy' : 'shock', armL: [20, 40], armR: [20, 40] }});
          shoot(DRB.scene, [drbK, drbS, drbH], V3(0.2, 1.6, 1.5), V3(-0.1, 1.5, 0.7), V3(0, 1.3, -3.0), k, LOOKS.room);
        }} else {{
          mdS.at(0.45, 0, -2.0); mdH.at(-0.45, 0, -2.0);
          mdS.set({{ mood: 'happy', armR: [70, 125], holdR: PROPS.coinsBag, talk: talk(t), blink: blink(t) }});
          mdH.set({{ mood: i === {n - 1} ? 'laugh' : 'worried', armL: [30, 30] }});
          shoot(MD.scene, [mdS, mdH], V3(-0.2, 1.6, 2.5), V3(0.1, 1.52, 1.5), V3(0, 1.3, -2.2), k, LOOKS.field);
        }}
        blit();
      }}
    }});
    if (i > 0) cue(st, 'whoosh');
    if (i === {n - 1}) cue(st + 0.2, 'sparkle', {{ dur: 1.0 }});
  }}
  return {{ shots: S, cues: CUES }};
}}
"""
    (project_dir / "src/shots.js").write_text(shots_js, encoding="utf-8")
    ok_chk, chk_out = run_checked(["node", "tools/capture.mjs", "check"], project_dir)
    if not ok_chk or "CHECK OK" not in chk_out:
        raise RuntimeError(f"Offline storyboard failed capture.mjs check:\n{chk_out}")
    print("[STORYBOARD] Offline Hindi storyboard verified CHECK OK", flush=True)


def _call_llm_text(prompt: str, model_id: str, json_schema: dict | None = None) -> str:
    """Call Gemini (with transient 503/429 retry + fallback models) or OpenAI-compatible API."""
    gem_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if gem_key:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=gem_key)
        cfg = (
            types.GenerateContentConfig(response_mime_type="application/json", response_json_schema=json_schema)
            if json_schema
            else None
        )
        models = list(dict.fromkeys([model_id, "gemini-3.8-flash", "gemini-4-hydrogen", "gemini-3.6-flash"]))
        last_err = None
        for mdl in models:
            for attempt in range(2):
                try:
                    resp = client.models.generate_content(model=mdl, contents=prompt, config=cfg)
                    return resp.text
                except Exception as exc:
                    last_err = exc
                    msg = str(exc).upper()
                    if any(code in msg for code in ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "TIMEOUT")):
                        print(f"[AI] {mdl} busy (attempt {attempt + 1}), retrying/switching...", flush=True)
                        time.sleep(3 * (attempt + 1))
                        continue
                    break
        raise RuntimeError(f"Gemini unavailable across {models}: {last_err}")

    oai_key = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY") or os.environ.get("GROQ_API_KEY")
    if oai_key:
        import requests

        base = (os.environ.get("LLM_BASE_URL") or (
            "https://api.groq.com/openai/v1" if os.environ.get("GROQ_API_KEY") else "https://api.openai.com/v1"
        )).rstrip("/")
        mdl = os.environ.get("LLM_MODEL") or (
            "llama-3.3-70b-versatile" if os.environ.get("GROQ_API_KEY") else "gpt-4o-mini"
        )
        payload = {
            "model": mdl,
            "messages": [{"role": "user", "content": prompt}],
        }
        if json_schema:
            payload["response_format"] = {"type": "json_object"}
            payload["messages"][0]["content"] += (
                "\n\nReturn strictly valid JSON with keys: title, youtube_title, youtube_description, youtube_tags, music, lines ([{text, caps, gap?}])."
            )
        r = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {oai_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=90,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    raise RuntimeError("No LLM API key configured (need GEMINI_API_KEY, OPENAI_API_KEY, GROQ_API_KEY, or LLM_API_KEY).")


def generate_story_and_shots(
    project_dir: Path,
    skill_dir: Path,
    topic: str,
    style: str,
    duration_sec: int,
    voice: str,
    model_id: str,
    raw_story: str = "",
    prev_script_path: Path | None = None,
    revision_notes: str = "",
):
    """Generate or revise script.json -> voice timings -> src/shots.js (uses AI or offline storyboard fallback)."""
    has_ai_key = any(os.environ.get(k) for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "LLM_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY"))

    if prev_script_path and prev_script_path.exists():
        prev_script = json.loads(prev_script_path.read_text(encoding="utf-8"))
        if not has_ai_key:
            revised = _apply_offline_revision(prev_script, revision_notes or topic)
            title = revised.get("title") or topic[:60]
            seo_meta = {
                "title": f"{title} #Shorts"[:95],
                "description": f"{title}\n\n#HindiStories #Shorts #MoralStories",
                "tags": ["HindiStories", "MoralStory", "Shorts", "IndianHistory"],
            }
            return _render_offline_from_script(project_dir, revised, seo_meta, style)
    elif raw_story.strip() or not has_ai_key:
        if not has_ai_key and not raw_story.strip():
            print("[INFO] No LLM key set; building offline Hindi storyboard directly from prompt.", flush=True)
        return build_offline_storyboard(project_dir, topic, raw_story, style, voice)

    ctx = load_skill_context(skill_dir, style)
    target_words = 185 if duration_sec >= 55 else 100
    target_lines = 20 if duration_sec >= 55 else 10
    default_music = "bounce" if style == "tall-tale-hindi" else "bed"
    rate = "+12%" if style == "tall-tale-hindi" else "+10%"

    if prev_script_path and prev_script_path.exists():
        prev_json = prev_script_path.read_text(encoding="utf-8")
        prompt_story = f"""You are revising an existing viral Hindi YouTube Shorts script in style `{style}`.

EXISTING `script.json`:
{prev_json}

REQUESTED CHANGES FROM USER:
{revision_notes or topic}

Keep the parts the user liked intact and cleanly apply EVERY requested change (story lines, tone, voice, opening/ending, or Hindi wording).
Follow all Devanagari narration rules (spell numbers as words in `"text"`, crisp `|` chunks with `*word` in `"caps"`).
"""
    else:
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

    print("[AI 1/2] Generating Hindi story script...", flush=True)
    try:
        raw_json = _call_llm_text(prompt_story, model_id, json_schema=StoryPlan.model_json_schema())
        plan = StoryPlan.model_validate_json(raw_json)
    except Exception as exc:
        print(f"[WARN] AI script step failed ({exc}); using offline Hindi storyboard fallback.", flush=True)
        if prev_script_path and prev_script_path.exists():
            revised = _apply_offline_revision(json.loads(prev_script_path.read_text(encoding="utf-8")), revision_notes or topic)
            title = revised.get("title") or topic[:60]
            seo_meta = {
                "title": f"{title} #Shorts"[:95],
                "description": f"{title}\n\n#HindiStories #Shorts #MoralStories",
                "tags": ["HindiStories", "MoralStory", "Shorts", "IndianHistory"],
            }
            return _render_offline_from_script(project_dir, revised, seo_meta, style)
        return build_offline_storyboard(project_dir, topic, raw_story, style, voice)

    script_obj = {
        "title": plan.title,
        "voice": voice,
        "rate": rate,
        "pitch": "+0Hz",
        "lead": 0.3,
        "outro": 1.0,
        "gap": 0.2,
        "music": plan.music or default_music,
        "lines": [{k: v for k, v in ln.model_dump().items() if v is not None} for ln in plan.lines],
    }
    (project_dir / "script.json").write_text(json.dumps(script_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    seo_meta = {
        "title": plan.youtube_title[:95],
        "description": plan.youtube_description,
        "tags": plan.youtube_tags[:15],
    }
    (project_dir / "youtube_meta.json").write_text(json.dumps(seo_meta, ensure_ascii=False, indent=2), encoding="utf-8")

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
- Export `export function buildShots({'E' if style == 'tall-tale-hindi' else ''})`.
- Create one shot per line index `0..len(lines)-1` (`cut(0) = 0`, `cut(i) = L(i) - 0.06` or `-0.08`).
- ONLY call `Wd('prefix', lineIdx)` with exact root words that exist on that `lineIdx` in `data/words.txt`!
- Keep `draw(...)` a pure function of `(lt, d, t{', blit' if style == 'tall-tale-hindi' else ''})`: never use `performance.now()` and explicitly position `.at(...)` / `.visible` on EVERY scene character in every shot!
- Never draw objects/labels below `y = 1230` where captions sit, keep 9:16 two-shot spacing tight (`x = ±0.48`), and keep `letterSpacing = '0px'` on any Hindi canvas text.
- Output raw valid JavaScript only (inside ```js ... ```).
"""

    print("[AI 2/2] Writing src/shots.js...", flush=True)
    try:
        shots_code = extract_js(_call_llm_text(prompt_shots, model_id))
        (project_dir / "src/shots.js").write_text(shots_code, encoding="utf-8")

        for attempt in range(4):
            ok_chk, chk_out = run_checked(["node", "tools/capture.mjs", "check"], project_dir)
            if ok_chk and "CHECK OK" in chk_out:
                print(f"[CHECK] capture.mjs CHECK OK (attempt {attempt + 1})", flush=True)
                return seo_meta
            print(f"[CHECK] Attempt {attempt + 1} failed, repairing via AI...\n{chk_out[:800]}", flush=True)
            if attempt == 3:
                raise RuntimeError(f"shots.js failed capture.mjs check after retries:\n{chk_out}")
            fix_prompt = (
                f"Your previous `src/shots.js` failed `node tools/capture.mjs check` with:\n{chk_out[:2500]}\n\n"
                f"Fix ONLY the bug(s) in `src/shots.js` (checking `data/words.txt` for any Wd mismatch) and output the full corrected `src/shots.js`:\n"
                f"```js\n{shots_code}\n```"
            )
            shots_code = extract_js(_call_llm_text(fix_prompt, model_id))
            (project_dir / "src/shots.js").write_text(shots_code, encoding="utf-8")
    except Exception as exc:
        print(f"[WARN] AI shots step failed ({exc}); rendering with adaptive template shots.", flush=True)
        _write_offline_shots_and_check(project_dir, len(script_obj["lines"]), style)

    return seo_meta
