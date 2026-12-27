// अकबर-बीरबल: एक दीये से पकी खिचड़ी — Tall Tale 3D Indian Historical Showcase
import * as THREE from 'three';
import { ctx, clamp, lerp, seg, eo, eio, eob } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import { camera } from './core/engine.js';
import * as WD from './core/world.js';
import * as PR from './core/props.js';
import { Toon, PROPS } from './core/toon.js';

const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const mix = (a, b, k) => a.clone().lerp(b, k);
const talk = (t, on = 1) => (on ? 0.25 + 0.75 * Math.abs(Math.sin(t * 13)) * (0.6 + 0.4 * Math.sin(t * 5.3)) : 0);
const blink = (t, off = 0) => (((t + off) % 3.3) < 0.12 ? 1 : 0);

// Indian historical character looks using Tall Tale 3D Indian extensions
const LOOK = {
  akbar:  { body: '#A8323B', pattern: 'vest', patCol: '#C9A13B', hat: 'turban', hatCol: '#C93838', band: '#F2C230', neck: 'mala', extra: ['mustache', 'beard'] },
  birbal: { body: '#2C6FA3', hat: 'turban', hatCol: '#E57A35', band: '#F2C230', neck: 'shawl', neckCol: '#E2B33C', extra: ['mustache', 'tilak'] },
  kisan:  { body: '#A38C74', hat: 'pagdi', hatCol: '#D8C7A8', neck: 'shawl', neckCol: '#7A5E48' },
  guard:  { body: '#4F7A52', pattern: 'vest', patCol: '#3A4A3E', hat: 'pagdi', hatCol: '#C93838', extra: ['mustache'] },
};
const person = (k, opts) => new Toon({ ...LOOK[k], extra: [...(LOOK[k].extra || [])] }, opts);

function box(w, h, d, m, x, y, z, parent) {
  const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
  b.position.set(x, y, z); b.castShadow = b.receiveShadow = true;
  if (parent) parent.add(b);
  return b;
}

export function buildShots(E) {
  const S = [], CUES = [], add = (o) => (S.push(o), o), cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.06);
  const cam = camera(36);
  const LOOKS = {
    street: { bloom: 0.16, aperture: 0.0012, maxblur: 0.008 },
    room:   { bloom: 0.28, aperture: 0.001, maxblur: 0.007 },
    night:  { bloom: 0.45, aperture: 0.0012, maxblur: 0.008, warm: -0.05 },
    field:  { bloom: 0.25, aperture: 0.001, maxblur: 0.007 },
  };
  const shoot = (scene, people, from, to, at, at2, k, look, focus) => {
    if (cam.fov !== (look.fov || 36)) { cam.fov = look.fov || 36; cam.updateProjectionMatrix(); }
    cam.position.copy(mix(from, to, k));
    const lookTarget = at2 ? mix(at, at2, k) : at;
    cam.lookAt(lookTarget);
    people.forEach((p) => p.face(cam));
    E.render(scene, cam, { ...look, focus: focus ?? cam.position.distanceTo(lookTarget) });
  };

  // ── SET 1: INDIAN ROYAL BAZAAR COURTYARD (cars: false, Devanagari signs) ───
  const BAZAAR = [
    ['शाही दरबार', '#D4956A', 'brick', '#A8323B'],
    ['वस्त्र बाज़ार', '#E3C16F', 'wood', '#2C6FA3'],
    ['हवेली', '#C9603F', 'brick', '#E2B33C'],
    ['दरबार चौक', '#D8B48A', 'wood', '#A8323B'],
    ['रत्न महल', '#B98ACF', 'brick', '#2E4E3F'],
    ['बाज़ार', '#7FA36A', 'wood', '#D8343F'],
  ];
  const CRT = WD.mainStreet(E, { shops: BAZAAR, people: false, cars: false, dusk: false });
  CRT.sun.key.target.position.set(0, 0, -4); CRT.sun.key.position.set(6, 13, 6);
  const crtAkbar = person('akbar'), crtKisan = person('kisan'), crtGuard = person('guard');
  [crtAkbar, crtKisan, crtGuard].forEach((p) => CRT.scene.add(p.group));
  // Add a few Indian townsfolk along street in pagdis
  const crowd = [[-4.8, -10, 'kisan'], [4.9, -12, 'guard'], [-5.1, -18, 'guard'], [5.0, -22, 'kisan']].map(([x, z, r]) => {
    const p = person(r, { height: 1.7, res: 1.0 }); p.at(x, 0.18, z); CRT.scene.add(p.group); return p;
  });

  // ── SET 2: COLD NIGHT POND + DISTANT PALACE DIYA BEACON ──────────────────
  const PND = WD.meadow(E, { sunset: false, flowers: false, fenceOn: false, treesOn: true });
  WD.sky(PND.scene, { top: '#0B1024', horizon: '#242F4D', ground: '#141B30' });
  PND.sun.key.color.set('#96B8F2'); PND.sun.key.intensity = 1.1; PND.sun.key.position.set(-6, 12, 8);
  const pondM = new THREE.MeshStandardMaterial({ color: '#3978A8', roughness: 0.16, metalness: 0.35, transparent: true, opacity: 0.92 });
  const pond = new THREE.Mesh(new THREE.CircleGeometry(3.4, 48), pondM); pond.rotation.x = -Math.PI / 2; pond.position.set(0, 0.03, -2); pond.receiveShadow = true; PND.scene.add(pond);
  const rim = new THREE.Mesh(new THREE.RingGeometry(3.25, 3.6, 48), WD.mat({ color: '#5A687A' })); rim.rotation.x = -Math.PI / 2; rim.position.set(0, 0.04, -2); PND.scene.add(rim);
  const ripple = new THREE.Mesh(new THREE.RingGeometry(0.34, 0.44, 32), new THREE.MeshBasicMaterial({ color: '#BFE4FF', transparent: true, opacity: 0.55, side: THREE.DoubleSide }));
  ripple.rotation.x = -Math.PI / 2; ripple.position.set(0, 0.05, -2); PND.scene.add(ripple);
  // Distant palace silhouette & tiny diya speck far across valley
  const hillPal = PR.house({ wall: '#6E5B4B', roof: '#3D1E22', door: '#C9A13B', trim: '#8F7A65' });
  hillPal.scale.setScalar(0.55); hillPal.position.set(3.2, 0.1, -34); hillPal.rotation.y = -0.3; PND.scene.add(hillPal);
  const farDiya = new THREE.Mesh(new THREE.SphereGeometry(0.16, 12, 10), new THREE.MeshBasicMaterial({ color: '#FFBA3B', toneMapped: false }));
  farDiya.position.set(3.0, 1.35, -31.8); PND.scene.add(farDiya);
  const farPl = new THREE.PointLight('#FF9E2C', 4, 8); farPl.position.copy(farDiya.position); PND.scene.add(farPl);
  const pndKisan = person('kisan'); pndKisan.tint('#9ECEF5'); pndKisan.blob.visible = false; PND.scene.add(pndKisan.group);

  // ── SET 3: IMPERIAL DURBAR HALL ──────────────────────────────────────────
  const DRB = WD.interior(E, { wall: '#8C2D36', motif: '#C9A13B', floor: '#7A4226', ceiling: '#4A1B1D', signText: 'शाही दरबार', counterOn: false, litter: false, picture: false });
  const carpet = box(2.0, 0.02, 7.5, WD.mat({ color: '#A82630' }), 0, 0.015, -2.5, DRB.scene);
  box(2.15, 0.015, 7.5, WD.mat({ color: '#E2B33C' }), 0, 0.008, -2.5, DRB.scene);
  // Throne podium
  const throneG = new THREE.Group(); throneG.position.set(0, 0, -5.2); DRB.scene.add(throneG);
  box(2.2, 0.35, 1.5, WD.mat({ color: '#C9983A', metalness: 0.35, roughness: 0.4 }), 0, 0.175, 0, throneG);
  box(1.1, 0.55, 0.9, WD.mat({ color: '#E2B33C', metalness: 0.5, roughness: 0.3 }), 0, 0.6, 0, throneG);
  box(1.1, 1.4, 0.2, WD.mat({ color: '#8A242D' }), 0, 1.45, -0.35, throneG);
  const drbAkbar = person('akbar'), drbKisan = person('kisan'), drbBirbal = person('birbal');
  [drbAkbar, drbKisan, drbBirbal].forEach((p) => DRB.scene.add(p.group));

  // ── SET 4: BIRBAL'S BAMBOO KHICHDI YARD ──────────────────────────────────
  const YRD = WD.meadow(E, { sunset: false, flowers: true, fenceOn: true, treesOn: true });
  YRD.sun.key.target.position.set(0, 1, -2); YRD.sun.key.position.set(7, 13, 6);
  const tripG = new THREE.Group(); tripG.position.set(-0.6, 0, -2.4); YRD.scene.add(tripG);
  const woodM = WD.mat({ color: '#8C5B32' }), ropeM = WD.mat({ color: '#D8C28E' }), clayM = WD.mat({ color: '#9E4B32', roughness: 0.7 });
  for (let i = 0; i < 3; i++) {
    const a = i * (Math.PI * 2 / 3);
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 4.4, 10), woodM);
    pole.position.set(Math.cos(a) * 0.75, 2.0, Math.sin(a) * 0.75);
    pole.lookAt(0, 4.1, 0); pole.rotateX(Math.PI / 2); pole.castShadow = true; tripG.add(pole);
  }
  const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.3, 8), ropeM); rope.position.set(0, 3.45, 0); tripG.add(rope);
  const handi = new THREE.Mesh(new THREE.SphereGeometry(0.32, 18, 14), clayM); handi.position.set(0, 2.8, 0); handi.scale.set(1.1, 0.85, 1.1); handi.castShadow = true; tripG.add(handi);
  const rimH = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.24, 0.14, 16), clayM); rimH.position.set(0, 3.08, 0); tripG.add(rimH);
  // Tiny diya on ground directly beneath high hanging handi
  const diyaBase = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.14, 0.08, 16), clayM); diyaBase.position.set(0, 0.04, 0); tripG.add(diyaBase);
  const gFlame = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.22, 10), new THREE.MeshBasicMaterial({ color: '#FF9E2C', toneMapped: false }));
  gFlame.position.set(0, 0.18, 0); tripG.add(gFlame);
  const diyaLight = new THREE.PointLight('#FF9E2C', 4, 3); diyaLight.position.set(0, 0.35, 0); tripG.add(diyaLight);
  const yrdAkbar = person('akbar'), yrdBirbal = person('birbal');
  [yrdAkbar, yrdBirbal].forEach((p) => YRD.scene.add(p.group));

  // ── SHOTS ────────────────────────────────────────────────────────────────
  // 1 · Badshah Akbar announces the weird winter challenge
  { const st = cut(0);
    add({ id: 'S01', at: st, note: 'royal courtyard: Akbar with scroll makes bold proclamation', draw(lt, d, t, blit) {
      crtAkbar.at(0.1, 0, -2.5); crtKisan.at(-0.85, 0, -3.6); crtGuard.at(1.0, 0, -3.3);
      crtAkbar.set({ mood: 'proud', armR: [105, 20], holdR: PROPS.scroll, armL: [35, 20], talk: talk(t), blink: blink(t) });
      crtKisan.set({ mood: 'shock', armL: [20, 40], armR: [20, 40] });
      crtGuard.set({ mood: 'neutral', armL: [10, 10], armR: [10, 10] });
      shoot(CRT.scene, [...crowd, crtAkbar, crtKisan, crtGuard], V3(-0.6, 2.3, 4.4), V3(0.0, 1.55, 1.2), V3(0.1, 1.25, -2.6), null, eio(lt / d), LOOKS.street);
      blit();
    } });
    cue(st + 0.2, 'ding', { gain: 0.7 }); }

  // 2 · Ice cold pond under night sky preview
  { const st = cut(1);
    add({ id: 'S02', at: st, note: 'night winter pond & tiny distant palace diya glow', draw(lt, d, t, blit) {
      pndKisan.group.visible = false; ripple.visible = false;
      farDiya.scale.setScalar(0.9 + 0.2 * Math.sin(lt * 8));
      shoot(PND.scene, [], V3(-1.8, 1.8, 3.6), V3(-0.6, 1.5, 2.2), V3(0.6, 0.85, -8.0), null, eio(lt / d), LOOKS.night);
      blit();
    } });
    cue(st, 'whoosh'); }

  // 3 · 100 gold coins prize
  { const st = cut(2), wc = Wd('अशर्फियां', 2);
    add({ id: 'S03', at: st, note: 'Akbar holds out golden coins bag smugly in full view', draw(lt, d, t, blit) {
      crtAkbar.at(-0.2, 0, -2.5); crtKisan.at(-1.2, 0, -3.8); crtGuard.at(1.05, 0, -3.4);
      crtKisan.set({ mood: 'shock', armL: [20, 40], armR: [20, 40] });
      crtGuard.set({ mood: 'neutral', armL: [10, 10], armR: [10, 10] });
      const lift = eio(clamp(lt / 0.5));
      crtAkbar.set({ mood: t > wc ? 'laugh' : 'smug', armR: [lerp(15, 70, lift), lerp(10, 130, lift)], holdR: PROPS.coinsBag, v: 'c', talk: talk(t), blink: blink(t) });
      shoot(CRT.scene, [...crowd, crtAkbar, crtKisan, crtGuard], V3(0.45, 1.55, 1.4), V3(0.1, 1.48, 0.55), V3(-0.1, 1.25, -2.5), null, eio(lt / d), LOOKS.street);
      blit();
    } });
    cue(st, 'whoosh'); cue(wc, 'sparkle', { dur: 1.0 }); }

  // 4 · Poor farmer shivering in pond all night with distant diya far away
  { const st = cut(3);
    add({ id: 'S04', at: st, note: 'farmer waist-deep in icy pond shivering near tiny distant palace diya', draw(lt, d, t, blit) {
      pndKisan.group.visible = true; ripple.visible = true;
      const shiv = Math.sin(t * 42) * 0.025;
      pndKisan.at(-0.35 + shiv, -0.58, -2.0);
      ripple.position.set(-0.35, 0.05, -2.0); ripple.scale.setScalar(0.9 + 0.1 * Math.sin(t * 14));
      pndKisan.set({ mood: 'worried', armL: [30, 80], armR: [30, 80], sweat: 0.9, look: [0.5, -0.2] });
      farDiya.scale.setScalar(1.0 + 0.25 * Math.sin(t * 9));
      shoot(PND.scene, [pndKisan], V3(-0.8, 1.35, 1.8), V3(-1.2, 1.55, 2.8), V3(0.4, 1.05, -6.0), null, eio(lt / d), LOOKS.night);
      blit();
    } });
    cue(st, 'whoosh'); }

  // 5 · Next morning in Durbar Hall: Akbar refuses reward!
  { const st = cut(4), wb = Wd('दीये', 4);
    add({ id: 'S05', at: st, note: 'Durbar Hall: Akbar on throne accuses peasant standing before him', draw(lt, d, t, blit) {
      drbAkbar.at(0, 0.35, -5.2); drbKisan.at(-0.48, 0, -2.8); drbBirbal.at(0.62, 0, -3.4);
      drbAkbar.set({ mood: t > wb ? 'angry' : 'smug', legs: 'sit', armR: [55, 45], holdR: PROPS.diya, talk: talk(t), blink: blink(t) });
      drbKisan.set({ mood: 'shock', armL: [30, 60], armR: [30, 60] });
      drbBirbal.set({ mood: 'sly', look: [-0.4, 0], armL: [10, 40], armR: [10, 40] });
      shoot(DRB.scene, [drbAkbar, drbKisan, drbBirbal], V3(0.55, 1.65, 2.0), V3(0.2, 1.55, 0.9), V3(0.0, 1.38, -4.0), null, eio(lt / d), LOOKS.room);
      blit();
    } });
    cue(st, 'whoosh'); cue(wb, 'thud', { gain: 0.7 }); }

  // 6 · Reward withheld, peasant cries
  { const st = cut(5);
    add({ id: 'S06', at: st, note: 'close-up on sad peasant weeping in Durbar Hall', draw(lt, d, t, blit) {
      drbAkbar.at(0, 0.35, -5.2); drbKisan.at(-0.35, 0, -2.4); drbBirbal.at(0.95, 0, -3.6);
      drbKisan.set({ mood: 'sad', tears: 1, armL: [40, 80], armR: [40, 80], lean: -4 });
      drbBirbal.set({ mood: 'worried', look: [-0.6, 0.2] });
      shoot(DRB.scene, [drbAkbar, drbKisan, drbBirbal], V3(-0.6, 1.48, 0.2), V3(-0.4, 1.42, -0.35), V3(-0.35, 1.25, -2.4), null, eio(lt / d), LOOKS.room);
      blit();
    } });
    cue(st, 'whoosh'); }

  // 7 · Next day Birbal hangs handi 20 feet high
  { const st = cut(6), wh = Wd('हांडी', 6);
    add({ id: 'S07', at: st, note: 'crane up bamboo tripod showing Birbal & suspended clay handi', draw(lt, d, t, blit) {
      yrdBirbal.at(0.55, 0, -2.0); yrdAkbar.group.visible = false;
      yrdBirbal.set({ mood: 'sly', armL: [130, 15], look: [-0.7, -0.5], talk: talk(t), blink: blink(t) });
      handi.rotation.z = Math.sin(t * 2.2) * 0.05;
      shoot(YRD.scene, [yrdBirbal], V3(0.4, 1.35, 3.8), V3(0.15, 2.35, 2.6), V3(0.0, 1.35, -2.2), V3(-0.35, 2.55, -2.4), eio(lt / d), LOOKS.field);
      blit();
    } });
    cue(st, 'whoosh'); cue(wh, 'boing', { gain: 0.6 }); }

  // 8 · And lights one tiny diya on the ground below
  { const st = cut(7);
    add({ id: 'S08', at: st, note: 'low angle shows glowing ground diya beneath tall tripod and Birbal', draw(lt, d, t, blit) {
      yrdBirbal.at(0.38, 0, -1.7); yrdAkbar.group.visible = false;
      yrdBirbal.set({ mood: 'smug', armL: [35, 35], armR: [10, 10], look: [-0.8, 0.5] });
      gFlame.scale.set(1, 0.9 + 0.25 * Math.sin(t * 14), 1);
      shoot(YRD.scene, [yrdBirbal], V3(-0.6, 1.15, 3.0), V3(-0.15, 1.25, 2.1), V3(-0.2, 0.75, -2.2), V3(-0.15, 1.0, -2.2), eio(lt / d), LOOKS.field);
      blit();
    } });
    cue(st, 'whoosh'); cue(st + 0.3, 'pop', { gain: 0.6 }); }

  // 9 · Akbar laughs: how will khichdi cook from that far?
  { const st = cut(8), wkh = Wd('खिचड़ी', 8);
    add({ id: 'S09', at: st, note: 'two-shot: Akbar laughs pointing up at handi while Birbal smirks', draw(lt, d, t, blit) {
      yrdAkbar.group.visible = true; yrdAkbar.at(-0.48, 0, -1.7); yrdBirbal.at(0.48, 0, -1.85);
      yrdAkbar.set({ mood: 'laugh', lean: -4, armR: [95, 35], look: [0.6, -0.4], bob: Math.sin(lt * 16) * 8 });
      yrdBirbal.set({ mood: 'smug', armL: [10, 20], armR: [10, 20], look: [-0.7, 0] });
      shoot(YRD.scene, [yrdAkbar, yrdBirbal], V3(0.0, 1.65, 3.8), V3(-0.1, 1.58, 3.1), V3(-0.05, 1.35, -1.8), null, eio(lt / d), LOOKS.field);
      blit();
    } });
    cue(st, 'whoosh'); cue(wkh, 'plop', { gain: 0.5 }); }

  // 10 · Birbal smiles: just like one mile away diya warmed the pond!
  { const st = cut(9), wd = Wd('दीये', 9);
    add({ id: 'S10', at: st, note: 'two-shot closeup: Birbal delivers punchline, Akbar shocked!', draw(lt, d, t, blit) {
      yrdAkbar.group.visible = true; yrdAkbar.at(-0.48, 0, -1.7); yrdBirbal.at(0.46, 0, -1.7);
      yrdBirbal.set({ mood: 'proud', armL: [90, 35], talk: talk(t), blink: blink(t), look: [-0.8, 0] });
      yrdAkbar.set({ mood: t > wd ? 'shock' : 'smug', armL: [20, 10], armR: [20, 10], look: [0.8, 0] });
      shoot(YRD.scene, [yrdAkbar, yrdBirbal], V3(0.15, 1.6, 3.5), V3(-0.05, 1.55, 2.95), V3(0.1, 1.35, -1.7), V3(-0.1, 1.35, -1.7), eio(lt / d), LOOKS.field);
      blit();
    } });
    cue(st, 'whoosh'); cue(wd, 'ding', { gain: 0.9 }); }

  // 11 · Akbar speechless, poor farmer wins his gold coins!
  { const st = cut(10), wh = Wd('हक', 10);
    add({ id: 'S11', at: st, note: 'Durbar victory: Akbar, Birbal & jumping farmer with full coins bag', draw(lt, d, t, blit) {
      drbAkbar.at(0, 0.35, -5.2); drbBirbal.at(0.66, 0, -3.2); drbKisan.at(-0.38, 0, -2.7);
      drbAkbar.set({ mood: 'tired', legs: 'sit', armL: [10, 10], armR: [10, 10] });
      drbBirbal.set({ mood: 'happy', armR: [75, 40] });
      drbKisan.set({ mood: t > wh ? 'laugh' : 'happy', legs: t > wh ? 'jump' : 'stand', armL: [65, 130], holdL: PROPS.coinsBag, v: 'win', armR: [75, 45] });
      shoot(DRB.scene, [drbAkbar, drbBirbal, drbKisan], V3(-0.05, 1.55, 2.5), V3(-0.05, 1.5, 1.8), V3(0.05, 1.35, -3.2), null, eio(lt / d), LOOKS.room);
      blit();
    } });
    cue(st, 'whoosh'); cue(wh, 'sparkle', { dur: 1.0 }); }

  return { shots: S, cues: CUES };
}
