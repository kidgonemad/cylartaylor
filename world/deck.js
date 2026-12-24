// Cylar Taylor's cabin (kidgonemad/cylartaylor): the record player by the
// hearth, how it is put together and how it moves. Its shapes come out of
// Blender (bake/blend/player.py, models/player.glb) at rest; here are the
// lengths both sides share, the turns that carry the needle to a groove, what
// a record looks like, and the smoked cover. record.js says what moves when,
// house.js lights it. Everything in the room's metres.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { FINE } from "./tex.js";

const M4 = () => new THREE.Matrix4();
/** at: the spindle (x, z). plate: the mat's top. thick: from record to record
 *  in a stack. ledge: the spindle's fingers, on which the waiting ones lie.
 *  pivot: where the arm turns; reach, drop: the needle from there, out and
 *  down. first, last: the grooves' radii. */
export const TURN = {
  at: [-3.15, -8.815], plate: 1.007, thick: 0.0034, ledge: 1.073, pivot: [-2.97, 1.037, -8.9033], reach: 0.2195, drop: 0.0195, first: 0.1455, last: 0.0625, restR: 0.205, restTip: 1.0205, face: 0.0009,
  cue: [-2.926, 0.9852, -8.822], meters: [[-2.513, 0.5647, -8.701], [-2.429, 0.5647, -8.701]], parts: 9,
  uMove: { value: Array.from({ length: 9 }, M4) }, uRec: { value: Array.from({ length: 5 }, () => new THREE.Vector2()) }, uSong: { value: [0, 1, 2, 3, 4] },
};
const [PX, PY, PZ] = TURN.pivot, L = TURN.reach, H = TURN.drop, DX = TURN.at[0] - PX, DZ = TURN.at[1] - PZ, D = Math.hypot(DX, DZ), TO = Math.atan2(DZ, DX);
/** The arm's tilt that brings the needle to height y. */
export const tilt = (y) => Math.asin((y - PY) / Math.hypot(L, H)) + Math.atan2(H, L);
/** How far round from the spindle the arm stands when its needle, at height y, is r metres from the spindle's middle. */
export const armAt = (r, y) => { const a = tilt(y), q = L * Math.cos(a) + H * Math.sin(a); return Math.acos(Math.max(-1, Math.min(1, (D * D + q * q - r * r) / (2 * D * q)))); };
/** Built with the arm level, this far round. */
TURN.rest = armAt(TURN.restR, PY - H);
/** The grooves' height on the uppermost of n records. */
export const surface = (n) => TURN.plate + (n - 0.5) * TURN.thick + TURN.face;
const E = [Math.cos(TO - TURN.rest), Math.sin(TO - TURN.rest)], AXIS = new THREE.Vector3(-E[1], 0, E[0]);
/** The needle's point as built. */
export const TIP = new THREE.Vector3(PX + E[0] * L, PY - H, PZ + E[1] * L);

const m = M4(), back = M4(), Y = new THREE.Vector3(0, 1, 0), X = new THREE.Vector3(1, 0, 0), Z = new THREE.Vector3(0, 0, 1);
const about = (out, [x, y, z], ...turns) => { out.makeTranslation(x, y, z); for (const [axis, a] of turns) out.multiply(m.makeRotationAxis(axis, a)); return out.multiply(back.makeTranslation(-x, -y, -z)); };
/** How high record k then stands over its place on the plate, m of them being down: on the fingers, under and over the others. */
export const waits = (k, m) => TURN.ledge - TURN.plate - m * TURN.thick;
/** Everything where it now is. arm: how far round (armAt), tip: the needle's height, spin: how far the platter has turned
 *  (clockwise from above), over: how far the arm over the waiting records stands from where it was built, cue: 0 down, 1 up,
 *  vu: the two meters, in decibels. */
export function pose({ arm, tip, spin, over, cue, vu }) {
  const u = TURN.uMove.value, turn = arm - TURN.rest, a = tilt(tip);
  about(u[1], [TURN.at[0], 0, TURN.at[1]], [Y, -spin]);
  about(u[2], TURN.pivot, [Y, turn]);
  about(u[3], TURN.pivot, [Y, turn], [AXIS, a]);
  u[4].makeTranslation(0, over, 0);
  about(u[5], TURN.cue, [X, -0.55 * cue]);
  u[6].makeTranslation(0, -0.0016 + (0.0022 + 0.046 * Math.sin(a)) * cue, 0);
  for (const k of [0, 1]) about(u[7 + k], TURN.meters[k], [Z, -swing(vu[k])]);
}
// the meters' scale as it is printed (bake/blend/player.py): decibels, degrees
const MARKS = [[-40, -50], [-20, -46], [-10, -29], [-7, -20], [-5, -11], [-3, -1], [-1, 11], [0, 18], [1, 26], [2, 35], [3, 45], [6, 49]];
function swing(db) { let i = 1; while (i < MARKS.length - 1 && db > MARKS[i][0]) i++; const [a, x] = MARKS[i - 1], [b, y] = MARKS[i]; return (x + (y - x) * Math.max(0, Math.min(1, (db - a) / (b - a)))) * Math.PI / 180; }

/** The file's shapes as one: aPart says which part a corner moves with, how much of a metal it is, how much it glows. The cover comes apart. */
export function playerShape(shapes) {
  const parts = [];
  for (const [name, { geo }] of Object.entries(shapes)) {
    const k = /^part(\d)/.exec(name); if (!k) continue;
    const c = geo.attributes.color, a = new Float32Array(c.count * 3); for (let i = 0; i < c.count; i++) a.set([+k[1], c.getW(i), c.getX(i)], i * 3);
    geo.deleteAttribute("color"); geo.setAttribute("aPart", new THREE.BufferAttribute(a, 3)); parts.push(geo);
  }
  return { player: { geo: mergeGeometries(parts), sheet: "player" } };
}

/** One record, lying where it lies when it is the k-th on the plate: a raised label, the grooves a little lower, a bead round the edge, the hole. */
export function disc(k) {
  const half = [[0.0036, 0.0011], [0.0039, 0.0015], [0.0162, 0.0016], [0.0166, 0.0013], [0.0171, 0.0016], [0.0503, 0.0015], [0.0528, TURN.face], [0.1462, TURN.face], [0.1482, 0.0014], [0.1500, 0.00135], [0.1507, 0.0007]];
  const pts = [...half.map(([r, y]) => [r, -y]), [0.1509, 0], ...half.slice().reverse(), [0.0036, -0.0011]].map(([r, y]) => new THREE.Vector2(r, y));
  return new THREE.LatheGeometry(pts, FINE ? 128 : 80).translate(TURN.at[0], TURN.plate + (k + 0.5) * TURN.thick, TURN.at[1]);
}
/** What a record looks like: fvDisc (r, how far round on the record itself, which song, a dot's width) -> x: how grooved (0 the smooth rings between songs), y: its loud and quiet turns, z: dust and hairs on it. */
export const DISC_GLSL = `
float fvDh(float x){ return fract(sin(x*127.1)*43758.5453); }
float fvDn(float x){ float i = floor(x), f = x - i; return mix(fvDh(i), fvDh(i + 1.), f*f*(3. - 2.*f)); }
vec3 fvDisc(float r, float a, float song, float px){
  float g = smoothstep(.0622 - px, .0628 + px, r)*(1. - smoothstep(.1452 - px, .1458 + px, r)), t = (r - .0625)/.083;
  // the smooth rings between the songs, no two sides alike; the run-in and the run-out each one long turn
  for (int i = 1; i < 5; i++) { float at = (float(i) + .5*(fvDh(song*7. + float(i)) - .5))/5.; g *= 1. - .92*smoothstep(.0075 + px*12., .0045, abs(t - at))*min(1., .0008/px); }
  float turn = a/6.28318, lead = r > .1455 ? fract((r - .1455)/.0011 - turn) : fract((r - .0525)/.0034 - turn), w = r > .1455 ? .0011 : .0034;
  g = max(g, (1. - smoothstep(.00012 + px*.6, .00022 + px*1.2, abs(lead - .5)*w))*.8*min(1., .0004/px)*step(.0528, r)*step(r, .1466)*(1. - g));
  float fine = min(1., .0004/px), loud = .62 + .38*fvDn(t*37. + song*11.) + .22*(fvDn(t*160. + song*5.) - .5)*min(1., .0012/px) + .3*(fvDn(r*9000.) - .5)*fine;
  // dust and hairs, thickest where nobody has played it lately; a thumb's mark at the edge
  vec2 p = vec2(cos(a), sin(a))*r/.0041, c = floor(p), q = fract(p) - .5; float h = fvDh(dot(c, vec2(1.7, 9.3)) + song), h2 = fvDh(h*91.); vec2 o = q - (vec2(h2, fvDh(h2*37.)) - .5)*.7;
  float ha = h*6.28, along = o.x*cos(ha) + o.y*sin(ha) , off = o.y*cos(ha) - o.x*sin(ha) + (h2 > .55 ? .9*along*along : 0.), pw = px/.0041;
  float dust = step(.90, h)*(h2 > .55 ? (1. - smoothstep(.008, .016 + pw, abs(off)))*step(abs(along), .33) : 1. - smoothstep(.012 + .03*h2, .03 + .03*h2 + pw, length(o)))*min(1., .035/pw);
  return vec3(g, loud, dust); }`;

/** The smoked cover, standing open: what is behind it dimmed, the room and the lamps in it, hairlines, dust on its back, a hand's marks along its edge. head: house.js's light. */
export function smoked({ head, uniforms, NL }) {
  return new THREE.ShaderMaterial({ uniforms, transparent: true, depthWrite: false, side: THREE.DoubleSide, premultipliedAlpha: true, blending: THREE.NormalBlending,
    vertexShader: "varying vec3 vW, vN; varying vec2 vU; void main(){ vW = position; vN = normal; vU = uv; gl_Position = projectionMatrix*viewMatrix*vec4(position, 1.); }",
    fragmentShader: `uniform float uTime, uGain; varying vec3 vW, vN; varying vec2 vU; ${head}
float cn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); vec4 h = fract(sin(vec4(dot(i,vec2(12.9,78.2)), dot(i+vec2(1.,0.),vec2(12.9,78.2)), dot(i+vec2(0.,1.),vec2(12.9,78.2)), dot(i+1.,vec2(12.9,78.2))))*4375.5); return mix(mix(h.x,h.y,f.x), mix(h.z,h.w,f.x), f.y); }
void main(){
  vec3 v = normalize(cameraPosition - vW), n = normalize(vN); if (dot(n, v) < 0.) n = -n; bool top = abs(vN.y) < .75 && abs(vN.x) < .3 && vN.z < 0.;
  float cs = max(dot(n, v), 0.), fr = .045 + .955*pow(1. - cs, 5.); vec3 r = reflect(-v, n);
  float w = max(fwidth(vU.x), fwidth(vU.y))*.33, cloud = cn(vU*7.) * .6 + cn(vU*23.)*.4, hand = smoothstep(.72, .98, vU.y)*smoothstep(.5, .75, cn(vU*vec2(19., 26.)));
  // hairlines, in every direction but most the way a cloth goes: they catch a lamp's light round its mirror image
  float hair = 0.; for (int i = 0; i < 5; i++) { float a = float(i)*1.3 + .4*float(i*i); vec2 q = mat2(cos(a), sin(a), -sin(a), cos(a))*vU*vec2(1., 34. + 9.*float(i)); hair += smoothstep(.80, .95, cn(q*vec2(3., 6.) + float(i)*17.)); } hair *= min(1., .0006/max(w, 1e-5));
  vec3 c = fvRoom(vW, r, 1.1 + 2.*cloud)*fr*.8, lit = vec3(0.);
  for (int i = 0; i < ${NL}; i++) { vec3 d = LP[i] - vW; float l2 = dot(d, d); d /= sqrt(l2); float s = max(dot(r, d), 0.); vec3 e = LC[i]/(l2 + .3); lit += e*(.35 + .65*abs(dot(n, d))); c += e*(fr*22.*pow(s, 420.) + (.05 + .5*hair + .25*hand)*fr*2.2*pow(s, 26.)); }
  float dust = clamp((top ? .07 : .02)*(.4 + cloud) + .05*hand + .10*smoothstep(.06, .0, vU.y)*cloud, 0., .4); vec2 cell = floor(vU*95.); float h = fract(sin(dot(cell, vec2(12.9898, 78.233)))*43758.5453), h2 = fract(h*917.3); float speck = step(.955, h)*(1. - smoothstep(.04 + .05*h2, .09 + .05*h2 + w*290., length(fract(vU*95.) - .2 - .6*vec2(h2, fract(h2*71.)))))*min(1., .0009/max(w, 1e-5)); dust += (top ? .14 : 0.)*speck;
  gl_FragColor = vec4((c + vec3(.34, .29, .22)*lit*dust*.36)*uGain, clamp(mix(.44, .60, 1. - cs) + dust*.4, 0., 1.));
  #include <colorspace_fragment>
}` });
}

// (as it stands before anything has played, and for a still picture)
TURN.uRec.value.forEach((v, k) => v.set(k ? waits(k, 1) : 0, k * 1.9));
pose({ arm: TURN.rest, tip: TURN.restTip, spin: 0, over: 0, cue: 0, vu: [-40, -40] });
