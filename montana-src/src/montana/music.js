// Background music: Cylar Taylor's songs on a loop.
// Browsers only allow sound after the visitor taps or clicks, so it starts on the first one.
const BASE = new URL('../clyartaylor-journey/game/b/', document.baseURI).href;
export const SONGS = [
  { title: 'Blue Mountain', file: 'CtBlueMtn0001.m4a' },
  { title: "Somebody's Knockin", file: 'CtKnockin0001.m4a' },
  { title: 'Must We', file: 'CtMustWe0001.m4a' },
];

export function createMusic({ onChange } = {}) {
  const audio = new Audio();
  audio.preload = 'auto';
  audio.volume = 0.7;
  let i = 0, started = false, muted = false, startedAt = 0;
  const load = () => { audio.src = BASE + SONGS[i].file; onChange && onChange(state()); };
  const state = () => ({ title: SONGS[i].title, playing: started && !audio.paused, muted });
  audio.addEventListener('ended', () => { i = (i + 1) % SONGS.length; load(); audio.play().catch(() => {}); });
  audio.addEventListener('play', () => onChange && onChange(state()));
  audio.addEventListener('pause', () => onChange && onChange(state()));
  load();
  const start = () => {
    if (started) return;
    started = true; startedAt = performance.now();
    audio.play().catch(() => { started = false; });
  };
  const unlock = () => { start(); if (started) { window.removeEventListener('pointerdown', unlock); window.removeEventListener('keydown', unlock); } };
  window.addEventListener('pointerdown', unlock);
  window.addEventListener('keydown', unlock);
  return {
    start,
    toggleMute() { if (performance.now() - startedAt < 800) return muted; muted = !muted; audio.muted = muted; if (!started) start(); onChange && onChange(state()); return muted; },
    next() { i = (i + 1) % SONGS.length; load(); if (started) audio.play().catch(() => {}); },
    state,
  };
}
