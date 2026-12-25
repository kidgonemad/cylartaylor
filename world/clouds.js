// The clouds. True volumes: a density of billows with flat undersides, sheared
// by the wind and eaten away at the edges, marched through from here with
// steps towards the moon. That is far too much work for every pixel of every
// picture, so it is done for one small picture of the whole sky, a few rows at
// a time over some two seconds. Two finished ones are always there: the sky
// shows both, each carried on along the wind from where it was drawn, and
// glides from the older to the newer, so nothing jumps and no row is seen.
// High above them hang thin torn veils, laid on as the sky itself is drawn.
import { LITE } from "./quality.js";
import * as THREE from "three";
import { FINE } from "./tex.js";
import { NIGHT, MOON_DIR, passing } from "./night.js";
import { AURORA } from "./aurora.js";
import { WIND } from "./wind.js";

const N = FINE ? 1280 : LITE ? 448 : 640, CELLS = LITE ? 48 : FINE ? 96 : 64, RIM = 1.04; // the picture's side, the billows' tile, how far past the skyline it goes
const MOST = N / 32; // rows of it to one frame, at the very most
const SPEED = 0.02, BASE = 1.5, TOP = 3.0; // kilometres: how fast the clouds go, their undersides and their highest tops
const M = new THREE.Vector3(...MOON_DIR).normalize(), W = WIND.uWindG.value, f5 = (v) => v.toFixed(5);
const none = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1), flat = new THREE.DataTexture(new Uint8Array(4), 1, 1); none.needsUpdate = flat.needsUpdate = true;
const U = { tCloA: { value: none }, tCloB: { value: none }, tCloN: { value: flat }, uCloGo: { value: new THREE.Vector4() }, uClo: { value: new THREE.Vector4(0, 1, 0, 1) }, uCloTint: { value: new THREE.Vector3() } };
/** What a shader that shows them must be given. */
export const CLOUD_U = U;

const HEAD = `precision highp float; precision highp sampler3D; in vec2 vUv; out vec4 o;`;
const VERT = `in vec3 position; out vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
// ---- the billows, as a tile in three directions, and the veils' threads as a flat one
const TILE = /* glsl */ `${HEAD} uniform float uZ;
vec3 h3(vec3 p, float n) { p = mod(p, n); uvec3 v = uvec3(p) * 1664525U + 1013904223U; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16U; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return vec3(v) / 4294967295.0; }
float cells(vec3 p, float n) { p *= n; vec3 i = floor(p), f = p - i; float m = 9.0; for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) { vec3 c = vec3(x, y, z), d = c + h3(i + c, n) - f; m = min(m, dot(d, d)); } return 1.0 - min(1.0, sqrt(m)); }
float hills(vec3 p, float n) { p *= n; vec3 i = floor(p), f = p - i, u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); float s = 0.0;
  for (int k = 0; k < 8; k++) { vec3 c = vec3(k & 1, (k >> 1) & 1, (k >> 2) & 1), g = h3(i + c, n) * 2.0 - 1.0, w = mix(1.0 - u, u, c); s += dot(g, f - c) * w.x * w.y * w.z; } return s; }
void main() {
  vec3 p = vec3(vUv, uZ);
  float a = 0.0, s = 0.62; for (float n = 4.0; n < 40.0; n *= 2.0) { a += hills(p, n) * s; s *= 0.52; }
  float low = cells(p, 4.0) * 0.55 + cells(p, 8.0) * 0.3 + cells(p, 16.0) * 0.15, fine = cells(p, 10.0) * 0.55 + cells(p, 20.0) * 0.3 + cells(p, 40.0) * 0.15;
  o = vec4(clamp(0.5 + a * 0.9, 0.0, 1.0), low, fine, clamp(0.5 + 0.9 * (hills(p + 0.37, 3.0) + 0.5 * hills(p + 0.11, 6.0) + 0.25 * hills(p, 12.0)), 0.0, 1.0));
}`;
const THREADS = /* glsl */ `${HEAD}
vec2 h2(vec2 p, float n) { uvec2 v = uvec2(mod(p, n)) * 1664525U + 1013904223U; v.x += v.y * 1664525U; v.y += v.x * 1664525U; v ^= v >> 16U; v.x += v.y * 1664525U; v.y += v.x * 1664525U; v ^= v >> 16U; return vec2(v) / 4294967295.0; }
float hills(vec2 p, float n) { p *= n; vec2 i = floor(p), f = p - i, u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); float s = 0.0;
  for (int k = 0; k < 4; k++) { vec2 c = vec2(k & 1, k >> 1), g = h2(i + c + n, n) * 2.0 - 1.0, w = mix(1.0 - u, u, c); s += dot(g, f - c) * w.x * w.y; } return s; }
float sum(vec2 p, float n) { float a = 0.0, s = 1.0; for (int i = 0; i < 6; i++) { a += hills(p, n) * s; n *= 2.0; s *= 0.56; } return a; }
void main() { vec2 w = vec2(sum(vUv + 0.2, 3.0), sum(vUv + 0.7, 3.0));
  o = clamp(0.5 + 0.62 * vec4(sum(vUv + w * 0.09, 4.0), sum(vUv + 0.43 - w.yx * 0.07, 4.0), w), 0.0, 1.0); }`;

// ---- the picture itself. r: the moon's light in them, g: the sky's own light
// in them (which says where they are thin and where they billow), b: how far
// off they are (kilometres, by their share), a: what comes through
const MARCH = (near, far, lights) => /* glsl */ `${HEAD} uniform sampler3D tT; uniform float uRun; uniform vec4 uHow; // (how much of the sky, shut, how freely they may stand before the moon)
const vec3 L = vec3(${f5(M.x)}, ${f5(M.y)}, ${f5(M.z)}); const vec2 WD = vec2(${f5(W.x)}, ${f5(W.y)});
float hg(float c, float g) { return (1.0 - g * g) / (12.566 * pow(1.0 + g * g - 2.0 * g * c, 1.5)); }
float lift(float x, float a, float b) { return clamp((x - a) / (b - a), 0.0, 1.0); }
${passing.glsl}
float shut;
// how much cloud there may be over a place on the map (x, z in kilometres)
float cover(vec2 p, vec2 q) {
  float n = textureLod(tT, vec3(q / 31.0, 0.21), 0.0).a, m = textureLod(tT, vec3(q.yx / 11.0, 0.67), 0.0).a;
  float c = uHow.x + (n - 0.5) * 0.9 + (m - 0.5) * 0.75;
  // the lane that leads past the moon opens and closes as night.js has it
  vec2 e = p - L.xz / L.y * ${f5(BASE + 0.35)}; float s = dot(e, WD) - ${f5(SPEED)} * uRun, x = dot(e, vec2(-WD.y, WD.x)), k = fvPassing(-s / ${f5(SPEED)}) * uHow.z;
  c = mix(c, mix(-0.3, 0.88, k), exp(-x * x / 3.6) * exp(-dot(e, e) / 60.0));
  // and to the north they are fewer: the lights hang there
  float r = length(p) + 0.1; c -= 0.13 * smoothstep(0.35, 0.95, dot(p / r, vec2(0.766, 0.643))) * smoothstep(1.5, 4.0, r) + 0.07 * exp(-r * r / 5.0);
  return mix(c, 1.15 + 0.3 * (m - 0.5), shut);
}
// how far down a shut sky hangs: in rolls, and torn rags under them
float hang(vec2 q) { q = vec2(dot(q, WD) * 1.7, dot(q, vec2(-WD.y, WD.x))); vec4 a = textureLod(tT, vec3(q / 9.0, 0.4), 0.0), b = textureLod(tT, vec3(q.yx / 3.7 + a.xy * 0.2, 0.7), 0.0); return 0.05 + 0.5 * smoothstep(0.3, 0.7, a.a) + 0.38 * smoothstep(0.25, 0.75, b.r) + 0.12 * b.b; }
float body(vec3 p, bool all, float blur) {
  vec2 q = p.xz - WD * (${f5(SPEED)} * uRun); float alt = p.y + dot(p.xz, p.xz) / 12742.0;
  float c = cover(p.xz, q); if (c <= 0.0) return 0.0;
  float under = ${f5(BASE)} - shut * hang(q), h = (alt - under) / (0.35 + ${f5(TOP - BASE - 0.35)} * clamp(c * 1.25, 0.0, 1.0)); if (h <= 0.0 || h >= 1.0) return 0.0;
  // (the wind is stronger higher up: they lean)
  vec3 g = vec3(q - WD * (alt - ${f5(BASE)}) * 0.55, alt * 1.15 - uRun * 0.0016).xzy; vec4 t = textureLod(tT, g / 6.1, 0.0), v = textureLod(tT, g.yzx / 2.17 + 0.3, 0.0);
  float form = lift(t.r * 0.62 + v.r * 0.38, 0.62 * (1.0 - t.g * 0.45 - v.g * 0.55) - 0.05, 0.86) * smoothstep(0.0, 0.08, h) * (1.0 - smoothstep(0.3, 1.0, h));
  float d = lift(form, 0.86 - c, 1.06 - c * 0.45);
  if (d <= 0.0) return 0.0; if (!all) return min(1.0, d * 1.9);
  // eaten away at the edges: wisps below, round heads above
  vec4 e = textureLod(tT, (g + (t.gbr - 0.5) * 0.5) / 1.31 + vec3(0.0, uRun * 0.0009, 0.0), 0.0), i = textureLod(tT, g.zxy / 0.47, 0.0);
  float eat = mix(e.g * 0.45 + e.b * 0.35 + i.g * 0.2, 1.0 - (e.b * 0.6 + i.g * 0.4), smoothstep(0.35, 0.0, h) * 0.75);
  return min(1.0, lift(d, (1.0 - eat) * mix(0.86, 0.45, max(blur, shut * 0.8)), 1.0) * 2.6);
}
// the bank far behind the mountains: taller, and it hardly stirs
float bank(vec3 p, bool all) {
  float r = length(p.xz), alt = p.y; vec2 u = p.xz / r, q = p.xz - WD * (${f5(SPEED)} * uRun);
  float moon = dot(u, normalize(L.xz)), n = textureLod(tT, vec3(p.xz / 47.0, 0.55), 0.0).a, m = textureLod(tT, vec3(p.xz / 17.0, 0.8), 0.0).a;
  float top = 2.1 + 3.4 * n + 1.3 * (m - 0.5) - 0.9 * smoothstep(0.95, 1.0, moon), h = (alt - 0.6) / top; if (h <= 0.0 || h >= 1.0) return 0.0;
  float edge = smoothstep(11.0, 13.0, r + 3.0 * (m - 0.5)) * (1.0 - smoothstep(16.0, 19.0, r)) * smoothstep(-0.35, 0.25, u.y);
  vec3 g = vec3(q.x, alt * 1.1 - uRun * 0.0016, q.y); vec4 t = textureLod(tT, g / 9.0, 0.0);
  float d = lift(lift(t.r, 0.55 * (1.0 - t.g) - 0.05, 0.92) * (1.0 - smoothstep(0.2, 1.0, h)) * (0.45 + 0.55 * edge) * step(0.01, edge) * smoothstep(0.0, 0.3, edge), 0.13, 0.5); if (d <= 0.0) return 0.0; if (!all) return min(1.0, d * 1.9);
  vec4 e = textureLod(tT, g / 2.7, 0.0), i = textureLod(tT, g.zxy / 1.1, 0.0); return min(1.0, lift(d, (1.0 - e.g * 0.5 - e.b * 0.3 - i.g * 0.2) * 0.75, 1.0) * 2.6);
}
void walk(vec3 d, float t0, float t1, int n, bool away, float jit, vec3 ph, inout vec4 sum) {
  // (long steps through clear air; where one meets a cloud it goes back and on in short ones, so its skin is found where it is)
  float big = (t1 - t0) / float(n), small = big * 0.28, dt = big, t = t0 + big * jit * 0.28, blur = smoothstep(0.06, 0.3, small) * 0.6; int clear = 0, lot = 0; float moon = 0.0, sky = 0.0;
  for (int i = 0; i < n * 5 / 2; i++, t += dt) {
    if (t > t1) return;
    vec3 p = d * t;
    if (dt == big) { if ((away ? bank(p, false) : body(p, false, 0.0)) > 0.0) { t = max(t - big, t0 - small) ; dt = small; clear = 0; } continue; }
    float a = away ? bank(p, true) : body(p, true, blur); if (a <= 0.004) { if (++clear > 6) dt = big; continue; } clear = 0;
    float s = a * (away ? 7.0 : 11.0), way = 0.0, st = 0.07;
    // (how it is lit: worked out at every other step, and nothing of that is seen)
    if ((lot++ & 1) == 0) {
    // towards the moon, in longer and longer steps
    float deep = 0.0; for (int j = 0; j < ${lights}; j++) { vec3 q = p + L * (way + st * 0.5); deep += (away ? bank(q, j < 3) * 7.0 : body(q, j < 1, 0.0) * 11.0) * st; way += st; st *= 1.75; }
    // (light that has been turned aside once, twice and more often goes deeper and wider)
    moon = ph.x * exp(-deep) + ph.y * exp(-deep * 0.34) + ph.z * exp(-deep * 0.1); moon *= (1.0 - 0.6 * exp(-s * 0.35)) * (1.0 - 0.97 * shut);
    // the sky's light from above, as far as what stands over it lets it down, and a breath of it from below
    vec3 y1 = vec3(0.0, 0.13, 0.0), y2 = vec3(0.0, 0.42, 0.0); float o1 = away ? bank(p + y1 * 2.0, false) : body(p + y1, false, 0.0), o2 = away ? bank(p + y2 * 2.0, false) : body(p + y2, false, 0.0), o3 = away ? 1.0 : body(p - y1, false, 0.0);
    sky = 0.80 * exp(-1.1 * o1 - 1.9 * o2) + 0.30 * exp(-2.2 * o3) + 0.08; sky *= mix(1.0, 0.6, a);
    // (under a shut sky: what hangs low is dark, and the light stands in the hollows)
    if (shut > 0.0 && !away) { float y = clamp((p.y + dot(p.xz, p.xz) / 12742.0 - 0.45) / 1.05, 0.0, 1.0); sky = mix(sky, 0.07 + 1.15 * y * y * (0.55 + 0.45 * exp(-1.5 * o3)), shut); }
    }
    float k = 1.0 - exp(-s * dt), haze = exp(-t / 55.0); 
    sum.rgb += sum.a * k * vec3(moon * haze, sky * haze, t); sum.a *= 1.0 - k; if (sum.a < 0.015) { sum.a = 0.0; return; }
  }
}
void main() {
  vec2 p = (vUv * 2.0 - 1.0) * ${RIM}; float r2 = dot(p, p); if (r2 > ${f5(RIM * RIM)}) { o = vec4(0.0, 0.0, 0.0, 1.0); return; }
  vec3 d = vec3(2.0 * p.x, 1.0 - r2, 2.0 * p.y) / (1.0 + r2); float up = max(d.y, 0.012); d = normalize(vec3(d.x, up, d.z));
  shut = smoothstep(0.0, 1.0, uHow.y * 2.0 - (0.5 - 0.5 * d.z));
  float c = dot(d, L), jit = fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715))));
  vec3 ph = vec3(0.55 * hg(c, 0.80) + 0.55 * hg(c, 0.1), 0.5 * hg(c, 0.5) + 0.02, 0.35 * hg(c, 0.2));
  // (the earth is round: seen low, they go down behind it)
  float R = 6371.0, b = R * d.y, lo = ${f5(BASE)} - shut * 0.95, t0 = sqrt(b * b + 2.0 * R * lo) - b, t1 = sqrt(b * b + 2.0 * R * ${f5(TOP)}) - b;
  vec4 sum = vec4(0.0, 0.0, 0.0, 1.0); t1 = min(t1, t0 + 22.0);
  walk(d, t0, t1, int(mix(${near}.0, ${near * 2}.0, exp(-up * 6.0))), false, jit, ph, sum);
  if (d.z > -0.4 && d.y < 0.45 && shut < 0.99 && sum.a > 0.01) { vec4 w = sum; float h = length(d.xz); walk(d, 10.5 / h, min(19.5, 6.4 / d.y * h) / h, ${far}, true, jit, ph, w); sum = mix(w, sum, shut); }
  // the last of them, along the skyline, are lost in the air
  float s = max(shut, smoothstep(0.01, 0.075, d.y)); o = vec4(sum.rgb * s, mix(1.0, sum.a, s));
}`;

let kit = null, at = null, was = "";
const tri = (scene) => { const m = new THREE.Mesh(new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3))); m.frustumCulled = false; scene.add(m); return m; };
function* making(renderer) {
  const scene = new THREE.Scene(), t = tri(scene), cam = new THREE.Camera(), u = { uZ: { value: 0 }, tT: { value: null }, uRun: { value: 0 }, uHow: { value: new THREE.Vector4() } };
  const mat = (fragmentShader) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, vertexShader: VERT, fragmentShader, depthTest: false, depthWrite: false });
  const plain = { depthBuffer: false, stencilBuffer: false, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }, round = { wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping };
  const tile = new THREE.WebGL3DRenderTarget(CELLS, CELLS, CELLS, { ...plain, ...round }), thread = new THREE.WebGLRenderTarget(512, 512, { ...plain, ...round, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); tile.texture.wrapR = THREE.RepeatWrapping;
  t.material = mat(TILE); for (let z = 0; z < CELLS; z++) { u.uZ.value = (z + 0.5) / CELLS; renderer.setRenderTarget(tile, z); renderer.render(scene, cam); if (z % 4 === 3) yield; } t.material.dispose();
  t.material = mat(THREADS); renderer.setRenderTarget(thread); renderer.render(scene, cam); t.material.dispose(); yield;
  u.tT.value = tile.texture; U.tCloN.value = thread.texture;
  t.material = mat(FINE ? MARCH(44, 26, 6) : LITE ? MARCH(18, 10, 3) : MARCH(23, 13, 3));
  const pic = () => ({ rt: new THREE.WebGLRenderTarget(N, N, { ...plain, type: THREE.HalfFloatType }), run: 0 });
  return { scene, t, cam, u, pics: [pic(), pic(), pic()], row: 0, t0: 0 };
}
const begin = (renderer) => { const m = making(renderer); let r; do r = m.next(); while (!r.done); return r.value; };
/** The same made a few slices at a time, with rest() between them, for a phone that must not be handed it all at once. */
export async function warmClouds(renderer, rest) {
  if (kit) return;
  for (const m = making(renderer); ; await rest()) {
    const had = [renderer.getRenderTarget(), renderer.autoClear, renderer.toneMapping]; renderer.autoClear = false; renderer.toneMapping = THREE.NoToneMapping;
    const r = m.next();
    renderer.setRenderTarget(had[0]); renderer.autoClear = had[1]; renderer.toneMapping = had[2];
    if (r.done) { kit = r.value; at = null; return; }
  }
}

/** Once a frame, before anything reads the sky. still: a picture that holds. */
export function drawClouds(renderer, time, still) {
  const over = NIGHT.uSkyM.value.x, run = NIGHT.run, had = [renderer.getRenderTarget(), renderer.autoClear, renderer.toneMapping]; renderer.autoClear = false; renderer.toneMapping = THREE.NoToneMapping;
  if (!kit) { kit = begin(renderer); at = null; }
  const pace = at === null || time <= at.t ? 0 : Math.min(12, Math.max(0, (run - at.run) / (time - at.t))), beat = pace > 2.5 ? 1.5 : FINE ? 2.4 : 3.2, u = kit.u;
  const set = (p, ahead) => { u.uRun.value = p.run = run + ahead * pace; u.uHow.value.set(0.57 + 0.06 * NIGHT.drift, over, Math.min(1, NIGHT.drift), 0); };
  const rows = (p, a, b) => { if (b <= a) return; p.rt.scissorTest = true; p.rt.scissor.set(0, a, N, b - a); renderer.setRenderTarget(p.rt); renderer.render(kit.scene, kit.cam); };
  const [A, B, C] = kit.pics;
  // (at first, and after he has been away, all of it at once)
  if (still ? was !== [run, over, NIGHT.drift].join() : at === null || Math.abs(run - at.run) > 25) {
    set(B, 0); for (let r = 0; r < N; r += N / 16) rows(B, r, r + N / 16);
    [kit.pics[0], kit.pics[1], kit.pics[2]] = [B, B === A ? C : A, C]; kit.pics = [B, A, C]; kit.whole = true; kit.t0 = time; kit.row = 0; set(A, 0);
    was = still ? [run, over, NIGHT.drift].join() : "";
  }
  if (!still) {
    // the next picture's share of this frame
    const [, , next] = kit.pics;
    if (kit.row === 0) { set(next, beat * 1.0); kit.how = u.uHow.value.clone(); kit.at = u.uRun.value; }
    u.uRun.value = kit.at; u.uHow.value.copy(kit.how);
    const f = Math.min(1, (time - kit.t0) / beat), to = Math.min(N, kit.row + MOST, Math.max(kit.row + 4, Math.ceil((f * N) / 4) * 4)); rows(next, kit.row, to); kit.row = to; // (a machine that falls behind is not given more to do for it)
    if (f >= 1 && kit.row >= N) { const [a, b, c] = kit.pics; kit.pics = kit.whole ? [a, c, b] : [b, c, a]; kit.whole = false; kit.row = 0; kit.t0 = time; }
  }
  const [a, b] = kit.pics, k = kit.whole ? 0 : Math.min(1, (time - kit.t0) / beat), go = (p) => SPEED * (run - p.run);
  U.tCloA.value = a.rt.texture; U.tCloB.value = kit.whole ? a.rt.texture : b.rt.texture;
  U.uCloGo.value.set(W.x * go(a), W.y * go(a), W.x * go(kit.whole ? a : b), W.y * go(kit.whole ? a : b));
  U.uClo.value.set(k, NIGHT.uMoonGain.value / Math.max(0.55, 1 - 0.45 * NIGHT.uCover.value), 0.45 + 0.55 * Math.min(1, NIGHT.drift), run); U.uCloTint.value.set(0.02, 0.55, 0.19).multiplyScalar(AURORA.uGreen.value);
  at = { t: time, run };
  renderer.setRenderTarget(had[0]); renderer.autoClear = had[1]; renderer.toneMapping = had[2];
}

/** For a shader that looks up into them: fvClouds(d), as the picture above, and
 *  fvThrough(d), only what comes through (for the stars); fvVeil(d), the thin high ones. */
export const CLOUDS_GLSL = /* glsl */ `
uniform sampler2D tCloA, tCloB, tCloN; uniform vec4 uCloGo, uClo; uniform vec3 uCloTint;
vec2 fvCloAt(vec3 d) { return d.xz / (1.0 + max(d.y, 0.0)) * ${f5(0.5 / RIM)} + 0.5; }
// (sixteen texels through four looks: no texel shows)
vec4 fvCloSoft(sampler2D t, vec2 u) {
  u = u * ${N}.0 - 0.5; vec2 i = floor(u), f = u - i, g = 1.0 - f, w0 = g * g * g / 6.0, w1 = 2.0 / 3.0 - f * f * (1.0 - 0.5 * f), w3 = f * f * f / 6.0, w2 = 1.0 - w0 - w1 - w3, a = w0 + w1, b = w2 + w3;
  vec2 p = (i - 0.5 + w1 / a) / ${N}.0, q = (i + 1.5 + w3 / b) / ${N}.0;
  return (textureLod(t, p, 0.0) * a.x + textureLod(t, vec2(q.x, p.y), 0.0) * b.x) * a.y + (textureLod(t, vec2(p.x, q.y), 0.0) * a.x + textureLod(t, q, 0.0) * b.x) * b.y;
}
// where a picture had what now stands at d: the wind has carried it on
vec3 fvCloWas(vec4 c, vec3 d, vec2 go) { float o = 1.0 - c.a; vec3 p = d * ((c.b + 0.02 * ${f5(BASE + 0.4)} / max(d.y, 0.06)) / (o + 0.02)); p.xz -= go; return normalize(vec3(p.x, max(p.y, 0.0), p.z)); }
vec4 fvClouds(vec3 d) {
  vec2 u = fvCloAt(d); vec4 p = textureLod(tCloA, u, 0.0), q = textureLod(tCloB, u, 0.0); vec2 a = fvCloAt(fvCloWas(p, d, uCloGo.xy)), b = fvCloAt(fvCloWas(q, d, uCloGo.zw));
  p = textureLod(tCloA, a, 0.0); q = textureLod(tCloB, b, 0.0); if (min(p.a, q.a) > 0.9985) return mix(p, q, uClo.x); // (open sky: no more to be had)
  return mix(fvCloSoft(tCloA, a), fvCloSoft(tCloB, b), uClo.x);
}
float fvThrough(vec3 d) {
  vec2 u = fvCloAt(d); vec3 a = fvCloWas(textureLod(tCloA, u, 0.0), d, uCloGo.xy), b = fvCloWas(textureLod(tCloB, u, 0.0), d, uCloGo.zw);
  return mix(textureLod(tCloA, fvCloAt(a), 0.0).a, textureLod(tCloB, fvCloAt(b), 0.0).a, uClo.x);
}
float fvVeil(vec3 d, float lod) {
  if (d.y < 0.03) return 0.0;
  vec2 q = d.xz / (max(d.y, 0.0) + 0.12), w = vec2(${f5(W.x)}, ${f5(W.y)}); float g = uClo.w * 0.0011;
  q = vec2(dot(q, vec2(0.82, 0.57)), dot(q, vec2(-0.57, 0.82))) - g * vec2(dot(w, vec2(0.82, 0.57)), dot(w, vec2(-0.57, 0.82)));
  vec4 big = textureLod(tCloN, q * 0.061 + 0.31, 0.0), t = textureLod(tCloN, q * vec2(0.075, 0.24) + (big.zw - 0.5) * 0.16, lod), s = textureLod(tCloN, q * vec2(0.21, 0.93) + (t.zw - 0.5) * 0.12 + g * 0.05, lod + 1.5);
  // (torn: long threads, combed one way)
  return smoothstep(0.40, 0.74, big.x * 0.55 + t.x * 0.45) * smoothstep(0.30, 0.78, t.y * 0.6 + s.x * 0.4) * smoothstep(0.03, 0.22, d.y) * uClo.z;
}`;
