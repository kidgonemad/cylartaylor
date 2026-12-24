// The record player's arm and records, checked in numbers: node arm.cjs [address of world/], needs playwright.
// Its needle must come down in the grooves, keep its distance from the pivot, and never pass through a record,
// the spindle, the open cover; the records keep apart; the platter runs clockwise at 33 1/3 and stops when told.
const { chromium } = require("playwright"); (async () => {
  const at = process.argv[2] ?? "http://127.0.0.1:8134/world/", b = await chromium.launch(), p = await b.newPage(); p.on("pageerror", (e) => console.log("ERR", e.message));
  await p.route("**/arm.html", (r) => r.fulfill({ contentType: "text/html", body: `<!doctype html><script type="importmap">{"imports":{"three":"./vendor/three/three.module.js","three/addons/":"./vendor/three/addons/"}}</script>` }));
  await p.goto(at + "arm.html");
  const out = await p.evaluate(async () => {
    const THREE = await import("three"), { TURN, TIP, surface, pose, armAt } = await import("./deck.js"), { changer } = await import("./record.js"), bad = [], say = {}, no = (w, x) => { if (bad.length < 12) bad.push(w + " " + JSON.stringify(x)); };
    let ms = 0; const c = changer(() => ms), [sx, sz] = TURN.at, pv = new THREE.Vector3(...TURN.pivot), v = new THREE.Vector3(), tip = () => v.copy(TIP).applyMatrix4(TURN.uMove.value[3]), r = () => Math.hypot(tip().x - sx, v.z - sz), mm = (x) => +(x * 1000).toFixed(3), length = TIP.distanceTo(pv);
    // where a record's top is at radius q (deck.js disc: label, grooves, bead), and the highest point of the head over the needle
    const THICK = 0.0032, HEAD = 0.0282;
    const look = (what) => {
      const s = c.state, q = r(), y = v.y;
      if (Math.abs(tip().distanceTo(pv) - length) > 1e-6) no("needle off its circle", [what, mm(v.distanceTo(pv) - length)]);
      if (Math.abs(y - s.tip) > 1e-6) no("height", [what, mm(y - s.tip)]);
      if (q < 0.1509 && y < surface(s.n) - 1e-5) no("needle in a record", [what, mm(q), mm(y - surface(s.n))]);
      if (q < 0.0505 + 0.0003) no("needle on the label", [what, mm(q)]);
      if (q < 0.17) for (let k = 0; k < 5; k++) { const low = TURN.plate + k * TURN.thick + s.high[k]; if (low > surface(s.n) && low < y + HEAD) no("head in a waiting record", [what, k, mm(low - y - HEAD)]); }
      const o = [...s.high].map((h, k) => TURN.plate + (k + 0.5) * TURN.thick + h).sort((a, b) => a - b); for (let k = 1; k < 5; k++) if (o[k] - o[k - 1] < THICK - 1e-5) no("record in record", [what, k, mm(o[k] - o[k - 1])]);
      const hub = TURN.ledge + 4 * TURN.thick + s.over; for (let k = s.n; k < 5; k++) { const top = TURN.plate + (k + 1) * TURN.thick + s.high[k]; if (top > hub + 2e-4) no("record in the arm over it", [what, k, mm(top - hub)]); }
      // the head's far corner at rest and on its way: clear of the platter's edge until it is over it
      if (q > 0.1525 && q < 0.165 && y < 1.0215) no("low by the platter's edge", [what, mm(q), mm(y)]);
    };
    const run = (s, along, on, what, dt = 1 / 120) => { for (let t = 0; t < s; t += dt) { ms += dt * 1000; c.step(along, on); look(what); } };
    run(0.2, 0, false, "rest"); say.rest = { r: mm(r()), y: mm(tip().y) }; if (r() < 0.2) no("not on its rest", mm(r()));
    const at0 = c.state.spin; let when = 0, went = 0;
    when = ms / 1000; c.change(0, { needle: () => { say.first = { r: mm(r()), over: mm(tip().y - surface(c.state.n)), after: (ms / 1000 - when).toFixed(2) }; }, done: () => went++ }); run(4, 0, true, "start");
    const s1 = c.state.spin; run(0.3, 0, true, "turning"); say.turns = +(((c.state.spin - s1 + 6.28318530718) % 6.28318530718) / 0.3 / 6.28318530718 * 60).toFixed(2);
    // clockwise from above: what is at the right (+x) goes towards who stands before it (+z)
    v.set(sx + 0.1, 1, sz).applyMatrix4(new THREE.Matrix4().copy(TURN.uMove.value[1]).multiply(new THREE.Matrix4().copy(TURN.uMove.value[1]).invert())); const m0 = TURN.uMove.value[1].clone(); run(0.05, 0, true, "turning"); const w = v.set(sx + 0.1, 1, sz).applyMatrix4(m0.invert()).applyMatrix4(TURN.uMove.value[1]).z - sz; say.clockwise = w > 0;
    for (const [name, a] of [["first", 0], ["mid", 0.5], ["last", 1]]) { run(0.05, a, true, name); const want = TURN.first + (TURN.last - TURN.first) * a; say[name + "Groove"] = { r: mm(r()), off: mm(r() - want), over: mm(tip().y - surface(1)) }; }
    // the records turn with the platter
    { const d = TURN.uRec.value[0].y, s0 = c.state.spin; run(1, 1, true, "turning"); const f = (x) => ((x % 6.28318530718) + 6.28318530718) % 6.28318530718; say.together = Math.abs(f(TURN.uRec.value[0].y - d) - f(c.state.spin - s0)) < 1e-4; }
    { const s0 = performance.now(); let k = 1; const seen = []; for (; k < 12; k++) { let done = false; const t = ms; c.change(k % 5, { done: () => { done = true; } }); while (!done && ms - t < 20000) run(0.05, 0, true, "change " + k); seen.push([c.state.n, ((ms - t) / 1000).toFixed(1)]); run(0.2, 0.3, true, "song " + k); if (c.state.song[c.state.n - 1] !== k % 5) no("label", [k, c.state.song]); if (new Set(c.state.song).size !== 5) no("a song twice", c.state.song); if (Math.abs(r() - (TURN.first + (TURN.last - TURN.first) * 0.3)) > 1e-6 || Math.abs(tip().y - surface(c.state.n)) > 1e-6) no("not in the groove", [k, mm(r()), mm(v.y - surface(c.state.n))]); } say.changes = seen.join(" "); }
    // tapped again and again, at any moment
    { let s = 7; const R = () => ((s = (s * 16807) % 2147483647) / 2147483647); for (let k = 0; k < 160; k++) { c.change(Math.floor(R() * 5)); run(R() * 3.2, 0, true, "tap " + k, 1 / 60); } run(6, 0.2, true, "after the taps"); say.afterTaps = { busy: c.busy, over: mm(tip().y - surface(c.state.n)) }; }
    { let t = 0; const a = c.state.spin; while (c.state.speed > 0 && t < 20) { run(0.1, 0.2, false, "stopping"); t += 0.1; } say.stops = +t.toFixed(1); const s0 = c.state.spin; run(1, 0.2, false, "still"); if (c.state.spin !== s0) no("creeps", c.state.spin - s0); }
    return { say, bad };
  });
  console.log(JSON.stringify(out.say, null, 1)); console.log(out.bad.length ? "BAD\n" + out.bad.join("\n") : "ALL RIGHT"); await b.close(); process.exit(out.bad.length ? 1 : 0);
})();
