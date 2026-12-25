// Powered by https://skillbay.dev
// SPDX-License-Identifier: AGPL-3.0-only
// Quality tiers. "high" is the full look; "low" keeps the look but trims the
// costs (fewer rain streaks, one shadow, no multisampling, a smaller mirror)
// for phones and for browsers that draw WebGL on the CPU.
import { captureMode } from "./_shared/stage.js";

function asked() {
  const q = new URLSearchParams(location.search).get("quality");
  return q === "low" || q === "high" ? q : null;
}

// ---- the three tiers ----
// high: computers. Every picture at its full size, the finest shadows.
// mid:  newer phones, tablets and lighter laptops. Smaller pictures, one shadow.
// low:  older or smaller phones (an iPhone 12 Pro among them). Pictures half
//       of mid's size, fewer pixels, thinner litter on the ground.
// Worked out from the device (graphics chip, cores, memory, screen: what the browser tells); one that loses the graphics goes a tier down,
// by itself, for a week. ?tier=low, mid or high tries one.
const TIERS = ["low", "mid", "high"], KEPT = "cabin-tier", TRY = "cabin-try", NOTE = "cabin-note", WEEK = 6048e5;
const hand = !!globalThis.matchMedia?.("(pointer: coarse)").matches;
const store = (f) => { try { return f(localStorage); } catch { return null; } };
/** What went wrong last, for ?info=1. */
export const note = (what) => store((s) => s.setItem(NOTE, `${new Date().toISOString().slice(5, 19)} ${TIER}: ${String(what).slice(0, 200)}`));
// (an old phone that has lost the graphics once is given fewer pixels still, for a week)
const LEAN = "cabin-lean";
export const leaner = () => store((s) => s.setItem(LEAN, String(Date.now())));
// (when the graphics are taken it is kept apart as well: what follows it, page after page, must not write over it)
const CRASH = "cabin-crash";
export const crashed = (what) => { note(`the graphics were taken back ${what}`); store((s) => s.setItem(CRASH, `${new Date().toISOString().slice(5, 16)} ${TIER}: ${what}`)); };
export const lastCrash = () => store((s) => s.getItem(CRASH)) ?? "";
export const lastNote = () => store((s) => s.getItem(NOTE)) ?? "none";

/** The graphics chip by name, asked of a canvas of its own that is given back
 *  at once ("" when it will not say). Never on an iPhone or iPad: they all
 *  answer "Apple GPU", and an old one has no graphics to spare for asking. */
let chip = "";
function askChip() {
  try {
    const g = document.createElement("canvas").getContext("webgl2", { powerPreference: "high-performance" });
    if (!g || g.isContextLost()) return "";
    const d = g.getExtension("WEBGL_debug_renderer_info"), name = String(g.getParameter(d ? d.UNMASKED_RENDERER_WEBGL : g.RENDERER) ?? "");
    g.getExtension("WEBGL_lose_context")?.loseContext();
    return name;
  } catch { return ""; }
}
// older chips built into a laptop's processor, small old cards, and drawing with no chip at all
const WEAK = /intel.*\bu?hd graphics|intel.*iris(\(r\)|\(tm\))?( plus| pro)? graphics( \d|,|\)|$)|\bgma\b|geforce (gt |mx|[4-9]\d0m)|radeon(\(tm\))? (hd|r[2-5]) |swiftshader|llvmpipe|softpipe|basic render/i;
const PHONE_GOOD = /adreno.* (7[3-9]\d|8\d\d)|mali-g7[1-9]\d|immortalis|xclipse/i, PHONE_WEAK = /adreno.* ([3-5]\d\d|6[01]\d)|mali-(t|4|g3|g5)|powervr/i;
/** What the tier was worked out from, for ?info=1. */
export const device = () => `${chip || "chip not told"}, ${navigator.hardwareConcurrency ?? "?"} cores, ${navigator.deviceMemory ? navigator.deviceMemory + " GB or more" : "memory not told"}`;

function byDevice() {
  const nav = globalThis.navigator ?? {}, short = Math.min(screen.width, screen.height), cores = nav.hardwareConcurrency || 4, memory = nav.deviceMemory; // (memory: Chromium only, 8 at most)
  if (!/iPhone|iPod|iPad/.test(nav.userAgent ?? "") && !(hand && /Macintosh/.test(nav.userAgent ?? ""))) chip = askChip();
  if (!hand) return WEAK.test(chip) || cores <= 2 || (memory && memory <= 4) ? "mid" : "high";
  if (short >= 700) return memory && memory <= 3 ? "low" : "mid"; // (a tablet)
  // (an iPhone does not say which it is, only how large: these widths came with the 14 Pro and after)
  if (/iPhone|iPod/.test(nav.userAgent ?? "")) return [393, 402, 420, 430, 440].includes(short) ? "mid" : "low";
  if (PHONE_WEAK.test(chip) || (memory && memory <= 3)) return "low";
  if (PHONE_GOOD.test(chip)) return "mid";
  return (memory && memory <= 4) || cores <= 4 ? "low" : "mid";
}
let why = "device";
export const TIER = (() => {
  const q = new URLSearchParams(location.search), t = q.get("tier");
  if (TIERS.includes(t)) return (why = "asked"), t;
  if (q.get("lite") === "1") return (why = "asked"), "low";
  if (asked()) return (why = "asked"), asked() === "low" ? "mid" : "high";
  if (captureMode) return hand ? "mid" : "high";
  const own = TIERS.indexOf(byDevice()), [kept, at] = (store((s) => s.getItem(KEPT)) ?? "").split(" ");
  let k = TIERS.includes(kept) && Date.now() - at < WEEK ? Math.min(own, TIERS.indexOf(kept)) : own;
  // (last time never got there, and nobody left: the phone put the page down)
  if (hand && store((s) => s.getItem(TRY))) { store((s) => s.removeItem(TRY)); if (k > 0) { k--; store((s) => s.setItem(KEPT, `${TIERS[k]} ${Date.now()}`)); } }
  if (k < own) why = "stepped down";
  return TIERS[k];
})();
export const tierWhy = why, LITE = TIER === "low", SMALL = TIER !== "high";
/** Only the house, nothing out of doors (home.js): an old phone, or one that
 *  could not hold more. Never a computer. ?home=1 or 0 overrides. */
export const HOME = (() => { const h = new URLSearchParams(location.search).get("home"); return h !== null ? h !== "0" : LITE && hand && !captureMode; })();
/** A tier down from here, and the page again. False when there is none. */
export function stepDown() {
  const k = TIERS.indexOf(TIER) - 1;
  if (captureMode || k < 0 || !store((s) => (s.setItem(KEPT, `${TIERS[k]} ${Date.now()}`), true))) return false;
  const u = new URL(location.href);
  for (const p of ["tier", "lite", "quality"]) u.searchParams.delete(p);
  settled();
  if (u.href === location.href) location.reload(); else location.replace(u);
  return true;
}
/** From here until settled() a page that vanishes has been put down by the phone. */
export const trying = () => {
  if (!hand || captureMode) return;
  store((s) => s.setItem(TRY, "1"));
  addEventListener("pagehide", settled);
  addEventListener("visibilitychange", () => document.hidden && settled());
};
export const settled = () => store((s) => s.removeItem(TRY));



/** The graphics card as the browser names it ("" when it will not say). */
export function rendererName(gl) {
  try {
    let name = String(gl.getParameter(gl.RENDERER) ?? "");
    if (/^webkit webgl$/i.test(name)) {
      const debug = gl.getExtension("WEBGL_debug_renderer_info");
      if (debug) name = String(gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) ?? "");
    }
    return name;
  } catch {
    return "";
  }
}

/** Whether the browser draws WebGL on the CPU (SwiftShader, llvmpipe and the like). */
export function drawsOnCpu(gl) {
  return /swiftshader|llvmpipe|softpipe|software|basic render/i.test(rendererName(gl));
}

/**
 * Whether to trim the page for a browser that draws on the CPU. Not in a
 * capture, nor when a tier was asked for: those are drawn in full wherever
 * they run.
 */
export function drawsInSoftware(gl) {
  if (captureMode || asked()) return false;
  return drawsOnCpu(gl);
}

/**
 * Whether this browser runs a shader faster the second time it is built.
 * Chromium on a Mac draws through ANGLE on Metal, and there a program linked
 * from source runs several times slower than the same program handed back
 * from the browser's program cache (measured on an Apple-silicon laptop: the fog pass
 * 5 ms against 1.2 ms, the whole frame 24 ms against 16). main.js builds
 * every program twice on such a browser, so a first visit is as fast as a
 * second. ?relink=0 or 1 overrides, for measuring.
 */
export function linksFasterTwice(gl) {
  const q = new URLSearchParams(location.search).get("relink");
  if (q !== null) return q !== "0";
  return /ANGLE.*Metal/i.test(rendererName(gl));
}

export function detectQuality(gl) {
  if (asked()) return asked();
  if (drawsInSoftware(gl)) return "low";
  return SMALL && !(captureMode && !hand) ? "low" : "high";
}

/** Render scale per tier: the share of device pixels the scene is drawn at. */
export function renderScale(quality, software) {
  if (software) return 0.45;
  return quality === "low" ? 0.7 : 1; // (a phone has its own sum: PHONE_SCENE)
}

/** On a phone the scene is this many pixels at its first full size (main.js
 *  steps up and down from there), and the picture built from it is finer, up
 *  to every pixel the screen has: at three screen pixels to a point a phone
 *  shows a small picture as a blur. */
export const PHONE_SCENE = LITE ? (Date.now() - (store((s) => s.getItem(LEAN)) || 0) < WEEK ? 0.36e6 : 0.6e6) : Math.min(screen.width, screen.height) >= 700 ? 1.5e6 : 1.0e6; // (a tablet or a laptop has more screen to fill)

/** The most pixels a frame is drawn at, whatever the window and screen. */
export function pixelBudget(quality) {
  return quality === "low" ? 1.1e6 : 2.1e6;
}
