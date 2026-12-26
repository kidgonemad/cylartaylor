// Leaving the loading screen: his postcard comes
// apart in drifts, as one scene of the Journey page
// passes into the next. The drifts are worked out small, on a canvas of its
// own, and drawn up soft: next to nothing for a phone.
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

/** The postcard as it stands on the screen, letters full, as one picture. */
function postcard(loader, W, H) {
  const k = Math.min(2, devicePixelRatio || 1), c = document.createElement("canvas"), g = c.getContext("2d");
  c.width = Math.round(W * k); c.height = Math.round(H * k); g.scale(k, k);
  g.fillStyle = getComputedStyle(loader).backgroundColor; g.fillRect(0, 0, W, H);
  const put = (to, img, r) => { if (img?.naturalWidth) to.drawImage(img, r.left, r.top, r.width, r.height); };
  put(g, loader.querySelector(".far img"), { left: 0, top: 0, width: W, height: H });
  const [face, green] = loader.querySelectorAll(".postcard img"), r = face.getBoundingClientRect(), upright = r.height < H - 1, lying = r.width < W - 1;
  if (upright || lying) { // (its edges run out into its colours, as in style.css)
    const e = c.cloneNode(), q = e.getContext("2d"), f = upright ? q.createLinearGradient(0, r.top, 0, r.bottom) : q.createLinearGradient(r.left, 0, r.right, 0), a = upright ? 0.12 : 0.1;
    for (const [at, v] of [[0, 0], [a, 1], [1 - a, 1], [1, 0]]) f.addColorStop(at, `rgba(0,0,0,${v})`);
    q.scale(k, k); put(q, face, r); q.globalCompositeOperation = "destination-in"; q.fillStyle = f; q.fillRect(0, 0, W, H);
    g.drawImage(e, 0, 0, W, H);
  } else put(g, face, r);
  put(g, green, loader.querySelector(".green").getBoundingClientRect());
  return c;
}

/** Plays it over the loader and resolves once the place stands clear. */
export function leave(loader, still) {
  const root = document.documentElement, done = () => { loader.hidden = true; loader.classList.remove("leaving"); root.classList.remove("arriving"); };
  if (still || loader.classList.contains("plain")) { done(); return Promise.resolve(); }
  const W = innerWidth, H = innerHeight, k = LONG / Math.max(W, H), w = Math.max(8, Math.round(W * k)), h = Math.max(8, Math.round(H * k));
  const c = document.createElement("canvas"), g = c.getContext("2d"), pic = g.createImageData(w, h), px = pic.data, tile = billows();
  const card = postcard(loader, W, H), show = document.createElement("canvas"), s = show.getContext("2d");
  c.width = w; c.height = h; show.width = card.width; show.height = card.height; show.className = "drift";
  s.drawImage(card, 0, 0); loader.prepend(show);
  root.classList.add("arriving"); loader.classList.add("leaving"); loader.hidden = true;
  return new Promise((end) => {
    let t = 0, last = 0;
    const draw = (now) => {
      // (its own clock: a frame that takes long holds it, and skips nothing)
      t += last ? Math.min(60, now - last) : 0; last = now;
      const u = Math.min(1, t / LAST), e = u * u * (3 - 2 * u), front = -1 + 2.02 * e;
      const d1 = t * 0.012, d2 = t * 0.007;
      for (let y = 0, i = 3; y < h; y++) for (let x = 0; x < w; x++, i += 4) {
        const n = 0.62 * tile[(((y + d2) & 255) << 8) | ((x + 512 - d1) & 255)] + 0.38 * tile[(((y * 2 + 90) & 255) << 8) | ((x * 2 + d1) & 255)];
        // (gone where the front has passed, the thin places first)
        px[i] = 255 * smooth(0, 0.3, x / w + 0.9 * (n - 1) - front);
      }
      g.putImageData(pic, 0, 0);
      s.globalCompositeOperation = "copy"; s.drawImage(c, 0, 0, show.width, show.height);
      s.globalCompositeOperation = "source-in"; s.drawImage(card, 0, 0);
      if (u < 1) return requestAnimationFrame(draw);
      show.remove(); loader.style.display = "none"; done(); end();
    };
    requestAnimationFrame(draw);
  });
}
