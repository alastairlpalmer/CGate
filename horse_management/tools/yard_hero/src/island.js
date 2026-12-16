import * as THREE from 'three';
import { clay, mesh, noise3, fbm3 } from './util.js';

function outline(o) {
  const s = new THREE.Shape();
  if (o.type === 'circle') {
    s.absarc(0, 0, o.r, 0, Math.PI * 2, false);
  } else {
    const w = o.w, d = o.d, r = o.r;
    const x = -w / 2, y = -d / 2;
    s.moveTo(x + r, y);
    s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0, false);
    s.lineTo(x + w, y + d - r); s.absarc(x + w - r, y + d - r, r, 0, Math.PI / 2, false);
    s.lineTo(x + r, y + d); s.absarc(x + r, y + d - r, r, Math.PI / 2, Math.PI, false);
    s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5, false);
  }
  return s;
}

const STRATA = [
  [0.0, '#d9b688'], [0.2, '#c49465'], [0.55, '#a8754b'], [1.05, '#8a5a3b'], [1.7, '#6f4630'], [99, '#5e3c2a'],
];
function strataColor(depth, x, z, out) {
  const wob = (fbm3(x * 0.35, depth * 0.5, z * 0.35, 3) - 0.5) * 0.45;
  const d = depth + wob;
  let i = 0; while (i < STRATA.length - 1 && d > STRATA[i + 1][0]) i++;
  out.set(STRATA[i][1]);
  const n = (noise3(x * 2.1, depth * 3.3, z * 2.1) - 0.5) * 0.12;
  out.offsetHSL(0, 0, n);
  return out;
}

// Floating island: flat top (given material), layered earth sides, faceted rock bowl below.
export function makeIsland(o) {
  const g = new THREE.Group(); g.name = 'island';
  const shape = outline(o);
  const T = o.thick ?? 2.4, B = o.bowl ?? 8, seed = o.seed ?? 1;
  const N = o.segments ?? 160;
  const pts = shape.getSpacedPoints(N).slice(0, N); // closed outline, N unique points
  // outward normals in xz (shape y -> world -z)
  const P = pts.map((p) => new THREE.Vector3(p.x, 0, -p.y));
  const nrm = P.map((p, i) => {
    const a = P[(i - 1 + N) % N], b = P[(i + 1) % N];
    const t = b.clone().sub(a); return new THREE.Vector3(t.z, 0, -t.x).normalize().multiplyScalar(o.type === 'circle' ? 1 : 1);
  });
  // make sure normals point outward
  const c0 = P[0].clone(); if (nrm[0].dot(c0) < 0) nrm.forEach((n) => n.negate());

  // ---------- top ----------
  const topGeo = new THREE.ShapeGeometry(shape, 32);
  topGeo.rotateX(-Math.PI / 2);
  const top = mesh(topGeo, o.topMaterial, { cast: false, receive: true });
  g.add(top);

  // ---------- sides (layered earth) ----------
  const M = 14;
  const pos = [], col = [], idx = [];
  const tmp = new THREE.Color();
  for (let j = 0; j <= M; j++) {
    const depth = (j / M) * T;
    for (let i = 0; i <= N; i++) {
      const k = i % N, p = P[k], n = nrm[k];
      const amp = j === 0 ? 0 : 0.12 + 0.1 * (j / M);
      const d = (fbm3(p.x * 0.4 + seed, depth * 0.8, p.z * 0.4, 3) - 0.5) * 2 * amp;
      pos.push(p.x + n.x * d, -depth, p.z + n.z * d);
      strataColor(depth, p.x, p.z, tmp); col.push(tmp.r, tmp.g, tmp.b);
    }
  }
  for (let j = 0; j < M; j++) for (let i = 0; i < N; i++) {
    const a = j * (N + 1) + i, b = a + 1, c = a + (N + 1), d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  const side = new THREE.BufferGeometry();
  side.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  side.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  side.setIndex(idx); side.computeVertexNormals();
  g.add(mesh(side, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92 }), { cast: true, receive: true }));

  // ---------- rock bowl (faceted) ----------
  const K = 9, NB = Math.max(24, Math.round(N / 4));
  const ring = [];
  for (let k = 0; k <= K; k++) {
    const t = k / K;
    const s = Math.sqrt(Math.max(0, 1 - t * t * 0.985));
    const row = [];
    for (let i = 0; i < NB; i++) {
      const p = P[Math.round((i / NB) * N) % N];
      const nz = fbm3(p.x * 0.25 + seed * 3, t * 2.5, p.z * 0.25, 3) - 0.5;
      const rs = s * (1 + nz * 0.25 * Math.sin(t * Math.PI)) * (k === 0 ? 1.0 : 0.98);
      const y = -T - B * Math.pow(t, 1.15) + (k === 0 ? 0 : nz * 1.2 * Math.sin(t * Math.PI));
      row.push(new THREE.Vector3(p.x * rs, y, p.z * rs));
    }
    ring.push(row);
  }
  const tip = new THREE.Vector3(0, -T - B - 1.2, 0);
  const bp = [], bc = [];
  const rockA = new THREE.Color('#6a5242'), rockB = new THREE.Color('#3e3029');
  const pushTri = (a, b, c, t) => {
    bp.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z);
    const cc = rockA.clone().lerp(rockB, Math.min(1, t * 1.1)).offsetHSL(0, 0, (noise3(a.x, a.y, a.z) - 0.5) * 0.08);
    for (let q = 0; q < 3; q++) bc.push(cc.r, cc.g, cc.b);
  };
  for (let k = 0; k < K; k++) for (let i = 0; i < NB; i++) {
    const a = ring[k][i], b = ring[k][(i + 1) % NB], c = ring[k + 1][i], d = ring[k + 1][(i + 1) % NB];
    pushTri(a, c, b, k / K); pushTri(b, c, d, (k + 0.5) / K);
  }
  for (let i = 0; i < NB; i++) pushTri(ring[K][i], tip, ring[K][(i + 1) % NB], 1);
  const bowl = new THREE.BufferGeometry();
  bowl.setAttribute('position', new THREE.Float32BufferAttribute(bp, 3));
  bowl.setAttribute('color', new THREE.Float32BufferAttribute(bc, 3));
  bowl.computeVertexNormals();
  g.add(mesh(bowl, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, flatShading: true }), { cast: true, receive: true }));
  // underside cap of the side wall
  const capGeo = new THREE.ShapeGeometry(shape, 16); capGeo.rotateX(Math.PI / 2); capGeo.translate(0, -T + 0.01, 0);
  g.add(mesh(capGeo, clay('#5e3c2a'), { cast: false, receive: false }));

  // ---------- glowing rim (tech accent) ----------
  if (o.rim !== false) {
    const rimPts = P.map((p, i) => p.clone().addScaledVector(nrm[i], 0.05).setY(0.03));
    const curve = new THREE.CatmullRomCurve3(rimPts, true);
    const rimM = new THREE.MeshBasicMaterial({ color: new THREE.Color(o.rimColor ?? '#7fe8ff').multiplyScalar(1.45), toneMapped: false }); rimM.userData.rim = 1;
    const rim = new THREE.Mesh(new THREE.TubeGeometry(curve, N * 2, 0.045, 6, true), rimM);
    rim.userData.noAO = true;
    g.add(rim);
    const low = P.map((p, i) => p.clone().addScaledVector(nrm[i], 0.2).setY(-T));
    const lowM = new THREE.MeshBasicMaterial({ color: o.rimColor ?? '#7fe8ff', transparent: true, opacity: 0.35, toneMapped: false }); lowM.userData.rim = 2;
    const lowRim = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(low, true), N * 2, 0.025, 5, true), lowM);
    lowRim.userData.noAO = true;
    g.add(lowRim);
  }
  g.userData.shape = shape;
  return g;
}

// Clean floating slab (no soil): flat top, short side wall that tapers in a little,
// a flat underside, a glowing line on the top edge and a thin line on the bottom edge.
// Side, rim and bottom-line materials are tagged so a theme change can recolour them.
export function makeSlab(o) {
  const g = new THREE.Group(); g.name = 'island';
  const shape = outline(o);
  const T = o.thick ?? 1.2, N = o.segments ?? 160, inset = o.taper ?? 0.32;
  const pts = shape.getSpacedPoints(N).slice(0, N);
  const P = pts.map((p) => new THREE.Vector3(p.x, 0, -p.y));
  const nrm = P.map((p, i) => {
    const a = P[(i - 1 + N) % N], b = P[(i + 1) % N];
    const t = b.clone().sub(a); return new THREE.Vector3(t.z, 0, -t.x).normalize();
  });
  if (nrm[0].dot(P[0]) < 0) nrm.forEach((n) => n.negate());

  // top
  const topGeo = new THREE.ShapeGeometry(shape, 32);
  topGeo.rotateX(-Math.PI / 2);
  g.add(mesh(topGeo, o.topMaterial, { cast: false, receive: true }));

  // side wall: rows at depth 0, a small lip, then taper to the bottom
  const rows = [[0, 0, 1.0], [0.1, 0, 1.0], [T * 0.55, -inset * 0.35, 0.93], [T, -inset, 0.84]];
  const pos = [], col = [], idx = [];
  for (const [d, off, shade] of rows) {
    for (let i = 0; i <= N; i++) {
      const k = i % N, p = P[k], n = nrm[k];
      pos.push(p.x + n.x * off, -d, p.z + n.z * off);
      col.push(shade, shade, shade);
    }
  }
  for (let j = 0; j < rows.length - 1; j++) for (let i = 0; i < N; i++) {
    const a = j * (N + 1) + i, b = a + 1, c = a + (N + 1), d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  const side = new THREE.BufferGeometry();
  side.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  side.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  side.setIndex(idx); side.computeVertexNormals();
  const sideM = o.sideMaterial ?? new THREE.MeshStandardMaterial({ color: o.sideColor ?? '#f3f7f5', vertexColors: true, roughness: 0.5 });
  sideM.userData.side = true;
  g.add(mesh(side, sideM, { cast: true, receive: true }));

  // underside
  const bot = new THREE.Shape(P.map((p, i) => new THREE.Vector2(p.x - nrm[i].x * inset, -(p.z - nrm[i].z * inset))));
  const botGeo = new THREE.ShapeGeometry(bot, 1); botGeo.rotateX(Math.PI / 2); botGeo.translate(0, -T, 0);
  const botM = o.bottomMaterial ?? new THREE.MeshStandardMaterial({ color: o.sideColor ?? '#f3f7f5', roughness: 0.6 });
  botM.userData.side = true;
  g.add(mesh(botGeo, botM, { cast: false, receive: false }));

  // glow line on the top edge, thin line on the bottom edge
  if (o.rim !== false) {
    const rimPts = P.map((p, i) => p.clone().addScaledVector(nrm[i], 0.035).setY(0.02));
    const rimM = new THREE.MeshBasicMaterial({ color: new THREE.Color(o.rimColor ?? '#1fa774').multiplyScalar(o.rimGlow ?? 1), toneMapped: false }); rimM.userData.rim = 1;
    const rim = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(rimPts, true), N * 2, 0.05, 6, true), rimM);
    rim.userData.noAO = true; g.add(rim);
    const low = P.map((p, i) => p.clone().addScaledVector(nrm[i], -inset + 0.02).setY(-T));
    const lowM = new THREE.MeshBasicMaterial({ color: o.rimColor ?? '#1fa774', transparent: true, opacity: 0.55, toneMapped: false }); lowM.userData.rim = 2;
    const lowRim = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(low, true), N * 2, 0.03, 5, true), lowM);
    lowRim.userData.noAO = true; g.add(lowRim);
  }
  g.userData.shape = shape;
  g.userData.size = { w: o.w ?? o.r * 2, d: o.d ?? o.r * 2, r: o.r ?? 0, T };
  return g;
}
