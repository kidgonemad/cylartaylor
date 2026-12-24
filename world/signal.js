// The railway's signals' lights: one down the line each way, red in the mist,
// and the one the freight comes up to goes green before it. Their iron (mast,
// ladder, hoods, relay box) is built in Blender (bake/blend/crossing.py) and
// stands with the other things (things.js); how high the lenses are and how
// the haze is laid follow Tokyo Platforms (https://norio.github.io/tokyo-platforms/, `signal`).
//
// MIT License. Copyright (c) 2026 norio. The full notice: bake/LICENSE.
import * as THREE from "three";
import { cyl, at, Parts } from "./kit.js";
import { lampMaterial, emit } from "./materials.js";
import { TRAIN, noseAt } from "./train.js";
import { FINE } from "./tex.js";

const H = Math.PI / 2, UP = 1.55; // (how much taller than theirs)
// where each stands and which way it looks (+1: at whoever comes down x, as the freight does)
export const SIGNALS = [{ x: 41, z: TRAIN.z - 2.35, to: -1 }, { x: -36, z: TRAIN.z + 2.35, to: 1 }];
const put = (g, s) => at(g, s.x, 1.3, s.z, s.to * H);
const lens = (e) => 1.878 + UP + e * 0.356; // 0 red, 1 amber, 2 green, from below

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
