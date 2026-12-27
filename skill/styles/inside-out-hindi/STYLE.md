# Inside Out Hindi 2D — Visual & Technical Reference (`9:16`)

Clean, punchy, flat-vector `"क्या होता है?"` / Gita-meets-science / body-mind explainers. Flat shaded shapes only (zero blur/gradients), high-contrast colour coding, cyan X-ray skeleton cutaways, macro brain/heart/organ views, fast `2–4 s` cuts with automatic zoom-punch + white cut-flash (`src/main.js`), and bold yellow-highlighted Hindi captions.

Working reference project included at [`./template/`](./template/) (*गीता और विज्ञान: गुस्सा दिमाग़ कैसे बंद करता है*, `33.90 s`, `9` shots). Preview: [`./style-sheet.jpg`](./style-sheet.jpg).

---

## 1. The Look & Colour Rules (`src/core/lib.js` `C`)
Strictly stick to flat vector fills and dark ink outlines—depth comes from crisp darker/lighter tones, never fuzzy shadows or photo textures:
- **Palette:** `bg: '#F4F1EA'` (warm paper), `skin: '#E8B89A'`, `ink: '#1A1A1E'`, `navy: '#0E1A2B'` / `xnavy: '#0B2238'` (X-ray film), `cyan: '#4FD1E8'` (X-ray bones/calm air), `pink: '#E57A8A'` (organs/brain), `red: '#D62839'` (anger, alarm, warning, red X), `yellow: '#FFD43B'` (Gita golden glow, burst rays, caption highlight).
- **One Visual Mode Per Shot:** In X-ray mode (`xray: true`), the entire torso, neck, arms, and legs become skeletal cyan/navy while the head remains solid flat cartoon style (`K.man`).
- **Deterministic Pure-Time `draw(lt, d, t)`:** Never call `performance.now()` or `Date.now()` inside `kit.js` or `shots.js` (e.g., pass `t` into `K.brain(..., t)` and `K.breathWaves(..., t)`). Headless capture steps film time `t` explicitly; wall-clock functions will freeze!
- **Devanagari Typography Rule:** Keep `ctx.letterSpacing = '0px'` everywhere (`captions.js`, `bigText`, `pill`, `calendar`, `gitaBook`). Non-zero letterSpacing breaks Hindi matra ligatures in headless Chromium.
- **Safe Zones:** Keep key characters, labels, and props between `y = 240` and **`y = 1230`** so captions centered at `y = 1410` (`CAP.size = 112`) never collide with art.

---

## 2. Caption Syntax (`src/core/captions.js`)
Every line in `script.json` uses `|` for beats and `*` for **exactly one golden yellow keyword (`#FFD43B`)** per beat:
```json
{
  "text": "श्रीकृष्ण ने गीता में कहा था, क्रोध से बुद्धि नष्ट हो जाती है।",
  "caps": "गीता में *कृष्ण: | *क्रोध से | *बुद्धि नष्ट!"
}
```
Notice how clean Unicode matching allows symbols (`*130+ पार!`, `सिर्फ 6 *सेकंड`) while aligning start timestamps cleanly to the spoken Hindi words via `words.json`.

---

## 3. Component Zoo (`src/core/kit.js`, `import * as K`)

### Hero (`K.man(o)`)
Origin = chest center (`at s: 1`, head top ≈ `-480`, feet ≈ `+620`; good hero close-up: `y = 1180..1290, s = 1.5..1.95`):
- **Arms:** `arm: K.ARM.down | mouth | point | wave | hip`, smooth blend via `K.armPose(a, b, t)`; `armL` mirrors `down | wave | ...`; `finger: rad` shows raised index finger (`Math.sin(lt * 10) * 0.25`).
- **Face & Indian Detail:**
  - `eyes: 'n' | 'wide' | 'closed'`, `mouth: 'smile' | 'smirk' | 'chew' | 'o' | 'flat' | 'grin' | 'angry'`
  - `brow: 0..1`, `smirk: bool`, `frown: bool`, `anger: 0..1` (red cheek flush), `tilak: true` (vermilion forehead tilak!)
  - `xray: true`, `pulse: 0..1` (chest/stomach swell), `holding: (x, y) => ...`, `inside: [x, y, rot]`, `K.foodAt(u)`.

### Indian Spiritual, Mind & Medical Kit
- **`K.gitaBook(x, y, s, glow, t)`** — Sacred crimson-and-gold *Shrimad Bhagavad Gita* book with spinning golden chakra aura.
- **`K.brain(x, y, s, alarm, locked, t)`** — Dual-lobe cutaway brain; `alarm: 0..1` pulses the red *Amygdala* hotspot at `(x + 55*s, y + 36*s)`; `locked: 0..1` dims the prefrontal reasoning lobe grey.
- **`K.breathWaves(x, y, s, t)`** — Flowing horizontal cyan pranayama/calm breath waves.
- **`K.heart(x, y, s, beat)`** · **`K.stomach(x, y, s, pulse)`** · **`K.makeGut()`** · **`K.gutTube(y, t)`** · **`K.gum(...)`** · **`K.chomper(...)`**
- **`K.stopwatch(x, y, s, ang)`** · **`K.calendar(x, y, s, big, small, rot)`** *(Unicode-safe for Hindi labels like `calendar(540, 750, 1, '6', 'सेकंड')`)*.

### UI Badges, Overlays & Backgrounds
- **Graphics:** `K.pill(text, x, y, size, bg, fg, sc)` *(Hindi-safe font)* · `K.tag(text, x, y, tx, ty, size, sc)` *(draws clean leader line + dark pill)* · `K.redX(x, y, s, a)` · `K.warning(x, y, s)` · `K.arrow(...)` · `K.burst(x, y, s, a)` · `K.speedLines(...)` · `K.shockLines(...)` · `bigText(text, x, y, size, fill, rot, sc)`.
- **Backgrounds:** `K.room()` (warm sunlit study room with plant & window) · `K.xray(t)` (navy film grid + sweeping cyan scanner) · `K.insideStomach(t, acid)`.
- *(Remember: `main.js` applies automatic camera zoom-punch `1.13 -> 1.0 + drift` toward `sh.cam`, so draw backgrounds via `fillAll(...)` past `[-300..W+300]` so panning never shows black edges!)*

---

## 4. Worked Hindi Reference (`./template/`)
Inspect [`template/script.json`](./template/script.json) and [`template/src/shots.js`](./template/src/shots.js) for a complete, verified 9-shot Gita + Neuroscience production (`33.90 s` at `hi-IN-MadhurNeural +10%`, `bed` music, `24` synced cues).
