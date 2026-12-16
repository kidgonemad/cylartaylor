// Montana, lifted off the paper map: the state cut to its real outline, a
// slab of land with the real ground on it (USGS 3DEP elevation and USGS
// aerial imagery, both public domain, baked into ./montana/). It starts
// flat and orange exactly where the paper state is, then the camera tips
// over, the mountains rise and the paint turns into the photograph. Drag
// to turn it, pinch or scroll to come closer, tap a town to go to it.
import * as THREE from "../shared/vendor/three.module.min.js";

const here = (p) => new URL(p, import.meta.url).href;
const W = 10; // the state's box is 10 units across
const LIFT = 10; // how much taller than life the land stands
const BASE = 0.22; // the slab's thickness under the lowest ground
const ORANGE = new THREE.Color("#e09a4f").convertSRGBToLinear();
const ease = (k) => (k < 0.5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2);
const small = () => innerWidth < 760;

let data = null;
async function loadData() {
  if (data) return data;
  const [meta, buf] = await Promise.all([
    fetch(here("montana/meta.json")).then((r) => r.json()),
    fetch(here("montana/height.bin")).then((r) => r.arrayBuffer()),
  ]);
  data = { meta, h: new Uint16Array(buf) };
  return data;
}

/** Open it over `pathEl` (the paper Montana). Resolves once it has risen.
 *  Returns { close(): Promise } — sinks it back flat and takes it away. */
export async function openMontana({ pathEl, onPick, onRequestClose }) {
  const { meta, h } = await loadData();
  const [gw, gh] = meta.grid;
  const D = W * (meta.heightM / meta.widthM);
  const unitPerM = W / meta.widthM;
  const toXZ = ([u, v]) => [(u - 0.5) * W, (v - 0.5) * D];
  const height01 = (u, v) => {
    const x = Math.min(gw - 1.001, Math.max(0, u * (gw - 1))), y = Math.min(gh - 1.001, Math.max(0, v * (gh - 1)));
    const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j;
    const q = (a, b) => h[b * gw + a] / 65535;
    return (q(i, j) * (1 - fx) + q(i + 1, j) * fx) * (1 - fy) + (q(i, j + 1) * (1 - fx) + q(i + 1, j + 1) * fx) * fy;
  };
  const hm = (meta.hmax - meta.hmin) * unitPerM * LIFT;
  const yAt = (u, v) => height01(u, v) * hm;

  // ---- the page it lives on ----
  const host = document.createElement("div");
  host.className = "m3d";
  host.innerHTML = `<canvas></canvas><div class="m3d-labels"></div><button class="pill m3d-flat" type="button">Flat map</button>`;
  document.body.appendChild(host);
  const canvas = host.querySelector("canvas"), labels = host.querySelector(".m3d-labels");
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(devicePixelRatio, small() ? 2 : 1.75));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, 1, 0.05, 200);

  // ---- the land ----
  const tl = new THREE.TextureLoader();
  const load = (p, srgb) => new Promise((res) => tl.load(here(p), (t) => { if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = renderer.capabilities.getMaxAnisotropy(); res(t); }, undefined, () => res(null)));
  const [sat, nrm] = await Promise.all([load(small() ? "montana/sat-1k.jpg" : "montana/sat.jpg", true), load("montana/normal.jpg", false)]);
  // the outline as a mask: white inside the state
  const mc = document.createElement("canvas");
  mc.width = 2048; mc.height = Math.round(2048 * D / W);
  const g = mc.getContext("2d");
  g.fillStyle = "#000"; g.fillRect(0, 0, mc.width, mc.height);
  g.fillStyle = "#fff"; g.beginPath();
  meta.ring.forEach(([u, v], i) => (i ? g.lineTo(u * mc.width, v * mc.height) : g.moveTo(u * mc.width, v * mc.height)));
  g.closePath(); g.fill();
  const mask = new THREE.CanvasTexture(mc);

  const geo = new THREE.PlaneGeometry(W, D, gw - 1, gh - 1);
  geo.rotateX(-Math.PI / 2);
  {
    const p = geo.attributes.position;
    for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) p.setY(j * gw + i, (h[j * gw + i] / 65535) * hm);
    geo.computeVertexNormals();
  }
  const mix = { value: 0 };
  const top = new THREE.MeshStandardMaterial({ map: sat, normalMap: nrm, normalScale: new THREE.Vector2(0, 0), alphaMap: mask, alphaTest: 0.5, roughness: 0.92, metalness: 0 });
  top.onBeforeCompile = (sh) => {
    sh.uniforms.uMix = mix;
    sh.uniforms.uPaper = { value: ORANGE };
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", "#include <common>\nuniform float uMix; uniform vec3 uPaper;")
      .replace("#include <map_fragment>", "#include <map_fragment>\n diffuseColor.rgb = mix(uPaper, diffuseColor.rgb, uMix);");
  };
  const land = new THREE.Mesh(geo, top);

  // the cut sides: earth under the ground, down to the slab's foot
  const wallPos = [], wallCol = [];
  const ring = meta.ring;
  for (let k = 0; k < ring.length; k++) {
    const a = ring[k], b = ring[(k + 1) % ring.length];
    const [ax, az] = toXZ(a), [bx, bz] = toXZ(b);
    const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 0.03));
    for (let s = 0; s < n; s++) {
      const t0 = s / n, t1 = (s + 1) / n;
      const u0 = a[0] + (b[0] - a[0]) * t0, v0 = a[1] + (b[1] - a[1]) * t0, u1 = a[0] + (b[0] - a[0]) * t1, v1 = a[1] + (b[1] - a[1]) * t1;
      const x0 = ax + (bx - ax) * t0, z0 = az + (bz - az) * t0, x1 = ax + (bx - ax) * t1, z1 = az + (bz - az) * t1;
      const y0 = yAt(u0, v0), y1 = yAt(u1, v1);
      wallPos.push(x0, -BASE, z0, x1, -BASE, z1, x1, y1, z1, x0, -BASE, z0, x1, y1, z1, x0, y0, z0);
      // earth: dark at the foot, the topsoil band just under the grass
      const c = (y) => (y < 0 ? [0.16, 0.1, 0.06] : [0.34, 0.22, 0.13]);
      wallCol.push(...c(-1), ...c(-1), ...c(1), ...c(-1), ...c(1), ...c(1));
    }
  }
  const wg = new THREE.BufferGeometry();
  wg.setAttribute("position", new THREE.Float32BufferAttribute(wallPos, 3));
  wg.setAttribute("color", new THREE.Float32BufferAttribute(wallCol, 3));
  wg.computeVertexNormals();
  const walls = new THREE.Mesh(wg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: THREE.DoubleSide }));
  // and its foot: a sheet of the same paper under it
  const shape = new THREE.Shape(ring.map((p) => { const [x, z] = toXZ(p); return new THREE.Vector2(x, -z); }));
  const footG = new THREE.ShapeGeometry(shape);
  footG.rotateX(-Math.PI / 2);
  const foot = new THREE.Mesh(footG, new THREE.MeshBasicMaterial({ color: new THREE.Color("#2a1a10"), side: THREE.DoubleSide }));
  foot.position.y = -BASE;

  const slab = new THREE.Group();
  slab.add(land, walls, foot);
  scene.add(slab);

  // a soft shadow on the page under it
  const sc = document.createElement("canvas");
  sc.width = sc.height = 128;
  const sg = sc.getContext("2d"), grd = sg.createRadialGradient(64, 64, 8, 64, 64, 64);
  grd.addColorStop(0, "rgba(0,0,0,.55)"); grd.addColorStop(1, "rgba(0,0,0,0)");
  sg.fillStyle = grd; sg.fillRect(0, 0, 128, 128);
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(W * 1.35, D * 1.6), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sc), transparent: true, depthWrite: false, opacity: 0 }));
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = -BASE - 0.01;
  scene.add(shadow);

  // light: a low summer sun from the south-west, the sky over it
  scene.add(new THREE.HemisphereLight(0xdfe8ff, 0x5b3f2c, 0.9));
  const sun = new THREE.DirectionalLight(0xfff1dc, 2.6);
  sun.position.set(-6, 7, 5);
  scene.add(sun);

  // ---- the towns: a pin each, its name in Cylar's hand ----
  const pins = meta.cities.map((c) => {
    const [x, z] = toXZ(c.uv), y = yAt(c.uv[0], c.uv[1]);
    const grp = new THREE.Group();
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.28, 6), new THREE.MeshBasicMaterial({ color: 0x0c0908 }));
    stem.position.y = 0.14;
    const head = new THREE.Mesh(new THREE.SphereGeometry(c.capital ? 0.05 : 0.04, 16, 12), new THREE.MeshStandardMaterial({ color: c.capital ? 0xe09a4f : 0xece3cb, roughness: 0.5 }));
    head.position.y = 0.3;
    grp.add(stem, head);
    grp.position.set(x, y, z);
    grp.scale.setScalar(0.001);
    slab.add(grp);
    const el = document.createElement("button");
    el.type = "button";
    el.className = "m3d-label hand" + (c.capital ? " capital" : "");
    el.textContent = c.n;
    el.onclick = (e) => { e.stopPropagation(); goTo(c); onPick && onPick(c.n); };
    labels.appendChild(el);
    return { c, grp, head, el, x, y, z };
  });

  // which name wins a clash: the picked town, the capital, then by size
  const RANK = ["Billings", "Missoula", "Great Falls", "Bozeman", "Butte", "Kalispell"];
  let picked = null;
  const byRank = () => [...pins].sort((a, b) => (b === picked) - (a === picked) || b.c.capital - a.c.capital || RANK.indexOf(a.c.n) - RANK.indexOf(b.c.n));
  addEventListener("resize", () => pins.forEach((p) => (p.w = p.h = 0)));

  // ---- the camera: orbiting the state ----
  const target = new THREE.Vector3(0, 0, 0);
  const cam = { r: 12, pol: 0.0001, az: 0, off: [0, 0] };
  const goal = { pol: 0.88, az: -0.18, r: 0 };
  let tw = null; // the hand-off from the page
  function size() {
    const w = innerWidth, hh = innerHeight;
    renderer.setSize(w, hh, false);
    camera.aspect = w / hh;
  }
  size();
  // where the paper state is: the camera starts straight down over it, at
  // the distance that makes it the same size, offset to the same place
  function paperFit() {
    const r = pathEl.getBoundingClientRect();
    let u0 = 1, u1 = 0, v0 = 1, v1 = 0;
    for (const [u, v] of ring) { u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); }
    const sw = (u1 - u0) * W;
    const visW = innerWidth * sw / r.width;
    const dist = visW / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect);
    // the state's box centre in the 3D, and on the screen
    const cx = ((u0 + u1) / 2 - 0.5) * W, cz = ((v0 + v1) / 2 - 0.5) * D;
    return { dist, cx, cz, sx: r.left + r.width / 2, sy: r.top + r.height / 2 };
  }
  const fit = paperFit();
  target.set(fit.cx, 0, fit.cz);
  cam.r = fit.dist;
  cam.off = [-(fit.sx - innerWidth / 2), -(fit.sy - innerHeight / 2)];
  // back far enough that the whole state fits across the screen, tipped over
  const fitR = () => {
    const across = 1.12 * W / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect);
    return camera.aspect < 1 ? Math.min(46, across * 1.12) : Math.min(20, Math.max(9, across * 1.08));
  };
  goal.r = fitR();
  if (camera.aspect < 1) { goal.pol = 0.72; goal.az = 0; }
  const home = { x: 0, z: 0.2 };
  function place() {
    const sp = Math.sin(cam.pol);
    camera.position.set(target.x + cam.r * sp * Math.sin(cam.az), target.y + cam.r * Math.cos(cam.pol), target.z + cam.r * sp * Math.cos(cam.az));
    camera.up.set(0, 1, 0);
    if (cam.pol < 0.001) camera.up.set(-Math.sin(cam.az), 0, -Math.cos(cam.az));
    camera.lookAt(target);
    const [ox, oy] = cam.off;
    if (Math.abs(ox) + Math.abs(oy) > 0.5) camera.setViewOffset(innerWidth, innerHeight, ox, oy, innerWidth, innerHeight);
    else camera.clearViewOffset();
    camera.updateProjectionMatrix();
  }

  // ---- rise / sink ----
  let k = 0; // 0 flat paper .. 1 risen land
  function setK(x) {
    k = x;
    slab.scale.y = Math.max(0.002, ease(Math.min(1, k * 1.25)));
    mix.value = ease(Math.min(1, Math.max(0, (k - 0.15) / 0.6)));
    top.normalScale.set(mix.value, mix.value);
    shadow.material.opacity = 0.85 * ease(k);
    walls.visible = foot.visible = k > 0.02;
    const pk = Math.max(0, (k - 0.75) / 0.25);
    pins.forEach((p, i) => p.grp.scale.setScalar(Math.max(0.001, ease(Math.min(1, Math.max(0, pk * 1.6 - i * 0.08))))));
    labels.style.opacity = pk;
    host.querySelector(".m3d-flat").style.opacity = pk;
  }
  function animate(from, to, dur, step) {
    return new Promise((res) => {
      const t0 = performance.now();
      const f = (t) => { const x = Math.min(1, (t - t0) / dur); step(from + (to - from) * x, x); if (x < 1) requestAnimationFrame(f); else res(); };
      requestAnimationFrame(f);
    });
  }

  // ---- drag, pinch, scroll ----
  const ptrs = new Map();
  let moved = 0, idle = 0, live = false;
  canvas.addEventListener("pointerdown", (e) => { canvas.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; idle = 0; tw = null; });
  canvas.addEventListener("pointermove", (e) => {
    if (!live || !ptrs.has(e.pointerId)) return;
    const [px, py] = ptrs.get(e.pointerId);
    const dx = e.clientX - px, dy = e.clientY - py;
    ptrs.set(e.pointerId, [e.clientX, e.clientY]);
    moved += Math.abs(dx) + Math.abs(dy);
    if (ptrs.size === 1) {
      cam.az -= dx * 0.006;
      cam.pol = Math.min(1.22, Math.max(0.25, cam.pol - dy * 0.005));
    } else if (ptrs.size === 2) {
      const [a, b] = [...ptrs.values()];
      const d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (canvas._pd) cam.r = Math.min(50, Math.max(2.2, cam.r * canvas._pd / d));
      canvas._pd = d;
    }
  });
  const up = (e) => {
    ptrs.delete(e.pointerId);
    if (ptrs.size < 2) canvas._pd = 0;
    if (live && moved < 6 && ptrs.size === 0) {
      // a tap: on a town goes to it, on the land does nothing, off it closes
      const hit = pickTown(e.clientX, e.clientY);
      if (hit) { goTo(hit.c); onPick && onPick(hit.c.n); }
      else if (!onLand(e.clientX, e.clientY)) onRequestClose && onRequestClose();
    }
  };
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", up);
  canvas.addEventListener("wheel", (e) => { if (!live) return; e.preventDefault(); cam.r = Math.min(50, Math.max(2.2, cam.r * Math.exp(e.deltaY * 0.0012))); idle = 0; }, { passive: false });
  host.querySelector(".m3d-flat").onclick = () => onRequestClose && onRequestClose();
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  const setRay = (x, y) => { ndc.set((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1); ray.setFromCamera(ndc, camera); };
  function pickTown(x, y) { setRay(x, y); const hits = ray.intersectObjects(pins.map((p) => p.head)); return hits.length ? pins.find((p) => p.head === hits[0].object) : null; }
  function onLand(x, y) { setRay(x, y); return ray.intersectObjects([land, walls]).length > 0; }
  function goTo(c) {
    picked = pins.find((p) => p.c === c) || null;
    const [x, z] = toXZ(c.uv), y = yAt(c.uv[0], c.uv[1]) * slab.scale.y;
    tw = { from: target.clone(), to: new THREE.Vector3(x, y, z), r0: cam.r, r1: Math.min(cam.r, 4.2), t0: performance.now() };
    idle = 0;
  }

  // ---- the frame ----
  let raf = 0, last = performance.now();
  const v = new THREE.Vector3();
  function frame(t) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(0.05, (t - last) / 1000); last = t;
    if (live) {
      idle += dt;
      if (idle > 4 && !ptrs.size && !tw) cam.az += dt * 0.05; // a slow drift when left alone
      if (tw) {
        const x = Math.min(1, (t - tw.t0) / 900), e = ease(x);
        target.lerpVectors(tw.from, tw.to, e);
        cam.r = tw.r0 + (tw.r1 - tw.r0) * e;
        if (x >= 1) tw = null;
      }
    }
    place();
    renderer.render(scene, camera);
    // the names follow their pins; where two would sit on each other the
    // bigger town keeps its name (its pin stays, tap it for the name)
    const shown = [];
    for (const p of byRank()) {
      v.set(p.x, p.y * slab.scale.y + 0.36 * p.grp.scale.y, p.z).project(camera);
      const x = ((v.x + 1) / 2) * innerWidth, y = ((1 - v.y) / 2) * innerHeight;
      const w = p.w || (p.w = p.el.offsetWidth || 80), hh = p.h || (p.h = p.el.offsetHeight || 24);
      const box = [x - w / 2 - 3, y - hh * 1.3 - 3, x + w / 2 + 3, y - hh * 0.3 + 3];
      const clash = shown.some((b) => b[0] < box[2] && box[0] < b[2] && b[1] < box[3] && box[1] < b[3]);
      const hide = v.z > 1 || (clash && p !== picked);
      if (!hide) shown.push(box);
      p.el.style.transform = `translate(${x}px, ${y}px)`;
      p.el.style.visibility = hide ? "hidden" : "";
    }
  }
  addEventListener("resize", onResize);
  function onResize() { size(); }
  raf = requestAnimationFrame(frame);

  // ---- up out of the page ----
  setK(0);
  host.classList.add("show");
  pathEl.style.opacity = "0";
  const start = { r: cam.r, pol: cam.pol, az: cam.az, off: cam.off.slice(), tx: target.x, tz: target.z };
  await animate(0, 1, 1700, (x) => {
    const e = ease(x);
    cam.r = start.r + (goal.r - start.r) * e;
    cam.pol = start.pol + (goal.pol - start.pol) * ease(Math.min(1, x * 1.15));
    cam.az = start.az + (goal.az - start.az) * e;
    cam.off = [start.off[0] * (1 - e), start.off[1] * (1 - e)];
    target.x = start.tx + (home.x - start.tx) * e;
    target.z = start.tz + (home.z - start.tz) * e;
    setK(Math.min(1, x * 1.1));
  });
  setK(1);
  live = true;

  return {
    async close() {
      live = false; tw = null;
      const f = paperFit();
      const s = { r: cam.r, pol: cam.pol, az: cam.az, tx: target.x, ty: target.y, tz: target.z };
      // (turn the short way round to north-up)
      const azTo = Math.round(s.az / (Math.PI * 2)) * Math.PI * 2;
      const offTo = [-(f.sx - innerWidth / 2), -(f.sy - innerHeight / 2)];
      await animate(0, 1, 1200, (x) => {
        const e = ease(x);
        cam.r = s.r + (f.dist - s.r) * e;
        cam.pol = s.pol + (0.0001 - s.pol) * ease(Math.min(1, x * 1.1));
        cam.az = s.az + (azTo - s.az) * e;
        cam.off = [offTo[0] * e, offTo[1] * e];
        target.set(s.tx + (f.cx - s.tx) * e, s.ty * (1 - e), s.tz + (f.cz - s.tz) * e);
        setK(1 - x);
      });
      pathEl.style.opacity = "";
      host.classList.remove("show");
      await new Promise((r) => setTimeout(r, 220));
      cancelAnimationFrame(raf);
      removeEventListener("resize", onResize);
      scene.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) { for (const m of [].concat(o.material)) { for (const key of ["map", "normalMap", "alphaMap"]) m[key] && m[key].dispose(); m.dispose(); } } });
      renderer.dispose();
      host.remove();
    },
  };
}

/** Can this device draw it? */
export function canLift() {
  try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch { return false; }
}
