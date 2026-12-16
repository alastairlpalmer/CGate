import * as THREE from 'three';
import { clay, mesh, at, RBOX } from '../util.js';
import { poseHuman, POSES, walkPose, groundHuman } from '../person.js';
import { oakTexture } from '../textures.js';
import { officeScreenTexture, whiteboardTexture, wallScreenTexture } from '../ui.js';
import * as P from '../props.js';

// Office island: five staff on laptops at a bench desk, the trainer walking near a whiteboard.
// Records come in from the yard, invoices go out to the billing island.
export function buildOffice(ctx, pos) {
  const { world, add, person, updaters, slab } = ctx;
  const W = 20, D = 14;
  const oak = oakTexture(); oak.repeat.set(1 / 4, 1 / 4);
  const floorM = new THREE.MeshStandardMaterial({ map: oak, roughness: 0.7 });
  const isl = slab({ type: 'rrect', w: W, d: D, r: 3, thick: 1.1, topMaterial: floorM });
  isl.position.set(...pos);
  world.add(isl);

  // ---- walls: back (along x) and right (along z), joined by a curved corner ----
  const wallM = clay('#f6f6f3', { roughness: 0.85 });
  const capM = clay('#1E4A4C', { roughness: 0.6 });
  const H = 2.5, th = 0.2, zb = -D / 2 + 0.75, xr = W / 2 - 0.75, cr = 2.25;
  const path = [[-6.6, zb], [W / 2 - 3, zb]];
  for (let i = 1; i <= 8; i++) { const a = -Math.PI / 2 + (i / 8) * (Math.PI / 2); path.push([W / 2 - 3 + Math.cos(a) * cr, -D / 2 + 3 + Math.sin(a) * cr]); }
  path.push([xr, 3.6]);
  for (let i = 0; i < path.length - 1; i++) {
    const [x0, z0] = path[i], [x1, z1] = path[i + 1];
    const len = Math.hypot(x1 - x0, z1 - z0) + 0.02, yaw = Math.atan2(x1 - x0, z1 - z0);
    const seg = new THREE.Group(); seg.position.set((x0 + x1) / 2, 0, (z0 + z1) / 2); seg.rotation.y = yaw;
    seg.add(at(mesh(RBOX(th, H, len, 0.02, 1), wallM), 0, H / 2, 0));
    seg.add(at(mesh(RBOX(th + 0.02, 0.06, len, 0.01, 1), capM), 0, H + 0.03, 0));
    isl.add(seg);
  }
  // wall screen with month-end numbers
  const tv = P.wallScreen(wallScreenTexture(), 3.0); tv.position.set(2.4, 1.55, zb + th / 2 + 0.04); isl.add(tv);
  // low cabinet on the right wall with a plant and race trophies
  isl.add(at(mesh(RBOX(0.55, 0.85, 3.2, 0.04, 1), clay('#eeeeea', { roughness: 0.6 })), xr - 0.4, 0.425, 0.2));
  add(isl, P.trophy(), xr - 0.4, 0.85, -0.6);
  add(isl, P.trophy(), xr - 0.4, 0.85, 0.0).scale.setScalar(0.8);
  add(isl, P.pottedPlant(0.55), xr - 0.4, 0.85, 1.3);
  add(isl, P.pottedPlant(1.15), W / 2 - 2.0, 0, -D / 2 + 1.9);
  add(isl, P.pottedPlant(1.0), -W / 2 + 1.6, 0, D / 2 - 1.6);

  // ---- small meeting table by the window side ----
  {
    const mx = 5.4, mz = 4.2;
    isl.add(at(mesh(new THREE.CylinderGeometry(2.1, 2.1, 0.012, 48), clay('#e5ebe8', { roughness: 0.95 }), { cast: false }), mx, 0.006, mz));
    isl.add(at(mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.045, 32), clay('#f7f7f4', { roughness: 0.5 })), mx, 0.74, mz));
    isl.add(at(mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.72, 10), clay('#1E4A4C')), mx, 0.37, mz));
    isl.add(at(mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.03, 24), clay('#1E4A4C')), mx, 0.015, mz));
    for (const a of [0.6, 2.4, 4.3]) add(isl, P.officeChair('#4F7270'), mx + Math.sin(a) * 1.0, 0, mz + Math.cos(a) * 1.0, a + Math.PI);
    add(isl, P.mug('#D9C393'), mx + 0.2, 0.765, mz - 0.1);
  }

  // ---- bench desk with five people typing ----
  const dx = 2.4, dz = 0.9;
  add(isl, P.benchDesk(6.2, 1.6), dx, 0, dz);
  const staff = [
    { x: -1.6, side: 1, o: { shirt: '#f2f2ee', jacket: '#28595A', pants: '#2f3b4a', hair: '#3a2a20', hairStyle: 'pony', mouth: 'line' } },
    { x: 0.4, side: 1, o: { shirt: '#dfe9f2', pants: '#2b2f38', hair: '#1d1511', mouth: 'line' } },
    { x: 2.4, side: 1, o: { shirt: '#f4efe4', vest: '#1E4A4C', vestStripe: false, pants: '#3d4f6e', hair: '#8a5a32', hairStyle: 'bun', mouth: 'line' } },
    { x: -0.6, side: -1, o: { shirt: '#ffffff', jacket: '#2c4a63', pants: '#2b2f38', hair: '#6b4a2e', hairStyle: 'long', mouth: 'smile', skin: '#c68c6a' } },
    { x: 1.4, side: -1, o: { shirt: '#eef0ec', pants: '#3a3f47', hair: '#2a1d16', mouth: 'smile', skin: '#8d5a3b', beard: true } },
  ];
  const typists = staff.map((s, i) => {
    const z = dz + s.side * 1.08, yaw = s.side > 0 ? Math.PI : 0;
    add(isl, P.officeChair(i % 2 ? '#28595A' : '#1E4A4C'), dx + s.x, 0, z + s.side * 0.04, yaw);
    const p = person(s.o, 'type');
    p.position.set(dx + s.x, 0, z); p.rotation.y = yaw; isl.add(p);
    p.userData.dynamic = true;
    const lap = P.laptop(officeScreenTexture(i), { body: i === 3 ? '#9aa3a8' : '#cfd3d6' });
    add(isl, lap, dx + s.x, 0.75, dz + s.side * 0.33, yaw);
    add(isl, P.mug(i % 2 ? '#D9C393' : '#f2f2ee'), dx + s.x + 0.4, 0.75, dz + s.side * 0.5);
    return { p, i };
  });
  updaters.push((t) => {
    for (const { p, i } of typists) {
      const J = p.userData.J;
      J.elL.rotation.x = -1.02 + 0.07 * Math.sin(t * 13 + i * 1.7);
      J.elR.rotation.x = -1.02 + 0.07 * Math.sin(t * 13 + i * 1.7 + 2.1);
      J.head.rotation.y = 0.18 * Math.sin(t * 0.37 + i * 2.3) * (Math.sin(t * 0.11 + i) > 0.6 ? 1 : 0.15);
    }
  });

  // ---- whiteboard and the trainer walking in front of it ----
  const wbYaw = -0.35, wbX = -5.6, wbZ = -3.6;
  add(isl, P.whiteboard(whiteboardTexture()), wbX, 0, wbZ, wbYaw);
  const n = [Math.sin(wbYaw), Math.cos(wbYaw)], tg = [Math.cos(wbYaw), -Math.sin(wbYaw)];
  const c0 = [wbX + n[0] * 1.45, wbZ + n[1] * 1.45];
  const trainer = person({ shirt: '#e9e4d8', jacket: '#3c4a3e', pants: '#c9b79a', boots: '#4a3426', hat: 'cap', hatColor: '#6b5a45', mouth: 'line' }, 'stand');
  isl.add(trainer); trainer.userData.dynamic = true;
  const faceBoard = Math.atan2(-n[0], -n[1]);
  const faceDesk = (x, z) => Math.atan2(dx - x, dz - z);
  const S = 2.0; // half the walk length
  const ease = (k) => k * k * (3 - 2 * k);
  const lerpA = (a, b, k) => { let d = b - a; while (d > Math.PI) d -= Math.PI * 2; while (d < -Math.PI) d += Math.PI * 2; return a + d * k; };
  updaters.push((t) => {
    const T = 15, u = ((t % T) + T) % T;
    let s, yaw, pose, moving = false;
    const fwd = Math.atan2(tg[0], tg[1]), back = Math.atan2(-tg[0], -tg[1]);
    if (u < 4) { const k = u / 4; s = -S + 2 * S * ease(k); yaw = fwd; moving = true; }
    else if (u < 7.5) { s = S; yaw = lerpA(fwd, faceBoard, Math.min(1, (u - 4) / 0.5)); pose = { ...POSES.point, shR: [-1.5, 0, -0.2], neck: [0, 0.25, 0] }; }
    else if (u < 11.5) { const k = (u - 7.5) / 4; s = S - 2 * S * ease(k); yaw = lerpA(faceBoard, back, Math.min(1, (u - 7.5) / 0.4)); moving = true; }
    else { s = -S; const x = c0[0] - tg[0] * S, z = c0[1] - tg[1] * S; yaw = lerpA(back, faceDesk(x, z), Math.min(1, (u - 11.5) / 0.5)); pose = { ...POSES.offer, shR: [-1.0, 0, -0.35], elR: [-0.6] }; }
    const x = c0[0] + tg[0] * s, z = c0[1] + tg[1] * s;
    trainer.position.set(x, 0, z); trainer.rotation.y = yaw;
    poseHuman(trainer, moving ? walkPose(t * 1.1) : { ...walkPose(0.0), hipL: [0], kneeL: [0.05], hipR: [0], kneeR: [0.05], shL: [0, 0, 0.08], shR: [0, 0, -0.08], ...pose });
    groundHuman(trainer, 0);
  });

  return { isl, size: { w: W, d: D }, people: typists.length + 1, top: (x, y, z) => isl.localToWorld(new THREE.Vector3(x, y, z)) };
}
