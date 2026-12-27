// गीता और विज्ञान: गुस्सा 6 सेकंड में दिमाग़ कैसे बंद करता है — Inside Out Hindi Showcase
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, fillAll, circle, rr, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // ── 1 · HOOK: गुस्सा आने पर गलत फैसले क्यों? ───────────────────────────
  {
    const st = cut(0), bad = Wd('गलत', 0) - st;
    add({ id: 'S01', at: st, cam: [540, 800], zoom: 0.14, note: 'room: hero bursts into anger with shock lines',
      draw(lt) {
        K.room();
        const enraged = lt > bad || lt > 0.45;
        const shake = enraged ? Math.sin(lt * 65) * 8 : 0;
        K.man({ x: 540 + shake, y: 1180, s: 1.65, tilak: true, anger: enraged ? 1 : 0, frown: 1,
          arm: K.armPose(K.ARM.down, K.ARM.wave, eo(seg(lt, 0.2, 0.7))),
          armL: K.armPose(K.ARM.down, K.ARM.wave, eo(seg(lt, 0.2, 0.7))),
          eyes: enraged ? 'wide' : 'n', mouth: enraged ? 'angry' : 'o', brow: enraged ? 0.6 : 0 });
        K.shockLines(540 + shake, 600, 310, enraged ? clamp((lt - 0.35) * 4) : 0);
        if (lt > bad) bigText('क्रोध!', 820, 480, 92, C.red, -0.15, eob(seg(lt, bad, bad + 0.18)));
      } });
    cue(st + 0.3, 'boing', { gain: 0.6 }); cue(st + bad, 'slam', { gain: 0.7 });
  }

  // ── 2 · गीता में कृष्ण: क्रोध से बुद्धि नष्ट! ──────────────────────────
  {
    const st = cut(1), krodh = Wd('क्रोध', 1) - st;
    add({ id: 'S02', at: st, cam: [540, 740], zoom: 0.08, note: 'sacred golden Gita book glowing with Sudarshan halo',
      draw(lt, d, t) {
        fillAll('#181F36');
        K.gitaBook(540, lerp(900, 700, eo(seg(lt, 0, 0.5))), 1.45, 1, t);
        K.pill('अध्याय 2 · श्लोक 63', 540, 300, 50, C.ink, C.yellow, eob(seg(lt, 0.15, 0.45)));
        if (lt > krodh) K.pill('क्रोध = बुद्धि नाश', 540, 1100, 54, C.red, C.white, eob(seg(lt, krodh, krodh + 0.25)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'sparkle', { dur: 1.4 });
  }

  // ── 3 · X-RAY: अंदर असल में क्या होता है? ──────────────────────────────
  {
    const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 780], zoom: 0.22, note: 'x-ray hero revealing brain & heart highlights',
      draw(lt, d, t) {
        K.xray(t);
        K.man({ x: 540, y: 1120, s: 1.5, xray: true, eyes: 'wide', mouth: 'o', brow: 0.8, tilak: true });
        // glowing pink brain inside head silhouette
        const pr = 0.5 + 0.5 * Math.sin(lt * 8);
        circle(540, 540, 78 + pr * 12, 'rgba(214,40,57,0.38)');
        K.brain(540, 535, 0.34, 1, 0, t);
        K.heart(570, 910, 0.55, pr);
      } });
    cue(st, 'whoosh'); cue(st + 0.25, 'pop', { gain: 0.6 });
  }

  // ── 4 · AMYGDALA ALARM: दिमाग़ का अलार्म सेंटर ─────────────────────────
  {
    const st = cut(3), al = Wd('अलार्म', 3) - st;
    add({ id: 'S04', at: st, cam: [540, 760], zoom: 0.12, note: 'macro cutaway brain: red amygdala alarm lights up',
      draw(lt, d, t) {
        K.xray(t);
        K.brain(540, 790, 1.75, 1, 0, t);
        const s = eob(seg(lt, 0.15, 0.45));
        K.tag('अमिग्डाला (अलार्म)', 540, 410, 636, 855, 52, lt > al ? s * (1 + 0.05 * Math.sin(lt * 10)) : s);
      } });
    cue(st, 'whoosh'); cue(st + al, 'alarm', { dur: cut(4) - st - al + 0.3 });
  }

  // ── 5 · PREFRONTAL LOCKED: सोचने वाला हिस्सा बंद! ─────────────────────
  {
    const st = cut(4), lk = Wd('बंद', 4) - st;
    add({ id: 'S05', at: st, cam: [540, 740], zoom: 0.1, note: 'brain thinking lobe dims, red warning and LOCKED pill',
      draw(lt, d, t) {
        K.xray(t);
        const k = eo(seg(lt, 0, 0.4));
        K.brain(540, 790, 1.75, 1, k, t);
        const pr = Math.sin(lt * 9) * 0.5 + 0.5;
        K.warning(360, 660, eob(seg(lt, 0.1, 0.35)) * (1 + pr * 0.06));
        if (lt > lk) K.pill('सोचने की शक्ति बंद!', 540, 1130, 56, C.red, C.white, eob(seg(lt, lk, lk + 0.25)));
      } });
    cue(st, 'whoosh'); cue(st + lk, 'slam', { gain: 0.8 });
  }

  // ── 6 · HEART RATE 130+ BPM ─────────────────────────────────────────────
  {
    const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 740], zoom: 0.16, note: 'fast pulsing heart in crimson background + 130+ BPM pill',
      draw(lt) {
        fillAll('#521625');
        const beat = Math.pow(Math.abs(Math.sin(lt * 7.5)), 4);
        circle(540, 700, 320 + beat * 40, 'rgba(214,40,57,0.3)');
        K.heart(540, 700, 2.25, beat);
        const bpm = Math.round(lerp(80, 138, eo(seg(lt, 0, 0.7))));
        K.pill(`${bpm} BPM`, 540, 1080, 68, C.ink, C.yellow, eob(seg(lt, 0.08, 0.3)));
      } });
    cue(st, 'whoosh'); cue(st + 0.25, 'heartbeat'); cue(st + 1.0, 'heartbeat');
  }

  // ── 7 · 6 SECONDS STOPWATCH ─────────────────────────────────────────────
  {
    const st = cut(6), stop = Wd('खो', 6) - st;
    add({ id: 'S07', at: st, cam: [540, 720], zoom: 0.08, note: 'stopwatch ticks up to 6 seconds, red X flash',
      draw(lt) {
        fillAll(C.bg);
        const p = eo(seg(lt, 0, Math.max(0.8, stop)));
        const sec = (p * 6).toFixed(1);
        K.stopwatch(540, 680, 1.18, p * Math.PI * 1.4);
        K.pill(`${sec} सेकंड`, 540, 1110, 60, C.red, C.white, 1);
        if (lt > stop) K.redX(540, 680, lerp(1.5, 0.9, eo(seg(lt, stop, stop + 0.2))), 0.88);
      } });
    cue(st, 'whoosh');
    for (let i = 0; i < 4; i++) cue(st + 0.35 + i * 0.45, 'tock', { gain: 0.5 });
    cue(st + stop, 'slam', { gain: 0.7 });
  }

  // ── 8 · 3 DEEP BREATHS CALM THE ALARM ──────────────────────────────────
  {
    const st = cut(7), calm = Wd('शांत', 7) - st;
    add({ id: 'S08', at: st, cam: [540, 860], zoom: 0.14, note: 'cyan calm breath waves & peaceful breathing hero',
      draw(lt, d, t) {
        K.xray(t);
        K.breathWaves(540, 340, 1.25, t);
        const sw = 0.5 + 0.5 * Math.sin(lt * 3.5);
        K.man({ x: 540, y: 1130, s: 1.42, xray: true, eyes: 'closed', mouth: 'smile', tilak: true, pulse: sw * 0.6,
          arm: K.armPose(K.ARM.down, K.ARM.wave, eo(seg(lt, 0, 0.6))) });
        if (lt > calm) {
          for (let i = 0; i < 6; i++) K.burst(220 + (i % 2) * 640, 460 + Math.floor(i / 2) * 240, 0.9, clamp((lt - calm) * 3));
        }
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'inhale', { dur: 1.2 }); cue(st + calm, 'sparkle', { dur: 1.2 });
  }

  // ── 9 · FINALE: PAUSE FOR 6 SECONDS TO WIN ──────────────────────────────
  {
    const st = cut(8), ruk = Wd('रुकें', 8) - st;
    add({ id: 'S09', at: st, cam: [540, 760], zoom: 0.06, note: 'hero smiles and points up calmly at camera',
      draw(lt) {
        K.room();
        const p = eio(seg(lt, 0, 0.45));
        K.man({ x: 540, y: 1270, s: 1.95, tilak: true,
          arm: K.armPose(K.ARM.down, K.ARM.point, p),
          finger: lt > 0.35 ? Math.sin(lt * 10) * 0.25 : 0,
          mouth: lt > ruk ? 'grin' : 'smile', brow: 0.25 });
      } });
    cue(st, 'whoosh'); cue(st + ruk, 'pop', { gain: 0.7 });
  }

  return { shots: S, cues: CUES };
}
