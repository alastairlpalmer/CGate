import * as THREE from 'three';
import { clay, mesh, at, CYL, RBOX } from '../util.js';
import { gridTexture } from '../textures.js';
import { dashboardTexture, syncTileTexture, phoneScreenTexture, chartBaseTexture, statTexture } from '../ui.js';
import * as P from '../props.js';

// Billing island: the laptop dashboard, the accounting sync tile, the monthly chart, a phone that
// gets the payment notices, and the three owners of one horse. All figures are sample data.
export function buildBilling(ctx, pos) {
  const { world, add, person, updaters, slab } = ctx;
  const W = 24, D = 18;
  const grid = gridTexture(); grid.repeat.set(1 / 4, 1 / 4);
  const topM = new THREE.MeshStandardMaterial({ map: grid, roughness: 0.6 });
  const isl = slab({ type: 'rrect', w: W, d: D, r: 3.5, thick: 1.1, topMaterial: topM });
  isl.position.set(...pos);
  world.add(isl);
  const FACE = -0.5; // turn the UI toward the camera

  // ---- big laptop with the dashboard ----
  const lap = P.laptop(dashboardTexture(), { open: 0.2 });
  lap.scale.setScalar(23);
  add(isl, lap, -1.7, 0, -4.4, FACE);
  // a soft glow plate under the laptop
  const plate = at(mesh(RBOX(9.0, 0.06, 6.4, 0.5, 2), clay('#e5ebe8', { roughness: 0.7 }), { cast: false }), -1.7, 0.03, -4.4);
  plate.rotation.y = FACE; isl.add(plate);

  // ---- accounting sync tile ----
  const tile = P.card(syncTileTexture(), 3.2, 3.2, { depth: 0.26, radius: 0.45 });
  const tileG = new THREE.Group(); tileG.position.set(-8.7, 1.75, -1.2); tileG.rotation.y = FACE + 0.15; isl.add(tileG); tileG.add(tile);
  isl.add(at(mesh(CYL(0.9, 1.0, 0.16, 32), clay('#ffffff', { roughness: 0.4 })), -8.7, 0.08, -1.2));
  isl.add(at(mesh(CYL(0.05, 0.05, 0.3, 8), clay('#cfd6d2')), -8.7, 0.3, -1.2));
  tileG.userData.dynamic = true;
  updaters.push((t) => { tileG.position.y = 2.1 + 0.08 * Math.sin(t * 1.1); });

  // ---- monthly chart: bars grow in, the current month in brand green ----
  const months = ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], vals = [31, 34, 36, 39, 43, 48.3];
  const chart = new THREE.Group(); chart.position.set(-1.4, 0, 4.6); chart.rotation.y = FACE; chart.scale.setScalar(1.2); isl.add(chart);
  chart.add(at(mesh(RBOX(6.4, 0.22, 1.9, 0.08, 2), clay('#ffffff', { roughness: 0.5 })), 0, 0.11, 0));
  const lab = new THREE.Mesh(new THREE.PlaneGeometry(6.2, 0.2 * 6.2 / 8), new THREE.MeshBasicMaterial({ map: chartBaseTexture(months), toneMapped: false }));
  lab.position.set(0, 0.06 + 0.1, 0.955); lab.scale.y = 0.9; lab.userData.noAO = true; chart.add(lab);
  const bars = vals.map((v, i) => {
    const h = (v / 50) * 3.4;
    const b = mesh(RBOX(0.62, 1, 0.62, 0.06, 2), clay(i === 5 ? '#1E4A4C' : '#BFCEC6', { roughness: 0.45 }));
    b.geometry.translate(0, 0.5, 0);
    b.position.set(-2.6 + i * 1.04, 0.22, 0); b.scale.y = h; chart.add(b);
    b.userData.h = h; b.userData.dynamic = true;
    return b;
  });
  // trend line over the bars
  const linePts = vals.map((v, i) => new THREE.Vector3(-2.6 + i * 1.04, 0.22 + (v / 50) * 3.4 + 0.45, 0));
  const lineM = new THREE.MeshBasicMaterial({ color: '#1E4A4C', toneMapped: false });
  const line = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(linePts), 60, 0.045, 6), lineM); line.userData.noAO = true; chart.add(line);
  linePts.forEach((p) => { const d = mesh(new THREE.SphereGeometry(0.1, 12, 8), lineM, { cast: false }); d.position.copy(p); chart.add(d); });
  line.userData.dynamic = true;
  const stat = P.card(statTexture('£48,260', 'Invoiced in December'), 3.0, 1.125, { depth: 0.08, radius: 0.22 });
  stat.position.set(-2.3, 4.2, 0.3); chart.add(stat);
  updaters.push((t) => {
    const u = ((t % 14) + 14) % 14;
    bars.forEach((b, i) => {
      const k = Math.min(1, Math.max(0, (u - i * 0.12) / 0.9));
      const e = 1 - Math.pow(1 - k, 3);
      b.scale.y = Math.max(0.001, b.userData.h * (0.25 + 0.75 * e));
    });
    const kl = Math.min(1, Math.max(0, (u - 1.0) / 0.6));
    line.visible = kl > 0.5;
  });

  // ---- phone pushing notifications ----
  const ph = P.phone(phoneScreenTexture(), 1.6);
  const phG = new THREE.Group(); phG.position.set(5.6, 0.18, 5.6); phG.rotation.y = FACE - 0.1; isl.add(phG);
  isl.add(at(mesh(CYL(1.15, 1.25, 0.18, 32), clay('#ffffff', { roughness: 0.4 })), 5.6, 0.09, 5.6));
  phG.add(ph); ph.rotation.x = -0.1;
  // a soft flash on the phone screen when a payment lands (driven by the story layer)
  const flash = { k: 0 };
  updaters.push(() => { ph.userData.screen.material.color.setScalar(1 + 0.3 * flash.k); });

  // the three owners of Northern Lark, each with a phone, at the back right
  const OWN = [
    { pos: [6.4, -6.6], o: { shirt: '#ececec', jacket: '#22304a', pants: '#2b2f38', boots: '#2a211b', hair: '#9a948c', mouth: 'smile' } },
    { pos: [8.9, -5.0], o: { shirt: '#f3efe6', jacket: '#b98a55', pants: '#2b2f38', boots: '#2a211b', hair: '#1d1511', hairStyle: 'long', skin: '#8d5a3b', mouth: 'smile' } },
    { pos: [10.7, -2.9], o: { shirt: '#e8eef0', jacket: '#3f5a3a', pants: '#5a5246', boots: '#3a2a20', hat: 'cap', hatColor: '#6b5a45', hair: '#6b4a2e', mouth: 'line' } },
  ];
  OWN.forEach(({ pos: [x, z], o }, i) => {
    const p = person(o, 'phone');
    add(isl, p, x, 0, z, FACE - 0.35 - i * 0.12);
    p.userData.J.handR.add(at(mesh(RBOX(0.075, 0.15, 0.012, 0.01, 1), clay('#0f1513', { roughness: 0.3 })), 0, -0.05, 0.05));
  });
  const top = (x, y, z) => isl.localToWorld(new THREE.Vector3(x, y, z));
  return { isl, size: { w: W, d: D }, top, tile: tileG, laptop: lap, flash, owners: OWN.map((q) => q.pos) };
}
