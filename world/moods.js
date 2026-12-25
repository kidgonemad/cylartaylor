// Every song has its own weather. A mood is a handful of numbers; the world
// glides from one to the next over half a minute or so, and nothing jumps.
// While a song is on its words lead the weather (words.js). With none, the
// night goes on by itself: clear, green northern lights, cloud, storm, rain, a
// little snow, a lot of it, and clear again, each for a minute or so.
import * as THREE from "three";
import { WEATHER } from "./config.js";
import { NIGHT } from "./night.js";
import { WIND, blow } from "./wind.js";
import { setSnow } from "./snow.js";
import { standing, wordsOf } from "./words.js";

const HOME = {
  wind: 0.6, // how windy the night is (wind.js level)
  lake: 1, near: 0, sheets: 1, // mist: on the lake, over the meadow up to the porch, among the trees behind
  drift: 1, over: 0, run: 1, // cloud: how much goes over the moon, how much of the sky is shut, how fast it goes
  moon: 1, // how strong the moon is
  fire: 1, // the campfire's size
  rain: 0, flash: 0, // rain, and lightning
  snow: 0.48, lie: 0.48, // snow: how much falls, and how much comes to lie (snow.js)
  aurora: 1, // the northern lights
  fly: 1, calls: 1, // fireflies; crickets
  sat: 1, // how much colour is left
  shutter: 0, // a loose shutter, knocking
};
const MOODS = {
  "Love Doesn't Leave": {},
  "Alone": { snow: 0, lie: 0, wind: 1, lake: 1.2, sheets: 1.5, over: 1, run: 5, fire: 0.36, rain: 1, flash: 1, fly: 0, calls: 0, sat: 0.88 },
  "Must We": { snow: 0.85, lie: 0.85, wind: 0.1, lake: 1.9, near: 1, sheets: 2, drift: 0.5, run: 0.5, moon: 0.95, fire: 0.5, fly: 0.45, calls: 0.35, sat: 0.95 },
  "Blue Mountain": { snow: 0, lie: 0, wind: 0.28, lake: 0.12, sheets: 0.25, drift: 0, run: 0.6, moon: 1.4, fire: 0.85, sat: 1.05 },
  "Somebody's Knockin'": { snow: 0, lie: 0, wind: 1.05, lake: 0.55, sheets: 0.6, drift: 1.35, run: 8, fire: 1.12, fly: 0, calls: 0.5, shutter: 1 },
};
// the night's own round. What a song has of its own beside the weather (how much colour is left, the shutter that knocks) stays with it.
const SKY = {
  clear: { snow: 0, lie: 0.40, aurora: 0, drift: 0.08, run: 0.7, moon: 1.3, wind: 0.35, lake: 0.5, sheets: 0.5 },
  aurora: { snow: 0.16, lie: 0.46, aurora: 1.2, drift: 0.4, run: 0.8, moon: 0.95, wind: 0.5, lake: 0.8, sheets: 0.8 },
  cloudy: { snow: 0, lie: 0.36, aurora: 0.25, over: 0.5, drift: 1.5, run: 3.2, moon: 0.95, wind: 0.8, lake: 0.9, sheets: 1.1, fly: 0.4, calls: 0.7, sat: 0.96 },
  storm: { snow: 0, lie: 0.10, aurora: 0, over: 1, drift: 1, run: 5.5, wind: 1.05, lake: 1.2, sheets: 1.5, fire: 0.36, rain: 1, flash: 1, fly: 0, calls: 0, sat: 0.9 },
  rain: { snow: 0, lie: 0, aurora: 0, over: 1, drift: 1, run: 2, wind: 0.4, lake: 1.5, sheets: 1.5, fire: 0.45, rain: 0.62, fly: 0, calls: 0.2, sat: 0.92 },
  light: { snow: 0.42, lie: 0.42, aurora: 0.35, over: 0.35, drift: 1.2, run: 1.5, wind: 0.35, lake: 1, sheets: 1, fire: 0.8, fly: 0.3, calls: 0.6 },
  heavy: { snow: 1, lie: 1, aurora: 0, over: 0.88, drift: 1, run: 1.8, wind: 0.55, lake: 1.8, near: 1, sheets: 1.9, fire: 0.5, fly: 0, calls: 0.1, sat: 0.95 },
};
const ROUND = ["clear", "aurora", "cloudy", "storm", "rain", "light", "heavy"], STAY = { storm: 70, heavy: 70, rain: 60 }, STAYS = 58; // (seconds, the way there included)
const BRINGS = { "Love Doesn't Leave": "aurora", "Alone": "storm", "Must We": "heavy", "Blue Mountain": "clear", "Somebody's Knockin'": "cloudy" };
const SHORT = { home: "Love Doesn't Leave", alone: "Alone", must: "Must We", blue: "Blue Mountain", knock: "Somebody's Knockin'" };
// seconds: about two and a half of these and it has got there
const PACE = { wind: 8, lake: 13, near: 15, sheets: 13, drift: 9, over: 11, run: 8, moon: 10, fire: 9, rain: 7, snow: 11, lie: 4, aurora: 11, flash: 5, fly: 5, calls: 5, sat: 14, shutter: 5 };
const DRY_AIR = 0.02; // (less snow than this is none)
const KEYS = Object.keys(HOME), DRY = [WEATHER.wind[0], WEATHER.wind[1]], DIR = new THREE.Vector2(...DRY).normalize();

const asked = new URLSearchParams(location.search); // (lookdev: ?mood=home, alone, must, blue or knock holds one, ?sky= one of the round above; &flash=1 holds its lightning)
const held = SHORT[asked.get("mood")] ?? null;
const heldSky = ROUND.includes(asked.get("sky")) ? asked.get("sky") : null;
let goal = { ...HOME, ...(heldSky ? SKY[heldSky] : MOODS[held] ?? {}) }, song = null, at = 1, since = 0, words = null, line = -1, word = -1, heard = 0, away = false, own = {}, haste = 1, run = null, wet = WEATHER.wet;
const mid = { ...HOME };
export const MOOD = { now: { ...HOME }, flash: asked.has("flash") ? Number(asked.get("flash")) : null };

/** The song that is on now (its title), or null for none. */
export function followSong(title) {
  if (held || heldSky || title === song) return;
  song = title; if (!title) return;
  words = wordsOf(title); line = word = -1; heard = 0; away = false; haste = 1;
  at = ROUND.indexOf(words?.sky[0][2] ?? BRINGS[title] ?? "aurora"); since = 0; own = words?.sky[0][3] ?? {}; goal = weather();
}
/** The song's words, as he comes to them. clock: { title, time, on }; beat(what, how much): the ones that land on a word. */
function sing(clock, beat) {
  if (!words || clock?.title !== song || !clock.on) return false;
  const t = clock.time, k = standing(words.sky, t), w = standing(words.beat, t), near = t >= heard && t - heard < 1.5; heard = t;
  if (k !== line || away) {
    line = k; away = false; since = 0; const c = words.sky[Math.max(k, 0)];
    at = ROUND.indexOf(c[2]); own = c[3] ?? {}; goal = weather(); haste = Math.min(1, Math.max(0.16, (c[1] - Math.max(c[0], near ? 0 : t)) / 27));
  }
  // (not the ones he has skipped over)
  if (w !== word) { if (near && w > word) beat?.(words.beat[w][1], words.beat[w][2] ?? 1); word = w; }
  return true;
}
/** Where the night is in its round (for checks); to: go there now. */
export function skyNow(to) { if (ROUND.includes(to)) { at = ROUND.indexOf(to); since = 0; own = {}; haste = 1; goal = weather(); } return { name: ROUND[at], since, song, line, word }; }
const weather = () => { const m = MOODS[song] ?? {}, keeps = {}; for (const k of ["sat", "shutter"]) if (k in m) keeps[k] = m[k]; return { ...HOME, ...SKY[ROUND[at]], ...keeps, ...own }; };

/** Whether lightning may be seen: never through falling snow. */
export const mayFlash = () => MOOD.now.snow < DRY_AIR;

/** Once a frame. fixed: a still or a capture, which takes the weather as it is in the end. */
export function setMood(t, dt, uniforms, fixed, clock = null, beat = null) {
  const now = MOOD.now, led = !fixed && !held && !heldSky && sing(clock, beat);
  if (!fixed && !held && !heldSky && !led && (since += Math.min(dt, 0.25)) > (STAY[ROUND[at]] ?? STAYS)) { at = (at + 1) % ROUND.length; since = 0; away = true; own = {}; haste = 1; goal = weather(); }
  for (const k of KEYS) {
    // (it does not rain until the sky has shut)
    let want = goal[k];
    if (k === "rain" && want > 0) want *= Math.min(1, Math.max(0, (now.over - 0.6) / 0.3));
    if (k === "flash" && want > 0) want = now.over > 0.75 && now.snow < DRY_AIR ? want : 0; // (nor any lightning while it snows)
    if (k === "snow" && want > 0) want *= Math.max(0, 1 - 5 * now.rain) * (now.flash > 0.02 ? 0 : 1); // (nor both at once: the storm goes first)
    if (fixed) { now[k] = mid[k] = goal[k]; continue; }
    const q = 1 - Math.exp((-dt * 2) / ((k === "snow" && goal.flash > 0 ? 4 : PACE[k]) * haste)); // (the snow makes way for a storm)
    mid[k] += (want - mid[k]) * q;
    now[k] += (mid[k] - now[k]) * q;
  }
  run = fixed || run === null ? t * now.run : run + dt * now.run;
  blow(fixed ? 0 : dt);
  WIND.level = now.wind;
  WIND.uFire.value = now.fire * (1 + 0.5 * WIND.blaze);
  NIGHT.drift = now.drift; NIGHT.moon = now.moon; NIGHT.run = run; NIGHT.aurora = now.aurora;
  NIGHT.uSkyM.value.set(now.over, Math.min(1, now.drift), run, now.fly);
  NIGHT.uMistM.value.set(now.lake, now.near, now.sheets);
  NIGHT.uSat.value = now.sat;
  setSnow(now.snow, goal.lie, dt, NIGHT.uDirect.value, now.fire, fixed);
  const rain = Math.max(WEATHER.rain, now.rain < 0.003 ? 0 : now.rain);
  // the wind that carries the rain: changed only while none falls (its drops
  // are placed by the clock, and would all jump)
  if (rain === 0 || fixed) uniforms.uWindV.value.set(DIR.x, 0, DIR.y).multiplyScalar(0.75 * (goal.rain > 0 ? 5.4 : WEATHER.windSpeed));
  uniforms.uRain.value = rain;
  // the ground takes the best part of a minute to soak, and minutes to dry
  wet = fixed ? Math.max(WEATHER.wet, goal.rain > 0 ? 1 : 0) : Math.min(1, Math.max(WEATHER.wet, wet + (rain > 0.05 ? (rain * dt) / 45 : -dt / 170)));
  uniforms.uWet.value = wet;
  WEATHER.lensWater = 0.42 * rain; // (drops that run down the glass: post.js)
}
