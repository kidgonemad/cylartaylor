// The yard: his old pickup, the two-track road it came in on, a pole fence,
// and the spruces near the walk as whole trees rather than cards.
import * as THREE from "three";
import { box, rbox, cyl, rod, extrude, at, solidLocal, runSolid, V3 } from "./kit.js";

const H = Math.PI / 2;
export const TRUCK = { x: 8.3, z: 0.9, ry: -0.42 };
export const ROAD = [[7.4, 0.5], [12, -1.4], [16.5, -0.6], [22, 3.4], [31, 6.2], [52, 7]];

const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };

/** A square-bodied pickup of the seventies: nose to +x, wheels on the ground. */
export function buildTruck(P) {
  P.group(TRUCK.x, TRUCK.z, TRUCK.ry, (p) => {
    const W = 1.84;
    // the lower body, nose to tail, with the wheel arches cut out of its side
    const arch = (cx, r) => Array.from({ length: 11 }, (_, i) => { const a = Math.PI - (i / 10) * Math.PI; return [cx + Math.cos(a) * r, 0.5 + Math.sin(a) * r * 0.94]; });
    p.add("truck", extrude([[-2.6, 0.5], ...arch(-1.55, 0.46), ...arch(1.6, 0.46), [2.42, 0.5], [2.46, 0.98], [2.36, 1.06], [0.98, 1.12], [-0.72, 1.1], [-2.62, 1.06]], W));
    p.add("truckband", box(5.0, 0.13, W + 0.012, -0.08, 0.86, 0)); // the cream band down its side
    p.add("truck", rbox(1.42, 0.12, W - 0.1, 0.05, 1.68, 1.1, 0, 0, 0, -0.03, 2));
    // the cab: posts, roof, and the glass set back in them
    const cab = [[-0.74, 1.08], [1.0, 1.08], [0.44, 1.74], [-0.6, 1.76]];
    p.add("truckglass", extrude([[-0.7, 1.08], [0.95, 1.08], [0.43, 1.7], [-0.57, 1.72]], W - 0.24));
    for (const s of [-1, 1]) {
      const z = s * (W / 2 - 0.09);
      for (const [a, b, t] of [[cab[1], cab[2], 0.032], [cab[0], cab[3], 0.045], [[0.2, 1.08], [0.2, 1.72], 0.022]]) p.add("truck", rod(V3(a[0], a[1], z), V3(b[0], b[1], z), t, 8));
      p.add("chrome", box(0.13, 0.025, 0.02, -0.42, 0.99, s * (W / 2 + 0.012)), rod(V3(0.72, 1.18, z), V3(0.78, 1.32, z + s * 0.2), 0.009, 6), box(0.03, 0.2, 0.13, 0.78, 1.38, z + s * 0.24));
      p.add("dark", box(0.006, 0.55, 0.008, 0.72, 0.82, s * (W / 2 + 0.003)), box(0.006, 0.55, 0.008, -0.66, 0.82, s * (W / 2 + 0.003)));
    }
    p.add("truck", rbox(1.16, 0.09, W - 0.12, 0.04, -0.08, 1.77, 0, 0, 0, 0.01, 2));
    // the bed: sides, tailgate, floor
    for (const s of [-1, 1]) p.add("truck", box(1.86, 0.36, 0.07, -1.68, 1.22, s * (W / 2 - 0.04)));
    p.add("truck", box(0.06, 0.36, W, -2.59, 1.22, 0), box(0.06, 0.36, W, -0.8, 1.22, 0));
    p.add("dark", box(1.8, 0.02, W - 0.14, -1.7, 1.075, 0));
    // the face: a dark grille with bright bars, round lamps, the bumpers
    p.add("dark", box(0.03, 0.27, 1.56, 2.46, 0.82, 0));
    for (let k = 0; k < 4; k++) p.add("chrome", box(0.02, 0.012, 1.1, 2.485, 0.73 + k * 0.06, 0));
    for (const s of [-1, 1]) {
      p.add("chrome", cyl(0.115, 0.115, 0.05, 0, 0, 0, 20).rotateZ(-H).translate(2.45, 0.82, s * 0.68));
      p.add("trucklamp", cyl(0.095, 0.09, 0.02, 0, 0, 0, 20).rotateZ(-H).translate(2.5, 0.82, s * 0.68));
      p.add("trucktail", box(0.02, 0.2, 0.1, -2.63, 0.86, s * 0.82));
    }
    p.add("chrome", rbox(0.12, 0.16, 1.9, 0.04, 2.56, 0.54, 0, 0, 0, 0, 2), rbox(0.1, 0.15, 1.86, 0.04, -2.7, 0.56, 0, 0, 0, 0, 2));
    for (const x of [-1.55, 1.6]) for (const s of [-1, 1]) {
      const z = s * (W / 2 - 0.13);
      p.add("tyre", cyl(0.37, 0.37, 0.23, 0, 0, 0, 26).rotateX(H).translate(x, 0.36, z - 0.115));
      p.add("chrome", cyl(0.19, 0.17, 0.02, 0, 0, 0, 18).rotateX(s * H).translate(x, 0.36, z + s * 0.115));
      p.add("dark", cyl(0.06, 0.06, 0.03, 0, 0, 0, 10).rotateX(s * H).translate(x, 0.36, z + s * 0.12));
    }
    p.add("dark", box(4.6, 0.2, 1.3, 0, 0.5, 0));
    // a load of firewood in the bed
    for (let k = 0; k < 16; k++) p.add("split" + (k % 4), rod(V3(-2.4 + (k % 8) * 0.19, 1.15 + Math.floor(k / 8) * 0.13, -0.5 + hash(k) * 0.15), V3(-2.38 + (k % 8) * 0.19, 1.15 + Math.floor(k / 8) * 0.13, 0.32 + hash(k + 9) * 0.2), 0.07, 6));
  });
  return [solidLocal(TRUCK.x, TRUCK.z, TRUCK.ry, -2.75, 2.65, -0.98, 0.98)];
}

/** A pole fence along the meadow's railway side, open where the path goes through. */
export function buildFence(P) {
  const out = [], z = 7.7;
  for (const [a, b] of [[-19, -1.1], [2.9, 20]]) {
    const n = Math.round((b - a) / 2.5), at_ = (i) => [a + ((b - a) * i) / n, z + Math.sin(i * 2.1 + a) * 0.12];
    for (let i = 0; i <= n; i++) {
      const [x, zz] = at_(i), top = 1.12 + hash(i + a) * 0.12;
      P.add("logs" + (i % 4), rod(V3(x, -0.1, zz), V3(x + (hash(i) - 0.5) * 0.06, top, zz + (hash(i + 5) - 0.5) * 0.08), 0.065, 8, 0.055));
      if (i === n) break;
      const [x2, z2] = at_(i + 1);
      for (const [k, y] of [0.42, 0.72, 1.0].entries()) {
        const d = (hash(i * 3 + k) - 0.5) * 0.09, e = (hash(i * 3 + k + 50) - 0.5) * 0.09;
        P.add("logs" + ((i + k) % 4), rod(V3(x - 0.16, y + d, zz + 0.075), V3(x2 + 0.16, y + e, z2 + 0.075), 0.042, 7, 0.034));
      }
    }
    out.push(runSolid([a, z + 0.03], [b, z + 0.03], 0.13));
  }
  return out;
}

/** A spruce bough as a picture, drawn here: a drooping stem, its side twigs, the needles. */
function boughPicture() {
  const c = document.createElement("canvas");
  c.width = 512; c.height = 256;
  const g = c.getContext("2d");
  let s = 11;
  const R = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  g.lineCap = "round";
  const twig = (x, y, a, len, w) => {
    const n = Math.ceil(len / 2.2);
    for (let i = 0; i < n; i++) {
      const t = i / n, px = x + Math.cos(a) * len * t, py = y + Math.sin(a) * len * t, l = (10 - 4 * t) * (0.7 + R() * 0.6);
      for (const sd of [-1, 1]) {
        const b = a + sd * (0.75 + R() * 0.35), v = 0.55 + R() * 0.6;
        g.strokeStyle = `rgb(${(44 * v) | 0},${(66 * v) | 0},${(46 * v) | 0})`;
        g.lineWidth = 2.3;
        g.beginPath(); g.moveTo(px, py); g.lineTo(px + Math.cos(b) * l, py + Math.sin(b) * l); g.stroke();
      }
    }
    g.strokeStyle = "rgb(58,44,34)"; g.lineWidth = w;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * len * 0.92, y + Math.sin(a) * len * 0.92); g.stroke();
  };
  for (let i = 0; i < 30; i++) {
    const t = 0.02 + i * 0.0325, x = t * 490;
    for (const sd of [-1, 1]) twig(x, 128, sd * (1.0 - t * 0.45 + (R() - 0.5) * 0.45), Math.min(120, (22 + 100 * Math.sin(Math.min(1, t * 1.7) * H)) * (1.1 - t * 0.9)) * (0.5 + R() * 0.55), 2.2);
  }
  twig(4, 128, 0, 492, 5);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/** The spruces by the walk: a trunk each, and whorls of boughs reaching out
 *  and down, every bough one bent card. [x, z, spread, height] each. */
export function plantNear(scene, P, pines, { light = false } = {}) {
  // one bough: a strip that sags along its length, folded a little down its middle
  const NX = light ? 3 : 5, g = new THREE.PlaneGeometry(1, 1, NX, 2).rotateX(-H).translate(0.5, 0, 0), q = g.attributes.position;
  for (let i = 0; i < q.count; i++) {
    const x = q.getX(i), z = q.getZ(i);
    q.setXYZ(i, x, -0.2 * x * x + 0.05 * Math.sin(x * Math.PI) - Math.abs(z) * 0.22, z * 0.72);
  }
  // lit as the crown is: outward and up, not as a flat card
  const n = g.attributes.normal;
  for (let i = 0; i < n.count; i++) { const v = V3(0.65, 0.7, q.getZ(i) * 1.4).normalize(); n.setXYZ(i, v.x, v.y, v.z); }
  const spots = [];
  pines.forEach(([x, z, r, h], k) => {
    const base = 1.1 + hash(k) * 0.9, step = light ? 0.42 : 0.27;
    P.add("bark" + (k % 4), cyl(0.13 + r * 0.055, 0.03, h, x, 0, z, 12));
    let az = hash(k + 3) * 6.28, i = 0;
    for (let y = base; y < h - 0.15; y += step * (0.8 + hash(k * 31 + i) * 0.4), i++) {
      const t = (y - base) / (h - base), reach = (r * 1.25 * Math.pow(1 - t, 0.8) + 0.35) * (t < 0.08 ? 0.75 : 1), m = t > 0.85 ? 5 : light ? 6 : 8;
      az += 0.9;
      for (let j = 0; j < m; j++) {
        const s = k * 991 + i * 17 + j, L = reach * (0.5 + hash(s) * 0.72);
        spots.push([x, y + (hash(s + 1) - 0.5) * 0.25, z, az + (j / m) * 6.283 + (hash(s + 2) - 0.5) * 0.6, L, 0.28 - t * 0.75 + (hash(s + 4) - 0.5) * 0.42]);
      }
    }
    spots.push([x, h - 0.9, z, 0, 1.0, -1.45], [x, h - 0.9, z, 1.6, 1.0, -1.45]); // the leader
  });
  const m = new THREE.MeshStandardMaterial({ map: boughPicture(), alphaTest: 0.32, side: THREE.DoubleSide, roughness: 0.92, metalness: 0 });
  m.envMapIntensity = 0.025;
  m.color.setRGB(0.66, 0.62, 0.56);
  const mesh = new THREE.InstancedMesh(g, m, spots.length), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, "YZX"), S = V3(1, 1, 1), T = V3(0, 0, 0), C = new THREE.Color();
  spots.forEach(([x, y, z, az, L, droop], i) => {
    Q.setFromEuler(E.set(0, az, -droop));
    mesh.setMatrixAt(i, M.compose(T.set(x, y, z), Q, S.set(L, L, Math.max(0.75, L * 0.95))));
    const v = 0.75 + hash(i) * 0.45; mesh.setColorAt(i, C.setRGB(v, v * (0.96 + hash(i + 7) * 0.08), v * 0.98));
  });
  mesh.name = "near spruces";
  mesh.castShadow = mesh.receiveShadow = true;
  mesh.userData.passable = true;
  mesh.computeBoundingSphere();
  scene.add(mesh);
}
