// The lake: one sheet of clear water from the shingle to the far shore. What
// it shows is worked out from the slope of its waves: the sky and the range
// come from the mirror, the moon and the one lit window over there are worked
// out as lights on a rough surface (a disc that small in a picture of the sky
// only flickers), and near the edge the stones show through it.
import * as THREE from "three";
import { NOISE, VR_VERT, VR_VERT_END, VR_FRAG, VR_SURFACE, RIPPLES } from "./glsl.js";
import { WIND, WIND_GLSL } from "./wind.js";
import { AURORA, AURORA_GLSL } from "./aurora.js";
import { NIGHT, MOON_DIR } from "./night.js";
import { CLOUD_U, CLOUDS_GLSL } from "./clouds.js";

export const SHORE_Z = 25.2;
/** Where the still water ends: small bays and points of shingle. */
export const edgeAt = (x) => SHORE_Z + 0.3 + Math.sin(x * 0.23 + 0.4) * 0.35 + Math.sin(x * 0.071 + 1.3) * 0.3 + Math.sin(x * 1.1 + 2) * 0.06 + Math.sin(x * 2.7 + 0.6) * 0.03;
const BEAT = 5.6; // seconds from one small wave up the shingle to the next

/** Where the water stands, for the ground and the lake alike. fvWash: how far
 *  (x) a wave has run up the stones now, and (y) how freshly they were left. */
export const SHORE_GLSL = /* glsl */ `
float fvEdge(float x) { return ${(SHORE_Z + 0.3).toFixed(2)} + sin(x * 0.23 + 0.4) * 0.35 + sin(x * 0.071 + 1.3) * 0.3 + sin(x * 1.1 + 2.0) * 0.06 + sin(x * 2.7 + 0.6) * 0.03; }
vec3 fvWash(float x, float t) {
  float k = t / ${BEAT.toFixed(1)} + 0.16 * sin(x * 0.31 + 1.0) + 0.05 * sin(x * 1.3), n = floor(k), f = k - n;
  float size = 0.17 + 0.3 * fract(sin(n * 12.9898) * 43758.5453) + 0.05 * sin(x * 1.9 + n * 2.0);
  float run = f < 0.28 ? sin(f / 0.28 * 1.5708) : pow(cos((f - 0.28) / 0.72 * 1.5708), 1.4);
  return vec3(run * size, f < 0.28 ? 1.0 : 1.0 - (f - 0.28) / 0.72, size);
}`;

// The waves, as a tile of slopes: xz in r and g, and their square in b, so a
// coarser mip still knows how rough the water it stands for is (what the
// slopes lose to the average, the square keeps).
const N = 256, SPAN = 4;
function waveTile() {
  let s = 7;
  const R = () => ((s = (s * 16807) % 2147483647) / 2147483647), a = new Float32Array(N * N), b = new Float32Array(N * N), wave = Float32Array.from({ length: N }, (_, i) => Math.cos((i / N) * 2 * Math.PI));
  for (let k = 0; k < 54; k++) {
    // most of them run with the wind (+x), the short ones every way
    const f = 3 + Math.floor(Math.pow(R(), 1.6) * 34), turn = (R() - 0.5) * (1.5 + f * 0.05), kx = Math.round(f * Math.cos(turn)), ky = Math.round(f * Math.sin(turn)), ph = Math.floor(R() * N), amp = Math.pow(f, -0.35);
    const l = Math.hypot(kx, ky) || 1, ax = (amp * kx) / l, ay = (amp * ky) / l;
    for (let y = 0, i = 0; y < N; y++) for (let x = 0; x < N; x++, i++) { const w = wave[(((kx * x + ky * y + ph) % N) + N) % N]; a[i] += ax * w; b[i] += ay * w; }
  }
  let m = 0;
  for (let i = 0; i < N * N; i++) m += a[i] * a[i] + b[i] * b[i];
  const g = 1 / Math.sqrt(m / (N * N)), d = new Uint8Array(N * N * 4), u8 = (v) => Math.max(0, Math.min(255, Math.round(v * 255)));
  for (let i = 0; i < N * N; i++) { const x = a[i] * g, y = b[i] * g; d.set([u8(x / SPAN / 2 + 0.5), u8(y / SPAN / 2 + 0.5), u8((x * x + y * y) / (SPAN * SPAN)), 255], i * 4); }
  const t = new THREE.DataTexture(d, N, N, THREE.RGBAFormat);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}

const FAR_WINDOW = [34, 2.6, 207];
const vec = (v) => `vec3(${v.map((c) => c.toFixed(5)).join(", ")})`;

/** Where a fish broke the water (x, z, how long ago; under 0: nowhere) and what swims on it (x, z, which way): life.js. */
export const RINGS = { value: [new THREE.Vector3(0, 0, -1), new THREE.Vector3(0, 0, -1)] }, WAKES = { value: [new THREE.Vector4(1e4, 1e4, 1, 0), new THREE.Vector4(1e4, 1e4, 1, 0)] };
export function buildLake({ scene, uniforms, light = false }) {
  const M = new THREE.Vector3(...MOON_DIR).normalize(), Z0 = SHORE_Z - 1.4, Z1 = 214;
  const u = {
    uTime: uniforms.uTime, tFvAir: uniforms.tFvAir, uFvProjInv: uniforms.uFvProjInv,
    tMirror: { value: null }, ...CLOUD_U, tAur: AURORA.tAur, uAur: AURORA.uAur, uGreen: AURORA.uGreen, uTexMatrix: { value: new THREE.Matrix4() }, tWaves: { value: waveTile() },
    uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash, uMoonGain: NIGHT.uMoonGain, uDirect: NIGHT.uDirect, uRain: uniforms.uRain, uWet: uniforms.uWet, uFlash: uniforms.uFlash,
    uRing: RINGS, uWake: WAKES,
  };
  const mat = new THREE.ShaderMaterial({
    uniforms: u,
    vertexShader: /* glsl */ `
${VR_VERT}
varying vec3 vWp;
void main() { vec4 wp = modelMatrix * vec4(position, 1.0); vWp = wp.xyz; gl_Position = projectionMatrix * viewMatrix * wp; ${VR_VERT_END} }`,
    fragmentShader: /* glsl */ `
${NOISE}
${RIPPLES}
${VR_FRAG}
${WIND_GLSL}
${SHORE_GLSL}
${CLOUDS_GLSL}
uniform sampler2D tMirror, tWaves, tAur; uniform float uAur, uGreen; uniform mat4 uTexMatrix; uniform float uTime, uMoonGain, uDirect, uRain, uWet, uFlash; uniform vec3 uRing[2]; uniform vec4 uWake[2];
varying vec3 vWp;
const vec3 MOON = ${vec([M.x, M.y, M.z])};
float hg(float c, float g) { return (1.0 - g * g) / (12.566 * pow(1.0 + g * g - 2.0 * g * c, 1.5)); }
// one set of waves: metres a tile, turned by (c, s), sliding at v, its slope a
void waves(vec2 q, float size, vec2 cs, float v, float a, inout vec2 s, inout float var) {
  vec2 r = vec2(cs.x * q.x + cs.y * q.y, cs.x * q.y - cs.y * q.x);
  vec3 w = texture2D(tWaves, r / size - vec2(uTime * v / size, 0.0)).rgb;
  vec2 g = (w.rg * 2.0 - 1.0) * ${SPAN.toFixed(1)};
  var += a * a * max(w.b * ${(SPAN * SPAN).toFixed(1)} - dot(g, g), 0.0);
  s += a * vec2(cs.x * g.x - cs.y * g.y, cs.y * g.x + cs.x * g.y);
}
// a light's path on it: the share of facets tilted just so as to show it. A
// few steep ones always stand far off the rest, and draw the path out long
float facets(vec3 V, vec3 L, vec2 s, float var, out float fr) {
  vec3 H = normalize(V + L); vec2 d = -H.xz / H.y - s; float dd = dot(d, d), v = var * 0.5 + 0.00022, w = v * 3.0 + 0.0075, c = 1.0 - max(dot(H, V), 0.0), c2 = c * c;
  fr = 0.02 + 0.98 * c2 * c2 * c;
  float h2 = H.y * H.y;
  return (0.62 * exp(-dd / (2.0 * v)) / (6.2832 * v) + 0.38 * exp(-dd / (2.0 * w)) / (6.2832 * w)) / (4.0 * h2 * h2 * max(V.y, 0.03));
}
// points of light: cells about a pixel across, each with its own slow beat
float glint(vec2 p, vec2 size) {
  vec2 l = log2(max(size, 1e-4)), l0 = floor(l), f = l - l0; float g = 0.0;
  for (int i = 0; i < 2; i++) {
    vec2 c = floor(p / exp2(l0 + float(i))), h = fv_hash22(c + 17.0 * l0.x);
    float b = 0.5 + 0.5 * sin(uTime * (1.3 + 2.6 * h.x) + 6.2832 * h.y); b *= b; b *= b;
    g += (i == 0 ? 1.0 - f.y : f.y) * b * b * 5.1;
  }
  return g;
}
void main() {
  vec2 p = vWp.xz;
  vec3 wash = fvWash(p.x, uTime);
  float edge = fvEdge(p.x), front = edge - wash.x, off = p.y - front, deep = p.y - edge;
  if (off < 0.0) discard;
  vec3 V = cameraPosition - vWp; float dist = length(V); V /= dist;
  vec2 fx = dFdx(p), fy = dFdy(p); vec2 foot = max(abs(fx), abs(fy));
  // ---- the waves
  float blow = smoothstep(0.08, 0.5, fvGust(p)) * smoothstep(-0.5, 9.0, deep), var = 0.0; vec2 s = vec2(0.0);
  vec2 q = vec2(dot(p, uWindG.xy), dot(p, vec2(-uWindG.y, uWindG.x)));
  waves(q, 41.0, vec2(0.98, 0.199), 0.8, mix(0.016, 0.034, blow), s, var);
  waves(q + 3.7, 12.7, vec2(0.878, -0.479), 0.5, mix(0.017, 0.052, blow), s, var);
  waves(q + 1.3, 3.1, vec2(0.825, 0.565), 0.26, mix(0.009, 0.07, blow), s, var);
  ${light ? "" : "waves(q + 9.1, 19.0, vec2(0.94, -0.341), -0.35, 0.012, s, var);"}
  // (the finest, a hand long, only where they can be told apart)
  if (dist < 26.0) waves(q + 5.3, 0.93, vec2(0.62, -0.785), 0.13, mix(0.022, 0.06, blow) * (1.0 - smoothstep(14.0, 26.0, dist)), s, var);
  s = uWindG.xy * s.x + vec2(-uWindG.y, uWindG.x) * s.y;
  // the last of them turn to face the shore and come in one by one
  float in_ = exp(-max(deep, 0.0) / 3.5), ph = (p.y - edge) * 3.4 + 6.2832 * (uTime / ${BEAT.toFixed(1)} + 0.16 * sin(p.x * 0.31 + 1.0));
  s.y += in_ * 0.05 * (sin(ph) + 0.35 * sin(ph * 2.0 + 0.6));
  for (int i = 0; i < 2; i++) if (uRing[i].z >= 0.0) {
    vec2 r = p - uRing[i].xy; float l = length(r), e = l - 0.1 - uRing[i].z * 0.42;
    s += (l > 1e-3 ? r / l : vec2(0.0)) * 0.34 * exp(-uRing[i].z * 0.34) * sin(e * 11.0) * exp(-e * e * 5.0) * (1.0 - smoothstep(0.1, 0.35, max(foot.x, foot.y * 0.25)));
  }
  // what swims draws two long folds after it, opening as they go
  for (int i = 0; i < 2; i++) {
    vec2 r = p - uWake[i].xy; if (dot(r, r) > 90.0) continue;
    float back = 0.30 - dot(r, uWake[i].zw), side = dot(r, vec2(-uWake[i].w, uWake[i].z)), e = abs(side) - 0.10 - back * 0.30, wide = 0.10 + 0.035 * back;
    if (back > 0.0) { float k = exp(-back * 0.32) * smoothstep(0.0, 0.35, back) * (1.0 - smoothstep(0.12, 0.4, max(foot.x, foot.y * 0.25))); s += vec2(-uWake[i].w, uWake[i].z) * sign(side) * 0.30 * k * cos(e / wide * 2.4) * exp(-e * e / (wide * wide)) + uWake[i].zw * 0.05 * k * sin(back * 9.0) * exp(-side * side * 9.0); }
  }
  // rain on it: rings where they can be told apart, and past that a roughness
  if (uRain > 0.01) {
    float near = 1.0 - smoothstep(5.0, 15.0, dist);
    if (near > 0.0) s += (fv_ripples(p * 4.6, uTime) + fv_ripples(p * 7.0 + 3.0, uTime * 1.13)) * 0.3 * uRain * near;
    var += 0.006 * uRain * (1.0 - 0.7 * near);
  }
  var += 2e-5;
  // ---- what the facets show of the sky: a few of them, spread as the waves too small to see are
  float sg = sqrt(var * 0.5), j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uTime * 7.31), a0 = j * 6.2832, wsum = 0.0;
  float lod = clamp(log2(1.0 + sg * 26.0), 0.0, 3.0);
  vec3 sky = vec3(0.0), mist = vec3(0.62, 0.74, 1.0) * uMoonGain + vec3(0.02, 0.55, 0.19) * uGreen;
  float open; { vec3 r = reflect(-V, normalize(vec3(-s.x, 1.0, -s.y))); open = fvThrough(normalize(vec3(r.x, 0.13 + abs(r.y) * 2.6, r.z))); } // (where no cloud hides them)
  const int TAPS = ${light ? 3 : 6};
  for (int i = 0; i < TAPS; i++) {
    float rr = sqrt(-2.0 * log(1.0 - (float(i) + j) / float(TAPS) * 0.93)), a = a0 + float(i) * 2.39996;
    vec2 si = s + sg * rr * vec2(cos(a), sin(a));
    vec3 n = normalize(vec3(-si.x, 1.0, -si.y)); float see = max(dot(n, V), 0.0); // (a facet turned from him does not show)
    if (see <= 0.0) continue;
    vec3 r = reflect(-V, n); r.y = abs(r.y) + 0.002;
    vec4 m = uTexMatrix * vec4(vWp + r * 260.0, 1.0);
    vec3 c = m.w > 0.0 ? textureLod(tMirror, clamp(m.xy / m.w, 0.003, 0.997), lod).rgb : vec3(0.0);
    // (on a wet night the mirror holds the whole place, for the puddles: what burns on this side of the water is no sky)
    if (uWet > 0.01) c = min(c, vec3(0.02 + 0.5 * uFlash));
    // the mist it goes through on its way (the mirror has none)
    float o = 1.0 - exp(-0.02 / (r.y + 0.03)), k = dot(r, MOON);
    c = mix(c, mist * 2.6 * (0.0052 + 0.026 * hg(k, 0.55) + 0.02 * hg(k, 0.2)), o);
    // (the northern lights reach the whole length of it: the range would hide them from a facet that lies flat)
    { vec3 d = normalize(vec3(r.x, 0.13 + r.y * 2.6, r.z)), col = vec3(0.0); ${AURORA_GLSL} c += col * 0.55 * open; }
    sky += min(c, vec3(0.5)) * see; wsum += see;
  }
  sky /= max(wsum, 1e-4);
  // how much it hands back at this angle, the rougher the less at a graze
  float nv = max(dot(normalize(vec3(-s.x, 1.0, -s.y)), V), 0.0), sr = sqrt(var), F = 0.02 + 0.98 * pow(1.0 - nv, 5.0 * exp(-2.69 * sr)) / (1.0 + 22.7 * pow(sr, 1.5));
  vec3 col = sky * F;
  // ---- the moon's path, and the window's
  float fr, g = mix(1.0, glint(p, foot * vec2(1.6, 1.3)), 0.8 * smoothstep(3.0, 12.0, dist));
  float path = facets(V, MOON, s, var, fr) * fr;
  col += min(vec3(1.0, 0.95, 0.86) * 0.03 * uDirect * path * g, vec3(1.7));
  vec3 w = ${vec(FAR_WINDOW)} - vWp; float dw = length(w);
  path = facets(V, w / dw, s, var, fr) * fr;
  col += vec3(2.6, 1.15, 0.34) * (9.0 / (dw * dw)) * min(path, 60.0) * mix(1.0, g, 0.6);
  // ---- the edge: a thin bright lip that comes and goes, a little froth behind it
  float n1 = fv_noise(p * 23.0), n2 = fv_noise(p * 61.0 + uTime * 0.7), thin = clamp(0.014 / max(foot.y, 1e-3), 0.0, 1.0);
  float lip = exp(-off / 0.014) * smoothstep(0.3, 0.8, n1 * 0.6 + fv_noise(p * 3.1) * 0.55) * mix(0.15, 1.0, wash.y);
  float froth = exp(-off / 0.13) * smoothstep(0.55, 0.82, n1 * 0.55 + n2 * 0.5) * wash.y * 0.7;
  float white = clamp(lip + froth, 0.0, 1.0) * thin;
  vec3 fd = vec3(4.0, 0.55, 20.0) - vWp; float f2 = dot(fd, fd);
  vec3 E = vec3(0.62, 0.74, 1.0) * uMoonGain * 0.27 + vec3(1.0, 0.42, 0.12) * 99.0 / (f2 * sqrt(f2)) + vec3(1.0, 0.93, 0.82) * 1.6 / (1.0 + dist * dist);
  col += E * 0.11 * white;
  // the water itself, where the bottom is lost
  float lost = smoothstep(2.5, 6.0, deep);
  col += vec3(0.0004, 0.0011, 0.0015) * uMoonGain * (1.0 - F) * lost;
  gl_FragColor = vec4(col, clamp(1.0 - (1.0 - F) * (1.0 - lost) * (1.0 - white * 0.6), 0.0, 1.0));
  ${VR_SURFACE}
  #include <colorspace_fragment>
}`,
    transparent: true, premultipliedAlpha: true, depthWrite: true, fog: false,
    polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2,
  });
  const geo = new THREE.PlaneGeometry(800, Z1 - Z0).rotateX(-Math.PI / 2).translate(0, 0.01, (Z0 + Z1) / 2);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = "lake";
  mesh.renderOrder = -1;
  mesh.userData.passable = true;
  scene.add(mesh);
  const box = new THREE.Box3(new THREE.Vector3(-400, 0, Z0), new THREE.Vector3(400, 0.02, Z1)), frustum = new THREE.Frustum(), vp = new THREE.Matrix4();
  return {
    mesh,
    attach(mirror) { u.tMirror.value = mirror.rt.texture; u.uTexMatrix.value = mirror.texMatrix; },
    /** Whether any of it lies before this camera: with none, there is no mirror to draw. */
    seenBy(camera) { camera.updateMatrixWorld(); return frustum.setFromProjectionMatrix(vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)).intersectsBox(box); },
  };
}
