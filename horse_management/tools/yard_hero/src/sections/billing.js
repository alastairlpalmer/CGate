import * as THREE from 'three';
import { clay, mesh, at, CYL, RBOX } from '../util.js';
import { gridTexture } from '../textures.js';
import { dashboardTexture, syncTileTexture, phoneScreenTexture, chartBaseTexture, statTexture, equitabSignTexture } from '../ui.js';
import { EQUITAB } from '../brand.js';
import * as P from '../props.js';

// Billing island: the laptop dashboard, the accounting sync tile, the monthly chart, a phone that
// gets the payment notices, and the three owners of one horse. All figures are sample data.
export function buildBilling(ctx, pos) {
  const { world, add, person, updaters, slab } = ctx;
  const W = 24, D = 18;
  let grid = null; if (!ctx.clean) { grid = gridTexture(); grid.repeat.set(1 / 4, 1 / 4); }
  const topM = new THREE.MeshStandardMaterial({ map: grid, color: grid ? '#ffffff' : '#f1f2ec', roughness: 0.6 });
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
  // ---- EquiTab: this island is the part EquiTab does ----
  // its sign at the front left, floating like the Xero tile
  const sign = P.card(equitabSignTexture(), 6.2, 3.86, { depth: 0.26, radius: 0.5, color: EQUITAB.cream });
  const signG = new THREE.Group(); signG.position.set(9.0, 2.9, 1.2); signG.rotation.y = FACE; isl.add(signG); signG.add(sign);
  isl.add(at(mesh(CYL(1.2, 1.3, 0.16, 32), clay('#ffffff', { roughness: 0.4 })), 9.0, 0.08, 1.2));
  signG.userData.dynamic = true;
  updaters.push((t) => { signG.position.y = 2.9 + 0.08 * Math.sin(t * 1.1 + 1.3); });
  // a glow round the island's edge in EquiTab's mint and lime, with a light that runs round it
  {
    const shape = isl.userData.shape, N = 240, OUT = 2.6;
    const P2 = shape.getSpacedPoints(N).slice(0, N).map((p) => new THREE.Vector3(p.x, 0, -p.y));
    const nrm = P2.map((p, i) => { const a = P2[(i - 1 + N) % N], b = P2[(i + 1) % N]; const tt = b.clone().sub(a); return new THREE.Vector3(tt.z, 0, -tt.x).normalize(); });
    if (nrm[0].dot(P2[0]) < 0) nrm.forEach((n) => n.negate());
    const pos = [], uv = [], idx = [];
    for (let i = 0; i <= N; i++) {
      const k = i % N, p = P2[k], n = nrm[k];
      pos.push(p.x + n.x * 0.02, 0.03, p.z + n.z * 0.02, p.x + n.x * OUT, 0.03, p.z + n.z * OUT);
      uv.push(i / N, 0, i / N, 1);
    }
    for (let i = 0; i < N; i++) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    geo.setIndex(idx);
    const toV = (hex) => new THREE.Color(hex);
    const glowM = new THREE.ShaderMaterial({
      uniforms: { time: { value: 0 }, cA: { value: toV(EQUITAB.mint) }, cB: { value: toV(EQUITAB.lime) }, cCore: { value: toV('#1f9a68') } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `
        uniform float time; uniform vec3 cA, cB, cCore; varying vec2 vUv;
        void main(){
          float v = vUv.y;
          // a light that runs round the edge, twice per loop
          float run = 0.0;
          for (int k = 0; k < 2; k++) { float d = fract(vUv.x - time * 0.07 + float(k) * 0.5); d = min(d, 1.0 - d); run += exp(-d * d * 900.0); }
          float pulse = 0.82 + 0.18 * sin(time * 1.6);
          float halo = pow(1.0 - v, 1.8) * 0.85 * pulse + run * pow(1.0 - v, 1.2) * 0.6;
          float core = smoothstep(0.07, 0.02, v);
          vec3 col = mix(cA, cB, 0.5 + 0.5 * sin(vUv.x * 6.2832 + time * 0.4));
          col = mix(col, cCore, core * 0.75);
          float a = clamp(halo + core * 0.95, 0.0, 1.0);
          gl_FragColor = vec4(col * a, a); // premultiplied: the page background is added in the last pass
        }`,
      transparent: true, depthWrite: false, toneMapped: false, premultipliedAlpha: true, side: THREE.DoubleSide, blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
    });
    const glow = new THREE.Mesh(geo, glowM);
    glow.userData.noAO = true; glow.userData.dynamic = true; glow.renderOrder = 2; glow.frustumCulled = false;
    isl.add(glow);
    updaters.push((t) => { glowM.uniforms.time.value = t; });
  }

  const top = (x, y, z) => isl.localToWorld(new THREE.Vector3(x, y, z));
  return { isl, size: { w: W, d: D }, top, tile: tileG, laptop: lap, flash, owners: OWN.map((q) => q.pos) };
}
