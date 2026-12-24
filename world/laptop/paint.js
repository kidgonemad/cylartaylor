// (c) 2026 DVERSO STUDIO S.R.L. All rights reserved. Used with permission
// (NOTICE). The painter of their desktop: every shape is a rectangle that a
// shader rounds, shades, letters or bends; here in GLSL, for WebGL.
import * as THREE from "three";

export const hex = (e) => { const t = parseInt(e.slice(1), 16); return e.length > 7 ? [(t >>> 24) / 255, ((t >> 16) & 255) / 255, ((t >> 8) & 255) / 255, (t & 255) / 255] : [(t >> 16) / 255, ((t >> 8) & 255) / 255, (t & 255) / 255, 1]; };
const rgb = (e) => `vec3(${hex(e).slice(0, 3).map((v) => v.toFixed(4)).join(",")})`;
// the colours round a disc, and across its hub
const ROUND = [[0, "#EEF1F3"], [0.05, "#C3CBD1"], [0.1, "#F4E7A8"], [0.135, "#F3A9C6"], [0.17, "#A9B9F2"], [0.205, "#A8E6C8"], [0.25, "#F7F9FA"], [0.36, "#9FA8AF"], [0.47, "#E4E8EB"], [0.53, "#C3CBD1"], [0.6, "#A8E6C8"], [0.635, "#A9B9F2"], [0.67, "#F3A9C6"], [0.705, "#F4E7A8"], [0.75, "#F7F9FA"], [0.87, "#99A2A9"], [1, "#EEF1F3"]];
const HUB = [[0, "#FAFBFC"], [0.45, "#AEB6BC"], [0.6, "#E8ECEE"], [1, "#8E979E"]];
const ramp = (name, L) => `vec3 ${name}(float u){ vec3 c = ${rgb(L[0][1])}; ${L.slice(1).map(([at, c], i) => `c = mix(c, ${rgb(c)}, clamp((u - ${L[i][0].toFixed(4)})/${(at - L[i][0]).toFixed(4)}, 0., 1.));`).join(" ")} return c; }`;

const VERT = `
in vec4 aRect, aBasis, aShape, aForm, aUv, aTop, aBottom, aWarp, aAim;
out vec2 vK, vR; out vec4 vZ; flat out vec4 fShape, fForm; flat out vec2 fSize;
void main(){
  vec2 q = position.xy, k = q*aRect.zw, p = aRect.xy + vec2(k.x*aBasis.x - k.y*aBasis.y, k.x*aBasis.y + k.y*aBasis.x), L = q*.5 + .5;
  if (aWarp.w > 1e-5) { // (a window on its way into the dock)
    float me = max(aAim.y - aWarp.z, 1.), he = clamp(aWarp.w*2., 0., 1.), m = clamp((aWarp.w - .3)/.7, 0., 1.), n = clamp((p.y - aWarp.z)/me + m*m*1.6, -1., 1.);
    float s = (.5 - cos(clamp(n, 0., 1.)*PI)*.5)*he, f = (p.x - aWarp.x)/max(aWarp.y, 1.);
    p = vec2(mix(aWarp.x, aAim.x - aAim.z*.5, s) + f*mix(aWarp.y, aAim.z, s), aWarp.z + n*me);
  }
  vK = k; vR = mix(aUv.xy, aUv.zw, L); vZ = mix(aTop, aBottom, L.y); fShape = aShape; fForm = aForm; fSize = vec2(aBasis.z, 0.);
  gl_Position = projectionMatrix*viewMatrix*vec4(p, 0., 1.);
}`;
const FRAG = `
precision highp float;
uniform sampler2D tSheet, tType, tWall; uniform float uDense;
in vec2 vK, vR; in vec4 vZ; flat in vec4 fShape, fForm; flat in vec2 fSize; out vec4 oC;
${ramp("round_", ROUND)}
${ramp("hub", HUB)}
float H;
float box(vec2 e){ float t = step(e.y, 0.), n = fShape.z*mix(1., mix(t, 1. - t, step(1.5, fShape.w)), step(.5, fShape.w)); vec2 r = abs(e) - fShape.xy + n; return length(max(r, 0.)) + min(max(r.x, r.y), 0.) - n; }
float edge(float e){ return clamp(.5 - e*H, 0., 1.); }
float J, ke; vec3 X; float A;
float ringed(float e, float t){ return clamp((t - ke)*J*H + .5, 0., 1.)*clamp((ke - e)*J*H + .5, 0., 1.); }
void lay(vec3 c, float t){ X = X*(1. - t) + c*t; A = A*(1. - t) + t; }
float re;
vec3 split(float e){ float t = re*(1600./e/300.) - 400./300.; vec3 n = vec3(t - .75, t - .5, t - .25)*4.; return max(1. - n*n, 0.); }
void main(){
  int kind = int(fForm.x + .5); float B = fForm.y, C = fForm.z; vec2 I = vK; H = fSize.x*uDense;
  float U = box(I), W = edge(U), a = 0.; vec3 c = vZ.rgb;
  vec4 G = texture(tSheet, vR); vec3 K = texture(tType, vR).rgb;
  float md = max(min(K.r, K.g), min(max(K.r, K.g), K.b));
  if (kind == 0) a = W;
  else if (kind == 1) { c *= G.rgb/max(G.a, 1e-4); a = W*G.a; }
  else if (kind == 2) a = clamp((md - .5)*B*H + .5, 0., 1.);
  else if (kind == 3) { float w = max(B, .5/H); a = 1. - smoothstep(-w, w, U); }
  else if (kind == 4) a = W*(1. - edge(U + B));
  else if (kind == 5) { float w = max(C, .5/H); a = W*(1. - smoothstep(-w, w, box(I - vec2(0., B)))); }
  else if (kind == 6) { c *= texture(tWall, vR).rgb; a = W; }
  else if (kind == 7) { // a photograph: as it is, grey, brown, or by its heat
    float q = dot(G.rgb, vec3(.299, .587, .114));
    c *= B < .5 ? G.rgb : B < 1.5 ? vec3(q) : B < 2.5 ? vec3(1.07, .74, .43)*q*1.2 : mix(mix(mix(vec3(.05, .02, .35), vec3(.75, .05, .55), smoothstep(0., .35, q)), vec3(1., .55, .05), smoothstep(.3, .65, q)), vec3(1., 1., .8), smoothstep(.6, 1., q)); a = W; }
  else if (kind == 8) a = W*(1. - edge(U + B))*step(fract(atan(I.y, I.x)/TAU*C), .5);
  else if (kind == 9) a = smoothstep(0., .5, md);
  else { // the disc, and the light split on it
    J = fShape.x; ke = length(I)/J; X = vec3(0.); A = 0.; float ang = atan(I.y, I.x)/TAU, me = ringed(.3842, .985), ne = ke/.985;
    vec2 fe = I/max(length(I), 1e-4), le = vR - I/J, h = normalize(vec3(le, 2.2)).xy + vec2(0., .34); re = abs(dot(h, fe));
    float ze = dot(h/max(length(h), 1e-4), vec2(-fe.y, fe.x)), be = exp(ze*ze/-.1), ve = 1.5/(dot(le, le)*.06 + 1.);
    vec3 shine = (split(1.) + split(2.)*.55 + split(3.)*.3)*be*ve*mix(.9, 1.4, C) + exp(dot(h, h)*-500.)*.8 + pow(be, 3.)*ve*.16, ge = round_(fract(ang - B));
    lay(${rgb("#CCD1D6")}, ringed(.125, 1.)*.55); lay(mix(ge, vec3(dot(ge, vec3(.299, .587, .114))), .8)*.74, me); lay(vec3(1.), me*clamp((.62 - ne)/.23, 0., 1.)*.28); lay(vec3(0.), me*clamp((ne - .9)/.1, 0., 1.)*.18);
    lay(${rgb("#598C9E")}, ringed(.385, .77)*.1); lay(vec3(1.), ringed(.9771, .985)*.7); lay(vec3(1.), ringed(.7654, .77)*.35); lay(hub(((I.x + I.y)/(J*.768) + 1.)*.7 - .2), ringed(.2899, .384));
    lay(vec3(1.), ringed(.279, .3)*.55); lay(${rgb("#EBF0F5")}, ringed(.125, .28)*.35); lay(vec3(1.), ringed(.1246, .14)*.6);
    X += shine*me; c *= X/max(A, 1e-4); a = A;
  }
  oC = vec4(c, a*vZ.a);
}`;

/** The material all of it is drawn with. */
export function drawing(sheet, letters, wall) {
  const material = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, defines: { TAU: "6.2831853", PI: "3.14159265" }, uniforms: { tSheet: { value: sheet }, tType: { value: letters }, tWall: { value: wall }, uDense: { value: 1 } }, vertexShader: VERT, fragmentShader: FRAG, side: THREE.DoubleSide, transparent: true, depthTest: false, depthWrite: false, toneMapped: false });
  return { material, density: material.uniforms.uDense };
}

// ---- lettering, measured
const ODD = 0.6;
export function wide(type, text, f) { // how wide
  const F = type.faces[f.face], k = f.size / F.size, gap = (f.track ?? 0) * f.size; let w = 0, last = "";
  for (const c of text) { const g = F.glyphs[c]; w += (g ? (g[6] + (F.kern[last + c] ?? 0)) * k : ODD * f.size) + gap; last = c; }
  return w;
}
export function letterAt(type, text, f, x) { // which letter lies at x
  const L = [...text]; let was = 0;
  for (let i = 0; i < L.length; i++) { const w = wide(type, L.slice(0, i + 1).join(""), f); if (x < (was + w) / 2) return L.slice(0, i).join("").length; was = w; }
  return text.length;
}
export function lines(type, text, f, most) { // broken into lines
  const out = [];
  for (const para of text.split("\n")) { let line = ""; for (const word of para.split(" ")) { const next = line ? `${line} ${word}` : word; if (line && wide(type, next, f) > most) (out.push(line), (line = word)); else line = next; } out.push(line); }
  return out;
}
export function tail(type, text, f, most) { let i = 0; for (; i < text.length && wide(type, text.slice(i), f) > most;) i++; return text.slice(i); } // its end, as much as fits
/** Cut short with three dots where it is too wide. */
export function short(type, text, f, most) { if (wide(type, text, f) <= most) return text; let n = text.length; while (n > 1 && wide(type, text.slice(0, n).trimEnd() + "\u2026", f) > most) n--; return text.slice(0, n).trimEnd() + "\u2026"; }

export const WHITE = [1, 1, 1, 1];
const NONE = [0, 0, 0, 0], STILL = [0, 0, 0, 0], ALL = 0, SOFT = 1, NET = [12, 24];
const NAMES = ["aRect", "aBasis", "aShape", "aForm", "aUv", "aTop", "aBottom", "aWarp", "aAim"];
class Sheet {
  geometry = new THREE.InstancedBufferGeometry(); data = {}; room = 0; n = 0;
  constructor() {
    const [a, b] = NET, p = [-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], I = [0, 1, 2, 0, 2, 3];
    for (let r = 0; r <= b; r++) for (let i = 0; i <= a; i++) p.push((i / a) * 2 - 1, (r / b) * 2 - 1, 0);
    for (let r = 0; r < b; r++) for (let i = 0; i < a; i++) { const k = 4 + r * (a + 1) + i, l = k + a + 1; I.push(k, k + 1, l + 1, k, l + 1, l); }
    this.geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(p), 3)); this.geometry.setIndex(I); this.geometry.instanceCount = 0; this.grow(1024);
  }
  grow(n) {
    this.room = n;
    for (const k of NAMES) { const d = new Float32Array(n * 4); if (this.data[k]) d.set(this.data[k]); this.data[k] = d; this.geometry.setAttribute(k, new THREE.InstancedBufferAttribute(d, 4).setUsage(THREE.DynamicDrawUsage)); }
    this.geometry.dispose();
  }
}

export class Paint {
  under = new Sheet(); over = new Sheet(); sheet = this.under; cut = null; tx = 0; ty = 0; ax = 1; ay = 0; fade = 1; warp = STILL; aim = STILL; bent = false; zones = [];
  constructor(type) { this.type = type; }
  begin() { this.under.n = this.over.n = 0; this.sheet = this.under; this.cut = null; this.zones.length = 0; this.tx = this.ty = this.ay = 0; this.ax = this.fade = 1; this.warp = this.aim = STILL; this.bent = false; }
  end() {
    for (const { geometry: g, n } of [this.under, this.over]) {
      g.instanceCount = n; g.setDrawRange(this.bent ? 6 : 0, this.bent ? NET[0] * NET[1] * 6 : 6);
      for (const k of NAMES) { const a = g.getAttribute(k); a.clearUpdateRanges(); a.addUpdateRange(0, n * 4); a.needsUpdate = true; }
    }
  }
  about(x, y, turn, size, fade, draw) {
    const { tx, ty, ax, ay, fade: was } = this, c = Math.cos(turn) * size, s = Math.sin(turn) * size;
    this.ax = ax * c - ay * s; this.ay = ax * s + ay * c; this.tx = tx + ax * x - ay * y - (this.ax * x - this.ay * y); this.ty = ty + ay * x + ax * y - (this.ay * x + this.ax * y); this.fade = was * fade;
    draw(); Object.assign(this, { tx, ty, ax, ay, fade: was });
  }
  genie(x, w, y, tox, toy, tow, k, draw) { this.bent = true; this.warp = [x, w, y, k]; this.aim = [tox, toy, tow, 0]; draw(); this.warp = this.aim = STILL; }
  quad(kind, x, y, w, h, top, bottom, r, corner = ALL, b = 0, c = 0, more = 0, uv = NONE) {
    const s = this.sheet; if (s.n === s.room) s.grow(s.room * 2);
    const i = s.n++ * 4, d = s.data, cx = x + w / 2, cy = y + h / 2;
    d.aRect.set([this.tx + this.ax * cx - this.ay * cy, this.ty + this.ay * cx + this.ax * cy, w / 2 + more, h / 2 + more], i); d.aBasis.set([this.ax, this.ay, Math.hypot(this.ax, this.ay), 0], i);
    d.aShape.set([w / 2, h / 2, Math.min(r, w / 2, h / 2), corner], i); d.aForm.set([kind, b, c, 0], i); d.aUv.set(uv, i); d.aTop.set([top[0], top[1], top[2], top[3] * this.fade], i); d.aBottom.set([bottom[0], bottom[1], bottom[2], bottom[3] * this.fade], i); d.aWarp.set(this.warp, i); d.aAim.set(this.aim, i);
  }
  fill(x, y, w, h, c, r = 0, corner = ALL, top = c) { this.quad(0, x, y, w, h, top, c, r, corner, 0, 0, SOFT); }
  ring(x, y, w, h, c, b, r = 0) { this.quad(4, x, y, w, h, c, c, r, ALL, b, 0, SOFT); }
  dashes(x, y, s, c, b, n) { this.quad(8, x, y, s, s, c, c, s / 2, ALL, b, n, SOFT); }
  disc(x, y, s, turn, lx, ly, speed) { this.quad(10, x, y, s, s, WHITE, WHITE, s / 2, ALL, turn, speed, SOFT, [lx, ly, lx, ly]); }
  shadow(x, y, w, h, r, [dx, dy, blur, spread, c]) { this.quad(3, x + dx - spread, y + dy - spread, w + spread * 2, h + spread * 2, c, c, r + spread, ALL, blur, 0, blur + 1); }
  inset(x, y, w, h, c, dy, soft = 0, r = 0) { this.quad(5, x, y, w, h, c, c, r, ALL, dy, soft, SOFT); }
  picture(uv, x, y, w, h, c = WHITE, r = 0) { this.quad(1, x, y, w, h, c, c, r, ALL, 0, 0, 0, uv); }
  photo(uv, x, y, w, h, way) { this.quad(7, x, y, w, h, WHITE, WHITE, 0, ALL, way, 0, 0, uv); }
  wall(uv, x, y, w, h) { this.quad(6, x, y, w, h, WHITE, WHITE, 0, ALL, 0, 0, 0, uv); }
  text(text, x, y, f, c, align = 0, blurred = false) {
    const t = this.type, F = t.faces[f.face], k = f.size / F.size, gap = (f.track ?? 0) * f.size, w = wide(t, text, f), top = y + (f.line - F.line * k) / 2; let at = x - w * align, last = "";
    for (const ch of text) {
      const g = F.glyphs[ch];
      if (g) { const [u, v, gw, gh, ox, oy, step] = g; at += (F.kern[last + ch] ?? 0) * k; if (gw) this.quad(blurred ? 9 : 2, at + ox * k, top + oy * k, gw * k, gh * k, c, c, 0, ALL, t.range * k, 0, 0, [u / t.width, v / t.height, (u + gw) / t.width, (v + gh) / t.height]); at += step * k + gap; }
      else { if (!blurred) this.ring(at + f.size * 0.08, y + (f.line - f.size * 0.7) / 2, f.size * (ODD - 0.16), f.size * 0.7, c, 1, 1); at += ODD * f.size + gap; }
      last = ch;
    }
    return w;
  }
  zone(id, x, y, w, h, label) { this.zones.push({ id, label, tx: this.tx, ty: this.ty, ax: this.ax, ay: this.ay, cx: x + w / 2, cy: y + h / 2, hw: w / 2, hh: h / 2 }); }
  hit(x, y) {
    for (let i = this.zones.length - 1; i >= 0; i--) { const z = this.zones[i], a = x - z.tx, b = y - z.ty, s = z.ax * z.ax + z.ay * z.ay; if (Math.abs((z.ax * a + z.ay * b) / s - z.cx) <= z.hw && Math.abs((z.ax * b - z.ay * a) / s - z.cy) <= z.hh) return z.id; }
    return null;
  }
  controls() { return this.zones.filter((z) => z.label).map((z) => ({ id: z.id, label: z.label, ...this.box(z) })); }
  boxOf(id) { const z = this.zones.findLast((q) => q.id === id); return z ? this.box(z) : null; }
  box(z) { const x = z.tx + z.ax * z.cx - z.ay * z.cy, y = z.ty + z.ay * z.cx + z.ax * z.cy, w = Math.abs(z.ax) * z.hw + Math.abs(z.ay) * z.hh, h = Math.abs(z.ay) * z.hw + Math.abs(z.ax) * z.hh; return { x: x - w, y: y - h, w: w * 2, h: h * 2 }; }
  dispose() { this.under.geometry.dispose(); this.over.geometry.dispose(); }
}
