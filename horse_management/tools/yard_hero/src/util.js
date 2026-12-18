import * as THREE from 'three';

// ---------- deterministic random ----------
let _seed = 1337;
export function setSeed(s) { _seed = s >>> 0; }
export function rand() {
  // mulberry32
  _seed |= 0; _seed = (_seed + 0x6D2B79F5) | 0;
  let t = Math.imul(_seed ^ (_seed >>> 15), 1 | _seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
export const rr = (a, b) => a + (b - a) * rand();

// ---------- value noise ----------
function hash3(x, y, z) {
  let h = x * 374761393 + y * 668265263 + z * 2147483647;
  h = (h ^ (h >>> 13)) * 1274126177;
  h = h ^ (h >>> 16);
  return (h & 0xffff) / 0xffff;
}
const fade = (t) => t * t * (3 - 2 * t);
export function noise3(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  const xf = fade(x - xi), yf = fade(y - yi), zf = fade(z - zi);
  const l = (a, b, t) => a + (b - a) * t;
  const c = (dx, dy, dz) => hash3(xi + dx, yi + dy, zi + dz);
  return l(
    l(l(c(0, 0, 0), c(1, 0, 0), xf), l(c(0, 1, 0), c(1, 1, 0), xf), yf),
    l(l(c(0, 0, 1), c(1, 0, 1), xf), l(c(0, 1, 1), c(1, 1, 1), xf), yf),
    zf);
}
export function fbm3(x, y, z, oct = 4) {
  let a = 0.5, f = 1, s = 0, n = 0;
  for (let i = 0; i < oct; i++) { s += a * noise3(x * f, y * f, z * f); n += a; a *= 0.5; f *= 2.03; }
  return s / n;
}

// ---------- materials (clay look) ----------
const _mats = new Map();
export function clay(color, opts = {}) {
  const key = JSON.stringify([color, opts]);
  if (_mats.has(key)) return _mats.get(key);
  const m = new THREE.MeshStandardMaterial({
    color: new THREE.Color(color),
    roughness: opts.roughness ?? 0.62,
    metalness: opts.metalness ?? 0.0,
    flatShading: opts.flat ?? false,
    emissive: opts.emissive ? new THREE.Color(opts.emissive) : new THREE.Color(0x000000),
    emissiveIntensity: opts.emissiveIntensity ?? 1,
    transparent: opts.opacity !== undefined && opts.opacity < 1,
    opacity: opts.opacity ?? 1,
    side: opts.side ?? THREE.FrontSide,
    vertexColors: opts.vertexColors ?? false,
  });
  _mats.set(key, m);
  return m;
}

// ---------- mesh helpers ----------
export function mesh(geo, mat, { cast = true, receive = true } = {}) {
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = cast; m.receiveShadow = receive;
  return m;
}
export function at(obj, x = 0, y = 0, z = 0) { obj.position.set(x, y, z); return obj; }
export function rot(obj, x = 0, y = 0, z = 0) { obj.rotation.set(x, y, z); return obj; }
export function scl(obj, x = 1, y = x, z = x) { obj.scale.set(x, y, z); return obj; }

// Round shapes use fewer segments (DETAIL): in the hero the horses and people are 20 to 40 px high, so
// more segments cost triangles (and frame time) but do not show.
export const DETAIL = 0.6;
const segs = (n, min) => Math.max(min, Math.round(n * DETAIL));
export const SPH = (r, w = 20, h = 14) => new THREE.SphereGeometry(r, segs(w, 8), segs(h, 6));
export const CAP = (r, len, cs = 6, rs = 14) => new THREE.CapsuleGeometry(r, len, segs(cs, 2), segs(rs, 8));
export const CYL = (rt, rb, h, rs = 16) => new THREE.CylinderGeometry(rt, rb, h, segs(rs, 6));
export function RBOX(w, h, d, r = 0.05, seg = 3) {
  // rounded box via RoundedBoxGeometry-like approach: box with bevelled extrude
  const shape = new THREE.Shape();
  const x = -w / 2, y = -h / 2;
  r = Math.min(r, w / 2 - 1e-3, h / 2 - 1e-3);
  shape.moveTo(x + r, y);
  shape.lineTo(x + w - r, y); shape.quadraticCurveTo(x + w, y, x + w, y + r);
  shape.lineTo(x + w, y + h - r); shape.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  shape.lineTo(x + r, y + h); shape.quadraticCurveTo(x, y + h, x, y + h - r);
  shape.lineTo(x, y + r); shape.quadraticCurveTo(x, y, x + r, y);
  const bev = Math.min(r, d / 2 - 1e-3);
  const g = new THREE.ExtrudeGeometry(shape, {
    depth: Math.max(d - 2 * bev, 0.001), bevelEnabled: true, bevelThickness: bev, bevelSize: bev * 0.999,
    bevelSegments: seg, curveSegments: seg,
  });
  g.translate(0, 0, -(d - 2 * bev) / 2);
  // shrink so overall size matches (bevelSize expands outline)
  g.scale((w) / (w + 2 * bev * 0.999), (h) / (h + 2 * bev * 0.999), 1);
  g.computeVertexNormals();
  return g;
}

// tube with radius that changes along its length
export function taperTube(points, r0, r1, tubular = 24, radial = 10, closed = false) {
  const curve = new THREE.CatmullRomCurve3(points, closed);
  const g = new THREE.TubeGeometry(curve, tubular, 1, radial, closed);
  const pos = g.attributes.position;
  const frames = curve.computeFrenetFrames(tubular, closed);
  const v = new THREE.Vector3(), p = new THREE.Vector3();
  for (let i = 0; i <= tubular; i++) {
    const t = i / tubular;
    const r = r0 + (r1 - r0) * t;
    curve.getPointAt(t, p);
    for (let j = 0; j <= radial; j++) {
      const idx = i * (radial + 1) + j;
      v.fromBufferAttribute(pos, idx).sub(p).multiplyScalar(r).add(p);
      pos.setXYZ(idx, v.x, v.y, v.z);
    }
  }
  pos.needsUpdate = true;
  g.computeVertexNormals();
  return g;
}

// box-mapped UVs in local units (for textures that tile in metres)
export function boxUV(geo, scale = 1) {
  geo.computeVertexNormals();
  const pos = geo.attributes.position, nor = geo.attributes.normal;
  const uv = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const nx = Math.abs(nor.getX(i)), ny = Math.abs(nor.getY(i)), nz = Math.abs(nor.getZ(i));
    let u, v;
    if (ny >= nx && ny >= nz) { u = x; v = z; }
    else if (nx >= nz) { u = z; v = y; }
    else { u = x; v = y; }
    uv[i * 2] = u / scale; uv[i * 2 + 1] = v / scale;
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return geo;
}

export function noShadow(obj) {
  obj.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
  return obj;
}
export function noAO(obj) {
  obj.traverse((o) => { o.userData.noAO = true; });
  return obj;
}

// smooth rounded box (superellipsoid) with optional taper; good for clay bodies
const _sboxCache = new Map();
export function SBOX(w, h, d, p = 0.42, taperTop = 1, taperBot = 1, seg = 28) {
  const key = [w, h, d, p, taperTop, taperBot, seg].join(',');
  if (_sboxCache.has(key)) return _sboxCache.get(key);
  const g = new THREE.SphereGeometry(1, seg, Math.round(seg * 0.75));
  g.rotateY(Math.PI); // seam to the back
  const pos = g.attributes.position;
  const f = (v) => Math.sign(v) * Math.pow(Math.abs(v), p);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const t = (y + 1) / 2;
    const tp = taperBot + (taperTop - taperBot) * t;
    pos.setXYZ(i, f(x) * w / 2 * tp, f(y) * h / 2, f(z) * d / 2 * (0.5 + 0.5 * tp));
  }
  g.computeVertexNormals();
  _sboxCache.set(key, g);
  return g;
}
