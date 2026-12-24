// His songs, on the record player by the hearth. They start with the first tap
// or key (a browser allows no sound before one), come from where the player
// stands, and from outside are heard through the walls. Tapping one of the
// framed covers plays that song; tapping the player plays the next. Between
// songs it does what a changer does: the arm lifts and swings out, the next
// record drops down the spindle onto the last, and the needle comes down at
// its edge. After the fifth all of them go back up.
import { TOUCH } from "./touch.js";
import * as THREE from "three";
import { TRACKS } from "../desk2/tracks.js";
import { PEAKS } from "./peaks.js";
import { TURN, armAt, pose, surface, waits as wait } from "./deck.js";

const AT = new THREE.Vector3(-3.15, 1.0, -8.815), DOORWAY = new THREE.Vector3(0, 1.3, -2.2);
/** The player with its cover, for a finger. */
const BODY = new THREE.Box3(new THREE.Vector3(-3.35, 0.87, -9.05), new THREE.Vector3(-2.89, 1.28, -8.63));
// [track, middle, half width, facing]: the frames as house.js hangs them
const FRAMES = [
  [2, [-3.3, 1.75, -8.97], 0.3, [0, 0, 1]], [0, [-2.65, 1.75, -8.97], 0.3, [0, 0, 1]], [1, [-2.0, 1.75, -8.97], 0.3, [0, 0, 1]],
  [3, [3.96, 1.72, -7.2], 0.25, [-1, 0, 0]], [4, [3.96, 1.72, -6.5], 0.25, [-1, 0, 0]],
].map(([k, p, r, n]) => ({ k, p: new THREE.Vector3(...p), r, n: new THREE.Vector3(...n) }));

const RPM = (100 / 3 / 60) * 2 * Math.PI; // 33⅓ turns a minute, in radians a second
/** The player itself: a list of moves, each some seconds long, one after
 *  another, and a heavy platter. n records lie on it, the rest wait on the
 *  spindle's fingers. clock: milliseconds (bake/arm.cjs runs it by hand). */
export function changer(clock = () => performance.now()) {
  const ease = (u) => u * u * (3 - 2 * u), mix = (a, b, u) => a + (b - a) * u, UP = 0.011;
  const rec = TURN.uRec.value, song = TURN.uSong.value, own = [0, 0, 0, 0, 0], vu = [-40, -40];
  let n = 1, moves = [], t0 = 0, last = null, tip = TURN.restTip, arm = armAt(TURN.restR, tip), cue = 0, over = 0, spin = 0, speed = 0, falling = false, played = false, high = [0, 0, 0, 0, 0];
  const travel = () => Math.max(surface(n) + UP, TURN.restTip + 0.005);
  const lie = (m) => { for (let k = 0; k < 5; k++) high[k] = k < m ? 0 : wait(k, m); over = (1 - m) * TURN.thick; };
  lie(1);
  const show = () => { for (let k = 0; k < 5; k++) rec[k].set(high[k], rec[k].y); pose({ arm, tip, spin, over, cue, vu }); };
  show();
  return {
    get busy() { return moves.length > 0; },
    /** What a check wants to know. */
    get state() { return { n, arm, tip, cue, over, spin, speed, high, song }; },
    /** Put song k on; needle: it touches, done: it is in the groove. */
    change(k, { needle, done } = {}) {
      moves = []; t0 = clock(); played = false; if (falling) { falling = false; n++; } // (a record on its way down goes all the way)
      const add = (s, f, end) => moves.push({ s, f, end });
      let a0, y0; const lift = () => { a0 = null; add(0.3, (u) => { if (a0 === null) { a0 = tip; y0 = cue; } tip = mix(a0, Math.max(a0, travel()), ease(u)); cue = mix(y0, 1, ease(u)); }); };
      lift();
      // (what was caught half way comes to lie first)
      if (high.some((h, i) => Math.abs(h - (i < n ? 0 : wait(i, n))) > 1e-5)) { let from = null; add(0.25, (u) => { from ??= [...high, over]; for (let i = 0; i < 5; i++) high[i] = mix(from[i], i < n ? 0 : wait(i, n), ease(u)); over = mix(from[5], (1 - n) * TURN.thick, ease(u)); }); }
      if (song[n - 1] !== k) {
        const out = armAt(TURN.restR, travel()); let from = null;
        if (Math.abs(arm - out) > 0.02) add(0.2 + 0.55 * Math.min(1, Math.abs(out - arm) / 0.75), (u) => { from ??= arm; arm = mix(from, armAt(TURN.restR, tip), ease(u)); });
        const at = n === 5 ? 0 : n;
        // the last one is down: they all go back up, what steadies them out of their way
        if (n === 5) { let o = 0; add(0.25, (u) => { if (!u) return; over = mix((1 - 5) * TURN.thick, TURN.thick * 1.6, ease(u)); }, () => { n = 0; o = over; });
          add(0.95, (u) => { for (let i = 0; i < 5; i++) high[i] = wait(i, 0) * ease(Math.max(0, Math.min(1, u * 1.25 - 0.05 * (4 - i)))); }); add(0.12, (u) => { over = mix(o, TURN.thick, ease(u)); }); }
        // (each song on one record only: the one that waits next takes its label from whichever has it)
        const has = song.indexOf(k); if (has >= 0) song[has] = song[at];
        song[at] = k;
        // it falls the last bit of a second, on a cushion of air at the end; those above it sink by one
        add(0.34, (u) => { falling = true; const w = wait(at, at), v = u < 0.55 ? 1 - (u / 0.55) ** 2 * 0.93 : 0.07 * (1 - (u - 0.55) / 0.45) ** 2; high[at] = w * v; const q = ease(Math.min(1, u * 2.2)); for (let i = at + 1; i < 5; i++) high[i] = wait(i, at) - TURN.thick * q; over = (1 - at - q) * TURN.thick; }, () => { falling = false; n = at + 1; lie(n); });
        add(0.12, () => {});
      }
      { let from = null, y = 0; add(0.75, (u) => { if (from === null) { from = arm; y = tip; } tip = mix(y, travel(), ease(Math.min(1, u * 3))); arm = mix(from, armAt(TURN.first, tip), ease(u)); }); }
      { let y = null; add(0.42, (u) => { y ??= tip; cue = 1 - ease(u); tip = mix(y, surface(n), 1 - (1 - u) ** 2.2); arm = armAt(TURN.first, tip); }, () => { played = true; needle?.(); }); }
      add(0.35, () => {}, done);
    },
    /** Once a frame; along: how far through the song it is, 0..1; on: the motor runs; level: how loud, for the meters. */
    step(along, on = false, level = null) {
      const now = clock(), dt = last === null ? 0 : Math.min(0.1, (now - last) / 1000); last = now;
      while (moves.length) {
        const m = moves[0], u = Math.min(1, (now - t0) / 1000 / m.s);
        m.f(u); if (u < 1) break;
        moves.shift(); t0 += m.s * 1000; m.end?.();
      }
      // a heavy platter: a second and a half to its speed, longer to stand still
      speed += ((on ? RPM : 0) - speed) * (1 - Math.exp(-dt / (on ? 0.45 : 0.8))); if (!on && speed < 0.012) speed = 0; else if (on && RPM - speed < 0.004) speed = RPM;
      spin += speed * dt;
      for (let k = 0; k < 5; k++) { // (a record goes round with what it lies on; one that has just come down slips a moment)
        const to = k < n && high[k] < 0.0004 ? speed : 0; own[k] += (to - own[k]) * (1 - Math.exp(-dt / 0.09)); if (Math.abs(to - own[k]) < 0.01) own[k] = to;
        rec[k].y = (rec[k].y + own[k] * dt) % (2 * Math.PI);
      }
      spin %= 2 * Math.PI;
      if (!moves.length && played) { tip = surface(n); arm = armAt(mix(TURN.first, TURN.last, along), tip); }
      for (const k of [0, 1]) { const to = level ? level[k] : -40; vu[k] += (to - vu[k]) * (1 - Math.exp(-dt / (to > vu[k] ? 0.09 : 0.22))); }
      show();
    },
  };
}

export function createRecord({ onChange = () => {} } = {}) {
  const audio = new Audio();
  audio.preload = "none";
  let i = 0, ctx = null, gain = null, dull = null, side = null, ears = null, muted = false, wanted = false, held = false, fit = null;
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
  // the player runs by the clock, whether or not a frame is drawn
  const turning = () => wanted && !held && (deck.busy || !audio.paused), wave = new Float32Array(1024);
  const loud = (e) => { e.getFloatTimeDomainData(wave); let s = 0; for (const x of wave) s += x * x; return 10 * Math.log10(s / wave.length + 1e-6) + 15; }; // (0 on the meter: the loud parts of his songs)
  const run = () => { deck.step(audio.duration > 0 ? audio.currentTime / audio.duration : 0, turning(), ears && !audio.paused ? ears.map(loud) : null); if (!deck.busy && fit) { clearInterval(fit); fit = null; } };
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
    const from = ctx.createMediaElementSource(audio), two = ctx.createChannelSplitter(2); from.connect(two);
    ears = [0, 1].map((k) => { const e = ctx.createAnalyser(); e.fftSize = 1024; two.connect(e, k); return e; }); // (what the amplifier's meters show)
    from.connect(dull).connect(side).connect(gain).connect(ctx.destination);
  };
  const v = new THREE.Vector3(), d = new THREE.Vector3(), q = new THREE.Vector3(), ray = new THREE.Ray(), hit = new THREE.Box3();
  return {
    state,
    start() { wire(); ctx.resume(); if (wanted) return; wanted = true; change(i); },
    play(k) { wire(); ctx.resume(); wanted = true; held = false; change(k); },
    next() { this.play(i + 1); },
    /** Stop where it is, or go on (the laptop's button). */
    toggle() { if (!wanted) return this.play(i); this.hold(!held); onChange(state()); },
    /** To a place in the song, 0..1. */
    seek(u) { if (!wanted) this.play(i); if (audio.duration > 0) audio.currentTime = u * audio.duration; },
    /** The page's own pause, and its return. */
    hold(on) { held = on; if (!wanted) return; if (on) audio.pause(); else if (!deck.busy) go(); },
    setMuted(m) { muted = m; },
    /** Loudness, dullness and side by where the listener stands. */
    update(dt, camera) {
      run();
      if (!ctx) return;
      const p = camera.position, inside = p.z < -2.2 && p.z > -9.4 && Math.abs(p.x) < 4.4, now = ctx.currentTime;
      const from = inside ? AT : DOORWAY, r = p.distanceTo(from);
      const shut = TOUCH.uShut.value, front = p.z > -2.2 ? (1 - shut) * Math.max(0, 1 - Math.abs(p.x) / (1.5 + (p.z + 2.2))) : 0; // before the open door it is clearer
      const g = inside ? 0.85 / (1 + r * 0.07) : Math.max(0.17, 0.55 / (1 + r * 0.13)) * (0.75 + 0.25 * front) * (1 - 0.35 * shut);
      gain.gain.setTargetAtTime(muted ? 0 : g, now, 0.18);
      dull.frequency.setTargetAtTime(inside ? 16000 : 900 - 350 * shut + 5200 * front / (1 + r * 0.12), now, 0.2);
      v.copy(from).sub(p).normalize(); d.set(1, 0, 0).applyQuaternion(camera.quaternion);
      side.pan.setTargetAtTime(v.dot(d) * 0.45, now, 0.15);
    },
    /** What is under a tap at (x, y), -1..1 across the picture. True: something played. */
    tap(camera, x, y) {
      camera.getWorldPosition(v); d.set(x, y, 0.5).unproject(camera).sub(v).normalize();
      if (v.z > -2 || v.z < -9.4 || Math.abs(v.x) > 4.4) return false;
      // (the player, its open cover too, a little larger the farther off: a finger is no needle)
      const far = v.distanceTo(AT); ray.set(v, d); if (far < 4.5 && (hit.copy(BODY).expandByScalar(0.03 + 0.02 * far).containsPoint(v) || ray.intersectBox(hit, q))) return this.next(), true;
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
