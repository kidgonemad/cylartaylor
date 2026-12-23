// SPDX-License-Identifier: AGPL-3.0-only
// The far forest's sheet: sixteen of the very trees that stand by the walk
// (yard.js plantNear), each photographed once from the side, colour and the
// way every needle faces.
//   node bake/firs.mjs <folder world/ is served from, as a URL> <folder for the raw tiles>
// then bake/spruces.py puts the tiles in one sheet.
import { createRequire } from "node:module";
import { writeFileSync } from "node:fs";
const { chromium } = createRequire(import.meta.url)("playwright");
const [, , site, out] = process.argv, W = 1024, H = 3072;
// h high, slim its spread to its height, old: how much of the stem is bare (yard.js: old ones hang their boughs)
const TREES = [
  { h: 19, slim: 0.115, old: 0.12 }, { h: 17, slim: 0.13, old: 0.17 }, { h: 21, slim: 0.105, old: 0.2 }, { h: 16, slim: 0.14, old: 0.1 },
  { h: 18, slim: 0.12, old: 0.26 }, { h: 20, slim: 0.122, old: 0.14 }, { h: 15, slim: 0.142, old: 0.07 }, { h: 17, slim: 0.112, old: 0.32 },
  { h: 22, slim: 0.1, old: 0.23 }, { h: 16, slim: 0.127, old: 0.18 }, { h: 14, slim: 0.05, old: 0.72 }, { h: 18.5, slim: 0.132, old: 0.1 },
  { h: 8, slim: 0.17 }, { h: 6, slim: 0.2 }, { h: 10, slim: 0.165 }, { h: 4.5, slim: 0.21 },
];
const b = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const p = await b.newPage(); p.on("pageerror", (e) => console.log("ERR", e.message)); p.on("console", (m) => m.type() === "error" && console.log(m.text().slice(0, 600)));
await p.route("**/firs.html", (r) => r.fulfill({ contentType: "text/html", body: '<script type="importmap">{"imports":{"three":"./vendor/three/three.module.js","three/addons/":"./vendor/three/addons/"}}</script>' }));
await p.goto(site + "/firs.html");
await p.evaluate(async ([W, H, TREES]) => {
  const THREE = await import("three"), { plantNear } = await import("./yard.js"), scene = new THREE.Scene(), uN = { value: 0 };
  const R = new THREE.WebGLRenderer({ preserveDrawingBuffer: true, alpha: true, premultipliedAlpha: false, antialias: false }); R.setSize(W, H, false); R.setClearColor(0, 0); R.outputColorSpace = THREE.LinearSRGBColorSpace; (await import("./tex.js")).packedFor(R);
  // (each in its own place, forty metres on)
  const young = TREES.map((t, k) => [k * 40, 0, t.h, true, t.slim, t.old ?? 0]);
  await plantNear(scene, null, [], { dense: 1.7, young, bark: () => new THREE.MeshStandardMaterial({ color: new THREE.Color(0.075, 0.056, 0.045), roughness: 1 }) });
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const m = o.material; if (m.userData.shot) return; m.userData.shot = true; m.color.multiplyScalar(o.name === "fir wood" ? 1 : 1.7);
    const ob = m.onBeforeCompile, key = m.customProgramCacheKey();
    m.alphaToCoverage = false;
    m.onBeforeCompile = (s, r) => { ob(s, r); s.uniforms.uN = uN; s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nuniform float uN;").replace(/\}\s*$/, "vec3 fvN = normal; if (fvN.z < 0.0) fvN.z = -fvN.z * 0.5; gl_FragColor = vec4(uN > 0.5 ? normalize(fvN) * 0.5 + 0.5 : pow(clamp(diffuseColor.rgb * mix(0.22, 1.0, smoothstep(-1.1, 1.3, 6.0 - vViewPosition.z)), 0.0, 1.0), vec3(1.0 / 2.2)), 1.0); }"); };
    m.customProgramCacheKey = () => key + "-shot"; m.needsUpdate = true;
  });
  window.shoot = (t, k) => {
    const HH = t.h * 1.02 * (t.pad ?? 1), WW = (HH * W) / H, cam = new THREE.OrthographicCamera(-WW / 2, WW / 2, HH, 0, -30, 30); cam.position.set(k * 40, 0, 6); cam.updateMatrixWorld();
    const o = {}; for (const [name, v] of [["c", 0], ["n", 1]]) { uN.value = v; R.render(scene, cam); o[name] = R.domElement.toDataURL("image/png").split(",")[1]; }
    return { ...o, H: HH };
  };
}, [W, H, TREES]);
const info = [];
for (let k = 0; k < TREES.length; k++) { const t = await p.evaluate(([t, k]) => window.shoot(t, k), [TREES[k], k]); for (const c of ["c", "n"]) writeFileSync(`${out}/${c}${k}.png`, Buffer.from(t[c], "base64")); info.push({ H: +t.H.toFixed(3) }); console.log(k); }
writeFileSync(`${out}/info.json`, JSON.stringify(info));
await b.close();
