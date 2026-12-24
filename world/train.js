// Powered by https://skillbay.dev
// SPDX-License-Identifier: AGPL-3.0-only
// The freight that comes through between the cabin and the lake: a road
// diesel and a string of covered hoppers, running from the walker's left to
// the walker's right on the place's own clock (one every TRAIN.period
// seconds), its headlight one of the place's two lamps that move. Unbranded:
// a working engine in faded paint, nothing lettered but its number.
import * as THREE from "three";
import { box, rbox, cyl, rod, at, lathe, extrude, beam, tube, flat, Parts } from "./kit.js";
import { surface, FINE } from "./surface.js";
import { cars } from "./cars.js";
import { paintMaterial, lampMaterial, emit, KIND } from "./materials.js";

const V = (a, b, c) => new THREE.Vector3(a, b, c);
const H = Math.PI / 2, TMP = new THREE.Vector3();

/** When and how it runs. x of the engine's nose: from +start, down x at speed. */
export const TRAIN = {
  z: 10.2, // the track's centre line (scene.js RAIL.z)
  top: 0.295, // the rail heads
  speed: 15, // m/s, about 54 km/h through the place
  start: 320, // where the nose is when its pass begins
  period: 240, // seconds between trains
  pass: 60, // place-clock second when the nose reaches x = 0 (the crossing)
  cars: 9,
  loco: 22.5,
  car: 17.8,
};

/** The nose's x at place-clock time t (a function of the clock alone). Far
 *  off the place, between trains. */
export function noseAt(t) {
  const lead = TRAIN.start / TRAIN.speed; // seconds from start to the crossing
  const p = (((t - TRAIN.pass + lead) % TRAIN.period) + TRAIN.period) % TRAIN.period;
  return TRAIN.start - TRAIN.speed * p;
}
const CAR_L = TRAIN.car - 0.9; // a car's own length
export const trainLength = () => TRAIN.loco + TRAIN.cars * TRAIN.car;

/** The headlight, as a LAMPS entry with `move`. */
export function headlightLamp() {
  const y = TRAIN.top + 3.07; // the pair on the nose (buildLoco)
  return {
    pos: [TRAIN.start, y, TRAIN.z],
    aim: [TRAIN.start - 40, 0, TRAIN.z],
    color: [1.0, 0.86, 0.66],
    cd: 11000, // (a real pair is twenty times that, and burnt the meadow out to white: eyes used to the dark)
    air: 9, // its beam in the air as bright as it was
    angle: 0.22,
    penumbra: 0.6,
    head: 0.25,
    move: (t) => {
      const x = noseAt(t);
      // out: off past either end of the world, it costs nothing but its map
      const gain = x > 260 || x < -260 ? 0 : 1;
      return { pos: [x - 0.1, y, TRAIN.z], aim: [x - 40, 0, TRAIN.z], gain };
    },
  };
}

// a box with its edges broken, where there are triangles to spare for it
const soft = (w, h, d, r, x, y, z, ry = 0) => (FINE ? rbox(w, h, d, r, x, y, z, ry, 0, 0, 1) : box(w, h, d, x, y, z, ry));

// a two-axle truck (bogie) under a car or the engine, in the car's frame:
// wheels turned with their flange, dish and hub; the cast side frame with its
// edges broken, a nest of springs in its window, the axles' caps with bolts
function truck(P, x, wheelR, wb, gauge) {
  const y = TRAIN.top, round = FINE ? 30 : 13;
  const disc = lathe([[0, 0.075], [0.075, 0.075], [0.11, 0.06], [0.13, 0.025], [wheelR * 0.55, -0.005], [wheelR - 0.075, 0.03], [wheelR - 0.06, 0.065], [wheelR, 0.065]].reverse(), round);
  const tyre = lathe([[wheelR, 0.065], [wheelR + 0.004, -0.045], [wheelR + 0.032, -0.055], [wheelR + 0.03, -0.075], [wheelR - 0.02, -0.08], [0, -0.08]].reverse(), round);
  for (const dx of wb) {
    P.add("wheel", at(cyl(0.075, 0.075, gauge + 0.3, 0, -gauge / 2 - 0.15, 0, 10), x + dx, y + wheelR, 0, 0, H)); // the axle
    for (const s of [-1, 1]) {
      const put = (g) => at(g.clone(), x + dx, y + wheelR, s * (gauge / 2 + 0.03), 0, s * H);
      P.add("wheel", put(disc)); P.add("tread", put(tyre));
    }
  }
  const mid = x + (wb[0] + wb[wb.length - 1]) / 2, half = Math.abs(wb[wb.length - 1] - wb[0]) / 2, zf = gauge / 2 + 0.3, pit = half * 0.44;
  for (const s of [-1, 1]) {
    const out = new THREE.Shape();
    out.moveTo(-half - 0.34, 0.02).lineTo(-half - 0.3, 0.2).lineTo(-half + 0.1, 0.27).lineTo(-half * 0.45, 0.4).lineTo(half * 0.45, 0.4).lineTo(half - 0.1, 0.27).lineTo(half + 0.3, 0.2).lineTo(half + 0.34, 0.02);
    out.lineTo(half + 0.17, -0.08).lineTo(half - 0.2, -0.06).lineTo(half * 0.42, -0.3).lineTo(-half * 0.42, -0.3).lineTo(-half + 0.2, -0.06).lineTo(-half - 0.17, -0.08).closePath();
    for (const k of [-1, 1]) out.holes.push(new THREE.Path().moveTo(k * (half - 0.2), 0.05).lineTo(k * (pit + 0.07), 0.24).lineTo(k * (pit + 0.07), -0.11).closePath());
    out.holes.push(new THREE.Path().moveTo(-pit, 0.27).lineTo(pit, 0.27).lineTo(pit, -0.19).lineTo(-pit, -0.19).closePath());
    const g = new THREE.ExtrudeGeometry(out, { depth: 0.11, bevelEnabled: FINE, bevelThickness: 0.014, bevelSize: 0.014, bevelSegments: 1, curveSegments: 1 });
    P.add("under", g.translate(mid, y + wheelR + 0.02, s * zf - 0.055));
    // the springs it rides on, and the beam across that they carry
    const coil = FINE ? Array.from({ length: 21 }, (_, i) => [0.05 + 0.011 * Math.cos(i * H), i * 0.0135]) : [[0.055, 0], [0.055, 0.27]];
    for (const k of pit > 0.3 ? [-0.24, 0, 0.24] : [-0.12, 0.0, 0.12]) P.add("wheel", at(lathe(coil, FINE ? 9 : 6), mid + k, y + wheelR - 0.16, s * zf));
    P.add("under", soft(pit * 1.7, 0.2, 0.26, 0.03, mid, y + wheelR + 0.19, s * zf));
    for (const dx of wb) {
      const cap = [x + dx, y + wheelR, s * (zf + 0.02)];
      P.add("under", soft(0.27, 0.27, 0.2, 0.05, ...cap)); P.add("wheel", at(cyl(0.095, 0.085, 0.07, 0, 0, 0, 14), cap[0], cap[1], cap[2] + s * 0.1, 0, s * H));
      if (FINE) for (let k = 0; k < 3; k++) { const a = k * 2.094 + 0.5; P.add("wheel", at(cyl(0.016, 0.016, 0.02, 0, 0, 0, 6), cap[0] + Math.cos(a) * 0.055, cap[1] + Math.sin(a) * 0.055, cap[2] + s * 0.17, 0, s * H)); }
    }
  }
  P.add("under", box(0.42, 0.26, gauge + 0.6, mid, y + wheelR + 0.2, 0));
}

function buildLoco(P) {
  const L = TRAIN.loco, y0 = TRAIN.top, deckY = y0 + 1.52, g = 1.435;
  // frame and walkway, its yellow edge, the pilot at the nose
  P.add("loco", box(L, 0.36, 3.05, L / 2, deckY - 0.18, 0));
  P.add("stripe", box(L, 0.12, 3.07, L / 2, deckY - 0.3, 0));
  P.add("loco", at(rbox(0.9, 1.05, 3.05, 0.04, 0, 0, 0), 0.35, deckY - 0.75, 0));
  // the short hood, the cab and the long hood
  P.add("loco", rbox(2.6, 1.75, 2.4, 0.18, 1.6, deckY + 0.875, 0));
  P.add("loco", rbox(3.7, 3.0, 3.05, 0.1, 4.75, deckY + 1.5, 0));
  P.add("loco", rbox(L - 7.3, 2.95, 2.55, 0.08, 6.6 + (L - 7.3) / 2, deckY + 1.475, 0));
  P.add("roof", box(3.8, 0.12, 3.1, 4.75, deckY + 3.06, 0));
  // the cab's windows, a dim lamp on over the desk, in frames; the number board
  for (const s of [-1, 1]) {
    P.add("cab", box(0.03, 0.62, 0.95, 2.885, deckY + 2.36, s * 0.72));
    P.add("loco", box(0.05, 0.05, 1.07, 2.87, deckY + 2.7, s * 0.72), box(0.05, 0.05, 1.07, 2.87, deckY + 2.03, s * 0.72), box(0.05, 0.72, 0.05, 2.87, deckY + 2.36, s * 1.22), box(0.05, 0.72, 0.05, 2.87, deckY + 2.36, s * 0.22));
    P.add("cab", box(1.3, 0.62, 0.03, 4.6, deckY + 2.12, s * 1.522));
    P.add("loco", box(1.44, 0.05, 0.05, 4.6, deckY + 2.455, s * 1.535), box(1.44, 0.05, 0.05, 4.6, deckY + 1.785, s * 1.535), box(0.04, 0.66, 0.05, 4.6, deckY + 2.12, s * 1.535));
    P.add("loco", box(1.6, 0.03, 0.3, 4.6, deckY + 2.56, s * 1.66)); // (its sunshade)
    P.add("rail", rod(V(3.1, deckY + 0.3, s * 1.58), V(3.1, deckY + 1.6, s * 1.58), 0.016, 6), rod(V(6.35, deckY + 0.3, s * 1.58), V(6.35, deckY + 1.6, s * 1.58), 0.016, 6));
  }
  // the nose: its door, grab irons, a sand box lid
  P.add("loco", box(0.03, 1.3, 0.62, 0.29, deckY + 0.72, 0.62)); P.add("rail", box(0.03, 0.04, 0.16, 0.27, deckY + 0.75, 0.42));
  for (let k = 0; k < 4; k++) P.add("rail", rod(V(0.27, deckY + 0.3 + k * 0.34, -0.95), V(0.27, deckY + 0.3 + k * 0.34, -0.5), 0.013, 5));
  // stripes on the pilot, its steps, the hoses
  for (let k = -3; k <= 3; k++) P.add("stripe", at(box(0.02, 1.02, 0.17, 0, 0, 0), -0.105, deckY - 0.75, k * 0.44, 0, k < 0 ? -0.55 : k > 0 ? 0.55 : 0, 0));
  for (const e of [0.9, L - 0.9]) for (const s of [-1, 1]) for (let k = 0; k < 3; k++) P.add("under", box(0.6, 0.03, 0.22, e, deckY - 0.5 - k * 0.3, s * (1.42 - k * 0.02)));
  for (const s of [-1, 1]) for (const d of [0.42, 0.55]) P.add("under", rod(V(-0.12, deckY - 0.55, s * d), V(-0.2, deckY - 1.0, s * d * 0.8), 0.025, 6));
  // the long hood: door after door, latched; the radiators' slats behind
  for (const s of [-1, 1]) {
    for (let x = 7.05; x < 16.2; x += 0.93) {
      P.add("loco", box(0.86, 1.95, 0.035, x + 0.43, deckY + 1.12, s * 1.288));
      P.add("rail", box(0.03, 0.14, 0.03, x + 0.78, deckY + 1.15, s * 1.315));
      for (let k = 0; k < 4; k++) P.add("under", box(0.6, 0.02, 0.03, x + 0.43, deckY + 1.72 + k * 0.07, s * 1.306));
    }
    P.add("under", box(4.6, 1.15, 0.02, 18.9, deckY + 2.1, s * 1.282));
    for (let k = 0; k < 11; k++) P.add("loco", at(box(4.6, 0.012, 0.09, 0, 0, 0), 18.9, deckY + 1.58 + k * 0.105, s * 1.31, 0, s * 0.6, 0));
    P.add("loco", box(0.07, 1.25, 0.09, 16.55, deckY + 2.1, s * 1.31), box(0.07, 1.25, 0.09, 21.25, deckY + 2.1, s * 1.31), box(4.7, 0.07, 0.09, 18.9, deckY + 2.71, s * 1.31), box(4.7, 0.07, 0.09, 18.9, deckY + 1.49, s * 1.31));
    P.add("under", at(cyl(0.21, 0.21, 3.6, 0, 0, 0, 14), L / 2 - 1.4, y0 + 1.36, s * 1.36, 0, 0, H)); // air
  }
  // on the roofs: the dynamic brake's blister, a bell, the horn's three trumpets
  P.add("loco", rbox(3.4, 0.4, 2.9, 0.12, 13.2, deckY + 3.0, 0));
  for (const [z, l] of [[-0.16, 0.42], [0, 0.52], [0.16, 0.36]]) P.add("under", at(cyl(0.035, 0.085, l, 0, 0, 0, 12), 5.4, deckY + 3.3, z, 0, 0, H));
  P.add("under", cyl(0.03, 0.03, 0.2, 5.4, deckY + 3.1, 0, 8), cyl(0.12, 0.16, 0.16, 7.4, deckY + 2.95, 0.7, 12), cyl(0.14, 0.14, 0.1, 3.9, deckY + 3.12, -0.8, 14));
  P.add("cab", box(0.05, 0.3, 1.1, 2.87, deckY + 2.85, 0));
  // radiator grilles and fans at the long hood's end, the exhaust stack
  for (let k = 0; k < 3; k++) P.add("under", cyl(0.6, 0.6, 0.16, L - 2.2 - k * 1.5, deckY + 2.95, 0, 20));
  P.add("under", box(0.9, 0.3, 0.5, 10.5, deckY + 3.05, 0));
  // handrails along the walkway
  for (const s of [-1, 1]) {
    P.add("rail", rod(V(0.5, deckY + 1.05, s * 1.45), V(L - 0.5, deckY + 1.05, s * 1.45), 0.025, 6));
    for (let x = 0.6; x < L; x += 1.42) P.add("rail", rod(V(x, deckY, s * 1.45), V(x, deckY + 1.05, s * 1.45), 0.022, 6));
  }
  // the fuel tank between the trucks
  P.add("under", rbox(7.5, 1.2, 2.7, 0.25, L / 2 + 0.4, y0 + 0.85, 0));
  truck(P, 4.8, 0.52, [-1.7, 0, 1.7], g);
  truck(P, L - 4.8, 0.52, [-1.7, 0, 1.7], g);
  // the headlight pair on the nose of the short hood, two ditch lights low
  P.add("loco", box(0.1, 0.5, 0.9, 0.28, deckY + 1.55, 0));
  for (const s of [-1, 1]) P.add("head", at(cyl(0.098, 0.098, 0.012, 0, 0, 0, 24), -0.112, TRAIN.top + 3.07, s * 0.15, 0, 0, H)); // (in the housings of the engine that comes from its file)
  for (const s of [-1, 1]) {
    P.add("under", box(0.16, 0.3, 0.3, 0.0, deckY - 0.5, s * 1.25));
    P.add("head", at(cyl(0.09, 0.09, 0.012, 0, 0, 0, 20), -0.503, TRAIN.top + 1.78, s * 1.14, 0, 0, H));
  }
  // the coupler at the back
  P.add("under", box(0.9, 0.25, 0.3, L + 0.2, deckY - 0.6, 0));
}

// What the cars run on and are tied together by, until loco.js brings its own.
function running(P, list) {
  const y0 = TRAIN.top;
  for (const { x, kind, way } of list) {
    if (kind === "truck") truck(P, x, 0.42, [-0.89, 0.89], 1.435);
    else {
      P.add("under", soft(0.75, 0.3, 0.3, 0.04, x + way * 0.32, y0 + 0.87, 0), rbox(0.2, 0.34, 0.24, 0.05, x + way * 0.62, y0 + 0.87, 0.05, way * 0.3, 0, 0, 1));
      P.add("wheel", tube([[x + way * 0.1, y0 + 0.95, -0.42], [x + way * 0.4, y0 + 0.9, -0.44], [x + way * 0.55, y0 + 0.5, -0.3], [x + way * 0.66, y0 + 0.42, -0.05]], 0.028, 7, 14));
    }
  }
}
/** Where the cars' trucks (their middles) and couplers (a car's end, and the way out of it) are, in the train's frame. */
const RUNNING = Array.from({ length: TRAIN.cars }, (_, k) => TRAIN.loco + 0.9 + k * TRAIN.car).flatMap((x) => [{ x: x + 1.9, kind: "truck", way: -1 }, { x: x + 15, kind: "truck", way: 1 }, { x, kind: "coupler", way: -1 }, { x: x + CAR_L, kind: "coupler", way: 1 }]);

/** The train's meshes in one group, and update(time) that runs it. */
export function buildTrain({ scene, env, uniforms }) {
  const P = new Parts();
  buildLoco(P);
  running(P, RUNNING);
  // on the last coupler, the box that blinks red behind a freight
  const tail = trainLength() + 0.55;
  P.add("under", box(0.18, 0.42, 0.3, tail - 0.12, TRAIN.top + 1.2, 0)); P.add("tail", at(cyl(0.075, 0.075, 0.03, 0, 0, 0, 14), tail - 0.02, TRAIN.top + 1.3, 0, 0, 0, H));
  // Its paint rides with it: the finish is worked out in the train's own
  // metres (in the world's, the rust stood still and the cars slid past
  // under it).
  const uTime = uniforms.uTime;
  const paint = (color, rough, metal = 0, rust = 0, kind = KIND.paint) => {
    const m = paintMaterial({ env, uniforms, color, rough, metal, rust, kind }), ob = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => {
      ob(s, r);
      s.uniforms.uTrainT = uTime;
      s.vertexShader = s.vertexShader
        .replace("#include <common>", "#include <common>\nuniform float uTrainT;")
        // (each car rocks on its springs, a beat of its own)
        .replace("#include <begin_vertex>", `#include <begin_vertex>
  { float car = floor((position.x - ${(TRAIN.loco + 0.45).toFixed(2)}) / ${TRAIN.car.toFixed(2)}), up = max(position.y - 1.0, 0.0);
    transformed.z += up * (0.0045 * sin(uTrainT * 4.1 + car * 2.3) + 0.0025 * sin(uTrainT * 9.7 + car * 5.1)); transformed.y += step(0.001, up) * 0.007 * sin(uTrainT * 6.3 + car * 1.7); }`)
        .replace(/vWp2 = \(modelMatrix \* vec4\((?:position|transformed), 1\.0\)\)\.xyz;/, "vWp2 = position.xyz;");
    };
    m.customProgramCacheKey = () => "fv-train";
    return m;
  };
  // How paint grows old, by one rule for everything the road has painted
  // (after Tokyo Platforms' ageing, MIT, (c) 2026 norio: broad, middling and
  // fine wear added up with runs drawn long by the rain, and past a
  // threshold the coat has let go; more of it under every edge that holds
  // water). Bare iron is a photograph of rust with its own relief, the paint
  // round it stands a film's height over it, and lower down lies the dirt.
  // edge: 0..1 how near a seam or a foot is; y: metres over the floor.
  const AGE = /* glsl */ `
void fvAge(inout vec3 coat, inout float rough, float y, float edge, float seed, float worn) {
  vec3 n0 = normalize(vNw), an = abs(n0);
  vec2 u = an.y > 0.68 ? vWp2.xz : an.x > 0.7 ? vec2(vWp2.z, y) : vec2(vWp2.x, y);
  float big = fv_fbm(u * 0.85 + seed * 7.3), mid = fv_fbm(u * 4.3 + seed * 3.1), fine = fv_noise(u * 37.0), run = an.y > 0.68 ? mid : fv_fbm(vec2(u.x * 7.0 + seed * 5.0, u.y * 0.42));
  // the sun has chalked it, and the rain has washed it in runs
  float grey = dot(coat, vec3(0.26, 0.6, 0.14));
  coat = mix(coat, vec3(grey * 1.12 + 0.006), 0.16 + 0.3 * big) * (0.74 + 0.36 * mid + 0.22 * run);
  // where it has let go
  float v = big * 0.5 + mid * 0.42 + run * 0.34 + fine * 0.1 + 0.2 * edge + worn, bare = smoothstep(0.93, 0.975, v), near_ = smoothstep(0.72, 0.95, v);
  vec3 iron = mix(vec3(0.062, 0.024, 0.012), vec3(0.16, 0.062, 0.022), clamp(mid * 0.9 + fine * 0.35 - 0.1, 0.0, 1.0)) * mix(vec3(1.0), fvSc, 0.8);
  coat = mix(coat, coat * vec3(0.78, 0.55, 0.4), near_ * 0.75); // (stained round about, before it goes)
  // what has run down from it
  float weep = an.y > 0.68 ? 0.0 : smoothstep(0.5, 0.74, run + 0.16 * edge) * (0.35 + 0.65 * smoothstep(0.4, 0.62, big));
  coat = mix(coat, vec3(0.115, 0.047, 0.02), weep * 0.55);
  coat = mix(coat, iron, bare);
  // the road's dirt, thrown up in a ragged edge
  float dirt = smoothstep(0.75, -0.25, y - 1.9 * (mid - 0.46) - 1.5 * (run - 0.45)) * (0.5 + 0.35 * fine);
  coat = mix(coat, vec3(0.05, 0.043, 0.034), dirt);
  rough = mix(mix(0.5 + 0.2 * mid, 0.94, dirt), 0.88, bare);
  // relief: the film's edge, blisters, and what the scan says of bare iron
  float h = 0.0022 * (1.0 - bare) + 0.003 * mid * near_;
  vec3 px = dFdx(vWp2), py = dFdy(vWp2), r1 = cross(py, n0), r2 = cross(n0, px); float det = dot(px, r1);
  vec3 N = normalize(mix(n0, fvSn, 0.25 + 0.75 * bare)), G = (dFdx(h) * r1 + dFdy(h) * r2) * sign(det) / max(abs(det), 1e-9);
  G *= min(1.0, 0.7 / max(length(G), 1e-5)) * (1.0 - smoothstep(0.004, 0.012, max(length(px), length(py))));
  fvSn = normalize(N - G);
}`;
  const aged = (m, name, code) => {
    surface(m, "rust", { size: 0.9, k: 0, axis: 0, sl: 1.3, code, key: "train-" + name });
    const ob = m.onBeforeCompile;
    m.onBeforeCompile = (sh, r) => {
      ob(sh, r);
      sh.fragmentShader = sh.fragmentShader.replace("fv_r = fvSr;", "fv_r = fvAged;").replace("void main() {", `${AGE}\nfloat fvAged = 0.6;\nvoid main() {`);
    };
    return m;
  };
  const PLAIN = /* glsl */ `{ vec3 coat = diffuseColor.rgb; float y = vWp2.y - ${(TRAIN.top + 1.25).toFixed(3)}; fvAge(coat, fvAged, y, 0.35 * smoothstep(0.6, 0.2, y), 3.7, -0.03); diffuseColor.rgb = coat; }`;
  const GRIME = /* glsl */ `{ vec3 c = mix(diffuseColor.rgb, vec3(0.1, 0.045, 0.02) * fvSc, smoothstep(0.42, 0.66, fv_fbm(vWp2.xy * 3.1 + vWp2.z * 2.0))); diffuseColor.rgb = mix(c, vec3(0.05, 0.043, 0.034), 0.45 * fv_noise(vWp2.xy * 5.0)); fvAged = 0.86; }`;
  // (its lamps are round, however far off: the patch that stands for a small lamp is a box, and as bright as these are it showed)
  const head = lampMaterial(uniforms, new THREE.Color(1.0, 0.86, 0.66), 60000), core = head.userData.core, boxy = "fv_reach(u.x, vBox.x) * fv_reach(u.y, vBox.y)";
  if (core.fragmentShader.includes(boxy)) core.fragmentShader = core.fragmentShader.replace(boxy, "fv_reach(length(u * sqrt(vBox.x * vBox.y) / max(vBox.xy, vec2(1e-3))), sqrt(vBox.x * vBox.y)) * fv_reach(0.0, sqrt(vBox.x * vBox.y))");
  const holder = new THREE.Scene();
  holder.userData.glow = scene.userData.glow; // (its lamps are among the place's: materials.js addGlow)
  const meshes = emit(holder, P, {
    loco: aged(paint(0x35443f, 0.5), "loco", PLAIN), // faded black-grey, grimy
    stripe: aged(paint(0xb08a1c, 0.6), "loco", PLAIN),
    roof: aged(paint(0x46484a, 0.7), "loco", PLAIN),
    under: aged(paint(0x2a2420, 0.95), "under", GRIME),
    wheel: aged(paint(0x3a2d25, 0.85), "under", GRIME),
    tread: paint(0xa39e96, 0.34, 0.85, 0.3, KIND.metal), // ground bright by the rails
    rail: paint(0x6b6250, 0.6, 0.2, 1.0),
    glass: paint(0x0c0e10, 0.12, 0.1, 0, KIND.glass),
    head,
    cab: lampMaterial(uniforms, new THREE.Color(1.0, 0.56, 0.24), 0.3),
    tail: lampMaterial(uniforms, new THREE.Color(1.0, 0.025, 0.012), 260),
  });
  // (reflectors throw forward: full in the face, a tenth of it from the side)
  { const h = meshes.head, u = h.material.uniforms.uColor.value, full = u.clone(), at = new THREE.Vector3(); h.onBeforeRender = (r, s, cam) => { if (cam.isOrthographicCamera) return; at.setFromMatrixPosition(cam.matrixWorld).sub(TMP.set(h.matrixWorld.elements[12], 2.6, TRAIN.z)); u.copy(full).multiplyScalar(0.05 + 0.95 * Math.max(0, -at.x / Math.max(1, at.length())) ** 6); }; }
  const group = new THREE.Group();
  group.userData.moves = true;
  for (const [name, m] of Object.entries(meshes)) {
    m.userData.moves = true;
    m.castShadow = true;
    if (m.material.envMapIntensity !== undefined) m.material.envMapIntensity = name === "glass" ? 0.5 : 0.03; // (scene.js: the probe's lamps have no place, and lit its wheels like day)
    group.add(m);
  }
  group.position.set(TRAIN.start, 0, TRAIN.z);
  scene.add(group);
  const come = (list) => { for (const m of list) { m.userData.moves = true; group.add(m); } };
  // The cars come from their files; so do, once loco.js is there, the engine
  // and what the cars run on, and what stood in for them goes. (Sent for when
  // the visitor is in: it goes by much later.)
  const bring = () => Promise.all([
    cars({ env, uniforms, first: TRAIN.loco + 0.9, step: TRAIN.car, top: TRAIN.top }).then(come),
    import("./loco.js").then(async (its) => {
      // (a coupler there is given by the line where it meets its mate, half way between two cars)
      come(await its.running(RUNNING.map(({ x, kind, way }) => (kind === "truck" ? { x, kind, turn: way < 0 ? 0 : Math.PI } : { x: x + way * 0.45, kind, turn: way < 0 ? 0 : Math.PI, free: x > trainLength() - 1 }))));
      for (const n of ["under", "wheel", "tread"]) if (meshes[n]) group.remove(meshes[n]);
      come(await its.loco());
      for (const [name, m] of Object.entries(meshes)) if (name !== "tail" && name !== "head") group.remove(m);
    }),
  ]).catch((e) => console.error("train", e?.message ?? e));
  return {
    group,
    bring, // (kept when all of it is there)
    update(time) {
      const x = noseAt(time);
      group.position.x = x;
      group.visible = x < 260 && x + trainLength() > -260;
      meshes.tail.visible = (((time % 1.3) + 1.3) % 1.3) < 0.22;
    },
    /** Metres from x = px along the track to the nearest part of the train at `time`. */
    gap(time, px) {
      const x0 = noseAt(time), x1 = x0 + trainLength();
      return px < x0 ? x0 - px : px > x1 ? px - x1 : 0;
    },
  };
}
