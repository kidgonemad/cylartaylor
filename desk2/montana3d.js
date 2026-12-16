// The tour map in 3D. The paper US stays exactly where it is on the page;
// only the camera moves: from straight above (where it matches the flat
// map to the pixel) it swings down and in over Montana, and as it tips the
// state's real ground comes up out of the paper in place: USGS 3DEP
// elevation under USGS aerial imagery (public domain, baked into
// ./montana/). Drag to look round, pinch or scroll to come closer, tap a
// town to go to it; back up to flat by the same road.
import * as THREE from "../shared/vendor/three.module.min.js";
import { VIEW, STATES, BOUNDS } from "./map.js";

const here = (p) => new URL(p, import.meta.url).href;
const K = 0.04; // world units per map (SVG) unit: the map is 39 across
const LIFT = 10; // how much taller than life the land stands
const ease = (k) => (k < 0.5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2);
const small = () => innerWidth < 760;
const toWorld = (sx, sy) => [(sx - VIEW[0] / 2) * K, (sy - VIEW[1] / 2) * K];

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

/** Start the downloads early (when the tour page opens), so a tap on
 *  Montana has little or nothing left to wait for. */
export function preload() {
  loadData().catch(() => {});
  for (const f of [small() ? "montana/sat-1k.jpg" : "montana/sat.jpg", "montana/normal.jpg"]) new Image().src = here(f);
}

/** Can this device draw it? */
export function canLift() {
  try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch { return false; }
}

/** Take over from the flat map `svgEl` (hidden while this shows). Resolves
 *  once the camera has arrived. Returns { close(): Promise }: back up to
 *  straight above, then hands the page back to the flat map. */
export async function openMontana({ svgEl, onPick, onRequestClose }) {
  const { meta, h } = await loadData();
  const [gw, gh] = meta.grid;

  // Montana's photograph and heights sit on the paper state: the box round
  // its outline in the data goes onto the box round its paper outline
  let u0 = 1, u1 = 0, v0 = 1, v1 = 0;
  for (const [u, v] of meta.ring) { u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); }
  const [[bx0, by0], [bx1, by1]] = BOUNDS.Montana;
  const sxOf = (u) => bx0 + ((u - u0) / (u1 - u0)) * (bx1 - bx0), syOf = (v) => by0 + ((v - v0) / (v1 - v0)) * (by1 - by0);
  const uvToXZ = ([u, v]) => toWorld(sxOf(u), syOf(v));
  const [ax0, az0] = uvToXZ([0, 0]), [ax1, az1] = uvToXZ([1, 1]);
  const PW = ax1 - ax0, PD = az1 - az0; // the photograph's size in the world
  const mtW = (bx1 - bx0) * K;
  const unitPerM = mtW / (meta.widthM * (u1 - u0));
  const hm = (meta.hmax - meta.hmin) * unitPerM * LIFT;
  const height01 = (u, v) => {
    const x = Math.min(gw - 1.001, Math.max(0, u * (gw - 1))), y = Math.min(gh - 1.001, Math.max(0, v * (gh - 1)));
    const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j;
    const q = (a, b) => h[b * gw + a] / 65535;
    return (q(i, j) * (1 - fx) + q(i + 1, j) * fx) * (1 - fy) + (q(i, j + 1) * (1 - fx) + q(i + 1, j + 1) * fx) * fy;
  };
  const FLOOR = 0.006; // the lowest ground, a hair over the paper
  // the land comes down to the paper at the border, so the state sits in
  // the map flush, no step at its edge: a taper over the last few miles
  const segs = meta.ring.map((a, i) => [a, meta.ring[(i + 1) % meta.ring.length]]);
  const aspect = meta.heightM / meta.widthM;
  const edgeDist = (u, v) => {
    let d = 1e9;
    for (const [[ax, ay], [bx, by]] of segs) {
      const ex = bx - ax, ey = (by - ay) * aspect, px = u - ax, py = (v - ay) * aspect;
      const t = Math.max(0, Math.min(1, (px * ex + py * ey) / (ex * ex + ey * ey || 1)));
      d = Math.min(d, Math.hypot(px - ex * t, py - ey * t));
    }
    return d;
  };
  const TAPER = 0.035;
  // (worked out on a coarse grid and read between its points: exact
  //  distances for every vertex cost a phone a long stall)
  const TG = [128, Math.round(128 * aspect * 1.6) + 2];
  const tgrid = new Float32Array(TG[0] * TG[1]);
  for (let j = 0; j < TG[1]; j++)
    for (let i = 0; i < TG[0]; i++) {
      const k = Math.min(1, edgeDist(i / (TG[0] - 1), j / (TG[1] - 1)) / TAPER);
      tgrid[j * TG[0] + i] = k * k * (3 - 2 * k);
    }
  const taper = (u, v) => {
    const x = Math.min(TG[0] - 1.001, Math.max(0, u * (TG[0] - 1))), y = Math.min(TG[1] - 1.001, Math.max(0, v * (TG[1] - 1)));
    const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j, q = (a, b) => tgrid[b * TG[0] + a];
    return (q(i, j) * (1 - fx) + q(i + 1, j) * fx) * (1 - fy) + (q(i, j + 1) * (1 - fx) + q(i + 1, j + 1) * fx) * fy;
  };
  const yAt = (u, v) => FLOOR + height01(u, v) * hm * taper(u, v);
  const [mcx, mcz] = toWorld((bx0 + bx1) / 2, (by0 + by1) / 2);

  // ---- the canvas over the page ----
  const host = document.createElement("div");
  host.className = "m3d";
  host.innerHTML = `<canvas></canvas><div class="m3d-labels"></div><button class="pill m3d-flat" type="button">Flat map</button>`;
  document.body.appendChild(host);
  const canvas = host.querySelector("canvas"), labels = host.querySelector(".m3d-labels");
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(devicePixelRatio, small() ? 1.5 : 1.75));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, 1, 0.05, 400);

  // ---- the paper map: the same drawing as the flat one ----
  const PX = small() ? 2.2 : 4.2; // texture pixels per map unit
  const CUT = 24; // the paper the US is cut from reaches this far past the map
  const cutImg = await new Promise((res) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = here("paper/us-cut.webp"); });
  const PV = [VIEW[0] + CUT * 2, VIEW[1] + CUT * 2];
  const pc = document.createElement("canvas");
  pc.width = Math.round(PV[0] * PX); pc.height = Math.round(PV[1] * PX);
  const pg = pc.getContext("2d");
  pg.scale(PX, PX);
  pg.lineJoin = "round";
  // ink: Montana's dark outline, as on the flat map. Off once the land is up,
  // so no black band shows along the border under the ground.
  let inked = null, paperTex = null;
  const drawPaper = (ink) => {
    if (inked === ink) return;
    inked = ink;
    pg.clearRect(0, 0, PV[0], PV[1]);
    if (cutImg) pg.drawImage(cutImg, 0, 0, PV[0], PV[1]);
    pg.save();
    pg.translate(CUT, CUT);
    // Montana last, so its line is whole on every side
    for (const s of [...STATES].sort((x, y) => (x.name === "Montana") - (y.name === "Montana"))) {
      const p = new Path2D(s.d), mt = s.name === "Montana";
      pg.fillStyle = mt ? "#e09a4f" : "#ece3cb";
      pg.fill(p);
      pg.strokeStyle = mt && ink ? "#0c0908" : "#b8a684";
      pg.lineWidth = mt && ink ? 1.4 : 0.8;
      pg.stroke(p);
    }
    pg.restore();
    if (paperTex) paperTex.needsUpdate = true;
  };
  drawPaper(true);
  paperTex = new THREE.CanvasTexture(pc);
  paperTex.colorSpace = THREE.SRGBColorSpace;
  paperTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
  const paper = new THREE.Mesh(new THREE.PlaneGeometry(PV[0] * K, PV[1] * K), new THREE.MeshBasicMaterial({ map: paperTex, transparent: true, toneMapped: false }));
  paper.rotation.x = -Math.PI / 2;
  scene.add(paper);

  // ---- Montana's ground ----
  const tl = new THREE.TextureLoader();
  const load = (p, srgb) => new Promise((res) => tl.load(here(p), (t) => { if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = renderer.capabilities.getMaxAnisotropy(); res(t); }, undefined, () => res(null)));
  const [sat, nrm] = await Promise.all([load(small() ? "montana/sat-1k.jpg" : "montana/sat.jpg", true), load("montana/normal.jpg", false)]);
  // the outline as a mask over the photograph
  const mc = document.createElement("canvas");
  mc.width = 2048; mc.height = Math.round(2048 * PD / PW);
  const g = mc.getContext("2d");
  g.fillStyle = "#000"; g.fillRect(0, 0, mc.width, mc.height);
  g.fillStyle = "#fff"; g.beginPath();
  meta.ring.forEach(([u, v], i) => (i ? g.lineTo(u * mc.width, v * mc.height) : g.moveTo(u * mc.width, v * mc.height)));
  g.closePath(); g.fill();
  const mask = new THREE.CanvasTexture(mc);

  const st = small() ? 2 : 1; // phones: every other height
  const GW = Math.round((gw - 1) / st) + 1, GH = Math.round((gh - 1) / st) + 1;
  const geo = new THREE.PlaneGeometry(PW, PD, GW - 1, GH - 1);
  geo.rotateX(-Math.PI / 2);
  {
    const p = geo.attributes.position;
    for (let j = 0; j < GH; j++)
      for (let i = 0; i < GW; i++) {
        const u = i / (GW - 1), vv = j / (GH - 1);
        p.setY(j * GW + i, FLOOR + (st === 1 ? h[j * gw + i] / 65535 : height01(u, vv)) * hm * taper(u, vv));
      }
    geo.computeVertexNormals();
  }
  const mix = { value: 0 };
  const top = new THREE.MeshStandardMaterial({ map: sat, normalMap: nrm, normalScale: new THREE.Vector2(0, 0), alphaMap: mask, alphaTest: 0.5, roughness: 0.92, metalness: 0 });
  top.onBeforeCompile = (sh) => {
    sh.uniforms.uMix = mix;
    // flat, it is the paper's orange exactly (after the light and the tone
    // mapping, so straight above it matches the flat map to the pixel)
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", "#include <common>\nuniform float uMix;")
      .replace("#include <dithering_fragment>", "#include <dithering_fragment>\n gl_FragColor.rgb = mix(vec3(0.878, 0.604, 0.310), gl_FragColor.rgb, uMix);");
  };
  const land = new THREE.Mesh(geo, top);
  land.position.set(ax0 + PW / 2, 0, az0 + PD / 2);

  const rise = new THREE.Group(); // grows the ground up out of the paper
  rise.add(land);
  scene.add(rise);

  // light: a low summer sun from the south-west, the sky over it
  scene.add(new THREE.HemisphereLight(0xdfe8ff, 0x5b3f2c, 0.9));
  const sun = new THREE.DirectionalLight(0xfff1dc, 2.6);
  sun.position.set(-6, 7, 5);
  scene.add(sun);

  // ---- the towns: a pin each, its name in Cylar's hand ----
  const pins = meta.cities.map((c) => {
    const [x, z] = uvToXZ(c.uv), y = yAt(c.uv[0], c.uv[1]);
    const grp = new THREE.Group();
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 0.22, 6), new THREE.MeshBasicMaterial({ color: 0x0c0908 }));
    stem.position.y = 0.11;
    const head = new THREE.Mesh(new THREE.SphereGeometry(c.capital ? 0.04 : 0.032, 16, 12), new THREE.MeshStandardMaterial({ color: c.capital ? 0xe09a4f : 0xece3cb, roughness: 0.5 }));
    head.position.y = 0.24;
    grp.add(stem, head);
    grp.position.set(x, y, z);
    grp.scale.setScalar(0.001);
    scene.add(grp);
    const el = document.createElement("button");
    el.type = "button";
    el.className = "m3d-label hand" + (c.capital ? " capital" : "");
    el.textContent = c.n;
    el.onclick = (e) => { e.stopPropagation(); goTo(c); onPick && onPick(c.n); };
    labels.appendChild(el);
    return { c, grp, head, el, x, y, z };
  });
  const RANK = ["Billings", "Missoula", "Great Falls", "Bozeman", "Butte", "Kalispell"];
  let picked = null;
  const byRank = () => [...pins].sort((a, b) => (b === picked) - (a === picked) || b.c.capital - a.c.capital || RANK.indexOf(a.c.n) - RANK.indexOf(b.c.n));

  // ---- the camera ----
  const target = new THREE.Vector3();
  const cam = { r: 30, pol: 0.0001, az: 0, off: [0, 0] };
  function size() {
    renderer.setSize(innerWidth, innerHeight, false);
    camera.aspect = innerWidth / innerHeight;
    pins.forEach((p) => (p.w = p.h = 0));
  }
  size();
  const tanH = () => 2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
  // straight above, the paper exactly the size and place of the flat map
  function overhead() {
    const r = svgEl.getBoundingClientRect();
    const visW = innerWidth * (VIEW[0] * K) / r.width;
    return { r: visW / (tanH() * camera.aspect), off: [-(r.left + r.width / 2 - innerWidth / 2), -(r.top + r.height / 2 - innerHeight / 2)] };
  }
  // over Montana, tipped down, the state filling most of the screen
  function arrival() {
    const phone = camera.aspect < 1;
    const across = (mtW * (phone ? 1.15 : 1.55)) / (tanH() * camera.aspect);
    return { r: across, pol: phone ? 0.78 : 0.92, az: phone ? 0 : -0.12, x: mcx, z: mcz + (phone ? 0.15 : 0.35) };
  }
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

  // ---- the ground coming up out of the paper ----
  function setK(k) {
    rise.scale.y = Math.max(0.001, ease(Math.min(1, k)));
    rise.position.y = 0;
    mix.value = ease(Math.min(1, Math.max(0, (k - 0.1) / 0.6)));
    top.normalScale.set(mix.value, mix.value);
    const pk = Math.max(0, (k - 0.75) / 0.25);
    pins.forEach((p, i) => { p.grp.scale.setScalar(Math.max(0.001, ease(Math.min(1, Math.max(0, pk * 1.6 - i * 0.08))))); p.grp.position.y = p.y * rise.scale.y; });
    labels.style.opacity = pk;
    host.querySelector(".m3d-flat").style.opacity = pk;
  }
  const animate = (dur, step) => new Promise((res) => {
    const t0 = performance.now();
    const f = (t) => { const x = Math.min(1, (t - t0) / dur); step(x); if (x < 1) requestAnimationFrame(f); else res(); };
    requestAnimationFrame(f);
  });

  // ---- drag, pinch, scroll, tap ----
  const ptrs = new Map();
  let moved = 0, idle = 0, live = false, tw = null, pd = 0;
  canvas.addEventListener("pointerdown", (e) => { canvas.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; idle = 0; });
  canvas.addEventListener("pointermove", (e) => {
    if (!live || !ptrs.has(e.pointerId)) return;
    const [px, py] = ptrs.get(e.pointerId);
    const dx = e.clientX - px, dy = e.clientY - py;
    ptrs.set(e.pointerId, [e.clientX, e.clientY]);
    moved += Math.abs(dx) + Math.abs(dy);
    if (moved > 6) tw = null;
    if (ptrs.size === 1) {
      cam.az -= dx * 0.006;
      cam.pol = Math.min(1.2, Math.max(0.2, cam.pol - dy * 0.005));
    } else if (ptrs.size === 2) {
      const [a, b] = [...ptrs.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (pd) cam.r = Math.min(60, Math.max(1.5, cam.r * pd / d));
      pd = d;
    }
  });
  const up = (e) => {
    ptrs.delete(e.pointerId);
    if (ptrs.size < 2) pd = 0;
    if (live && moved < 6 && ptrs.size === 0) {
      // a tap: a town goes to it; Montana itself stays; anywhere else, back to flat
      const hit = pickTown(e.clientX, e.clientY);
      if (hit) { goTo(hit.c); onPick && onPick(hit.c.n); }
      else if (!onMontana(e.clientX, e.clientY)) onRequestClose && onRequestClose();
    }
  };
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", up);
  canvas.addEventListener("wheel", (e) => { if (!live) return; e.preventDefault(); cam.r = Math.min(60, Math.max(1.5, cam.r * Math.exp(e.deltaY * 0.0012))); idle = 0; }, { passive: false });
  host.querySelector(".m3d-flat").onclick = () => onRequestClose && onRequestClose();
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  const setRay = (x, y) => { ndc.set((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1); ray.setFromCamera(ndc, camera); };
  function pickTown(x, y) { setRay(x, y); const hits = ray.intersectObjects(pins.map((p) => p.head)); return hits.length ? pins.find((p) => p.head === hits[0].object) : null; }
  function onMontana(x, y) { setRay(x, y); return ray.intersectObjects([land]).length > 0; }
  function goTo(c) {
    picked = pins.find((p) => p.c === c) || null;
    const [x, z] = uvToXZ(c.uv);
    tw = { from: target.clone(), to: new THREE.Vector3(x, yAt(c.uv[0], c.uv[1]) * rise.scale.y, z), r0: cam.r, r1: Math.min(cam.r, mtW * 0.5), t0: performance.now() };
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
      if (idle > 5 && !ptrs.size && !tw) cam.az += dt * 0.04; // a slow drift when left alone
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
    // bigger town keeps its name (its pin stays: tap it for the name)
    const shown = [];
    for (const p of byRank()) {
      v.set(p.x, p.grp.position.y + 0.3 * p.grp.scale.y, p.z).project(camera);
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
  const onResize = () => size();
  addEventListener("resize", onResize);

  // ---- from straight above, down and in ----
  const o = overhead();
  target.set(0, 0, 0);
  Object.assign(cam, { r: o.r, pol: 0.0001, az: 0, off: o.off });
  setK(0);
  place();
  renderer.render(scene, camera);
  raf = requestAnimationFrame(frame);
  host.classList.add("show");
  setTimeout(() => (svgEl.style.visibility = "hidden"), 220);
  const a = arrival();
  await animate(1900, (x) => {
    const e = ease(x);
    target.set(a.x * e, 0, a.z * e);
    cam.r = o.r + (a.r - o.r) * e;
    cam.pol = 0.0001 + (a.pol - 0.0001) * ease(Math.min(1, x * 1.1));
    cam.az = a.az * e;
    cam.off = [o.off[0] * (1 - e), o.off[1] * (1 - e)];
    setK(Math.max(0, (x - 0.2) / 0.8));
    if (x > 0.3) drawPaper(false);
  });
  setK(1);
  live = true;

  return {
    async close() {
      live = false; tw = null;
      const o2 = overhead();
      const s = { r: cam.r, pol: cam.pol, az: cam.az, x: target.x, y: target.y, z: target.z };
      const azTo = Math.round(s.az / (Math.PI * 2)) * Math.PI * 2; // the short way round to north-up
      await animate(1500, (x) => {
        const e = ease(x);
        target.set(s.x * (1 - e), s.y * (1 - e), s.z * (1 - e));
        cam.r = s.r + (o2.r - s.r) * e;
        cam.pol = s.pol + (0.0001 - s.pol) * ease(Math.min(1, x * 1.1));
        cam.az = s.az + (azTo - s.az) * e;
        cam.off = [o2.off[0] * e, o2.off[1] * e];
        setK(1 - Math.min(1, x * 1.25));
        if (x > 0.75) drawPaper(true);
      });
      svgEl.style.visibility = "";
      host.classList.remove("show");
      await new Promise((r) => setTimeout(r, 200));
      cancelAnimationFrame(raf);
      removeEventListener("resize", onResize);
      scene.traverse((ob) => { if (ob.geometry) ob.geometry.dispose(); if (ob.material) for (const m of [].concat(ob.material)) { for (const key of ["map", "normalMap", "alphaMap"]) m[key] && m[key].dispose(); m.dispose(); } });
      renderer.dispose();
      host.remove();
    },
  };
}
