import * as THREE from 'three';
import { clay, mesh, at, rot, scl, SPH, CAP, CYL, RBOX, SBOX, rand, rr, setSeed, taperTube } from './util.js';
import { signTexture } from './textures.js';

const pipeM = () => clay('#8d969c', { roughness: 0.4, metalness: 0.55 });
const woodM = () => clay('#7a5236', { roughness: 0.8 });

// pipe fence along a polyline of [x,z] points
export function pipeFence(pts, { h = 1.45, rails = 3, spacing = 2.6, closed = false } = {}) {
  const g = new THREE.Group();
  const m = pipeM();
  const P = closed ? [...pts, pts[0]] : pts;
  const up = new THREE.Vector3(0, 1, 0);
  for (let i = 0; i < P.length - 1; i++) {
    const [x0, z0] = P[i], [x1, z1] = P[i + 1];
    const len = Math.hypot(x1 - x0, z1 - z0);
    const n = Math.max(1, Math.round(len / spacing));
    for (let k = 0; k < n; k++) {
      const t = k / n;
      g.add(at(mesh(CYL(0.05, 0.05, h + 0.05, 10), m), x0 + (x1 - x0) * t, (h + 0.05) / 2, z0 + (z1 - z0) * t));
      g.add(at(mesh(SPH(0.058, 10, 8), m), x0 + (x1 - x0) * t, h + 0.05, z0 + (z1 - z0) * t));
    }
    const ang = Math.atan2(x1 - x0, z1 - z0);
    for (let r = 0; r < rails; r++) {
      const y = h - r * (h - 0.35) / Math.max(1, rails - 1);
      const rail = mesh(CYL(0.032, 0.032, len, 8), m);
      rail.rotation.set(Math.PI / 2, 0, 0);
      const holder = new THREE.Group(); holder.add(rail);
      holder.position.set((x0 + x1) / 2, y, (z0 + z1) / 2); holder.rotation.y = ang;
      g.add(holder);
    }
  }
  if (!closed) { const [x, z] = P[P.length - 1]; g.add(at(mesh(CYL(0.05, 0.05, h + 0.05, 10), m), x, (h + 0.05) / 2, z)); g.add(at(mesh(SPH(0.058, 10, 8), m), x, h + 0.05, z)); }
  return g;
}

// wooden hitching rail
export function hitchRail(len = 3) {
  const g = new THREE.Group(); const m = woodM();
  for (const x of [-len / 2, len / 2]) g.add(at(mesh(RBOX(0.16, 1.15, 0.16, 0.03, 1), m), x, 0.575, 0));
  g.add(at(rot(mesh(CYL(0.065, 0.065, len + 0.3, 10), m), 0, 0, Math.PI / 2), 0, 1.08, 0));
  return g;
}

export function hayBale(color = '#d9b45a') {
  const g = new THREE.Group();
  g.add(mesh(RBOX(1.0, 0.42, 0.5, 0.07, 2), clay(color, { roughness: 0.95 })));
  for (const x of [-0.25, 0.25]) g.add(at(mesh(RBOX(0.025, 0.44, 0.52, 0.01, 1), clay('#c0392b', { roughness: 0.6 })), x, 0, 0));
  return g;
}

export function wheelbarrow(load = 'hay') {
  const g = new THREE.Group();
  const tub = mesh(new THREE.CylinderGeometry(0.42, 0.28, 0.32, 4, 1, true), clay('#4F7270', { roughness: 0.45, metalness: 0.2, side: THREE.DoubleSide }));
  tub.rotation.y = Math.PI / 4; tub.scale.set(1, 1, 1.4);
  g.add(at(tub, 0, 0.55, 0));
  g.add(at(rot(scl(mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.01, 4), clay('#4F7270')), 1, 1, 1.4), 0, Math.PI / 4, 0), 0, 0.395, 0));
  if (load === 'hay') g.add(at(scl(mesh(SPH(0.36, 14, 10), clay('#d8b65f', { roughness: 1 })), 1, 0.45, 1.25), 0, 0.68, 0));
  else if (load === 'muck') g.add(at(scl(mesh(SPH(0.36, 14, 10), clay('#6b4a2e', { roughness: 1 })), 1, 0.45, 1.25), 0, 0.68, 0));
  const w = mesh(new THREE.TorusGeometry(0.15, 0.055, 8, 18), clay('#222', { roughness: 0.7 }));
  w.rotation.y = Math.PI / 2; g.add(at(w, 0, 0.2, 0.62));
  for (const s of [1, -1]) {
    g.add(rot(at(mesh(CYL(0.025, 0.025, 1.5, 8), clay('#4a4a4a', { metalness: 0.5, roughness: 0.4 })), 0.22 * s, 0.42, -0.1), Math.PI / 2 - 0.25, 0, 0));
    g.add(at(mesh(CAP(0.035, 0.12), clay('#222')), 0.22 * s, 0.24, -0.78));
    g.add(at(mesh(CYL(0.02, 0.02, 0.28, 6), clay('#4a4a4a')), 0.2 * s, 0.16, -0.3));
  }
  return g;
}

export function propaneTank() {
  const g = new THREE.Group();
  const m = clay('#4F7270', { roughness: 0.35, metalness: 0.2 });
  g.add(at(rot(mesh(CAP(0.36, 0.9, 10, 20), m), 0, 0, Math.PI / 2), 0, 0.62, 0));
  for (const x of [-0.4, 0.4]) g.add(at(mesh(RBOX(0.12, 0.3, 0.4, 0.02, 1), clay('#555')), x, 0.15, 0));
  g.add(at(mesh(CYL(0.12, 0.14, 0.14, 12), clay('#ccc', { metalness: 0.6, roughness: 0.3 })), 0, 1.02, 0));
  return g;
}

export function trough(len = 1.8) {
  const g = new THREE.Group();
  const m = clay('#9aa4aa', { roughness: 0.35, metalness: 0.55, side: THREE.DoubleSide });
  const t = mesh(new THREE.CylinderGeometry(0.4, 0.4, len, 20, 1, true, Math.PI / 2, Math.PI), m);
  t.rotation.z = Math.PI / 2; g.add(at(t, 0, 0.52, 0));
  for (const x of [-len / 2, len / 2]) { const e = mesh(new THREE.CircleGeometry(0.4, 20, Math.PI, Math.PI), m); e.rotation.y = Math.PI / 2; g.add(at(e, x, 0.52, 0)); }
  const water = mesh(new THREE.PlaneGeometry(len - 0.02, 0.7), clay('#5fa8c8', { roughness: 0.05, metalness: 0.1 }));
  water.rotation.x = -Math.PI / 2; g.add(at(water, 0, 0.45, 0));
  for (const x of [-len / 2 + 0.2, len / 2 - 0.2]) g.add(at(mesh(RBOX(0.1, 0.2, 0.6, 0.02, 1), clay('#555')), x, 0.1, 0));
  return g;
}

export function bucket(color = '#2e86de') {
  const g = new THREE.Group();
  g.add(at(mesh(new THREE.CylinderGeometry(0.15, 0.12, 0.3, 16), clay(color, { roughness: 0.4 })), 0, 0.15, 0));
  const h = mesh(new THREE.TorusGeometry(0.15, 0.008, 6, 16, Math.PI), clay('#999', { metalness: 0.6 }));
  g.add(at(h, 0, 0.3, 0));
  return g;
}

export function toolbox() {
  const g = new THREE.Group(); g.name = 'toolbox';
  g.add(at(mesh(RBOX(0.62, 0.28, 0.3, 0.03, 2), clay('#b7322b', { roughness: 0.35, metalness: 0.2 })), 0, 0.14, 0));
  g.add(at(mesh(RBOX(0.3, 0.05, 0.05, 0.02, 1), clay('#222')), 0, 0.31, 0));
  return g;
}

export function anvil() {
  const g = new THREE.Group(); g.name = 'anvil';
  g.add(at(mesh(CYL(0.2, 0.24, 0.55, 12), woodM()), 0, 0.275, 0));
  const m = clay('#3b3f44', { roughness: 0.35, metalness: 0.7 });
  g.add(at(mesh(RBOX(0.22, 0.16, 0.44, 0.02, 1), m), 0, 0.63, 0));
  g.add(at(rot(mesh(new THREE.ConeGeometry(0.08, 0.22, 10), m), Math.PI / 2, 0, 0), 0, 0.66, 0.32));
  return g;
}

export function mountingBlock() {
  const g = new THREE.Group(); const m = clay('#4f6f8f', { roughness: 0.6 });
  g.add(at(mesh(RBOX(0.7, 0.22, 0.6, 0.04, 2), m), 0, 0.11, 0));
  g.add(at(mesh(RBOX(0.7, 0.22, 0.32, 0.04, 2), m), 0, 0.33, -0.14));
  return g;
}

export function juniper(s = 1) {
  const g = new THREE.Group();
  const cols = ['#51685a', '#5b7463', '#4a6152', '#66806c'];
  const n = 5 + Math.floor(rand() * 4);
  for (let i = 0; i < n; i++) {
    const r = rr(0.35, 0.6) * s;
    const b = mesh(new THREE.IcosahedronGeometry(r, 1), clay(cols[i % cols.length], { roughness: 0.9, flat: true }));
    b.position.set(rr(-0.5, 0.5) * s, r * 0.8 + rr(0, 0.35) * s, rr(-0.5, 0.5) * s);
    b.rotation.set(rand() * 3, rand() * 3, 0);
    g.add(b);
  }
  return g;
}

export function tree(s = 1) {
  const g = new THREE.Group();
  g.add(at(mesh(CYL(0.12 * s, 0.2 * s, 1.8 * s, 10), clay('#6b4a33', { roughness: 0.9 })), 0, 0.9 * s, 0));
  const cols = ['#5c7a62', '#66846b', '#53705a'];
  for (let i = 0; i < 7; i++) {
    const r = rr(0.6, 0.95) * s;
    const b = mesh(new THREE.IcosahedronGeometry(r, 1), clay(cols[i % 3], { roughness: 0.9, flat: true }));
    b.position.set(rr(-0.7, 0.7) * s, (2.1 + rr(-0.2, 1.0)) * s, rr(-0.7, 0.7) * s);
    g.add(b);
  }
  return g;
}

export function signPost(text, { w = 1.3, h = 0.5, post = 1.5, bg, fg, border } = {}) {
  const g = new THREE.Group();
  g.add(at(mesh(CYL(0.04, 0.04, post + h / 2, 8), clay('#777', { metalness: 0.5, roughness: 0.4 })), 0, (post + h / 2) / 2, 0));
  const tex = signTexture(text, { w: 512, h: Math.round(512 * h / w), font: `bold ${Math.round(300 * h / w)}px Arial, Helvetica, sans-serif`, bg, fg, border });
  const face = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.6 });
  const back = clay('#e8e4da');
  const b = mesh(new THREE.BoxGeometry(w, h, 0.04), [back, back, back, back, face, back]);
  g.add(at(b, 0, post, 0.03));
  return g;
}

// enclosed horse trailer with ramp down (faces +z: ramp at -z end)
export function trailer() {
  const g = new THREE.Group();
  const body = clay('#eceae4', { roughness: 0.35, metalness: 0.15 });
  const trim = clay('#5c6770', { roughness: 0.4, metalness: 0.4 });
  g.add(at(mesh(SBOX(2.1, 2.25, 4.2, 0.22), body), 0, 1.6, 0));
  g.add(at(mesh(SBOX(2.14, 0.22, 4.24, 0.22), trim), 0, 1.05, 0));
  for (const z of [-0.8, 0.8]) {
    const w = mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.26, 20), clay('#222', { roughness: 0.7 }));
    w.rotation.z = Math.PI / 2;
    for (const x of [-1.04, 1.04]) g.add(at(w.clone(), x, 0.36, z));
  }
  for (const x of [-1.07, 1.07]) for (const z of [-0.8, 0.8]) g.add(at(mesh(CYL(0.16, 0.16, 0.05, 14), clay('#bbb', { metalness: 0.7, roughness: 0.3 })), x, 0.36, z).rotateZ(Math.PI / 2));
  // windows
  for (const x of [-1.06, 1.06]) for (const z of [-0.9, 0.9]) g.add(at(mesh(RBOX(0.05, 0.45, 0.85, 0.05, 2), clay('#2b3a44', { roughness: 0.1, metalness: 0.3 })), x, 2.05, z));
  // ramp (hinged at the back, down to the ground)
  const ramp = mesh(new THREE.BoxGeometry(1.8, 0.08, 1.9), clay('#6e7a82', { roughness: 0.6, metalness: 0.3 }));
  const hinge = new THREE.Group(); hinge.position.set(0, 0.72, -2.08); hinge.add(at(ramp, 0, 0, -0.95));
  hinge.rotation.x = -Math.asin(0.68 / 1.9); g.add(hinge);
  // dark opening
  g.add(at(mesh(new THREE.BoxGeometry(1.7, 1.85, 0.05), clay('#16120f', { roughness: 0.9 })), 0, 1.68, -2.09));
  // hitch
  g.add(at(rot(mesh(new THREE.ConeGeometry(0.3, 1.3, 4), trim), Math.PI / 2, 0, 0), 0, 0.6, 2.6));
  g.add(at(mesh(CYL(0.05, 0.05, 0.6, 8), trim), 0, 0.3, 3.0));
  return g;
}

// compact tractor with front bale fork (faces +z)
export function tractor() {
  const g = new THREE.Group();
  const red = clay('#c0392b', { roughness: 0.4, metalness: 0.15 });
  const dark = clay('#2a2a2a', { roughness: 0.7 });
  g.add(at(mesh(SBOX(0.9, 0.75, 1.6, 0.3), red), 0, 0.95, 0.35));
  g.add(at(mesh(SBOX(0.8, 0.45, 0.9, 0.3), red), 0, 1.0, -0.55));
  g.add(at(mesh(SBOX(0.55, 0.12, 0.5, 0.35), dark), 0, 1.3, -0.55));
  g.add(at(mesh(SBOX(0.45, 0.4, 0.1, 0.35), dark), 0, 1.5, -0.8));
  g.add(at(rot(mesh(CYL(0.05, 0.05, 0.7, 8), dark), 0, 0, 0), 0.3, 1.6, 0.7));
  g.add(at(rot(mesh(new THREE.TorusGeometry(0.16, 0.02, 6, 16), dark), -1.0, 0, 0), 0, 1.45, -0.25));
  const tyre = clay('#1e1e1e', { roughness: 0.8 }), rim = clay('#e2c24a', { roughness: 0.4, metalness: 0.3 });
  for (const s of [1, -1]) {
    const b = mesh(new THREE.TorusGeometry(0.48, 0.2, 10, 22), tyre); b.rotation.y = Math.PI / 2; g.add(at(b, 0.62 * s, 0.68, -0.6));
    g.add(at(rot(mesh(CYL(0.36, 0.36, 0.3, 18), rim), 0, 0, Math.PI / 2), 0.62 * s, 0.68, -0.6));
    const f = mesh(new THREE.TorusGeometry(0.28, 0.12, 8, 18), tyre); f.rotation.y = Math.PI / 2; g.add(at(f, 0.55 * s, 0.4, 0.95));
    g.add(at(rot(mesh(CYL(0.2, 0.2, 0.2, 14), rim), 0, 0, Math.PI / 2), 0.55 * s, 0.4, 0.95));
    g.add(rot(at(mesh(RBOX(0.08, 0.08, 1.3, 0.02, 1), red), 0.5 * s, 1.05, 1.2), 0.45, 0, 0));
  }
  // fork + bale
  g.add(at(mesh(RBOX(1.1, 0.6, 0.06, 0.02, 1), dark), 0, 0.55, 1.75));
  for (const x of [-0.35, 0.35]) g.add(at(mesh(RBOX(0.06, 0.05, 0.8, 0.01, 1), dark), x, 0.3, 2.1));
  const bale = mesh(new THREE.CylinderGeometry(0.62, 0.62, 1.1, 24), clay('#d8b55c', { roughness: 0.95 }));
  bale.rotation.z = Math.PI / 2; g.add(at(bale, 0, 0.95, 2.35));
  return g;
}

// open-front hay shed with metal roof
export function hayShed(w = 5, d = 3.4, h = 2.8) {
  const g = new THREE.Group();
  const postM = clay('#cdb595', { roughness: 0.6 });
  for (const x of [-w / 2, w / 2]) for (const z of [-d / 2, d / 2]) g.add(at(mesh(RBOX(0.16, h, 0.16, 0.02, 1), postM), x, h / 2, z));
  const roof = new THREE.Group();
  roof.add(mesh(new THREE.BoxGeometry(w + 0.6, 0.08, d + 0.8), clay('#7f8d96', { roughness: 0.42, metalness: 0.35 })));
  const n = Math.floor((w + 0.6) / 0.42);
  for (let i = 0; i < n; i++) roof.add(at(mesh(new THREE.BoxGeometry(0.035, 0.05, d + 0.8), clay('#8f9da6', { roughness: 0.38, metalness: 0.4 })), -(w + 0.6) / 2 + 0.21 + i * 0.42, 0.06, 0));
  roof.position.set(0, h + 0.15, 0); roof.rotation.x = -0.12;
  g.add(roof);
  // back wall
  g.add(at(mesh(RBOX(w, h - 0.2, 0.08, 0.02, 1), clay('#c9ab83', { roughness: 0.8 })), 0, (h - 0.2) / 2, -d / 2));
  return g;
}

export function cloud(s = 1, seed = 1) {
  setSeed(seed);
  const g = new THREE.Group();
  const m = clay('#ffffff', { roughness: 1, emissive: '#dfe9f2', emissiveIntensity: 0.35 });
  // a row of puffs, biggest in the middle, flat-ish bottom
  const n = 7;
  for (let i = 0; i < n; i++) {
    const u = (i / (n - 1)) * 2 - 1;
    const r = (1.55 - Math.abs(u) * 0.8 + rr(-0.15, 0.15)) * s;
    const b = mesh(SPH(r, 20, 14), m, { cast: false, receive: false });
    b.position.set(u * 2.6 * s + rr(-0.2, 0.2) * s, r * 0.55, rr(-0.6, 0.6) * s);
    b.scale.y = 0.8;
    g.add(b);
  }
  for (let i = 0; i < 3; i++) {
    const r = rr(0.9, 1.3) * s;
    const b = mesh(SPH(r, 18, 12), m, { cast: false, receive: false });
    b.position.set(rr(-1.2, 1.2) * s, r * 0.9 + 0.6 * s, rr(-0.4, 0.4) * s);
    g.add(b);
  }
  g.userData.noAO = true;
  g.traverse((o) => { o.userData.noAO = true; });
  return g;
}

// dog (faces +z)
export function dog(color = '#2b2420', patch = '#f1ece4') {
  const g = new THREE.Group();
  const m = clay(color, { roughness: 0.6 }), w = clay(patch, { roughness: 0.6 });
  g.add(at(rot(scl(mesh(CAP(0.14, 0.38, 6, 14), m), 1, 1, 1), Math.PI / 2, 0, 0), 0, 0.45, 0));
  g.add(at(scl(mesh(SPH(0.13, 14, 10), w), 0.9, 1, 0.9), 0, 0.46, 0.22));
  const head = at(new THREE.Group(), 0, 0.64, 0.33); g.add(head);
  head.add(scl(mesh(SPH(0.12, 14, 10), m), 0.9, 0.9, 1));
  head.add(at(scl(mesh(SPH(0.07, 12, 8), w), 0.9, 0.8, 1.2), 0, -0.03, 0.12));
  head.add(at(mesh(SPH(0.025, 8, 6), clay('#111')), 0, -0.01, 0.21));
  for (const s of [1, -1]) {
    head.add(at(mesh(SPH(0.018, 8, 6), clay('#111')), 0.05 * s, 0.035, 0.1));
    head.add(rot(at(scl(mesh(SPH(0.06, 10, 8), m), 0.5, 1, 0.8), 0.08 * s, 0.09, -0.02), 0, 0, 0.5 * s));
  }
  for (const [x, z] of [[0.08, 0.2], [-0.08, 0.2], [0.08, -0.2], [-0.08, -0.2]]) g.add(at(mesh(CAP(0.04, 0.26, 4, 8), z > 0 ? w : m), x, 0.18, z));
  g.add(rot(at(mesh(CAP(0.03, 0.25, 4, 8), m), 0, 0.6, -0.3), -0.8, 0, 0));
  g.userData.head = head;
  return g;
}

// generic rope between two world points with a sag
export function ropeGeo(a, b, sag = 0.25, r = 0.018) {
  const mid = a.clone().lerp(b, 0.5); mid.y -= sag;
  const p1 = a.clone().lerp(mid, 0.5); p1.y -= sag * 0.35;
  const p2 = b.clone().lerp(mid, 0.5); p2.y -= sag * 0.35;
  return taperTube([a, p1, mid, p2, b], r, r, 24, 6);
}

// ======================================================
// racing additions
// ======================================================

// mechanical horse walker: rubber ring, rail, centre tower and a rotating arm set (userData.spin)
export function horseWalker(r = 4.2, { bays = 4, rail = '#2f4446', floor = '#3d3a36' } = {}) {
  const g = new THREE.Group();
  const railM = clay(rail, { roughness: 0.45, metalness: 0.3 });
  const ringGeo = new THREE.RingGeometry(r - 1.35, r + 0.2, 72, 1); ringGeo.rotateX(-Math.PI / 2);
  g.add(at(mesh(ringGeo, clay(floor, { roughness: 0.95 }), { cast: false }), 0, 0.02, 0));
  const padGeo = new THREE.CircleGeometry(r - 1.35, 48); padGeo.rotateX(-Math.PI / 2);
  g.add(at(mesh(padGeo, clay('#c9c3b5', { roughness: 0.9 }), { cast: false }), 0, 0.02, 0));
  // outer rail with an entry gap
  const n = 28, gap = 1;
  for (let i = 0; i < n; i++) {
    if (i === gap) continue;
    const a0 = (i / n) * Math.PI * 2, a1 = ((i + 1) / n) * Math.PI * 2;
    const p0 = [Math.cos(a0) * (r + 0.25), Math.sin(a0) * (r + 0.25)], p1 = [Math.cos(a1) * (r + 0.25), Math.sin(a1) * (r + 0.25)];
    if (i !== gap + 1) g.add(at(mesh(CYL(0.045, 0.05, 1.3, 8), railM), p0[0], 0.65, p0[1]));
    const len = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
    for (const y of [0.62, 1.25]) {
      const b = mesh(CYL(0.03, 0.03, len, 6), railM);
      const h = new THREE.Group(); h.add(rot(b, 0, 0, Math.PI / 2));
      h.position.set((p0[0] + p1[0]) / 2, y, (p0[1] + p1[1]) / 2); h.rotation.y = -Math.atan2(p1[1] - p0[1], p1[0] - p0[0]);
      g.add(h);
    }
  }
  // centre tower
  g.add(at(mesh(CYL(0.22, 0.28, 2.9, 16), clay('#e9e6df', { roughness: 0.5 })), 0, 1.45, 0));
  g.add(at(mesh(CYL(0.55, 0.55, 0.35, 20), railM), 0, 2.95, 0));
  g.add(at(mesh(new THREE.ConeGeometry(0.85, 0.45, 20), clay('#1E4A4C', { roughness: 0.5 })), 0, 3.35, 0));
  // rotating arms with hanging partitions
  const spin = new THREE.Group(); g.add(spin);
  for (let i = 0; i < bays; i++) {
    const a = (i / bays) * Math.PI * 2;
    const arm = new THREE.Group(); arm.rotation.y = -a; spin.add(arm);
    arm.add(at(rot(mesh(CYL(0.04, 0.04, r - 0.3, 6), railM), 0, 0, Math.PI / 2), (r - 0.3) / 2 + 0.25, 2.75, 0));
    const x0 = r - 1.3, x1 = r - 0.05;
    for (const x of [x0, x1]) arm.add(at(mesh(CYL(0.025, 0.025, 2.1, 6), railM), x, 1.7, 0));
    for (const y of [0.65, 1.3, 2.0]) arm.add(at(rot(mesh(CYL(0.022, 0.022, x1 - x0, 6), railM), 0, 0, Math.PI / 2), (x0 + x1) / 2, y, 0));
  }
  g.userData.spin = spin;
  return g;
}

// white plastic running rail along a polyline [[x,z],...]
export function runningRail(pts, { h = 1.05, spacing = 2.4, color = '#f7f7f2' } = {}) {
  const g = new THREE.Group();
  const m = clay(color, { roughness: 0.35 });
  for (let i = 0; i < pts.length - 1; i++) {
    const [x0, z0] = pts[i], [x1, z1] = pts[i + 1];
    const len = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.round(len / spacing));
    for (let k = 0; k <= n; k++) g.add(at(mesh(CYL(0.035, 0.04, h, 8), m), x0 + (x1 - x0) * k / n, h / 2, z0 + (z1 - z0) * k / n));
    const bar = mesh(CYL(0.055, 0.055, len, 10), m);
    const hd = new THREE.Group(); hd.add(rot(bar, 0, 0, Math.PI / 2));
    hd.position.set((x0 + x1) / 2, h, (z0 + z1) / 2); hd.rotation.y = -Math.atan2(z1 - z0, x1 - x0);
    g.add(hd);
  }
  return g;
}

// furlong marker: tall white post with a round board
export function furlongPost(color = '#f7f7f2', ring = '#1E4A4C') {
  const g = new THREE.Group();
  g.add(at(mesh(CYL(0.04, 0.05, 1.7, 8), clay(color, { roughness: 0.4 })), 0, 0.85, 0));
  g.add(at(rot(mesh(CYL(0.2, 0.2, 0.04, 20), clay(color, { roughness: 0.4 })), Math.PI / 2, 0, 0), 0, 1.75, 0));
  g.add(at(rot(mesh(new THREE.TorusGeometry(0.17, 0.025, 6, 20), clay(ring, { roughness: 0.5 })), 0, 0, 0), 0, 1.75, 0.025));
  return g;
}

// racing horsebox lorry (faces +z, cab at +z end)
export function horsebox(body = '#1E4A4C', stripe = '#D9C393') {
  const g = new THREE.Group();
  const bm = clay(body, { roughness: 0.45 });
  const white = clay('#c9cec9', { roughness: 0.85 });
  const glass = clay('#1d2a30', { roughness: 0.15, metalness: 0.3 });
  const tyre = clay('#1b1b1b', { roughness: 0.6 });
  const hub = clay('#a9aaa6', { roughness: 0.3, metalness: 0.6 });
  // box
  g.add(at(mesh(RBOX(2.4, 2.5, 5.6, 0.18, 3), bm), 0, 2.05, -1.0));
  g.add(at(mesh(RBOX(2.42, 0.12, 5.4, 0.05, 2), clay(stripe, { roughness: 0.4 })), 0, 1.55, -1.0));
  g.add(at(mesh(RBOX(2.3, 0.1, 5.5, 0.05, 2), white), 0, 3.32, -1.0));
  for (const s of [1, -1]) for (const z of [-2.6, -1.4]) g.add(at(mesh(RBOX(0.04, 0.42, 0.8, 0.03, 1), glass), 1.2 * s, 2.7, z));
  // cab
  g.add(at(mesh(RBOX(2.36, 2.2, 1.9, 0.22, 3), bm), 0, 1.75, 2.75));
  g.add(at(mesh(RBOX(2.2, 0.08, 1.7, 0.04, 1), white), 0, 2.86, 2.75));
  g.add(at(mesh(RBOX(2.2, 0.8, 0.05, 0.04, 1), glass), 0, 2.3, 3.71));
  for (const s of [1, -1]) g.add(at(mesh(RBOX(0.04, 0.7, 1.0, 0.04, 1), glass), 1.18 * s, 2.3, 2.8));
  g.add(at(mesh(RBOX(2.38, 0.14, 1.92, 0.05, 2), clay(stripe, { roughness: 0.4 })), 0, 1.3, 2.75));
  g.add(at(mesh(RBOX(2.3, 0.35, 0.12, 0.04, 1), clay('#2a2a2a', { roughness: 0.5 })), 0, 0.75, 3.7));
  // chassis + wheels
  g.add(at(mesh(RBOX(1.8, 0.3, 7.6, 0.05, 1), clay('#2a2a2a', { roughness: 0.6 })), 0, 0.62, -0.2));
  for (const z of [2.6, -2.0, -3.1]) for (const s of [1, -1]) {
    g.add(at(rot(mesh(CYL(0.5, 0.5, 0.36, 20), tyre), 0, 0, Math.PI / 2), 1.0 * s, 0.5, z));
    g.add(at(rot(mesh(CYL(0.24, 0.24, 0.38, 14), hub), 0, 0, Math.PI / 2), 1.0 * s, 0.5, z));
  }
  return g;
}

// clipped hedge along a straight line
export function hedge(len = 4, h = 0.9, d = 0.8, color = '#56705c') {
  const g = new THREE.Group();
  const m = clay(color, { roughness: 0.95 });
  g.add(at(mesh(RBOX(len, h, d, 0.3, 3), m), 0, h / 2, 0));
  return g;
}

// round, tidy tree (yard/parkland)
export function roundTree(s = 1, color = '#5c7a62') {
  const g = new THREE.Group();
  g.add(at(mesh(CYL(0.13 * s, 0.2 * s, 1.9 * s, 10), clay('#6b4a33', { roughness: 0.9 })), 0, 0.95 * s, 0));
  const m = clay(color, { roughness: 0.9, flat: true });
  g.add(at(scl(mesh(new THREE.IcosahedronGeometry(1.35 * s, 2), m), 1, 1.1, 1), 0, 2.9 * s, 0));
  g.add(at(mesh(new THREE.IcosahedronGeometry(0.8 * s, 1), m), 0.7 * s, 2.5 * s, 0.4 * s));
  return g;
}

// binoculars (attach to a head, eyepieces at origin, looking +z)
export function binoculars() {
  const g = new THREE.Group();
  const m = clay('#1e1e1e', { roughness: 0.4 });
  for (const s of [1, -1]) g.add(at(rot(mesh(CYL(0.032, 0.036, 0.15, 12), m), Math.PI / 2, 0, 0), 0.04 * s, 0, 0.075));
  g.add(at(mesh(RBOX(0.05, 0.03, 0.06, 0.01, 1), m), 0, 0, 0.07));
  return g;
}

// concrete wash bay with a tap post and a coiled hose
export function washBay(w = 3.2, d = 4.2) {
  const g = new THREE.Group();
  g.add(at(mesh(RBOX(w, 0.08, d, 0.03, 1), clay('#cfcac0', { roughness: 0.6 }), { cast: false }), 0, 0.04, 0));
  g.add(at(mesh(RBOX(w - 0.3, 0.012, 0.12, 0.004, 1), clay('#6d6a64', { roughness: 0.5 }), { cast: false }), 0, 0.085, -d / 2 + 0.3));
  g.add(at(mesh(RBOX(0.16, 1.1, 0.16, 0.03, 1), clay('#e9e6df', { roughness: 0.5 })), -w / 2 + 0.2, 0.55, -d / 2 + 0.2));
  g.add(at(rot(mesh(new THREE.TorusGeometry(0.2, 0.035, 8, 20), clay('#4F7270', { roughness: 0.5 })), 0, Math.PI / 2, 0), -w / 2 + 0.3, 0.75, -d / 2 + 0.2));
  return g;
}

// ---------------- office ----------------
// laptop: keyboard toward +z, screen faces +z. Real size (34 cm wide); scale up for a big one.
export function laptop(screenTex, { body = '#cfd3d6', open = 0.28 } = {}) {
  const g = new THREE.Group();
  const al = clay(body, { roughness: 0.35, metalness: 0.25 });
  g.add(at(mesh(RBOX(0.34, 0.018, 0.24, 0.008, 1), al), 0, 0.009, 0));
  g.add(at(mesh(RBOX(0.3, 0.002, 0.1, 0.001, 1), clay('#2a2f2e', { roughness: 0.6 }), { cast: false }), 0, 0.0185, -0.035));
  const lid = new THREE.Group(); lid.position.set(0, 0.018, -0.115); lid.rotation.x = -open;
  lid.add(at(mesh(RBOX(0.34, 0.22, 0.01, 0.008, 1), al), 0, 0.11, -0.005));
  const bez = new THREE.Mesh(new THREE.PlaneGeometry(0.33, 0.21), clay('#141918', { roughness: 0.3 }));
  bez.position.set(0, 0.11, 0.0005); lid.add(bez);
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(0.31, 0.19), new THREE.MeshBasicMaterial({ map: screenTex, toneMapped: false }));
  scr.position.set(0, 0.112, 0.001); scr.userData.noAO = true; lid.add(scr);
  g.add(lid);
  g.userData.screen = scr; g.userData.lid = lid;
  return g;
}

// office chair: person sits facing +z, back rest at -z
export function officeChair(color = '#28595A') {
  const g = new THREE.Group();
  const m = clay(color, { roughness: 0.65 }), dark = clay('#2a2f2d', { roughness: 0.4 });
  g.add(at(mesh(RBOX(0.5, 0.08, 0.48, 0.035, 2), m), 0, 0.44, 0));
  g.add(at(rot(mesh(RBOX(0.46, 0.5, 0.07, 0.035, 2), m), -0.12, 0, 0), 0, 0.8, -0.28));
  g.add(at(mesh(CYL(0.03, 0.03, 0.34, 8), dark), 0, 0.24, 0));
  for (let i = 0; i < 5; i++) {
    const a = (i / 5) * Math.PI * 2;
    const leg = mesh(RBOX(0.05, 0.035, 0.3, 0.012, 1), dark); leg.position.set(Math.sin(a) * 0.15, 0.06, Math.cos(a) * 0.15); leg.rotation.y = a; g.add(leg);
    g.add(at(mesh(SPH(0.032, 8, 6), dark), Math.sin(a) * 0.29, 0.03, Math.cos(a) * 0.29));
  }
  return g;
}

// bench desk along x with a felt divider down the middle
export function benchDesk(len = 6.2, depth = 1.6, { top = '#f7f7f4', leg = '#1E4A4C', felt = '#4F7270' } = {}) {
  const g = new THREE.Group();
  g.add(at(mesh(RBOX(len, 0.05, depth, 0.02, 1), clay(top, { roughness: 0.5 })), 0, 0.725, 0));
  const lm = clay(leg, { roughness: 0.5 });
  for (const x of [-len / 2 + 0.15, 0, len / 2 - 0.15]) {
    g.add(at(mesh(RBOX(0.06, 0.7, 0.06, 0.015, 1), lm), x, 0.35, depth / 2 - 0.12));
    g.add(at(mesh(RBOX(0.06, 0.7, 0.06, 0.015, 1), lm), x, 0.35, -depth / 2 + 0.12));
    g.add(at(mesh(RBOX(0.05, 0.05, depth - 0.2, 0.012, 1), lm), x, 0.68, 0));
  }
  g.add(at(mesh(RBOX(len - 0.3, 0.32, 0.04, 0.015, 1), clay(felt, { roughness: 0.95 })), 0, 0.91, 0));
  return g;
}

// mobile whiteboard on a stand, front faces +z
export function whiteboard(tex) {
  const g = new THREE.Group();
  const frame = clay('#c9ced1', { roughness: 0.4, metalness: 0.3 });
  g.add(at(mesh(RBOX(2.04, 1.4, 0.05, 0.02, 1), frame), 0, 1.5, 0));
  const board = new THREE.Mesh(new THREE.PlaneGeometry(1.95, 1.3), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.35 }));
  board.position.set(0, 1.5, 0.027); board.receiveShadow = true; g.add(board);
  for (const x of [-1.05, 1.05]) {
    g.add(at(mesh(CYL(0.025, 0.025, 2.25, 8), frame), x, 1.125, 0));
    g.add(at(mesh(RBOX(0.05, 0.04, 0.7, 0.01, 1), frame), x, 0.04, 0));
  }
  g.add(at(mesh(RBOX(1.2, 0.03, 0.08, 0.01, 1), frame), 0, 0.79, 0.05));
  ['#246A87', '#A0522D', '#3F7A4F'].forEach((c, i) => g.add(at(rot(mesh(CYL(0.012, 0.012, 0.12, 8), clay(c)), 0, 0, Math.PI / 2), -0.3 + i * 0.16, 0.815, 0.05)));
  return g;
}

// wall screen (front faces +z)
export function wallScreen(tex, w = 3.0) {
  const g = new THREE.Group();
  const h = w * 9 / 16;
  g.add(mesh(RBOX(w + 0.1, h + 0.1, 0.06, 0.02, 1), clay('#151a19', { roughness: 0.3 })));
  const s = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
  s.position.z = 0.031; s.userData.noAO = true; g.add(s);
  return g;
}

export function pottedPlant(s = 1, leaf = '#55735c') {
  const g = new THREE.Group();
  g.add(at(mesh(CYL(0.24 * s, 0.18 * s, 0.45 * s, 16), clay('#f2f2ee', { roughness: 0.5 })), 0, 0.225 * s, 0));
  const m = clay(leaf, { roughness: 0.85, flat: true });
  g.add(at(scl(mesh(new THREE.IcosahedronGeometry(0.42 * s, 1), m), 1, 1.25, 1), 0, 0.85 * s, 0));
  g.add(at(mesh(new THREE.IcosahedronGeometry(0.28 * s, 1), m), 0.22 * s, 1.15 * s, 0.08 * s));
  return g;
}

export function mug(color = '#f2f2ee') {
  const g = new THREE.Group();
  g.add(at(mesh(CYL(0.04, 0.036, 0.1, 12), clay(color, { roughness: 0.4 })), 0, 0.05, 0));
  return g;
}

export function trophy() {
  const g = new THREE.Group();
  const gold = clay('#d6b25a', { roughness: 0.25, metalness: 0.75 });
  g.add(at(mesh(RBOX(0.16, 0.08, 0.16, 0.02, 1), clay('#2a2f2d')), 0, 0.04, 0));
  g.add(at(mesh(CYL(0.02, 0.03, 0.12, 10), gold), 0, 0.14, 0));
  g.add(at(mesh(new THREE.SphereGeometry(0.1, 16, 10, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), gold), 0, 0.3, 0));
  g.add(at(mesh(CYL(0.1, 0.1, 0.02, 16), gold), 0, 0.3, 0));
  return g;
}

// ---------------- billing ----------------
// phone standing upright, screen faces +z
export function phone(tex, w = 1.3) {
  const g = new THREE.Group();
  const h = w * 2.05, d = w * 0.1;
  g.add(at(mesh(RBOX(w, h, d, w * 0.14, 3), clay('#0f1513', { roughness: 0.3, metalness: 0.2 })), 0, h / 2, 0));
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.9, h * 0.94), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
  scr.position.set(0, h / 2, d / 2 + 0.002); scr.userData.noAO = true; g.add(scr);
  g.userData.screen = scr; g.userData.h = h;
  return g;
}

// flat card with a picture on its front (notification, invoice, tile). Front faces +z, centred on the origin.
// radius should match the rounded corners drawn in the picture. fade: true lets you change opacity.
export function card(tex, w, h, { depth = 0.05, radius = 0.06, color = '#ffffff', basic = true, fade = false } = {}) {
  const g = new THREE.Group();
  const sh = new THREE.Shape(); const r = Math.min(radius, w / 2, h / 2);
  sh.moveTo(-w / 2 + r, -h / 2); sh.lineTo(w / 2 - r, -h / 2); sh.absarc(w / 2 - r, -h / 2 + r, r, -Math.PI / 2, 0);
  sh.lineTo(w / 2, h / 2 - r); sh.absarc(w / 2 - r, h / 2 - r, r, 0, Math.PI / 2);
  sh.lineTo(-w / 2 + r, h / 2); sh.absarc(-w / 2 + r, h / 2 - r, r, Math.PI / 2, Math.PI);
  sh.lineTo(-w / 2, -h / 2 + r); sh.absarc(-w / 2 + r, -h / 2 + r, r, Math.PI, Math.PI * 1.5);
  const geo = new THREE.ExtrudeGeometry(sh, { depth, bevelEnabled: false, curveSegments: 8 }); geo.translate(0, 0, -depth / 2);
  const bodyM = new THREE.MeshStandardMaterial({ color, roughness: 0.5, transparent: fade });
  const body = mesh(geo, bodyM);
  g.add(body);
  const opt = { map: tex, transparent: true, depthWrite: !fade };
  const mat = basic ? new THREE.MeshBasicMaterial({ ...opt, toneMapped: false }) : new THREE.MeshStandardMaterial({ ...opt, roughness: 0.6 });
  const face = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
  face.position.z = depth / 2 + 0.003; face.userData.noAO = true; g.add(face);
  g.userData.face = face; g.userData.body = body;
  g.userData.setOpacity = (o) => { mat.opacity = o; bodyM.opacity = o; g.visible = o > 0.01; };
  return g;
}
