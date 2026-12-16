import * as THREE from 'three';
import { clay, mesh, at, rot, scl, SPH, CAP, CYL, RBOX, SBOX } from './util.js';

// Stylised clay figure. Faces +z. Origin at the feet.
// Joints can be posed with poseHuman().
export function makePerson(o = {}) {
  const skin = clay(o.skin ?? '#e0ac85', { roughness: 0.55 });
  const shirt = clay(o.shirt ?? '#5b7fa6');
  const pants = clay(o.pants ?? '#3d4f6e', { roughness: 0.75 });
  const boots = clay(o.boots ?? '#2a211b', { roughness: 0.45 });
  const hairM = clay(o.hair ?? '#4a3426', { roughness: 0.8 });
  const dark = clay('#1b1512', { roughness: 0.4 });
  const W = o.build ?? 1;

  const root = new THREE.Group();
  root.rotation.order = 'YXZ';
  root.name = 'person';
  const J = {};

  const hips = at(new THREE.Group(), 0, 0.95, 0); root.add(hips); J.hips = hips;
  hips.add(scl(mesh(SPH(0.17, 18, 12), pants), 1.12 * W, 0.85, 0.82));

  // legs
  for (const side of [1, -1]) {
    const s = side === 1 ? 'L' : 'R';
    const leg = at(new THREE.Group(), 0.095 * side * W, -0.02, 0); hips.add(leg); J['hip' + s] = leg;
    leg.add(at(mesh(CAP(0.088, 0.3), pants), 0, -0.2, 0));
    const knee = at(new THREE.Group(), 0, -0.44, 0); leg.add(knee); J['knee' + s] = knee;
    knee.add(at(mesh(CAP(0.072, 0.3), pants), 0, -0.2, 0));
    const tall = o.tallBoots;
    knee.add(at(mesh(CAP(tall ? 0.078 : 0.076, tall ? 0.26 : 0.1), boots), 0, tall ? -0.27 : -0.37, 0));
    const ankle = at(new THREE.Group(), 0, -0.45, 0); knee.add(ankle); J['ankle' + s] = ankle;
    ankle.add(at(mesh(SBOX(0.12, 0.09, 0.27, 0.35), boots), 0, -0.005, 0.05));
  }

  // torso
  const spine = at(new THREE.Group(), 0, 0.04, 0); hips.add(spine); J.spine = spine;
  spine.add(at(mesh(SBOX(0.4 * W, 0.62, 0.25, 0.42, 1.0, 0.8), shirt), 0, 0.28, 0));
  if (o.vest) {
    const vest = clay(o.vest, { roughness: 0.5 });
    spine.add(at(mesh(SBOX(0.415 * W, 0.56, 0.265, 0.42, 1.0, 0.82), vest), 0, 0.26, 0));
    if (o.vestStripe !== false) {
      const band = clay(o.vestStripe ?? '#e9eef0', { roughness: 0.3, emissive: '#3a3a3a' });
      spine.add(at(mesh(SBOX(0.42 * W, 0.045, 0.272, 0.3, 1, 1), band), 0, 0.36, 0));
      spine.add(at(mesh(SBOX(0.4 * W, 0.045, 0.26, 0.3, 1, 1), band), 0, 0.17, 0));
    }
  }
  if (o.apron) {
    const ap = clay(o.apron, { roughness: 0.7 });
    spine.add(at(mesh(SBOX(0.37 * W, 0.42, 0.255, 0.42, 1.0, 0.95), ap), 0, 0.14, 0.0));
    // chaps on thighs
    for (const s of ['L', 'R']) J['hip' + s].add(at(mesh(CAP(0.088, 0.28), ap), 0, -0.24, 0.005));
  }
  if (o.jacket) {
    const jk = clay(o.jacket, { roughness: 0.7 });
    spine.add(at(mesh(SBOX(0.42 * W, 0.62, 0.27, 0.42, 1.0, 0.85), jk), 0, 0.27, 0));
  }

  // neck + head
  const neck = at(new THREE.Group(), 0, 0.52, 0); spine.add(neck); J.neck = neck;
  neck.add(at(mesh(CYL(0.05, 0.06, 0.1, 12), skin), 0, 0.03, 0));
  const head = at(new THREE.Group(), 0, 0.155, 0.01); neck.add(head); J.head = head;
  head.add(scl(mesh(SPH(0.122, 24, 18), skin), 0.94, 1.08, 1));
  // face
  for (const s of [1, -1]) {
    head.add(at(mesh(SPH(0.016, 10, 8), dark), 0.042 * s, 0.018, 0.104));
    head.add(at(rot(mesh(RBOX(0.045, 0.012, 0.012, 0.005, 1), hairM), 0, 0, (o.brows ?? 0.12) * s), 0.044 * s, 0.056, 0.106));
    head.add(at(scl(mesh(SPH(0.026, 10, 8), skin), 0.6, 1, 0.8), 0.116 * s, 0.0, 0));
  }
  head.add(at(scl(mesh(SPH(0.022, 10, 8), skin), 1, 1, 1.2), 0, -0.012, 0.118));
  for (const s of [1, -1]) head.add(at(scl(mesh(SPH(0.022, 10, 8), clay('#e7907a', { roughness: 0.7 })), 1, 0.7, 0.4), 0.068 * s, -0.025, 0.094));
  if (o.mouth === 'open') head.add(at(scl(mesh(SPH(0.03, 12, 10), clay('#5a1f1f')), 1, 0.8, 0.45), 0, -0.058, 0.103));
  else if (o.mouth === 'smile') head.add(at(rot(mesh(new THREE.TorusGeometry(0.026, 0.0065, 6, 12, Math.PI), clay('#6b2b25')), 0, 0, Math.PI), 0, -0.042, 0.108));
  else head.add(at(mesh(RBOX(0.045, 0.01, 0.01, 0.004, 1), clay('#6b2b25')), 0, -0.056, 0.109));
  if (o.beard) head.add(at(scl(mesh(SPH(0.1, 16, 12), hairM), 1, 0.7, 0.8), 0, -0.07, 0.03));

  // hair
  const hs = o.hairStyle ?? 'short';
  if (hs !== 'bald') {
    const cap = mesh(new THREE.SphereGeometry(0.13, 24, 16, 0, Math.PI * 2, 0, Math.PI * 0.52), hairM);
    head.add(rot(at(scl(cap, 0.96, 1.08, 1.03), 0, 0.012, -0.012), -0.32, 0, 0));
    if (hs === 'pony' || hs === 'bun') {
      head.add(at(mesh(SPH(0.055, 12, 10), hairM), 0, hs === 'bun' ? 0.07 : 0.02, -0.13));
      if (hs === 'pony') head.add(at(rot(mesh(CAP(0.035, 0.12), hairM), 0.4, 0, 0), 0, -0.06, -0.16));
    }
    if (hs === 'long') head.add(at(scl(mesh(SPH(0.13, 16, 12), hairM), 1.0, 1.2, 0.7), 0, -0.07, -0.06));
  }

  // hats
  const hat = o.hat;
  if (hat === 'helmet') {
    const hm = clay(o.hatColor ?? '#1f2733', { roughness: 0.35 });
    head.add(at(mesh(new THREE.SphereGeometry(0.142, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.5), hm), 0, 0.03, -0.005));
    head.add(at(rot(scl(mesh(CYL(0.08, 0.08, 0.012, 20, 1), hm), 1, 1, 0.8), 0.25, 0, 0), 0, 0.03, 0.13));
  } else if (hat === 'cowboy') {
    const hm = clay(o.hatColor ?? '#8a6a45', { roughness: 0.8 });
    head.add(at(scl(mesh(CYL(0.25, 0.25, 0.018, 28), hm), 1, 1, 0.9), 0, 0.075, 0));
    head.add(at(scl(mesh(CYL(0.1, 0.12, 0.13, 20), hm), 1, 1, 1.15), 0, 0.14, 0));
    head.add(at(scl(mesh(CYL(0.122, 0.122, 0.025, 20), clay('#3a2a1c')), 1, 1, 1.15), 0, 0.095, 0));
  } else if (hat === 'cap') {
    const hm = clay(o.hatColor ?? '#c23b32');
    head.add(at(mesh(new THREE.SphereGeometry(0.135, 22, 12, 0, Math.PI * 2, 0, Math.PI * 0.5), hm), 0, 0.03, -0.004));
    head.add(at(rot(scl(mesh(CYL(0.09, 0.09, 0.012, 20, 1), hm), 1, 1, 1.2), 0.12, 0, 0), 0, 0.035, 0.14));
  } else if (hat === 'beanie') {
    const hm = clay(o.hatColor ?? '#3e6b4f', { roughness: 0.9 });
    head.add(at(mesh(new THREE.SphereGeometry(0.137, 22, 12, 0, Math.PI * 2, 0, Math.PI * 0.55), hm), 0, 0.025, -0.006));
  }

  // arms
  const sleeve = o.jacket ? clay(o.jacket, { roughness: 0.7 }) : shirt;
  for (const side of [1, -1]) {
    const s = side === 1 ? 'L' : 'R';
    const sh = at(new THREE.Group(), 0.2 * side * W, 0.47, 0); spine.add(sh); J['sh' + s] = sh;
    sh.add(at(mesh(SPH(0.078, 14, 10), sleeve), 0, -0.01, 0));
    sh.add(at(mesh(CAP(0.062, 0.2), sleeve), 0, -0.14, 0));
    const el = at(new THREE.Group(), 0, -0.28, 0); sh.add(el); J['el' + s] = el;
    const long = (o.sleeves ?? 'long') === 'long';
    el.add(at(mesh(CAP(0.054, 0.18), long ? sleeve : skin), 0, -0.11, 0));
    if (o.gloves) el.add(at(mesh(SPH(0.058, 12, 10), clay(o.gloves)), 0, -0.25, 0.005));
    const hand = at(new THREE.Group(), 0, -0.26, 0); el.add(hand); J['hand' + s] = hand;
    hand.add(scl(mesh(SPH(0.052, 12, 10), o.gloves ? clay(o.gloves) : skin), 0.85, 1.1, 1));
  }

  if (o.scale) root.scale.setScalar(o.scale);
  root.userData.J = J;
  root.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
  return root;
}

// pose: {key: [x,y,z]} in radians. Keys: lean (root), hips, spine, neck, head,
// shL/shR, elL/elR, hipL/hipR, kneeL/kneeR, ankleL/ankleR, handL/handR
export function poseHuman(p, pose) {
  const J = p.userData.J;
  for (const [k, v] of Object.entries(pose)) {
    if (k === 'lean') { p.rotation.set(v[0] ?? 0, p.rotation.y, v[2] ?? 0); continue; }
    if (k === 'drop') { J.hips.position.y = 0.95 - v; continue; }
    const j = J[k];
    if (!j) continue;
    j.rotation.set(v[0] ?? 0, v[1] ?? 0, v[2] ?? 0);
  }
  return p;
}

// keep the feet on the floor after a pose: lowest ankle goes to ankle height above baseY (parent space)
const _v = new THREE.Vector3(), _inv = new THREE.Matrix4();
export function groundHuman(p, baseY) {
  if (baseY === undefined) baseY = p.userData.baseY ?? p.position.y;
  p.userData.baseY = baseY;
  p.position.y = baseY;
  if (p.parent) p.parent.updateWorldMatrix(true, false);
  p.updateMatrixWorld(true);
  _inv.copy(p.parent ? p.parent.matrixWorld : new THREE.Matrix4()).invert();
  const J = p.userData.J;
  let minY = Infinity;
  for (const k of ['ankleL', 'ankleR']) { J[k].getWorldPosition(_v).applyMatrix4(_inv); minY = Math.min(minY, _v.y); }
  p.position.y = baseY + (0.05 * p.scale.y - (minY - baseY));
  return p;
}

export const POSES = {
  stand: { shL: [0, 0, 0.08], shR: [0, 0, -0.08], elL: [-0.15], elR: [-0.15] },
  // leaning back hauling a rope held in front
  haul: {
    lean: [0.32], spine: [-0.1], neck: [-0.15], head: [-0.05],
    shL: [-1.15, 0.0, -0.08], shR: [-1.2, 0.0, 0.08], elL: [-0.35, 0, 0], elR: [-0.3, 0, 0],
    hipL: [-0.88], kneeL: [0.3], ankleL: [0.35], hipR: [-0.32], kneeR: [0.75], ankleR: [-0.3],
  },
  // pushing forward against something
  push: {
    lean: [-0.42], spine: [0.08], neck: [-0.35],
    shL: [-1.25, 0, -0.12], shR: [-1.25, 0, 0.12], elL: [-0.55], elR: [-0.55],
    hipL: [0.12], kneeL: [0.65], ankleL: [-0.2], hipR: [0.85], kneeR: [0.05], ankleR: [-0.4],
  },
  // hands up, exasperated
  shrug: {
    shL: [-0.25, 0, 2.3], shR: [-0.25, 0, -2.3], elL: [-0.25, 0, 0.6], elR: [-0.25, 0, -0.6],
    neck: [-0.15], head: [-0.15, 0, 0.12], hipL: [0, 0, 0.06], hipR: [0, 0, -0.06],
  },
  // brushing a horse at shoulder height (right arm up)
  groom: {
    spine: [0.05], neck: [-0.1],
    shR: [-1.7, 0.2, 0.15], elR: [-0.5], shL: [-0.5, 0, 0.25], elL: [-0.9],
    hipL: [-0.15], kneeL: [0.15], hipR: [0.1],
  },
  // seated on a horse
  ride: {
    hipL: [-1.25, 0, 0.42], kneeL: [1.15], ankleL: [-0.2], hipR: [-1.25, 0, -0.42], kneeR: [1.15], ankleR: [-0.2],
    spine: [0.05], shL: [-0.55, 0, 0.15], shR: [-0.55, 0, -0.15], elL: [-0.9], elR: [-0.9],
  },
  // farrier crouch holding a hoof between knees
  farrier: {
    drop: 0.3, lean: [0], spine: [0.85], neck: [-0.55],
    hipL: [-1.25, 0, 0.2], kneeL: [1.6], ankleL: [-0.3], hipR: [-0.55, 0, -0.25], kneeR: [1.65], ankleR: [0.6],
    shL: [-0.9, 0, -0.1], shR: [-0.9, 0, 0.1], elL: [-0.6], elR: [-0.6],
  },
  // walking pushing a wheelbarrow
  barrow: {
    lean: [-0.08], spine: [0.15], shL: [-0.35, 0, 0.12], shR: [-0.35, 0, -0.12], elL: [-0.25], elR: [-0.25],
    hipL: [-0.45], kneeL: [0.3], hipR: [0.35], kneeR: [0.35], ankleR: [0.2],
  },
  // carrying a bale in front
  carry: {
    lean: [0.06], spine: [-0.08], shL: [-0.75, 0, -0.35], shR: [-0.75, 0, 0.35], elL: [-0.95, 0.4], elR: [-0.95, -0.4],
    hipL: [-0.35], kneeL: [0.25], hipR: [0.3], kneeR: [0.3],
  },
  // holding a lead rope at the side, walking
  lead: {
    shR: [-0.55, 0, -0.18], elR: [-0.6], shL: [0.25, 0, 0.1], elL: [-0.2],
    hipL: [-0.35], kneeL: [0.2], hipR: [0.3], kneeR: [0.35],
  },
  // offering something at arm's length
  offer: {
    shR: [-1.45, 0, -0.1], elR: [-0.15], shL: [0, 0, 0.1], elL: [-0.2], spine: [0.08], neck: [-0.15],
  },
  // spraying with a hose (both hands forward, low)
  hose: {
    shR: [-0.95, 0.1, -0.1], elR: [-0.4], shL: [-0.7, -0.1, 0.25], elL: [-1.1], spine: [0.05],
    hipL: [-0.2], kneeL: [0.15], hipR: [0.15],
  },
  // lunging: arm out to the side
  lunge: {
    shL: [-0.25, 0, 1.25], elL: [-0.2], shR: [-0.5, 0.0, -0.9], elR: [-0.4], neck: [0, 0.6, 0], spine: [0, 0.2, 0],
  },
  // sitting on a hay bale
  sit: {
    drop: 0.45, hipL: [-1.5, 0, 0.1], kneeL: [1.5], hipR: [-1.5, 0, -0.1], kneeR: [1.5],
    shL: [-0.4, 0, 0.1], shR: [-0.4, 0, -0.1], elL: [-1.1], elR: [-1.1], spine: [0.1],
  },
  // race-riding crouch: standing in short stirrups, body flat over the withers
  jockey: {
    spine: [1.2], neck: [-0.85], head: [-0.25],
    hipL: [-0.95, 0, 0.5], kneeL: [1.45], ankleL: [-0.25], hipR: [-0.95, 0, -0.5], kneeR: [1.45], ankleR: [-0.25],
    shL: [-1.95, 0, -0.05], elL: [-0.5], shR: [-1.95, 0, 0.05], elR: [-0.5],
  },
  // work rider sitting up at the walk, short stirrups
  jockeyWalk: {
    spine: [0.3], neck: [-0.2], head: [0],
    hipL: [-1.15, 0, 0.5], kneeL: [1.55], ankleL: [-0.25], hipR: [-1.15, 0, -0.5], kneeR: [1.55], ankleR: [-0.25],
    shL: [-0.75, 0, 0.1], elL: [-0.95], shR: [-0.75, 0, -0.1], elR: [-0.95],
  },
  // holding binoculars to the eyes
  binoculars: {
    shL: [-1.2, 0, -0.54], elL: [-1.6], shR: [-1.2, 0, 0.54], elR: [-1.6], neck: [-0.05],
  },
  // seated at a desk, typing on a laptop
  type: {
    drop: 0.45, hipL: [-1.5, 0, 0.12], kneeL: [1.5], hipR: [-1.5, 0, -0.12], kneeR: [1.5], ankleL: [0.0], ankleR: [0.0],
    spine: [0.14], neck: [0.05], head: [0.22],
    shL: [-0.62, 0, -0.14], elL: [-1.02], shR: [-0.62, 0, 0.14], elR: [-1.02],
  },
  // standing, reading a phone held in the right hand
  phone: {
    shR: [-0.55, 0, 0.32], elR: [-1.55], shL: [0.05, 0, 0.1], elL: [-0.25], neck: [0.25], head: [0.25],
  },
  // pointing
  point: {
    shR: [-1.5, 0, -0.35], elR: [-0.05], shL: [0, 0, 0.1], elL: [-0.3], neck: [0, -0.3, 0],
  },
};

// walking: leg and arm swing for a phase (0..1 is one stride)
export function walkPose(ph, base = {}) {
  const sw = Math.sin(ph * Math.PI * 2) * 0.42;
  return {
    shL: [sw * 0.7, 0, 0.08], shR: [-sw * 0.7, 0, -0.08], elL: [-0.25], elR: [-0.25],
    hipL: [-sw - 0.05], kneeL: [Math.max(0, sw) * 0.85 + 0.1], hipR: [sw - 0.05], kneeR: [Math.max(0, -sw) * 0.85 + 0.1],
    ankleL: [0], ankleR: [0], spine: [0.03], neck: [0], head: [0],
    ...base,
  };
}
