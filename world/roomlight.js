// The lamps' and the hearth's own light in the room, at every pixel and with
// real shadows. Nothing in the room that casts one ever moves, so each lamp
// looks round itself once, when the page starts, and what it sees (how far the
// nearest thing is, whichever way) is kept: six squares side by side in one
// picture, a whole sphere folded flat into each. A point in the room then asks
// every lamp whether it is in its sight; the farther a thing stands before what
// it shades, the softer its edge, by the size of the lamp. The fire leans and
// so do its shadows.
//
// LAMP: p where, k how strong, r how big; clear: how near its own fitting ends;
// throw [cos below, cos above, through the shade]: a linen shade lets less out
// at its side than past its rims.
import * as THREE from "three";
import { FINE } from "./surface.js";

const TILE = FINE ? 1024 : 512, COLS = 3, ROWS = 2;
export const LAMPLIGHT = new URLSearchParams(location.search).get("lamps") !== "0"; // (lookdev: ?lamps=0, the light laid on at the corners)
export const ROOMLIGHT = { tLampD: { value: null }, uTurn: { value: 0 } }; // (uTurn: which way a pixel looks first, another way at every draw, post.js: the build-up makes one soft shadow of them)

/** GLSL: vec2 fvDirect(p, n0, n): the lamps' light on a face at p and the fire's; fvSv[i]: how much of lamp i is seen from there. After LP, uTime. */
export const lampSight = (lamps) => {
  const N = lamps.length, f = (v) => Number(v).toFixed(4);
  return `uniform highp sampler2D tLampD; uniform float uTurn; float fvSv[${N}];
const vec3 LK[${N}] = vec3[${N}](${lamps.map((L) => `vec3(${f(L.k)}, ${f(L.r)}, ${f(L.throw?.[2] ?? 1)})`).join(", ")});
const vec2 LT[${N}] = vec2[${N}](${lamps.map((L) => `vec2(${f(L.throw?.[0] ?? 2)}, ${f(L.throw?.[1] ?? 2)})`).join(", ")});
float fvSees(int i, vec3 d){ d /= abs(d.x) + abs(d.y) + abs(d.z); vec2 o = d.y >= 0. ? d.xz : (1. - abs(d.zx))*vec2(d.x >= 0. ? 1. : -1., d.z >= 0. ? 1. : -1.);
  vec2 q = clamp((o*.5 + .5)*${TILE.toFixed(1)}, .5, ${(TILE - 0.5).toFixed(1)}) + vec2(i - (i/${COLS})*${COLS}, i/${COLS})*${TILE.toFixed(1)}; return texelFetch(tLampD, ivec2(q), 0).r; }
// (each look off to the side is held against where the face's own plane lies that way: no margin is needed, and a shadow starts where the thing stands)
float fvClear(int i, vec3 q, vec3 n, float pn, float bias, out float s){ s = fvSees(i, q); float qn = dot(q, n); return qn > -1e-4 ? 1. : step(length(q)*pn/qn - bias, s); }
float fvSeen(int i, vec3 p, vec3 n, vec3 lean){
  vec3 d = p - LP[i]; float l = length(d), bias = .006 + ${FINE ? ".0055" : ".008"}*l, pn = dot(d, n), s; vec3 t = normalize(cross(d, abs(d.y) < .9*l ? vec3(0., 1., 0.) : vec3(1., 0., 0.))), b = cross(d/l, t);
  float a = 6.2832*fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)) + .37*float(i)) + uTurn), far = 0., hits = 0., seen = 0.;
  // what stands between, and how near the lamp
  for (int k = 0; k < ${FINE ? 6 : 3}; k++) { float r = sqrt((float(k) + .5)/${FINE ? "6." : "3."})*LK[i].y, h = a + float(k)*2.39996; if (fvClear(i, d + (t*cos(h) + b*sin(h))*r*1.4 + lean, n, pn, bias, s) < .5) { far += s; hits++; } }
  if (hits < .5) return 1.;
  float k1 = clamp(l/(far/hits) - 1., .02, 2.); // (how a step across the lamp's face shifts the line where the thing stands, seen from the lamp's middle and carried on to p)
  for (int k = 0; k < ${FINE ? 10 : 5}; k++) { float r = sqrt((float(k) + .5)/${FINE ? "10." : "5."})*LK[i].y, h = a + 1.3 + float(k)*2.39996; seen += fvClear(i, d + ((t*cos(h) + b*sin(h))*r + lean)*k1, n, pn, bias, s); }
  return seen*${FINE ? ".1" : ".2"}; }
vec2 fvDirect(vec3 p, vec3 n0, vec3 n){ vec2 e = vec2(0.);
  for (int i = 0; i < ${N}; i++) { fvSv[i] = 0.; vec3 lean = i == ${N - 1} ? vec3(.05*sin(uTime*5.1) + .03*sin(uTime*11.3), .04*sin(uTime*8.7), .03*sin(uTime*6.3)) : vec3(0.);
    vec3 d = LP[i] + lean - p; float l2 = dot(d, d), l = sqrt(l2), g = dot(n0, d)/l; if (g <= 0.) continue;
    float y = d.y/l, shade = mix(LK[i].z, 1., min(1., smoothstep(LT[i].x - .07, LT[i].x + .07, y) + smoothstep(LT[i].y - .07, LT[i].y + .07, -y)));
    float w = uLamp[i]*LK[i].x*shade*min(max(dot(n, d)/l, 0.), g*2.2 + .1)/(l2 + .08); if (w < ${FINE ? ".0015" : ".006"}) { fvSv[i] = shade; continue; }
    float s = fvSeen(i, p + n0*(.003 + ${FINE ? ".004" : ".007"}*l*sqrt(1. - g*g)), n0, lean)*smoothstep(0., .06, g); fvSv[i] = s*shade; w = min(w*s, 3.5);
    if (i == ${N - 1}) e.y += w; else e.x += w; }
  return e; }`;
};

/** Every lamp's look round, taken once. things: what stands in the room (its meshes, already where they stand). */
export function lookRound(renderer, things, lamps) { for (const _ of looking(renderer, things, lamps)); }
/** The same, a lamp at a time: whoever goes through it may wait in between. */
export function* looking(renderer, things, lamps) {
  if (!LAMPLIGHT) return;
  const opt = { type: THREE.HalfFloatType, format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false };
  const cube = new THREE.WebGLCubeRenderTarget(TILE, opt), flat = new THREE.WebGLRenderTarget(TILE * COLS, TILE * ROWS, { ...opt, depthBuffer: false }), rig = new THREE.CubeCamera(0.03, 30, cube);
  const far = new THREE.ShaderMaterial({ uniforms: { uL: { value: new THREE.Vector4() } }, side: THREE.DoubleSide, vertexShader: "varying vec3 vP; void main(){ vec4 w = modelMatrix*vec4(position, 1.); vP = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }",
    fragmentShader: "uniform vec4 uL; varying vec3 vP; void main(){ float d = distance(vP, uL.xyz); if (d < uL.w) discard; gl_FragColor = vec4(d, 0., 0., 1.); }" });
  const fold = new THREE.ShaderMaterial({ uniforms: { tC: { value: cube.texture } }, depthTest: false, depthWrite: false, vertexShader: "varying vec2 vU; void main(){ vU = uv*2. - 1.; gl_Position = vec4(position.xy, 0., 1.); }",
    fragmentShader: "uniform samplerCube tC; varying vec2 vU; void main(){ vec3 d = vec3(vU.x, 1. - abs(vU.x) - abs(vU.y), vU.y); if (d.y < 0.) d.xz = (1. - abs(d.zx))*vec2(d.x >= 0. ? 1. : -1., d.z >= 0. ? 1. : -1.); gl_FragColor = vec4(textureLod(tC, d, 0.).r, 0., 0., 1.); }" });
  const room = new THREE.Scene(), quad = new THREE.Scene(), color = new THREE.Color(60, 60, 60), eye = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), was = [renderer.autoClear, renderer.toneMapping, renderer.getRenderTarget()], clear = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
  const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), fold); m.frustumCulled = false; quad.add(m);
  room.children = things; room.overrideMaterial = far;
  for (const [i, L] of lamps.entries()) {
    renderer.toneMapping = THREE.NoToneMapping; renderer.setClearColor(color, 1);
    renderer.autoClear = true; rig.position.set(...L.p); far.uniforms.uL.value.set(...L.p, L.clear ?? 0.25); rig.update(renderer, room);
    flat.viewport.set((i % COLS) * TILE, Math.floor(i / COLS) * TILE, TILE, TILE); flat.scissor.copy(flat.viewport); flat.scissorTest = true;
    renderer.setRenderTarget(flat); renderer.autoClear = false; renderer.render(quad, eye);
    renderer.autoClear = was[0]; renderer.toneMapping = was[1]; renderer.setRenderTarget(was[2]); renderer.setClearColor(clear, alpha);
    yield;
  }
  cube.dispose(); far.dispose(); fold.dispose(); m.geometry.dispose();
  ROOMLIGHT.tLampD.value = flat.texture;
}
