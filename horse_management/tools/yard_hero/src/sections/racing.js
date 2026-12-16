import { CG } from '../palette.js';
import * as THREE from 'three';
import { clay, mesh, at, CYL, RBOX } from '../util.js';
import { poseHuman, groundHuman, POSES } from '../person.js';
import { gait } from '../horse.js';
import { makeBarn } from '../barn.js';
import * as P from '../props.js';

// Racing yard island (stables, horse walker, vet in the wash bay, farrier, horsebox) and the gallops island,
// joined by a bridge. Horses: 5 heads over doors, 4 on the walker, 1 with the vet, 1 with the farrier, 1 led, 6 on the gallops.
const TREE = CG.tree; // sage greens (palette.js)
const HEDGE = CG.hedge;

export function buildRacing(ctx) {
  const { world, add, person, horse, rope, updaters, glowM, slab, lawnM, gravelM, gallopM, rrShape, flat, SILK, BRAND } = ctx;
// ======================================================
// ISLAND 1: RACING YARD
// ======================================================
const yard = slab({ type: 'rrect', w: 32, d: 24, r: 5, thick: 1.4, topMaterial: lawnM });
world.add(yard);
yard.add(flat(rrShape(27, 16.5, 2.5), gravelM, -0.5, 0.012, -3.5));

// stable block (L-shaped shed row) with heads over the doors
const barn = makeBarn();
add(yard, barn, 2, 0, -2);
barn.userData.heads.forEach((h) => { h.parent.userData.dynamic = true; });
barn.userData.heads.forEach((h, i) => updaters.push((t) => { h.userData.J.head.rotation.y = Math.sin(t * 0.5 + i * 1.7) * 0.35; h.userData.J.neck.rotation.x = 1.2 + Math.sin(t * 0.7 + i) * 0.05; }));

// --- horse walker ---
const walker = add(yard, P.horseWalker(4.2), -9, 0, 7);
const spin = walker.userData.spin; spin.userData.dynamic = true;
const wHorses = [['grey', SILK.sheet], ['chestnut', null], ['bay', SILK.sheet], ['black', null]].map(([coat, rug], i) => {
  const h = horse({ coat, tb: true, halter: '#2b2b2b', rug, rugTrim: SILK.trim, socks: i === 1 ? ['hl'] : [] });
  const phi = (i / 4) * Math.PI * 2 + Math.PI / 4;
  h.position.set(Math.cos(phi) * 3.55, 0, Math.sin(phi) * 3.55);
  h.rotation.y = Math.atan2(Math.sin(phi), -Math.cos(phi));
  spin.add(h);
  return h;
});
updaters.push((t) => {
  spin.rotation.y = t * 0.38;
  wHorses.forEach((h, i) => { gait(h, t * 0.8 + i * 0.27, 'walk'); h.userData.J.tail.rotation.z = 0.12 * Math.sin(t * 1.1 + i); });
});

// --- vet visit in the wash bay: flu jab for a horse back from exercise ---
const wb = add(yard, P.washBay(3.2, 4.2), -11.6, 0, -6.4);
const washed = add(wb, horse({ coat: 'bay', tb: true, halter: SILK.trim, blaze: true, socks: ['fl', 'hr'] }, 'rest'), 0, 0.08, 0.1, Math.PI);
washed.userData.dynamic = true;
const vet = add(wb, person({ shirt: '#2c4a7a', pants: '#2c4a7a', boots: '#1f2a36', hair: '#3a2a20', hairStyle: 'bun', mouth: 'line' }, { ...POSES.offer, shR: [-1.2, 0, -0.25], elR: [-0.55], shL: [-0.5, 0, 0.1], elL: [-0.8], neck: [-0.15] }), 0.9, 0.08, -0.75, -Math.PI / 2 - 0.15);
vet.userData.dynamic = true;
{
  const bag = new THREE.Group();
  bag.add(at(mesh(RBOX(0.5, 0.32, 0.28, 0.05, 2), clay('#1f2a36', { roughness: 0.55 })), 0, 0.16, 0));
  bag.add(at(mesh(RBOX(0.14, 0.04, 0.02, 0.005, 1), clay('#e8eef0')), 0, 0.2, 0.145));
  bag.add(at(mesh(RBOX(0.04, 0.14, 0.02, 0.005, 1), clay('#e8eef0')), 0, 0.2, 0.145));
  add(wb, bag, 1.15, 0.08, 0.75, -0.4);
  updaters.push((t) => { washed.userData.J.tail.rotation.z = 0.25 * Math.sin(t * 1.3); washed.userData.J.head.rotation.y = 0.12 * Math.sin(t * 0.5); });
}

// --- farrier fitting new plates ---
const fa = add(yard, new THREE.Group(), -6.6, 0, -1.6, -Math.PI / 2 + 0.3);
const shod = add(fa, horse({ coat: 'chestnut', tb: true, halter: SILK.trim, blaze: true, socks: ['hl'] }, 'shoe'), 0, 0, 0);
shod.userData.dynamic = true;
const farrier = add(fa, person({ shirt: '#6a7c8c', apron: '#7a4b2c', pants: '#3a3a3a', hat: 'cap', hatColor: '#2d3b4a', beard: true, hair: '#5b4636' }, 'farrier'), 0.38, 0, 0.98, Math.PI + 0.25);
farrier.userData.dynamic = true;
add(fa, P.anvil(), 1.7, 0, 0.3);
add(fa, P.toolbox(), 1.6, 0, 1.4, 0.4);
updaters.push((t) => { shod.userData.J.tail.rotation.z = 0.3 * Math.sin(t * 1.1 + 1); shod.userData.J.head.rotation.y = 0.15 * Math.sin(t * 0.6); });

// --- groom leading a horse in hand around the yard ---
const ledH = add(yard, horse({ coat: 'chestnut', tb: true, halter: SILK.trim, star: true, socks: ['fl'], rug: SILK.sheet, rugTrim: SILK.trim }), 0, 0, 0);
const leader = add(yard, person({ shirt: '#f0efe9', jacket: SILK.top, pants: '#2f3b4a', boots: '#1f3a2f', hat: 'beanie', hatColor: SILK.sheet, mouth: 'line' }, 'lead'), 0, 0, 0);
ledH.userData.dynamic = true; leader.userData.dynamic = true;
rope([leader.userData.J.handR, ledH.userData.J.ring], 0.18, 0.016, SILK.trim);
updaters.push((t) => {
  const a = t * 0.42, cx = 0, cz = 0.6, rx = 3.6, rz = 2.0;
  const x = cx + Math.cos(a) * rx, z = cz + Math.sin(a) * rz;
  let dx = -Math.sin(a) * rx, dz = Math.cos(a) * rz; const l = Math.hypot(dx, dz); dx /= l; dz /= l;
  ledH.position.set(x, 0, z); ledH.rotation.y = Math.atan2(dx, dz);
  gait(ledH, t * 0.85, 'walk');
  leader.position.set(x + dx * 0.55 + dz * 0.85, 0, z + dz * 0.55 - dx * 0.85);
  leader.rotation.y = ledH.rotation.y;
  const sw = Math.sin(t * 0.85 * Math.PI * 2) * 0.38;
  groundHuman(poseHuman(leader, { ...POSES.lead, hipL: [-sw - 0.05], kneeL: [Math.max(0, sw) * 0.8 + 0.1], hipR: [sw - 0.05], kneeR: [Math.max(0, -sw) * 0.8 + 0.1] }), 0);
});

// --- horsebox, trees, hedges ---
add(yard, P.horsebox(BRAND.teal, BRAND.lime), 12.1, 0, 7.1, 0);
add(yard, P.roundTree(0.95, TREE[0]), -14.2, 0, -10.2);
add(yard, P.roundTree(1.05, TREE[1]), 14.1, 0, -10.2);
add(yard, P.roundTree(0.8, TREE[2]), -14.5, 0, 1.1);
add(yard, P.roundTree(0.75, TREE[0]), 14.3, 0, 0.6);
add(yard, P.hedge(5.2, 0.9, 0.8, HEDGE), -1.6, 0, 10.9);
add(yard, P.hedge(4.2, 0.9, 0.8, HEDGE), 6.6, 0, 10.9);

// ======================================================
// ISLAND 2: GALLOPS (uphill all-weather strip, horses canter up and walk back)
// ======================================================
const gal = slab({ type: 'rrect', w: 50, d: 11, r: 4.5, thick: 1.2, topMaterial: lawnM });
gal.position.set(0, -1.6, 25.5); gal.rotation.z = 0.035;
world.add(gal);
gal.add(flat(rrShape(39, 3.8, 1.9), gallopM, 0, 0.014, -1.2));
add(gal, P.runningRail([[-16.5, -3.25], [16.5, -3.25]]), 0, 0, 0);
add(gal, P.runningRail([[-16.5, 0.85], [16.5, 0.85]]), 0, 0, 0);
for (const x of [-14, -7, 0, 7, 14]) add(gal, P.furlongPost('#f7f7f2', BRAND.teal), x, 0, -3.65);

// trainer with binoculars and an owner watching the work
const trainer = add(gal, person({ shirt: '#e9e4d8', jacket: '#3c4a3e', pants: '#c9b79a', boots: '#4a3426', hat: 'cap', hatColor: '#6b5a45', mouth: 'line' }, 'binoculars'), 4.6, 0, -4.45, -0.55);
trainer.userData.J.head.add(at(P.binoculars(), 0, 0.02, 0.1));
const owner = add(gal, person({ shirt: '#ececec', jacket: '#22304a', pants: '#2b2f38', boots: '#2a211b', hair: '#9a948c', mouth: 'smile' }, { ...POSES.point, shR: [-1.45, 0, -0.55], neck: [0, -0.45, 0] }), 5.6, 0, -4.7, -0.35);
trainer.userData.dynamic = true; owner.userData.dynamic = true;
updaters.push((t) => { trainer.rotation.y = -0.55 + 0.25 * Math.sin(t * 0.21); });

// the string: three pairs on a loop
const G = { x0: -16.5, x1: 16.5, zg: -1.2, zr: 2.9 };
G.zc = (G.zg + G.zr) / 2; G.R = (G.zr - G.zg) / 2;
const D1 = 6.5, D2 = 3.4, D3 = 10.5, D4 = 3.4, TL = D1 + D2 + D3 + D4;
const cG = 2.0, cW = 1.0, cT = 1.55; // strides per second
const loopAt = (tau) => {
  tau = ((tau % TL) + TL) % TL;
  let x, z, dx, dz, seg, ph;
  if (tau < D1) {
    const k = tau / D1, e = k * k * (3 - 2 * k);
    x = G.x0 + (G.x1 - G.x0) * e; z = G.zg; dx = 1; dz = 0; seg = k < 0.14 || k > 0.88 ? 'canter' : 'gallop'; ph = cG * tau;
  } else if ((tau -= D1) < D2) {
    const a = -Math.PI / 2 + Math.PI * tau / D2;
    x = G.x1 + G.R * Math.cos(a); z = G.zc + G.R * Math.sin(a); dx = -Math.sin(a); dz = Math.cos(a); seg = 'walk'; ph = cG * D1 + cW * tau;
  } else if ((tau -= D2) < D3) {
    const k = tau / D3;
    x = G.x1 + (G.x0 - G.x1) * k; z = G.zr; dx = -1; dz = 0; seg = 'trot'; ph = cG * D1 + cW * D2 + cT * tau;
  } else {
    tau -= D3;
    const a = Math.PI / 2 + Math.PI * tau / D4;
    x = G.x0 + G.R * Math.cos(a); z = G.zc + G.R * Math.sin(a); dx = -Math.sin(a); dz = Math.cos(a); seg = 'walk'; ph = cG * D1 + cW * D2 + cT * D3 + cW * tau;
  }
  return { x, z, dx, dz, seg, ph };
};
const string = [];
const coats = [['bay', ['hl']], ['grey', []], ['black', ['fl']], ['chestnut', ['hl', 'hr']], ['bay', []], ['grey', ['fr']]];
coats.forEach(([coat, socks], i) => {
  const pair = Math.floor(i / 2), side = i % 2 ? 1 : -1;
  const h = horse({ coat, socks, tb: true, saddle: true, shortIrons: true, pad: SILK.pad, padTrim: SILK.trim, leather: '#2a1d16', sheet: SILK.sheet, sheetTrim: SILK.trim, halter: '#2a1d16', blaze: i === 3, star: i === 0 });
  add(gal, h, 0, 0, 0);
  const rider = person({ shirt: SILK.top, vest: SILK.vest, vestStripe: false, pants: '#efe9dc', tallBoots: true, boots: '#161616', gloves: '#161616', hat: 'helmet', hatColor: SILK.cap, mouth: 'line', hairStyle: i % 3 === 1 ? 'bun' : 'short', hair: ['#3a2a20', '#8a5a32', '#1d1511'][i % 3] }, 'jockey');
  h.userData.J.body.add(rider);
  rope([rider.userData.J.handL, h.userData.J.ring, rider.userData.J.handR], [0.03, 0.03], 0.011, '#2a1d16');
  h.userData.dynamic = true;
  string.push({ h, rider, off: -pair * (TL / 3) - (side > 0 ? 0.35 : 0), lat: side * 0.68, cyc: i * 0.13 });
});
updaters.push((t) => {
  for (const s of string) {
    const p = loopAt(t + s.off);
    const x = p.x + p.dz * s.lat, z = p.z - p.dx * s.lat;
    s.h.position.set(x, 0, z); s.h.rotation.y = Math.atan2(p.dx, p.dz);
    gait(s.h, p.ph + s.cyc, p.seg);
    if (p.seg !== 'gallop') s.h.userData.J.head.rotation.x = 0.36;
    const fast = p.seg === 'gallop' || p.seg === 'canter';
    if (s.fast !== fast) {
      s.fast = fast;
      poseHuman(s.rider, POSES[fast ? 'jockey' : 'jockeyWalk']);
      if (fast) s.rider.position.set(0, 0.98, 0.16); else s.rider.position.set(0, 0.82, 0.06);
    }
  }
});

// ======================================================
// bridge between the islands
// ======================================================
gal.updateMatrixWorld(true);
const bridgeEnd = gal.localToWorld(new THREE.Vector3(3, 0, -5.3));
{
  const a = new THREE.Vector3(3, -0.02, 11.6), b = bridgeEnd.clone().setY(bridgeEnd.y - 0.02);
  const d = b.clone().sub(a), len = d.length();
  const br = new THREE.Group(); br.position.copy(a).add(b).multiplyScalar(0.5);
  br.rotation.order = 'YXZ'; br.rotation.y = Math.atan2(d.x, d.z); br.rotation.x = -Math.asin(d.y / len);
  br.add(at(mesh(RBOX(2.3, 0.22, len, 0.06, 1), clay('#c4c9c2', { roughness: 0.9 })), 0, -0.11, 0));
  br.add(at(mesh(RBOX(2.0, 0.5, len - 0.6, 0.2, 2), clay('#4d5a54', { roughness: 0.8 })), 0, -0.45, 0));
  const gm = glowM();
  for (const s of [1, -1]) { const e = mesh(CYL(0.035, 0.035, len, 6), gm, { cast: false, receive: false }); e.rotation.x = Math.PI / 2; e.position.set(1.16 * s, 0.0, 0); e.userData.noAO = true; br.add(e); }
  world.add(br);
}

  const galTop = (x, y, z) => gal.localToWorld(new THREE.Vector3(x, y, z));
  // points the story cards are pinned to (world)
  yard.updateMatrixWorld(true);
  const anchors = {
    vet: new THREE.Vector3(-11.6 + 0.2, 1.9, -6.4 - 0.6),
    farrier: fa.localToWorld(new THREE.Vector3(0, 1.75, 0.2)),
    box: new THREE.Vector3(12.1, 3.3, 7.1),
    entry: galTop(9, 1.6, -1.2),
    tag: galTop(-12, -0.55, 5.4),
  };
  return { yard, gal, galTop, anchors };
}
