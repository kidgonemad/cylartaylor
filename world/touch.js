// Cylar Taylor's cabin (kidgonemad/cylartaylor): what answers to a finger in
// and round the house besides the songs. The front door swings on its hinges,
// stops a walker when it is shut and waits for one who stands in its way; the
// three candles on the mantel and the lantern on the barrel are blown out and
// lit again. house.js, fire.js, yard.js and yardlight.js read TOUCH.
import * as THREE from "three";

/** uMove: the leaf's turn from where it stands open; uShut: 0 the doorway open
 *  as it stands, 1 shut; uOut: the candles (three on the mantel, the
 *  lantern): 0 burning, 1 out; uWick: how red the wick still is; uLean: how
 *  far a breath lays the flame over. (0 is always how the place begins.) */
export const TOUCH = { move: new THREE.Matrix4(), uShut: { value: 0 }, uOut: { value: [0, 0, 0, 0] }, uWick: { value: [0, 0, 0, 0] }, uLean: { value: [0, 0, 0, 0] }, uSmoke: { value: [9, 9, 9, 9] } };

// the leaf as bake/blend/hearth.py built it stands along z at x -0.72, its
// ledges to the passage; it is hung again so that it shuts: in the inner edge
// of the frame, its ledges to the room, its planks to the night
const PIN = [-0.606, -2.604], WIDE = 0.971, OPEN = 1.69, REACH = 1.206;
const LOW = 0.07, TOP = 2.268, SILL = 0.084, HEAD = 2.238;
const turn = new THREE.Matrix4(), m1 = new THREE.Matrix4(), v = new THREE.Vector3(), n = new THREE.Vector3();
/** The leaf turned a from shut, as a matrix on the shape as it stands open. */
const about = (a, out) => out.makeTranslation(PIN[0], 0, PIN[1]).multiply(m1.makeRotationY(a)).multiply(m1.makeTranslation(-PIN[0], 0, -PIN[1]));
// (its wood begins at z -2.5985, its iron at -2.612: what stands before is the frame's, and its pins)
const inLeaf = (iron) => (x, y, z) => x > -0.82 && x < -0.628 && y > 0.055 && y < 2.29 && z < (iron ? -2.6112 : -2.5975) && z > -3.88;
const onFrame = (x, y, z) => x > -0.775 && x < -0.635 && y > 0.36 && y < 1.95 && z > -2.618 && z < -2.584;

/** What of a shape's faces lies wholly where `test` says, taken out of it as a shape of its own. */
function take(geo, test) {
  const p = geo.attributes.position, I = geo.index.array, on = new Uint8Array(p.count), mine = [], rest = [];
  for (let i = 0; i < p.count; i++) on[i] = test(p.getX(i), p.getY(i), p.getZ(i)) ? 1 : 0;
  for (let t = 0; t < I.length; t += 3) (on[I[t]] && on[I[t + 1]] && on[I[t + 2]] ? mine : rest).push(I[t], I[t + 1], I[t + 2]);
  if (!mine.length) return null;
  const to = new Map(), g = new THREE.BufferGeometry(), index = mine.map((i) => { if (!to.has(i)) to.set(i, to.size); return to.get(i); });
  for (const [name, a] of Object.entries(geo.attributes)) {
    const out = new Float32Array(to.size * a.itemSize);
    for (const [i, k] of to) for (let c = 0; c < a.itemSize; c++) out[k * a.itemSize + c] = a.getComponent(i, c);
    g.setAttribute(name, new THREE.BufferAttribute(out, a.itemSize));
  }
  g.setIndex(index); geo.setIndex(rest);
  return g;
}
/** From where Blender stood the leaf to where it hangs, standing open. (It is mirrored: the faces are turned back.) */
function hang(g) {
  const p = g.attributes.position, q = g.attributes.normal, I = g.index.array; about(OPEN, turn);
  for (let i = 0; i < p.count; i++) {
    v.set(PIN[0] + (-2.598 - p.getZ(i)) * WIDE, SILL + ((p.getY(i) - LOW) / (TOP - LOW)) * (HEAD - SILL), PIN[1] + (-0.655 - p.getX(i))).applyMatrix4(turn); p.setXYZ(i, v.x, v.y, v.z);
    n.set(-q.getZ(i), q.getY(i), -q.getX(i)).transformDirection(turn); q.setXYZ(i, n.x, n.y, n.z);
  }
  for (let t = 0; t < I.length; t += 3) { const a = I[t]; I[t] = I[t + 1]; I[t + 1] = a; }
  g.computeBoundingBox(); g.computeBoundingSphere(); g.boundingSphere.radius += 2.6; // (it swings: never left out of a picture by where it stood)
  return g;
}
/** The door out of the hearth's file: { "door-leaf", "metal-door" } to stand in the room as shapes of their own. */
export function doorShapes(hearth, room) {
  const out = {};
  for (const [name, s] of Object.entries(hearth)) {
    const leaf = take(s.geo, inLeaf(/^metal/.test(name))); if (!leaf) continue;
    out[/^metal/.test(name) ? "metal-door" : "door-" + name] = { ...s, geo: hang(leaf) };
    // the pins stay on the frame, and move over to where the leaf hangs now
    const p = s.geo.attributes.position; if (/^metal/.test(name)) for (let i = 0; i < p.count; i++) if (onFrame(p.getX(i), p.getY(i), p.getZ(i))) p.setX(i, p.getX(i) + PIN[0] + 0.655);
  }
  // the strip it shuts against, brought in to where it shuts
  for (const s of Object.values(room)) { const p = s.geo.attributes.position; for (let i = 0; i < p.count; i++) { const x = Math.abs(p.getX(i)), y = p.getY(i), z = p.getZ(i); if (z < -2.3205 && z > -2.3595 && y > 0.06 && y < 2.2475 && (x > 0.5885 && x < 0.6095 || x < 0.6015 && y > 2.2265)) p.setZ(i, z - 0.154); } }
  return out;
}

/** The leaf as a thing one walks into: it is turned with the leaf (engine.js toSolid takes it as it is). */
export const LEAF_SOLID = { cx: 0, cz: 0, hx: REACH / 2, hz: 0.05, ry: 0, c: 1, s: 0, reach: REACH / 2 + 0.06 };
let angle = OPEN, speed = 0, want = OPEN, said = false, waiting = 0;
function stand() {
  const c = Math.cos(angle), s = Math.sin(angle), k = REACH / 2, b = LEAF_SOLID;
  b.cx = PIN[0] + k * c + 0.045 * s; b.cz = PIN[1] - k * s + 0.045 * c; b.ry = angle; b.c = c; b.s = s;
  about(angle, TOUCH.move).multiply(about(OPEN, turn).invert());
  const u = Math.max(0, Math.min(1, 1 - angle / 0.95)); TOUCH.uShut.value = u * u * (3 - 2 * u);
}
// (lookdev: ?touch=shut, ajar or out, several with commas: how the place begins)
const BEGIN = (new URLSearchParams(globalThis.location?.search).get("touch") ?? "").split(",");
if (BEGIN.includes("shut")) angle = want = 0; else if (BEGIN.includes("ajar")) angle = want = 0.7;
if (BEGIN.includes("out")) for (let i = 0; i < 4; i++) { TOUCH.uOut.value[i] = 1; if (BEGIN.includes("red")) { TOUCH.uWick.value[i] = 0.8; TOUCH.uSmoke.value[i] = 1.4; } }
stand();

// where a finger finds them: [x, y, z, how near one must stand]
const FLAMES = [[-0.75, 1.80, -8.43], [-0.62, 1.73, -8.43], [0.66, 1.77, -8.43], [3.945, 1.03, -1.724]];
const LEAFBOX = new THREE.Box3(new THREE.Vector3(0, 0.08, -0.03), new THREE.Vector3(REACH, 2.24, 0.12));

/** shot(name): a sound once. moved(): the door has come to rest (its shadows are looked at again).
 *  at: [x, y, z] of the four flames. */
export function createTouch({ at = FLAMES, shot = () => {}, moved = () => {}, person = null }) {
  const ray = new THREE.Ray(), o = new THREE.Vector3(), d = new THREE.Vector3(), q = new THREE.Vector3(), inv = new THREE.Matrix4(), hinge = new THREE.Matrix4();
  const out = [0, 0, 0, 0], T = TOUCH;
  /** Whether somebody stands where the leaf would go next. */
  const inTheWay = (a) => {
    const p = person?.(); if (!p) return false;
    const x = p.x - PIN[0], z = p.z - PIN[1], c = Math.cos(a), s = Math.sin(a), along = x * c - z * s, off = x * s + z * c - 0.045;
    return along > -0.2 && along < REACH + 0.36 && Math.abs(off) < 0.46 && (want < angle ? off < 0 || Math.abs(off) < 0.2 : off > 0 || Math.abs(off) < 0.2);
  };
  return {
    /** What lies near enough and before the eye, in a word (main.js hint). */
    near: [[() => [PIN[0] + 0.6 * Math.cos(angle), 1.15, PIN[1] - 0.6 * Math.sin(angle)], 2.3, "the door"], [() => at[0], 2.2, "the candles"], [() => at[2], 2.2, "the candle"], [() => at[3], 2.4, "the lantern"]],
    get shut() { return T.uShut.value; },
    get angle() { return angle; },
    out,
    door(open = want < 0.8) { const to = open ? OPEN : 0; if (to === want) return; want = to; said = false; waiting = 0; shot(open ? "latch" : "hinge"); if (open) shot("hinge"); },
    candle(i) { out[i] = out[i] ? 0 : 1; shot(out[i] ? "puff" : "match"); if (out[i]) T.uSmoke.value[i] = 0; },
    /** What is under a tap at (x, y), -1..1 across the picture. True: something answered. */
    tap(camera, x, y, before = Infinity) {
      camera.getWorldPosition(o); d.set(x, y, 0.5).unproject(camera).sub(o).normalize(); ray.set(o, d);
      let best = before, hit = null;
      at.forEach(([a, b, c], i) => { q.set(a, b, c); const far = q.distanceTo(o); if (far > 3.6 || (i < 3) !== (o.z < -2.3)) return; const t = q.sub(o).dot(d); if (t < 0 || t > best) return; if (ray.distanceToPoint(q.set(a, b - 0.02, c)) < 0.05 + 0.022 * far) { best = t; hit = () => this.candle(i); } });
      inv.copy(hinge.makeTranslation(PIN[0], 0, PIN[1]).multiply(m1.makeRotationY(angle))).invert();
      ray.applyMatrix4(inv); const on = ray.intersectBox(LEAFBOX, q);
      if (on) { const t = q.distanceTo(ray.origin); if (t < best && t < 3.4 && !(o.z > -2.3 && Math.abs(o.x) > 2.2)) hit = () => this.door(); }
      // (the open doorway itself, from outside, near by: a finger for a leaf that stands out of sight behind the wall)
      hit?.(); return !!hit;
    },
    update(dt) {
      dt = Math.min(dt, 0.05);
      if (angle !== want || speed) {
        const push = Math.sign(want - angle), left = Math.abs(want - angle), was = angle;
        if (inTheWay(angle + push * 0.05)) { speed = 0; waiting += dt; if (waiting > 6) want = angle < 0.8 ? 0 : OPEN; }
        else {
          // a push that dies away, and what is left of it into the frame or its rest
          const to = Math.min(2.1, 0.35 + 2.6 * Math.sqrt(left)) * (left > 1.2 ? 0.35 + 0.65 * Math.min(1, (OPEN - left) * 5 + 0.3) : 1);
          speed += (push * to - speed) * Math.min(1, dt * 5); angle += speed * dt;
          if ((want - angle) * push <= 0) {
            angle = want; if (!said) { said = true; shot(want ? "thud" : "shut"); }
            speed = Math.abs(speed) > 0.5 ? -speed * 0.16 : 0; if (speed) angle += speed * 0.016;
          }
        }
        stand(); if (angle === want && !speed) moved(); else if (was === angle && !speed && want === angle) moved();
      }
      for (let i = 0; i < 4; i++) {
        const u = T.uOut.value, to = out[i], k = to ? 9 : 3.2; T.uLean.value[i] += ((to && u[i] < 0.9 ? 1 : 0) - T.uLean.value[i]) * Math.min(1, dt * 14);
        u[i] += (to - u[i]) * Math.min(1, dt * k); if (Math.abs(u[i] - to) < 0.004) u[i] = to;
        T.uWick.value[i] = to ? Math.max(T.uWick.value[i] - dt / 2.4, 0) : 1; if (T.uSmoke.value[i] < 9) T.uSmoke.value[i] += dt;
      }
    },
  };
}
