# Tall Tale Hindi 3D — Visual & Technical Reference (`9:16`)

Expressive ink-outlined 2D cartoon people (`Toon`) living and acting inside sunny, dusk, or moonlit 3D Three.js worlds with painted canvas textures, depth of field (`BokehPass`), subtle bloom, and bouncy comedic/storytelling soundtracks.

Working reference project included at [`./template/`](./template/) (*अकबर-बीरबल: एक दीये से पकी खिचड़ी*, `36.67 s`, `11` shots). Preview: [`./style-sheet.jpg`](./style-sheet.jpg).

---

## 1. Visual Rules & Cinematography
1. **People are 2D Cut-Outs, Sets are Real 3D:** Never build 3D characters; never flatten buildings into 2D backdrops. Every `Toon` casts real shadows onto the 3D ground and automatically turns toward the camera via `people.forEach(p => p.face(cam))`.
2. **Every Shot Must Be Pure Function of Time `t`:** Inside `draw(lt, d, t, blit)`:
   - Explicitly position (`.at(x, y, z)` or `.group.visible = false`) **every character added to that scene** inside **every shot**!
   - *Pitfall avoided:* If `S01` places `guard` at `(1, 0, -3.3)` and `S03` omits `guard.at(...)`, random-time captures (`capture.mjs frames` or non-linear scrubbing) will leave `guard` standing at default `(0, 0, 0)` blocking the camera lens!
3. **Narrow `9:16` Portrait Camera Width Math:**
   - At `fov = 36`, vertical span is `0.65 × distance`, while **horizontal span is only `0.36 × distance`**.
   - At `z = -1.7` with camera at `z = +3.1` (`dist = 4.8 m`), visible horizontal width is only `~1.7 m` (`x = -0.85 .. +0.85`). Keep two-shot characters at `x = ±0.45..0.55`, NOT `±1.3`!
4. **Canvas-Bound Elbow Math for Held Props (`512×1024` Toon Plane):**
   - Each `Toon` torso center sits at `bx = 256` inside a `512` px canvas (`~0.9 m` wide in world).
   - Straight extended arms (`armR: [95, 25]`) push the hand out to `x ≈ 490..520`, slicing wide props (`coinsBag`, `scroll`) against the transparent cutout plane border!
   - **Rule:** When holding props sideways/upward (`holdR` / `holdL`), curl the elbow inward over the shoulder (`armR: [70, 130]` or `armL: [65, 130]`, so `a1 + a2 ≈ 195°–200°`). This places props cleanly around `x = 112..400` inside `512` with zero clipping and never blocks faces behind them.
5. **Camera Always Moves:** Lerp camera position (`mix(from, to, eio(lt / d))`) and/or focus target smoothly on every shot. Keep `24 fps` (`FPS=24`) for crisp cinematic look and fast rendering.
6. **Captions:** Single clean chunk centered at `y = 1340`, `NotoSansDevanagari-ExtraBold` (`HindiSans`, `size: 88`, `letterSpacing: '0px'`), white with thick black outline (`#0B0B10`) and soft drop shadow. Short pops (`1.5–3.5 s` cuts).

---

## 2. Indian `Toon` Customization (`src/core/toon.js`)

```js
const HERO = {
  body: '#A8323B',               // sherwani / kurta color
  pattern: 'vest',               // 'plain' | 'check' | 'stripes' | 'overalls' | 'vest' | 'apron'
  patCol: '#C9A13B',
  hat: 'turban',                 // Indian: 'turban' (royal w/ kalgi plume) | 'pagdi' (simple cloth turban)
                                 // Western: 'none' | 'cap' | 'bowler' | 'boater' | 'beanie' | 'visor' | 'tophat' | 'bun' | 'flower' | 'bow'
  hatCol: '#C93838',
  band: '#F2C230',
  kalgi: true,                   // false omits royal plume on 'turban'
  neck: 'mala',                  // Indian: 'mala' (beaded necklace) | 'shawl' (draped angavastram/dupatta)
                                 // Other: 'none' | 'bowtie' | 'tie' | 'scarf' | 'collar'
  neckCol: '#E2B33C',
  extra: ['mustache', 'beard', 'tilak'], // Also supports: 'glasses', 'monocle', 'blush', 'freckles', 'pencil'
  kid: false,                    // true for child proportions
};
```

### Runtime Pose State (`actor.set({ ... })`)
- **`mood`:** `'neutral' | 'smug' | 'happy' | 'laugh' | 'shock' | 'worried' | 'angry' | 'sad' | 'sly' | 'proud' | 'tired' | 'dizzy'`
- **Expressive Helpers:** `talk: 0..1` (`0.25 + 0.75 * abs(sin(t*13))`), `blink: 0..1` (`(t % 3.3) < 0.12 ? 1 : 0`), `sweat: 0..1`, `tears: 0..1`, `look: [dx, dy]` (`-1..1`), `lean` (deg), `bob` (px), `flip` (mirror horizontally).
- **Legs & Motion:** `legs: 'stand' | 'walk' | 'run' | 'sit' | 'jump'`, `phase` (walk radians).
- **Held Props (`holdR` / `holdL`):**
  - Indian additions: `PROPS.scroll`, `PROPS.coinsBag`, `PROPS.diya`
  - Original props: `PROPS.book('TEXT', open)`, `PROPS.paper('TITLE')`, `PROPS.letters`, `PROPS.key`, `PROPS.cup`, `PROPS.purse`, `PROPS.sign('TEXT', col)`, `PROPS.cash(n)`, `PROPS.rubberStamp`
  - *(Note: pass a changing `v: 'tag'` in `.set()` whenever changing parameterized prop arguments so `Toon.set()` dirty-checks and redraws.)*
- **Water / Shadow Tweaks:** Hide `actor.blob.visible = false` when wading waist-deep in ponds (`pndKisan.at(x, -0.58, z)`), and use `.tint('#9ECEF5')` for moonlight/cold atmosphere.

---

## 3. 3D Worlds & Props (`src/core/world.js`, `src/core/props.js`)

All building signs and street facades automatically support **`HindiBold`** (`NotoSansDevanagari-Bold`) with `letterSpacing = '0px'`.

- **`WD.mainStreet(E, { shops, people: false, cars: false, dusk })`:** Pass custom Indian Hindi shop pairs like `['शाही दरबार', '#D4956A', 'brick', '#A8323B']` and set `cars: false` for timeless ancient/historical settings.
- **`WD.interior(E, { wall, motif, floor, ceiling, signText: 'शाही दरबार', counterOn: false, litter: false, view })`:** Instant throne hall, chamber, or hut; add custom 3D throne boxes & red carpets cleanly via `new THREE.BoxGeometry(...)`.
- **`WD.meadow(E, { sunset, flowers, fenceOn, treesOn })`:** Village fields, forests, ashram clearings, riverside banks. Override sky via `WD.sky(scene, { top, horizon, ground })` + `scene.sun.key` for moonlit night scenes.
- **`PR.house`, `PR.signpost([['काशी', 'r']])`, `PR.platformScale`, `PR.train`, `PR.rails`, `PR.desk`, `PR.parcel`:** Ready 3D architectural elements; pair with simple `CylinderGeometry` / `SphereGeometry` / `ConeGeometry` + `PointLight` meshes inside `shots.js` for custom Indian props (earthen pots, glowing diyas, bamboo tripods, thrones, stone pillars).

---

## 4. Worked Hindi Reference (`./template/`)
Inspect [`template/script.json`](./template/script.json) and [`template/src/shots.js`](./template/src/shots.js) for a complete, verified 11-shot Akbar–Birbal production (`36.67 s` at `hi-IN-MadhurNeural +12%`, `bounce` music, `18` synced cues).
