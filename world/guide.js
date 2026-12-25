// Cylar Taylor's cabin (kidgonemad/cylartaylor): Cylar himself, who puts his
// head up at the foot of the page behind a ribbon with his words, and the finger
// that points at what answers to a tap. The pop-up goes by "Over the Hills"
// (McBess and ultranoir: its ribbon, hand and movement, used with permission;
// lettering: Single Sleeve, Vic Fieger). His faces are one picture a hat,
// art/guide/cap.webp and santa.webp: five rows (MOODS), four columns (at rest,
// the jaw down a little, a lot, a blink); put another there and he wears it.
import * as THREE from "three";
import { LIGHTS } from "./touch.js";
import { TRAIN, noseAt } from "./train.js";

const MOODS = ["happy", "wink", "surprised", "doubt", "angry"], HEARTH = LIGHTS.findIndex((l) => l.name === "the fire");
const now = new Date(), asked = new URLSearchParams(globalThis.location?.search).get("xmas"); // (lookdev: ?xmas=1 or 0)
export const XMAS = asked ? asked === "1" : now.getMonth() === 11 || (now.getMonth() === 0 && now.getDate() === 1);
if (XMAS) globalThis.document?.documentElement.classList.add("xmas"); // (white ribbon, white tags: style.css)
const HELLO = XMAS ? ["Merry Christmas!!\nCome on in, get warm", "happy"] : ["Come on in!!\nHave a look around", "happy"];
/** What he says when a thing is first come to, and once it has been tapped (lit: whether the hearth burns). */
const WORDS = {
  "the door": { come: () => ["Somebody's knockin'\nat this hour?", "doubt"], done: () => ["Well?!\nWho is it?", "surprised"] },
  "the fire": { come: (lit) => (lit ? ["Pull up a chair!!\nFire's already lit", "happy"] : null), done: (lit) => (lit ? ["That's better!!\nCome get warm", "happy"] : ["Who let the\nfire go out?!", "angry"]) },
  "the campfire": { come: () => ["Pull up a log\nand get warm", "happy"], done: () => ["Hey, that's hot!!\nHands off", "angry"] },
  "the guitar": { come: () => ["Tap the guitar\nand I'll play you one", "wink"], done: () => ["Good pick!!\nI like you already", "happy"] },
};
const MIND = ["Mind the tracks!!\nTrain's a-comin'", "surprised"];

const url = (f) => `url("${new URL(`./art/guide/${f}`, import.meta.url).href}")`;
const CSS = `
@font-face { font-family: "single-sleeve"; src: ${url("single-sleeve.woff")} format("woff"); }
.guide { position: fixed; left: 0; bottom: max(44px, calc(env(safe-area-inset-bottom) + 40px)); z-index: 1; transform-origin: 0 100%; pointer-events: none; visibility: hidden; }
.guide.up { visibility: visible; }
.guide-in { position: absolute; left: 0; bottom: 0; }
.guide-mask { position: relative; z-index: 1; overflow: hidden; }
.guide-say { box-sizing: content-box; height: 50px; padding: 8px 112px 62px 26px; margin: 0; background: ${url(XMAS ? "ribbon-white.webp" : "ribbon.webp")} right top / 517px 131px no-repeat; color: ${XMAS ? "#111" : "#1c130b"}; font: 29px/31px "single-sleeve", "Arial Narrow", sans-serif; letter-spacing: 1px; white-space: pre; }
.guide-who { position: absolute; left: 28px; top: -110px; width: 112px; height: 112px; border-radius: 50%; background: #000; }
.guide-face { position: absolute; ${XMAS ? "left: -25.4px; top: -47.1px; width: 157.5px; height: 172.8px" : "left: 3px; top: -46px; width: 140px; height: 170.6px"}; background: ${url(XMAS ? "santa.webp" : "cap.webp")} 0 0 / 400% 500% no-repeat; }
.finger { position: fixed; left: 0; top: 0; width: 0; height: 0; z-index: 1; pointer-events: none; opacity: 0; transition: opacity .35s; }
.finger.on { opacity: 1; }
.finger i { position: absolute; left: -24px; top: 34px; width: 48px; height: 76px; background: ${url("hand.webp")} 0 0 / 100% 100%; filter: drop-shadow(0 3px 4px #0008); animation: finger 1s ease-in-out infinite; }
.finger.poke i { animation: finger-poke .42s ease-in-out; }
@keyframes finger { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-26px); } }
@keyframes finger-poke { 45% { transform: translateY(-36px) scale(.92); } }
@media (prefers-reduced-motion: reduce) { .finger i { animation: none !important; } }
.guide-talks #hint { opacity: 0; }
.lap-full .guide, .lap-full .finger { display: none; }`;

/** camera, player; lit(): whether the hearth burns; play(): his guitar has been tapped. */
export function createGuide({ camera, player, lit = () => true, play = () => {} }) {
  document.head.append(Object.assign(document.createElement("style"), { textContent: CSS }));
  const box = document.createElement("div"), hand = document.createElement("div");
  box.className = "guide"; hand.className = "finger"; hand.ariaHidden = "true"; hand.innerHTML = "<i></i>";
  box.innerHTML = `<div class="guide-in"><div class="guide-mask"><p class="guide-say" role="status"></p></div><div class="guide-who"><div class="guide-face"></div></div></div>`;
  document.body.append(box, hand);
  const inner = box.firstChild, text = box.querySelector(".guide-say"), face = box.querySelector(".guide-face"), still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fit = () => { box.style.transform = `scale(${Math.min(1.1, innerWidth / 410, innerHeight / 420)})`; }; addEventListener("resize", fit); fit();

  // ---- the head and the ribbon, by the sixtieths of a second: 0 away, 20 the ribbon starts, 90 all out
  const ease = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t < 0.5 ? 2 ** (20 * t - 10) / 2 : (2 - 2 ** (10 - 20 * t)) / 2);
  let at = 0, to = 0, next = null, left = 0, talk = 0, frame = 0, beat = 0, blink = 20, ready = false;
  const put = () => { inner.style.transform = `translate3d(0,${360 * (1 - ease(at / 70))}px,0)`; text.style.transform = `translate3d(${-100 * ease(1 - (at - 20) / 70)}%,0,0)`; };
  const show = (k) => { if (k !== frame) face.style.backgroundPositionX = `${((frame = k) * 100) / 3}%`; };
  const say = (words) => { if (!words) return; next = words; to = at > 25 ? 25 : at; };
  const speak = () => {
    const [line, mood] = next; next = null; text.textContent = line; face.style.backgroundPositionY = `${MOODS.indexOf(mood) * 25}%`;
    to = 90; talk = 1.2 + line.length * 0.05; left = talk + 2.8; box.classList.add("up"); document.body.classList.add("guide-talks");
  };
  put();
  // (his pictures come once the walk has begun: nothing of the first load waits for them)
  let asking = false;
  const fetchAll = () => { asking = true; Promise.all([XMAS ? "santa.webp" : "cap.webp", XMAS ? "ribbon-white.webp" : "ribbon.webp", "hand.webp"].map((f) => { const i = new Image(); i.src = new URL(`./art/guide/${f}`, import.meta.url).href; return i.decode(); }).concat(document.fonts.load('22px "single-sleeve"'))).then(() => { ready = true; say(HELLO); }, () => {}); };

  let away = false;
  const tick = (dt, busy) => {
    if (next && at <= 25 && at === to && !busy) speak();
    if (at !== to) { at = still ? to : to > at ? Math.min(to, at + dt * 60) : Math.max(to, at - dt * 60); put(); if (at === 0 && !next) { box.classList.remove("up"); document.body.classList.remove("guide-talks"); } }
    if (at === 90 && (talk -= dt, (left -= dt) < 0 || busy)) to = 0;
    if (at > 0 && !still && (beat += dt) > 0.095) { beat = 0; if (--blink < -36) blink = 1; show(at > 60 && talk > 0 && to === 90 ? [1, 2, 0, 2, 1, 0][(Math.random() * 6) | 0] : blink >= 0 && blink < 2 ? 3 : 0); }
  };
  if (still) setInterval(() => { if (ready && !document.hidden) tick(0.1, away); }, 100); // (then the page draws only while somebody moves)

  // ---- the finger
  const v = new THREE.Vector3(), e = new THREE.Vector3(), said = new Set();
  let thing = null, dwell = 0, turn = 0, poke = 0, warned = -1e9, aim = null;
  const where = (p) => { v.set(...(typeof p === "function" ? p() : p)); e.copy(v).applyMatrix4(camera.matrixWorldInverse); if (e.z > -0.1) return null; v.project(camera); return Math.abs(v.x) > 0.96 || Math.abs(v.y) > 0.96 ? null : [(v.x * 0.5 + 0.5) * innerWidth, (0.5 - v.y * 0.5) * innerHeight]; };
  const done = (name) => { poke = 0.42; hand.classList.add("poke"); const w = WORDS[name]?.done(lit()); if (w && (name === "the fire" || !said.has(`${name}!`))) { said.add(`${name}!`); said.add(name); say(w); } };
  return {
    say,
    /** What answers here besides the house's own (main.js hint). */
    near: [[[5.72, 0.42, 20.45], 4.2, "the guitar"], [[4.0, 0.45, 20.0], 3.4, "the campfire"]],
    /** What the walker has before them now, or nothing. */
    point(p, name) { if (name !== thing?.name) { dwell = 0; aim = null; } thing = p ? { p, name } : null; },
    /** Something of the house's own has answered a tap. */
    done(name) { if (ready && WORDS[name]) done(name); },
    /** The guitar and the campfire, under a tap at (x, y), -1..1. */
    tap(x, y) {
      if (thing?.name !== "the guitar" && thing?.name !== "the campfire") return false;
      const s = where(thing.p); if (!s || Math.hypot(s[0] - (x * 0.5 + 0.5) * innerWidth, s[1] - (0.5 - y * 0.5) * innerHeight) > 80) return false;
      if (thing.name === "the guitar") play(); if (ready) done(thing.name); return true;
    },
    /** T: the place's clock. busy: his laptop has the page. */
    update(dt, T, busy) {
      if (!player.engaged) return;
      if (!asking) fetchAll();
      if (!ready) return;
      dt = Math.min(dt, 0.1);
      if (!still) tick(dt, busy); else away = busy;
      // a train on its way, and somebody by the rails
      const p = camera.position, off = noseAt(T) - p.x;
      if (off > 25 && off < 150 && Math.abs(p.z - TRAIN.z) < 6.5 && T - warned > 60) { warned = T; say(MIND); }
      const s = thing && !busy ? where(thing.p) : null;
      hand.classList.toggle("on", !!s);
      if (s) {
        if (!aim) { turn = s[0] > innerWidth / 2 ? -35 : 35; if (s[1] > innerHeight - 330) turn = s[0] > innerWidth - 110 ? 145 : -145; }
        aim = s; hand.style.transform = `translate(${s[0].toFixed(1)}px,${s[1].toFixed(1)}px) rotate(${turn}deg)`;
        if ((dwell += dt) > 0.6 && to === 0 && !next && !said.has(thing.name)) { said.add(thing.name); say(WORDS[thing.name]?.come(lit())); }
      }
      if (poke > 0 && (poke -= dt) <= 0) hand.classList.remove("poke");
    },
  };
}
