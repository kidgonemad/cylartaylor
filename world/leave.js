// Leaving the loading screen: the buffalo walks on, out at the right, and the
// paper comes apart behind him in drifts, as one scene of the Journey page
// passes into the next. The drifts are worked out small, on a canvas of its
// own, and drawn up soft: next to nothing for a phone, and no second picture
// for the card.
const LONG = 340, T = 256, LAST = 2100; // the canvas's longer side, the noise's tile, how long it all takes
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** One tile of billows, 0 to 1, the same at both its edges. */
function billows() {
  const out = new Float32Array(T * T); let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let n = 3, amp = 0.5; n <= 48; n *= 2, amp *= 0.52) {
    const g = Float32Array.from({ length: n * n }, rnd), s = T / n;
    for (let y = 0, i = 0; y < T; y++) {
      const v = y / s, y0 = Math.floor(v), fy = smooth(0, 1, v - y0), a = y0 * n, b = ((y0 + 1) % n) * n;
      for (let x = 0; x < T; x++, i++) {
        const u = x / s, x0 = Math.floor(u), x1 = (x0 + 1) % n, fx = smooth(0, 1, u - x0);
        const p = g[a + x0] + (g[a + x1] - g[a + x0]) * fx, q = g[b + x0] + (g[b + x1] - g[b + x0]) * fx;
        out[i] += amp * (1 - Math.abs(2 * (p + (q - p) * fy) - 1));
      }
    }
  }
  let lo = 9, hi = 0; for (const v of out) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  return out.map((v) => (v - lo) / (hi - lo));
}

/** Plays it over the loader and resolves once the place stands clear. */
export function leave(loader, still) {
  const root = document.documentElement, done = () => { loader.hidden = true; loader.classList.remove("leaving"); root.classList.remove("arriving"); };
  if (still || loader.classList.contains("plain")) { done(); return Promise.resolve(); }
  const W = innerWidth, H = innerHeight, k = LONG / Math.max(W, H), w = Math.max(8, Math.round(W * k)), h = Math.max(8, Math.round(H * k));
  const c = document.createElement("canvas"), g = c.getContext("2d"), pic = g.createImageData(w, h), px = pic.data, tile = billows();
  const [r0, g0, b0] = getComputedStyle(loader).backgroundColor.match(/[\d.]+/g).map(Number), him = loader.querySelector(".buffalo"), wide = him.offsetWidth;
  c.width = w; c.height = h; c.className = "drift";
  for (let i = 0; i < px.length; i += 4) { px[i] = r0; px[i + 1] = g0; px[i + 2] = b0; px[i + 3] = 255; }
  g.putImageData(pic, 0, 0); loader.prepend(c);
  root.classList.add("arriving"); loader.classList.add("leaving"); loader.hidden = true;
  return new Promise((end) => {
    let t = 0, last = 0;
    const draw = (now) => {
      // (its own clock: a frame that takes long holds it, and skips nothing)
      t += last ? Math.min(60, now - last) : 0; last = now;
      const u = Math.min(1, t / LAST), e = u * u * (3 - 2 * u), front = -1 + 2.02 * e;
      him.style.transform = `translate3d(${((W / 2 + wide) * Math.min(1.2, 1.35 * e)).toFixed(1)}px, 0, 0)`;
      const d1 = t * 0.012, d2 = t * 0.007;
      for (let y = 0, i = 3; y < h; y++) for (let x = 0; x < w; x++, i += 4) {
        const n = 0.62 * tile[(((y + d2) & 255) << 8) | ((x + 512 - d1) & 255)] + 0.38 * tile[(((y * 2 + 90) & 255) << 8) | ((x * 2 + d1) & 255)];
        // (gone where the front has passed, the thin places first)
        px[i] = 255 * smooth(0, 0.3, x / w + 0.9 * (n - 1) - front);
      }
      g.putImageData(pic, 0, 0);
      if (u < 1) return requestAnimationFrame(draw);
      c.remove(); loader.style.display = "none"; done(); end();
    };
    requestAnimationFrame(draw);
  });
}
