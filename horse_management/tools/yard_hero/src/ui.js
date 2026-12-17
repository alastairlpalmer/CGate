import * as THREE from 'three';
import { CG, TILE } from './palette.js';
import { EQUITAB, equitabMark, equitabLogo } from './brand.js';

// Flat UI pictures drawn on canvases: laptop and phone screens, invoices, notification cards,
// the accounting-sync tile, the whiteboard. All data here is sample data.

// The C-Gate site's fonts: Jost for headings, Inter for text (self-hosted on c-gate.app)
export const FONT_H = 'Jost, "Jost Fallback", Arial, Helvetica, sans-serif';
export const FONT_B = 'Inter, "Inter Fallback", system-ui, Arial, Helvetica, sans-serif';
// C-Gate colours (palette.js). lime is the gold, mint is the sage.
export const C = { teal: CG.teal, green: CG.teal2, mint: CG.sage, lime: CG.gold, ink: CG.charcoal, mute: CG.charcoalLight, line: '#e4e1d8', bg2: CG.ivory, white: '#ffffff', amber: CG.goldDeep, red: CG.rust };

function cv(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; }
function tex(c) { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.needsUpdate = true; return t; }
const rr = (g, x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
const txt = (g, s, x, y, { size = 20, weight = 500, color = C.ink, font = FONT_B, align = 'left', base = 'alphabetic' } = {}) => {
  g.font = `${weight} ${size}px ${font}`; g.fillStyle = color; g.textAlign = align; g.textBaseline = base; g.fillText(s, x, y);
};
const pill = (g, s, x, y, kind) => {
  const map = { Paid: [CG.pillBg, CG.pillFg], Due: ['#F4E6DD', CG.rust], Sent: ['#E2EDF2', CG.info], Overdue: ['#F2DCD3', '#8a3f1f'] };
  const [bg, fg] = map[kind] ?? map.Sent;
  g.font = `600 17px ${FONT_B}`;
  const w = g.measureText(s).width + 26;
  g.fillStyle = bg; rr(g, x, y - 15, w, 30, 15); g.fill();
  txt(g, s, x + 13, y + 6, { size: 17, weight: 600, color: fg });
  return w;
};
// small icons
function icon(g, kind, cx, cy, r, color = CG.pillFg, bg = CG.pillBg) {
  g.fillStyle = bg; g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.fill();
  g.strokeStyle = color; g.fillStyle = color; g.lineWidth = r * 0.16; g.lineCap = 'round'; g.lineJoin = 'round';
  const s = r * 0.5;
  g.beginPath();
  if (kind === 'check') { g.moveTo(cx - s * 0.75, cy); g.lineTo(cx - s * 0.15, cy + s * 0.6); g.lineTo(cx + s * 0.8, cy - s * 0.55); g.stroke(); }
  else if (kind === 'doc') { g.rect(cx - s * 0.6, cy - s * 0.8, s * 1.2, s * 1.6); g.stroke(); g.beginPath(); for (const k of [-0.3, 0.1, 0.5]) { g.moveTo(cx - s * 0.3, cy + s * k); g.lineTo(cx + s * 0.3, cy + s * k); } g.stroke(); }
  else if (kind === 'sync') { g.arc(cx, cy, s * 0.75, -2.6, 0.4); g.stroke(); g.beginPath(); g.arc(cx, cy, s * 0.75, 0.55, 3.5); g.stroke(); g.beginPath(); g.moveTo(cx + s * 0.95, cy - s * 0.25); g.lineTo(cx + s * 0.7, cy + s * 0.3); g.lineTo(cx + s * 0.3, cy - s * 0.1); g.stroke(); g.beginPath(); g.moveTo(cx - s * 0.95, cy + s * 0.25); g.lineTo(cx - s * 0.7, cy - s * 0.3); g.lineTo(cx - s * 0.3, cy + s * 0.1); g.stroke(); }
  else if (kind === 'bell') { g.moveTo(cx - s * 0.65, cy + s * 0.4); g.quadraticCurveTo(cx - s * 0.6, cy - s * 0.8, cx, cy - s * 0.8); g.quadraticCurveTo(cx + s * 0.6, cy - s * 0.8, cx + s * 0.65, cy + s * 0.4); g.closePath(); g.fill(); g.beginPath(); g.arc(cx, cy + s * 0.6, s * 0.2, 0, Math.PI * 2); g.fill(); }
  else if (kind === 'pound') { txt(g, '£', cx, cy + r * 0.36, { size: r * 1.1, weight: 700, color, align: 'center', font: FONT_H }); }
  else if (kind === 'horse') { txt(g, 'H', cx, cy + r * 0.36, { size: r, weight: 700, color, align: 'center', font: FONT_H }); }
}

export const INVOICES = [
  { no: 'INV-0143', to: 'M. Hartley', horse: 'Northern Lark', amt: '£1,870.00', st: 'Paid' },
  { no: 'INV-0142', to: 'Cobham Racing', horse: 'Copper Key', amt: '£3,240.00', st: 'Paid' },
  { no: 'INV-0141', to: 'J. Okafor', horse: 'Silver Tide', amt: '£860.00', st: 'Due' },
  { no: 'INV-0140', to: 'Fenwick Syndicate', horse: 'Hollow Oak', amt: '£2,415.00', st: 'Sent' },
  { no: 'INV-0139', to: 'R. Patel', horse: 'Blue Lantern', amt: '£1,705.00', st: 'Paid' },
];

// Big laptop on the billing island: the office dashboard
export function dashboardTexture() {
  const W = 1600, H = 1000;
  const [c, g] = cv(W, H);
  g.fillStyle = C.bg2; g.fillRect(0, 0, W, H);
  // side bar
  g.fillStyle = C.teal; g.fillRect(0, 0, 250, H);
  // the EquiTab mark (in white) and name: EquiTab is the name of the whole product
  if (equitabMark.complete && equitabMark.naturalWidth) {
    const mh = 30, mw = mh * EQUITAB.markW / EQUITAB.markH;
    const [mc, mg] = cv(Math.ceil(mw), mh);
    mg.drawImage(equitabMark, 0, 0, mw, mh);
    mg.globalCompositeOperation = 'source-in'; mg.fillStyle = '#fff'; mg.fillRect(0, 0, mw, mh);
    g.drawImage(mc, 28, 43);
  }
  txt(g, 'Equi', 94, 69, { size: 30, weight: 700, color: '#fff', font: FONT_H });
  txt(g, 'Tab', 94 + g.measureText('Equi').width, 69, { size: 30, weight: 400, color: '#fff', font: FONT_H });
  const nav = ['Dashboard', 'Horses', 'Owners', 'Invoices', 'Reports', 'Settings'];
  nav.forEach((n, i) => {
    const y = 160 + i * 66;
    if (i === 0) { g.fillStyle = 'rgba(255,255,255,0.10)'; rr(g, 18, y - 34, 214, 52, 10); g.fill(); }
    g.fillStyle = i === 0 ? C.mint : 'rgba(255,255,255,0.35)'; rr(g, 40, y - 18, 20, 20, 5); g.fill();
    txt(g, n, 76, y, { size: 24, weight: i === 0 ? 600 : 500, color: i === 0 ? '#fff' : 'rgba(255,255,255,0.72)' });
  });
  // header
  txt(g, 'December 2026', 300, 86, { size: 46, weight: 700, color: C.teal, font: FONT_H });
  txt(g, '17 horses in training · 9 owners', 302, 124, { size: 22, color: C.mute });
  // sync chip
  g.fillStyle = '#fff'; rr(g, 1180, 50, 370, 60, 30); g.fill(); g.strokeStyle = C.line; g.lineWidth = 2; g.stroke();
  g.fillStyle = CG.meadow; g.beginPath(); g.arc(1212, 80, 9, 0, Math.PI * 2); g.fill();
  txt(g, 'Synced to Xero · 2 min ago', 1232, 88, { size: 22, weight: 600, color: C.teal });
  // KPI cards
  const kpi = [['Invoiced', '£48,260', '+12% on Nov'], ['Paid', '£45,120', '94% of invoiced'], ['Outstanding', '£3,140', '3 invoices due'], ['Next run', '31 Dec', 'Invoices go out']];
  kpi.forEach(([a, b, s], i) => {
    const x = 300 + i * 318, y = 160;
    g.fillStyle = '#fff'; rr(g, x, y, 296, 150, 18); g.fill(); g.strokeStyle = C.line; g.stroke();
    txt(g, a, x + 26, y + 44, { size: 22, weight: 500, color: C.mute });
    txt(g, b, x + 26, y + 102, { size: 46, weight: 700, color: i === 2 ? CG.rust : C.teal, font: FONT_H });
    txt(g, s, x + 26, y + 134, { size: 19, weight: 500, color: i === 0 ? C.green : C.mute });
  });
  // chart card
  g.fillStyle = '#fff'; rr(g, 300, 340, 610, 620, 18); g.fill(); g.strokeStyle = C.line; g.stroke();
  txt(g, 'Invoiced by month', 326, 390, { size: 26, weight: 600, color: C.teal, font: FONT_H });
  const vals = [31, 34, 36, 39, 43, 48.3], months = ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const cx0 = 350, cy0 = 900, ch = 420, bw = 58;
  g.strokeStyle = C.line; g.lineWidth = 2;
  for (let k = 0; k <= 4; k++) { const y = cy0 - (k / 4) * ch; g.beginPath(); g.moveTo(cx0 - 10, y); g.lineTo(880, y); g.stroke(); txt(g, `£${k * 12.5}k`, 880, y - 8, { size: 16, color: C.mute, align: 'right' }); }
  vals.forEach((v, i) => {
    const h = (v / 50) * ch, x = cx0 + 20 + i * 84;
    g.fillStyle = i === 5 ? C.teal : CG.sage300; rr(g, x, cy0 - h, bw, h, [10, 10, 0, 0]); g.fill();
    txt(g, months[i], x + bw / 2, cy0 + 34, { size: 19, color: C.mute, align: 'center' });
  });
  g.strokeStyle = C.teal; g.lineWidth = 4; g.beginPath();
  vals.forEach((v, i) => { const x = cx0 + 20 + i * 84 + bw / 2, y = cy0 - (v / 50) * ch - 26; i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.stroke();
  // invoices table
  g.fillStyle = '#fff'; rr(g, 934, 340, 616, 620, 18); g.fill(); g.strokeStyle = C.line; g.stroke();
  txt(g, 'Invoices', 960, 390, { size: 26, weight: 600, color: C.teal, font: FONT_H });
  txt(g, 'Made from the yard records', 1090, 390, { size: 18, color: C.mute });
  INVOICES.forEach((r, i) => {
    const y = 470 + i * 96;
    g.strokeStyle = C.line; g.beginPath(); g.moveTo(960, y - 46); g.lineTo(1526, y - 46); g.stroke();
    txt(g, r.to, 960, y, { size: 23, weight: 600, color: C.ink });
    txt(g, `${r.no} · ${r.horse}`, 960, y + 30, { size: 18, color: C.mute });
    txt(g, r.amt, 1390, y + 2, { size: 23, weight: 600, color: C.ink, align: 'right' });
    pill(g, r.st, 1410, y - 6, r.st);
  });
  return tex(c);
}

// small laptop screens in the office (several looks)
export function officeScreenTexture(kind = 0) {
  const W = 512, H = 320;
  const [c, g] = cv(W, H);
  g.fillStyle = CG.ivory; g.fillRect(0, 0, W, H);
  g.fillStyle = C.teal; g.fillRect(0, 0, 80, H);
  for (let i = 0; i < 5; i++) { g.fillStyle = i === kind % 5 ? C.mint : 'rgba(255,255,255,0.3)'; rr(g, 22, 30 + i * 40, 36, 12, 6); g.fill(); }
  if (kind === 0) { // horse records list
    txt(g, 'Horses', 100, 44, { size: 26, weight: 700, color: C.teal, font: FONT_H });
    for (let i = 0; i < 6; i++) { const y = 74 + i * 40; g.fillStyle = i % 2 ? '#fff' : '#f3f1ea'; g.fillRect(96, y, 400, 36); g.fillStyle = ['#8a5a32', '#b8b2a8', '#3a2a20', '#a0522d', '#6b4a2e', '#d8d2c8'][i]; g.beginPath(); g.arc(116, y + 18, 10, 0, 7); g.fill(); g.fillStyle = '#d4d6cf'; rr(g, 136, y + 12, 140, 12, 6); g.fill(); g.fillStyle = i === 2 ? CG.sand : CG.sage300; rr(g, 410, y + 10, 70, 16, 8); g.fill(); }
  } else if (kind === 1) { // invoice editor
    txt(g, 'New invoice', 100, 44, { size: 26, weight: 700, color: C.teal, font: FONT_H });
    g.fillStyle = '#fff'; g.strokeStyle = C.line; g.lineWidth = 2; rr(g, 100, 64, 390, 236, 10); g.fill(); g.stroke();
    for (let i = 0; i < 4; i++) { g.fillStyle = '#dcdfd8'; rr(g, 118, 90 + i * 38, 190, 12, 6); g.fill(); g.fillStyle = '#a9b3ad'; rr(g, 400, 90 + i * 38, 70, 12, 6); g.fill(); }
    g.fillStyle = C.teal; rr(g, 360, 250, 116, 34, 6); g.fill();
    txt(g, 'Send', 418, 274, { size: 18, weight: 600, color: '#fff', align: 'center' });
  } else if (kind === 2) { // chart
    txt(g, 'Fees by owner', 100, 44, { size: 26, weight: 700, color: C.teal, font: FONT_H });
    const v = [0.55, 0.8, 0.4, 0.95, 0.65, 0.7];
    v.forEach((k, i) => { g.fillStyle = i === 3 ? C.teal : CG.sage300; rr(g, 112 + i * 62, 290 - k * 200, 40, k * 200, [6, 6, 0, 0]); g.fill(); });
  } else if (kind === 3) { // calendar
    txt(g, 'December', 100, 44, { size: 26, weight: 700, color: C.teal, font: FONT_H });
    for (let r = 0; r < 5; r++) for (let q = 0; q < 7; q++) {
      const x = 100 + q * 56, y = 66 + r * 48;
      g.fillStyle = '#fff'; g.strokeStyle = C.line; rr(g, x, y, 50, 42, 6); g.fill(); g.stroke();
      if ((r * 7 + q) % 5 === 1) { g.fillStyle = (r + q) % 2 ? CG.sage300 : CG.sand; rr(g, x + 5, y + 24, 40, 10, 5); g.fill(); }
    }
  } else { // owner messages
    txt(g, 'Owner updates', 100, 44, { size: 26, weight: 700, color: C.teal, font: FONT_H });
    for (let i = 0; i < 4; i++) { const y = 70 + i * 58; g.fillStyle = '#fff'; g.strokeStyle = C.line; rr(g, 100, y, 390, 50, 10); g.fill(); g.stroke(); g.fillStyle = CG.sage200; g.beginPath(); g.arc(126, y + 25, 14, 0, 7); g.fill(); g.fillStyle = '#d4d6cf'; rr(g, 152, y + 14, 200, 10, 5); g.fill(); rr(g, 152, y + 30, 140, 8, 4); g.fill(); }
  }
  return tex(c);
}

// paper invoice (A4 shape)
export function invoiceTexture(i = 0) {
  const W = 600, H = 848;
  const [c, g] = cv(W, H);
  const r = INVOICES[i % INVOICES.length];
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, W, H);
  g.fillStyle = C.teal; g.fillRect(0, 0, W, 16);
  txt(g, 'Invoice', 48, 104, { size: 54, weight: 700, color: C.teal, font: FONT_H });
  txt(g, r.no, W - 48, 100, { size: 26, weight: 600, color: C.mute, align: 'right' });
  txt(g, 'Bill to', 48, 170, { size: 20, color: C.mute });
  txt(g, r.to, 48, 204, { size: 30, weight: 600, color: C.ink });
  txt(g, 'Horse', 340, 170, { size: 20, color: C.mute });
  txt(g, r.horse, 340, 204, { size: 30, weight: 600, color: C.ink });
  const items = [['Training fees · 31 days', '£1,550.00'], ['Farrier · new plates', '£95.00'], ['Vet · flu jab', '£68.00'], ['Transport · Kempton', '£85.00'], ['Race entry · Kempton', '£72.00']];
  g.strokeStyle = C.line; g.lineWidth = 2;
  items.forEach(([a, b], k) => {
    const y = 300 + k * 70;
    g.beginPath(); g.moveTo(48, y - 42); g.lineTo(W - 48, y - 42); g.stroke();
    if (i === 0) { txt(g, a, 48, y, { size: 24, color: C.ink }); txt(g, b, W - 48, y, { size: 24, weight: 600, color: C.ink, align: 'right' }); }
    else { g.fillStyle = '#e2e0d8'; rr(g, 48, y - 18, 180 + ((k * 53) % 90), 16, 8); g.fill(); rr(g, W - 148, y - 18, 100, 16, 8); g.fill(); }
  });
  g.beginPath(); g.moveTo(48, 650); g.lineTo(W - 48, 650); g.lineWidth = 3; g.strokeStyle = C.teal; g.stroke();
  txt(g, 'Total', 48, 704, { size: 30, weight: 600, color: C.mute });
  txt(g, r.amt, W - 48, 708, { size: 44, weight: 700, color: C.teal, align: 'right', font: FONT_H });
  if (r.st === 'Paid') {
    g.save(); g.translate(430, 790); g.rotate(-0.12);
    g.strokeStyle = C.green; g.lineWidth = 5; rr(g, -90, -34, 180, 62, 12); g.stroke();
    txt(g, 'PAID', 0, 14, { size: 38, weight: 800, color: C.green, align: 'center', font: FONT_H });
    g.restore();
  }
  return tex(c);
}

// toast notification card
export const NOTES = [
  { icon: 'check', title: 'Payment received', body: '£1,870.00 from M. Hartley', tint: [CG.pillBg, CG.pillFg] },
  { icon: 'doc', title: 'Invoice INV-0144 sent', body: 'Cobham Racing · Copper Key', tint: ['#E2EDF2', CG.info] },
  { icon: 'sync', title: 'Synced to Xero', body: '12 transactions · books up to date', tint: [CG.pillBg, CG.pillFg] },
  { icon: 'bell', title: 'Reminder sent', body: 'INV-0141 is due in 3 days', tint: ['#F4E6DD', CG.rust] },
  { icon: 'check', title: 'Payment received', body: '£3,240.00 from Cobham Racing', tint: [CG.pillBg, CG.pillFg] },
];
export function noteTexture(n) {
  const W = 760, H = 200;
  const [c, g] = cv(W, H);
  g.fillStyle = '#ffffff'; rr(g, 0, 0, W, H, 40); g.fill();
  icon(g, n.icon, 92, 100, 52, n.tint[1], n.tint[0]);
  txt(g, n.title, 172, 88, { size: 42, weight: 700, color: C.ink, font: FONT_H });
  txt(g, n.body, 172, 140, { size: 32, weight: 500, color: C.mute });
  txt(g, 'now', W - 40, 66, { size: 26, weight: 500, color: '#8a9190', align: 'right' });
  return tex(c);
}

// accounting sync tile
export function syncTileTexture() {
  const W = 640, H = 640;
  const [c, g] = cv(W, H);
  g.fillStyle = '#ffffff'; rr(g, 0, 0, W, H, 90); g.fill();
  icon(g, 'sync', W / 2, 220, 120, '#ffffff', C.green);
  txt(g, 'Xero', W / 2, 430, { size: 92, weight: 700, color: C.teal, align: 'center', font: FONT_H });
  g.fillStyle = CG.meadow; g.beginPath(); g.arc(W / 2 - 132, 500, 13, 0, 7); g.fill();
  txt(g, 'Connected', W / 2 - 108, 513, { size: 38, weight: 600, color: C.green });
  txt(g, 'Synced 2 min ago', W / 2, 572, { size: 32, weight: 500, color: C.mute, align: 'center' });
  return tex(c);
}

// the EquiTab sign on the billing island: its logo on its cream, and what it does
export function equitabSignTexture() {
  const W = 900, H = 560;
  const [c, g] = cv(W, H);
  g.fillStyle = EQUITAB.cream; rr(g, 0, 0, W, H, 70); g.fill();
  const lh = 300, lw = lh * EQUITAB.logoW / EQUITAB.logoH;
  if (equitabLogo.complete && equitabLogo.naturalWidth) g.drawImage(equitabLogo, (W - lw) / 2, 60, lw, lh);
  txt(g, 'Billing · books · tax', W / 2, 452, { size: 50, weight: 600, color: EQUITAB.green, align: 'center', font: `"Inter Tight", ${FONT_B}` });
  return tex(c);
}

// phone lock screen with stacked notifications
export function phoneScreenTexture() {
  const W = 480, H = 1000;
  const [c, g] = cv(W, H);
  const grd = g.createLinearGradient(0, 0, 0, H); grd.addColorStop(0, CG.teal2); grd.addColorStop(1, C.teal);
  g.fillStyle = grd; g.fillRect(0, 0, W, H);
  txt(g, 'Wednesday 16 December', W / 2, 150, { size: 26, weight: 500, color: 'rgba(255,255,255,0.85)', align: 'center' });
  txt(g, '09:41', W / 2, 270, { size: 116, weight: 600, color: '#fff', align: 'center', font: FONT_H });
  NOTES.slice(0, 3).forEach((n, i) => {
    const y = 360 + i * 140;
    g.fillStyle = 'rgba(255,255,255,0.92)'; rr(g, 24, y, W - 48, 120, 26); g.fill();
    icon(g, n.icon, 76, y + 60, 30, n.tint[1], n.tint[0]);
    txt(g, n.title, 122, y + 52, { size: 25, weight: 700, color: C.ink, font: FONT_H });
    txt(g, n.body, 122, y + 88, { size: 20, weight: 500, color: C.mute });
  });
  g.fillStyle = 'rgba(255,255,255,0.7)'; rr(g, W / 2 - 70, H - 34, 140, 8, 4); g.fill();
  return tex(c);
}

// office whiteboard: the race plan for the next fortnight, in marker colours
export function whiteboardTexture() {
  const W = 900, H = 600;
  const [c, g] = cv(W, H);
  g.fillStyle = '#fbfcfc'; g.fillRect(0, 0, W, H);
  const mk = (s, x, y, col, size = 34, w = 600) => txt(g, s, x, y, { size, weight: w, color: col, font: FONT_H });
  mk('Race plan', 40, 70, '#1d4f8f', 50, 700);
  g.strokeStyle = '#1d4f8f'; g.lineWidth = 4; g.beginPath(); g.moveTo(40, 88); g.lineTo(290, 92); g.stroke();
  mk('Entries close Mon 12:00', 560, 66, '#b3392a', 28, 600);
  const rows = [['Thu 17', 'Newbury 2:40', 'Copper Key', '✓'], ['Sat 19', 'Kempton 3:15', 'Northern Lark', '✓'], ['Tue 22', 'Lingfield 1:50', 'Silver Tide', '•'], ['Sat 26', 'Kempton 2:05', 'Hollow Oak', '?'], ['Wed 30', 'Newbury 1:20', 'Blue Lantern', '?']];
  rows.forEach(([d, r, h, m], i) => {
    const y = 162 + i * 84;
    mk(d, 40, y, '#1d4f8f', 34, 700); mk(r, 180, y, '#26313a', 34, 500); mk(h, 470, y, i === 1 ? CG.meadow : '#26313a', 34, 600);
    mk(m, 820, y, m === '✓' ? CG.meadow : '#b3392a', 40, 700);
    g.strokeStyle = 'rgba(38,49,58,0.12)'; g.lineWidth = 2; g.beginPath(); g.moveTo(40, y + 26); g.lineTo(860, y + 26); g.stroke();
  });
  return tex(c);
}

// wall screen in the office
export function wallScreenTexture() {
  const W = 960, H = 540;
  const [c, g] = cv(W, H);
  g.fillStyle = C.teal; g.fillRect(0, 0, W, H);
  txt(g, 'Month end', 50, 84, { size: 44, weight: 700, color: '#fff', font: FONT_H });
  txt(g, 'Invoices go out 31 Dec', 50, 130, { size: 28, weight: 500, color: C.mint });
  // ring
  g.lineWidth = 30; g.strokeStyle = 'rgba(255,255,255,0.15)'; g.beginPath(); g.arc(760, 300, 130, 0, Math.PI * 2); g.stroke();
  g.strokeStyle = C.lime; g.lineCap = 'round'; g.beginPath(); g.arc(760, 300, 130, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * 0.94); g.stroke();
  txt(g, '94%', 760, 318, { size: 62, weight: 700, color: '#fff', align: 'center', font: FONT_H });
  txt(g, 'paid', 760, 360, { size: 26, color: C.mint, align: 'center' });
  const kp = [['17', 'horses'], ['9', 'owners'], ['£48.3k', 'invoiced']];
  kp.forEach(([a, b], i) => { const y = 240 + i * 92; txt(g, a, 50, y, { size: 52, weight: 700, color: '#fff', font: FONT_H }); txt(g, b, 250, y, { size: 30, color: C.mint }); });
  return tex(c);
}

// small month labels for the 3D bar chart base
export function chartBaseTexture(months) {
  const W = 1024, H = 128;
  const [c, g] = cv(W, H);
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, W, H);
  months.forEach((m, i) => txt(g, m, (i + 0.5) * (W / months.length), 82, { size: 46, weight: 600, color: i === months.length - 1 ? C.teal : C.mute, align: 'center', font: FONT_H }));
  return tex(c);
}

// small card on top of the chart
export function statTexture(big, small) {
  const W = 640, H = 240;
  const [c, g] = cv(W, H);
  g.fillStyle = '#ffffff'; rr(g, 0, 0, W, H, 48); g.fill();
  txt(g, small, 44, 84, { size: 36, weight: 500, color: C.mute });
  txt(g, big, 44, 180, { size: 84, weight: 700, color: C.teal, font: FONT_H });
  g.fillStyle = CG.pillBg; rr(g, 430, 120, 170, 62, 31); g.fill();
  txt(g, '▲ 12%', 515, 164, { size: 34, weight: 700, color: CG.pillFg, align: 'center' });
  return tex(c);
}

// flow chip (small label on the flow lines, drawn in the overlay)
export function chipTexture(text, sub, dark = false) {
  const W = 560, H = 150;
  const [c, g] = cv(W, H);
  g.shadowColor = 'rgba(30,74,76,0.22)'; g.shadowBlur = 16; g.shadowOffsetY = 4;
  g.fillStyle = dark ? C.teal : '#ffffff'; rr(g, 16, 14, W - 32, H - 40, (H - 40) / 2); g.fill();
  g.shadowColor = 'transparent';
  g.fillStyle = C.lime; g.beginPath(); g.arc(70, 14 + (H - 40) / 2, 13, 0, 7); g.fill();
  txt(g, text, 100, sub ? 66 : 84, { size: 40, weight: 700, color: dark ? '#fff' : C.teal, font: FONT_H });
  if (sub) txt(g, sub, 101, 104, { size: 26, weight: 500, color: dark ? C.mint : C.mute });
  const t = new THREE.CanvasTexture(c); t.needsUpdate = true; // raw (drawn after tone mapping)
  return t;
}

// ======================================================================
// Pop-out cards for the story layer, in the style of the Features tiles on c-gate.app
// (C-Gate repo: templates/marketing/_tile.html, static/css/home.input.css .tl-*):
// a tile in the colour of that part of C-Gate, its name in white, and an app window
// (three dots in its bar, ivory body) with the app's own look: small uppercase labels,
// Inter text, white rows, and the green "done" pill.
// Drawn in screen space after tone mapping (raw colours). Sizes are reference pixels
// for a 1920 px wide frame. The story layer draws each card again at the exact number of
// screen pixels it covers (setScale), so a card is never stretched or shrunk: its text stays sharp.
// ======================================================================
export const UI_S = 2;
export const UI_PAD = 30; // room for the drop shadow, each side

// A card picture that can be drawn again at any scale. paint(g, s) draws it in reference pixels
// (the context is already scaled by s and moved by UI_PAD). pw, ph: the picture's size in
// reference pixels after rounding to whole texels (the story layer sizes the card with these).
function uiPicture(w, h, paint) {
  const t = new THREE.CanvasTexture(document.createElement('canvas'));
  t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.magFilter = THREE.LinearFilter;
  const o = {
    tex: t, w, h, s: 0, pw: w + UI_PAD * 2, ph: h + UI_PAD * 2,
    setScale(s) {
      s = Math.min(4, Math.max(0.5, s));
      if (Math.abs(s - o.s) < 0.001) return;
      o.s = s;
      const c = document.createElement('canvas');
      c.width = Math.ceil((w + UI_PAD * 2) * s); c.height = Math.ceil((h + UI_PAD * 2) * s);
      o.pw = c.width / s; o.ph = c.height / s;
      const g = c.getContext('2d');
      g.scale(s, s); g.translate(UI_PAD, UI_PAD);
      paint(g, s);
      if (t.image && t.image.width) t.dispose(); // a new size needs a new GPU texture
      t.image = c; t.needsUpdate = true;
    },
  };
  o.setScale(UI_S);
  return o;
}

// The EquiTab badge: a cream pill with EquiTab's horse mark and its name ("Equi" bold, "Tab" light),
// for the steps that EquiTab does. Right edge at xr, centre at cy. Returns its width.
export function equitabBadge(g, xr, cy, { h = 17 } = {}) {
  const fs = h * 0.6, mh = h * 0.62, mw = mh * EQUITAB.markW / EQUITAB.markH;
  g.save();
  g.font = `800 ${fs}px "Inter Tight", ${FONT_B}`; const w1 = g.measureText('Equi').width;
  g.font = `400 ${fs}px "Inter Tight", ${FONT_B}`; const w2 = g.measureText('Tab').width;
  const w = h * 0.42 + mw + h * 0.22 + w1 + w2 + h * 0.5;
  const x = xr - w;
  g.fillStyle = EQUITAB.cream; rr(g, x, cy - h / 2, w, h, h / 2); g.fill();
  if (equitabMark.complete && equitabMark.naturalWidth) g.drawImage(equitabMark, x + h * 0.42, cy - mh / 2, mw, mh);
  const tx = x + h * 0.42 + mw + h * 0.22, ty = cy + fs * 0.36;
  txt(g, 'Equi', tx, ty, { size: fs, weight: 800, color: EQUITAB.green, font: `"Inter Tight", ${FONT_B}` });
  txt(g, 'Tab', tx + w1, ty, { size: fs, weight: 400, color: EQUITAB.green, font: `"Inter Tight", ${FONT_B}` });
  g.restore();
  return w;
}
// .tl-title and .tl-mock-h ask for "DM Sans"; the site loads no file for it, so a visitor sees the
// browser's sans-serif. The same font list here gives the same result.
const F_TILE = '"DM Sans", "DM Sans Fallback", sans-serif';
const K = { ink: CG.charcoal, mute: CG.charcoalLight, line: 'rgba(42,52,53,0.10)', field: 'rgba(42,52,53,0.16)', row: '#ffffff' };
const HEADER = 31; // the tile's title strip
const INSET = 7;   // tile edge round the window
const CHROME = 13; // the window bar (.tl-chrome)

// a Features tile with an app window. draw(g, x, y, w) draws the window body (x, y: its top left; w: its width).
// brand: 'equitab' puts the EquiTab badge in the title strip (a step that EquiTab does).
function tileCard(w, bodyH, { tint, title, badge, brand }, draw) {
  const h = HEADER + CHROME + bodyH + INSET;
  return uiPicture(w, h, (g, S) => {
  const r = 14, shape = () => rr(g, 0, 0, w, h, r);
  // the site's float shadow (teal tint), then a tight one
  g.shadowColor = 'rgba(30,74,76,0.30)'; g.shadowBlur = 22 * S; g.shadowOffsetY = 9 * S;
  g.fillStyle = tint; shape(); g.fill();
  g.shadowColor = 'rgba(30,74,76,0.14)'; g.shadowBlur = 2 * S; g.shadowOffsetY = 1 * S; shape(); g.fill();
  g.shadowColor = 'transparent';
  // .tl-shade: a little light from the top left, as the photo gives the tile
  const sh = g.createLinearGradient(0, 0, w * 0.5, h);
  sh.addColorStop(0, 'rgba(255,255,255,0.13)'); sh.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = sh; shape(); g.fill();
  txt(g, title, 12, 20.5, { size: 13.5, weight: 600, color: '#ffffff', font: F_TILE });
  if (brand === 'equitab') equitabBadge(g, w - 7, 15.5, { h: 22 }); // a little bigger, so EquiTab reads at a glance
  if (badge) { // .tl-badge: the gold pill
    g.save(); g.font = `600 9.5px ${FONT_B}`; const bw = g.measureText(badge).width + 14;
    g.fillStyle = CG.gold; rr(g, w - 9 - bw, 8, bw, 16, 8); g.fill();
    txt(g, badge, w - 9 - bw / 2, 19.3, { size: 9.5, weight: 600, color: '#2C4650', align: 'center' }); g.restore();
  }
  // the app window (.tl-win): ivory, a bar with three dots, a faint light ring
  const wx = INSET, wy = HEADER, ww = w - INSET * 2, wh = CHROME + bodyH, wr = 8;
  g.save(); g.shadowColor = 'rgba(0,0,0,0.30)'; g.shadowBlur = 12 * S; g.shadowOffsetY = 5 * S;
  g.fillStyle = CG.ivory; rr(g, wx, wy, ww, wh, wr); g.fill(); g.restore();
  g.save(); rr(g, wx, wy, ww, wh, wr); g.clip();
  g.fillStyle = CG.chrome; g.fillRect(wx, wy, ww, CHROME);
  g.fillStyle = 'rgba(42,52,53,0.10)'; g.fillRect(wx, wy + CHROME - 0.75, ww, 0.75);
  g.fillStyle = 'rgba(42,52,53,0.20)'; for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(wx + 9 + i * 7.5, wy + CHROME / 2, 2.2, 0, 7); g.fill(); }
  g.restore();
  g.strokeStyle = 'rgba(255,255,255,0.14)'; g.lineWidth = 1; rr(g, wx - 0.5, wy - 0.5, ww + 1, wh + 1, wr + 0.5); g.stroke();
  draw(g, wx + 10, wy + CHROME, ww - 20);
  });
}

// line icons, drawn in a box of half-size s around (cx, cy). cut = colour for holes.
function glyph(g, kind, cx, cy, s, color, cut) {
  g.save();
  g.strokeStyle = color; g.fillStyle = color; g.lineWidth = s * 0.17; g.lineCap = 'round'; g.lineJoin = 'round';
  g.beginPath();
  if (kind === 'check') {
    g.lineWidth = s * 0.2; g.moveTo(cx - s * 0.6, cy + s * 0.02); g.lineTo(cx - s * 0.15, cy + s * 0.48); g.lineTo(cx + s * 0.65, cy - s * 0.45); g.stroke();
  } else if (kind === 'sync') {
    g.lineWidth = s * 0.16;
    g.arc(cx, cy, s * 0.62, -2.7, 0.15); g.stroke(); g.beginPath(); g.arc(cx, cy, s * 0.62, 0.45, 3.3); g.stroke();
    g.beginPath(); g.moveTo(cx + s * 0.82, cy - s * 0.32); g.lineTo(cx + s * 0.62, cy + s * 0.12); g.lineTo(cx + s * 0.22, cy - s * 0.12); g.stroke();
    g.beginPath(); g.moveTo(cx - s * 0.82, cy + s * 0.32); g.lineTo(cx - s * 0.62, cy - s * 0.12); g.lineTo(cx - s * 0.22, cy + s * 0.12); g.stroke();
  } else if (kind === 'play') {
    g.moveTo(cx - s * 0.3, cy - s * 0.45); g.lineTo(cx + s * 0.5, cy); g.lineTo(cx - s * 0.3, cy + s * 0.45); g.closePath(); g.fill();
  }
  g.restore();
}
const ell = (g, s, maxW) => { if (g.measureText(s).width <= maxW) return s; while (s.length > 1 && g.measureText(s + '…').width > maxW) s = s.slice(0, -1); return s + '…'; };
// .tl-mock-l: small uppercase label
function label(g, s, x, y, { color = K.mute, align = 'left' } = {}) {
  g.save(); g.letterSpacing = '0.9px'; txt(g, s.toUpperCase(), x, y, { size: 8.5, weight: 600, color, align }); g.restore();
}
// .tl-mock-h: the window's heading
function mh(g, s, x, y, { size = 14, align = 'left', color = K.ink } = {}) {
  txt(g, s, x, y, { size, weight: 600, color, align, font: F_TILE });
}
// pill, right-aligned at xr, centred on y. done: the app's green pill; sent: blue; wait: sand; plain: grey
const PILL = { done: [CG.pillBg, CG.pillFg], sent: ['#E2EDF2', CG.info], wait: [CG.sand100, '#7d6638'], plain: ['#E9E5DA', K.mute], due: ['#F4E6DD', CG.rust] };
function status(g, s, xr, y, kind = 'done') {
  const [bg, fg] = PILL[kind] ?? PILL.done;
  g.save(); g.font = `600 9.5px ${FONT_B}`;
  const w = g.measureText(s).width + 14;
  g.fillStyle = bg; rr(g, xr - w, y - 8, w, 16, 8); g.fill();
  txt(g, s, xr - w + 7, y + 3.4, { size: 9.5, weight: 600, color: fg }); g.restore();
  return w;
}
// .tl-mock-in: a white row with a faint border
function field(g, x, y, w, h) {
  g.fillStyle = K.row; rr(g, x, y, w, h, 6); g.fill();
  g.strokeStyle = K.field; g.lineWidth = 0.75; rr(g, x + 0.4, y + 0.4, w - 0.8, h - 0.8, 6); g.stroke();
}

// a cost logged in the yard. stage 0: just logged; stage 1: on the horse's bill
// o: { tile: TILE key, tileTitle, kicker, title, sub, amount }
export function costCard(o, stage = 1) {
  return tileCard(262, 70, { tint: TILE[o.tile], title: o.tileTitle }, (g, x, y, w) => {
    label(g, o.kicker, x, y + 16);
    status(g, stage ? 'On the bill ✓' : 'Logged', x + w, y + 13, stage ? 'done' : 'plain');
    field(g, x - 2, y + 24, w + 4, 38);
    g.font = `600 13px ${F_TILE}`; mh(g, ell(g, o.title, w - 80), x + 6, y + 40, { size: 13 });
    mh(g, o.amount, x + w - 6, y + 40, { size: 13, align: 'right' });
    txt(g, o.sub, x + 6, y + 55, { size: 10, color: K.mute });
  });
}

// the race plan pinned at the office whiteboard (the Door tags tile: racing yards)
export const RACES = [
  ['Thu 17', 'Newbury 2:40', 'Copper Key', 'Declared'],
  ['Sat 19', 'Kempton 3:15', 'Northern Lark', 'Declared'],
  ['Tue 22', 'Lingfield 1:50', 'Silver Tide', 'Entered'],
];
export function racePlanCard() {
  return tileCard(300, 104, { tint: TILE.racing, title: 'Race plan', badge: 'Racing yards' }, (g, x, y, w) => {
    label(g, 'Next runners', x, y + 16);
    txt(g, 'Entries close Mon 12:00', x + w, y + 16, { size: 9.5, weight: 500, color: K.mute, align: 'right' });
    field(g, x - 2, y + 24, w + 4, 72);
    RACES.forEach(([d, race, horse, st], i) => {
      const ry = y + 24 + i * 24;
      if (i) { g.fillStyle = K.line; g.fillRect(x + 4, ry, w - 8, 0.75); }
      const by = ry + 15.5;
      txt(g, d, x + 6, by, { size: 10.5, weight: 600, color: CG.teal });
      txt(g, race.split(' ')[0], x + 44, by, { size: 10.5, weight: 500, color: K.ink });
      txt(g, horse, x + 104, by, { size: 10.5, weight: 600, color: K.ink });
      status(g, st, x + w - 4, ry + 12, st === 'Declared' ? 'done' : 'wait');
    });
  });
}

// a supplier bill arriving, then shared out across the horses (the Feed and hay tile)
export function billCard(stage = 0) {
  return tileCard(262, 70, { tint: TILE.feed, title: 'Feed and hay' }, (g, x, y, w) => {
    label(g, stage ? 'Supplier bill · logged' : 'Supplier bill in', x, y + 16);
    if (stage) status(g, 'Shared ✓', x + w, y + 13, 'done');
    field(g, x - 2, y + 24, w + 4, 38);
    mh(g, 'Feed merchant', x + 6, y + 40, { size: 13 });
    mh(g, '£640.00', x + w - 6, y + 40, { size: 13, align: 'right' });
    txt(g, stage ? 'Split across 17 horses' : 'Hay and haylage · December', x + 6, y + 55, { size: 10, color: K.mute });
  });
}

// the weekly owner update, with a voice note (the Owner updates tile)
export function updateCard() {
  return tileCard(272, 74, { tint: TILE.updates, title: 'Owner updates' }, (g, x, y, w) => {
    label(g, 'Weekly update · Northern Lark', x, y + 16);
    mh(g, 'Worked well on the gallops', x, y + 34, { size: 12.5 });
    // voice row, as on the tile: play button, wave, length
    g.fillStyle = '#ECE8DD'; rr(g, x - 2, y + 43, w + 4, 23, 11.5); g.fill();
    g.fillStyle = CG.teal; g.beginPath(); g.arc(x + 9.5, y + 54.5, 8, 0, 7); g.fill();
    glyph(g, 'play', x + 10.2, y + 54.5, 7, '#ffffff', CG.teal);
    g.fillStyle = CG.sageText;
    for (let i = 0; i < 26; i++) { const bh = 2.5 + 8 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.6)); g.fillRect(x + 24 + i * 3.6, y + 54.5 - bh / 2, 2, bh); }
    txt(g, '0:24', x + 124, y + 58, { size: 9.5, weight: 500, color: K.mute });
    status(g, 'Sent to 3 owners', x + w - 3, y + 54.5, 'done');
  });
}

// one horse's monthly bill, split between its owners (the Owners tile)
export const SPLIT = [
  { name: 'M. Hartley', ini: 'MH', pc: 50, amt: '£935.00', col: CG.teal, fg: CG.gold },
  { name: 'J. Okafor', ini: 'JO', pc: 25, amt: '£467.50', col: CG.sageText, fg: '#ffffff' },
  { name: 'Fenwick Syndicate', short: 'Fenwick Synd.', ini: 'FS', pc: 25, amt: '£467.50', col: CG.gold, fg: CG.teal },
];
export function splitCard() {
  return tileCard(300, 70, { tint: TILE.owners, title: 'Owners' }, (g, x, y, w) => {
    label(g, 'Northern Lark · December', x, y + 16);
    mh(g, 'Bill split 3 ways', x, y + 34, { size: 13 });
    mh(g, '£1,870.00', x + w, y + 34, { size: 13, align: 'right' });
    let bx = x; const bw = w, by = y + 43;
    SPLIT.forEach((o, i) => {
      const sw = bw * o.pc / 100 - (i < 2 ? 3 : 0);
      g.fillStyle = o.col; rr(g, bx, by, sw, 8, 4); g.fill();
      txt(g, `${o.name.startsWith('Fenwick') ? 'Fenwick' : o.name.split(' ')[1]} ${o.pc}%`, bx, by + 21, { size: 10, weight: 600, color: K.mute });
      bx += sw + 3;
    });
  });
}

// the owners' invoices: one row per owner, marked paid as the money comes in (the Invoices and Xero tile)
export function ownersCard(paid = 0) {
  return tileCard(276, 108, { tint: TILE.finances, title: 'Invoices and Xero', brand: 'equitab' }, (g, x, y, w) => {
    label(g, 'Owner invoices · Northern Lark', x, y + 16);
    txt(g, `${paid} of 3 paid`, x + w, y + 16, { size: 9.5, weight: 600, color: paid === 3 ? CG.pillFg : K.mute, align: 'right' });
    field(g, x - 2, y + 24, w + 4, 78);
    SPLIT.forEach((o, i) => {
      const ry = y + 24 + i * 26;
      if (i) { g.fillStyle = K.line; g.fillRect(x + 4, ry, w - 8, 0.75); }
      const cy = ry + 13;
      g.fillStyle = o.col; g.beginPath(); g.arc(x + 14, cy, 8.5, 0, 7); g.fill();
      txt(g, o.ini, x + 14, cy + 2.8, { size: 7.5, weight: 700, color: o.fg, align: 'center' });
      txt(g, o.short ?? o.name, x + 28, cy + 3.6, { size: 10.5, weight: 600, color: K.ink });
      txt(g, o.amt, x + w - 62, cy + 3.6, { size: 10.5, weight: 600, color: K.ink, align: 'right' });
      status(g, i < paid ? 'Paid ✓' : 'Sent', x + w - 5, cy, i < paid ? 'done' : 'sent');
    });
  });
}

// a payment in the owner's portal (the Payment portal tile)
export function payCard() {
  return tileCard(262, 52, { tint: TILE.portal, title: 'Payment portal', brand: 'equitab' }, (g, x, y, w) => {
    g.fillStyle = CG.pillBg; g.beginPath(); g.arc(x + 13, y + 27, 13, 0, 7); g.fill();
    glyph(g, 'check', x + 13, y + 27, 7, CG.pillFg, CG.pillBg);
    label(g, 'Payment received', x + 34, y + 17);
    txt(g, 'now', x + w, y + 17, { size: 9.5, weight: 500, color: K.mute, align: 'right' });
    mh(g, '£935.00 · M. Hartley', x + 34, y + 33, { size: 13 });
    txt(g, 'Paid in the owner portal', x + 34, y + 46, { size: 10, color: K.mute });
  });
}
// the books in Xero (the Invoices and Xero tile)
export function syncCard() {
  return tileCard(250, 52, { tint: TILE.finances, title: 'Invoices and Xero', brand: 'equitab' }, (g, x, y, w) => {
    g.fillStyle = CG.teal; g.beginPath(); g.arc(x + 13, y + 27, 13, 0, 7); g.fill();
    glyph(g, 'sync', x + 13, y + 27, 9, '#ffffff', CG.teal);
    label(g, 'Xero', x + 34, y + 17);
    status(g, 'Synced ✓', x + w, y + 14, 'done');
    mh(g, 'Books up to date', x + 34, y + 33, { size: 13 });
    txt(g, '3 payments matched', x + 34, y + 46, { size: 10, color: K.mute });
  });
}

// numbered section tag: a Deep Teal pill with a gold number (an ivory pill on the teal page)
// brand: 'equitab' adds the EquiTab badge after the title (the part EquiTab does)
export function stepTag(n, title, sub, dark = true, brand = null) {
  const [, m] = cv(2, 2); m.font = `600 15px ${FONT_H}`; const tw = m.measureText(title).width; m.font = `500 12px ${FONT_B}`; const sw = m.measureText(sub).width;
  const bw = brand === 'equitab' ? equitabBadge(m, -1000, -1000, { h: 22 }) + 8 : 0;
  const w = Math.ceil(Math.max(tw + bw, sw) + 76), h = 52;
  return uiPicture(w, h, (g, S) => {
  g.shadowColor = dark ? 'rgba(30,74,76,0.30)' : 'rgba(10,30,31,0.30)'; g.shadowBlur = 18 * S; g.shadowOffsetY = 7 * S;
  g.fillStyle = dark ? CG.teal : CG.ivory; rr(g, 0, 0, w, h, h / 2); g.fill();
  g.shadowColor = 'transparent';
  g.fillStyle = dark ? CG.gold : CG.teal; g.beginPath(); g.arc(26, 26, 14.5, 0, 7); g.fill();
  txt(g, String(n), 26, 31.2, { size: 14, weight: 700, color: dark ? CG.teal : CG.gold, align: 'center', font: FONT_H });
  txt(g, title, 51, 23.5, { size: 15, weight: 600, color: dark ? '#ffffff' : CG.teal, font: FONT_H });
  if (bw) { g.font = `600 15px ${FONT_H}`; equitabBadge(g, 51 + g.measureText(title).width + bw, 18, { h: 22 }); }
  txt(g, sub, 51, 40, { size: 12, weight: 500, color: dark ? 'rgba(255,255,255,0.74)' : K.mute });
  });
}
