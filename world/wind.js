// The wind: one gust that crosses the place, which everything reads. How hard
// it blows is a slow curve of the clock (mostly calm, a real gust now and
// then); where it blows is a pattern that travels downwind over the ground, so
// it is seen coming: the trees, then the grass, then the water.
import * as THREE from "three";
import { WEATHER } from "./config.js";

const DIR = new THREE.Vector2(...WEATHER.wind).normalize(), SPEED = 4.6; // metres a second the gusts travel
const SINES = [[61, 0.34, 0.4], [37, 0.26, 2.1], [23, 0.2, 4.4], [13, 0.12, 1.2], [7, 0.08, 3.3]];

export const WIND = {
  /** downwind (x, z), how hard now 0..1, metres the gusts have come */
  uWindG: { value: new THREE.Vector4(DIR.x, DIR.y, 0.2, 0) },
  uWTime: { value: 0 },
  /** how wet everything stands, 0..1 (moods.js: the storm) */
  uDrench: { value: 0 },
  /** what it does by the campfire: the flames' lean, and the sparks' way (metres a second) */
  uLean: { value: new THREE.Vector2() },
  uBlow: { value: new THREE.Vector3() },
  /** a log settling in the fire: 1 as it falls, gone in a second or two (every POP seconds) */
  uFlare: { value: 0 },
  /** the air a train drags with it: from x, to x (its nose, its tail), along z, how hard */
  uWash: { value: new THREE.Vector4(1e4, 1e4, 0, 0) },
  /** how windy the night is: 0 still, 1 a storm */
  level: 0.6,
  /** the campfire's size: 1 as built (moods.js) */
  uFire: { value: 1 },
};

export const POP = [43, 19]; // how often a log settles, and when the first does

/** How hard it blows at time t, 0..1, anywhere. */
export function pressure(t) {
  let p = 0.5;
  for (const [T, a, k] of SINES) p += 0.5 * a * Math.sin((t * 6.28318) / T + k * 1.7);
  const s = Math.min(1, Math.max(0, (p - 0.3) / 0.6));
  return (0.12 + 0.88 * s * s * (3 - 2 * s)) * WIND.level;
}

/** How hard it blows at (x, z): the same sum the shaders do. */
export function gustAt(x, z) {
  const u = WIND.uWindG.value, a = x * u.x + z * u.y - u.w, c = -x * u.y + z * u.x;
  const f = 0.5 + 0.5 * Math.sin(a * 0.105 + 1.3 * Math.sin(c * 0.061 + a * 0.017)), g = 0.5 + 0.5 * Math.sin(a * 0.37 + c * 0.19 + 2 * Math.sin(c * 0.11));
  return u.z * (0.3 + f * f * (0.45 + 0.45 * g)) + washAt(x, z);
}
const step3 = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** The train's own wind at (x, z): a slap at its nose, a drag along it, a tail of eddies. */
export function washAt(x, z) {
  const w = WIND.uWash.value;
  return w.w <= 0 ? 0 : w.w * step3(w.x - 9, w.x + 2, x) * (1 - step3(w.y, w.y + 38, x)) * Math.exp(-Math.max(0, Math.abs(z - w.z) - 1.6) / 2.6);
}

export function setWind(t) {
  WIND.uWTime.value = t;
  WIND.uWindG.value.z = pressure(t);
  WIND.uWindG.value.w = t * SPEED;
  const g = gustAt(4, 20), s = (((t - POP[1]) % POP[0]) + POP[0]) % POP[0];
  WIND.uFlare.value = Math.min(1, s * 9) * Math.exp(-s * 1.3);
  WIND.uLean.value.copy(DIR).multiplyScalar(0.4 + 5.5 * g);
  WIND.uBlow.value.set(DIR.x, 0, DIR.y).multiplyScalar(0.7 + 5 * g);
}

/** How far a lamp on a cord has swung, as a share of its reach (x, z). */
export const swayAt = (t) => { const g = gustAt(0, -1.9); return [DIR.x * g + Math.sin(t * 2.6) * (0.06 + 0.5 * g), DIR.y * g * 0.6 + Math.sin(t * 2.3 + 1) * (0.05 + 0.4 * g)]; };

export const WIND_GLSL = /* glsl */ `
uniform vec4 uWindG, uWash; uniform float uWTime;
float fvWash(vec2 p) {
  if (uWash.w <= 0.0) return 0.0;
  return uWash.w * smoothstep(uWash.x - 9.0, uWash.x + 2.0, p.x) * (1.0 - smoothstep(uWash.y, uWash.y + 38.0, p.x)) * exp(-max(0.0, abs(p.y - uWash.z) - 1.6) / 2.6) * (0.75 + 0.25 * sin(p.x * 0.9 + uWTime * 11.0));
}
float fvGust(vec2 p) {
  float a = dot(p, uWindG.xy) - uWindG.w, c = dot(p, vec2(-uWindG.y, uWindG.x));
  float f = 0.5 + 0.5 * sin(a * 0.105 + 1.3 * sin(c * 0.061 + a * 0.017)), g = 0.5 + 0.5 * sin(a * 0.37 + c * 0.19 + 2.0 * sin(c * 0.11));
  return uWindG.z * (0.3 + f * f * (0.45 + 0.45 * g)) + fvWash(p);
}
// a tree in it: s holds where the tree stands, its own beat, and how far out
// along a bough the point is (0 the trunk, 1 the tip)
vec3 fvTree(vec3 p, vec4 s, float tip) {
  float g = fvGust(s.xy), t = uWTime, h = max(p.y, 0.0) / 18.0;
  p.xz += uWindG.xy * (h * h * g * (0.3 + 0.16 * sin(t * 0.9 + s.z)));
  float b = s.w * s.w;
  p.y += b * g * (0.17 * sin(t * 1.7 + s.z * 3.0 + p.y * 0.8) - 0.06);
  p.xz += uWindG.xy * (b * g * (0.12 + 0.09 * sin(t * 2.3 + p.y * 1.3 + s.z)));
  p += tip * (0.004 + 0.035 * g) * vec3(sin(t * 6.1 + p.z * 5.0), sin(t * 7.3 + p.x * 4.0 + s.z), sin(t * 5.3 + p.y * 6.0));
  return p;
}`;
