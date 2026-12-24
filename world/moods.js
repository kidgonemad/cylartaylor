// Every song has its own weather. A mood is a handful of numbers; the world
// glides from one to the next over half a minute or so, and nothing jumps.
// The song that is on sets it (record.js); before any, it is the calm night.
// "Alone" is the one that storms.
import * as THREE from "three";
import { WEATHER } from "./config.js";
import { NIGHT } from "./night.js";
import { WIND } from "./wind.js";
import { setSnow } from "./snow.js";

const HOME = {
  wind: 0.6, // how windy the night is (wind.js level)
  lake: 1, near: 0, sheets: 1, // mist: on the lake, over the meadow up to the porch, among the trees behind
  drift: 1, over: 0, run: 1, // cloud: how much goes over the moon, how much of the sky is shut, how fast it goes
  moon: 1, // how strong the moon is
  fire: 1, // the campfire's size
  rain: 0, flash: 0, // rain, and lightning
  snow: 0.34, // snow: how much falls, and how much comes to lie (snow.js)
  fly: 1, calls: 1, // fireflies; crickets and owls
  sat: 1, // how much colour is left
  shutter: 0, // a loose shutter, knocking
};
const MOODS = {
  "Love Doesn't Leave": {},
  "Alone": { snow: 0, wind: 1, lake: 1.2, sheets: 1.5, over: 1, run: 5, fire: 0.36, rain: 1, flash: 1, fly: 0, calls: 0, sat: 0.88 },
  "Must We": { snow: 0.85, wind: 0.1, lake: 1.9, near: 1, sheets: 2, drift: 0.5, run: 0.5, moon: 0.95, fire: 0.5, fly: 0.45, calls: 0.35, sat: 0.95 },
  "Blue Mountain": { snow: 0, wind: 0.28, lake: 0.12, sheets: 0.25, drift: 0, run: 0.6, moon: 1.4, fire: 0.85, sat: 1.05 },
  "Somebody's Knockin'": { snow: 0, wind: 1.05, lake: 0.55, sheets: 0.6, drift: 1.35, run: 8, fire: 1.12, fly: 0, calls: 0.5, shutter: 1 },
};
const SHORT = { home: "Love Doesn't Leave", alone: "Alone", must: "Must We", blue: "Blue Mountain", knock: "Somebody's Knockin'" };
// seconds: about two and a half of these and it has got there
const PACE = { wind: 8, lake: 13, near: 15, sheets: 13, drift: 9, over: 11, run: 8, moon: 10, fire: 9, rain: 7, snow: 11, flash: 5, fly: 5, calls: 5, sat: 14, shutter: 5 };
const KEYS = Object.keys(HOME), DRY = [WEATHER.wind[0], WEATHER.wind[1]], DIR = new THREE.Vector2(...DRY).normalize();

const asked = new URLSearchParams(location.search); // (lookdev: ?mood=alone, must, blue or knock holds one; &flash=1 holds its lightning)
const held = SHORT[asked.get("mood")] ?? null;
let goal = { ...HOME, ...(MOODS[held] ?? {}) }, run = null, wet = WEATHER.wet;
const mid = { ...HOME };
export const MOOD = { now: { ...HOME }, flash: asked.has("flash") ? Number(asked.get("flash")) : null };

/** The song that is on now (its title), or null for none. */
export function followSong(title) { if (!held) goal = { ...HOME, ...(MOODS[title] ?? {}) }; }

/** Once a frame. fixed: a still or a capture, which takes the weather as it is in the end. */
export function setMood(t, dt, uniforms, fixed) {
  const now = MOOD.now;
  for (const k of KEYS) {
    // (it does not rain until the sky has shut)
    let want = goal[k];
    if (k === "rain" && want > 0) want *= Math.min(1, Math.max(0, (now.over - 0.6) / 0.3));
    if (k === "flash" && want > 0) want = now.over > 0.75 ? want : 0;
    if (k === "snow" && want > 0) want *= Math.max(0, 1 - 5 * now.rain); // (nor both at once)
    if (fixed) { now[k] = mid[k] = goal[k]; continue; }
    const q = 1 - Math.exp((-dt * 2) / PACE[k]);
    mid[k] += (want - mid[k]) * q;
    now[k] += (mid[k] - now[k]) * q;
  }
  run = fixed || run === null ? t * now.run : run + dt * now.run;
  WIND.level = now.wind;
  WIND.uFire.value = now.fire;
  NIGHT.drift = now.drift; NIGHT.moon = now.moon; NIGHT.run = run;
  NIGHT.uSkyM.value.set(now.over, Math.min(1, now.drift), run, now.fly);
  NIGHT.uMistM.value.set(now.lake, now.near, now.sheets);
  NIGHT.uSat.value = now.sat;
  setSnow(now.snow, goal.snow * Math.max(0, 1 - 5 * now.rain), dt, NIGHT.uDirect.value, now.fire, fixed);
  const rain = Math.max(WEATHER.rain, now.rain < 0.003 ? 0 : now.rain);
  // the wind that carries the rain: changed only while none falls (its drops
  // are placed by the clock, and would all jump)
  if (rain === 0 || fixed) uniforms.uWindV.value.set(DIR.x, 0, DIR.y).multiplyScalar(0.75 * (goal.rain > 0 ? 5.4 : WEATHER.windSpeed));
  uniforms.uRain.value = rain;
  // the ground takes the best part of a minute to soak, and minutes to dry
  wet = fixed ? Math.max(WEATHER.wet, goal.rain) : Math.min(1, Math.max(WEATHER.wet, wet + (rain > 0.05 ? (rain * dt) / 45 : -dt / 170)));
  uniforms.uWet.value = wet;
  WEATHER.lensWater = 0.42 * rain;
}
