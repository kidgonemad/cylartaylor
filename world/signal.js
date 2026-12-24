// The railway's signals: the mast, ladder and three-lens head of Tokyo
// Platforms (https://norio.github.io/tokyo-platforms/, `signal`), built with
// this place's kit, on a taller mast. One down the line each way: red in the
// mist, and the one the freight comes up to goes green before it.
//
// MIT License. Copyright (c) 2026 norio. The full notice: bake/LICENSE.
import * as THREE from "three";
import { box, rbox, rod, cyl, at } from "./kit.js";
import { lampMaterial, emit } from "./materials.js";
import { Parts } from "./kit.js";
import { TRAIN, noseAt } from "./train.js";
import { FINE } from "./tex.js";

const V = (a, b, c) => new THREE.Vector3(a, b, c), H = Math.PI / 2, UP = 1.55; // (how much taller than theirs)
// where each stands and which way it looks (+1: at whoever comes down x, as the freight does)
const SIGNALS = [{ x: 41, z: TRAIN.z - 2.35, to: -1 }, { x: -36, z: TRAIN.z + 2.35, to: 1 }];
const put = (g, s) => at(g, s.x, 1.3, s.z, s.to * H);
const lens = (e) => 1.878 + UP + e * 0.356; // 0 red, 1 amber, 2 green, from below

/** The iron of them, into the place's own buckets. */
export function buildSignals(P) {
  for (const s of SIGNALS) {
    const add = (bucket, ...g) => P.add(bucket, g.map((q) => put(q, s)));
    add("dark", box(0.53, 0.67, 0.54, 0, -1.147, 0), rod(V(0, -0.99, 0), V(0, 2.7 + UP, 0), 0.084, 12), rod(V(-0.09, -1.24, 0), V(-0.09, 2.417 + UP, 0), 0.025, 6));
    for (const y of [-0.62, 0.521, 1.42, 2.491, 2.491 + UP]) add("dark", rod(V(0, y, 0), V(0, y + 0.065, 0), 0.143, 12));
    for (const e of [-1, 1]) {
      add("dark", box(0.052, 3.34 + UP, 0.053, 0.204 * e, 0.751 + UP / 2, -0.297));
      for (const y of [0.362, 1.937, 1.937 + UP]) add("dark", rod(V(0, y, 0), V(0.204 * e, y, -0.297), 0.026, 6));
    }
    for (let e = 0; e < 17; e++) add("dark", rod(V(-0.204, -0.756 + e * 0.279, -0.297), V(0.204, -0.756 + e * 0.279, -0.297), 0.017, 5));
    add("dark", rbox(0.566, 1.256, 0.361, 0.18, 0, 2.235 + UP, 0.239), box(0.31, 0.25, 0.05, 0, 1.416 + UP, 0.1));
    for (let e = 0; e < 3; e++) {
      const y = lens(e);
      add("dark", rod(V(0, y, 0.405), V(0, y, 0.452), 0.161, 20));
      add("char", rod(V(0, y, 0.446), V(0, y, 0.478), 0.146, 20));
      for (let k = -3; k <= 3; k++) { const a = k * 0.368; add("dark", at(box(0.064, 0.013, 0.28), Math.sin(a) * 0.161, y + Math.cos(a) * 0.156, 0.569, 0, 0, -a)); } // the hood over it
    }
  }
}

/** Their lights. Returns update(time). */
export function lightSignals({ scene, uniforms }) {
  const holder = new THREE.Scene(), P = new Parts();
  holder.userData.glow = scene.userData.glow;
  const disc = (s, e) => put(at(cyl(0.109, 0.109, 0.018, 0, 0, 0, 20), 0, lens(e), 0.472, 0, H), s);
  P.add("stop", disc(SIGNALS[0], 0)); P.add("halt", disc(SIGNALS[1], 0)); P.add("go", disc(SIGNALS[1], 2));
  // (a phone draws the lamp with its mist, in one go)
  const m = !FINE ? { go: {}, halt: {} } : emit(holder, P, {
    stop: lampMaterial(uniforms, new THREE.Color(1, 0.012, 0.006), 26),
    halt: lampMaterial(uniforms, new THREE.Color(1, 0.012, 0.006), 26),
    go: lampMaterial(uniforms, new THREE.Color(0.02, 1, 0.34), 14),
  });
  if (FINE) for (const q of Object.values(m)) { q.castShadow = false; scene.add(q); }
  // and the mist round each, lit by it
  const haze = (s, e, color) => {
    const q = new THREE.Mesh(new THREE.PlaneGeometry(9, 9), new THREE.ShaderMaterial({
      uniforms: { uC: { value: new THREE.Vector3(...color) } },
      vertexShader: "varying vec2 vQ; void main() { vQ = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: `varying vec2 vQ; uniform vec3 uC; void main() { float r = length(vQ); gl_FragColor = vec4(uC * (0.0035 / (r * r + 0.012) + 0.035 * exp(-r * 3.2)${FINE ? "" : " + 26.0 * smoothstep(0.026, 0.02, r)"}) * pow(max(1.0 - r, 0.0), 1.5), 1.0); }`,
      blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, fog: false,
    }));
    q.position.set(s.x + s.to * 0.62, 1.3 + lens(e), s.z); q.rotation.y = s.to * H; q.castShadow = q.receiveShadow = false; q.name = "signal haze";
    scene.add(q); return q;
  };
  haze(SIGNALS[0], 0, [1, 0.045, 0.02]); const red = haze(SIGNALS[1], 0, [1, 0.045, 0.02]), green = haze(SIGNALS[1], 2, [0.05, 0.75, 0.3]);
  return (time) => {
    // clear from some way before the freight until its engine has gone by
    const nose = noseAt(time), clear = nose < TRAIN.start && nose > SIGNALS[1].x;
    m.go.visible = green.visible = clear; m.halt.visible = red.visible = !clear;
  };
}
