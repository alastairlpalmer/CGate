import * as THREE from 'three';
import { clay, mesh, at, rot, scl, CYL, RBOX, SBOX, boxUV } from './util.js';
import { makeHorse, poseHorse } from './horse.js';

// L-shaped shed-row barn, after the reference photo:
// grey standing-seam roof, tan board-and-batten walls, open overhangs on posts, brick floor.
export function makeBarn(P = {}) {
  const g = new THREE.Group(); g.name = 'barn';
  const D = 3.4, O = 2.2, HALF = D / 2 + O;
  const eave = 2.45, pitch = 0.3;
  const ridge = eave + HALF * pitch;
  const wallTop = ridge - (D / 2) * pitch;
  const A = { x0: -8.5, z: -6 };          // wing A ridge along x at z=-6
  const B = { x: 6, z1: 4.5 };              // wing B ridge along z at x=6

  // the clean product style: flat matte colours, no textures (ivory walls, a slate teal roof, teal doors)
  const wallM = clay('#f1ece1', { roughness: 0.9 });
  const paveM = clay('#e2d8c4', { roughness: 0.95 });
  const roofM = clay('#6f8487', { roughness: 0.8 });
  const trimM = clay('#5f7477', { roughness: 0.8 });
  const postM = clay('#e6ddcb', { roughness: 0.85 });
  const doorM = clay('#3d5c5d', { roughness: 0.8 });
  const doorFrameM = clay('#2f4a4b', { roughness: 0.8 });
  const darkM = clay('#26302f', { roughness: 0.9 });
  const glassM = clay('#3a4b52', { roughness: 0.4 });
  const baseM = clay('#d8ccb4', { roughness: 0.9 });

  const box = (w, h, d, m, x, y, z) => {
    const geo = new THREE.BoxGeometry(w, h, d); geo.translate(x, y, z);
    if (m.map) boxUV(geo, 1);
    return mesh(geo, m);
  };

  // ---------- floors ----------
  g.add(box(A.x0 * -1 + B.x - D / 2 + 0.0, 0.08, HALF * 2, paveM, (A.x0 + B.x - D / 2) / 2, 0.04, A.z));
  g.add(box(HALF * 2, 0.08, B.z1 - (A.z - HALF), paveM, B.x, 0.04, (B.z1 + A.z - HALF) / 2));

  // ---------- stall blocks ----------
  const blockA = { x0: A.x0, x1: B.x - D / 2, z0: A.z - D / 2, z1: A.z + D / 2 };
  const blockB = { x0: B.x - D / 2, x1: B.x + D / 2, z0: A.z - D / 2, z1: B.z1 };
  for (const b of [blockA, blockB]) {
    const w = b.x1 - b.x0, d = b.z1 - b.z0;
    g.add(box(w, wallTop, d, wallM, (b.x0 + b.x1) / 2, wallTop / 2 + 0.08, (b.z0 + b.z1) / 2));
    g.add(box(w + 0.04, 0.35, d + 0.04, baseM, (b.x0 + b.x1) / 2, 0.25, (b.z0 + b.z1) / 2));
  }

  // ---------- gable triangles (fill the roof ends) ----------
  const gable = (len) => {
    const s = new THREE.Shape();
    s.moveTo(-len / 2, 0); s.lineTo(len / 2, 0); s.lineTo(0, (len / 2) * pitch); s.closePath();
    const geo = new THREE.ExtrudeGeometry(s, { depth: 0.12, bevelEnabled: false });
    geo.translate(0, 0, -0.06);
    boxUV(geo, 1);
    return geo;
  };
  // wing A west end (block width D only, above wallTop)
  { const m = mesh(gable(D), wallM); m.rotation.y = Math.PI / 2; m.position.set(A.x0, wallTop + 0.08, A.z); g.add(m); }
  // wing B south end
  { const m = mesh(gable(D), wallM); m.position.set(B.x, wallTop + 0.08, B.z1); g.add(m); }

  // ---------- roofs ----------
  const roofSlope = Math.atan(pitch);
  const slopeLen = HALF / Math.cos(roofSlope) + 0.12;
  const roofWing = (len, alongX, cx, cz) => {
    const wing = new THREE.Group();
    for (const side of [1, -1]) {
      const plane = new THREE.Group();
      const sheet = mesh(new THREE.BoxGeometry(len, 0.08, slopeLen), roofM);
      sheet.position.set(0, 0, slopeLen / 2);
      plane.add(sheet);
      // fascia at the eave
      const fas = mesh(new THREE.BoxGeometry(len + 0.06, 0.16, 0.06), trimM);
      fas.position.set(0, -0.04, slopeLen); plane.add(fas);
      // side +1 slopes down toward +z, side -1 toward -z
      plane.rotation.set(side === 1 ? roofSlope : -roofSlope, side === 1 ? 0 : Math.PI, 0);
      wing.add(plane);
    }
    // ridge cap
    const cap = mesh(new THREE.CylinderGeometry(0.09, 0.09, len + 0.02, 8, 1, false, 0, Math.PI), trimM);
    cap.rotation.z = Math.PI / 2; cap.position.y = 0.04;
    wing.add(cap);
    wing.position.set(cx, ridge + 0.08, cz);
    if (!alongX) wing.rotation.y = Math.PI / 2;
    return wing;
  };
  const aLen = (B.x + HALF) - (A.x0 - 0.5);
  g.add(roofWing(aLen, true, (A.x0 - 0.5 + B.x + HALF) / 2, A.z));
  const bLen = (B.z1 + 0.5) - (A.z - HALF);
  g.add(roofWing(bLen, false, B.x, (B.z1 + 0.5 + A.z - HALF) / 2));
  // open gable ends left by the cross roofs (A east end, B north end): fill full width
  { const m = mesh(gable(HALF * 2), wallM); m.rotation.y = Math.PI / 2; m.position.set(B.x + HALF - 0.04, eave + 0.08, A.z); m.scale.set(1, 1, 0.6); g.add(m); }
  { const m = mesh(gable(HALF * 2), wallM); m.position.set(B.x, eave + 0.08, A.z - HALF + 0.04); m.scale.set(1, 1, 0.6); g.add(m); }

  // ---------- posts + beams ----------
  const postsAlong = (x0, z0, x1, z1, n) => {
    for (let i = 0; i <= n; i++) {
      const t = i / n, x = x0 + (x1 - x0) * t, z = z0 + (z1 - z0) * t;
      g.add(box(0.16, eave, 0.16, postM, x, eave / 2 + 0.08, z));
    }
    const len = Math.hypot(x1 - x0, z1 - z0);
    const beam = box(Math.abs(x1 - x0) > 0.01 ? len : 0.18, 0.22, Math.abs(z1 - z0) > 0.01 ? len : 0.18, postM, (x0 + x1) / 2, eave - 0.03, (z0 + z1) / 2);
    g.add(beam);
  };
  const inA = A.z + HALF - 0.12, outA = A.z - HALF + 0.12;
  const inB = B.x - HALF + 0.12, outB = B.x + HALF - 0.12;
  postsAlong(A.x0 - 0.3, inA, inB, inA, 4);          // A courtyard side
  postsAlong(A.x0 - 0.3, outA, outB, outA, 5);       // A back side
  postsAlong(inB, inA, inB, B.z1 + 0.3, 3);          // B courtyard side
  postsAlong(outB, outA, outB, B.z1 + 0.3, 5);       // B outer side

  // ---------- stall doors ----------
  const heads = [];
  const door = (x, z, faceAngle, open, horse) => {
    const d = new THREE.Group();
    d.add(at(mesh(new THREE.BoxGeometry(1.36, 2.32, 0.06), doorFrameM), 0, 1.24, 0.0));
    d.add(at(mesh(new THREE.BoxGeometry(1.2, 1.12, 0.08), doorM), 0, 0.68, 0.02));
    // X brace on lower door
    for (const s of [1, -1]) d.add(rot(at(mesh(new THREE.BoxGeometry(1.45, 0.08, 0.04), doorFrameM), 0, 0.68, 0.07), 0, 0, s * 0.75));
    if (open) {
      d.add(at(mesh(new THREE.BoxGeometry(1.16, 1.0, 0.07), darkM), 0, 1.82, 0.01));
    } else {
      d.add(at(mesh(new THREE.BoxGeometry(1.2, 1.04, 0.08), doorM), 0, 1.82, 0.02));
      for (let i = -2; i <= 2; i++) d.add(at(mesh(new THREE.BoxGeometry(0.04, 0.95, 0.03), doorFrameM), i * 0.22, 1.82, 0.07));
    }
    d.position.set(x, 0.08, z); d.rotation.y = faceAngle;
    g.add(d);
    if (open && horse) {
      const h = makeHorse({ ...horse, headOnly: true });
      poseHorse(h, { neck: 1.2, head: -0.42, headY: horse.turn ?? 0 });
      const hz = new THREE.Group(); hz.add(h);
      h.position.set(0, -0.12, -0.62 - 0.18);
      hz.position.set(x, 0.08, z); hz.rotation.y = faceAngle;
      g.add(hz);
      heads.push(h);
    }
  };
  // wing A stalls facing +z
  const nA = 4, wA = (blockA.x1 - blockA.x0) / nA;
  const aHorses = [{ coat: 'bay', blaze: true, turn: 0.35 }, null, { coat: 'black', star: true, turn: -0.3 }, { coat: 'grey', turn: 0.2 }];
  for (let i = 0; i < nA; i++) door(blockA.x0 + wA * (i + 0.5), blockA.z1 + 0.03, 0, aHorses[i] !== null, aHorses[i]);
  // wing B stalls facing -x (courtyard), skip corner square
  const zb0 = blockA.z1, nB = 3, wB = (blockB.z1 - zb0) / nB;
  const bHorses = [{ coat: 'chestnut', blaze: true, turn: -0.4 }, null, { coat: 'palomino', turn: 0.2 }];
  for (let i = 0; i < nB; i++) door(blockB.x0 - 0.03, zb0 + wB * (i + 0.5), -Math.PI / 2, bHorses[i] !== null, bHorses[i]);

  // tack room door in the corner block, facing the courtyard diagonal
  {
    const d = new THREE.Group();
    d.add(at(mesh(new THREE.BoxGeometry(1.1, 2.2, 0.06), doorFrameM), 0, 1.18, 0));
    d.add(at(mesh(new THREE.BoxGeometry(0.96, 2.04, 0.08), clay('#6e4a30')), 0, 1.1, 0.02));
    d.position.set(blockB.x0 - 0.03, 0.08, blockA.z0 + 0.95); d.rotation.y = -Math.PI / 2;
    g.add(d);
  }

  // windows on outer walls
  const win = (x, y, z, ang) => {
    const w = new THREE.Group();
    w.add(mesh(new THREE.BoxGeometry(0.95, 0.8, 0.06), doorFrameM));
    w.add(at(mesh(new THREE.BoxGeometry(0.8, 0.66, 0.07), glassM), 0, 0, 0.01));
    w.add(at(mesh(new THREE.BoxGeometry(0.05, 0.66, 0.08), doorFrameM), 0, 0, 0.02));
    w.position.set(x, y, z); w.rotation.y = ang; g.add(w);
  };
  for (let i = 0; i < nA; i++) win(blockA.x0 + wA * (i + 0.5), 1.9, blockA.z0 - 0.03, Math.PI);
  for (let i = 0; i < 4; i++) win(blockB.x1 + 0.03, 1.9, blockB.z0 + (blockB.z1 - blockB.z0) * (i + 0.5) / 4, Math.PI / 2);
  win(A.x0 - 0.03, 1.9, A.z, -Math.PI / 2);
  win(B.x, 1.9, B.z1 + 0.03, 0);


  // mini-split AC unit on wing A west wall
  {
    const ac = new THREE.Group();
    ac.add(mesh(new THREE.BoxGeometry(0.85, 0.6, 0.32), clay('#eef0f0', { roughness: 0.4 })));
    ac.add(at(rot(mesh(new THREE.CylinderGeometry(0.21, 0.21, 0.02, 24), clay('#9aa2a6', { roughness: 0.5 })), Math.PI / 2, 0, 0), -0.12, 0, 0.165));
    ac.position.set(A.x0 - 0.18, 0.45, A.z + 0.9); ac.rotation.y = -Math.PI / 2;
    g.add(ac);
  }

  g.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  g.userData = { heads, A, B, HALF, D, blockA, blockB, eave, ridge };
  return g;
}
