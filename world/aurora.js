// The northern lights over the lake. A curtain is a thin sheet that hangs
// along a folded line on the map, lit from 100 kilometres up; seen from here
// it brightens wherever a fold turns edge on, and its rays all stand upright.
// So: first, for every direction round the compass, where the line of sight
// crosses each sheet (the page's own march over the map); then, for every
// height above the skyline, how high up that crossing is and how it glows
// there. The sky and the lake read the finished picture.
import * as THREE from "three";
import { FINE } from "./tex.js";
import { NIGHT } from "./night.js";

const W = FINE ? 1536 : 896, H = FINE ? 384 : 224, ARCS = 3, TIMES = 4; // (sheets, and how often a fold may be met)
const NORTH = Math.PI / 4, HALF = 2.18; // the page looks north-east: north is 45 degrees to the left; the picture takes in 125 degrees either way
const TOP = 1.32; // up to here (radians)
const black = new THREE.DataTexture(new Uint8Array(4), 1, 1); black.needsUpdate = true;
export const AURORA = { tAur: { value: black }, uAur: { value: 1 }, uGreen: { value: 0 }, level: 0 };

const held = new URLSearchParams(location.search).get("aurora"); // (lookdev: ?aurora=0..1 holds it)
const VERT = `out vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
const MAP = /* glsl */ `precision highp float; in vec2 vUv; out vec4 o; uniform float uT, uLive;
float h1(vec2 p) { p = fract(p * vec2(0.1031, 0.11369)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
float n1(float x, float t) { vec2 p = vec2(x, t), i = floor(p), f = p - i; f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y) * 2.0 - 1.0; }
// the line a sheet hangs from, kilometres north of here, at x kilometres east
float line(float x, float k) { float q = x + k * 517.0;
  return (k < 0.5 ? 205.0 : k < 1.5 ? 330.0 : 560.0) + (62.0 + 26.0 * k) * n1(q / 330.0 - uT * 0.006, k + uT * 0.004)
    + (30.0 + 8.0 * k) * uLive * n1(q / 105.0 + uT * 0.013, 7.0 + k + uT * 0.011) + 11.0 * uLive * n1(q / 31.0 - uT * 0.034, 13.0 + k + uT * 0.03) + 3.2 * uLive * n1(q / 10.0 + uT * 0.07, 21.0 + k + uT * 0.06); }
void main() {
  float a = (vUv.x * 2.0 - 1.0) * ${HALF.toFixed(3)}, row = floor(vUv.y * ${ARCS * TIMES}.0), k = floor(row / ${TIMES}.0), want = row - k * ${TIMES}.0;
  vec2 d = vec2(-sin(a), cos(a)); // (east is to the right)
  float s0 = 70.0, g0 = d.y * s0 - line(d.x * s0, k), n = 0.0; o = vec4(0.0);
  for (int i = 1; i <= 72; i++) {
    float s1 = 70.0 * pow(18.0, float(i) / 72.0), g1 = d.y * s1 - line(d.x * s1, k);
    if (g0 * g1 < 0.0) {
      if (n == want) {
        float s = mix(s0, s1, g0 / (g0 - g1)), e = 1.6, x;
        for (int j = 0; j < 3; j++) { float g = d.y * s - line(d.x * s, k), v = (d.y * (s + e) - line(d.x * (s + e), k) - g) / e; s -= clamp(g / (abs(v) < 0.05 ? 0.05 * sign(v + 1e-5) : v), -9.0, 9.0); }
        s = clamp(s, s0, s1); x = d.x * s;
        float slope = (line(x + 1.0, k) - line(x - 1.0, k)) * 0.5, across = abs(d.y - slope * d.x) / sqrt(1.0 + slope * slope); // (how squarely it is looked through)
        float q = x + k * 517.0, big = 0.5 + 0.5 * n1(q / 210.0 + uT * 0.017, 31.0 + k + uT * 0.02), mid = 0.5 + 0.5 * n1(q / 46.0 - uT * 0.05, 41.0 + k + uT * 0.05);
        float rays = 0.5 + 0.5 * (0.6 * n1(q / 5.2 + uT * 0.16, 51.0 + uT * 0.22) + 0.4 * n1(q / 2.1 - uT * 0.2, 61.0 + uT * 0.4));
        float glow = smoothstep(0.22, 0.95, big) * (0.35 + 0.65 * mid) * mix(0.8, 0.08 + 2.0 * rays * rays, 0.55 + 0.4 * uLive) / max(across, 0.18);
        o = vec4(s, glow, mix(20.0, 95.0, rays * mid) * (0.6 + 0.8 * big), 97.0 + 7.0 * n1(q / 60.0, 71.0 + uT * 0.05));
        return;
      }
      n += 1.0;
    }
    s0 = s1; g0 = g1;
  }
}`;
const DRAW = /* glsl */ `precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D tMap; uniform float uLive, uT;
void main() {
  float el = ${TOP.toFixed(3)} * pow(vUv.y, 1.35), te = tan(el); vec3 c = vec3(0.0);
  for (int i = 0; i < ${ARCS * TIMES}; i++) {
    vec4 m = texelFetch(tMap, ivec2(gl_FragCoord.x, i), 0); if (m.x <= 0.0) continue;
    float h = m.x * te + m.x * m.x / 12742.0, up = h - m.w, thick = max(m.x * ${(TOP * 1.35 / H).toFixed(5)}, 3.5);
    if (up < -3.0 * thick) continue;
    float body = smoothstep(-thick, thick * 1.2 + 11.0, up) * exp(-max(up, 0.0) / m.z), air = exp(-0.14 / (sin(el) + 0.03));
    // oxygen's green, its red far above it, and nitrogen's rose along the hem of a lively one
    vec3 hue = mix(vec3(0.035, 1.0, 0.27), vec3(0.55, 0.12, 0.46), smoothstep(60.0, 190.0, up)); hue = mix(hue, vec3(0.95, 0.22, 0.62), 0.55 * uLive * exp(-up * up / (thick * thick * 2.0)) * smoothstep(1.2, 4.0, m.y));
    c += hue * m.y * body * air * (1.0 - 0.45 * smoothstep(400.0, 1100.0, m.x));
  }
  // the quiet light all round it
  float a = (vUv.x * 2.0 - 1.0) * ${HALF.toFixed(3)}; c += vec3(0.05, 1.0, 0.33) * 0.12 * exp(-pow((el - 0.36 - 0.1 * a * a) / 0.24, 2.0)) * exp(-0.09 / (sin(el) + 0.02));
  o = vec4(c * smoothstep(1.0, 0.82, abs(vUv.x * 2.0 - 1.0)) * smoothstep(1.0, 0.8, vUv.y), 1.0);
}`;

let kit = null, last = -1;
/** Once a frame, before anything reads the sky. still: a picture that holds. */
export function drawAurora(renderer, time, still) {
  const over = NIGHT.uSkyM.value.x, t = time;
  // (it comes up and dies down over some minutes, and never quite goes)
  const wave = held !== null ? Number(held) : Math.min(1.15, Math.max(0, (0.8 + 0.18 * Math.sin(t * 0.021 + 0.9) + 0.13 * Math.sin(t * 0.0537 + 2.0)) * NIGHT.aurora));
  AURORA.level = wave * Math.max(0, 1 - over * 1.6); AURORA.uAur.value = 0.095 * (0.25 * Math.min(1, wave * 5) + 1.1 * wave * wave) * Math.max(0, 1 - over * 1.6);
  AURORA.uGreen.value = AURORA.level * 0.55;
  if (AURORA.level <= 0 || (!still && Math.abs(time - last) < (FINE ? 0.02 : 0.045))) return;
  last = time;
  if (!kit) {
    const o = { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, stencilBuffer: false, generateMipmaps: false }, u = { uT: { value: 0 }, uLive: { value: 1 }, tMap: { value: null } };
    const mat = (fragmentShader) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, vertexShader: "in vec3 position;\n" + VERT, fragmentShader, depthTest: false, depthWrite: false });
    const geo = new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)), scene = new THREE.Scene(), tri = new THREE.Mesh(geo); tri.frustumCulled = false; scene.add(tri);
    kit = { u, tri, scene, cam: new THREE.Camera(), map: new THREE.WebGLRenderTarget(W, ARCS * TIMES, { ...o, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), out: new THREE.WebGLRenderTarget(W, H, { ...o, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }), a: mat(MAP), b: mat(DRAW) };
    kit.u.tMap.value = kit.map.texture; AURORA.tAur.value = kit.out.texture;
  }
  const was = [renderer.getRenderTarget(), renderer.autoClear, renderer.toneMapping]; renderer.autoClear = false; renderer.toneMapping = THREE.NoToneMapping;
  kit.u.uT.value = t % 7200; kit.u.uLive.value = 0.35 + 0.65 * wave;
  kit.tri.material = kit.a; renderer.setRenderTarget(kit.map); renderer.render(kit.scene, kit.cam);
  kit.tri.material = kit.b; renderer.setRenderTarget(kit.out); renderer.render(kit.scene, kit.cam);
  renderer.setRenderTarget(was[0]); renderer.autoClear = was[1]; renderer.toneMapping = was[2];
}

/** In the sky's shader, where d looks: what of it is seen there (needs tAur, uAur). */
export const AURORA_GLSL = `{
    float an = atan(d.x, d.z) - ${NORTH.toFixed(5)}; an = mod(an + 3.14159265, 6.2831853) - 3.14159265;
    vec2 q = vec2(an / ${(2 * HALF).toFixed(4)} + 0.5, pow(clamp(asin(clamp(d.y, 0.0, 1.0)) / ${TOP.toFixed(3)}, 0.0, 1.0), ${(1 / 1.35).toFixed(4)}));
    if (abs(q.x - 0.5) < 0.5) col += textureLod(tAur, q, 0.0).rgb * uAur;
  }`;
