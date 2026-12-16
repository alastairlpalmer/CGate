import * as THREE from 'three';
import { clay, mesh, at, CYL, RBOX } from '../util.js';
import * as P from '../props.js';

// Small supplier pad next to the office: a feed merchant's van with hay and feed sacks.
// Its bills fly into the office.
export function buildSupplier(ctx, pos) {
  const { world, add, person, slab, gravelM } = ctx;
  const R = 4.6;
  const isl = slab({ type: 'circle', r: R, thick: 0.9, topMaterial: gravelM });
  isl.position.set(...pos);
  world.add(isl);

  // van: box body, cab, wheels (brand-neutral white with an amber stripe)
  const van = new THREE.Group();
  const body = clay('#f4f4f1', { roughness: 0.5 });
  const glass = clay('#1d2a30', { roughness: 0.15, metalness: 0.3 });
  const tyre = clay('#1b1b1b', { roughness: 0.6 });
  van.add(at(mesh(RBOX(1.7, 1.55, 2.6, 0.12, 2), body), 0, 1.07, -0.45));
  van.add(at(mesh(RBOX(1.66, 1.05, 1.1, 0.18, 2), body), 0, 0.82, 1.35));
  van.add(at(mesh(RBOX(1.5, 0.42, 0.05, 0.04, 1), glass), 0, 1.05, 1.9));
  van.add(at(mesh(RBOX(1.72, 0.14, 2.6, 0.03, 1), clay('#e0a33a', { roughness: 0.5 })), 0, 0.72, -0.45));
  for (const [x, z] of [[-0.8, -1.25], [0.8, -1.25], [-0.8, 1.2], [0.8, 1.2]]) {
    const w = mesh(CYL(0.3, 0.3, 0.24, 16), tyre); w.rotation.z = Math.PI / 2; w.position.set(x, 0.3, z); van.add(w);
  }
  add(isl, van, -1.3, 0, -0.2, 0.9);

  // pallet with feed sacks and hay
  const pallet = new THREE.Group();
  pallet.add(at(mesh(RBOX(1.3, 0.14, 1.1, 0.02, 1), clay('#c9a777', { roughness: 0.9 })), 0, 0.07, 0));
  const sackM = clay('#efe6d2', { roughness: 0.9 });
  for (const [x, z, y] of [[-0.3, -0.25, 0.27], [0.3, -0.25, 0.27], [-0.3, 0.25, 0.27], [0.3, 0.25, 0.27], [0, 0, 0.53]]) pallet.add(at(mesh(RBOX(0.55, 0.26, 0.45, 0.1, 2), sackM), x, y, z));
  add(isl, pallet, 1.7, 0, 0.6, 0.3);
  add(isl, P.hayBale(), 1.2, 0.21, -1.5, 0.5);
  add(isl, P.hayBale(), 1.35, 0.63, -1.45, 0.4);
  add(isl, P.hayBale(), 2.3, 0.21, -0.9, 1.1);

  // the driver with a delivery note
  const driver = person({ shirt: '#f3efe6', jacket: '#e0a33a', pants: '#2f3b4a', boots: '#2a211b', hat: 'beanie', hatColor: '#2f3b4a', mouth: 'line' }, 'offer');
  add(isl, driver, 0.6, 0, 1.9, -0.9);
  driver.userData.J.handR.add(at(mesh(RBOX(0.16, 0.22, 0.01, 0.005, 1), clay('#ffffff')), 0, -0.1, 0.06));

  return { isl, top: (x, y, z) => isl.localToWorld(new THREE.Vector3(x, y, z)) };
}
