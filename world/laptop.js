// The laptop on the desk under the left window: the one of vibe2vibe.it,
// (c) 2026 DVERSO STUDIO S.R.L., all rights reserved, used with permission
// (laptop/NOTICE). Its body is built with the room (indoors.js); this is its
// lit screen, and what happens when someone uses it, as it happens there: the
// visitor leans in until the screen nearly fills the view, and on a phone the
// desktop then grows out of the lid until it is the whole display. While it is
// that, the place behind it is not drawn at all.
import * as THREE from "three";
import { TRACKS } from "../desk2/tracks.js";

// the lit glass: how large, its middle, how far the lid leans back
const W = 0.34, H = 0.229, LEAN = 0.35, UNITS = [1200, 808];
const OUT = new THREE.Vector3(Math.cos(LEAN), Math.sin(LEAN), 0), UP = new THREE.Vector3(-Math.sin(LEAN), Math.cos(LEAN), 0), RIGHT = new THREE.Vector3(0, 0, -1);
const MID = new THREE.Vector3(-3.7782, 0.9204, -4.35);
const FACING = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(RIGHT, UP, OUT));
export const SEAT = [-2.72, -4.35, Math.PI / 2]; // where he stands before it, and the way he faces
const FILL = 0.86, FADE = 0.22, GROW = 0.9; // (of the view's height, on a computer; seconds)
const STILL = { state: () => ({ title: TRACKS[0].title, playing: false, time: 0, length: 0 }), play() {}, next() {}, toggle() {}, seek() {} }; // (a page without sound)

// the glass is cut round the corners and round the camera at the top
const CUT = /* glsl */ `float glass(vec2 u, float px){ vec2 p = (u - .5)*vec2(${W}, ${H}), h = vec2(${W}, ${H})*.5; float r = p.y > 0. ? .003 : .0012; vec2 q = abs(p) - h + r; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r;
  vec2 n = abs(p - vec2(0., h.y)) - vec2(.0092, .0042) + .0014; float k = length(max(n, 0.)) + min(max(n.x, n.y), 0.) - .0014; return clamp(.5 - max(d, -k)/px, 0., 1.); }`;

export function createLaptop({ scene, renderer, canvas, camera, player, record: his, fine = true, calm = false, wake = () => {}, onChange = () => {}, post, picture: place }) {
  const record = () => his() ?? STILL;
  // ---- the picture on the lid
  const D0 = fine ? 1.5 : 1, picture = new THREE.WebGLRenderTarget(UNITS[0] * D0, UNITS[1] * D0, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  picture.texture.anisotropy = fine ? 8 : 4;
  const lit = { value: 0 }, face = new THREE.ShaderMaterial({
    uniforms: { t: { value: picture.texture }, uLit: lit },
    vertexShader: "varying vec2 vU; varying float vF; void main(){ vU = uv; vec4 p = modelViewMatrix*vec4(position, 1.); vF = dot(normalize(-p.xyz), normalize(normalMatrix*normal)); gl_Position = projectionMatrix*p; }",
    // (seen from the side it is dimmer; round it the glass is black to the edge of the lid)
    fragmentShader: `uniform sampler2D t; uniform float uLit; varying vec2 vU; varying float vF; ${CUT} void main(){ vec2 p = (vU - .5)*vec2(EDGE), q = abs(p) - vec2(EDGE)*.5 + .0065; if (length(max(q, 0.)) > .0065) discard;
      vec2 u = (p - vec2(0., .002))/vec2(${W}, ${H}) + .5; vec3 c = pow(texture2D(t, clamp(u, 0., 1.)).rgb, vec3(2.2))*GAIN*(.35 + .65*clamp(vF*1.25, 0., 1.)); gl_FragColor = vec4(mix(vec3(.003), c, uLit*glass(u, max(fwidth(p.y), .00005))), 1.); }`,
    defines: { GAIN: "1.7", EDGE: ".351, .244" },
  });
  const lid = new THREE.Mesh(new THREE.PlaneGeometry(0.351, 0.244), face);
  lid.name = "laptop screen"; lid.position.copy(MID).addScaledVector(UP, -0.002); lid.quaternion.copy(FACING); lid.matrixAutoUpdate = false; lid.updateMatrix(); lid.userData.passable = true; scene.add(lid);
  // ---- over the finished picture, sharp
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    uniforms: { t: { value: picture.texture }, uOwn: { value: 0 }, uCorner: { value: 0 }, uPx: { value: 0 } }, transparent: true, depthTest: false, depthWrite: false, toneMapped: false,
    vertexShader: "varying vec2 vU; void main(){ vU = uv; gl_Position = vec4(position.xy, 0., 1.); }",
    fragmentShader: `uniform sampler2D t; uniform float uOwn, uCorner, uPx; varying vec2 vU; ${CUT} void main(){ float g = glass(vU, uPx); gl_FragColor = uCorner > 0. ? vec4(vec3(.02), (1. - g)*uCorner) : vec4(texture2D(t, vU).rgb, g*uOwn); }`,
  })), front = new THREE.Scene(), eyeless = new THREE.Camera();
  pane.frustumCulled = false; front.add(pane);
  // (on a computer the place goes on round the lid: its picture is painted here first, so that the canvas can have the display's own pixels)
  const behind = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false }), back = new THREE.Scene();
  back.add(new THREE.Mesh(pane.geometry, new THREE.ShaderMaterial({ uniforms: { t: { value: behind.texture } }, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: pane.material.vertexShader, fragmentShader: "uniform sampler2D t; varying vec2 vU; void main(){ gl_FragColor = vec4(texture2D(t, vU).rgb, 1.);\n#include <colorspace_fragment>\n}" })));
  back.children[0].frustumCulled = false;
  const canvasAt = (r) => { const w = Math.round(cssW * r), h = Math.round(cssH * r); renderer.getSize(size); if (size.x === w && size.y === h) return false; renderer.setSize(w, h, false); return true; };
  const restore = () => { post.out = null; renderer.setSize(place().w, place().h, false); };

  let os = null, loading = null, on = false, own = 0, grown = 0, grows = false, full = false, sharp = false, stale = true, leaning = false, asked = null, cssW = 1, cssH = 1, dpr = 1, last = "", wait = 0;
  const load = () => (loading ??= import("./laptop/os.js").then(({ VibeOs }) => VibeOs.load(calm, fine ? 2 : Math.min(3, devicePixelRatio || 1), fine, true)).then(async (o) => {
    o.fit(...UNITS, D0); await renderer.compileAsync(o, o.camera).catch(() => {});
    Object.assign(o, { onControls: controls, onFields: fields, onFocus: (f) => { asked = f; if (f && !inputs[f]) field(f).style.cssText = "left:12%;top:8%;width:60%;height:5%"; attend(); }, onField: write, onCursor: (c) => { root.style.cursor = c; }, onOpen: (u) => window.open(u, "_blank", "noopener"), onOff: () => leave(),
      onPlay: (yes) => { wake(); if (yes !== record().state().playing) record().toggle(); }, onSong: (k) => { wake(); record().play(k); }, onStep: (by) => { wake(); const s = record().state(); record().play((TRACKS.findIndex((t) => t.title === s.title) + by + TRACKS.length) % TRACKS.length); },
      onSeek: (s) => { const l = record().state().length; if (l) record().seek(s / l); } });
    os = o; stale = true; onChange(on);
  }).catch((e) => { console.error("laptop", e?.message ?? e); loading = null; if (on) leave(); }));

  // ---- what a pointer, a keyboard and a screen reader touch: it lies on the picture
  const root = document.createElement("div"), nav = document.createElement("nav"); root.className = "lap"; root.hidden = true; root.tabIndex = -1; nav.setAttribute("aria-label", "Laptop"); root.append(nav); document.body.append(root);
  const inputs = {}, at = (e) => { const b = root.getBoundingClientRect(); return [((e.clientX - b.left) / b.width) * os.v.w, ((e.clientY - b.top) / b.height) * os.v.h]; };
  const lay = (el, q) => { const k = 100 / os.v.w, l = 100 / os.v.h; el.style.cssText = `left:${q.x * k}%;top:${q.y * l}%;width:${q.w * k}%;height:${q.h * l}%`; };
  function controls(list) {
    const had = document.activeElement?.dataset?.id; const kept = new Map([...nav.children].map((b) => [b.dataset.id, b]));
    nav.replaceChildren(...list.map((c) => { let b = kept.get(c.id); if (!b) { b = document.createElement("button"); b.type = "button"; b.dataset.id = c.id; b.onfocus = () => b.matches(":focus-visible") && os.mark(c.id); b.onblur = () => os.mark(null); b.onclick = () => os.act(c.id); } b.setAttribute("aria-label", c.label); lay(b, c); return b; }));
    if (had && document.activeElement?.dataset?.id !== had) nav.querySelector(`[data-id="${CSS.escape(had)}"]`)?.focus({ preventScroll: true });
  }
  // (made in the tap that asks for it, not a picture later: a phone brings its keyboard up for nothing else)
  const field = (name) => inputs[name] ??= (() => {
    const i = Object.assign(document.createElement("input"), { type: "text", autocomplete: "off", spellcheck: false, maxLength: 120, value: os.desk.fields[name].value }); i.setAttribute("autocapitalize", "off"); i.setAttribute("autocorrect", "off"); i.setAttribute("aria-label", name === "search" ? "Search" : "Terminal");
    const read = () => os.input(name, i.value, i.selectionStart ?? i.value.length, i.selectionEnd ?? i.value.length);
    for (const t of ["input", "keyup", "select"]) i.addEventListener(t, read);
    i.onfocus = () => os.focused(name); i.onblur = () => setTimeout(() => { if (!(document.activeElement instanceof HTMLInputElement)) scrollTo(0, 0); // (where a phone's keyboard had pushed the page)
      if (asked === name && document.activeElement !== inputs[name]) { asked = null; os.focused(null); } });
    root.append(i); return i;
  })();
  function fields(list) {
    for (const k of Object.keys(inputs)) if (!list.some((f) => f.name === k)) { inputs[k].remove(); delete inputs[k]; }
    for (const f of list) {
      const i = field(f.name);
      lay(i, f);
    }
    attend();
  }
  const attend = () => { const i = asked && inputs[asked], a = document.activeElement; if (!on) return; if (i) i !== a && i.focus({ preventScroll: true }); else if (!asked && a instanceof HTMLInputElement && root.contains(a)) a.blur(); };
  const write = (name, f) => { const i = inputs[name]; if (i && i.value !== f.value) { i.value = f.value; i.setSelectionRange(f.from, f.to); } };
  const point = (what, e) => os?.pointer(what, ...at(e));
  root.addEventListener("pointerdown", (e) => { if (!os || e.button) return; os.touch = e.pointerType !== "mouse"; if (!(e.target instanceof HTMLInputElement)) root.setPointerCapture(e.pointerId); point("down", e); });
  root.addEventListener("mousedown", (e) => { if (!(e.target instanceof HTMLInputElement)) e.preventDefault(); }); // (or the press would take the focus back from a field)
  root.addEventListener("pointermove", (e) => point("move", e));
  root.addEventListener("pointerup", (e) => { if (!os) return; point("up", e); if (e.pointerType !== "mouse") point("leave", e); });
  for (const t of ["pointercancel", "pointerleave"]) root.addEventListener(t, (e) => point("leave", e));
  root.addEventListener("contextmenu", (e) => e.preventDefault());
  // (while he is at it, no key walks)
  addEventListener("keydown", (e) => {
    if (!on) return;
    e.stopPropagation(); if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.target instanceof HTMLButtonElement && (e.key === "Enter" || e.key === " ")) return;
    if (e.target instanceof HTMLInputElement && e.key === "Enter") { e.preventDefault(); return os?.submit(Object.keys(inputs).find((k) => inputs[k] === e.target)); }
    if (os?.key(e.key)) e.preventDefault(); else if (e.key === "Escape") { e.preventDefault(); leave(); }
  }, true);

  document.addEventListener("visibilitychange", () => { stale = true; }); // (a canvas that was out of sight may have been cleared)
  const enter = () => {
    if (on) return;
    on = true; load(); grows = matchMedia("(pointer: coarse)").matches || innerWidth < 600; leaning = true;
    player.lean((p, q) => {
      const e = camera.projectionMatrix.elements, far = Math.max((H / 2) * e[5] / (grows ? 1 : FILL), (W / 2) * e[0] / (grows ? 1 : 0.95)); // (as near as its height allows, its width too)
      p.copy(MID).addScaledVector(OUT, far); q.copy(FACING);
    });
    document.body.classList.add("at-laptop"); onChange(true);
  };
  const leave = () => {
    if (!on) return;
    on = false; asked = null; root.hidden = true; if (root.contains(document.activeElement)) document.activeElement.blur();
    os?.pointer("leave", 0, 0); if (full) { full = false; restore(); }
    stale = true; onChange(false);
  };
  const eye = new THREE.Vector3(), d = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), size = new THREE.Vector2();
  // where the glass is in the view, in page pixels
  const glass = () => { a.copy(MID).addScaledVector(RIGHT, -W / 2).addScaledVector(UP, H / 2).project(camera); b.copy(MID).addScaledVector(RIGHT, W / 2).addScaledVector(UP, -H / 2).project(camera); const x = ((a.x + 1) / 2) * cssW, y = ((1 - a.y) / 2) * cssH; return { x, y, w: ((b.x + 1) / 2) * cssW - x, h: ((1 - b.y) / 2) * cssH - y }; };
  // ...and on its way to being all of it
  const now = () => { const q = glass(), k = grown < 0.5 ? 4 * grown ** 3 : 1 - 4 * (1 - grown) ** 3, x = q.x * (1 - k), y = q.y * (1 - k); return { x, y, w: q.x + q.w + (cssW - q.x - q.w) * k - x, h: q.y + q.h + (cssH - q.y - q.h) * k - y, per: (q.w / UNITS[0]) ** (1 - k), k }; };
  const cover = (q) => { Object.assign(root.style, { left: q.x + "px", top: q.y + "px", width: q.w + "px", height: q.h + "px" }); };
  const drawn = (target, scene_, cam, view) => {
    const was = renderer.getRenderTarget(), clear = renderer.autoClear, tone = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping; renderer.setRenderTarget(target); renderer.autoClear = false;
    if (view) { renderer.setViewport(...view); renderer.setScissor(...view); renderer.setScissorTest(true); }
    renderer.render(scene_, cam);
    if (view) { renderer.getSize(size); renderer.setScissorTest(false); renderer.setViewport(0, 0, size.x, size.y); renderer.setScissor(0, 0, size.x, size.y); }
    renderer.setRenderTarget(was); renderer.autoClear = clear; renderer.toneMapping = tone;
  };

  return {
    get open() { return on; },
    /** There is something of it still to come, though nobody moves. */
    get busy() { return on || own > 0 || player.leaned > 0; },
    /** It is the whole display: nothing else needs drawing. */
    get full() { return full; },
    get os() { return os; },
    load, enter, leave,
    /** Is it under a tap at (x, y), -1..1 across the picture, and near enough? Then lean in. */
    tap(x, y) {
      camera.getWorldPosition(eye); d.set(x, y, 0.5).unproject(camera).sub(eye).normalize();
      if (eye.z > -2.2 || eye.z < -9.4 || Math.abs(eye.x) > 4.4) return false;
      const to = a.copy(MID).addScaledVector(OUT, 0.06).sub(eye), along = to.dot(d); if (along < 0 || along > 4) return false;
      if (to.addScaledVector(d, -along).length() > 0.25) return false;
      enter(); return true;
    },
    /** Once a frame, after the camera is where it will be. */
    update(dt) {
      camera.getWorldPosition(eye); const room = eye.z < 1 && eye.z > -9.4 && Math.abs(eye.x) < 4.4, k = player.leaned;
      if (!os) { if (room && (wait += dt) > 0.6) load(); if (!on && leaning) { leaning = false; player.lean(null); document.body.classList.remove("at-laptop"); } return; }
      cssW = canvas.clientWidth || innerWidth; cssH = canvas.clientHeight || innerHeight;
      const s = record().state(), said = `${s.title}|${s.playing}|${Math.round((s.time || 0) * 4)}|${Math.round(s.length || 0)}`; if (said !== last) { last = said; os.heard(s.time || 0, s.length || 0, s.playing, s.title); }
      if (room || on || k > 0) stale = os.step(dt) || stale;
      lit.value = dt ? Math.min(1, lit.value + dt / 0.8) : 1;
      const quick = calm ? 1 : dt;
      if (on && k >= 1) { // there: its own picture over the room's, then (on a phone) all of the display
        if (own < 1) own = Math.min(1, own + quick / FADE);
        else if (grows && grown < 1) grown = Math.min(1, grown + quick / GROW);
        if (own === 1 && (!grows || grown === 1) && root.hidden) { root.hidden = false; root.focus({ preventScroll: true }); os.dirty = true; attend(); }
      } else if (!on && (own > 0 || grown > 0)) { if (grown > 0) { grown = Math.max(0, grown - quick / GROW); if (!grown) { os.fit(...UNITS, D0); stale = true; } } else own = Math.max(0, own - quick / FADE); }
      if (!on && !own && !grown && leaning) { leaning = false; player.lean(null); document.body.classList.remove("at-laptop"); }
      document.body.classList.toggle("lap-full", grown > 0);
      if (!full && grown === 1 && on) { full = true; dpr = 0; }
      if (full) { // (the canvas at the display's own pixels while there is nothing else on it)
        const r = Math.min(3, devicePixelRatio || 1);
        if (canvasAt(r) || dpr !== r) { dpr = r; os.fit(cssW, cssH, r); cover({ x: 0, y: 0, w: cssW, h: cssH }); stale = true; }
        return;
      }
      if (own > 0 && !grows) { canvasAt(Math.min(2, devicePixelRatio || 1)); const { w, h } = place(); if (behind.width !== w || behind.height !== h) behind.setSize(w, h); post.out = behind; sharp = true; }
      else if (sharp) { sharp = false; restore(); }
      if (grown > 0) { const q = now(), per = q.per; os.fit(q.w / per, q.h / per, per); stale = false; return; }
      if (own === 1 && on && !grows) cover(glass());
      if (stale && own < 1) { os.look.density.value = D0; drawn(picture, os, os.camera); stale = false; }
    },
    /** After the picture is finished: what of it goes over it. */
    cover() {
      if (!os || !own) return;
      if (sharp) drawn(null, back, eyeless);
      renderer.getSize(size); const f = size.x / cssW;
      if (full) { if (stale) { os.look.density.value = f; drawn(null, os, os.camera, [0, 0, size.x, size.y]); stale = false; } return; }
      const q = grown > 0 ? now() : { ...glass(), k: 0 }, x = Math.round(q.x * f), y = Math.round(q.y * f), w = Math.round((q.x + q.w) * f) - x, h = Math.round((q.y + q.h) * f) - y, view = [x, Math.round(cssH * f) - y - h, w, h], u = pane.material.uniforms;
      u.uPx.value = H / h;
      if (own < 1) { u.uCorner.value = 0; u.uOwn.value = own * own * (3 - 2 * own); return drawn(null, front, eyeless, view); }
      os.look.density.value = w / os.v.w; drawn(null, os, os.camera, view);
      if (q.k < 1) { u.uCorner.value = 1 - q.k; drawn(null, front, eyeless, view); }
      if (grown === 0) stale = !on;
    },
  };
}
