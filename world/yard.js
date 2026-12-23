// The yard: the car under its cover, the two-track road it came in on, a pole fence,
// and the spruces near the walk as whole trees rather than cards.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { cyl, rod, solidLocal, runSolid, V3 } from "./kit.js";

const H = Math.PI / 2;
export const TRUCK = { x: 8.3, z: 0.9, ry: -0.42 };
export const ROAD = [[7.4, 0.5], [12, -1.4], [16.5, -0.6], [22, 3.4], [31, 6.2], [52, 7]];

const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };

/** What stands about outside, photo-scanned (public domain): [file, size, x, y, z, turn, tip]. */
const YARD = [
  ["covered_car", 1.12, TRUCK.x, 0, TRUCK.z, TRUCK.ry + H],
  ["stone_fire_pit", 0.98, 4.0, 0, 20.0, 0.7],
  ["Rockingchair_01", 1.05, -2.35, 0.1, -1.5, 0.35],
  ["wine_barrel_01", 0.9, 3.95, 0.1, -1.72, 0.4],
  ["wooden_lantern_01", 0.85, 3.95, 0.88, -1.72, 0.9],
];
export const carSolid = () => solidLocal(TRUCK.x, TRUCK.z, TRUCK.ry, -2.5, 2.5, -1.02, 1.02);
export const porchSolids = () => [solidLocal(-2.35, -1.5, 0.35, -0.36, 0.36, -0.4, 0.4), solidLocal(3.95, -1.72, 0, -0.33, 0.33, -0.33, 0.33)];
export async function placeScans(scene) {
  const L = new GLTFLoader();
  await Promise.all(YARD.map(async ([f, s, x, y, z, ry]) => {
    const g = (await L.loadAsync(new URL(`./models/house/${f}.glb`, import.meta.url).href)).scene;
    const b = new THREE.Box3().setFromObject(g), c = b.getCenter(V3(0, 0, 0)), hold = new THREE.Group();
    g.position.sub(V3(c.x, b.min.y, c.z)); hold.add(g); hold.position.set(x, y, z); hold.rotation.y = ry; hold.scale.setScalar(s);
    hold.name = "scan " + f; hold.userData.passable = true;
    hold.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.material.envMapIntensity = 0.025; o.userData.passable = true; if (o.material.map) o.material.map.anisotropy = 4; } });
    hold.updateMatrixWorld(true);
    scene.add(hold);
  }));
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

/** The spruces by the walk: a trunk each, and whorls of boughs reaching out
 *  and down, every bough one bent card. [x, z, spread, height] each. */
export async function plantNear(scene, P, pines, { light = false } = {}) {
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
  // the bough: a young fir, scanned, seen from its side (public domain)
  const tex = await new THREE.TextureLoader().loadAsync(new URL("./textures/trees/bough.webp", import.meta.url).href);
  tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const m = new THREE.MeshStandardMaterial({ map: tex, alphaTest: 0.38, side: THREE.DoubleSide, roughness: 0.92, metalness: 0 });
  m.envMapIntensity = 0.025;
  m.color.setRGB(0.95, 0.9, 0.86);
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
