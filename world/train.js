// Powered by https://skillbay.dev
// SPDX-License-Identifier: AGPL-3.0-only
// The freight that comes through between the cabin and the lake: a road
// diesel and a string of covered hoppers, running from the walker's left to
// the walker's right on the place's own clock (one every TRAIN.period
// seconds), its headlight one of the place's two lamps that move. Unbranded:
// a working engine in faded paint, nothing lettered but its number.
import * as THREE from "three";
import { box, rbox, cyl, rod, at, Parts } from "./kit.js";
import { paintMaterial, lampMaterial, emit, KIND } from "./materials.js";

const V = (a, b, c) => new THREE.Vector3(a, b, c);
const H = Math.PI / 2;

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

// a two-axle truck (bogie) under a car or the engine, in the car's frame
function truck(P, x, wheelR, wb, gauge) {
  const y = TRAIN.top;
  for (const dx of wb)
    for (const s of [-1, 1]) {
      P.add("wheel", at(cyl(wheelR, wheelR, 0.14, 0, 0, 0, 18), x + dx, y + wheelR, s * (gauge / 2 + 0.04), 0, H));
      P.add("wheel", at(cyl(wheelR * 0.45, wheelR * 0.45, 0.05, 0, 0, 0, 12), x + dx, y + wheelR, s * (gauge / 2 + 0.13), 0, H));
    }
  // the cast side frame: an arch over each axle end, a sprung window between
  const mid = x + (wb[0] + wb[wb.length - 1]) / 2, half = Math.abs(wb[wb.length - 1] - wb[0]) / 2, zf = gauge / 2 + 0.3;
  for (const s of [-1, 1]) {
    const out = new THREE.Shape();
    out.moveTo(-half - 0.34, 0.02).lineTo(-half - 0.3, 0.2).lineTo(-half + 0.1, 0.27).lineTo(-half * 0.45, 0.4).lineTo(half * 0.45, 0.4).lineTo(half - 0.1, 0.27).lineTo(half + 0.3, 0.2).lineTo(half + 0.34, 0.02);
    out.lineTo(half + 0.17, -0.08).lineTo(half - 0.2, -0.06).lineTo(half * 0.42, -0.3).lineTo(-half * 0.42, -0.3).lineTo(-half + 0.2, -0.06).lineTo(-half - 0.17, -0.08).closePath();
    for (const k of [-1, 1]) {
      const o = new THREE.Path(), e = half - 0.18, i = half * 0.42;
      o.moveTo(k * e, 0.06).lineTo(k * i, 0.27).lineTo(k * i, -0.13).closePath();
      out.holes.push(o);
    }
    const g = new THREE.ExtrudeGeometry(out, { depth: 0.13, bevelEnabled: false, curveSegments: 1 });
    g.translate(mid, y + wheelR + 0.02, s * zf - 0.065);
    P.add("under", g);
    for (const k of [-0.17, 0, 0.17]) P.add("wheel", cyl(0.07, 0.07, 0.3, mid + k * Math.min(1, half), y + wheelR - 0.02, s * (zf + 0.075), 8));
    for (const dx of wb) P.add("wheel", at(cyl(0.11, 0.13, 0.12, 0, 0, 0, 10), x + dx, y + wheelR, s * (zf + 0.1), 0, H));
  }
  P.add("under", box(0.5, 0.36, gauge + 0.6, x + (wb[0] + wb[wb.length - 1]) / 2, y + wheelR + 0.2, 0));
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
  for (const s of [-1, 1]) P.add("head", at(cyl(0.11, 0.11, 0.04, 0, 0, 0, 16), 0.24, deckY + 1.55, s * 0.22, 0, 0, H));
  for (const s of [-1, 1]) {
    P.add("under", box(0.16, 0.3, 0.3, 0.0, deckY - 0.5, s * 1.25));
    P.add("head", at(cyl(0.09, 0.09, 0.03, 0, 0, 0, 14), -0.09, deckY - 0.5, s * 1.25, 0, 0, H));
  }
  // the coupler at the back
  P.add("under", box(0.9, 0.25, 0.3, L + 0.2, deckY - 0.6, 0));
}

function buildHopper(P, x0) {
  const L = TRAIN.car - 0.9, y0 = TRAIN.top, g = 1.435, by = y0 + 1.25;
  // a covered hopper: a body of slope-sheeted bays over three chutes,
  // posts down its side, a roof walk with its hatches
  P.add("car", rbox(L, 3.5, 3.1, 0.12, x0 + L / 2, by + 1.75, 0));
  for (let x = 0.9; x < L - 0.5; x += 1.35) for (const s of [-1, 1]) P.add("car", box(0.1, 3.3, 0.09, x0 + x, by + 1.72, s * 1.59));
  for (const s of [-1, 1]) {
    P.add("car", box(L, 0.2, 0.12, x0 + L / 2, by + 0.1, s * 1.58)); // side sill and top chord
    P.add("car", box(L, 0.13, 0.1, x0 + L / 2, by + 3.4, s * 1.57));
  }
  for (let k = 0; k < 3; k++) P.add("car", at(cyl(0.42, 2.05, 0.78, 0, 0, 0, 4), x0 + L * (0.27 + k * 0.23), by - 0.37, 0, Math.PI / 4));
  P.add("roof", box(L - 0.6, 0.06, 0.55, x0 + L / 2, by + 3.53, 0));
  for (let k = 0; k < 6; k++) P.add("under", cyl(0.32, 0.32, 0.08, x0 + 1.6 + k * ((L - 3.2) / 5), by + 3.5, 0.95, 14));
  // ends: the end sheet, the ladder, the coupler
  for (const e of [0, L]) {
    P.add("under", box(0.9, 0.25, 0.3, x0 + e + (e ? 0.3 : -0.3), y0 + 0.85, 0));
    const q = x0 + e + (e ? 0.07 : -0.07);
    for (let y = 0.4; y < 3.4; y += 0.38) P.add("rail", rod(V(q, by + y, -1.2), V(q, by + y, -0.7), 0.012, 5));
    for (const z of [-1.2, -0.7]) P.add("rail", rod(V(q, by + 0.2, z), V(q, by + 3.75, z), 0.014, 5));
    // and rungs up its side, by the corner; the hand brake's wheel at one end
    for (const s of [-1, 1]) for (let y = -0.1; y < 3.3; y += 0.4) P.add("rail", rod(V(x0 + (e ? e - 0.62 : 0.12), by + y, s * 1.62), V(x0 + (e ? e - 0.12 : 0.62), by + y, s * 1.62), 0.013, 5));
    P.add("under", box(0.5, 0.05, 2.6, x0 + e + (e ? 0.2 : -0.2), by + 0.02, 0)); // the platform over the coupler
    if (e) P.add("rail", at(new THREE.TorusGeometry(0.27, 0.018, 6, 18), q + 0.1, by + 1.9, 0.5, H)), P.add("rail", at(box(0.52, 0.02, 0.02, 0, 0, 0), q + 0.1, by + 1.9, 0.5, H), box(0.02, 0.52, 0.02, q + 0.1, by + 1.9, 0.5));
  }
  P.add("under", box(L - 1, 0.3, 0.5, x0 + L / 2, y0 + 1.05, 0)); // the centre sill
  truck(P, x0 + 1.9, 0.46, [-0.89, 0.89], g);
  truck(P, x0 + L - 1.9, 0.46, [-0.89, 0.89], g);
}

/** The train's meshes in one group, and update(time) that runs it. */
export function buildTrain({ scene, env, uniforms }) {
  const P = new Parts();
  buildLoco(P);
  for (let k = 0; k < TRAIN.cars; k++) buildHopper(P, TRAIN.loco + 0.9 + k * TRAIN.car);
  // on the last coupler, the box that blinks red behind a freight
  const tail = trainLength() + 0.55;
  P.add("under", box(0.18, 0.42, 0.3, tail - 0.12, TRAIN.top + 1.2, 0)); P.add("tail", at(cyl(0.075, 0.075, 0.03, 0, 0, 0, 14), tail - 0.02, TRAIN.top + 1.3, 0, 0, 0, H));
  // Its paint rides with it: the finish is worked out in the train's own
  // metres (in the world's, the rust stood still and the cars slid past
  // under it). `more`: a part's own wear, over the finish.
  const uTime = uniforms.uTime;
  const paint = (color, rough, metal = 0, rust = 0, kind = KIND.paint, more = null) => {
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
      if (more) s.fragmentShader = s.fragmentShader.replace("float roughnessFactor = fv_r;", `${more}\nfloat roughnessFactor = fv_r;`);
    };
    m.customProgramCacheKey = () => "fv-train" + (more ? "-worn" : "");
    return m;
  };
  // a hopper's years: each car its own paint, rust run down from the roof's
  // edge and the seams of the bays, the road's dirt thrown up its lower half,
  // and a patch where the numbers were painted over
  const WORN = /* glsl */ `{
  float x = vWp2.x - ${(TRAIN.loco + 0.9).toFixed(2)}, car = floor(x / ${TRAIN.car.toFixed(2)} + 0.002), at = x - car * ${TRAIN.car.toFixed(2)}, y = vWp2.y - ${(TRAIN.top + 1.25).toFixed(3)};
  float side = 1.0 - step(0.85, vNw.y), flat_ = step(0.8, abs(vNw.z)), pick = fract(sin(car * 12.9898 + 4.1) * 43758.5453);
  vec3 coat = pick < 0.34 ? vec3(0.2, 0.185, 0.16) : pick < 0.56 ? vec3(0.1, 0.036, 0.024) : pick < 0.8 ? vec3(0.06, 0.08, 0.083) : vec3(0.19, 0.145, 0.072);
  float bay = at / 1.35 - 0.667, seam = abs(fract(bay + 0.5) - 0.5) * 1.35 + 9.0 * (1.0 - flat_);
  float run = fv_fbm(vec2(vWp2.x * 9.0, y * 0.55 + car * 7.0)), low = fv_fbm(vec2(vWp2.x * 1.3, y * 1.9 + 11.0));
  coat *= 0.72 + 0.5 * fv_fbm(vec2(vWp2.x * 0.7, y * 0.9 + car * 3.0));
  // painted over
  float patch_ = smoothstep(0.06, 0.0, max(abs(at - 4.4 - pick) - 1.5, abs(y - 2.35) - 0.36));
  coat = mix(coat, coat * 0.55 + 0.035, patch_ * 0.8);
  float rust = smoothstep(0.52, 0.8, run + 0.24 * exp(-seam * 14.0) + 0.2 * smoothstep(1.9, 3.4, y) - 0.05);
  rust = max(rust, 0.8 * smoothstep(0.56, 0.72, fv_fbm(vWp2.xy * 2.1 + car * 5.0)) * smoothstep(0.5, 0.66, low));
  coat = mix(coat, mix(vec3(0.055, 0.02, 0.009), vec3(0.17, 0.062, 0.02), fv_noise(vWp2.xy * 23.0)), rust * 0.85);
  // the road's dirt, thrown up in a ragged edge and washed down in runs
  float dirt = smoothstep(0.85, 0.05, y - 2.4 * (low - 0.42) - 1.9 * (run - 0.45)) * (0.62 + 0.3 * fv_noise(vWp2.xy * vec2(3.1, 5.3)));
  coat = mix(coat, vec3(0.052, 0.044, 0.035), dirt);
  // (and the shade in the corner by each post and under the chord)
  coat *= (1.0 - 0.45 * exp(-max(seam - 0.05, 0.0) * 22.0)) * (1.0 - 0.4 * smoothstep(3.12, 3.34, y) * flat_);
  diffuseColor.rgb = mix(diffuseColor.rgb, coat, side);
  fv_r = mix(fv_r, 0.62 + 0.3 * max(rust, dirt), side);
}`;
  const holder = new THREE.Scene();
  holder.userData.glow = scene.userData.glow; // (its lamps are among the place's: materials.js addGlow)
  const meshes = emit(holder, P, {
    loco: paint(0x39403f, 0.5, 0.2, 0.9), // faded black-grey, grimy
    stripe: paint(0xb08a1c, 0.6, 0.2, 1.0),
    roof: paint(0x3a3c3d, 0.6, 0.3, 1.4),
    car: paint(0x8f8a80, 0.6, 0.1, 1.2, KIND.paint, WORN), // weathered hoppers
    under: paint(0x1d1916, 0.95, 0, 0.8),
    wheel: paint(0x2b211b, 0.85, 0.15, 1),
    rail: paint(0xb6a560, 0.5, 0.3, 1.0),
    glass: paint(0x0c0e10, 0.12, 0.1, 0, KIND.glass),
    head: lampMaterial(uniforms, new THREE.Color(1.0, 0.86, 0.66), 60000),
    cab: lampMaterial(uniforms, new THREE.Color(1.0, 0.56, 0.24), 0.3),
    tail: lampMaterial(uniforms, new THREE.Color(1.0, 0.025, 0.012), 260),
  });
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
  return {
    group,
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
