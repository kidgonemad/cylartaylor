// The yard as it stands on the page, as plain triangles for yard.mjs to trace light against.
//   node yard-tris.cjs high|low out.bin [port]      (needs playwright and a server on the folder above world/)
// out: Float32 corners (9 a triangle), then a byte of kind a triangle; the kinds' colours are in yard.mjs.
const { chromium, devices } = require("playwright"), fs = require("fs"), q = process.argv[2] || "high";
(async () => {
  const b = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const p = await b.newPage(q === "low" ? devices["iPhone 13"] : { viewport: { width: 320, height: 180 } });
  p.on("pageerror", (e) => console.log("PE", e.message));
  // (every plant drawn, wherever the camera looks)
  await p.route("**/flora.js", async (r) => { const f = await r.fetch(), t = await f.text(), a = "if (warm > 0) return void warm--;"; if (!t.includes(a)) throw new Error("flora.js changed"); await r.fulfill({ response: f, body: t.replace(a, "return;") }); });
  await p.goto(`http://127.0.0.1:${process.argv[4] || 8134}/world/?shot=3&still=1&dbg=day&quality=${q}`);
  await p.waitForFunction(() => window.__fv && document.getElementById("loader").hidden, null, { timeout: 150000, polling: 300 }); await p.waitForTimeout(3000);
  const n = await p.evaluate(() => {
    const { scene } = window.__fv, V = scene.position.constructor, M4 = scene.matrix.constructor; scene.updateMatrixWorld(true);
    const KIND = [["logs", 1], ["chink", 2], ["roof", 3], ["trim", 1], ["shutter", 3], ["shutterhung", 3], ["planks", 1], ["fence", 4], ["sawn", 4], ["barrel", 1], ["split", 4], ["bark", 1], ["sleeper", 1], ["dark", 3], ["pot", 3],
      ["stone", 5], ["ringstone", 5], ["ballast", 6], ["logbark", 1], ["fir wood", 7], ["poles", 1], ["farTrees", 7], ["backTrees", 7], ["binding", 1], ["wetstone", 5]];
    // (what was built in Blender: bake/blend)
    const BUILT = [["walls logs", 1], ["walls bits", 2], ["walls shutter", 3], ["roof steel", 4], ["roof stone", 5], ["roof timber", 1], ["yard ", 1], ["fireside logs", 1], ["fireside stones", 5], ["fireside guitar", 1], ["fireside things", 3]];
    const kind = (o) => {
      const n = o.name || "";
      if (n.startsWith("near firs")) return 20;
      if (n.startsWith("flora thicket tree wood")) return 7;
      if (n.startsWith("flora thicket tree tips")) return 0;
      if (/^flora (thicket (shrub|tree)|willow)/.test(n)) return 21;
      if (/^flora (rock|cliff)/.test(n)) return 5;
      if (/^flora (trunk|stump|rootball)/.test(n)) return 7;
      if (n.startsWith("flora")) return 0;
      const k = KIND.find((e) => e[0] === n); if (k) return k[1];
      const b = BUILT.find((e) => n.startsWith(e[0])); if (b) return b[1];
      // (the scans that stand about, the car the biggest: they have no name)
      return !n && o.material?.isMeshStandardMaterial && o.material.map && o.castShadow && o.geometry.index && !o.isInstancedMesh ? 8 : 0;
    };
    // (the freight's parts have some of the same names: it is not there most of the time)
    const train = new Set(); scene.traverse((o) => { if (o.name === "loco") (o.parent === scene ? [o] : [o.parent]).forEach((g) => g.traverse((c) => train.add(c))); });
    const tris = [], kinds = [], a = new V(), I = new M4(), W = new M4(), count = {};
    scene.traverse((o) => {
      if (!o.isMesh || train.has(o) || !o.visible) return; const k = kind(o); if (!k) return;
      const g = o.geometry, P = g.attributes.position, ix = g.index, n = ix ? ix.count : P.count, reps = o.isInstancedMesh ? o.count : 1, v = new Float32Array(P.count * 3);
      for (let r = 0; r < reps; r++) {
        if (o.isInstancedMesh) { o.getMatrixAt(r, I); W.multiplyMatrices(o.matrixWorld, I); } else W.copy(o.matrixWorld);
        for (let i = 0; i < P.count; i++) { a.fromBufferAttribute(P, i).applyMatrix4(W); v[i * 3] = a.x; v[i * 3 + 1] = a.y; v[i * 3 + 2] = a.z; }
        for (let i = 0; i < n; i += 3) {
          const t = [0, 1, 2].map((c) => (ix ? ix.getX(i + c) : i + c) * 3), x = v[t[0]], z = v[t[0] + 2]; if (Math.abs(x) > 48 || z < -40 || z > 34) continue;
          for (const c of t) tris.push(v[c], v[c + 1], v[c + 2]); kinds.push(k); count[(o.name || "scan").replace(/ ?\d+$/, "")] = (count[(o.name || "scan").replace(/ ?\d+$/, "")] || 0) + 1;
        }
      }
    });
    window.__t = new Uint8Array(new Float32Array(tris).buffer); window.__k = new Uint8Array(kinds);
    return [kinds.length, Object.entries(count).map(([k, v]) => k + " " + v).join(", ")];
  });
  console.log(q, n[0], "triangles:", n[1]);
  const pull = async (name) => { const out = []; for (let at = 0; ; at += 6e6) { const s = await p.evaluate(([w, at]) => { const c = window[w].subarray(at, at + 6e6); let s = ""; for (let i = 0; i < c.length; i += 32768) s += String.fromCharCode(...c.subarray(i, i + 32768)); return btoa(s); }, [name, at]); if (!s) break; out.push(Buffer.from(s, "base64")); } return Buffer.concat(out); };
  fs.writeFileSync(process.argv[3], Buffer.concat([await pull("__t"), await pull("__k")])); await b.close();
})();
