import * as THREE from 'three';
import { rand, rr, setSeed } from './util.js';

function canvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return [c, c.getContext('2d')];
}
function toTex(c, repeat = true, srgb = true) {
  const t = new THREE.CanvasTexture(c);
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.needsUpdate = true;
  if (repeat) t.userData.world = true; // a painted, tiled world surface (style.js may replace it with a flat colour)
  return t;
}

// sandy gravel ground, like a dry desert yard
export function sandTexture() {
  setSeed(11);
  const [c, g] = canvas(512, 512);
  g.fillStyle = '#d3b791'; g.fillRect(0, 0, 512, 512);
  // soft blotches
  for (let i = 0; i < 70; i++) {
    const x = rand() * 512, y = rand() * 512, r = rr(20, 70);
    const grd = g.createRadialGradient(x, y, 0, x, y, r);
    const tone = rand() < 0.5 ? '200,165,122' : '226,198,160';
    grd.addColorStop(0, `rgba(${tone},0.35)`); grd.addColorStop(1, `rgba(${tone},0)`);
    g.fillStyle = grd;
    for (const ox of [-512, 0, 512]) for (const oy of [-512, 0, 512]) { g.save(); g.translate(ox, oy); g.fillRect(x - r, y - r, r * 2, r * 2); g.restore(); }
  }
  // gravel specks
  const cols = ['#b89670', '#e8d3b2', '#9c7c5c', '#c9a27a', '#f1e2c8', '#8a6f55'];
  for (let i = 0; i < 5000; i++) {
    g.fillStyle = cols[(rand() * cols.length) | 0];
    const s = rr(0.8, 2.6);
    g.globalAlpha = rr(0.35, 0.9);
    g.fillRect(rand() * 512, rand() * 512, s, s);
  }
  g.globalAlpha = 1;
  return toTex(c);
}

// board-and-batten wall cladding, tan
export function wallTexture() {
  setSeed(5);
  const [c, g] = canvas(256, 256);
  g.fillStyle = '#d2b48f'; g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 600; i++) {
    g.fillStyle = rand() < 0.5 ? 'rgba(120,90,60,0.06)' : 'rgba(255,240,220,0.06)';
    g.fillRect(rand() * 256, rand() * 256, rr(1, 3), rr(10, 40));
  }
  for (let x = 0; x < 256; x += 32) {
    g.fillStyle = 'rgba(110,80,55,0.35)'; g.fillRect(x, 0, 2, 256);
    g.fillStyle = 'rgba(255,240,220,0.35)'; g.fillRect(x + 2, 0, 3, 256);
  }
  return toTex(c);
}

// red brick pavers under the shed-row overhangs
export function paverTexture() {
  setSeed(9);
  const [c, g] = canvas(256, 256);
  g.fillStyle = '#7c3f31'; g.fillRect(0, 0, 256, 256);
  const bw = 64, bh = 32;
  for (let row = 0; row < 256 / bh; row++) {
    const off = (row % 2) * bw / 2;
    for (let col = -1; col < 256 / bw + 1; col++) {
      const x = col * bw + off, y = row * bh;
      const l = rr(-14, 10);
      g.fillStyle = `rgb(${158 + l},${82 + l * 0.6},${64 + l * 0.5})`;
      g.fillRect(x + 2, y + 2, bw - 4, bh - 4);
    }
  }
  return toTex(c);
}

// sign board with text (used on posts / buildings)
export function signTexture(text, { bg = '#f4efe4', fg = '#2b2b2b', w = 512, h = 160, font = 'bold 84px Arial, Helvetica, sans-serif', border = '#3a3a3a' } = {}) {
  const [c, g] = canvas(w, h);
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  g.strokeStyle = border; g.lineWidth = 10; g.strokeRect(8, 8, w - 16, h - 16);
  g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
  const lines = text.split('\n');
  // fit the text inside the border
  let size = parseInt(font.match(/(\d+)px/)[1], 10);
  const fam = font.replace(/^.*?\d+px\s*/, ''), weight = font.split(' ')[0];
  const fits = () => { g.font = `${weight} ${size}px ${fam}`; return lines.every((ln) => g.measureText(ln).width < w * 0.84) && size * lines.length * 1.15 < h * 0.8; };
  while (size > 10 && !fits()) size -= 2;
  const lh = size * 1.12;
  lines.forEach((ln, i) => g.fillText(ln, w / 2, h / 2 + (i - (lines.length - 1) / 2) * lh + size * 0.04));
  return toTex(c, false);
}

// floating tech label (white pill with a soft shadow; pill is 640x200 inside a 680x240 picture)
export const LABEL_PAD = { w: 680, h: 240, x: 20, y: 14 };
export function labelTexture(title, sub, theme = 'white') {
  const [c, g] = canvas(LABEL_PAD.w, LABEL_PAD.h);
  const X = LABEL_PAD.x, Y = LABEL_PAD.y, r = 34;
  g.shadowColor = 'rgba(28,74,74,0.25)'; g.shadowBlur = 18; g.shadowOffsetY = 5;
  g.fillStyle = '#ffffff';
  g.beginPath(); g.roundRect(X, Y, 640, 200, r); g.fill();
  g.shadowColor = 'transparent';
  g.strokeStyle = theme === 'teal' ? 'rgba(136,180,165,0.95)' : 'rgba(36,88,88,0.35)'; g.lineWidth = 4; g.stroke();
  g.fillStyle = '#88B4A5';
  g.beginPath(); g.arc(X + 54, Y + 100, 16, 0, Math.PI * 2); g.fill();
  g.fillStyle = '#1C4A4A'; g.font = '600 64px Montserrat, "Montserrat Fallback", Inter, Arial, Helvetica, sans-serif'; g.textBaseline = 'middle';
  g.fillText(title, X + 92, sub ? Y + 74 : Y + 100);
  if (sub) { g.fillStyle = '#4A5656'; g.font = '500 40px Inter, Arial, Helvetica, sans-serif'; g.fillText(sub, X + 94, Y + 138); }
  return toTex(c, false, false); // drawn after the output pass: keep raw values
}

// soft shadow under a floating island (rounded rectangle, blurred). Uses canvas shadows, which all browsers support.
export function islandShadowTexture(w, d, r) {
  const S = 256, pad = 64, k = (S - pad * 2) / Math.max(w, d);
  const cw = Math.round(w * k + pad * 2), ch = Math.round(d * k + pad * 2);
  const [c, g] = canvas(cw, ch);
  g.shadowColor = 'rgba(0,0,0,1)'; g.shadowBlur = pad * 0.55; g.shadowOffsetX = 4000;
  g.fillStyle = '#000';
  g.beginPath(); g.roundRect(pad - 4000, pad, w * k, d * k, r * k); g.fill();
  const t = toTex(c, false, false);
  return t;
}

// soft round shadow blob
export function blobTexture() {
  const [c, g] = canvas(128, 128);
  const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grd.addColorStop(0, 'rgba(0,0,0,0.55)'); grd.addColorStop(0.5, 'rgba(0,0,0,0.25)'); grd.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
  return toTex(c, false, false);
}

// Page themes. bg: centre, middle, edge (sRGB, drawn after tone mapping). rim: glow lines. side: island side walls.
export const THEMES = {
  // C-Gate colours (palette.js): white page with sage dots, ivory island sides, sage rims, Deep Teal flows
  white: { bg: ['#ffffff', '#fdfdfb', '#f4f5f1'], dot: [30 / 255, 74 / 255, 76 / 255, 0.06], vig: 0, rim: '#9fb5aa', rimGlow: 1.0, ring: '#245858', ringOpacity: 0.22, sky: '#eef2ef', fill: '#eae9e2', side: '#f7f7f7', flow: '#245858', packet: '#1C4A4A', shadow: 0.06 },
  teal: { bg: ['#336a6b', '#245858', '#1C4A4A'], dot: [169 / 255, 188 / 255, 178 / 255, 0.12], vig: 0, rim: '#88B4A5', rimGlow: 1.2, ring: '#88B4A5', ringOpacity: 0.45, sky: '#dfe7e3', fill: '#e2e6e0', side: '#f7f7f7', flow: '#88B4A5', packet: '#88B4A5', shadow: 0.34 },
};
THEMES.light = THEMES.white; // old name
// page: for a page that is white (the C-Gate home hero): plain white with a faint teal dot grid
// (a product canvas), and the dots fade out at the canvas edges, so the canvas has no edge
THEMES.page = { ...THEMES.white, bg: ['#ffffff', '#ffffff', '#ffffff'], dot: [30 / 255, 74 / 255, 76 / 255, 0.16], edgeFade: 1 };
export function backgroundTexture(theme = 'teal') {
  const T = THEMES[theme] ?? THEMES.teal;
  const [c, g] = canvas(1024, 1024);
  g.fillStyle = T.bg[2]; g.fillRect(0, 0, 1024, 1024);
  const grd = g.createRadialGradient(512, 470, 40, 512, 520, 760);
  grd.addColorStop(0.0, T.bg[0]);
  grd.addColorStop(0.5, T.bg[1]);
  grd.addColorStop(1.0, T.bg[2]);
  g.fillStyle = grd; g.fillRect(0, 0, 1024, 1024);
  g.fillStyle = `rgba(${T.dot.slice(0, 3).map((v) => Math.round(v * 255)).join(',')},${T.dot[3]})`;
  for (let y = 16; y < 1024; y += 32) for (let x = 16; x < 1024; x += 32) { g.beginPath(); g.arc(x, y, 1.4, 0, Math.PI * 2); g.fill(); }
  const t = toTex(c, false);
  return t;
}

// mown lawn with soft stripes (stripes run along x, period in metres when repeat = 1/period)
export function lawnTexture() {
  setSeed(23);
  const [c, g] = canvas(512, 512);
  g.fillStyle = '#6f8b72'; g.fillRect(0, 0, 512, 512);
  g.fillStyle = 'rgba(242,245,236,0.10)'; g.fillRect(0, 0, 512, 256);
  const cols = ['#68846b', '#7a957b', '#617c64', '#84a084'];
  for (let i = 0; i < 9000; i++) {
    g.strokeStyle = cols[(rand() * cols.length) | 0];
    g.globalAlpha = rr(0.25, 0.55); g.lineWidth = rr(0.8, 1.6);
    const x = rand() * 512, y = rand() * 512;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + rr(-2, 2), y - rr(2, 6)); g.stroke();
  }
  g.globalAlpha = 1;
  return toTex(c);
}

// pale oak office floor, planks along x (repeat = 1/metres)
export function oakTexture() {
  setSeed(61);
  const [c, g] = canvas(512, 512);
  g.fillStyle = '#e4d6bd'; g.fillRect(0, 0, 512, 512);
  const ph = 512 / 8;
  for (let row = 0; row < 8; row++) {
    const y = row * ph, off = (row * 197) % 512;
    g.fillStyle = `rgba(${150 + rr(-10, 10)},${120 + rr(-10, 10)},${86},${rr(0.04, 0.12)})`; g.fillRect(0, y, 512, ph);
    for (let k = 0; k < 40; k++) { g.fillStyle = 'rgba(150,118,80,0.07)'; g.fillRect(rand() * 512, y + rand() * ph, rr(20, 90), 1.2); }
    g.fillStyle = 'rgba(120,92,62,0.28)'; g.fillRect(0, y, 512, 1.5);
    for (const x of [off, (off + 256) % 512]) g.fillRect(x, y, 1.5, ph);
  }
  return toTex(c);
}

// light tech surface with a fine grid (billing island top)
export function gridTexture() {
  const [c, g] = canvas(256, 256);
  g.fillStyle = '#eaf4ef'; g.fillRect(0, 0, 256, 256);
  g.strokeStyle = 'rgba(74,116,104,0.16)'; g.lineWidth = 2;
  g.beginPath(); g.moveTo(0, 1); g.lineTo(256, 1); g.moveTo(1, 0); g.lineTo(1, 256); g.stroke();
  g.strokeStyle = 'rgba(74,116,104,0.07)'; g.lineWidth = 1.5;
  g.beginPath(); for (const v of [64, 128, 192]) { g.moveTo(0, v); g.lineTo(256, v); g.moveTo(v, 0); g.lineTo(v, 256); } g.stroke();
  return toTex(c);
}

// all-weather gallop surface (dark woodchip/fibre) with hoof lines running along x
export function gallopTexture() {
  setSeed(41);
  const [c, g] = canvas(512, 512);
  g.fillStyle = '#6a4c38'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 6000; i++) {
    g.fillStyle = rand() < 0.5 ? 'rgba(70,48,34,0.55)' : 'rgba(150,112,84,0.45)';
    g.fillRect(rand() * 512, rand() * 512, rr(1, 4), rr(1, 2));
  }
  for (let k = 0; k < 40; k++) {
    const y = rand() * 512;
    g.fillStyle = 'rgba(52,36,26,0.18)'; g.fillRect(0, y, 512, rr(2, 5));
  }
  return toTex(c);
}

// pale yard gravel / swept concrete
export function gravelTexture() {
  setSeed(51);
  const [c, g] = canvas(512, 512);
  g.fillStyle = '#d8d5cb'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 9000; i++) {
    g.fillStyle = rand() < 0.5 ? 'rgba(160,150,132,0.45)' : 'rgba(240,236,226,0.5)';
    g.fillRect(rand() * 512, rand() * 512, rr(1, 3), rr(1, 3));
  }
  return toTex(c);
}

// short dry grass for the small grazing island
export function grassTexture() {
  setSeed(21);
  const [c, g] = canvas(512, 512);
  g.fillStyle = '#8eae5c'; g.fillRect(0, 0, 512, 512);
  const cols = ['#7d9e4e', '#a3c06d', '#6f8f45', '#b5c97e', '#91b062'];
  for (let i = 0; i < 9000; i++) {
    g.strokeStyle = cols[(rand() * cols.length) | 0];
    g.globalAlpha = rr(0.4, 0.9); g.lineWidth = rr(0.8, 1.8);
    const x = rand() * 512, y = rand() * 512;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + rr(-2, 2), y - rr(3, 8)); g.stroke();
  }
  g.globalAlpha = 1;
  return toTex(c);
}

// darker raked sand for the round pen / arena footing
export function footingTexture() {
  setSeed(31);
  const [c, g] = canvas(512, 512);
  g.fillStyle = '#c39a6c'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 4000; i++) {
    g.fillStyle = rand() < 0.5 ? 'rgba(150,112,76,0.5)' : 'rgba(222,190,150,0.45)';
    g.fillRect(rand() * 512, rand() * 512, rr(1, 2.5), rr(1, 2.5));
  }
  for (let y = 0; y < 512; y += 9) { g.fillStyle = 'rgba(120,88,60,0.10)'; g.fillRect(0, y, 512, 2); }
  return toTex(c);
}

// soft darker paths, tyre tracks and hoof-worn patches over the main yard (alpha texture)
export function yardWearTexture(W, D, draw) {
  const S = 40; // px per metre
  const [c, g] = canvas(Math.round(W * S), Math.round(D * S));
  const toPx = (x, z) => [(x + W / 2) * S, (z + D / 2) * S];
  draw({
    g, S, toPx,
    blob(x, z, r, a = 0.3) {
      const [px, py] = toPx(x, z);
      const grd = g.createRadialGradient(px, py, 0, px, py, r * S);
      grd.addColorStop(0, `rgba(120,84,52,${a})`); grd.addColorStop(1, 'rgba(120,84,52,0)');
      g.fillStyle = grd; g.fillRect(px - r * S, py - r * S, r * S * 2, r * S * 2);
    },
    path(pts, width, a = 0.22) {
      g.lineCap = 'round'; g.lineJoin = 'round';
      for (let k = 0; k < 6; k++) {
        g.strokeStyle = `rgba(125,88,56,${a / 3})`; g.lineWidth = width * S * (1 - k * 0.12);
        g.beginPath(); pts.forEach(([x, z], i) => { const [px, py] = toPx(x, z); i ? g.lineTo(px, py) : g.moveTo(px, py); }); g.stroke();
      }
    },
    tracks(pts, gauge = 1.6, a = 0.3) {
      for (const off of [-gauge / 2, gauge / 2]) {
        g.strokeStyle = `rgba(95,66,42,${a})`; g.lineWidth = 0.22 * S; g.lineCap = 'round';
        g.beginPath();
        pts.forEach(([x, z], i) => {
          const [nx, nz] = i < pts.length - 1 ? [pts[i + 1][0] - x, pts[i + 1][1] - z] : [x - pts[i - 1][0], z - pts[i - 1][1]];
          const l = Math.hypot(nx, nz) || 1; const [px, py] = toPx(x - nz / l * off, z + nx / l * off);
          i ? g.lineTo(px, py) : g.moveTo(px, py);
        });
        g.stroke();
      }
    },
  });
  const t = toTex(c, false);
  return t;
}
