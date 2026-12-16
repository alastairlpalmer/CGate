import * as THREE from 'three';
import { clay, mesh, at, rot, scl, SPH, CAP, CYL, RBOX, SBOX, taperTube } from './util.js';

export const COATS = {
  bay: { body: '#7b3f22', points: '#211813', mane: '#1d1511', muzzle: '#3a2a22' },
  chestnut: { body: '#a35226', points: '#a35226', mane: '#7c3b1a', muzzle: '#6a3a26' },
  flaxen: { body: '#9e5a2c', points: '#9e5a2c', mane: '#e7cf9e', muzzle: '#6a3a26' },
  grey: { body: '#d3d0ca', points: '#a9a49c', mane: '#8d8780', muzzle: '#6f6862' },
  palomino: { body: '#d6a24e', points: '#d6a24e', mane: '#f3e6c6', muzzle: '#8a6a4a' },
  black: { body: '#2b2521', points: '#1c1816', mane: '#141110', muzzle: '#2a2420' },
  dun: { body: '#c6a275', points: '#2d2218', mane: '#2d2218', muzzle: '#4a3a2c' },
};

// Stylised clay horse. Faces +z. Origin on the ground under the barrel.
export function makeHorse(o = {}) {
  const c = COATS[o.coat ?? 'bay'];
  const bodyM = clay(c.body, { roughness: 0.55 });
  const pointM = clay(c.points, { roughness: 0.55 });
  const maneM = clay(c.mane, { roughness: 0.8 });
  const muzM = clay(c.muzzle, { roughness: 0.6 });
  const hoofM = clay('#2c2622', { roughness: 0.45 });
  const white = clay('#f3efe8', { roughness: 0.6 });
  const eyeM = clay('#120d0b', { roughness: 0.2 });
  const socks = o.socks ?? [];

  const root = new THREE.Group(); root.name = 'horse'; root.rotation.order = 'YXZ';
  const J = {};
  const pivot = at(new THREE.Group(), 0, 0, -0.62); root.add(pivot); J.pivot = pivot;
  const body = at(new THREE.Group(), 0, 0, 0.62); pivot.add(body); J.body = body;

  const full = !o.headOnly;
  const bx = o.tb ? 0.86 : 1; // thoroughbred: narrower body
  // barrel, chest, quarters, withers
  if (full) body.add(at(rot(scl(mesh(CAP(0.36, 0.95, 10, 22), bodyM), 0.92 * bx, 1, 1.12), Math.PI / 2, 0, 0), 0, 1.2, -0.02));
  if (full) body.add(at(scl(mesh(SPH(0.37, 24, 18), bodyM), 0.88 * bx, 1.08, 0.9), 0, 1.2, 0.5));
  if (full) body.add(at(scl(mesh(SPH(0.4, 24, 18), bodyM), 0.96 * bx, 1.02, 1.0), 0, 1.26, -0.55));
  if (full) body.add(at(scl(mesh(SPH(0.2, 16, 12), bodyM), 0.72 * bx, 1, 1.5), 0, 1.43, 0.36));

  // neck
  const neck = at(new THREE.Group(), 0, 1.36, 0.62); body.add(neck); J.neck = neck;
  neck.rotation.x = 0.62;
  neck.add(at(scl(mesh(CYL(0.15, 0.25, 0.85, 22), bodyM), 0.68, 1, 1.05), 0, 0.38, 0));
  neck.add(at(scl(mesh(SPH(0.25, 18, 12), bodyM), 0.68, 0.8, 1.05), 0, -0.02, 0));
  // mane tufts along the crest (local -z side)
  for (let i = 0; i < 9; i++) {
    const y = 0.02 + i * 0.09;
    const r = 0.25 + (0.15 - 0.25) * ((y + 0.045) / 0.85);
    const tuft = mesh(SBOX(0.08, 0.14, 0.11, 0.5), maneM);
    neck.add(rot(at(tuft, 0.03 + (i % 2) * 0.01, y, -r * 1.05 + 0.03), 0.15, 0, 0.18 + (i % 2) * 0.08));
  }

  // head
  const head = at(new THREE.Group(), 0, 0.8, 0.02); neck.add(head); J.head = head;
  head.rotation.x = 0.32; head.scale.setScalar(1.08);
  head.add(at(scl(mesh(SPH(0.15, 20, 16), bodyM), 0.78, 1.0, 1.15), 0, 0, 0.02));
  head.add(at(scl(mesh(SPH(0.12, 16, 12), bodyM), 0.72, 0.85, 1.05), 0, -0.07, 0.0));
  head.add(at(rot(scl(mesh(CYL(0.085, 0.12, 0.42, 18), bodyM), 0.8, 1, 1), Math.PI / 2, 0, 0), 0, 0.005, 0.27));
  head.add(at(scl(mesh(SPH(0.1, 18, 14), muzM), 0.86, 0.86, 1.0), 0, -0.015, 0.48));
  for (const s of [1, -1]) {
    head.add(at(mesh(SPH(0.016, 8, 6), eyeM), 0.04 * s, 0.025, 0.565));
    head.add(at(scl(mesh(SPH(0.03, 12, 10), eyeM), 0.6, 1, 1.1), 0.108 * s, 0.05, 0.07));
    const ear = mesh(new THREE.ConeGeometry(0.045, 0.17, 10), bodyM);
    head.add(rot(at(ear, 0.07 * s, 0.17, -0.07), -0.35, 0, -0.25 * s));
  }
  // forelock
  head.add(rot(at(mesh(RBOX(0.09, 0.05, 0.14, 0.025, 2), maneM), 0, 0.13, 0.05), -0.4, 0, 0));
  if (o.blaze) head.add(rot(at(mesh(RBOX(0.065, 0.014, 0.42, 0.007, 1), white), 0, 0.098, 0.28), 0.085, 0, 0));
  if (o.star) head.add(at(scl(mesh(SPH(0.04, 10, 8), white), 1, 0.3, 1.2), 0, 0.125, 0.1));
  // halter / bridle
  if (o.halter) {
    const hm = clay(o.halter, { roughness: 0.45 });
    head.add(at(scl(mesh(new THREE.TorusGeometry(0.105, 0.014, 6, 24), hm), 0.82, 1, 1), 0, 0.0, 0.36));
    head.add(rot(at(scl(mesh(new THREE.TorusGeometry(0.155, 0.014, 6, 24), hm), 0.82, 1, 1), 0, -0.02, -0.04), 0.25, 0, 0));
    head.add(rot(at(mesh(CYL(0.012, 0.012, 0.36, 6), hm), 0, -0.1, 0.17), Math.PI / 2 - 0.2, 0, 0));
    const ring = at(new THREE.Group(), 0, -0.115, 0.36); head.add(ring); J.ring = ring;
    head.add(at(rot(mesh(new THREE.TorusGeometry(0.022, 0.007, 6, 12), clay('#b8b8b0', { metalness: 0.8, roughness: 0.3 })), 0, Math.PI / 2, 0), 0, -0.115, 0.36));
  }

  // legs
  const mkFront = (s, name) => {
    const g = at(new THREE.Group(), 0.17 * s, 1.08, 0.52); body.add(g); J[name + 'Hip'] = g;
    g.add(at(scl(mesh(SPH(0.11, 14, 12), bodyM), 0.85, 1.4, 1.0), 0, -0.06, 0));
    g.add(at(mesh(CYL(0.105, 0.072, 0.5, 14), bodyM), 0, -0.25, 0));
    const k = at(new THREE.Group(), 0, -0.5, 0); g.add(k); J[name + 'Knee'] = k;
    const sock = socks.includes(name) ? white : pointM;
    k.add(scl(mesh(SPH(0.078, 12, 10), pointM), 0.9, 1, 1.05));
    k.add(at(mesh(CYL(0.056, 0.06, 0.32, 12), sock), 0, -0.17, 0));
    k.add(at(mesh(SPH(0.07, 12, 10), sock), 0, -0.36, 0));
    k.add(at(mesh(CYL(0.052, 0.06, 0.1, 12), sock), 0, -0.43, 0.012));
    k.add(at(mesh(CYL(0.066, 0.082, 0.09, 14), hoofM), 0, -0.515, 0.018));
  };
  const mkHind = (s, name) => {
    const g = at(new THREE.Group(), 0.19 * s, 1.15, -0.62); body.add(g); J[name + 'Hip'] = g;
    g.add(at(scl(mesh(SPH(0.15, 16, 12), bodyM), 0.78, 1.5, 1.05), 0, -0.12, 0.0));
    g.add(rot(at(mesh(CYL(0.115, 0.072, 0.57, 14), bodyM), 0, -0.275, -0.07), 0.25, 0, 0));
    const h = at(new THREE.Group(), 0, -0.55, -0.14); g.add(h); J[name + 'Hock'] = h;
    const sock = socks.includes(name) ? white : pointM;
    h.add(scl(mesh(SPH(0.078, 12, 10), pointM), 0.85, 1.1, 1.25));
    h.add(at(mesh(CYL(0.057, 0.06, 0.34, 12), sock), 0, -0.18, 0));
    h.add(at(mesh(SPH(0.07, 12, 10), sock), 0, -0.38, 0));
    h.add(at(mesh(CYL(0.052, 0.06, 0.1, 12), sock), 0, -0.45, 0.012));
    h.add(at(mesh(CYL(0.066, 0.082, 0.09, 14), hoofM), 0, -0.535, 0.018));
  };
  if (full) { mkFront(1, 'fl'); mkFront(-1, 'fr'); mkHind(1, 'hl'); mkHind(-1, 'hr'); }

  // tail
  if (full) {
  const tail = at(new THREE.Group(), 0, 1.47, -0.92); body.add(tail); J.tail = tail;
  const tp = [new THREE.Vector3(0, 0.02, 0.04), new THREE.Vector3(0, -0.04, -0.09), new THREE.Vector3(0, -0.3, -0.15), new THREE.Vector3(0, -0.62, -0.13), new THREE.Vector3(0, -0.92, -0.08)];
  tail.add(mesh(taperTube(tp, 0.075, 0.14, 24, 14), maneM));
  tail.add(at(scl(mesh(SPH(0.14, 14, 10), maneM), 1, 0.75, 1), 0, -0.92, -0.08));
  for (const s of [1, -1]) tail.add(mesh(taperTube([new THREE.Vector3(0, -0.1, -0.1), new THREE.Vector3(0.04 * s, -0.45, -0.17), new THREE.Vector3(0.07 * s, -0.86, -0.1)], 0.05, 0.08, 16, 10), maneM));
  }

  // tack
  if (o.saddle && full) {
    const pad = clay(o.pad ?? '#2f5d8a', { roughness: 0.8, side: THREE.DoubleSide });
    const leather = clay(o.leather ?? '#5a3420', { roughness: 0.4 });
    const wrap = mesh(new THREE.CylinderGeometry(0.375, 0.375, 0.62, 28, 1, true, Math.PI - 1.15, 2.3), pad);
    body.add(at(rot(scl(wrap, 0.92 * bx, 1, 1.12), Math.PI / 2, 0, 0), 0, 1.2, 0.14));
    if (o.padTrim) {
      const tr = mesh(new THREE.CylinderGeometry(0.378, 0.378, 0.62, 28, 1, true, Math.PI - 1.2, 0.08), clay(o.padTrim, { roughness: 0.7, side: THREE.DoubleSide }));
      const tr2 = tr.clone(); tr2.geometry = new THREE.CylinderGeometry(0.378, 0.378, 0.62, 28, 1, true, Math.PI + 1.12, 0.08);
      for (const t of [tr, tr2]) body.add(at(rot(scl(t, 0.92 * bx, 1, 1.12), Math.PI / 2, 0, 0), 0, 1.2, 0.14));
    }
    const flap = mesh(new THREE.CylinderGeometry(0.385, 0.385, 0.4, 28, 1, true, Math.PI - 0.95, 1.9), clay(o.leather ?? '#5a3420', { roughness: 0.4, side: THREE.DoubleSide }));
    body.add(at(rot(scl(flap, 0.92 * bx, 1, 1.12), Math.PI / 2, 0, 0), 0, 1.2, 0.14));
    body.add(at(mesh(SBOX(0.32, 0.09, 0.46, 0.4), leather), 0, 1.63, 0.12));
    body.add(rot(at(mesh(SBOX(0.3, 0.13, 0.08, 0.4), leather), 0, 1.68, -0.08), -0.2, 0, 0));
    body.add(rot(at(mesh(SBOX(0.2, 0.12, 0.09, 0.4), leather), 0, 1.67, 0.32), 0.25, 0, 0));
    for (const s of [1, -1]) {
      const short = o.shortIrons, ly = short ? 1.42 : 1.27, ll = short ? 0.22 : 0.5, iy = short ? 1.28 : 0.99;
      body.add(at(mesh(RBOX(0.03, ll, 0.012, 0.005, 1), leather), 0.36 * bx * s, ly, 0.16));
      body.add(at(rot(mesh(new THREE.TorusGeometry(0.05, 0.01, 6, 14), clay('#9c9c95', { metalness: 0.8, roughness: 0.3 })), 0, Math.PI / 2, 0), 0.36 * bx * s, iy, 0.16));
    }
    J.seat = at(new THREE.Group(), 0, 1.66, 0.12); body.add(J.seat);
  }
  if (o.rug && full) {
    const rm = clay(o.rug, { roughness: 0.85, side: THREE.DoubleSide });
    const wrap = mesh(new THREE.CylinderGeometry(0.385, 0.385, 1.45, 30, 1, true, Math.PI - 1.9, 3.8), rm);
    body.add(at(rot(scl(wrap, 0.95 * bx, 1, 1.15), Math.PI / 2, 0, 0), 0, 1.22, -0.06));
    const trim = clay(o.rugTrim ?? '#e9e2d0', { roughness: 0.8, side: THREE.DoubleSide });
    for (const z of [-0.78, 0.66]) {
      const t = mesh(new THREE.CylinderGeometry(0.39, 0.39, 0.05, 30, 1, true, Math.PI - 1.9, 3.8), trim);
      body.add(at(rot(scl(t, 0.95 * bx, 1, 1.15), Math.PI / 2, 0, 0), 0, 1.22, z));
    }
  }
  // exercise sheet over the loins (behind the saddle)
  if (o.sheet && full) {
    const sm = clay(o.sheet, { roughness: 0.8, side: THREE.DoubleSide });
    const dome = mesh(new THREE.SphereGeometry(0.43, 28, 12, 0, Math.PI * 2, 0, 1.08), sm);
    body.add(at(scl(dome, 0.98 * bx, 1.04, 1.28), 0, 1.23, -0.5));
    if (o.sheetTrim) {
      const band = mesh(new THREE.SphereGeometry(0.434, 28, 2, 0, Math.PI * 2, 1.0, 0.1), clay(o.sheetTrim, { roughness: 0.7, side: THREE.DoubleSide }));
      body.add(at(scl(band, 0.98 * bx, 1.04, 1.28), 0, 1.23, -0.5));
    }
  }

  if (o.scale) root.scale.setScalar(o.scale);
  root.userData.J = J;
  root.userData.opts = o;
  root.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
  root.userData.horse = true; // style.js calms the coat colours more
  return root;
}

// pose keys: neck, head, tail (vec3), pitch (number), lift (number),
// flHip, flKnee, frHip, frKnee, hlHip, hlHock, hrHip, hrHock (x angles)
export function poseHorse(h, p) {
  const J = h.userData.J;
  if (p.neck !== undefined) J.neck.rotation.x = p.neck;
  if (p.neckY !== undefined) J.neck.rotation.y = p.neckY;
  if (p.head !== undefined) J.head.rotation.x = p.head;
  if (p.headY !== undefined) J.head.rotation.y = p.headY;
  if (p.headZ !== undefined) J.head.rotation.z = p.headZ;
  if (p.tail) J.tail.rotation.set(...p.tail);
  if (p.pitch !== undefined) J.pivot.rotation.x = p.pitch;
  if (p.lift !== undefined) J.pivot.position.y = p.lift;
  for (const k of ['flHip', 'flKnee', 'frHip', 'frKnee', 'hlHip', 'hlHock', 'hrHip', 'hrHock']) {
    if (p[k] !== undefined) J[k].rotation.x = p[k];
  }
  return h;
}

export const HPOSES = {
  stand: { neck: 0.62, head: 0.32, tail: [0.12, 0, 0] },
  alert: { neck: 0.35, head: 0.55, tail: [0.2, 0, 0] },
  graze: { neck: 2.15, head: -0.45, pitch: 0.04, flHip: -0.1, frHip: 0.12, tail: [0.08, 0, 0] },
  // stubborn: legs braced forward, head high, leaning back
  balk: { neck: 0.2, head: 0.6, pitch: 0.07, lift: -0.04, flHip: -0.42, frHip: -0.35, flKnee: 0.05, frKnee: 0.05, hlHip: -0.18, hrHip: -0.12, hlHock: 0.1, hrHock: 0.1, tail: [0.5, 0, 0.2] },
  // front left hoof held up for the farrier
  shoe: { neck: 0.7, head: 0.4, flHip: 0.35, flKnee: 1.9, tail: [0.1, 0, 0] },
  rest: { neck: 0.8, head: 0.5, hrHip: -0.05, hrHock: -0.25, tail: [0.05, 0, 0] },
};

// procedural gait. type 'walk' | 'trot' | 'canter'
export function gait(h, t, type = 'walk') {
  const J = h.userData.J;
  const TAU = Math.PI * 2;
  let offs, amp, kneeAmp, bob, pitchAmp;
  if (type === 'gallop') { offs = { hl: 0, hr: 0.12, fl: 0.45, fr: 0.57 }; amp = 0.78; kneeAmp = 1.6; bob = 0.1; pitchAmp = 0.05; }
  else if (type === 'canter') { offs = { hr: 0, hl: 0.33, fr: 0.33, fl: 0.6 }; amp = 0.55; kneeAmp = 1.3; bob = 0.08; pitchAmp = 0.07; }
  else if (type === 'trot') { offs = { hl: 0, fr: 0, hr: 0.5, fl: 0.5 }; amp = 0.42; kneeAmp = 1.1; bob = 0.04; pitchAmp = 0.0; }
  else { offs = { hl: 0, fl: 0.25, hr: 0.5, fr: 0.75 }; amp = 0.3; kneeAmp = 0.8; bob = 0.015; pitchAmp = 0.0; }
  for (const leg of ['fl', 'fr', 'hl', 'hr']) {
    const ph = (t + offs[leg]) * TAU;
    const swing = Math.sin(ph);
    const lift = Math.max(0, Math.cos(ph));
    const front = leg[0] === 'f';
    J[leg + 'Hip'].rotation.x = -swing * amp * (front ? 1 : 0.8);
    if (front) J[leg + 'Knee'].rotation.x = lift * kneeAmp;
    else J[leg + 'Hock'].rotation.x = -lift * kneeAmp * 0.8;
  }
  J.pivot.position.y = Math.abs(Math.sin(t * TAU)) * bob - bob * 0.5;
  J.pivot.rotation.x = Math.sin(t * TAU) * pitchAmp;
  if (type === 'gallop') { J.neck.rotation.x = 0.9 + Math.sin(t * TAU) * 0.1; J.head.rotation.x = 0.45; }
  else J.neck.rotation.x = 0.55 + Math.sin(t * TAU * 2) * (type === 'walk' ? 0.05 : 0.08);
  J.tail.rotation.x = type === 'gallop' ? 0.72 : type === 'canter' ? 0.55 : 0.2;
}
