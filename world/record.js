// His songs, on the turntable by the hearth. They start with the first tap or
// key (a browser allows no sound before one), come from where the record
// player stands, and from outside are heard through the walls. Tapping one of
// the framed covers plays that song; tapping the turntable plays the next.
import * as THREE from "three";
import { TRACKS } from "../desk2/tracks.js";
import { SPIN } from "./house.js";

const AT = new THREE.Vector3(-3.15, 1.0, -8.86), DOORWAY = new THREE.Vector3(0, 1.3, -2.2);
// [track, middle, half width, facing]: the frames as house.js hangs them
const FRAMES = [
  [2, [-3.3, 1.75, -8.97], 0.3, [0, 0, 1]], [0, [-2.65, 1.75, -8.97], 0.3, [0, 0, 1]], [1, [-2.0, 1.75, -8.97], 0.3, [0, 0, 1]],
  [3, [3.96, 1.72, -7.2], 0.25, [-1, 0, 0]], [4, [3.96, 1.72, -6.5], 0.25, [-1, 0, 0]],
].map(([k, p, r, n]) => ({ k, p: new THREE.Vector3(...p), r, n: new THREE.Vector3(...n) }));

export function createRecord({ onChange = () => {} } = {}) {
  const audio = new Audio();
  audio.preload = "none";
  let i = 0, ctx = null, gain = null, dull = null, side = null, muted = false, wanted = false;
  const src = (k) => new URL(TRACKS[k].file, new URL("../desk2/", import.meta.url)).href;
  const state = () => ({ title: TRACKS[i].title, playing: !audio.paused, wanted });
  const put = (k) => { i = (k + TRACKS.length) % TRACKS.length; audio.src = src(i); onChange(state()); };
  const go = () => audio.play().catch(() => { wanted = false; onChange(state()); });
  put(0);
  for (const e of ["play", "pause"]) audio.addEventListener(e, () => onChange(state()));
  audio.addEventListener("ended", () => { put(i + 1); go(); });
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
    start() { wire(); ctx.resume(); if (wanted) return; wanted = true; go(); },
    play(k) { wire(); ctx.resume(); wanted = true; put(k); go(); },
    next() { this.play(i + 1); },
    /** The page's own pause, and its return. */
    hold(on) { if (!wanted) return; if (on) audio.pause(); else go(); },
    setMuted(m) { muted = m; },
    /** Loudness, dullness and side by where the listener stands. */
    update(dt, camera) {
      if (!audio.paused) SPIN.value = (SPIN.value + dt * 3.49) % 6.28318; // 33⅓ turns a minute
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
