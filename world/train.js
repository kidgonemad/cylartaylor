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
  const y = TRAIN.top + 3.85;
  return {
    pos: [TRAIN.start, y, TRAIN.z],
    aim: [TRAIN.start - 40, 0, TRAIN.z],
    color: [1.0, 0.86, 0.66],
    cd: 160000, // a road engine's sealed-beam pair: a couple of hundred thousand candela on the axis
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
  for (const s of [-1, 1]) P.add("under", box(Math.abs(wb[wb.length - 1] - wb[0]) + 0.9, 0.42, 0.18, x + (wb[0] + wb[wb.length - 1]) / 2, y + wheelR + 0.05, s * (gauge / 2 + 0.26)));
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
  // cab windows, dark, and the number board over them
  P.add("glass", box(0.04, 0.9, 2.5, 2.88, deckY + 2.2, 0));
  for (const s of [-1, 1]) P.add("glass", box(1.3, 0.75, 0.04, 4.6, deckY + 2.1, s * 1.535));
  P.add("number", box(0.05, 0.3, 1.1, 2.87, deckY + 2.85, 0));
  // radiator grilles and fans at the long hood's end, the exhaust stack
  for (let k = 0; k < 3; k++) P.add("under", cyl(0.6, 0.6, 0.08, L - 2.2 - k * 1.5, deckY + 2.95, 0, 20));
  P.add("under", box(0.9, 0.3, 0.5, 10.5, deckY + 3.05, 0));
  for (let x = 7.2; x < L - 1.0; x += 1.9) for (const s of [-1, 1]) P.add("under", box(0.03, 2.6, 0.02, x, deckY + 1.45, s * 1.285));
  // handrails along the walkway
  for (const s of [-1, 1]) {
    P.add("rail", rod(V(0.5, deckY + 1.05, s * 1.45), V(L - 0.5, deckY + 1.05, s * 1.45), 0.025, 6));
    for (let x = 0.6; x < L; x += 2.6) P.add("rail", rod(V(x, deckY, s * 1.45), V(x, deckY + 1.05, s * 1.45), 0.022, 6));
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
    P.add("ditch", at(cyl(0.09, 0.09, 0.03, 0, 0, 0, 14), -0.09, deckY - 0.5, s * 1.25, 0, 0, H));
  }
  // the coupler at the back
  P.add("under", box(0.9, 0.25, 0.3, L + 0.2, deckY - 0.6, 0));
}

function buildHopper(P, x0) {
  const L = TRAIN.car - 0.9, y0 = TRAIN.top, g = 1.435, by = y0 + 1.25;
  // a covered hopper: a body of slope-sheeted bays over three chutes,
  // posts down its side, a roof walk with its hatches
  P.add("car", rbox(L, 3.5, 3.1, 0.12, x0 + L / 2, by + 1.75, 0));
  for (let x = 0.9; x < L - 0.5; x += 1.35) for (const s of [-1, 1]) P.add("car", box(0.12, 3.3, 0.06, x0 + x, by + 1.7, s * 1.57));
  for (let k = 0; k < 3; k++) P.add("car", at(cyl(0.9, 0.3, 0.7, 0, 0, 0, 4), x0 + L * (0.25 + k * 0.25), by - 0.6, 0, Math.PI / 4));
  P.add("roof", box(L - 0.6, 0.06, 0.55, x0 + L / 2, by + 3.53, 0));
  for (let k = 0; k < 6; k++) P.add("under", cyl(0.32, 0.32, 0.08, x0 + 1.6 + k * ((L - 3.2) / 5), by + 3.5, 0.95, 14));
  // ends: the end sheet, the ladder, the coupler
  for (const e of [0, L]) {
    P.add("under", box(0.9, 0.25, 0.3, x0 + e + (e ? 0.3 : -0.3), y0 + 0.85, 0));
    for (let y = 0.4; y < 3.4; y += 0.38) P.add("rail", rod(V(x0 + e + (e ? 0.06 : -0.06), by + y, -1.2), V(x0 + e + (e ? 0.06 : -0.06), by + y, -0.7), 0.012, 5));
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
  const paint = (color, rough, metal = 0, rust = 0, kind = KIND.paint) => paintMaterial({ env, uniforms, color, rough, metal, rust, kind });
  const holder = new THREE.Scene();
  const meshes = emit(holder, P, {
    loco: paint(0x2b2e31, 0.55, 0.3, 1.2), // faded black-grey, grimy
    stripe: paint(0xb08a1c, 0.6, 0.2, 1.0),
    roof: paint(0x3a3c3d, 0.6, 0.3, 1.4),
    car: paint(0x8f8a80, 0.6, 0.25, 1.6, KIND.metal), // weathered grey hoppers
    under: paint(0x1b1a19, 0.7, 0.5, 1.5, KIND.metal),
    wheel: paint(0x2a2522, 0.5, 0.7, 1.8, KIND.metal),
    rail: paint(0xb6a560, 0.5, 0.3, 1.0),
    glass: paint(0x0c0e10, 0.12, 0.1, 0, KIND.glass),
    number: lampMaterial(uniforms, new THREE.Color(1.0, 0.9, 0.7), 40),
    head: lampMaterial(uniforms, new THREE.Color(1.0, 0.86, 0.66), 60000),
    ditch: lampMaterial(uniforms, new THREE.Color(1.0, 0.86, 0.66), 30000),
  });
  const group = new THREE.Group();
  group.userData.moves = true;
  for (const m of Object.values(meshes)) {
    m.userData.moves = true;
    m.castShadow = true;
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
    },
    /** Metres from x = px along the track to the nearest part of the train at `time`. */
    gap(time, px) {
      const x0 = noseAt(time), x1 = x0 + trainLength();
      return px < x0 ? x0 - px : px > x1 ? px - x1 : 0;
    },
  };
}
