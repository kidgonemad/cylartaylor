// Cylar Taylor's cabin (kidgonemad/cylartaylor): the things of the room that
// were built in Blender (bake/blend/*.py), standing where they were built, in
// the room's own metres. Lit like everything else in there (house.js, SFRAG:
// every lamp and the fire at every pixel, the baked bounce, the room's mirror
// image), each wearing its one baked sheet: colour, roughness in the fourth
// channel, -n the relief. A shape whose name begins with "metal" is bare metal.
import { built } from "./built.js";
import { FINE, photo } from "./tex.js";

/** Files that stand in the room: models/<file>.glb. */
export const ROOM = ["desk", "kitchen"];

/** -> [{ name, geo, sheet, metal, map, nor }] */
export async function indoors() {
  const tag = FINE ? "" : "1", o = { wrap: false, anisotropy: FINE ? 16 : 8 }, sheets = {};
  const sheet = (s) => (sheets[s] ??= Promise.all([photo("built/" + s + tag, o), photo("built/" + s + "-n" + tag, o)]));
  const files = await Promise.all(ROOM.map((f) => built(f).catch((e) => (console.error("indoors", f, e?.message ?? e), {}))));
  return Promise.all(files.flatMap((shapes) => Object.entries(shapes)).map(async ([name, { geo, sheet: s }]) => { const [map, nor] = await sheet(s); return { name, geo, sheet: s, metal: /^metal/.test(name), map, nor }; }));
}
