// Cylar Taylor's cabin (kidgonemad/cylartaylor): the things of the room that
// were built in Blender (bake/blend/*.py), standing where they were built, in
// the room's own metres. Lit like everything else in there (house.js, SFRAG:
// every lamp and the fire at every pixel, the baked bounce, the room's mirror
// image), each wearing its one baked sheet: colour, roughness in the fourth
// channel, -n the relief. A shape whose name begins with "metal" is bare metal.
import * as THREE from "three";
import { built } from "./built.js";
import { FINE, photo } from "./tex.js";

/** Files that stand in the room: models/<file>.glb. */
export const ROOM = ["hearth", "kitchen", "desk", "room", "furniture", "cloth"];

/** Stuff with threads to be seen close up: how wide its sheet is in metres, which weave lies over it (house.js, fvYarn) and how often in a metre. */
export const WEAVE = { "cloth-curtain": [3.62, 1, 4.5], "cloth-rug": [2.84, 0, 2.4], "cloth-soft": [2.4, 1, 4.5] };

/** -> [{ name, geo, sheet, metal, map, nor }] */
export async function indoors() {
  const tag = FINE ? "" : "1", o = { wrap: false, anisotropy: FINE ? 16 : 8 }, sheets = {};
  const sheet = (s) => (sheets[s] ??= Promise.all([photo("built/" + s + tag, o), photo("built/" + s + "-n" + tag, o)]));
  const files = await Promise.all(ROOM.map((f) => built(f).catch((e) => (console.error("indoors", f, e?.message ?? e), {}))));
  // (the stack stops under the back slope of the ceiling: standing up square, it came out through the roof)
  for (const { geo } of Object.values(files[ROOM.indexOf("hearth")] ?? {})) { const p = geo.attributes.position; for (let i = 0; i < p.count; i++) if (p.getZ(i) < -8.4 && p.getY(i) > 3) p.setY(i, Math.min(p.getY(i), 3.36 + 0.833 * (p.getZ(i) + 9.4))); }
  // (the shell's strips run on for as long as a board does, a quarter of which is what the file holds)
  for (const { geo, sheet: s } of Object.values(files[ROOM.indexOf("room")] ?? {})) { const u = geo.attributes.uv; for (let i = 0; i < u.count; i++) u.setX(i, u.getX(i) * 4); for (const m of await sheet(s)) m.wrapS = THREE.RepeatWrapping; }
  return Promise.all(files.flatMap((shapes) => Object.entries(shapes)).map(async ([name, { geo, sheet: s }]) => { const [map, nor] = await sheet(s); return { name, geo, sheet: s, metal: /^metal/.test(name), map, nor }; }));
}
