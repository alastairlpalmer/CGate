import * as THREE from 'three';
import { clay, mesh, RBOX } from '../util.js';

// Flow lines between islands: an arc with moving dashes, packets that travel along it,
// a port at each end, and a pulse when a packet arrives.
let dashTex = null;
function dashes() {
  if (dashTex) return dashTex;
  const c = document.createElement('canvas'); c.width = 64; c.height = 4;
  const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 64, 4); g.fillStyle = '#fff'; g.fillRect(0, 0, 38, 4);
  dashTex = new THREE.CanvasTexture(c); dashTex.wrapS = dashTex.wrapT = THREE.RepeatWrapping;
  return dashTex;
}

export function makeFlow(ctx, a, b, { lift = 6, packets = 3, speed = 5, kind = 'dot', color, packetColor, cardTex = null, startPort = true, endPort = true } = {}) {
  const { world, updaters, theme } = ctx;
  const g = new THREE.Group(); world.add(g);
  const mid = a.clone().add(b).multiplyScalar(0.5); mid.y = Math.max(a.y, b.y) + lift;
  const curve = new THREE.QuadraticBezierCurve3(a.clone(), mid, b.clone());
  const len = curve.getLength();

  const tex = dashes().clone(); tex.needsUpdate = true; tex.repeat.set(len / 1.1, 1);
  const lineM = new THREE.MeshBasicMaterial({ color: color ?? theme.flow, alphaMap: tex, transparent: true, opacity: 0.95, depthWrite: false, toneMapped: false });
  lineM.userData.flow = 1;
  const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 96, 0.07, 6, false), lineM);
  tube.userData.noAO = true; g.add(tube);
  // faint solid guide under the dashes
  const guideM = new THREE.MeshBasicMaterial({ color: color ?? theme.flow, transparent: true, opacity: 0.18, depthWrite: false, toneMapped: false });
  guideM.userData.flow = 1;
  const guide = new THREE.Mesh(new THREE.TubeGeometry(curve, 96, 0.05, 6, false), guideM); guide.userData.noAO = true; g.add(guide);

  // ports
  const portM = new THREE.MeshBasicMaterial({ color: color ?? theme.flow, toneMapped: false, transparent: true, opacity: 0.9, depthWrite: false });
  portM.userData.flow = 1;
  const pulseM = new THREE.MeshBasicMaterial({ color: color ?? theme.flow, toneMapped: false, transparent: true, opacity: 0.6, depthWrite: false });
  pulseM.userData.flow = 1;
  const port = (p) => {
    const q = new THREE.Group(); q.position.copy(p).setY(p.y + 0.03);
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.55, 0.72, 40), portM); ring.rotation.x = -Math.PI / 2; q.add(ring);
    const dot = new THREE.Mesh(new THREE.CircleGeometry(0.28, 24), portM); dot.rotation.x = -Math.PI / 2; q.add(dot);
    q.traverse((o) => { o.userData.noAO = true; });
    g.add(q); return q;
  };
  if (startPort) port(a);
  const end = endPort ? port(b) : new THREE.Group();
  if (!endPort) { end.position.copy(b); g.add(end); }
  const pulse = new THREE.Mesh(new THREE.RingGeometry(0.75, 0.9, 40), pulseM); pulse.rotation.x = -Math.PI / 2; pulse.userData.noAO = true; pulse.visible = endPort; end.add(pulse);

  // packets
  const pk = [];
  for (let i = 0; i < packets; i++) {
    let o;
    if (kind === 'card') {
      o = new THREE.Group();
      o.add(mesh(RBOX(0.9, 1.2, 0.05, 0.04, 1), clay('#ffffff', { roughness: 0.5 })));
      if (cardTex) { const f = new THREE.Mesh(new THREE.PlaneGeometry(0.86, 1.16), new THREE.MeshBasicMaterial({ map: cardTex, toneMapped: false })); f.position.z = 0.03; o.add(f); const f2 = f.clone(); f2.rotation.y = Math.PI; f2.position.z = -0.03; o.add(f2); }
    } else {
      const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(packetColor ?? theme.packet), toneMapped: false });
      m.userData.packet = 1;
      o = new THREE.Mesh(new THREE.SphereGeometry(0.26, 16, 12), m);
      const halo = new THREE.Mesh(new THREE.SphereGeometry(0.42, 16, 12), new THREE.MeshBasicMaterial({ color: m.color, transparent: true, opacity: 0.25, depthWrite: false, toneMapped: false }));
      halo.material.userData.packet = 1; o.add(halo);
    }
    o.traverse((q) => { q.userData.noAO = true; q.castShadow = false; });
    g.add(o); pk.push(o);
  }
  const tmp = new THREE.Vector3(), tan = new THREE.Vector3();
  updaters.push((t) => {
    tex.offset.x = -t * speed / 1.1;
    const per = len / speed / packets;
    for (let i = 0; i < packets; i++) {
      const u = (((t / per + i) / packets) % 1 + 1) % 1;
      const o = pk[i];
      curve.getPointAt(u, tmp); o.position.copy(tmp);
      const s = Math.min(1, u / 0.06, (1 - u) / 0.06);
      o.scale.setScalar(Math.max(0.001, s));
      if (kind === 'card') { curve.getTangentAt(u, tan); o.rotation.set(0, Math.atan2(tan.x, tan.z) + Math.PI / 2, 0); o.rotation.z = Math.sin(t * 2 + i) * 0.1; }
    }
    const k = ((t / per) % 1 + 1) % 1; // time since the last arrival, 0..1
    pulse.scale.setScalar(1 + k * 1.6); pulseM.opacity = 0.6 * (1 - k);
  });
  return { curve, group: g, mid: curve.getPoint(0.5) };
}
