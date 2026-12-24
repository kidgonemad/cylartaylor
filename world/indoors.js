// Cylar Taylor's cabin (kidgonemad/cylartaylor): the things of the room that
// were built in Blender (bake/blend/*.py), standing where they were built, in
// the room's own metres. Lit like everything else in there (house.js, SFRAG:
// every lamp and the fire at every pixel, the baked bounce, the room's mirror
// image), each wearing its one baked sheet: colour, roughness in the fourth
// channel, -n the relief. A shape whose name begins with "metal" is bare metal.
import * as THREE from "three";
import { built } from "./built.js";
import { FINE, photo } from "./tex.js";
import { playerShape } from "./deck.js";
import { doorShapes } from "./touch.js";

/** Files that stand in the room: models/<file>.glb. */
export const ROOM = ["hearth", "kitchen", "desk", "room", "furniture", "cloth", "mantel", "player", "laptop", "monitors", "lived"];

/** Stuff with threads to be seen close up: how wide its sheet is in metres, which weave lies over it (house.js, fvYarn) and how often in a metre. */
export const WEAVE = { "cloth-curtain": [3.456, 1, 4.5], "cloth-rug": [2.771, 0, 2.4], "cloth-soft": [2.093, 1, 4.5] };

/** The part of a shape that stands within r of a spot, once more somewhere else, turned. */
function another(geo, [x, y, z], r, to, turn) {
  const p = geo.attributes.position, I = geo.index.array, keep = [], c = Math.cos(turn), s = Math.sin(turn), near = (i) => Math.hypot(p.getX(i) - x, p.getZ(i) - z) < r && p.getY(i) > y - 0.004 && p.getY(i) < y + 0.14;
  for (let k = 0; k < I.length; k += 3) if (near(I[k]) && near(I[k + 1]) && near(I[k + 2])) keep.push(I[k], I[k + 1], I[k + 2]);
  const id = new Map(), index = keep.map((i) => id.get(i) ?? (id.set(i, id.size), id.size - 1)), out = new THREE.BufferGeometry(); out.setIndex(index);
  for (const [name, a] of Object.entries(geo.attributes)) { const n = a.itemSize, v = new Float32Array(id.size * n); for (const [i, j] of id) for (let q = 0; q < n; q++) v[j * n + q] = a.getComponent(i, q);
    if (name === "position" || name === "normal" || name === "tangent") for (let j = 0; j < v.length; j += n) { const o = name === "position", a0 = v[j] - (o ? x : 0), b = v[j + 2] - (o ? z : 0); v[j] = a0 * c + b * s + (o ? to[0] : 0); v[j + 2] = b * c - a0 * s + (o ? to[2] : 0); if (o) v[j + 1] += to[1] - y; }
    out.setAttribute(name, new THREE.BufferAttribute(v, n)); }
  return out;
}

/** What lies in a box (x0, x1, y0, y1, z0, z1) put down somewhere else, turned: from its old spot to the new one. */
function shift(geo, [x0, x1, y0, y1, z0, z1], [ax, ay, az], [bx, by, bz], turn) {
  const p = geo.attributes.position, n = geo.attributes.normal, c = Math.cos(turn), s = Math.sin(turn);
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); if (x < x0 || x > x1 || y < y0 || y > y1 || z < z0 || z > z1) continue;
    const u = x - ax, w = z - az, nx = n.getX(i), nz = n.getZ(i); p.setXYZ(i, bx + u * c + w * s, y + by - ay, bz + w * c - u * s); n.setXYZ(i, nx * c + nz * s, n.getY(i), nz * c - nx * s); }
}

/** The map in its frame on the left wall: old paper, never quite flat behind its folds (bake/map.py). */
function chart() {
  const g = new THREE.PlaneGeometry(1.5, 0.98, 24, 16), p = g.attributes.position, u = g.attributes.uv;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i); p.setZ(i, 0.005 + 0.0016 * Math.sin(x * 5.2 + y * 3.1) * Math.sin(y * 6.3 - x * 2 + 1) + 0.0014 * Math.cos((x / 0.375) * Math.PI)); u.setY(i, 1 - u.getY(i)); }
  g.computeVertexNormals(); g.rotateY(Math.PI / 2).translate(-4.0, 1.72, -7.05); return g;
}

/** -> [{ name, geo, sheet, metal, map, nor }] */
export async function indoors() {
  const tag = FINE ? "" : "1", o = { wrap: false, anisotropy: FINE ? 16 : 8 }, sheets = {};
  const sheet = (s) => (sheets[s] ??= Promise.all([photo("built/" + s + tag, o), photo("built/" + s + "-n" + tag, o)]));
  const files = await Promise.all(ROOM.map((f) => built(f).catch((e) => (console.error("indoors", f, e?.message ?? e), {}))));
  // (the stack stops under the back slope of the ceiling: standing up square, it came out through the roof)
  for (const { geo } of Object.values(files[ROOM.indexOf("hearth")] ?? {})) { const p = geo.attributes.position; for (let i = 0; i < p.count; i++) if (p.getZ(i) < -8.4 && p.getY(i) > 3) p.setY(i, Math.min(p.getY(i), 3.36 + 0.833 * (p.getZ(i) + 9.4))); }
  // (the binoculars: from the desk, where a monitor stands now, up on the window's board)
  for (const { geo } of Object.values(files[ROOM.indexOf("furniture")] ?? {})) shift(geo, [-3.74, -3.38, 0.78, 0.93, -4.0, -3.64], [-3.56, 0.786, -3.82], [-3.955, 1.0078, -3.77], 0.6);
  // (the shell's strips run on for as long as a board does, a quarter of which is what the file holds)
  for (const { geo, sheet: s } of Object.values(files[ROOM.indexOf("room")] ?? {})) { const u = geo.attributes.uv; for (let i = 0; i < u.count; i++) u.setX(i, u.getX(i) * 4); for (const m of await sheet(s)) m.wrapS = THREE.RepeatWrapping; }
  // (a fifth cup, one of the potter's four from the window, left on the mantel)
  { const k = files[ROOM.indexOf("kitchen")] ?? {}, w = Object.entries(k).find(([n]) => /^(kitchen)?ware/.test(n))?.[1]; if (w) files.push({ "mantel-cup": { ...w, geo: another(w.geo, [3.77, 0.9258, -2.835], 0.075, [0.86, 1.567, -8.42], 3.75) } }); }
  { const i = ROOM.indexOf("player"), { cover } = files[i] ?? {}; if (cover) { files[i] = playerShape(files[i]); files.push({ "player-cover": { geo: cover.geo, sheet: "player" } }); } } // (its moving parts in one shape, its smoked cover apart)
  { const h = files[ROOM.indexOf("hearth")]; if (h) files.push(doorShapes(h, h)); } // (the front door, to swing)
  files.push({ "map-paper": { geo: chart(), sheet: "map" } });
  // (the frames round the covers and the map: bake/blend/mantel.py now; what the desk's file still holds of them is left out)
  for (const { geo } of Object.values(files[ROOM.indexOf("desk")] ?? {})) { const p = geo.attributes.position, I = geo.index.array, on = (i) => { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); return (y > 1.44 && y < 2.06 && ((x < -1.66 && x > -3.64 && z < -8.955) || (x > 3.945 && z > -7.48 && z < -6.22))) || (x < -3.965 && y > 1.16 && y < 2.28 && z > -7.87 && z < -6.23); }; const keep = []; for (let k = 0; k < I.length; k += 3) if (!(on(I[k]) && on(I[k + 1]) && on(I[k + 2]))) keep.push(I[k], I[k + 1], I[k + 2]); if (keep.length < I.length) geo.setIndex(keep); }
  return Promise.all(files.flatMap((shapes) => Object.entries(shapes)).map(async ([name, { geo, sheet: s }]) => { if (/^glass/.test(name)) return { name, geo, glass: true }; const [map, nor] = await sheet(s); return { name, geo, sheet: s, metal: /^metal/.test(name), swung: /^(door-|metal-door)/.test(name), map, nor }; }));
}
