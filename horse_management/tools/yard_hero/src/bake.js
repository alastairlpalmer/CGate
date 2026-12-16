import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

// Merge all static meshes under `root` into one mesh per material.
// Subtrees with userData.dynamic stay as they are (they animate).
export function bakeStatic(root) {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const groups = new Map();
  const victims = [];
  const walk = (o) => {
    if (o.userData.dynamic) return;
    if (o.isMesh && !o.isInstancedMesh && !Array.isArray(o.material) && o.visible && o.geometry.attributes.position) {
      const key = o.material.uuid + (o.castShadow ? 'c' : '') + (o.receiveShadow ? 'r' : '') + (o.userData.noAO ? 'n' : '');
      if (!groups.has(key)) groups.set(key, { mat: o.material, cast: o.castShadow, receive: o.receiveShadow, noAO: !!o.userData.noAO, geos: [] });
      let g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone();
      for (const name of Object.keys(g.attributes)) if (!['position', 'normal', 'uv', 'color'].includes(name)) g.deleteAttribute(name);
      if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
      if (!g.attributes.normal) g.computeVertexNormals();
      g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld));
      groups.get(key).geos.push(g);
      victims.push(o);
    }
    for (const c of o.children) walk(c);
  };
  walk(root);
  let before = victims.length, after = 0;
  for (const { mat, cast, receive, noAO, geos } of groups.values()) {
    // only merge geometries with the same attribute set
    const bySig = new Map();
    for (const g of geos) { const sig = Object.keys(g.attributes).sort().join(','); if (!bySig.has(sig)) bySig.set(sig, []); bySig.get(sig).push(g); }
    for (const list of bySig.values()) {
      const merged = list.length === 1 ? list[0] : mergeGeometries(list, false);
      if (!merged) continue;
      merged.computeBoundingSphere();
      const m = new THREE.Mesh(merged, mat);
      m.castShadow = cast; m.receiveShadow = receive; m.userData.noAO = noAO; m.name = 'baked';
      root.add(m);
      after++;
    }
  }
  for (const o of victims) o.parent && o.parent.remove(o);
  return { before, after };
}

// For animated rigs: merge the meshes that hang directly under the same joint and share a material.
// Joints keep working because each merged mesh stays in its joint's local space.
export function bakeRigid(root) {
  let before = 0, after = 0;
  const visit = (node) => {
    const kids = node.children.filter((c) => c.isMesh && !c.isInstancedMesh && !Array.isArray(c.material) && c.children.length === 0 && c.visible);
    const by = new Map();
    for (const m of kids) {
      const key = m.material.uuid + (m.castShadow ? 'c' : '') + (m.receiveShadow ? 'r' : '');
      if (!by.has(key)) by.set(key, []);
      by.get(key).push(m);
    }
    for (const list of by.values()) {
      if (list.length < 2) continue;
      const geos = list.map((m) => {
        m.updateMatrix();
        let g = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone();
        for (const name of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(name)) g.deleteAttribute(name);
        if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
        g.applyMatrix4(m.matrix);
        return g;
      });
      const merged = mergeGeometries(geos, false);
      if (!merged) continue;
      merged.computeBoundingSphere();
      const mm = new THREE.Mesh(merged, list[0].material);
      mm.castShadow = list[0].castShadow; mm.receiveShadow = list[0].receiveShadow;
      before += list.length; after++;
      list.forEach((m) => node.remove(m));
      node.add(mm);
    }
    for (const c of [...node.children]) if (!c.isMesh) visit(c);
  };
  visit(root);
  return { before, after };
}
