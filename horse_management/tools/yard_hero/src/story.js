import * as THREE from 'three';
import { UI_PAD, costCard, racePlanCard, billCard, updateCard, splitCard, ownersCard, payCard, syncCard, stepTag } from './ui.js';

// Story layer: flat cards drawn on top of the 3D scene.
// The camera does not move, so each card is pinned to a 3D point and keeps its place in the picture.
// Units are reference pixels of the 16:9 frame: it is always 1920 units wide, so the cards scale with it.
// The canvas can show a part of a bigger frame (a short, wide band on a laptop: setFrame), and the cards then
// get a scale of their own (cs), so they stay readable when the frame is small.
// The cards come and go in sequence: one event at a time, logged, then sent on to the next step.
export const REF = 1920;
export const STORY_T = 32; // seconds in one loop of the story (at speed 1)

const texCache = {};
function canvasTex(key, w, h, draw) {
  if (texCache[key]) return texCache[key];
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  return (texCache[key] = new THREE.CanvasTexture(c));
}
// soft-edged line, white (tinted by the material colour)
const softLine = () => canvasTex('line', 4, 16, (g) => {
  const grd = g.createLinearGradient(0, 0, 0, 16);
  grd.addColorStop(0, 'rgba(255,255,255,0)'); grd.addColorStop(0.35, '#fff'); grd.addColorStop(0.65, '#fff'); grd.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 4, 16);
});
// anchor dot: solid centre, white ring, faint halo
const dotTex = () => canvasTex('dot', 64, 64, (g) => {
  g.fillStyle = 'rgba(255,255,255,0.3)'; g.beginPath(); g.arc(32, 32, 31, 0, 7); g.fill();
  g.fillStyle = '#fff'; g.beginPath(); g.arc(32, 32, 16, 0, 7); g.fill();
});
const ringTex = () => canvasTex('ring', 128, 128, (g) => {
  g.strokeStyle = '#fff'; g.lineWidth = 5; g.beginPath(); g.arc(64, 64, 58, 0, 7); g.stroke();
});
const glowTex = () => canvasTex('glow', 64, 64, (g) => {
  const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grd.addColorStop(0, '#fff'); grd.addColorStop(0.35, '#fff'); grd.addColorStop(0.5, 'rgba(255,255,255,0.35)'); grd.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
});

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const smooth = (k) => k * k * (3 - 2 * k);
const backOut = (k) => { const c = 1.4; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };
const IN = 0.5, OUT = 0.45; // fade times (s)

export function makeStory(camera, { accent = '#28595A', dark = true } = {}) {
  const scene = new THREE.Scene();
  // the frame: VW x VH css px; the canvas (W x H) shows it from (ox, oy). k: reference units per css px
  let F = { VW: REF, VH: REF * 9 / 16, ox: 0, oy: 0, W: REF, H: REF * 9 / 16, band: false }, k = 1, cs = 1;
  const vis = [0, 0, REF, REF * 9 / 16]; // the part of the frame on the canvas, in reference units
  const cam = new THREE.OrthographicCamera(0, REF, 0, -REF * 9 / 16, -10, 10);
  const accentC = new THREE.Color();
  const setAccent = (hex) => accentC.setHex(parseInt(hex.slice(1), 16), THREE.LinearSRGBColorSpace);
  setAccent(accent);
  let order = 10;
  const plane = (tex, w, h, color) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false, toneMapped: false }));
    if (color) m.material.color = color;
    m.scale.set(w, h, 1); m.renderOrder = order++; m.frustumCulled = false; m.visible = false; scene.add(m); return m;
  };
  const items = [], packets = [];
  const _v = new THREE.Vector3();
  const toRef = (v, out = [0, 0]) => { _v.copy(v).project(camera); out[0] = (F.ox + (_v.x + 1) / 2 * F.W) * k; out[1] = (F.oy + (1 - _v.y) / 2 * F.H) * k; return out; };

  // add one card. spec: { cards: [{tex,w,h}], anchor: Vector3, off: [dx,dy], t: [in, out],
  //   travel: { curve, t0, t1, off0 }, swap: [[t, index]], stem: true, id }
  const add = (spec) => {
    const it = { stem: true, swap: [], ...spec };
    if (it.stem) { it.ping = plane(ringTex(), 1, 1, accentC); it.line = plane(softLine(), 1, 2.4, accentC); it.dot = plane(dotTex(), 13, 13, accentC); }
    it.meshes = it.cards.map((c) => plane(c.tex, c.w + UI_PAD * 2, c.h + UI_PAD * 2));
    items.push(it); return it;
  };
  // a dot that runs along a 3D curve: the logged item going on to the next step
  const addPacket = (curve, t0, t1) => {
    const p = { curve, t: [t0, t1], trail: [0.45, 0.28, 0.14].map((o) => ({ m: plane(glowTex(), 1, 1, accentC), o })), halo: plane(glowTex(), 1, 1, accentC), m: plane(dotTex(), 1, 1, accentC) };
    packets.push(p); return p;
  };

  // In a band (a short, wide canvas) a card can go to the empty space at the side of the islands:
  // it.band = { x: 'left' | 'right' | x, y: 'top' | 'bottom' | y, edge } (reference units of the frame).
  // A card goes to a side only when that side has room for it (edge: the nearest island edge it may
  // reach); else it keeps its own place (it.off).
  const DOCK = 64; // room between a card at the side and the canvas edge
  const bandOff = (it, A) => {
    const b = F.band && it.band; if (!b) return null;
    const hw = (it.cards[0].w / 2) * cs, hh = (Math.max(...it.cards.map((c) => c.h)) / 2) * cs;
    let { x, y } = b;
    if (x === 'left') { x = vis[0] + DOCK + hw; if (x + hw > (b.edge ?? 256)) return null; }
    else if (x === 'right') {
      // bottom right may reach over the billing island's empty right corner
      x = vis[2] - DOCK - hw; if (x - hw < (b.edge ?? (y === 'bottom' ? 1540 : 1690))) return null;
    }
    if (y === 'top') y = vis[1] + 12 * cs + hh;
    // bottom right: sit above the page's pause button (44 px high, 12 px from the bottom)
    else if (y === 'bottom') y = vis[3] - (b.x === 'right' ? 66 * k : 12 * cs) - hh;
    return [x - A[0], y - A[1]];
  };
  let pxPerRef = 1;
  // to whole screen pixels (counted from the canvas edge), so a card's texels sit on the pixels
  const snapX = (x) => vis[0] + Math.round((x - vis[0]) * pxPerRef) / pxPerRef;
  const snapY = (y) => vis[1] + Math.round((y - vis[1]) * pxPerRef) / pxPerRef;
  const A = [0, 0], P0 = [0, 0];
  const update = (time) => {
    const u = ((time % STORY_T) + STORY_T) % STORY_T;
    for (const it of items) {
      const [tIn, tOut] = it.t;
      it.meshes.forEach((m) => { m.visible = false; });
      if (it.line) { it.line.visible = it.dot.visible = it.ping.visible = false; }
      if (u < tIn || u > tOut + OUT) continue;
      const kin = clamp01((u - tIn) / IN), kout = clamp01((u - tOut) / OUT);
      toRef(it.anchor, A);
      let cx, cy, a;
      const tr = it.travel;
      const off = bandOff(it, A) ?? it.off;
      const pinned = !tr || u >= tr.t1;
      const pinT = tr ? tr.t1 : tIn; // when the stem starts to grow
      if (!pinned) {
        const e = smooth(clamp01((u - tr.t0) / (tr.t1 - tr.t0)));
        toRef(tr.curve.getPointAt(e), P0);
        cx = P0[0] + tr.off0[0] + (off[0] - tr.off0[0]) * e;
        cy = P0[1] + tr.off0[1] + (off[1] - tr.off0[1]) * e;
        a = kin;
      } else {
        cx = A[0] + off[0]; cy = A[1] + off[1];
        a = tr ? 1 : clamp01((kin - 0.2) / 0.8);
      }
      const stemK = pinned ? smooth(clamp01((u - pinT) / 0.4)) : 0;
      let idx = 0; for (const [ts, k] of it.swap) if (u >= ts) idx = k;
      const m = it.meshes[idx], c = it.cards[idx];
      const sc = cs * (0.86 + 0.14 * backOut(a)) * (1 - 0.04 * kout);
      const op = a * (1 - kout);
      // keep the whole card on the canvas
      const mx = 10 * cs, hx = (c.w / 2) * sc, hy = (c.h / 2) * sc;
      cx = vis[2] - vis[0] > 2 * (hx + mx) ? Math.min(Math.max(cx, vis[0] + hx + mx), vis[2] - hx - mx) : (vis[0] + vis[2]) / 2;
      cy = vis[3] - vis[1] > 2 * (hy + mx) ? Math.min(Math.max(cy, vis[1] + hy + mx), vis[3] - hy - mx) : (vis[1] + vis[3]) / 2;
      // at rest, the card's top left corner goes on a screen pixel (its picture is drawn 1:1, see setFrame)
      if (pinned && a >= 1 && kout === 0) { cx = snapX(cx - (c.pw * sc) / 2) + (c.pw * sc) / 2; cy = snapY(cy - (c.ph * sc) / 2) + (c.ph * sc) / 2; }
      m.visible = op > 0.003;
      m.material.opacity = op;
      m.scale.set(c.pw * sc, c.ph * sc, 1);
      m.position.set(cx, -(cy - 10 * smooth(kout)), 0);
      // stem from the anchor to the card edge, a dot on the anchor, and a ping when it lands
      if (it.line && stemK > 0) {
        const dx = A[0] - cx, dy = A[1] - cy;
        const hw = (c.w / 2) * sc, hh = (c.h / 2) * sc;
        const te = Math.min(dx ? hw / Math.abs(dx) : 1e9, dy ? hh / Math.abs(dy) : 1e9);
        const fade = 1 - kout;
        if (te < 1) {
          const ex = cx + dx * te, ey = cy + dy * te;
          const sx = A[0] + (ex - A[0]) * stemK, sy = A[1] + (ey - A[1]) * stemK;
          const len = Math.hypot(sx - A[0], sy - A[1]);
          it.line.visible = len > 0.5;
          it.line.position.set((A[0] + sx) / 2, -(A[1] + sy) / 2, 0);
          it.line.rotation.z = Math.atan2(-(sy - A[1]), sx - A[0]);
          it.line.scale.set(len, 2.4 * Math.max(1, cs * 0.9), 1);
          it.line.material.opacity = 0.7 * fade;
        }
        it.dot.visible = true;
        const pop = 1 + 0.5 * Math.sin(Math.PI * clamp01(stemK * 1.4));
        it.dot.scale.set(13 * cs * pop, 13 * cs * pop, 1);
        it.dot.position.set(A[0], -A[1], 0);
        it.dot.material.opacity = fade;
        const kp = clamp01((u - pinT) / 0.9);
        if (kp < 1) {
          it.ping.visible = true;
          const r = (14 + 46 * smooth(kp)) * cs;
          it.ping.scale.set(r, r * 0.45, 1); // flat ellipse: a ring on the ground
          it.ping.position.set(A[0], -A[1], 0);
          it.ping.material.opacity = 0.65 * (1 - kp) * fade;
        }
      }
      it.onUpdate?.(u, op);
    }
    for (const p of packets) {
      const [t0, t1] = p.t;
      const all = [p.m, p.halo, ...p.trail.map((q) => q.m)];
      all.forEach((m) => { m.visible = false; });
      if (u < t0 || u > t1) continue;
      const k = (u - t0) / (t1 - t0), e = smooth(k);
      const env = Math.min(1, k / 0.12, (1 - k) / 0.12);
      const put = (m, ee, size, op) => {
        toRef(p.curve.getPointAt(clamp01(ee)), P0);
        m.visible = op > 0.01; m.position.set(P0[0], -P0[1], 0); m.scale.set(size, size, 1); m.material.opacity = op;
      };
      put(p.halo, e, 44 * cs, env * 0.35);
      put(p.m, e, 19 * cs, env);
      p.trail.forEach((q, i) => put(q.m, e - 0.03 * (i + 1), (15 - i * 3) * cs, env * q.o));
    }
  };

  // always-on step tags (clickable)
  const tags = [];
  const addTag = (id, n, title, sub, anchor, off = [0, 0], offBand = null, brand = null) => {
    const vers = { dark: stepTag(n, title, sub, true, brand), light: stepTag(n, title, sub, false, brand) };
    const m = plane((dark ? vers.dark : vers.light).tex, 1, 1);
    m.renderOrder = 1 + tags.length; // under the cards
    const t = { id, title, anchor, off, offBand, vers, m, box: null };
    tags.push(t); return t;
  };
  // sections: [[tagId, startTime], ...] in story order. The tag of the section that is playing is lit.
  let sections = [];
  const tagWeight = (id, u) => {
    if (!sections.length) return 1;
    let k = sections.length - 1;
    for (let i = 0; i < sections.length; i++) if (u >= sections[i][1]) k = i;
    const prev = sections[(k + sections.length - 1) % sections.length];
    const w = smooth(clamp01(((u - sections[k][1] + STORY_T) % STORY_T) / 0.6));
    return (sections[k][0] === id ? w : 0) + (prev[0] === id ? 1 - w : 0);
  };
  const updateTags = (u) => {
    for (const t of tags) {
      const c = dark ? t.vers.dark : t.vers.light;
      if (t.m.material.map !== c.tex) t.m.material.map = c.tex;
      toRef(t.anchor, A);
      const o = (F.band && t.offBand) || t.off, ts = Math.min(cs, 1.25); // tags grow less than cards
      const hw = (c.w / 2) * ts, hh = (c.h / 2) * ts, m = 8 * ts;
      const pw = c.pw * ts, ph = c.ph * ts;
      const cx = snapX(Math.min(Math.max(A[0] + o[0], vis[0] + hw + m), vis[2] - hw - m) - pw / 2) + pw / 2;
      const cy = snapY(Math.min(Math.max(A[1] + o[1], vis[1] + hh + m), vis[3] - hh - m) - ph / 2) + ph / 2;
      t.m.visible = true;
      t.m.material.opacity = 0.42 + 0.58 * tagWeight(t.id, u);
      t.m.scale.set(c.pw * ts, c.ph * ts, 1);
      t.m.position.set(cx, -cy, 0);
      t.box = [cx - hw, cy - hh, cx + hw, cy + hh];
    }
  };

  return {
    scene, camera: cam, items, packets, tags, add, addPacket, addTag,
    update(t) { update(t); updateTags(((t % STORY_T) + STORY_T) % STORY_T); },
    setSections(list) { sections = list; },
    // f: { VW, VH, ox, oy, W, H, band, cs } in css px (see the scene's frame()); pr: pixel ratio
    setFrame(f, pr = 1) {
      F = { band: false, ...f }; k = REF / F.VW; cs = f.cs ?? 1;
      vis[0] = F.ox * k; vis[1] = F.oy * k; vis[2] = (F.ox + F.W) * k; vis[3] = (F.oy + F.H) * k;
      cam.left = vis[0]; cam.right = vis[2]; cam.top = -vis[1]; cam.bottom = -vis[3]; cam.updateProjectionMatrix();
      pxPerRef = (F.VW * pr) / REF;
      // draw each card and tag again at the screen pixels it covers: 1 texel = 1 pixel, so the text is sharp
      for (const it of items) for (const c of it.cards) c.setScale?.(pxPerRef * cs);
      for (const t of tags) { t.vers.dark.setScale?.(pxPerRef * Math.min(cs, 1.25)); t.vers.light.setScale?.(pxPerRef * Math.min(cs, 1.25)); }
    },
    setSize(w, h, pr = 1) { this.setFrame({ VW: w, VH: h, ox: 0, oy: 0, W: w, H: h }, pr); },
    get cardScale() { return cs; },
    // for layout checks: a 3D point in reference units, and the part of the frame on the canvas
    refOf(v) { return toRef(v, [0, 0]); },
    get visible() { return vis.slice(); },
    setTheme({ flow }, isDark) { setAccent(flow); dark = isDark; },
    // which tag is under a point (client px relative to the canvas)
    hit(x, y) {
      const X = (F.ox + x) * k, Y = (F.oy + y) * k;
      for (const t of tags) { const b = t.box; if (b && X >= b[0] && X <= b[2] && Y >= b[1] && Y <= b[3]) return t; }
      return null;
    },
  };
}

// ======================================================================
// The story: one horse's month, from the yard to a paid invoice.
// One event at a time: it pops out, is logged, then a dot carries it to the next step.
// R holds the 3D points and flow curves from the scene.
// ======================================================================
export function buildStory(story, R) {
  const V = (a) => a.clone();
  const arc = (a, b, lift = 7) => {
    const mid = a.clone().add(b).multiplyScalar(0.5); mid.y = Math.max(a.y, b.y) + lift;
    return new THREE.QuadraticBezierCurve3(a.clone(), mid, b.clone());
  };
  // Timing rules (seconds at speed 1):
  //  - a card fades in over 0.5 s and out over 0.45 s
  //  - after its last change a card stays at least 2.6 s (big cards 4 s), so it can be read
  //  - the dot that carries an event on starts as the card is marked tracked
  //  - at most three cards on screen, and at most two of them moving
  // Change a time here, then check the frames with ?static=1&t=<seconds>.
  const SEC = { yard: 0, office: 10.6, billing: 21.0 };

  // 1. yard: each cost pops out where it happens, is put on the bill, and goes to the office
  // each cost card is in the colour of its Features tile (palette.js TILE)
  const COSTS = [
    { id: 'farrier', at: R.farrier, off: [4, -242], to: R.recPort, band: { x: 'left', y: 'top' }, o: { tile: 'health', tileTitle: 'Health and farrier', kicker: 'Farrier', title: 'New plates', sub: 'Northern Lark', amount: '£95.00' } },
    { id: 'vet', at: R.vet, off: [-100, -110], to: R.recPort, band: { x: 'left', y: 'bottom' }, o: { tile: 'health', tileTitle: 'Health and farrier', kicker: 'Vet', title: 'Flu jab', sub: 'Northern Lark', amount: '£68.00' } },
    { id: 'transport', at: R.box, off: [-18, -160], to: R.recPort, band: { x: 'left', y: 'top' }, o: { tile: 'extras', tileTitle: 'Extras from the yard', kicker: 'Transport', title: 'Horsebox to Kempton', sub: 'Northern Lark', amount: '£85.00' } },
    { id: 'entry', at: R.entry, off: [119, 162], to: R.workPort, band: { x: 'left', y: 'bottom' }, o: { tile: 'extras', tileTitle: 'Extras from the yard', kicker: 'Race entry', title: 'Kempton 3:15', sub: 'Northern Lark · Sat 19', amount: '£72.00' } },
  ];
  COSTS.forEach((c, i) => {
    const t0 = 0.3 + i * 2.6; // a new cost every 2.6 s
    story.add({ id: c.id, cards: [costCard(c.o, 0), costCard(c.o, 1)], anchor: V(c.at), off: c.off, band: c.band, t: [t0, t0 + 4.2], swap: [[t0 + 1.5, 1]] });
    story.addPacket(arc(c.at, c.to, 7), t0 + 1.6, t0 + 3.4);
  });

  // 2. office: the race plan; a supplier bill comes in; an owner update goes out
  // band: in a short, wide canvas the office and billing cards stack at the right, the yard costs at the left
  story.add({ id: 'plan', cards: [racePlanCard()], anchor: V(R.board), off: [-81, -204], band: { x: 'right', y: 'top', edge: 1690 }, t: [10.6, 14.9] });
  // the bill comes in as the race plan goes, so the two never cover each other at the right
  story.add({ id: 'bill', cards: [billCard(0), billCard(1)], anchor: V(R.billPort), off: [185, -101], band: { x: 'right', y: 'bottom' }, t: [15.3, 19.6], travel: { curve: R.supplyCurve, t0: 15.4, t1: 17.1, off0: [0, -50] }, swap: [[17.7, 1]] });
  story.add({ id: 'update', cards: [updateCard()], anchor: V(R.ownersMid), off: [119, -115], band: { x: 'right', y: 'top', edge: 1690 }, t: [18.8, 22.6], travel: { curve: R.updateCurve, t0: 18.9, t1: 20.9, off0: [0, -54] } });

  // 3. billing: the bill is split, invoices go to the owners, they pay, the books sync
  // in a band, the billing cards take turns at the right: top (update, owners) and bottom (split, pay, sync)
  story.add({ id: 'split', cards: [splitCard()], anchor: V(R.laptop), off: [-261, 85], band: { x: 'right', y: 'bottom' }, t: [21.0, 24.4] });
  R.owners.forEach((o, i) => story.addPacket(o.curve, 22.2 + i * 0.25, 23.2 + i * 0.25));
  story.add({ id: 'owners', cards: [0, 1, 2, 3].map(ownersCard), anchor: V(R.ownersMid), off: [119, -122], band: { x: 'right', y: 'top', edge: 1690 }, t: [23.1, 30.0], swap: [[25.9, 1], [26.7, 2], [27.4, 3]] });
  story.addPacket(arc(R.owners[0].anchor, R.phone, 3), 25.0, 25.9);
  story.add({ id: 'pay', cards: [payCard()], anchor: V(R.phone), off: [-20, 240], band: { x: 'right', y: 'bottom' }, t: [25.6, 28.2], onUpdate: R.onPay });
  story.addPacket(arc(R.phone, R.xero, 4), 27.6, 28.6);
  story.add({ id: 'sync', cards: [syncCard()], anchor: V(R.xero), off: [-173, -74], band: { x: 'right', y: 'bottom' }, t: [28.8, 31.5] });

  // section tags on the island fronts; the one that is playing is lit
  story.addTag('yard', 1, 'Yard & gallops', 'Costs logged as they happen', R.tagYard);
  story.addTag('office', 2, 'Office', 'Race plans · bills in · owner updates', R.tagOffice);
  // in a band, tag 3 moves a little left, so the cards at the bottom right do not cover it
  story.addTag('billing', 3, 'Billing & owners', 'Bills split · owners invoiced · paid', R.tagBilling, [0, 0], [-190, 0], 'equitab');
  story.setSections(Object.entries(SEC));
}
