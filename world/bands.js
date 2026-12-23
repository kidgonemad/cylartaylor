// SPDX-License-Identifier: AGPL-3.0-only
// The place is one long walk from the hearth to the lake, and each of its
// kinds of small thing (pebbles, stems, twigs, leaves) is one mesh the length
// of it: a third of a million triangles, drawn whole wherever the visitor
// stood and whichever way he looked. So each such mesh is put in order along
// the walk, in bands a few metres deep, and a frame draws the run of bands
// that is before the lens and near enough to see: still one draw a kind.
import * as THREE from "three";

const KINDS = [];

/**
 * Put a merged mesh in bands. step: how deep a band is, metres. far: from how
 * far off its things are still worth a pixel. small: too small to be missed
 * from the shadows of a lamp that moves (the train's headlight, drawn again
 * as it comes).
 */
export function band(mesh, { step = 2.5, far = Infinity, small = false } = {}) {
  const g = mesh?.geometry;
  if (!g?.index || Array.isArray(mesh.material)) return mesh;
  g.clearGroups(); // (the pieces it was merged from: their order goes)
  const p = g.attributes.position.array, ix = g.index.array, n = ix.length / 3, at = new Uint16Array(n);
  let lo = Infinity, hi = -Infinity;
  for (let i = 2; i < p.length; i += 3) (lo = Math.min(lo, p[i])), (hi = Math.max(hi, p[i]));
  const count = Math.max(1, Math.ceil((hi - lo) / step)), starts = new Uint32Array(count + 1), boxes = Array.from({ length: count }, () => new THREE.Box3());
  const v = new THREE.Vector3();
  for (let t = 0; t < n; t++) {
    const a = ix[t * 3] * 3, b = ix[t * 3 + 1] * 3, c = ix[t * 3 + 2] * 3;
    const k = (at[t] = Math.min(count - 1, Math.floor(((p[a + 2] + p[b + 2] + p[c + 2]) / 3 - lo) / step)));
    starts[k + 1] += 3;
    for (const q of [a, b, c]) boxes[k].expandByPoint(v.set(p[q], p[q + 1], p[q + 2]));
  }
  for (let k = 0; k < count; k++) starts[k + 1] += starts[k];
  const next = starts.slice(), out = new ix.constructor(ix.length);
  for (let t = 0; t < n; t++) {
    const o = next[at[t]];
    (out[o] = ix[t * 3]), (out[o + 1] = ix[t * 3 + 1]), (out[o + 2] = ix[t * 3 + 2]);
    next[at[t]] += 3;
  }
  g.setIndex(new THREE.BufferAttribute(out, 1));
  for (const b of boxes) b.expandByScalar(0.25); // (what the wind bends, and the shake of the lens)
  const kind = { g, far, starts, boxes, from: 0, n: Infinity };
  KINDS.push(kind);
  // a lamp's shadow map is of the whole place, whatever the lens sees now
  mesh.onBeforeShadow = (r, o, camera, lamp) => g.setDrawRange(0, small && lamp.userData.moves ? 0 : Infinity);
  mesh.onAfterShadow = () => g.setDrawRange(kind.from, kind.n);
  return mesh;
}

const frustum = new THREE.Frustum(), m = new THREE.Matrix4(), eye = new THREE.Vector3();
/** Before a frame: what of each kind this camera sees (null: all of it, for a headset's two eyes). */
export function updateBands(camera) {
  if (camera) {
    frustum.setFromProjectionMatrix(m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    eye.setFromMatrixPosition(camera.matrixWorld);
  }
  for (const k of KINDS) {
    let a = -1, b = -1;
    for (let i = 0; i < k.boxes.length; i++) {
      if (k.starts[i + 1] === k.starts[i] || (camera && (k.boxes[i].distanceToPoint(eye) > k.far || !frustum.intersectsBox(k.boxes[i])))) continue;
      if (a < 0) a = i;
      b = i;
    }
    k.from = a < 0 ? 0 : k.starts[a];
    k.n = a < 0 ? 0 : k.starts[b + 1] - k.from;
    k.g.setDrawRange(k.from, k.n);
  }
}
