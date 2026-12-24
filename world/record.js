// His songs, on the record changer by the hearth. They start with the first tap
// or key (a browser allows no sound before one), come from where the changer
// stands, and from outside are heard through the walls. Tapping one of the
// framed covers plays that song; tapping the changer plays the next. Between
// songs it does what a changer does: the arm lifts and goes back to its rest,
// the next record drops down the spindle onto the last, and the needle comes
// down at its edge.
import * as THREE from "three";
import { PEAKS } from "./peaks.js";
import { TRACKS } from "../desk2/tracks.js";
import { SPIN, TURN, armAt } from "./house.js";

const AT = new THREE.Vector3(-3.15, 1.0, -8.86), DOORWAY = new THREE.Vector3(0, 1.3, -2.2);
// [track, middle, half width, facing]: the frames as house.js hangs them
const FRAMES = [
  [2, [-3.3, 1.75, -8.97], 0.3, [0, 0, 1]], [0, [-2.65, 1.75, -8.97], 0.3, [0, 0, 1]], [1, [-2.0, 1.75, -8.97], 0.3, [0, 0, 1]],
  [3, [3.96, 1.72, -7.2], 0.25, [-1, 0, 0]], [4, [3.96, 1.72, -6.5], 0.25, [-1, 0, 0]],
].map(([k, p, r, n]) => ({ k, p: new THREE.Vector3(...p), r, n: new THREE.Vector3(...n) }));

/** The changer itself: a list of moves, each some seconds long, one after another. */
function changer() {
  const OUT = armAt(0.143), IN = armAt(0.064), ease = (u) => u * u * (3 - 2 * u), mix = (a, b, u) => a + (b - a) * u;
  const drop = TURN.uDrop.value, song = TURN.uSong.value;
  let arm = TURN.rest, up = 1, n = 1, moves = [], t0 = 0;
  const pose = () => {
    // (the tip's height over the topmost record; 0: the needle in its groove)
    const top = TURN.plate + n * TURN.thick + 0.013;
    TURN.uArm.value.set(TURN.rest - arm, mix(top - TURN.pivot[1], 0, up));
  };
  pose();
  return {
    get busy() { return moves.length > 0; },
    /** Put song k on; done: the needle is in. */
    change(k, { needle, done }) {
      moves = []; t0 = performance.now();
      const add = (s, f, end) => moves.push({ s, f, end });
      if (up < 1) { const u0 = up; add(0.32 * (1 - u0) + 0.02, (u) => { up = mix(u0, 1, ease(u)); }); }
      // (a record caught half way down lands first)
      for (let i = 0; i < 5; i++) drop[i] = i < n ? 0 : TURN.wait;
      if (song[n - 1] !== k) {
        if (Math.abs(arm - TURN.rest) > 0.01) { const a0 = arm; add(0.25 + (0.5 * Math.abs(TURN.rest - a0)) / (TURN.rest - IN), (u) => { arm = mix(a0, TURN.rest, ease(u)); }); }
        // the last one is down: they all go back up the spindle
        const at = n === 5 ? 0 : n;
        if (n === 5) add(0.7, (u) => { for (let i = 0; i < 5; i++) drop[i] = TURN.wait * ease(u); }, () => { n = 0; });
        add(0.3, (u) => { song[at] = k; drop[at] = TURN.wait * (u < 0.62 ? 1 - (u / 0.62) ** 2 : 0.05 * Math.sin(((u - 0.62) / 0.38) * Math.PI)); }, () => { drop[at] = 0; n = at + 1; });
        add(0.12, () => {});
      }
      let from = null;
      add(0.75, (u) => { from ??= arm; arm = mix(from, OUT, ease(u)); });
      add(0.38, (u) => { up = 1 - ease(u); }, needle);
      add(0.42, () => {}, done);
    },
    /** Once a frame; along: how far through the song it is, 0..1. */
    step(along) {
      const now = performance.now();
      while (moves.length) {
        const m = moves[0], u = Math.min(1, (now - t0) / 1000 / m.s);
        m.f(u); if (u < 1) break;
        moves.shift(); t0 += m.s * 1000; m.end?.();
      }
      if (!moves.length && up === 0) arm = mix(OUT, IN, along);
      pose();
    },
  };
}

export function createRecord({ onChange = () => {} } = {}) {
  const audio = new Audio();
  audio.preload = "none";
  let i = 0, ctx = null, gain = null, dull = null, side = null, muted = false, wanted = false, held = false, fit = null;
  const deck = changer();
  const src = (k) => new URL(TRACKS[k].file, new URL("../desk2/", import.meta.url)).href;
  const state = () => ({ title: TRACKS[i].title, playing: !audio.paused || (wanted && !held && deck.busy), wanted, index: i, time: audio.currentTime || 0, length: audio.duration || PEAKS[TRACKS[i].title][0] });
  const put = (k) => { i = (k + TRACKS.length) % TRACKS.length; audio.src = src(i); onChange(state()); };
  const go = () => audio.play().catch((e) => { if (e?.name === "AbortError") return; wanted = false; onChange(state()); });
  // the needle finding the groove: a soft knock, and a second of dust under it
  const needle = () => {
    if (!ctx || held) return;
    const rate = ctx.sampleRate, b = ctx.createBuffer(1, Math.floor(rate * 1.5), rate), x = b.getChannelData(0);
    for (let k = 0; k < x.length; k++) { const t = k / rate; x[k] = Math.sin(6.283 * (72 - 60 * Math.min(t, 0.2)) * t) * Math.exp(-t / 0.03) * 0.34 + (Math.random() - 0.5) * 0.012 * Math.min(1, t / 0.05) * (1 - t / 1.5); }
    for (let c = 0; c < 26; c++) { const k0 = Math.floor((0.03 + 1.4 * Math.random()) * rate), a = (0.04 + 0.16 * Math.random() ** 3) * (1 - k0 / x.length), m = rate * (0.0004 + 0.001 * Math.random()); for (let k = 0; k < m * 5 && k0 + k < x.length; k++) x[k0 + k] += a * Math.exp(-k / m) * (k % 7 < 3 ? 1 : -1); }
    const s = ctx.createBufferSource(); s.buffer = b; s.connect(dull); s.start();
  };
  // the changer runs by the clock, whether or not a frame is drawn
  const run = () => { deck.step(audio.duration > 0 ? audio.currentTime / audio.duration : 0); if (!deck.busy && fit) { clearInterval(fit); fit = null; } };
  const change = (k) => {
    audio.pause(); put(k); audio.preload = "auto";
    // (asked for in the tap itself, which is when a phone allows it, and held until the needle is down)
    audio.play().catch(() => {}); audio.pause();
    deck.change(i, { needle, done: () => { if (wanted && !held) go(); } });
    fit ??= setInterval(run, 50);
    onChange(state());
  };
  put(0);
  for (const e of ["play", "pause"]) audio.addEventListener(e, () => onChange(state()));
  audio.addEventListener("ended", () => change(i + 1));
  const wire = () => {
    if (ctx) return;
    ctx = new (window.AudioContext ?? window.webkitAudioContext)();
    gain = ctx.createGain(); gain.gain.value = 0;
    dull = ctx.createBiquadFilter(); dull.type = "lowpass"; dull.frequency.value = 16000; dull.Q.value = 0.3;
    side = ctx.createStereoPanner();
    ctx.createMediaElementSource(audio).connect(dull).connect(side).connect(gain).connect(ctx.destination);
  };
  const v = new THREE.Vector3(), d = new THREE.Vector3(), q = new THREE.Vector3();
  return {
    state,
    start() { wire(); ctx.resume(); if (wanted) return; wanted = true; change(i); },
    play(k) { wire(); ctx.resume(); wanted = true; held = false; change(k); },
    /** Stop where it is, or go on (the laptop's button). */
    toggle() { if (!wanted) return this.play(i); this.hold(!held); onChange(state()); },
    /** To a place in the song, 0..1. */
    seek(u) { if (!wanted) this.play(i); if (audio.duration > 0) audio.currentTime = u * audio.duration; },
    next() { this.play(i + 1); },
    /** The page's own pause, and its return. */
    hold(on) { held = on; if (!wanted) return; if (on) audio.pause(); else if (!deck.busy) go(); },
    setMuted(m) { muted = m; },
    /** Loudness, dullness and side by where the listener stands. */
    update(dt, camera) {
      if (wanted && !held) SPIN.value = (SPIN.value + dt * 3.49) % 6.28318; // 33⅓ turns a minute
      run();
      if (!ctx) return;
      const p = camera.position, inside = p.z < -2.2 && p.z > -9.4 && Math.abs(p.x) < 4.4, now = ctx.currentTime;
      const from = inside ? AT : DOORWAY, r = p.distanceTo(from);
      const front = p.z > -2.2 ? Math.max(0, 1 - Math.abs(p.x) / (1.5 + (p.z + 2.2))) : 0; // before the open door it is clearer
      const g = inside ? 0.85 / (1 + r * 0.07) : Math.max(0.17, 0.55 / (1 + r * 0.13)) * (0.75 + 0.25 * front);
      gain.gain.setTargetAtTime(muted ? 0 : g, now, 0.18);
      dull.frequency.setTargetAtTime(inside ? 16000 : 900 + 5200 * front / (1 + r * 0.12), now, 0.2);
      v.copy(from).sub(p).normalize(); d.set(1, 0, 0).applyQuaternion(camera.quaternion);
      side.pan.setTargetAtTime(v.dot(d) * 0.45, now, 0.15);
    },
    /** What is under a tap at (x, y), -1..1 across the picture. True: something played. */
    tap(camera, x, y) {
      camera.getWorldPosition(v); d.set(x, y, 0.5).unproject(camera).sub(v).normalize();
      if (v.z > -2 || v.z < -9.4 || Math.abs(v.x) > 4.4) return false;
      q.copy(AT).sub(v); const along = q.dot(d);
      if (along > 0 && along < 4.5 && q.addScaledVector(d, -along).length() < 0.34) return this.next(), true;
      for (const f of FRAMES) {
        const c = d.dot(f.n); if (c > -0.05) continue;
        const t = q.copy(f.p).sub(v).dot(f.n) / c; if (t < 0) continue;
        q.copy(v).addScaledVector(d, t).sub(f.p);
        if (Math.max(Math.abs(q.x), Math.abs(q.y), Math.abs(q.z)) < f.r + 0.06) return this.play(f.k), true;
      }
      return false;
    },
  };
}
