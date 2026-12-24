// The stars themselves: eleven thousand of them, each where it stood over a
// lake in Montana one November evening (bake/sky.py, from the Hipparcos
// catalogue by way of d3-celestial, notice in bake/LICENSE), each a point of
// light in its own colour. Put out by the clouds
// that go over, dimmed and reddened low down, and never quite still there.
import * as THREE from "three";
import { NOISE } from "./glsl.js";
import { FINE } from "./tex.js";
import { NIGHT, MOON_DIR } from "./night.js";
import { WIND } from "./wind.js";

export async function buildStars(scene, uniforms, moonR) {
  const raw = await fetch(new URL("./models/stars-sky.bin", import.meta.url)).then((r) => r.arrayBuffer()), n = raw.byteLength / 8, v = new DataView(raw), dir = new Float32Array(n * 3), mb = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) dir[i * 3 + k] = v.getInt16(i * 8 + k * 2, true) / 32767; mb[i * 2] = v.getUint8(i * 8 + 6) / 20 - 3; mb[i * 2 + 1] = v.getUint8(i * 8 + 7) / 100 - 0.4; }
  const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(dir, 3)); geo.setAttribute("aStar", new THREE.BufferAttribute(mb, 2));
  const M = new THREE.Vector3(...MOON_DIR).normalize(), W = WIND.uWindG.value;
  const mat = new THREE.ShaderMaterial({
    uniforms: { uTime: uniforms.uTime, uCover: NIGHT.uCover, uSkyM: NIGHT.uSkyM },
    vertexShader: /* glsl */ `attribute vec2 aStar; varying vec3 vC; varying float vW; uniform float uTime, uCover; uniform vec4 uSkyM;
${NOISE}
void main() {
  vec3 d = normalize(position); vec4 p = projectionMatrix * modelViewMatrix * vec4(d * 900.0, 1.0); gl_Position = p.xyww;
  // (the same clouds as the sky's own: night.js)
  float md = acos(clamp(dot(d, vec3(${M.x.toFixed(5)}, ${M.y.toFixed(5)}, ${M.z.toFixed(5)})), -1.0, 1.0)), up = max(d.y, 0.0);
  vec2 q = d.xz / (up + 0.14), dr = vec2(${W.x.toFixed(3)}, ${W.y.toFixed(3)}) * uSkyM.z;
  float a = fv_fbm(q * vec2(0.55, 0.8) + 3.0 - dr * 0.0045), b = fv_fbm(q * vec2(1.5, 3.1) + a * 1.7 - dr * 0.011);
  float c = smoothstep(0.4 - 0.34 * uCover * exp(-md * md * 7.0), 0.86, a * 0.72 + b * 0.42) * smoothstep(0.015, 0.16, d.y) * uSkyM.y, over = smoothstep(0.0, 1.0, uSkyM.x * 2.0 - (0.5 - 0.5 * d.z));
  float f = 1.5 * pow(10.0, -0.27 * aStar.x) * exp(-0.13 / (up + 0.05)) * (1.0 - 0.85 * c) * (1.0 - over) * smoothstep(${(moonR * 1.05).toFixed(4)}, ${(moonR + 0.34).toFixed(4)}, md);
  float h = fract(sin(float(gl_VertexID) * 12.9898) * 43758.5453), low = 1.0 - smoothstep(0.08, 0.75, d.y);
  f *= 1.0 + mix(0.07, 0.42, low) * sin(uTime * (4.0 + 9.0 * h) + h * 400.0) * sin(uTime * (1.7 + 3.0 * h) + h * 90.0);
  // hot ones blue, cool ones amber
  float t = aStar.y; vec3 tint = t < 0.4 ? mix(vec3(0.68, 0.80, 1.22), vec3(0.98, 0.99, 1.05), clamp((t + 0.3) / 0.7, 0.0, 1.0)) : mix(vec3(0.98, 0.99, 1.05), vec3(1.25, 0.86, 0.50), clamp((t - 0.4) / 1.2, 0.0, 1.0));
  vC = tint * mix(vec3(1.0), vec3(1.0, 0.8, 0.58), low * low) * f;
  vW = ${FINE ? "0.72 + 0.20" : "0.80 + 0.26"} * log2(1.0 + f / 0.06); gl_PointSize = ceil(vW * 4.4 + 1.0);
  if (f < 0.002) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}`,
    fragmentShader: /* glsl */ `varying vec3 vC; varying float vW;
void main() { vec2 q = (gl_PointCoord - 0.5) * ceil(vW * 4.4 + 1.0); float r = length(q) / vW; gl_FragColor = vec4(vC * (exp(-r * r) + 0.03 * exp(-r)), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, depthWrite: false, fog: false });
  const mesh = new THREE.Points(geo, mat); mesh.name = "stars"; mesh.frustumCulled = false; mesh.renderOrder = -9; mesh.userData.passable = true;
  scene.add(mesh);
  return mesh;
}
