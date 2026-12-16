import * as THREE from 'three';

// The clean product style (the home hero; your request of 16 December 2026: "more professional, less detail").
// One pass over the finished scene:
// - world surfaces lose their painted textures (lawn, gravel, gallop, oak floor, grid): each gets the
//   average colour of its texture, so the islands read as flat, matte shapes
// - colours get calmer: less saturation and a little lighter, except the C-Gate teals, which stay
//   the accent
// - every surface is matte (no metal shine)
// Screens, cards and other pictures with words (textures not marked "world") keep their pictures.
const _hsl = { h: 0, s: 0, l: 0 };

function averageColour(tex) {
  const img = tex.image;
  if (!img || !img.getContext) return null;
  const n = 16, c = document.createElement('canvas'); c.width = n; c.height = n;
  const g = c.getContext('2d'); g.drawImage(img, 0, 0, n, n);
  const d = g.getImageData(0, 0, n, n).data;
  let r = 0, gg = 0, b = 0;
  for (let i = 0; i < d.length; i += 4) { r += d[i]; gg += d[i + 1]; b += d[i + 2]; }
  const k = 255 * n * n;
  return new THREE.Color().setRGB(r / k, gg / k, b / k, THREE.SRGBColorSpace);
}

export function calm(color, { sat = 0.6, lift = 0.08 } = {}) {
  color.getHSL(_hsl, THREE.SRGBColorSpace);
  const deg = _hsl.h * 360;
  const teal = deg > 160 && deg < 200; // C-Gate teals: the accent stays
  if (!teal && _hsl.s > 0.06) _hsl.s *= sat;
  _hsl.l = _hsl.l + (1 - _hsl.l) * lift;
  color.setHSL(_hsl.h, _hsl.s, _hsl.l, THREE.SRGBColorSpace);
  return color;
}

// flat colours for the main surfaces (sRGB): a light sage lawn, a sand gallop, a soft yard
export const CLEAN = { lawn: '#b3c4b5', gallop: '#d3c7b0', gravel: '#efe8da' };

export function cleanStyle(root, opts = {}) {
  const done = new Set();
  // horses first: coats much calmer (no orange chestnut), so they sit with the rest
  root.traverse((o) => {
    if (!o.userData.horse) return;
    o.traverse((p) => {
      if (!p.isMesh) return;
      for (const m of (Array.isArray(p.material) ? p.material : [p.material])) {
        if (!m || done.has(m) || !m.isMeshStandardMaterial || m.map) continue;
        done.add(m); calm(m.color, { sat: 0.42, lift: 0.04 }); m.metalness = 0; m.roughness = Math.max(m.roughness, 0.78); m.needsUpdate = true;
      }
    });
  });
  root.traverse((o) => {
    if (!o.isMesh || o.userData.shadowPlane) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) {
      if (!m || done.has(m) || !m.isMeshStandardMaterial || m.toneMapped === false) continue;
      done.add(m);
      if (m.map && m.map.userData && m.map.userData.world) {
        const avg = averageColour(m.map);
        if (avg) m.color.multiply(avg);
        m.map = null;
      }
      if (m.map) continue; // a picture (screen, sign): keep its colours
      if (!m.vertexColors) calm(m.color, opts);
      m.metalness = 0;
      m.roughness = Math.max(m.roughness, 0.78);
      m.envMapIntensity = 0.8;
      m.needsUpdate = true;
    }
  });
}
