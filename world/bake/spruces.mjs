// SPDX-License-Identifier: AGPL-3.0-only
// The forest's sheet: sixteen spruces grown by the same rule as the ones by
// the walk (yard.js plantNear), each photographed once from the side, colour
// and the way every needle faces.
//   node bake/spruces.mjs <folder world/ is served from, as a URL> <folder for the raw tiles>
// then bake/spruces.py puts the tiles in one sheet.
import { createRequire } from "node:module";
import { writeFileSync } from "node:fs";
const { chromium } = createRequire(import.meta.url)("playwright");
const [, , site, out] = process.argv, W = 1024, H = 3072;
// r: spread, h: height, base: where the boughs begin, thin: 0 full to 1 bare,
// top: how much of the top is there, lean
const TREES = [
  { r: 2.2, h: 19, base: 3.4 }, { r: 2.6, h: 21, base: 4.6 }, { r: 1.7, h: 20, base: 5.5 }, { r: 2.15, h: 17, base: 2.2 },
  { r: 1.35, h: 18, base: 1.8 }, { r: 2.7, h: 22, base: 5.8, thin: 0.12 }, { r: 1.8, h: 15, base: 1.2 }, { r: 1.5, h: 22, base: 7.5, thin: 0.1 },
  { r: 2.2, h: 18, base: 3.0, thin: 0.3 }, { r: 1.2, h: 16, base: 2.6 }, { r: 2.1, h: 23, base: 8.5 }, { r: 1.9, h: 17, base: 4.2, thin: 0.42 },
  { r: 1.05, h: 9.5, base: 0.35, leaf: 0.72 }, { r: 0.72, h: 7, base: 0.2, leaf: 0.58 }, { r: 1.8, h: 16, base: 3.2, thin: 1 }, { r: 2.2, h: 19, base: 4.8, thin: 0.25, top: 0.86 },
];
const b = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const p = await b.newPage(); p.on("pageerror", (e) => console.log("ERR", e.message)); p.on("console", (m) => m.type() === "error" && console.log(m.text().slice(0, 600)));
await p.route("**/spruces.html", (r) => r.fulfill({ contentType: "text/html", body: '<script type="importmap">{"imports":{"three":"./vendor/three/three.module.js","three/addons/":"./vendor/three/addons/"}}</script>' }));
await p.goto(site + "/spruces.html");
await p.evaluate(async ([W, H]) => {
  const THREE = await import("three"), { leafTexture } = await import("./foliage.js"), V3 = (a, b, c) => new THREE.Vector3(a, b, c), HP = Math.PI / 2;
  const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
  const map = await leafTexture("./textures/trees/twigs.webp", { tiles: 2, cut: 0.3 }), nor = await new THREE.TextureLoader().loadAsync("./textures/trees/twigs-n.webp");
  nor.flipY = false; nor.needsUpdate = true;
  const R = new THREE.WebGLRenderer({ preserveDrawingBuffer: true, alpha: true, premultipliedAlpha: false }); R.setSize(W, H, false); R.setClearColor(0, 0); R.outputColorSpace = THREE.LinearSRGBColorSpace;
  const g = new THREE.PlaneGeometry(1, 1, 1, 2).rotateX(-HP).translate(0.5, 0, 0), q = g.attributes.position, uv = g.attributes.uv, n = g.attributes.normal;
  for (let i = 0; i < q.count; i++) { q.setY(i, -Math.abs(q.getZ(i)) * 0.3); uv.setXY(i, q.getX(i), q.getZ(i) + 0.5); const v = V3(0.35, 0.9, q.getZ(i) * 1.1).normalize(); n.setXYZ(i, v.x, v.y, v.z); }
  const w = new THREE.CylinderGeometry(0.0032, 0.0125, 1, 4, 2, true).rotateZ(-HP).translate(0.5, 0, 0), wq = w.attributes.position;
  for (let i = 0; i < wq.count; i++) { const f = wq.getX(i); wq.setXYZ(i, f * 0.86, wq.getY(i) - 0.16 * f * f, wq.getZ(i)); }
  const uN = { value: 0 };
  const vs = (leaf) => `attribute float aTile; varying vec2 vU; varying vec3 vN, vC, vP; void main(){ vU = ${leaf ? "(vec2(mod(aTile,2.),floor(aTile*.5))+uv)*.5" : "uv"}; vC = vec3(1.);
    vec4 p = vec4(position,1.); vec3 n = normal;
    #ifdef USE_INSTANCING
    p = instanceMatrix*p; n = mat3(instanceMatrix)*n; vC = instanceColor;
    #endif
    vP = p.xyz; vN = normalize((viewMatrix*vec4(n,0.)).xyz); gl_Position = projectionMatrix*viewMatrix*p; }`;
  const leafM = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { map: { value: map }, nor: { value: nor }, uN }, vertexShader: vs(true), fragmentShader: `uniform sampler2D map, nor; uniform float uN; varying vec2 vU; varying vec3 vN, vC, vP; void main(){ vec4 t = texture2D(map, vU); if (t.a < .3) discard;
    vec3 n = normalize(vN); if (n.z < 0.) n.z = -n.z*.5; vec3 k = texture2D(nor, vU).xyz*2.-1.; n = normalize(n + vec3(k.x, -k.y, 0.)*.45);
    gl_FragColor = vec4(uN > .5 ? n*.5+.5 : pow(clamp(t.rgb*vC*vec3(.62,.74,.7)*2.6,0.,1.), vec3(1./2.2)), 1.); }` });
  const woodM = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uN, uC: { value: new THREE.Color(0.055, 0.045, 0.04) } }, vertexShader: vs(false), fragmentShader: `uniform float uN; uniform vec3 uC; varying vec2 vU; varying vec3 vN, vC, vP; void main(){ vec3 n = normalize(vN); if (n.z < 0.) n = -n; float s = fract(sin(dot(floor(vP*vec3(60.,14.,60.)), vec3(12.9,78.2,37.7)))*43758.5); gl_FragColor = vec4(uN > .5 ? n*.5+.5 : pow(uC*vC*(.7+.6*s), vec3(1./2.2)), 1.); }` });
  window.shoot = (t, k) => {
    const scene = new THREE.Scene(), { r, h, base, thin = 0, top = 1, leaf: big = 1 } = t, step = 0.36 * big, sprays = [], boughs = [];
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.012 + (1 - top) * 0.5, h * 0.0115, h * top, 12, 24).translate(0, (h * top) / 2, 0), woodM.clone()); trunk.material.uniforms.uN = uN; trunk.material.uniforms.uC = { value: new THREE.Color(0.075, 0.062, 0.055) };
    { const a = trunk.geometry.attributes.position; for (let i = 0; i < a.count; i++) { const f = a.getY(i) / h; a.setX(i, a.getX(i) + Math.sin(f * 4 + k) * 0.12 * f); if (a.getY(i) < 0.5) { const e = 1 + (0.5 - a.getY(i)) * 0.8; a.setX(i, a.getX(i) * e); a.setZ(i, a.getZ(i) * e); } } }
    scene.add(trunk);
    for (let i = 0; i < 34; i++) { const y = 0.6 + hash(k * 61 + i) * base * 1.15, a = hash(k * 67 + i) * 6.283, l = 0.25 + hash(k * 71 + i) * 0.9; boughs.push([0, y, 0, a, l, 0.25 + hash(i) * 0.4, 0.9]); }
    let az = hash(k + 3) * 6.28, i = 0;
    for (let y = base; y < h * top - 0.12; y += step * (0.8 + hash(k * 31 + i) * 0.4), i++) {
      const f0 = (y - base) / (h - base), reach = (r * 1.25 * Math.pow(1 - f0, 0.9) + 0.09) * (f0 < 0.1 ? 0.62 + f0 * 3.8 : 1), m = f0 > 0.85 ? 5 : 8, broken = hash(k * 43 + i) < 0.08; az += 0.9;
      for (let j = 0; j < m; j++) {
        const s = k * 991 + i * 17 + j; if (hash(s + 11) < (broken ? 0.6 : 0.06)) continue;
        const L = reach * (0.5 + hash(s) * 0.72), A = az + (j / m) * 6.283 + (hash(s + 2) - 0.5) * 0.6, dr = 0.3 - f0 * 0.8 + (hash(s + 4) - 0.5) * 0.42, y0 = y + (hash(s + 1) - 0.5) * 0.25;
        const ux = Math.cos(A) * Math.cos(dr), uz = -Math.sin(A) * Math.cos(dr), c = Math.max(1, Math.round(L / (0.24 * big))), tip = (0.42 + 0.58 * Math.min(1, (1 - f0) * 3.2)) * big; boughs.push([0, y0, 0, A, L, dr, 1.6]);
        const bare = hash(s + 77) < thin;
        for (let e = 0; e <= c; e++) { if (bare && hash(s * 3 + e) < 0.95) continue; const f = 0.12 + (0.88 * e) / c, d = f * L * 0.86, side = e === c ? 0 : (e % 2 ? 1 : -1) * (0.75 + hash(s + e) * 0.45);
          sprays.push([ux * d, y0 - Math.sin(dr) * d - 0.16 * f * f * L, uz * d, A + side, (0.62 + hash(s + e + 9) * 0.36) * (1.1 - 0.3 * f) * tip, dr + 0.12 + (hash(s + e + 3) - 0.5) * 0.5, f, (y - base) / (h - base)]); }
      } }
    if (top === 1 && thin < 0.9) for (let j = 0; j < 7; j++) sprays.push([0, h - (0.12 + j * 0.13) * big, 0, j * 1.9, (0.3 + j * 0.035) * big, j ? -0.95 + j * 0.06 : -1.52, 0.8, 1]);
    const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, "YZX"), S = V3(1, 1, 1), T = V3(0, 0, 0), C = new THREE.Color();
    const stand = (geo, mat, list, leaf) => { geo = geo.clone(); const me = new THREE.InstancedMesh(geo, mat, list.length), tile = new Float32Array(list.length);
      list.forEach(([x, y, z, a, L, d, f, u], i) => { Q.setFromEuler(E.set(0, a, -d)); me.setMatrixAt(i, M.compose(T.set(x, y, z), Q, leaf ? S.set(L, L, L) : S.set(L, L * f, L * f))); tile[i] = Math.floor(hash(i + 5) * 4);
        const v = leaf ? (0.72 + hash(i) * 0.5) * (0.26 + 0.74 * f) * (0.7 + 0.3 * u) : 0.7 + 0.5 * hash(i); me.setColorAt(i, C.setRGB(v, v * (0.96 + hash(i + 7) * 0.08), v * 0.98)); });
      geo.setAttribute("aTile", new THREE.InstancedBufferAttribute(tile, 1)); me.frustumCulled = false; scene.add(me); };
    if (sprays.length) stand(g, leafM, sprays, true); stand(w, woodM, boughs, false);
    // the tile stands on the ground's line; a tree fills it to a hair under the top
    const HH = h * top * (top < 1 ? 1.012 : 1.02), WW = (HH * W) / H, cam = new THREE.OrthographicCamera(-WW / 2, WW / 2, HH, 0, 0.1, 60); cam.position.set(0, 0, 30); cam.updateMatrixWorld();
    const o = {}; for (const [name, v] of [["c", 0], ["n", 1]]) { uN.value = v; R.render(scene, cam); o[name] = R.domElement.toDataURL("image/png").split(",")[1]; }
    return { ...o, H: HH };
  };
}, [W, H]);
const info = [];
for (let k = 0; k < TREES.length; k++) { const t = await p.evaluate(([t, k]) => window.shoot(t, k), [TREES[k], k + 1]); for (const c of ["c", "n"]) writeFileSync(`${out}/${c}${k}.png`, Buffer.from(t[c], "base64")); info.push({ H: +t.H.toFixed(3) }); console.log(k, t.H.toFixed(2)); }
writeFileSync(`${out}/info.json`, JSON.stringify(info));
await b.close();
