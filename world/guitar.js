// An acoustic guitar, made here from its own drawing: standing on its tail,
// the neck up +y, its face to +z, one metre tall. Returns [part, shape] pairs;
// whoever builds it gives each part its colour (a top, sides, a neck ...).
import * as THREE from "three";
import { box, cyl, rod, extrude, V3 } from "./kit.js";

const H = Math.PI / 2;
// half the body's width at heights up from the tail: lower bout, waist, upper bout
const SIDE = [[0, 0.006], [0.075, 0.012], [0.14, 0.045], [0.183, 0.1], [0.195, 0.165], [0.183, 0.225], [0.152, 0.28], [0.125, 0.325], [0.12, 0.36], [0.132, 0.405], [0.143, 0.44], [0.138, 0.475], [0.1, 0.5], [0.045, 0.508]];
const DEPTH = 0.1, BRIDGE = 0.155, HOLE = 0.335, NUT = 0.825;

function outline(k = 1) {
  const pts = [...SIDE.map(([x, y]) => [x, y]), ...SIDE.slice().reverse().map(([x, y]) => [-x, y])];
  const c = new THREE.CatmullRomCurve3(pts.map(([x, y]) => new THREE.Vector3(x, y, 0)), true, "centripetal");
  return c.getPoints(72).slice(0, 72).map((p) => [p.x * k, 0.255 + (p.y - 0.255) * k]);
}
const ring = (r, y, n = 28) => Array.from({ length: n }, (_, i) => [Math.cos((i / n) * 2 * Math.PI) * r, y + Math.sin((i / n) * 2 * Math.PI) * r]);

export function guitarParts() {
  const out = [], add = (name, ...g) => g.forEach((x) => out.push([name, x]));
  const zf = DEPTH / 2, hole = ring(0.05, HOLE);
  add("back", extrude(outline(0.992), DEPTH - 0.008).translate(0, 0, -0.004));
  add("top", extrude(outline(0.985), 0.005, [hole]).translate(0, 0, zf + 0.0005));
  // cream binding round both edges, and the rosette
  for (const z of [zf - 0.001, -zf + 0.002]) add("binding", extrude(outline(1.0), 0.005, [outline(0.974)]).translate(0, 0, z));
  add("dark", cyl(0.0505, 0.0505, 0.001, 0, 0, 0, 28).rotateX(H).translate(0, HOLE, zf - 0.0045));
  add("binding", extrude(ring(0.066, HOLE), 0.0012, [ring(0.062, HOLE)]).translate(0, 0, zf + 0.0036));
  add("dark", extrude(ring(0.061, HOLE), 0.0012, [ring(0.053, HOLE)]).translate(0, 0, zf + 0.0034));
  // the pick guard, a teardrop beside the hole
  add("guard", extrude([[0.058, 0.36], [0.07, 0.33], [0.066, 0.3], [0.05, 0.275], [0.07, 0.245], [0.105, 0.225], [0.125, 0.24], [0.122, 0.29], [0.1, 0.34], [0.076, 0.375]], 0.0015).translate(0, 0, zf + 0.0036));
  // bridge, saddle, pins
  add("board", box(0.155, 0.028, 0.008, 0, BRIDGE, zf + 0.006));
  add("binding", box(0.075, 0.003, 0.004, 0, BRIDGE + 0.006, zf + 0.011));
  // the neck: board and frets over a rounded back, then the head with its tuners
  const nl = NUT - 0.5, bl = NUT - 0.395;
  add("neck", new THREE.CylinderGeometry(0.022, 0.028, nl + 0.02, 14, 6).scale(1, 1, 0.75).translate(0, 0.5 + nl / 2 - 0.005, zf - 0.006));
  add("neck", box(0.05, 0.05, 0.06, 0, 0.505, zf - 0.03));
  add("board", extrude([[-0.028, 0.395], [0.028, 0.395], [0.0215, NUT], [-0.0215, NUT]], 0.007).translate(0, 0, zf + 0.0075));
  const scale = NUT - BRIDGE;
  for (let k = 1; k <= 18; k++) {
    const y = NUT - scale * (1 - Math.pow(2, -k / 12)), w = 0.043 + (0.013 * (NUT - y)) / bl;
    add("fret", box(w, 0.0018, 0.0016, 0, y, zf + 0.0115));
    if ([3, 5, 7, 9, 12, 15].includes(k)) add("binding", cyl(0.003, 0.003, 0.0006, 0, 0, 0, 10).rotateX(H).translate(0, y + 0.012, zf + 0.0109));
  }
  add("binding", box(0.044, 0.005, 0.006, 0, NUT, zf + 0.009));
  add("neck", extrude([[-0.022, NUT], [0.022, NUT], [0.036, NUT + 0.03], [0.034, 0.985], [0.012, 1.0], [-0.012, 1.0], [-0.034, 0.985], [-0.036, NUT + 0.03]], 0.014).translate(0, 0, zf - 0.003));
  for (const s of [-1, 1]) for (let k = 0; k < 3; k++) {
    const y = NUT + 0.045 + k * 0.045;
    add("fret", rod(V3(s * 0.03, y, zf - 0.006), V3(s * 0.052, y, zf - 0.006), 0.002, 6), cyl(0.0035, 0.0035, 0.018, 0, 0, 0, 8).rotateX(H).translate(s * 0.022, y, zf + 0.004));
    add("binding", box(0.012, 0.018, 0.006, s * 0.055, y, zf - 0.006));
  }
  for (let k = 0; k < 6; k++) {
    const u = (k - 2.5) / 2.5, s = u < 0 ? -1 : 1, j = k < 3 ? 2 - k : k - 3;
    add("string", rod(V3(u * 0.027, BRIDGE, zf + 0.0135), V3(u * 0.017, NUT, zf + 0.0125), 0.0007, 4), rod(V3(u * 0.017, NUT, zf + 0.0125), V3(s * 0.022, NUT + 0.045 + (2 - j) * 0.045, zf + 0.008), 0.0006, 4));
  }
  return out;
}
