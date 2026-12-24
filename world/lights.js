// Powered by https://skillbay.dev
// SPDX-License-Identifier: AGPL-3.0-only
// Every lamp that lights the place, in physical units (candela at the peak of
// its beam). The one list feeds three.js, the rain streaks, the light in the
// air and the baked shadows, so rain only shows where a lamp actually shines
// and a shadow on a wall lines up with the shaft in the air beside it.
import * as THREE from "three";
import { WIND, swayAt } from "./wind.js";
import { WORLD } from "./config.js";
import { TOUCH } from "./touch.js";
import { NOISE, VR_VERT, VR_VERT_END, VR_FRAG, VR_LIGHT, VR_ADD } from "./glsl.js";

/** The custom shaders loop over this many lamps. */
export const MAX_VOL_LIGHTS = 12;
/** The baked ground map holds this many (shadows.js): the list's limit. */
export const MAX_LIGHTS = 10;

// What a fitting throws: a plain cone, a pattern of pools from a head that
// points straight down (one texture shared by every such head), or a
// rectangular beam that is wider across the way it points.
const THROW = { cone: 0, pools: 1, beam: 2 };

const v3 = (a) => (a.isVector3 ? a.clone() : new THREE.Vector3(a[0], a[1], a[2]));
const rgb = (c) => (c.isColor ? c.clone() : new THREE.Color(c[0], c[1], c[2]));

/**
 * Describe the lamps. Each one of `lamps`:
 *   pos, aim   [x, y, z] in metres
 *   color      linear RGB, as [r, g, b] or a THREE.Color
 *   cd         candela at the beam's peak (engine.js candelaFor says what a
 *              height and a lux figure need)
 *   angle      half angle of its cone in radians, penumbra 0..1 as three.js has it
 *   head       radius of the lit head in metres: how soft its shadows are
 *   throw      "cone" (default), "pools" or "beam"
 *   flicker    0..1: a flame, not a lamp. Its light swells and gutters by up
 *              to this share of cd, its own way for each lamp, a function of
 *              the clock alone so a captured frame always repeats (0.2: a
 *              fire basket; 0.1: a forge's bed of coals under a blast). The
 *              light baked into the air keeps the mean: a flicker shows on
 *              what it lights and in its glare
 *   air        0..1: what its light counts for in the air (default 1). A
 *              lamp that stands for a fire or an engine lights its own gas
 *              and what stands near; in thick air its full strength would
 *              veil the whole sky over the place
 *   glare      false: no glow drawn at its head. For a lamp that stands for
 *              something with a shape of its own (a flame, a plume, a screen)
 *   mount      how far from the lamp its own fitting and support reach, in
 *              metres: nothing nearer casts a real shadow. The lamp is a
 *              point, and a point inside a pole's column or tight against a
 *              bracket throws that part over half the yard. Default: half the
 *              height for a head that points straight down (the column runs
 *              the whole way under it), else a tenth of it; never under 0.3.
 *   move       (t) => { pos, aim, gain }: a lamp that moves (headlights sweeping
 *              past, a lantern swinging, a beacon turning, an engine that
 *              burns for a while: gain 0 is off, 1 full, default 1), where it is at
 *              clock time t, a function of the clock alone so a captured
 *              frame repeats. pos and aim are where it is at t = 0. It has
 *              no baked shadow and is not in the light baked into the air:
 *              it always holds a real shadow map, redrawn every frame, and
 *              its beam in the air is worked out as the picture is drawn
 *              (post.js, at most MOVERS of them). A "cone" or a "beam".
 * The list is kept in the order given; at most MAX_LIGHTS.
 */
export function lightList(lamps) {
  if (lamps.length > MAX_LIGHTS) throw new Error(`the light list holds ${MAX_LIGHTS} lamps: make the rest lit glass with no light of its own (materials.js lampMaterial)`);
  return lamps.map((l) => {
    const throwKind = l.throw ?? "cone";
    if (!(throwKind in THROW)) throw new Error(`unknown throw "${throwKind}"`);
    const pos = v3(l.pos), aim = v3(l.aim);
    if (throwKind === "pools" && Math.hypot(aim.x - pos.x, aim.z - pos.z) > 0.02 * Math.abs(aim.y - pos.y)) throw new Error('a "pools" head points straight down');
    const mount = Math.max(0.3, l.mount ?? pos.y * (throwKind === "pools" ? 0.5 : 0.1));
    if (l.move && throwKind === "pools") throw new Error('a lamp that moves is a "cone" or a "beam"');
    return { pos, aim, color: rgb(l.color), cd: l.cd, angle: l.angle ?? 1.0, penumbra: l.penumbra ?? 0.6, head: l.head ?? 0.5, throw: throwKind, mount, flicker: Math.max(0, Math.min(1, l.flicker ?? 0)), move: typeof l.move === "function" ? l.move : null, air: Math.max(0, Math.min(1, l.air ?? 1)), sway: l.sway ?? 0, dim: l.dim ?? null, fire: !!l.fire, glare: l.glare !== false };
  }).map((info, i, all) => {
    if (info.move && all.slice(0, i).filter((o) => o.move).length >= MOVERS) throw new Error(`at most ${MOVERS} lamps move`);
    return info;
  });
}

/** How many lamps may move (their beams in the air are marched as the picture is drawn). */
export const MOVERS = 2;

// The pattern of a "pools" head, drawn once into a texture every shader reads
// the same way (the standard materials, the rain, the air), so the pools line
// up. A light map per three.js spot would cost a texture unit each, and ten
// of them take a shader past the sixteen units Apple and most phone GPUs
// allow. Texel (i, j) of a straight-down head maps to world direction (-u, v).
const cookieCache = new Map();
function cookie(tanHalf, pattern) {
  const key = tanHalf.toFixed(4);
  if (cookieCache.has(key)) return cookieCache.get(key);
  const N = 256;
  const data = new Uint8Array(N * N * 4);
  for (let j = 0; j < N; j++)
    for (let i = 0; i < N; i++) {
      const qx = ((i + 0.5) / N) * 2 - 1, qy = ((j + 0.5) / N) * 2 - 1;
      const th = Math.atan(Math.hypot(qx, qy) * tanHalf);
      const az = Math.atan2(qy, -qx);
      const b = Math.round(Math.max(0, Math.min(1, pattern(th, az))) * 255);
      const o = (j * N + i) * 4;
      data[o] = data[o + 1] = data[o + 2] = b;
      data[o + 3] = 255;
    }
  const tex = new THREE.DataTexture(data, N, N, THREE.RGBAFormat, THREE.UnsignedByteType);
  // the pattern is smooth (pools metres across), so it needs no mip chain
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearFilter;
  tex.generateMipmaps = false;
  tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.needsUpdate = true;
  cookieCache.set(key, tex);
  return tex;
}

/**
 * A ready-made pattern for a head that carries several floods: `aims` is
 * where each points, as [azimuth (world x toward z), angle from straight
 * down]. Every flood throws its own elongated pool, so the ground gets bright
 * patches with dimmer gaps between them, as it does under real high masts and
 * multi-head poles. Returns pattern(th, az) for lightUniforms.
 */
export function poolsPattern(aims, { spill = 0.32, pool = 0.62, across = 0.13, along = 0.11, floor = 0.045 } = {}) {
  return (th, az) => {
    let v = spill * Math.exp(-Math.pow(th / 0.3, 2)); // spill straight down from the head
    for (const [a, t] of aims) {
      let da = az - a;
      da -= Math.round(da / (Math.PI * 2)) * Math.PI * 2;
      // a flood beam is narrower across than along: the pool stretches away
      const dx = (da * Math.sin(Math.max(th, 0.2))) / across, dy = (th - t) / along;
      v += pool * Math.exp(-(dx * dx + dy * dy));
    }
    return Math.min(1, floor + v);
  };
}

/**
 * Create the three.js lights: a fixed pool of shadow-casting spot lights
 * that follow the visitor (always the lamps that matter most where they
 * stand) and plain spot lights for the rest, so the shader never recompiles
 * when the pool moves. `channels` is filled with the lamp each light slot
 * carries, which is how the shaders find that lamp's baked shadow.
 * ambient: the little light that comes from everywhere (a lit sky, a city).
 */
/** How bright a flame is at time t against its mean (lamp i's own beat):
 *  a slow swell, a quicker waver and a flutter, never past 1 +- a. */
export function flameAt(t, i, a) {
  const k = i * 1.618;
  const w = 0.42 * Math.sin(t * 2.3 + k) * Math.sin(t * 0.71 + k * 2.1) + 0.3 * Math.sin(t * 7.9 + k * 3.3) + 0.18 * Math.sin(t * 13.7 + k * 0.6) + 0.1 * Math.sin(t * 23.3 + k * 5.1);
  return 1 + a * w;
}

export function buildLights({ scene, list, quality, channels, ambient = {} }) {
  // a light slot past the lamps is a light the scene adds of its own (a
  // headlamp): it carries no lamp, so no pattern and no baked shadow
  if (channels) channels.fill(-1, list.length);
  const shadowCount = Math.min(list.length, quality === "low" ? 1 : 2); // (each is a picture more in every surface's shader, and many cards hold only 16)
  const mapSize = quality === "low" ? 1024 : 2048;
  const reach = Math.hypot(WORLD.shadows.w, WORLD.shadows.d);
  const lights = list.map((info, i) => {
    // no light map on the spots: the materials draw the patterns themselves
    // from one shared texture (shadows.js)
    const l = new THREE.SpotLight(0xffffff, 1, 0, 1, 0.5, 2);
    l.shadow.focus = 1;
    l.castShadow = i < shadowCount;
    if (l.castShadow) {
      l.shadow.mapSize.set(mapSize, mapSize);
      l.shadow.bias = -0.0004;
      l.shadow.normalBias = 0.04;
      l.shadow.radius = 2.5;
      l.shadow.autoUpdate = false; // drawn when its lamp or what it holds has changed, and not else
    }
    scene.add(l, l.target);
    return l;
  });
  const hemi = new THREE.HemisphereLight(rgb(ambient.sky ?? [0.6, 0.38, 0.24]), rgb(ambient.ground ?? [0.04, 0.035, 0.03]), ambient.strength ?? 0.04);
  scene.add(hemi);
  const flash = new THREE.DirectionalLight(new THREE.Color(0.75, 0.82, 1.0), 0);
  flash.position.set(-60, 120, -140);
  scene.add(flash, flash.target);

  const flames = list.some((l) => l.flicker > 0), moving = list.some((l) => l.move);
  // the ranking's working space, made once: in a headset the lamps are
  // ranked every frame, and a frame makes nothing
  let assigned = [], beat = false;
  const next = list.map((_, i) => i), weight = new Float64Array(list.length);
  // a stretch of `next` put in the list's order (an insertion sort: ten lamps at most)
  const ascend = (from, to) => {
    for (let i = from + 1; i < to; i++) {
      const v = next[i];
      let j = i - 1;
      for (; j >= from && next[j] > v; j--) next[j + 1] = next[j];
      next[j + 1] = v;
    }
  };
  const apply = (light, info) => {
    light.position.copy(info.pos);
    light.target.position.copy(info.aim);
    light.target.updateMatrixWorld();
    light.color.copy(info.color);
    light.intensity = info.cd * (info.gain ?? 1);
    light.angle = info.angle;
    light.penumbra = info.penumbra;
    light.shadow.camera.userData.moves = !!info.move;
    light.shadow.camera.near = info.mount;
    light.shadow.camera.far = reach;
  };
  return {
    lights,
    hemi,
    flash,
    /** Re-rank the lamps by how much they matter at the visitor's position.
     *  Returns true when the shadow pool changed (the maps that changed hands then redraw). */
    update(camPos) {
      // the lamps by how much they matter here, most first (ties keep the
      // list's order); then the ones that cast shadows, and the rest, each
      // in the list's order
      for (let i = 0; i < list.length; i++) {
        const info = list[i];
        // (a lamp that moves always holds a shadow map: it has no baked one)
        // (and a lamp that is out needs none: between trains the map is the nearest lamp's)
        weight[i] = info.move ? (info.gain === 0 ? 0 : Infinity) : info.cd / (info.pos.distanceToSquared(camPos) + info.pos.y * info.pos.y * 0.33);
        next[i] = i;
      }
      for (let i = 1; i < next.length; i++) {
        const v = next[i];
        let j = i - 1;
        for (; j >= 0 && weight[next[j]] < weight[v]; j--) next[j + 1] = next[j];
        next[j + 1] = v;
      }
      ascend(0, shadowCount);
      ascend(shadowCount, next.length);
      let changed = assigned.length !== next.length;
      for (let k = 0; k < next.length && !changed; k++) changed = next[k] !== assigned[k];
      if (changed) {
        next.forEach((ix, k) => {
          if (ix !== assigned[k]) {
            apply(lights[k], list[ix]);
            if (k < shadowCount) lights[k].shadow.needsUpdate = true;
          }
          if (channels) channels[k] = ix;
        });
        assigned = next.slice();
      }
      return changed;
    },
    shadowCount,
    /** What the clock does to the lamps at time t: the flames' flicker (the
     *  lights carrying a lamp that flickers, and that lamp's colour in the
     *  custom shaders' uniforms, lightU from lightUniforms, so its glare goes
     *  with it), and the lamps that move, everywhere they are read. Returns
     *  true when a shadow map has to be drawn again. */
    flicker(t, lightU) {
      let redraw = false;
      if (moving) {
        for (let i = 0; i < list.length; i++) {
          const info = list[i];
          if (!info.move) continue;
          const at = info.move(t);
          info.pos.set(at.pos[0], at.pos[1], at.pos[2]);
          info.aim.set(at.aim[0], at.aim[1], at.aim[2]);
          info.gain = Math.max(0, at.gain ?? 1);
          if (lightU && i < lightU.uLPos.value.length) {
            lightU.uLPos.value[i].copy(info.pos);
            lightU.uLDir.value[i].subVectors(info.aim, info.pos).normalize();
            lightU.uLCol.value[i].set(info.color.r, info.color.g, info.color.b).multiplyScalar(info.cd * info.gain);
          }
          const k = assigned.indexOf(i);
          if (k >= 0) {
            apply(lights[k], info);
            // (a phone draws the headlight's map every other frame)
            if (k < shadowCount && info.gain > 0 && (quality !== "low" || (beat = !beat))) lights[k].shadow.needsUpdate = redraw = true;
          }
        }
      }
      // (a lamp on a cord: its light swings over what is near; its shadows, a
      // few centimetres out, are not worth drawing again every frame)
      for (let k = 0; k < assigned.length; k++) {
        const info = list[assigned[k]];
        if (info?.dim) lights[k].intensity = info.cd * info.dim(); // (one that can be put out: touch.js)
        if (info?.sway) { const [sx, sz] = swayAt(t); lights[k].position.set(info.pos.x + sx * info.sway, info.pos.y, info.pos.z + sz * info.sway); }
      }
      if (lightU) for (let i = 0; i < Math.min(list.length, lightU.uLCol.value.length); i++) if (list[i].dim) lightU.uLCol.value[i].set(list[i].color.r, list[i].color.g, list[i].color.b).multiplyScalar(list[i].cd * list[i].dim());
      if (!flames) return redraw;
      for (let k = 0; k < assigned.length; k++) {
        const ix = assigned[k], info = list[ix];
        if (info.flicker > 0) lights[k].intensity = info.cd * flameAt(t, ix, info.flicker) * (1 + 0.5 * WIND.uFlare.value) * (info.fire ? 0.12 + 0.88 * WIND.uFire.value : 1);
      }
      const col = lightU?.uLCol.value;
      if (col) for (let i = 0; i < Math.min(list.length, col.length); i++) if (list[i].flicker > 0) col[i].set(list[i].color.r, list[i].color.g, list[i].color.b).multiplyScalar(list[i].cd * flameAt(t, i, list[i].flicker) * (1 + 0.5 * WIND.uFlare.value) * (list[i].fire ? 0.12 + 0.88 * WIND.uFire.value : 1));
      return redraw;
    },
  };
}

/**
 * Uniform arrays for the custom shaders. `shared` is the rig's uniform set:
 * the pattern texture and each lamp's throw go into it too, for the standard
 * materials (shadows.js). pattern(th, az): what a "pools" head throws toward
 * angle th from straight down and azimuth az (see poolsPattern).
 */
export function lightUniforms(list, shared, pattern = poolsPattern([])) {
  const n = Math.min(MAX_VOL_LIGHTS, list.length);
  const pos = [], dir = [], col = [], cone = [], kind = shared.uLKind.value;
  for (let i = 0; i < MAX_VOL_LIGHTS; i++) {
    const l = list[Math.min(i, list.length - 1)];
    pos.push(l.pos.clone());
    dir.push(new THREE.Vector3().subVectors(l.aim, l.pos).normalize());
    col.push(new THREE.Vector3(l.color.r, l.color.g, l.color.b).multiplyScalar(i < n ? l.cd : 0));
    const outer = Math.cos(l.angle), inner = Math.cos(l.angle * (1 - l.penumbra));
    cone.push(new THREE.Vector2(outer, inner));
    kind[i] = THROW[l.throw];
  }
  const pools = list.find((l) => l.throw === "pools");
  const tan = Math.tan(pools ? pools.angle : 1);
  shared.tCookie.value = cookie(tan, pattern);
  shared.uCookieTan.value = tan;
  return {
    tCookie: shared.tCookie,
    uCookieTan: shared.uCookieTan,
    uLKind: shared.uLKind,
    uLCount: { value: n },
    uLPos: { value: pos },
    uLDir: { value: dir },
    uLCol: { value: col },
    uLCone: { value: cone },
  };
}

/** What a fitting throws, for any shader (needs uLKind from its own block). */
export const COOKIE_GLSL = /* glsl */ `
uniform sampler2D tCookie; uniform float uCookieTan;
// The share of its peak a fitting sends along v (from the lamp to the
// surface). f is the way the lamp points, coneCos the cosine of its cone.
float fv_cookie(float kind, vec3 v, vec3 f, float coneCos) {
  if (kind < 0.5) return 1.0;
  if (kind < 1.5) {
    // a head pointing straight down: its pattern, from the shared texture
    // (texel (u, v) lies toward world (-x, z))
    vec2 q = vec2(-v.x, v.z) / max(-v.y, 0.05) / uCookieTan;
    return textureLod(tCookie, q * 0.5 + 0.5, 0.0).r;
  }
  // a rectangular beam, wider across the way it points than up and down it
  // (for one that points straight down: wider along x)
  vec3 r = abs(f.y) > 0.999 ? vec3(1.0, 0.0, 0.0) : normalize(cross(f, vec3(0.0, 1.0, 0.0)));
  vec3 u = cross(r, f);
  float tanA = sqrt(max(1.0 - coneCos * coneCos, 0.0)) / max(coneCos, 1e-3);
  vec2 q = vec2(dot(v, r), dot(v, u)) / max(dot(v, f), 1e-3) / tanA;
  return 0.15 + 0.85 * exp(-(q.x * q.x * 1.6 + q.y * q.y * 3.2));
}
`;

export const LIGHT_GLSL = /* glsl */ `
#define FV_MAXL ${MAX_VOL_LIGHTS}
uniform int uLCount;
uniform vec3 uLPos[FV_MAXL];
uniform vec3 uLDir[FV_MAXL];
uniform vec3 uLCol[FV_MAXL];
uniform vec2 uLCone[FV_MAXL];
uniform float uLKind[FV_MAXL];
${COOKIE_GLSL}
// irradiance-like term from lamp i at point p, and the direction to it
vec3 fv_lightAt(int i, vec3 p, out vec3 toL) {
  vec3 d = uLPos[i] - p;
  float d2 = max(dot(d, d), 1.0);
  toL = d * inversesqrt(d2);
  float c = dot(-toL, uLDir[i]);
  float spot = smoothstep(uLCone[i].x, uLCone[i].y, c);
  // the same pattern the standard materials draw, looked up the same way
  if (spot > 0.0 && uLKind[i] > 0.5) spot *= fv_cookie(uLKind[i], -toL, uLDir[i], uLCone[i].x);
  return uLCol[i] * spot / d2;
}
float fv_hg(float cosT, float g) {
  float g2 = g * g;
  return (1.0 - g2) / (12.566 * pow(max(1.0 + g2 - 2.0 * g * cosT, 1e-4), 1.5));
}
`;

// ---------------------------------------------------------------- glare
// The glare of each lamp head as the camera sees it. A flood is blinding
// from inside its beam and only a dull lens from outside it, so each head
// gets a soft camera-facing glow whose strength is the lamp's own pattern
// (cone and throw) toward the camera. Standing in a pool, the head above
// blazes and smears into bloom and stars; walking out of it, it dims. In the
// ground mirror the same rule gives the right brightness to each reflection.
export function buildGlare({ scene, lightU, list, tFvAir, uFvProjInv = { value: new THREE.Matrix4() } }) {
  const count = Math.min(list.length, MAX_VOL_LIGHTS);
  const base = new THREE.PlaneGeometry(1, 1);
  const geo = new THREE.InstancedBufferGeometry();
  geo.index = base.index;
  geo.setAttribute("position", base.getAttribute("position"));
  const ix = new Float32Array(count * 2);
  for (let i = 0; i < count; i++) {
    ix[i * 2] = i;
    ix[i * 2 + 1] = list[i].glare === false ? -1 : list[i].head * 1.6; // the glow's size, from the head's (under 0: none)
  }
  geo.setAttribute("aLight", new THREE.InstancedBufferAttribute(ix, 2));
  geo.instanceCount = count;
  const mat = new THREE.ShaderMaterial({
    uniforms: { ...lightU, uGain: { value: 0.16 }, tFvAir, uFvProjInv },
    vertexShader: /* glsl */ `
${LIGHT_GLSL}
${VR_VERT}
attribute vec2 aLight;
uniform float uGain;
varying vec2 vQ; varying vec3 vC;
void main() {
  int i = int(aLight.x + 0.5);
  vQ = vec2(0.0);
  vC = vec3(0.0);
  if (aLight.y < 0.0) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    return;
  }
  vec3 c = uLPos[i];
  vec3 d = c - cameraPosition;
  // never smaller than a few pixels: a glow under a pixel wide would flash
  // as the frames shift (its light is the same, spread over the larger disc)
  float size = max(aLight.y, length(d) * 0.012);
  // intensity toward the camera, without the distance falloff (the sprite's
  // size in the image already shrinks with distance)
  vec3 toL;
  vec3 e = fv_lightAt(i, cameraPosition, toL);
  vC = e * max(dot(d, d), 1.0) * uGain / (size * size);
  // pulled a little toward the camera so the head's own housing never hides it
  vec3 p = c - normalize(d) * size * 0.4;
  vec3 view = normalize(p - cameraPosition);
  vec3 right = normalize(cross(view, vec3(0.0, 1.0, 0.0)));
  vec3 up = cross(right, view);
  p += (right * position.x + up * position.y) * size;
  vQ = position.xy * 2.0;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
  ${VR_VERT_END}
}`,
    fragmentShader: /* glsl */ `
varying vec2 vQ; varying vec3 vC;
${VR_FRAG}
void main() {
  float r2 = dot(vQ, vQ);
  float g = exp(-r2 * 9.0) + 0.06 * exp(-r2 * 2.2);
  g *= 1.0 - smoothstep(0.8, 1.0, r2);
  // (alpha stays as it was: the scene's alpha counts lit glass, see post.js)
  gl_FragColor = vec4(vC * g, 0.0);
  ${VR_LIGHT}
  ${VR_ADD}
  #include <colorspace_fragment>
}`,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    premultipliedAlpha: true,
    fog: false,
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = 3;
  scene.add(mesh);
  return { mesh };
}

/**
 * Open fires (a fire basket, a brazier, a forge's coals): the flames over
 * each, marched through a box over the fire in the fragment shader, all in
 * one draw. fires: [{ x, y, z (the top of the bed), r (its radius), h (how
 * tall the flames stand) }]. A flame is light and nothing else: it adds to
 * what is behind it. Its body rises in tongues off the bed, licked up by the
 * turbulence (noise carried upward faster than the flame climbs), leans a
 * little with the wind, and cools from a yellow-white root through orange to
 * a dull red where its tips tear off. Its brightness (PLACE.flames) is set
 * apart from its lamp's: a few hundred cd/m2 already blows its root to white
 * on a camera exposed for the stone it lights, while the lamp of a basket of
 * burning logs is a few hundred candela (at tens, a candle's worth, a yard of
 * them was a black hole under walls a lava moat lit).
 */
export function buildFlames({ scene, uniforms, fires, radiance = 420 }) {
  if (!fires?.length) return null;
  const parts = fires.map((f, i) => {
    const w = f.r * 2.7, hh = f.h * 1.6;
    const g = new THREE.BoxGeometry(w, hh, w);
    g.translate(f.x, f.y + hh / 2 - 0.02, f.z);
    const n = g.attributes.position.count;
    const a = new Float32Array(n * 4), b = new Float32Array(n * 4);
    for (let k = 0; k < n; k++) {
      a.set([f.x, f.y, f.z, f.r], k * 4);
      b.set([f.h, i * 7.31 + 1.7, w / 2, hh], k * 4);
    }
    g.setAttribute("aFire", new THREE.BufferAttribute(a, 4));
    g.setAttribute("aFire2", new THREE.BufferAttribute(b, 4));
    g.setAttribute("aGain", new THREE.BufferAttribute(new Float32Array(n).fill(f.gain ?? 1), 1)); // (a fire in a lit room is seen by an eye set for the room)
    return g;
  });
  const geo = mergeBoxes(parts);
  const mat = new THREE.ShaderMaterial({
    uniforms: { uTime: uniforms.uTime, uWind: WIND.uLean, uFlare: WIND.uFlare, uFire: WIND.uFire, uHearth: TOUCH.uHearth, uRad: { value: radiance }, tFvAir: uniforms.tFvAir, uFvProjInv: uniforms.uFvProjInv },
    vertexShader: /* glsl */ `
${VR_VERT}
attribute vec4 aFire; attribute vec4 aFire2; attribute float aGain; varying float vG;
varying vec3 vWp; varying vec4 vF; varying vec4 vF2;
void main() {
  vF = aFire; vF2 = aFire2; vG = aGain;
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWp = wp.xyz;
  gl_Position = projectionMatrix * viewMatrix * wp;
  ${VR_VERT_END}
}`,
    fragmentShader: /* glsl */ `
${NOISE}
${VR_FRAG}
uniform float uTime; uniform vec2 uWind; uniform float uRad, uFlare, uFire, uHearth; varying float vG;
varying vec3 vWp; varying vec4 vF; varying vec4 vF2;
// how high the flames stand over a spot of the bed: tongues that wander,
// split, run together and die, each patch of them on its own beat
float fl_top(vec2 q, float t, float seed) {
  float a = fv_noise3(vec3(q * 2.3 + seed, t * 1.25)), b = fv_noise3(vec3(q * 5.1 - seed, t * 2.1));
  float e = length(q), h = max(0.0, 2.35 * a * a * (0.55 + 0.9 * b) - 0.13 + 0.12 * b) * (1.0 - smoothstep(0.3, 1.0, e)) * 1.36;
  return h - 0.5 * max(0.0, h - 0.8); // (no tongue runs up into a needle)
}
float fl_skin(float x) { return smoothstep(0.0, 0.10, x) * (1.0 - 0.86 * smoothstep(0.14, 0.7, x)); }
void main() {
  if (vF2.y > 3.0 && uHearth < 0.02) discard; // (the one in the house is out)
  vec3 base = vF.xyz; float r = vF.w, h = vF2.x, seed = vF2.y, hw = vF2.z, hh = vF2.w;
  vec3 ro = cameraPosition, rd = normalize(vWp - cameraPosition);
  // where the sight line runs through this fire's box, and through the round of its bed
  vec3 bmin = base + vec3(-hw, -0.02, -hw), bmax = base + vec3(hw, hh - 0.02, hw);
  vec3 inv = 1.0 / rd, ta = (bmin - ro) * inv, tb = (bmax - ro) * inv;
  vec3 t0v = min(ta, tb), t1v = max(ta, tb);
  float t0 = max(max(max(t0v.x, t0v.y), t0v.z), 0.0), t1 = min(min(t1v.x, t1v.y), t1v.z);
  { vec2 o = ro.xz - base.xz; float a = dot(rd.xz, rd.xz), b = dot(o, rd.xz), R = r * 1.28, c = dot(o, o) - R * R, d = b * b - a * c; if (a > 1e-4) { if (d <= 0.0) discard; d = sqrt(d); t0 = max(t0, (-b - d) / a); t1 = min(t1, (-b + d) / a); } }
  if (t1 <= t0) discard;
  const int N = 24;
  float dt = (t1 - t0) / float(N);
  float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uTime * 7.31) * 0.5 + 0.25;
  float mine = seed < 3.0 ? uFire : uHearth, sway = (seed < 3.0 ? 1.0 + 0.45 * uFlare : 1.0) * mine; r *= 0.6 + 0.4 * min(mine, 1.1);
  vec3 sum = vec3(0.0); float was = -1.0;
  for (int k = 0; k < N; k++) {
    vec3 p = ro + rd * (t0 + (float(k) + j) * dt) - base;
    float y = p.y / h, last = was; was = -1.0; if (y < -0.02 || y > 1.7) continue;
    vec2 q = p.xz / r;
    // the draught draws them together as they climb, and rolls them: slow
    // folds low down, quicker and wider ones the higher they get
    float up = max(y, 0.0); q *= 1.0 + 0.85 * up * up; q -= uWind * 0.12 * up * up * h / r;
    vec3 a = vec3(q * 1.15, y * 1.9 - uTime * 1.9) + seed, b = vec3(q * 2.9, y * 4.3 - uTime * 3.7) - seed;
    vec2 roll = vec2(fv_noise3(a), fv_noise3(a.yxz + 17.3)) - 0.5, lick = vec2(fv_noise3(b), fv_noise3(b.yxz + 9.1)) - 0.5;
    q += (roll * 1.15 + lick * 0.42) * smoothstep(0.0, 0.9, up) * (0.55 + 0.6 * up);
    float top = fl_top(q, uTime, seed) * sway; if (top < 0.03) continue;
    float v = up / top, in_ = max(1.0 - v, -1.0); was = in_; if (max(in_, last) <= 0.0) continue; v = min(v, 1.0);
    // burning gas is a skin round gas not yet lit: bright where the skin is
    // seen edge on, thinner inside and low down; threads of it run upward
    // (the skin is thinner than a step: taken over the whole step, or it falls into dots)
    float skin = 0.25 * (fl_skin(mix(last, in_, 0.125)) + fl_skin(mix(last, in_, 0.375)) + fl_skin(mix(last, in_, 0.625)) + fl_skin(mix(last, in_, 0.875))), thread = fv_noise3(vec3(q * 7.5, y * 1.5 - uTime * 2.6) + seed);
    float e = skin * (0.25 + 1.7 * thread * thread) * smoothstep(0.05, 0.36, y + 0.12 * lick.x) * smoothstep(hh - 0.03, hh * 0.72, p.y);
    float T = clamp(1.12 - 0.62 * y - 0.5 * v * v + 0.5 * (thread - 0.5), 0.0, 1.0);
    vec3 c = mix(vec3(0.85, 0.09, 0.004), vec3(1.0, 0.235, 0.017), smoothstep(0.05, 0.45, T)); c = mix(c, vec3(1.0, 0.41, 0.062), smoothstep(0.5, 1.0, T));
    sum += c * e * (0.35 + 1.9 * T * T) * dt / r;
    sum += vec3(0.002, 0.007, 0.034) * smoothstep(0.2, 0.05, y) * smoothstep(0.0, 0.07, y) * skin * 0.14 * dt / r; // (blue at its foot, where it burns clean)
  }
  sum *= 1.9;
  gl_FragColor = vec4(sum * 0.4 * uRad * vG, 0.0);
  ${VR_LIGHT}
  ${VR_ADD}
  #include <colorspace_fragment>
}`,
    transparent: true,
    premultipliedAlpha: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    fog: false,
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = 3;
  mesh.name = "flames";
  scene.add(mesh);
  return { mesh };
}

// boxes with the same attributes, as one geometry
function mergeBoxes(list) {
  const out = new THREE.BufferGeometry();
  for (const name of ["position", "aFire", "aFire2", "aGain"]) {
    const size = list[0].attributes[name].itemSize, n = list.reduce((a, g) => a + g.attributes[name].count, 0);
    const arr = new Float32Array(n * size);
    let at = 0;
    for (const g of list) (arr.set(g.attributes[name].array, at), (at += g.attributes[name].array.length));
    out.setAttribute(name, new THREE.BufferAttribute(arr, size));
  }
  const idx = [];
  let base = 0;
  for (const g of list) {
    for (const i of g.index.array) idx.push(i + base);
    base += g.attributes.position.count;
  }
  out.setIndex(idx);
  return out;
}
