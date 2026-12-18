import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { clay, mesh, at, CYL, RBOX } from './util.js';
import { makePerson, poseHuman, groundHuman, POSES } from './person.js';
import { makeHorse, poseHorse, HPOSES, gait } from './horse.js';
import { makeSlab } from './island.js';
import * as P from './props.js';
import { CG } from './palette.js';
import { lawnTexture, gallopTexture, gravelTexture, islandShadowTexture, THEMES } from './textures.js';
import { invoiceTexture } from './ui.js';
import { buildRacing } from './sections/racing.js';
import { buildOffice } from './sections/office.js';
import { buildBilling } from './sections/billing.js';
import { buildSupplier } from './sections/supplier.js';
import { makeFlow } from './sections/flows.js';
import { makeStory, buildStory, STORY_T } from './story.js';
import { makeComposer } from './post.js';
import { cleanStyle, CLEAN } from './style.js';
import { bakeStatic, bakeRigid } from './bake.js';

// App colours (from the EquiTab site): teal, green, mint, lime
// C-Gate colours (palette.js): Deep Teal and gold for the yard's racing colours
export const BRAND = { teal: CG.teal, green: CG.teal2, mint: CG.sage, lime: CG.gold, cream: CG.ivory, ink: CG.charcoal };

const T_CLOSE = { focus: 0.5, band: 0.13, falloff: 0.3, amount: 6 };
// island positions (world): the story runs left to right: yard and gallops -> office -> billing
// The office, billing and supplier islands sit further to the right on screen (SPREAD), with more room
// between the islands; the camera is further away (ZOOM), so each island is smaller and the scene wider.
const SPREAD = 1.3, ZOOM = 1.2;
const SCREEN_RIGHT = [0.836, 0.549]; // the hero camera's right direction on the ground (x, z)
const spread = ([x, y, z]) => {
  const r = (x * SCREEN_RIGHT[0] + (z - 12) * SCREEN_RIGHT[1]) * (SPREAD - 1);
  return [x + r * SCREEN_RIGHT[0], y, z + r * SCREEN_RIGHT[1]];
};
export const LAYOUT = { yard: [0, 0, 0], gallops: [0, -1.6, 25.5], office: spread([39.0, 1.2, 20.9]), billing: spread([31.9, -0.6, 49.7]), supplier: spread([62, 1.0, 26]) };
const heroTarget = [14.7 + 9.5 * SCREEN_RIGHT[0], -1, 22.3 + 9.5 * SCREEN_RIGHT[1]];
const heroPos = [-61.7, 100.1, 138.6].map((v, i) => [14.7, -1, 22.3][i] + (v - [14.7, -1, 22.3][i]) * ZOOM + (heroTarget[i] - [14.7, -1, 22.3][i]));
export const VIEWS = {
  hero: { pos: heroPos, target: heroTarget, fov: 20, tilt: { focus: 0.5, band: 0.36, falloff: 0.35, amount: 1.4 } },
  office: { pos: [23.5, 18.5, 42.9], target: [39.5, 1.2, 20.9], fov: 32, tilt: { focus: 0.5, band: 0.16, falloff: 0.32, amount: 4 } },
  billing: { pos: [14.2, 20, 75.5], target: [32.3, 1.4, 49.9], fov: 32, tilt: { focus: 0.5, band: 0.18, falloff: 0.32, amount: 3.5 } },
  yard: { pos: [-25, 21, 29], target: [-1.5, 0, 1], fov: 30, tilt: { focus: 0.5, band: 0.15, falloff: 0.32, amount: 5 } },
  walker: { pos: [-19.5, 8.5, 20], target: [-8.8, 0.8, 6.8], fov: 32, tilt: T_CLOSE },
  gallops: { pos: [-21, 8, 48], target: [1, -1, 25], fov: 32, tilt: T_CLOSE },
  stables: { pos: [-9.5, 6.5, 9.5], target: [0, 1.0, -2.6], fov: 34, tilt: { focus: 0.42, band: 0.16, falloff: 0.3, amount: 6 } },
};

export function createYard(canvas, opts = {}) {
  const mark = (n) => { try { performance.mark(n); } catch (e) { /* old browser */ } }; // load timeline (DevTools > Performance)
  mark('yard:build');
  let themeName = THEMES[opts.theme] ? (opts.theme === 'light' ? 'white' : opts.theme) : 'white';
  let theme = THEMES[themeName];
  // up to 2: on a 1.5x or 2x screen the cards and their text then stay sharp (adapt lowers it only last)
  const pr = Math.min(window.devicePixelRatio || 1, opts.maxPixelRatio ?? 2);
  let prNow = pr; // drops when frames are slow (adapt)
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: opts.preserve !== false });
  renderer.setPixelRatio(pr);
  const size = () => [Math.max(2, canvas.clientWidth), Math.max(2, canvas.clientHeight)];
  let [W, H] = size();
  renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 0.95;

  const scene = new THREE.Scene();
  scene.background = null; // the page background is drawn in the last post pass
  renderer.setClearColor(0x000000, 0);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.32;

  // ---------- lights ----------
  const sun = new THREE.DirectionalLight('#fff3e3', 3.3);
  sun.position.set(55, 46, 55); sun.target.position.set(21, 0, 26);
  sun.castShadow = true;
  const shadowSize = opts.shadowMap ?? 4096; // a 2048 map makes shadow edges grainy; adapt drops to 2048 on a slow computer
  sun.shadow.mapSize.set(shadowSize, shadowSize);
  Object.assign(sun.shadow.camera, { left: -62, right: 62, top: 54, bottom: -54, near: 5, far: 220 });
  sun.shadow.bias = -0.00025; sun.shadow.normalBias = 0.035; sun.shadow.radius = 2;
  scene.add(sun); scene.add(sun.target);
  const hemi = new THREE.HemisphereLight(theme.sky, '#8f8466', 0.6); scene.add(hemi);
  const fill = new THREE.DirectionalLight(theme.fill, 0.35); fill.position.set(-40, 18, 30); scene.add(fill);

  const updaters = [];
  let dirty = true; // redraw needed while paused
  const camera = new THREE.PerspectiveCamera(27, W / H, 0.5, 600);
  const ropes = [];
  const world = new THREE.Group(); scene.add(world);

  // the clean style (style.js) uses flat colours: it does not paint the ground textures at all (a quicker start)
  const clean = opts.style !== 'detail';
  const ground = (make, rep) => { if (clean) return null; const t = make(); t.repeat.set(rep, rep); return t; };
  const lawnM = new THREE.MeshStandardMaterial({ map: ground(lawnTexture, 1 / 5), roughness: 0.95 });
  const gravelM = new THREE.MeshStandardMaterial({ map: ground(gravelTexture, 1 / 4), roughness: 0.95, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  const gallopM = new THREE.MeshStandardMaterial({ map: ground(gallopTexture, 1 / 4), roughness: 1, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });

  const add = (parent, obj, x = 0, y = 0, z = 0, ry = 0) => {
    obj.position.set(x, y, z); obj.rotation.y = ry; parent.add(obj);
    if (obj.name === 'person') groundHuman(obj, y);
    return obj;
  };
  const person = (o, pose) => { const p = makePerson(o); if (pose) poseHuman(p, POSES[pose] ?? pose); return p; };
  const horse = (o, pose) => { const h = makeHorse(o); if (pose) poseHorse(h, HPOSES[pose] ?? pose); return h; };
  // rope that follows two (or more) anchor objects
  const rope = (anchors, sag = 0.2, r = 0.02, color = '#c9b48a') => {
    const m = new THREE.Mesh(new THREE.BufferGeometry(), clay(color, { roughness: 0.7 }));
    m.castShadow = true;
    world.add(m);
    const pts = anchors.map(() => new THREE.Vector3());
    const item = {
      update() {
        anchors.forEach((a, i) => (a.isVector3 ? pts[i].copy(a) : a.getWorldPosition(pts[i])));
        const parts = [];
        for (let i = 0; i < pts.length - 1; i++) parts.push(P.ropeGeo(pts[i], pts[i + 1], typeof sag === 'number' ? sag : sag[i], r));
        m.geometry.dispose();
        m.geometry = parts.length === 1 ? parts[0] : mergeGeos(parts);
      },
    };
    ropes.push(item);
    return item;
  };
  const rrShape = (w, d, r) => {
    const s = new THREE.Shape(), x = -w / 2, y = -d / 2;
    s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
    s.lineTo(x + w, y + d - r); s.quadraticCurveTo(x + w, y + d, x + w - r, y + d);
    s.lineTo(x + r, y + d); s.quadraticCurveTo(x, y + d, x, y + d - r);
    s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
    return s;
  };
  const flat = (shape, mat, x, y, z) => {
    const g = new THREE.ShapeGeometry(shape, 8); g.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(g, mat); m.position.set(x, y, z); m.receiveShadow = true;
    return m;
  };
  const glowM = () => { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(theme.rim).multiplyScalar(theme.rimGlow), toneMapped: false }); m.userData.rim = 1; return m; };
  // islands share one side material, so a theme change recolours them all
  const sideM = new THREE.MeshStandardMaterial({ color: theme.side, vertexColors: true, roughness: 0.5 });
  const botM = new THREE.MeshStandardMaterial({ color: theme.side, roughness: 0.6 });
  const islands = [];
  const slab = (o) => { const s = makeSlab({ ...o, sideMaterial: sideM, bottomMaterial: botM, rimColor: theme.rim, rimGlow: theme.rimGlow }); islands.push(s); return s; };

  // racing colours used across the yard
  const SILK = { sheet: BRAND.teal, trim: BRAND.lime, pad: BRAND.teal, cap: BRAND.lime, top: BRAND.green, vest: '#173a3b' };
  const ctx = { world, add, person, horse, rope, updaters, glowM, slab, lawnM, gravelM, gallopM, rrShape, flat, SILK, BRAND, clean, get theme() { return theme; } };

  // ======================================================
  // the islands
  // ======================================================
  const { yard, gal, galTop, anchors: yardA } = buildRacing(ctx);
  const office = buildOffice(ctx, LAYOUT.office);
  const billing = buildBilling(ctx, LAYOUT.billing);
  const supplier = buildSupplier(ctx, LAYOUT.supplier);

  // ======================================================
  // flows: records from the yard and gallops into the office, supplier bills into the office,
  // invoices and owner updates from the office to billing, and the books syncing to the accounting tile
  // ======================================================
  world.updateMatrixWorld(true);
  const yardPort = new THREE.Vector3(15.2, 0.02, 3.2);
  makeFlow(ctx, yardPort, office.top(-9.0, 0.02, -2.2), { lift: 7, packets: 4, speed: 6 });
  makeFlow(ctx, galTop(22.5, 0.02, -1.8), office.top(-8.6, 0.02, 3.6), { lift: 6, packets: 3, speed: 5.5 });
  const fSup = makeFlow(ctx, supplier.top(-3.1, 0.02, 0.9), office.top(5.6, 0.02, -4.4), { lift: 5, packets: 2, speed: 4.5 });
  makeFlow(ctx, office.top(1.5, 0.02, 6.2), billing.top(2.6, 0.02, -7.4), { lift: 8, packets: 3, speed: 6, kind: 'card', cardTex: invoiceTexture(0) });
  const fUpd = makeFlow(ctx, office.top(7.6, 0.02, 5.0), billing.top(7.0, 0.02, -3.4), { lift: 6, packets: 2, speed: 5 });
  makeFlow(ctx, billing.top(-6.0, 3.0, -3.0), billing.top(-8.6, 4.0, -1.0), { lift: 1.6, packets: 2, speed: 2.2, startPort: false, endPort: false });

  // soft shadows on an invisible floor below the islands
  const floorY = -10;
  const shadowMs = [];
  for (const isl of islands) {
    const { w, d, r } = isl.userData.size;
    const tex = islandShadowTexture(w + 2, d + 2, r + 1);
    const m = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: theme.shadow, depthWrite: false, toneMapped: false, color: '#000000' });
    m.userData.shadow = 1; shadowMs.push(m);
    const pl = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m);
    pl.rotation.x = -Math.PI / 2;
    isl.updateMatrixWorld(true);
    const c = isl.getWorldPosition(new THREE.Vector3());
    const pad = 64 / ((256 - 128) / Math.max(w + 2, d + 2));
    pl.scale.set(w + 2 + pad * 2, d + 2 + pad * 2, 1);
    pl.rotation.z = -isl.rotation.y;
    pl.position.set(c.x - 2.5, floorY, c.z - 2.0);
    pl.userData.noAO = true; pl.renderOrder = -1; pl.castShadow = false; pl.receiveShadow = false;
    world.add(pl);
  }

  // ======================================================
  // (no ring: the floor shadows give depth)
  // ======================================================

  // ======================================================
  // story layer: pop-out cards pinned to the scene (see story.js)
  // ======================================================
  const story = makeStory(camera, { accent: theme.flow, dark: themeName !== 'teal' });
  {
    const laptopA = billing.top(-1.7, 4.6, -6.3);
    const owners = billing.owners.map(([x, z]) => {
      const anchor = billing.top(x, 1.95, z);
      const mid = laptopA.clone().add(anchor).multiplyScalar(0.5); mid.y += 1.5;
      return { anchor, curve: new THREE.QuadraticBezierCurve3(laptopA.clone(), mid, anchor.clone()) };
    });
    buildStory(story, {
      ...yardA,
      board: office.top(-5.6, 2.9, -3.6), recPort: office.top(-9, 0.4, -2.2), workPort: office.top(-8.6, 0.4, 3.6), billPort: office.top(5.6, 0.3, -4.4), supplyCurve: fSup.curve,
      updateCurve: fUpd.curve, ownersMid: billing.top(8.7, 2.0, -4.8),
      laptop: laptopA, owners, phone: billing.top(5.6, 2.4, 5.6), xero: billing.top(-8.7, 3.8, -1.2),
      onPay: (u, op) => { billing.flash.k = op; },
      tagYard: yardA.tag, tagOffice: office.top(-2.0, -0.5, 7.05), tagBilling: billing.top(-12.05, -0.5, 3.0),
    });
  }
  let labelsOn = opts.labels !== false;

  // the clean product style: flat matte colours, calmer greens and browns (style.js)
  if (opts.style !== 'detail') {
    cleanStyle(world);
    lawnM.color.set(CLEAN.lawn); gallopM.color.set(CLEAN.gallop); gravelM.color.set(CLEAN.gravel);
  }

  // ======================================================
  // merge static meshes (far fewer draw calls)
  // ======================================================
  mark('yard:built');
  if (opts.bake !== false) {
    const stats = islands.map((r) => bakeStatic(r));
    world.userData.bake = stats.reduce((a, b) => ({ before: a.before + b.before, after: a.after + b.after }), { before: 0, after: 0 });
    const dyn = []; world.traverse((o) => { if (o.userData.dynamic) dyn.push(o); });
    dyn.forEach((o) => bakeRigid(o));
  }
  // Small parts of the horses and people (eyes, buckles, hands, hats) cast no shadow: their shadows are
  // a pixel or less, but each one costs a draw call in the shadow pass, every frame.
  world.updateMatrixWorld(true);
  {
    const sc = new THREE.Vector3();
    world.traverse((o) => {
      if (!o.isMesh || !o.castShadow) return;
      let d = o; while (d && !d.userData.dynamic) d = d.parent;
      if (!d) return;
      if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
      o.getWorldScale(sc);
      if (o.geometry.boundingSphere.radius * Math.max(sc.x, sc.y, sc.z) < 0.09) o.castShadow = false;
    });
  }

  // ======================================================
  // camera, controls, post
  // ======================================================
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true; controls.dampingFactor = 0.08;
  controls.minDistance = 6; controls.maxDistance = 170; controls.maxPolarAngle = 1.42;
  controls.zoomSpeed = 0.8; controls.rotateSpeed = 0.6;
  controls.enableZoom = opts.zoom !== false;
  controls.enablePan = opts.pan !== false;
  controls.autoRotate = !!opts.spin; controls.autoRotateSpeed = 0.35;
  // one fixed angle by default: the cards move, the camera does not
  controls.enabled = !!opts.orbit;
  const post = makeComposer(renderer, scene, camera, W, H, { ao: opts.ao !== false && !opts.band, bloom: opts.bloom === true, tilt: opts.tilt !== false && !opts.band, ui: story });
  // band (the home hero): a clean product look, every part in focus: no tilt-shift blur and no film grain
  if (opts.band) post.grain.uniforms.amount.value = 0;
  // The frame: the picture is always a 16:9 frame (VW x VH css px), and the canvas shows the part of it
  // from (ox, oy). A canvas of any shape shows the whole frame ("contain"). With opts.band (a short, wide
  // canvas under the headline on a laptop) the frame is made bigger, so the islands fill the canvas height,
  // and its empty top and bottom are cut off. The cards then get their own scale (cs), so they stay readable.
  // band: the part of the frame's height that must show (the islands, the tags and room for the cards).
  const BAND = { top: 0.16, bottom: 0.88 }; // the part of the 16:9 frame the band shows
  let frame = null;
  const makeFrame = () => {
    const crop = opts.band ? BAND.bottom - BAND.top : 1;
    // a narrow band: the islands reach a little past the 16:9 frame's sides, so keep 4% room each side
    const VH = Math.min(H / crop, (W * 9) / 16 / (opts.band ? 1.08 : 1)), VW = (VH * 16) / 9;
    const mid = opts.band ? (BAND.top + BAND.bottom) / 2 : 0.5;
    // card scale: on screen the cards are W / 1600 of their reference size (0.78 to 1.05)
    const want = 0.88 * Math.min(1.05, Math.max(0.78, W / 1600)); // a little smaller, so they cover less
    const cs = opts.band ? Math.min(2.4, Math.max(1, want / (VW / 1920))) : 1;
    frame = { VW, VH, ox: (VW - W) / 2, oy: mid * VH - H / 2, W, H, band: !!opts.band, cs: opts.cardScale ?? cs };
    camera.aspect = 16 / 9;
    camera.setViewOffset(VW, VH, frame.ox, frame.oy, W, H);
    camera.updateProjectionMatrix();
    story.setFrame(frame, prNow);
    sendTextures();
  };
  // Send every picture to the GPU now (the cards are drawn again for each screen size). Else each card's
  // picture goes to the GPU when the card first shows, and that frame stutters.
  function sendTextures() {
    const send = (t) => { if (t && t.isTexture) renderer.initTexture(t); };
    for (const s of [scene, story.scene]) s.traverse((o) => { for (const m of [].concat(o.material ?? [])) { send(m.map); send(m.alphaMap); send(m.emissiveMap); } });
    for (const it of story.items) for (const c of it.cards) send(c.tex);
    for (const t of story.tags) { send(t.vers?.dark?.tex); send(t.vers?.light?.tex); }
  }
  const fitFov = (fov) => fov; // the frame (setViewOffset) keeps the 16:9 picture at any canvas shape

  // views: smooth camera moves between presets
  let currentView = 'hero', tween = null;
  const tiltNow = { focus: 0.5, band: 0.3, falloff: 0.35, amount: 2 };
  const applyTilt = (tl) => {
    Object.assign(tiltNow, tl);
    if (!frame) { post.setTilt(tiltNow); return; }
    // tilt values are fractions of the frame height (from the bottom): change them to the canvas
    const { VH, oy, H: h } = frame, below = VH - oy - h;
    post.setTilt({ ...tiltNow, focus: (tiltNow.focus * VH - below) / h, band: (tiltNow.band * VH) / h, falloff: (tiltNow.falloff * VH) / h });
  };
  const setView = (name, instant = false) => {
    const v = VIEWS[name] ?? VIEWS.hero; currentView = VIEWS[name] ? name : 'hero';
    if (instant || opts.static || !camera.userData.placed) {
      camera.position.set(...v.pos); controls.target.set(...v.target); camera.fov = fitFov(v.fov); camera.updateProjectionMatrix();
      controls.update(); applyTilt(v.tilt); camera.userData.placed = true; tween = null;
      return;
    }
    tween = { t0: performance.now(), dur: 1500, p0: camera.position.clone(), q0: controls.target.clone(), f0: camera.fov, tl0: { ...tiltNow }, v, f1: fitFov(v.fov) };
  };
  const runTween = () => {
    if (!tween) return;
    const k = Math.min(1, (performance.now() - tween.t0) / tween.dur);
    const e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
    const { v } = tween;
    const p1 = new THREE.Vector3(...v.pos), q1 = new THREE.Vector3(...v.target);
    camera.position.lerpVectors(tween.p0, p1, e);
    camera.position.y += Math.sin(Math.PI * e) * tween.p0.distanceTo(p1) * 0.12;
    controls.target.lerpVectors(tween.q0, q1, e);
    camera.fov = tween.f0 + (tween.f1 - tween.f0) * e; camera.updateProjectionMatrix();
    const tl = {}; for (const key of Object.keys(v.tilt)) tl[key] = tween.tl0[key] + (v.tilt[key] - tween.tl0[key]) * e;
    applyTilt(tl);
    if (k >= 1) tween = null;
  };
  makeFrame();
  setView(opts.view ?? 'hero', true);
  if (opts.cam) { camera.position.set(opts.cam[0], opts.cam[1], opts.cam[2]); controls.target.set(opts.cam[3], opts.cam[4], opts.cam[5]); camera.fov = opts.cam[6] ?? 30; camera.updateProjectionMatrix(); controls.update(); post.setTilt({ amount: 0 }); }

  const resize = () => {
    const [w, h] = size();
    if (w === W && h === H) return;
    W = w; H = h;
    renderer.setSize(W, H, false);
    post.setSize(W, H);
    makeFrame();
    applyTilt({});
    dirty = true;
  };
  let ro = null;
  if (window.ResizeObserver) { ro = new ResizeObserver(resize); ro.observe(canvas); }
  controls.addEventListener('start', () => { tween = null; });

  // section tags are clickable: they send an event, the page decides what to do
  const hitHotspot = (clientX, clientY) => {
    if (!story.scene.visible) return null;
    const r = canvas.getBoundingClientRect();
    return story.hit(clientX - r.left, clientY - r.top, r.width);
  };
  let down = null;
  const onDown = (ev) => { down = [ev.clientX, ev.clientY]; };
  const onUp = (ev) => {
    if (!down || opts.hotspots === false || Math.hypot(ev.clientX - down[0], ev.clientY - down[1]) > 6) { down = null; return; }
    down = null;
    const L = hitHotspot(ev.clientX, ev.clientY);
    if (!L) return;
    if (opts.orbit) setView(L.id === 'yard' ? 'yard' : L.id);
    canvas.dispatchEvent(new CustomEvent('yard:hotspot', { bubbles: true, detail: { id: L.id, title: L.title } }));
    opts.onHotspot?.(L.id);
  };
  const onMove = (ev) => { if (ev.buttons || opts.hotspots === false) return; canvas.style.cursor = hitHotspot(ev.clientX, ev.clientY) ? 'pointer' : ''; };
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointermove', onMove);

  // pause while the canvas is off-screen
  let onScreen = true;
  let io = null;
  if (window.IntersectionObserver) { io = new IntersectionObserver((es) => { onScreen = es[es.length - 1].isIntersecting; }); io.observe(canvas); }

  // adaptive quality: when frames are slow, turn off AO, then use a smaller shadow map, and only then
  // lower the pixel ratio (that one makes the cards and their text soft, so it comes last)
  // A computer that draws a frame in 400 ms or more (WebGL with no graphics chip) blocks the page,
  // and lower quality does not save it: after 4 such frames in a row, stop (yard:slow).
  // One long frame alone is a pause, a hidden tab or the first frames (shaders), so it does not count.
  // The first 3 s after the first frame do not count (shaders and textures still go to the GPU).
  // A laptop that only draws 20 to 25 frames a second keeps playing at a lower quality: the scene
  // stops only when a frame takes 90 ms or more on average at the lowest quality.
  let slow = 0, crawl = 0, lastT = performance.now(), avg = 16;
  let born = lastT, fast = 0, ups = 0;
  const setPr = (v) => { prNow = v; renderer.setPixelRatio(v); post.composer.setPixelRatio(v); post.setSize(W, H); story.setFrame(frame, v); sendTextures(); };
  const stopSlow = () => { playing = false; dirty = true; canvas.dispatchEvent(new CustomEvent('yard:slow', { bubbles: true })); };
  const adapt = () => {
    const now = performance.now(), dt = now - lastT; lastT = now;
    if (now - born < 3000) return;
    if (dt > 400) { crawl += 1; if (crawl >= 4) { crawl = 0; stopSlow(); } return; }
    crawl = 0;
    // a slow frame counts more when it is slower (a 200 ms frame counts 5)
    avg += (dt - avg) * 0.1;
    slow = dt > 50 ? slow + Math.min(Math.floor(dt / 50), 8) : Math.max(0, slow - 1);
    // fast again for 4 s after a drop (a short busy spell: scroll, another tab): back to full sharpness
    fast = dt < 20 && avg < 20 ? fast + dt : 0;
    if (prNow < pr && fast > 4000 && ups < 2) { fast = 0; ups += 1; setPr(Math.min(pr, prNow + 0.25)); }
    if (slow > 45) {
      slow = 0;
      if (post.gtao && post.gtao.enabled) post.gtao.enabled = false;
      else if (renderer.shadowMap.enabled && sun.shadow.mapSize.x > 2048) { sun.shadow.mapSize.set(2048, 2048); sun.shadow.map?.dispose(); sun.shadow.map = null; }
      // the pixel ratio drops only when frames stay slow (under about 30 a second), not for a short spell
      else if (prNow > 1.01) { if (avg > 32) setPr(Math.max(1, prNow - 0.25)); }
      // still very slow at the lowest quality: stop on this frame, so the page stays quick (yard:slow)
      else if (avg > 90) stopSlow();
    }
  };

  const applyTheme = () => {
    post.setBackground({ bg: theme.bg, dot: theme.dot, vig: theme.vig, edgeFade: theme.edgeFade ?? 0 });
    hemi.color.set(theme.sky); fill.color.set(theme.fill);
    sideM.color.set(theme.side); botM.color.set(theme.side);
    shadowMs.forEach((m) => { m.opacity = theme.shadow; });
    const seen = new Set();
    world.traverse((o) => {
      const m = o.material; if (!m || seen.has(m) || !m.userData) return; seen.add(m);
      if (m.userData.rim) { m.color.set(theme.rim); if (m.userData.rim === 1) m.color.multiplyScalar(theme.rimGlow); }
      if (m.userData.flow) m.color.set(theme.flow);
      if (m.userData.packet) m.color.set(theme.packet);
    });
    story.setTheme(theme, themeName !== 'teal');
    dirty = true;
  };
  applyTheme();
  const clock = new THREE.Clock();
  let fixedT = opts.time ?? null;
  // play / pause (people who ask for reduced motion get a still frame with the cards shown)
  const reduce = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  let playing = opts.play ?? !reduce;
  const STILL_T = 23.8; // the still frame for reduced motion: bill split and owner invoices
  let simT = fixedT ?? (playing ? 0 : STILL_T);
  let storyT = simT, speed = opts.speed ?? 1;
  let running = true, raf = 0;
  const step = () => {
    const t = fixedT ?? simT;
    for (const u of updaters) u(t);
    runTween();
    scene.updateMatrixWorld(true);
    for (const r of ropes) r.update();
    controls.update();
    story.scene.visible = labelsOn && currentView === 'hero' && !tween && !opts.cam;
    story.update(fixedT ?? storyT);
    post.render(t);
    dirty = false;
  };
  const loop = () => {
    if (!running) return;
    raf = requestAnimationFrame(loop);
    const dt = Math.min(clock.getDelta(), 0.1);
    if (document.hidden || !onScreen) { lastT = performance.now(); return; }
    if (playing && fixedT === null) { simT += dt; storyT += dt * speed; }
    if (playing || dirty || tween || (opts.orbit && controls.enabled)) { step(); if (playing) adapt(); }
  };
  // Start: send the shaders to the GPU first (in parallel where the browser can), then draw the
  // first frame and start the clocks there, so the story starts at its beginning when the scene shows.
  let firstDone;
  const firstFrame = new Promise((r) => { firstDone = r; });
  const begin = () => {
    if (!running) return;
    step();
    clock.getDelta(); lastT = born = performance.now();
    mark('yard:first-frame');
    firstDone();
    if (!opts.static) loop();
  };
  mark('yard:baked');
  sendTextures();
  const warm = post.warm().catch(() => null).then(() => mark('yard:compiled'));
  Promise.race([warm, new Promise((r) => setTimeout(r, 1500))]).then(begin);

  const setTheme = (name) => {
    if (name === 'light') name = 'white';
    if (!THEMES[name]) return;
    themeName = name; theme = THEMES[name];
    applyTheme();
    if (opts.static) step();
  };

  return {
    renderer, scene, camera, controls, post, story, firstFrame,
    setView, setTheme, step,
    setTime(t) { fixedT = t; storyT = t; step(); },
    setSpeed(v) { speed = Math.max(0.25, Math.min(3, +v || 1)); dirty = true; },
    get speed() { return speed; },
    get storyTime() { return ((fixedT ?? storyT) % STORY_T + STORY_T) % STORY_T; },
    setLabels(v) { labelsOn = !!v; dirty = true; if (opts.static) step(); },
    setPlaying(v) { playing = !!v; if (playing && fixedT !== null) { storyT = fixedT; fixedT = null; } dirty = true; },
    get playing() { return playing; },
    get labels() { return { visible: labelsOn }; },
    storyLength: STORY_T,
    dispose() {
      running = false; cancelAnimationFrame(raf); ro?.disconnect(); io?.disconnect(); controls.dispose();
      canvas.removeEventListener('pointerdown', onDown); canvas.removeEventListener('pointerup', onUp); canvas.removeEventListener('pointermove', onMove);
      renderer.dispose();
    },
    get view() { return currentView; },
    get theme() { return themeName; },
  };
}

import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
function mergeGeos(list) {
  const g = mergeGeometries(list.map((x) => x.index ? x.toNonIndexed() : x), false);
  list.forEach((x) => x.dispose());
  return g;
}
