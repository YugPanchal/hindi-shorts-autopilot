"""Hindi narration & exact WordBoundary sync using Microsoft Neural TTS (edge-tts, $0).

  python tools/voice_hi.py [project=.]

Reads script.json (voice, rate, pitch, lead, outro, gap, lines), synthesizes each whole sentence
in one pass for natural Hindi prosody, aligns WordBoundary events directly to script tokens, and writes:
  data/narration.wav  (24 kHz mono WAV)
  data/lines.json     (exact start/end per cut line)
  data/words.json     ([{w, line, s, e}]) + data/words.txt
"""
import asyncio
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import edge_tts
import numpy as np
from scipy.io import wavfile

SR = 24000


def norm(w: str) -> str:
    s = unicodedata.normalize("NFC", str(w)).lower()
    return "".join(ch for ch in s if ch.isalnum() or unicodedata.category(ch).startswith(("L", "M", "N")))


def trim(x: np.ndarray, thr: float = 0.006):
    idx = np.where(np.abs(x) > thr * (np.abs(x).max() + 1e-9))[0]
    if not len(idx):
        return x, 0.0
    a = max(0, idx[0] - int(0.015 * SR))
    b = min(len(x), idx[-1] + int(0.03 * SR))
    return x[a:b], a / SR


async def synth_sentence(text: str, voice: str, rate: str, pitch: str, tmp_dir: Path, idx: int):
    raw_mp3 = tmp_dir / f"sent_{idx:02d}.mp3"
    raw_wav = tmp_dir / f"sent_{idx:02d}.wav"
    for attempt in range(3):
        try:
            async def _fetch():
                comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
                ev, aud = [], bytearray()
                async for ch in comm.stream():
                    if ch["type"] == "audio":
                        aud.extend(ch["data"])
                    elif ch["type"] == "WordBoundary":
                        ev.append({
                            "text": ch["text"],
                            "s": ch["offset"] / 1e7,
                            "e": (ch["offset"] + ch["duration"]) / 1e7,
                        })
                return ev, aud
            events, audio = await asyncio.wait_for(_fetch(), timeout=20.0)
            raw_mp3.write_bytes(bytes(audio))
            break
        except Exception:
            if attempt == 2:
                raise
            await asyncio.sleep(1.5 + attempt * 1.5)

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(raw_mp3),
            "-af", "highpass=f=85,equalizer=f=3000:t=q:w=1.2:g=2.0",
            "-ac", "1", "-ar", str(SR), str(raw_wav),
        ],
        check=True,
    )
    sr, pcm = wavfile.read(raw_wav)
    x = pcm.astype(np.float64) / 32768.0
    x_trim, cut_lead = trim(x)
    for ev in events:
        ev["s"] = max(0.0, ev["s"] - cut_lead)
        ev["e"] = max(ev["s"] + 0.04, ev["e"] - cut_lead)
    return x_trim, events


def align_tokens(toks, events, dur_sent):
    a = [norm(w) for w, _ in toks]
    b = [norm(ev["text"]) for ev in events]
    times = [None] * len(a)
    for blk in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            ev = events[blk.b + k]
            times[blk.a + k] = (ev["s"], ev["e"])
    i = 0
    while i < len(a):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(a) and times[j] is None:
            j += 1
        lo = times[i - 1][1] if i > 0 else 0.0
        hi = times[j][0] if j < len(a) else dur_sent
        if hi <= lo:
            hi = lo + 0.08 * (j - i)
        lens = [max(1, len(a[k])) for k in range(i, j)]
        tot = sum(lens)
        c = lo
        for k, l in zip(range(i, j), lens):
            d = (hi - lo) * l / tot
            times[k] = (c, c + d * 0.92)
            c += d
        i = j
    return times


async def _synth_track(proj: Path, S: dict, voice: str, rate: str, pitch: str):
    """Synthesize all lines in batched chunks using a single consistent Hindi neural voice."""
    groups, cur, cur_chars = [], [], 0
    for i, ln in enumerate(S["lines"]):
        txt = ln["text"].strip()
        cur.append(i)
        cur_chars += len(txt)
        explicit_gap = ln.get("gap") is not None or ln.get("break")
        end_sent = bool(re.search(r"[।.?!][\"')]*$", txt))
        if ln.get("break") or i == len(S["lines"]) - 1 or (end_sent and (explicit_gap or cur_chars >= 280)):
            groups.append(cur)
            cur, cur_chars = [], 0

    out_chunks = [np.zeros(int(float(S.get("lead", 0.35)) * SR))]
    t = len(out_chunks[0]) / SR
    lines_out = [None] * len(S["lines"])
    words_out = []

    with tempfile.TemporaryDirectory() as td:
        tmp_dir = Path(td)
        for gi, g in enumerate(groups):
            if gi > 0:
                await asyncio.sleep(0.35)
            sent_text = " ".join(S["lines"][i]["text"].strip() for i in g)
            x, events = await synth_sentence(sent_text, voice, rate, pitch, tmp_dir, gi)
            dur_s = len(x) / SR

            toks = [(w, i) for i in g for w in S["lines"][i]["text"].split() if norm(w)]
            times = align_tokens(toks, events, dur_s)

            # compute line bounds inside sentence from exact word boundaries
            by_line = {i: [] for i in g}
            for (w, i), (ws, we) in zip(toks, times):
                by_line[i].append((w, ws, we))

            for j, i in enumerate(g):
                lws = by_line[i]
                if not lws:
                    a, b = 0.0, dur_s
                else:
                    if j == 0 or not by_line[g[j - 1]]:
                        a = 0.0
                    else:
                        prev_end = by_line[g[j - 1]][-1][2]
                        cur_start = lws[0][1]
                        a = (prev_end + cur_start) / 2 if cur_start >= prev_end else cur_start
                    if j == len(g) - 1 or not by_line[g[j + 1]]:
                        b = dur_s
                    else:
                        cur_end = lws[-1][2]
                        next_start = by_line[g[j + 1]][0][1]
                        b = (cur_end + next_start) / 2 if next_start >= cur_end else cur_end

                lines_out[i] = {
                    "i": i,
                    "text": S["lines"][i]["text"],
                    "start": round(t + a, 3),
                    "end": round(t + b, 3),
                }
                for w, ws, we in lws:
                    s_abs = round(min(max(t + ws, t + a), t + b), 3)
                    e_abs = round(min(max(t + we, s_abs), t + b), 3)
                    words_out.append({"w": w, "line": i, "s": s_abs, "e": e_abs})

                print(f'{i:2d} {lines_out[i]["start"]:6.2f}-{lines_out[i]["end"]:6.2f}  {S["lines"][i]["text"]}', flush=True)

            gap_s = float(S["lines"][g[-1]].get("gap", S.get("gap", 0.24)))
            gap = np.zeros(int(gap_s * SR))
            out_chunks += [x, gap]
            t += (len(x) + len(gap)) / SR

    outro = np.zeros(int(float(S.get("outro", 0.95)) * SR))
    out_chunks.append(outro)
    y = np.concatenate(out_chunks)
    y = y / (np.abs(y).max() + 1e-9) * 0.9

    (proj / "data").mkdir(exist_ok=True)
    wavfile.write(proj / "data/narration.wav", SR, (y * 32767).astype(np.int16))
    dur = len(y) / SR
    (proj / "data/lines.json").write_text(
        json.dumps({"duration": round(dur, 3), "voice": voice, "rate": rate, "lines": lines_out}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    (proj / "data/words.json").write_text(json.dumps(words_out, ensure_ascii=False, indent=1), encoding="utf-8")
    (proj / "data/words.txt").write_text(
        "\n".join(f"{w['s']:7.2f} {w['e']:7.2f}  L{w['line']:<2d} {w['w']}" for w in words_out),
        encoding="utf-8",
    )
    print(f"data/narration.wav ({dur:.2f} s, {voice} {rate}) · {len(words_out)} words synced.")


async def run(proj: Path):
    S = json.loads((proj / "script.json").read_text(encoding="utf-8"))
    voice = S.get("voice", "hi-IN-MadhurNeural")
    rate = S.get("rate", "+10%")
    pitch = S.get("pitch", "+0Hz")
    alt_voice = "hi-IN-SwaraNeural" if voice != "hi-IN-SwaraNeural" else "hi-IN-MadhurNeural"

    for candidate in (voice, alt_voice):
        try:
            await _synth_track(proj, S, candidate, rate, pitch)
            return
        except Exception as exc:
            if candidate == alt_voice:
                raise
            print(f"[VOICE] {candidate} unavailable ({type(exc).__name__}); retrying full track with {alt_voice}...", flush=True)


if __name__ == "__main__":
    p = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    asyncio.run(run(p))
