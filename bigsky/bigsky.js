// Big Sky: a hand-painted Montana sunset.
// Watercolour is built the slow way (dozens of see-through glazes of a wobbly shape),
// painted once into layers; ink lines are pen strokes with pressure, and the moving
// parts (trees, grass, birds, water, smoke) are drawn every frame on top.
import { createMusic } from '../shared/music.js';
import { PLATFORMS } from '../shared/platforms.js';

const cv = document.getElementById('sky');
const ctx = cv.getContext('2d');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const INK = '#2b2420';

// ---------- helpers ----------
const rng = (seed = 1) => { let s = (seed * 2654435761) >>> 0 || 1; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; };
const gauss = R => () => { let u = 0; while (!u) u = R(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(6.2832 * R()); };
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const hex = h => h[0] === '#' ? [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)) : h.match(/\d+/g).map(Number);
const mix = (a, b, t) => { const A = hex(a), B = hex(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',')})`; };
const rgba = (c, a) => { const [r, g, b] = hex(c); return `rgba(${r},${g},${b},${a})`; };
const canvas = (w, h, q, pad = 0) => { const c = document.createElement('canvas'); c.width = Math.ceil((w + pad * 2) * q); c.height = Math.ceil(h * q); const x = c.getContext('2d'); x.scale(q, q); x.translate(pad, 0); return [c, x]; };

function subdivide(pts, maxLen, closed = true) {
  const out = [], n = pts.length, segs = closed ? n : n - 1;
  for (let i = 0; i < segs; i++) { const a = pts[i], b = pts[(i + 1) % n], k = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / maxLen));
    for (let j = 0; j < k; j++) out.push([a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k]); }
  if (!closed) out.push(pts[n - 1]);
  return out;
}
function deform(pts, depth, amp, g) { // midpoint displacement: each pass adds a wobbly point between every two
  let p = pts;
  for (let d = 0; d < depth; d++, amp *= .55) {
    const np = [];
    for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length];
      np.push([a[0] + g() * amp * .35, a[1] + g() * amp * .35], [(a[0] + b[0]) / 2 + g() * amp, (a[1] + b[1]) / 2 + g() * amp]); }
    p = np;
  }
  return p;
}
function fillPoly(c, p) { c.beginPath(); c.moveTo(p[0][0], p[0][1]); for (let i = 1; i < p.length; i++) c.lineTo(p[i][0], p[i][1]); c.closePath(); c.fill(); }

// watercolour: many faint glazes of a wobbly version of the shape, darker where they pile up at the edge
function paint(c, poly, color, { layers = 22, alpha = .055, amp = 8, seed = 1, edge = true, maxLen = 28 } = {}) {
  const g = gauss(rng(seed)), base = deform(subdivide(poly, maxLen), 1, amp, g);
  c.fillStyle = rgba(color, alpha);
  for (let l = 0; l < layers; l++) fillPoly(c, deform(base, 3, amp * (.6 + (l % 3) * .25), g));
  if (edge) { c.strokeStyle = rgba(mix(color, '#2b2034', .35), .12); c.lineWidth = 1.6; c.beginPath(); const e = deform(base, 2, amp * .4, g);
    c.moveTo(e[0][0], e[0][1]); e.forEach(q => c.lineTo(q[0], q[1])); c.closePath(); c.stroke(); }
}
// pen stroke with pressure: thin at the ends, fuller in the middle, a little wobble
function pen(c, pts, { w = 1.8, wob = 1.6, seed = 1, color = INK, alpha = 1, taper = true } = {}) {
  const R = rng(seed), p = subdivide(pts, 7, false).map(q => [q[0] + (R() - .5) * wob, q[1] + (R() - .5) * wob]);
  c.strokeStyle = color; c.globalAlpha = alpha; c.lineCap = 'round'; c.lineJoin = 'round';
  for (let i = 0; i < p.length - 1; i++) { const t = i / (p.length - 1);
    c.lineWidth = w * (taper ? .35 + .65 * Math.sin(Math.PI * clamp(t * 1.05)) : 1) * (.85 + R() * .3);
    c.beginPath(); c.moveTo(p[i][0], p[i][1]); c.lineTo(p[i + 1][0], p[i + 1][1]); c.stroke(); }
  c.globalAlpha = 1;
}
// coloured-pencil hatching inside a shape
function hatch(c, poly, color, { gap = 5, ang = -1, alpha = .35, seed = 1, w = .9 } = {}) {
  const R = rng(seed); c.save(); c.beginPath(); c.moveTo(poly[0][0], poly[0][1]); poly.forEach(q => c.lineTo(q[0], q[1])); c.closePath(); c.clip();
  const xs = poly.map(q => q[0]), ys = poly.map(q => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const dx = Math.cos(ang), dy = Math.sin(ang), L = (x1 - x0) + (y1 - y0), mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
  c.strokeStyle = color; c.lineCap = 'round';
  for (let o = -L; o < L; o += gap * (.7 + R() * .6)) { const cx = mx - dy * o, cy = my + dx * o, a = (R() - .5) * .12;
    c.globalAlpha = alpha * (.5 + R() * .6); c.lineWidth = w * (.6 + R() * .8);
    c.beginPath(); c.moveTo(cx - (dx + a) * L, cy - (dy - a) * L); c.lineTo(cx + (dx + a) * L, cy + (dy - a) * L); c.stroke(); }
  c.restore(); c.globalAlpha = 1;
}

// a contour drawn as a few separate pen strokes with small gaps, like a quick sketch
function sketch(c, line, seed) {
  const R = rng(seed), p = subdivide(line, 12, false); let i = 0;
  while (i < p.length - 2) { const n = 6 + Math.floor(R() * 14), seg = p.slice(i, Math.min(p.length, i + n));
    if (seg.length > 1) pen(c, seg, { w: 1.6, wob: 1.2, seed: seed + i, alpha: .7 }); i += n + (R() < .35 ? 1 : 0); }
}

// ---------- scene ----------
let W, H, DPR, Q, S, L = {}, layers = {}, sprites = {}, ridges = [], nearTrees = [], frontTrees = [], grass = [], stars = [], flies = [], clouds = [], stormClouds = [];
const PH = [ // sky per time of day: [top, middle, low, horizon glow]
  ['#8fa6d6', '#c9a8c8', '#f4b48a', '#ffd88a'],
  ['#4d4f93', '#9a5c8f', '#e7795f', '#f6a55c'],
  ['#12173d', '#1f2552', '#2f3268', '#453f78'],
];

function ridgeLine(seed, base, top, rough, peaks) { // jagged Rocky Mountain skyline
  const R = rng(seed), n = 257, ys = new Array(n).fill(0);
  let step = n - 1, amp = 1;
  ys[0] = R(); ys[n - 1] = R();
  while (step > 1) { const h = step / 2; for (let i = h; i < n; i += step) ys[i] = (ys[i - h] + ys[i + h]) / 2 + (R() - .5) * amp; amp *= rough; step = h; }
  for (let k = 0; k < peaks; k++) { const c = Math.floor(R() * n), wdt = 10 + R() * 22, hh = .5 + R() * .7; for (let i = 0; i < n; i++) ys[i] += hh * Math.max(0, 1 - Math.abs(i - c) / wdt) ** 1.4; }
  const mn = Math.min(...ys), mxv = Math.max(...ys);
  return ys.map((v, i) => [-40 + (W + 80) * i / (n - 1), base - (base - top) * ((v - mn) / (mxv - mn))]);
}

function hillY(x) { // height of the near shore at x, from the hill outline
  const p = L.hill, i = clamp(1 + Math.floor((x + 40) / (30 * S)), 1, p.length - 3), a = p[i], b = p[i + 1];
  return a[1] + (b[1] - a[1]) * clamp((x - a[0]) / (b[0] - a[0]));
}
function build() {
  DPR = Math.min(1.5, devicePixelRatio || 1); W = innerWidth; H = innerHeight; Q = Math.min(DPR, 1.25);
  cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR);
  S = clamp(Math.min(W / 1300, H / 800), .6, 1.3);
  const tall = H > W;
  L.horizon = H * (tall ? .57 : .6); L.shore = H * (tall ? .71 : .75); L.meadow = H * (tall ? .83 : .86);

  // paper
  const [pc, px] = canvas(W, H, 1), R = rng(9);
  px.fillStyle = '#f2e8d2'; px.fillRect(0, 0, W, H);
  const id = px.getImageData(0, 0, pc.width, pc.height), a = id.data;
  for (let i = 0; i < a.length; i += 4) { const n = (R() - .5) * 16; a[i] += n; a[i + 1] += n; a[i + 2] += n * .8; }
  px.putImageData(id, 0, 0);
  px.strokeStyle = 'rgba(120,95,70,.06)';
  for (let i = 0; i < W * H / 2200; i++) { const x = R() * W, y = R() * H, an = R() * 6.28, l = 5 + R() * 20; px.beginPath(); px.moveTo(x, y); px.quadraticCurveTo(x + Math.cos(an) * l, y + Math.sin(an + 1) * l, x + Math.cos(an) * l * 1.5, y + Math.sin(an) * l); px.stroke(); }
  const vg = px.createRadialGradient(W / 2, H / 2, Math.min(W, H) * .35, W / 2, H / 2, Math.max(W, H) * .78); vg.addColorStop(0, 'rgba(90,60,40,0)'); vg.addColorStop(1, 'rgba(90,60,40,.2)');
  px.fillStyle = vg; px.fillRect(0, 0, W, H);
  layers.paper = pc;

  // skies for golden hour, dusk and night (cross-faded while you slide)
  layers.skies = PH.map((cols, k) => {
    const [c, x] = canvas(W, L.horizon + 30, Q), bands = [[0, .42, cols[0]], [.25, .68, cols[1]], [.5, .9, cols[2]], [.78, 1.05, cols[3]]];
    bands.forEach(([y0, y1, col], i) => paint(x, [[-30, L.horizon * y0], [W + 30, L.horizon * y0], [W + 30, L.horizon * y1 + 20], [-30, L.horizon * y1 + 20]], col, { layers: 26, alpha: .07, amp: 26, seed: 10 + i + k * 7, maxLen: 60, edge: false }));
    const Rs = rng(30 + k);
    for (let i = 0; i < 7; i++) { const cy = L.horizon * (.2 + Rs() * .65), cx = Rs() * W, w = (160 + Rs() * 260) * S, h = (8 + Rs() * 14) * S;
      paint(x, [[cx - w, cy], [cx - w * .3, cy - h], [cx + w * .5, cy - h * .7], [cx + w, cy], [cx + w * .2, cy + h * .6], [cx - w * .5, cy + h * .5]], k === 2 ? '#3a3d78' : i % 2 ? '#f7c9a8' : '#e9a3a8', { layers: 14, alpha: .06, amp: 12, seed: 50 + i + k * 9, edge: false }); }
    return c;
  });

  // mountains: four ranges, paler and bluer the farther they are; then the lake
  const [bc, bx] = canvas(W, H, Q, 40);
  const RANGES = [
    { top: L.horizon - H * .34, col: '#c3b6dc', shade: '#9f92c4', rough: .58, peaks: 3, snow: .16 },
    { top: L.horizon - H * .27, col: '#a493c9', shade: '#7c6eaa', rough: .55, peaks: 4, snow: .2 },
    { top: L.horizon - H * .17, col: '#7279ae', shade: '#555b92', rough: .52, peaks: 4, snow: 0 },
    { top: L.horizon - H * .08, col: '#4e6d79', shade: '#3c5560', rough: .5, peaks: 5, snow: 0 },
  ];
  ridges = RANGES.map((r, i) => {
    const line = ridgeLine(7 + i * 13, L.horizon + 4, r.top, r.rough, r.peaks), poly = [...line, [W + 40, L.horizon + 10], [-40, L.horizon + 10]];
    paint(bx, poly, r.col, { layers: 24, alpha: .07, amp: 5, seed: 100 + i, maxLen: 18 });
    // shade: slopes that face away from the sun get hatched
    for (let j = 2; j < line.length - 2; j++) { const [x0, y0] = line[j], [x1, y1] = line[j + 1]; if (y1 > y0 + .5 && x1 < W * .62) {
      hatch(bx, [[x0, y0], [x1, y1], [x1 + (y1 - y0) * .3, L.horizon + 4], [x0 + (L.horizon - y0) * .25, L.horizon + 4]], r.shade, { gap: 4.5, ang: -1.15, alpha: .22, seed: i * 1000 + j }); } }
    if (r.snow) { const Rn = rng(200 + i), d = (L.horizon - r.top) * r.snow, snow = [...line, ...line.slice().reverse().map(([x, y]) => [x, y + d * (.4 + Rn() * .9)])];
      bx.save(); bx.beginPath(); bx.moveTo(poly[0][0], poly[0][1]); poly.forEach(q => bx.lineTo(q[0], q[1])); bx.closePath(); bx.clip();
      paint(bx, snow, '#fffbf3', { layers: 16, alpha: .12, amp: 3, seed: 300 + i, maxLen: 14 }); bx.restore(); }
    pen(bx, line.filter((_, j) => j % 2 === 0), { w: .5 + i * .35, wob: 1.2, seed: 40 + i * 5, alpha: .5 + i * .12, taper: false });
    return { line };
  });
  // dark forest along the far shore
  const Rf = rng(77), forest = [[-40, L.horizon + 6]];
  for (let x = -40; x < W + 40; x += (5 + Rf() * 7) * S) { const h = (6 + Rf() * 14) * S; forest.push([x, L.horizon + 2 - h * .4], [x + 3 * S, L.horizon + 2 - h], [x + 6 * S, L.horizon + 2 - h * .45]); }
  forest.push([W + 40, L.horizon + 8]);
  paint(bx, forest, '#2f4d45', { layers: 18, alpha: .1, amp: 1.5, seed: 400, maxLen: 8 });
  // lake
  [['#9cc3d4', 0, .5], ['#6fa2bd', .3, 1.1]].forEach(([col, a0, a1], i) => paint(bx, [[-30, L.horizon + (L.shore - L.horizon) * a0 + 3], [W + 30, L.horizon + (L.shore - L.horizon) * a0 + 3], [W + 30, L.horizon + (L.shore - L.horizon) * a1 + 30], [-30, L.horizon + (L.shore - L.horizon) * a1 + 30]], col, { layers: 20, alpha: .07, amp: 10, seed: 500 + i, maxLen: 50, edge: false }));
  layers.back = bc;

  // near shore hills
  const [mc, mx2] = canvas(W, H, Q, 40), hill = [[-40, H]];
  for (let x = -40; x <= W + 40; x += 30 * S) hill.push([x, L.shore + Math.sin(x / (240 * S)) * 14 * S + Math.sin(x / (90 * S) + 1) * 5 * S
    - 20 * S * Math.exp(-(((x - W * .2) / (85 * S)) ** 2))]); // a grassy knoll for the cabin to stand on
  hill.push([W + 40, H]);
  paint(mx2, hill, '#6f9a5e', { layers: 24, alpha: .075, amp: 5, seed: 600 });
  paint(mx2, hill.map(([x, y]) => [x, y + 14 * S]), '#557f4c', { layers: 12, alpha: .06, amp: 9, seed: 601, edge: false });
  hatch(mx2, hill, '#3e6b44', { gap: 6, ang: -.5, alpha: .12, seed: 602 });
  sketch(mx2, hill.slice(1, -1), 61);
  L.hill = hill; L.track = 7 * S;
  // railway along the shore: a gravel bed, ties and a rail
  const rail = hill.slice(1, -1).map(([x, y]) => [x, y + L.track]);
  paint(mx2, [...rail.map(([x, y]) => [x, y - 1 * S]), ...rail.slice().reverse().map(([x, y]) => [x, y + 4 * S])], '#7d6a5a', { layers: 10, alpha: .12, amp: 1.5, seed: 640, maxLen: 30, edge: false });
  for (let x = -36, i = 0; x < W + 40; x += 9 * S, i++) { const y = hillY(x) + L.track; pen(mx2, [[x, y], [x - .6 * S, y + 3.4 * S]], { w: 1.3 * S, wob: .4, seed: 650 + i, alpha: .55, taper: false }); }
  pen(mx2, rail, { w: 1.5 * S, wob: .6, seed: 660, taper: false });
  layers.mid = mc;

  // foreground meadow
  const [fc, fx] = canvas(W, H, Q, 40), mead = [[-40, H + 10]];
  for (let x = -40; x <= W + 40; x += 30 * S) mead.push([x, L.meadow + Math.sin(x / (300 * S) + 2) * 10 * S]);
  mead.push([W + 40, H + 10]);
  paint(fx, mead, '#a8b866', { layers: 24, alpha: .08, amp: 6, seed: 700 });
  paint(fx, mead.map(([x, y]) => [x, y + 40 * S]), '#c9b45e', { layers: 14, alpha: .07, amp: 14, seed: 701, edge: false });
  hatch(fx, mead, '#6e7f3a', { gap: 5, ang: -1.35, alpha: .16, seed: 702 });
  sketch(fx, mead.slice(1, -1), 91);
  layers.front = fc; L.mead = mead;

  // sprites: three ink versions of each so the lines shimmer like hand-drawn animation
  const pineSprite = (seed, h) => {
    const w = h * .62, pad = 10, [base, bx2] = canvas(w + pad * 2, h + pad, Q), Rp = rng(seed);
    const cx = w / 2 + pad, sil = [[cx, 2]];
    for (let i = 1; i <= 7; i++) { const y = h * (.06 + i * .12), hw = w * (.08 + i * .062); sil.push([cx + hw, y], [cx + hw * .45, y - h * .03]); }
    for (let i = 7; i >= 1; i--) { const y = h * (.06 + i * .12), hw = w * (.08 + i * .062); sil.push([cx - hw * .45, y - h * .03], [cx - hw, y]); }
    paint(bx2, sil, '#3f6b52', { layers: 16, alpha: .1, amp: 2.5, seed, maxLen: 10 });
    bx2.save(); bx2.beginPath(); bx2.rect(cx, 0, w, h); bx2.clip(); paint(bx2, sil, '#24443a', { layers: 10, alpha: .08, amp: 2.5, seed: seed + 1, maxLen: 10, edge: false }); bx2.restore();
    return [0, 1, 2].map(v => { const [c, x] = canvas(w + pad * 2, h + pad, Q); x.drawImage(base, 0, 0, w + pad * 2, h + pad);
      pen(x, [[cx, h * .02], [cx + .5, h + 2]], { w: 1.6 * S, seed: seed * 9 + v });
      for (let i = 1; i <= 8; i++) { const y = h * (.04 + i * .105), hw = w * (.07 + i * .055);
        pen(x, [[cx, y - h * .02], [cx + hw * .55, y - h * .005 + (Rp() - .5) * 2], [cx + hw, y + h * .03]], { w: 1.2 * S, seed: seed * 31 + i * 3 + v * 101 });
        pen(x, [[cx, y - h * .02], [cx - hw * .55, y - h * .005 + (Rp() - .5) * 2], [cx - hw, y + h * .03]], { w: 1.2 * S, seed: seed * 37 + i * 5 + v * 103 }); }
      return { c, w: w + pad * 2, h: h + pad, ax: cx }; });
  };
  const aspenSprite = (seed, h) => {
    const w = h * .7, pad = 10, cx = w / 2 + pad, [base, b] = canvas(w + pad * 2, h + pad, Q), Ra = rng(seed);
    paint(b, [[cx - 2.5 * S, h], [cx - 1.5 * S, h * .38], [cx + 1.5 * S, h * .38], [cx + 2.5 * S, h]], '#e9e2d4', { layers: 8, alpha: .2, amp: 1, seed, maxLen: 8 });
    const cols = ['#f2b84b', '#e9973a', '#f6cf62', '#d98b3a', '#9fae55'];
    for (let i = 0; i < 46; i++) { const a2 = Ra() * 6.28, r = Math.sqrt(Ra()) * w * .36, x = cx + Math.cos(a2) * r, y = h * .34 + Math.sin(a2) * r * .8, s2 = (4 + Ra() * 6) * S;
      paint(b, [[x - s2, y], [x, y - s2 * .8], [x + s2, y], [x, y + s2 * .8]], cols[i % 5], { layers: 4, alpha: .22, amp: 1.5, seed: seed * 50 + i, edge: false, maxLen: 6 }); }
    return [0, 1, 2].map(v => { const [c, x] = canvas(w + pad * 2, h + pad, Q); x.drawImage(base, 0, 0, w + pad * 2, h + pad);
      pen(x, [[cx - 2.5 * S, h], [cx - 1.5 * S, h * .42]], { w: 1.2 * S, seed: seed + v * 7 }); pen(x, [[cx + 2.5 * S, h], [cx + 1.5 * S, h * .42]], { w: 1.2 * S, seed: seed + 3 + v * 7 });
      for (let i = 0; i < 4; i++) pen(x, [[cx - 2 * S, h * (.55 + i * .1)], [cx + 1 * S, h * (.55 + i * .1) + 1]], { w: 1.4 * S, seed: seed + 20 + i + v * 11 });
      for (let i = 0; i < 9; i++) { const a2 = i / 9 * 6.28, r = w * .33, x0 = cx + Math.cos(a2) * r, y0 = h * .34 + Math.sin(a2) * r * .8;
        pen(x, [[x0, y0], [x0 + 4 * S, y0 - 3 * S], [x0 + 7 * S, y0 + 1 * S]], { w: .9 * S, seed: seed + 40 + i + v * 13, alpha: .8 }); }
      return { c, w: w + pad * 2, h: h + pad, ax: cx }; });
  };
  const cabinSprite = () => {
    const w = 120 * S, h = 96 * S, pad = 10, [base, b] = canvas(w + pad * 2, h + pad, Q), x0 = pad + 12 * S, x1 = pad + w - 12 * S, yb = h, yw = h * .52, ytop = h * .12;
    paint(b, [[x0, yb], [x1, yb], [x1, yw], [x0, yw]], '#b5794c', { layers: 14, alpha: .12, amp: 1.5, seed: 801, maxLen: 10 });
    paint(b, [[x1 - 26 * S, yw - 4], [x1 - 26 * S, ytop + 6 * S], [x1 - 14 * S, ytop + 6 * S], [x1 - 14 * S, yw - 4]], '#8c8794', { layers: 10, alpha: .14, amp: 1, seed: 802, maxLen: 8 });
    paint(b, [[pad, yw + 4 * S], [pad + w / 2, ytop + 8 * S], [pad + w, yw + 4 * S]], '#b84a34', { layers: 14, alpha: .12, amp: 1.5, seed: 803, maxLen: 10 });
    return [0, 1, 2].map(v => { const [c, x] = canvas(w + pad * 2, h + pad, Q); x.drawImage(base, 0, 0, w + pad * 2, h + pad); const s = 900 + v * 50;
      pen(x, [[x0, yb], [x1, yb], [x1, yw], [x0, yw], [x0, yb]], { w: 1.7 * S, seed: s, taper: false });
      for (let i = 1; i < 4; i++) pen(x, [[x0, yw + (yb - yw) * i / 4], [x1, yw + (yb - yw) * i / 4]], { w: 1 * S, seed: s + i, alpha: .7 });
      pen(x, [[pad, yw + 4 * S], [pad + w / 2, ytop + 8 * S], [pad + w, yw + 4 * S]], { w: 1.8 * S, seed: s + 5, taper: false });
      pen(x, [[x1 - 26 * S, yw - 14 * S], [x1 - 26 * S, ytop + 6 * S], [x1 - 14 * S, ytop + 6 * S], [x1 - 14 * S, yw - 22 * S]], { w: 1.4 * S, seed: s + 6, taper: false });
      const dx = pad + w / 2; pen(x, [[dx - 7 * S, yb], [dx - 7 * S, yb - 24 * S], [dx + 7 * S, yb - 24 * S], [dx + 7 * S, yb]], { w: 1.4 * S, seed: s + 7, taper: false });
      for (const wx of [x0 + 14 * S, x1 - 30 * S]) pen(x, [[wx, yw + 12 * S], [wx + 16 * S, yw + 12 * S], [wx + 16 * S, yw + 28 * S], [wx, yw + 28 * S], [wx, yw + 12 * S]], { w: 1.2 * S, seed: s + wx, taper: false });
      return { c, w: w + pad * 2, h: h + pad, ax: pad + w / 2, win: [[x0 + 22 * S, yw + 20 * S], [x1 - 22 * S, yw + 20 * S]], chim: [x1 - 20 * S, ytop + 6 * S] }; });
  };
  const trainSprites = () => { // engine, two coaches and a boxcar, facing right; base of the wheels at y = h
    const h = 46 * S, pad = 6, circ = (cx, cy, r) => Array.from({ length: 11 }, (_, j) => [cx + Math.cos(j / 10 * 6.283) * r, cy + Math.sin(j / 10 * 6.283) * r]);
    const box = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], closed = p => [...p, p[0]];
    const make = (w, fills, inks, extra) => {
      const [base, b] = canvas(w, h + 3, Q, pad); fills(b);
      return [0, 1, 2].map(v => { const [c, x] = canvas(w, h + 3, Q, pad); x.drawImage(base, -pad, 0, w + pad * 2, h + 3); inks(x, 1000 + v * 37 + w); return { c, w: w + pad * 2, h: h + 3, len: w, ...extra }; });
    };
    const S2 = S, wheel = (x, cx, r, s) => { pen(x, closed(circ(cx, h - r, r)), { w: 1.5 * S2, wob: .5, seed: s, taper: false }); }; // spokes and rods turn in drawTrain
    const engine = make(100 * S, b => {
      paint(b, box(6 * S, 6 * S, 36 * S, 37 * S), '#b84a34', { layers: 12, alpha: .13, amp: 1.2, seed: 1101, maxLen: 10 });
      paint(b, box(34 * S, 17 * S, 88 * S, 37 * S), '#3f4656', { layers: 12, alpha: .13, amp: 1.2, seed: 1102, maxLen: 10 });
      paint(b, [[70 * S, 17 * S], [68 * S, 4 * S], [82 * S, 4 * S], [79 * S, 17 * S]], '#2f2b30', { layers: 10, alpha: .14, amp: .8, seed: 1103, maxLen: 8 });
      paint(b, [[86 * S, 30 * S], [99 * S, h - 1 * S], [86 * S, h - 1 * S]], '#8a3f1c', { layers: 8, alpha: .14, amp: .6, seed: 1104, maxLen: 8 });
      paint(b, box(4 * S, 2 * S, 38 * S, 7 * S), '#2f2b30', { layers: 8, alpha: .14, amp: .6, seed: 1105, maxLen: 10 });
    }, (x, s) => {
      pen(x, closed(box(6 * S, 6 * S, 36 * S, 37 * S)), { w: 1.6 * S, seed: s, taper: false });
      pen(x, [[2 * S, 3 * S], [40 * S, 2 * S]], { w: 2 * S, seed: s + 1, taper: false });
      pen(x, closed(box(12 * S, 11 * S, 29 * S, 22 * S)), { w: 1.2 * S, seed: s + 2, taper: false });
      pen(x, [[36 * S, 17 * S], [88 * S, 17 * S], [88 * S, 37 * S], [36 * S, 37 * S]], { w: 1.6 * S, seed: s + 3, taper: false });
      for (const bx of [50, 62, 74]) pen(x, [[bx * S, 17.5 * S], [bx * S, 36.5 * S]], { w: .9 * S, seed: s + bx, alpha: .7 });
      pen(x, closed([[70 * S, 17 * S], [68 * S, 4 * S], [82 * S, 4 * S], [79 * S, 17 * S]]), { w: 1.5 * S, seed: s + 4, taper: false });
      pen(x, closed(circ(56 * S, 14 * S, 3.5 * S)), { w: 1.2 * S, wob: .4, seed: s + 5, taper: false });
      pen(x, closed([[86 * S, 30 * S], [99 * S, h - 1 * S], [86 * S, h - 1 * S]]), { w: 1.4 * S, seed: s + 6, taper: false });
      pen(x, [[90 * S, h - 4 * S], [88 * S, 33 * S]], { w: .9 * S, seed: s + 7, alpha: .7 });
      pen(x, closed(circ(91 * S, 23 * S, 3 * S)), { w: 1.3 * S, wob: .4, seed: s + 8, taper: false });
      pen(x, [[4 * S, 37 * S], [92 * S, 37 * S]], { w: 2 * S, seed: s + 9, taper: false });
      wheel(x, 21 * S, 8 * S, s + 10); wheel(x, 47 * S, 8 * S, s + 12); wheel(x, 78 * S, 5 * S, s + 14);
    }, { win: [[20.5 * S, 16.5 * S]], stack: [75 * S, 3 * S], lamp: [94 * S, 23 * S], wheels: [[21 * S, 8 * S], [47 * S, 8 * S], [78 * S, 5 * S]], rod: true });
    const coach = (col, seed) => make(86 * S, b => {
      paint(b, box(3 * S, 9 * S, 83 * S, 37 * S), col, { layers: 12, alpha: .13, amp: 1.2, seed, maxLen: 10 });
      paint(b, [[1 * S, 10 * S], [8 * S, 4 * S], [78 * S, 4 * S], [85 * S, 10 * S]], '#3a3438', { layers: 8, alpha: .13, amp: .8, seed: seed + 1, maxLen: 10 });
    }, (x, s) => {
      pen(x, closed(box(3 * S, 9 * S, 83 * S, 37 * S)), { w: 1.6 * S, seed: s, taper: false });
      pen(x, [[1 * S, 10 * S], [8 * S, 4 * S], [78 * S, 4 * S], [85 * S, 10 * S]], { w: 1.6 * S, seed: s + 1, taper: false });
      for (let i = 0; i < 5; i++) { const wx = (10 + i * 14.4) * S; pen(x, closed(box(wx, 14 * S, wx + 9 * S, 24 * S)), { w: 1.1 * S, wob: .7, seed: s + 2 + i, taper: false }); }
      pen(x, [[5 * S, 29 * S], [81 * S, 29 * S]], { w: .9 * S, seed: s + 9, alpha: .6 });
      wheel(x, 15 * S, 5 * S, s + 10); wheel(x, 28 * S, 5 * S, s + 12); wheel(x, 58 * S, 5 * S, s + 14); wheel(x, 71 * S, 5 * S, s + 16);
    }, { win: [0, 1, 2, 3, 4].map(i => [(14.5 + i * 14.4) * S, 19 * S]), wheels: [15, 28, 58, 71].map(cx => [cx * S, 5 * S]) });
    const boxcar = make(80 * S, b => {
      paint(b, box(3 * S, 7 * S, 77 * S, 37 * S), '#9a6a42', { layers: 12, alpha: .13, amp: 1.2, seed: 1301, maxLen: 10 });
    }, (x, s) => {
      pen(x, closed(box(3 * S, 7 * S, 77 * S, 37 * S)), { w: 1.6 * S, seed: s, taper: false });
      for (let i = 1; i < 6; i++) pen(x, [[3 * S, (7 + i * 5) * S], [77 * S, (7 + i * 5) * S]], { w: .8 * S, seed: s + i, alpha: .45 });
      pen(x, closed(box(28 * S, 11 * S, 52 * S, 36 * S)), { w: 1.3 * S, seed: s + 7, taper: false });
      pen(x, [[28 * S, 11 * S], [52 * S, 36 * S]], { w: 1 * S, seed: s + 8, alpha: .7 }); pen(x, [[52 * S, 11 * S], [28 * S, 36 * S]], { w: 1 * S, seed: s + 9, alpha: .7 });
      wheel(x, 14 * S, 5 * S, s + 10); wheel(x, 27 * S, 5 * S, s + 12); wheel(x, 53 * S, 5 * S, s + 14); wheel(x, 66 * S, 5 * S, s + 16);
    }, { win: [], wheels: [14, 27, 53, 66].map(cx => [cx * S, 5 * S]) });
    return [engine, coach('#3f6e5a', 1201), coach('#3f6e5a', 1211), boxcar];
  };
  const bisonSprites = () => { // body (legs are drawn live) and head, facing right; ground at y = h
    const k = S * 1.15, h = 36 * k, w = 60 * k, pad = 6, P = a => a.map(([x, y]) => [x * k, y * k]);
    const body = P([[6, 25], [4, 15], [10, 9], [24, 8], [34, 3], [42, 3], [48, 9], [51, 18], [50, 27], [36, 28], [20, 27], [8, 27]]);
    const mane = P([[33, 3], [42, 3], [48, 9], [51, 18], [50, 29], [41, 30], [37, 16]]);
    const head = P([[0, -5], [8, -4], [13, 4], [13, 12], [8, 15], [3, 14], [-3, 7]]);
    const make = (cw, ch, ox, oy, fills, inks) => { const [base, b] = canvas(cw, ch, Q, pad); b.translate(ox, oy); fills(b);
      return [0, 1, 2].map(v => { const [c, x] = canvas(cw, ch, Q, pad); x.drawImage(base, -pad, 0, cw + pad * 2, ch); x.translate(ox, oy); inks(x, 1400 + v * 41 + ox); return { c, w: cw + pad * 2, h: ch, ox: ox + pad, oy }; }); };
    const bodies = make(w, h, 0, 0, b => {
      paint(b, body, '#7a5232', { layers: 12, alpha: .13, amp: 1.4, seed: 1401, maxLen: 9 });
      paint(b, mane, '#4a2f20', { layers: 10, alpha: .13, amp: 1.6, seed: 1402, maxLen: 8 });
      hatch(b, mane, '#2b1c14', { gap: 2.6 * k, ang: -1.3, alpha: .35, seed: 1403, w: .8 * k });
    }, (x, s) => {
      pen(x, [...body, body[0]], { w: 1.5 * k, wob: .9, seed: s, taper: false });
      pen(x, [mane[0], mane[6], mane[5]], { w: 1 * k, wob: 1, seed: s + 1, alpha: .7 });
      pen(x, P([[5, 13], [1, 19], [2, 23]]), { w: 1.2 * k, wob: .5, seed: s + 2 });
      pen(x, P([[1, 22], [3, 25], [2, 22]]), { w: 2 * k, wob: .4, seed: s + 3 });
    });
    const heads = make(20 * k, 30 * k, 5 * k, 8 * k, b => {
      paint(b, head, '#3b261a', { layers: 10, alpha: .14, amp: 1, seed: 1410, maxLen: 6 });
      paint(b, P([[5, 13], [8, 21], [11, 13]]), '#2b1c14', { layers: 8, alpha: .14, amp: .8, seed: 1411, maxLen: 5 });
    }, (x, s) => {
      pen(x, [...head, head[0]], { w: 1.4 * k, wob: .6, seed: s, taper: false });
      pen(x, P([[5, 13], [8, 21], [11, 13]]), { w: 1 * k, wob: .5, seed: s + 1, alpha: .8 });
      pen(x, P([[4, -4], [2, -8], [5, -9.5]]), { w: 1.3 * k, wob: .3, seed: s + 2 });
      x.fillStyle = INK; x.beginPath(); x.arc(9 * k, 3 * k, 1.1 * k, 0, 7); x.fill();
    });
    return { bodies, heads, k, neck: [47 * k, 11 * k], legs: [12, 18, 40, 46].map(v => v * k), hip: 26 * k, h };
  };
  const guySprites = () => { // Cylar: curly hair, moustache, red flannel, jeans, guitar. Poses for walking, kneeling and playing.
    const u = 1.3 * S, cw = 40 * u, ch = 44 * u, ox = 18 * u, oy = 41 * u, pad = 4, P = ([x, y]) => [ox + x * u, oy + y * u];
    const SKIN = '#e9b48e', HAIR = '#8b5a33', SHIRT = '#b8503a', JEANS = '#3f557a', BOOT = '#3a2a20', GTR = '#c98b3a';
    const off = (pts, d) => pts.map((q, i) => { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [q[0] - dy / l * d, q[1] + dx / l * d]; });
    const circ = (c, r, n = 12) => Array.from({ length: n }, (_, j) => [c[0] + Math.cos(j / n * 6.283) * r, c[1] + Math.sin(j / n * 6.283) * r]);
    const ell = (c, rx, ry, a, n = 14) => Array.from({ length: n }, (_, j) => { const q = j / n * 6.283, x = Math.cos(q) * rx, y = Math.sin(q) * ry; return [c[0] + x * Math.cos(a) - y * Math.sin(a), c[1] + x * Math.sin(a) + y * Math.cos(a)]; });
    const figure = (c, F, ink, s) => {
      const fill = (poly, col, k = 0) => ink ? pen(c, [...poly.map(P), P(poly[0])], { w: .9 * S, wob: .45, seed: s + k, taper: false, alpha: .85 }) : paint(c, poly.map(P), col, { layers: 8, alpha: .17, amp: .5, seed: 1500 + k, maxLen: 3 });
      const limb = (pts, col, wd, k) => { const q = pts.map(P);
        if (ink) { pen(c, off(q, wd * u / 2), { w: .7 * S, wob: .35, seed: s + k, taper: false, alpha: .75 }); pen(c, off(q, -wd * u / 2), { w: .7 * S, wob: .35, seed: s + k + 1, taper: false, alpha: .75 }); return; }
        c.strokeStyle = col; c.lineCap = 'round'; c.lineJoin = 'round';
        for (const [al, f, o] of [[.6, 1, 0], [.45, .8, .25]]) { c.globalAlpha = al; c.lineWidth = wd * u * f; c.beginPath(); q.forEach(([x, y], i) => i ? c.lineTo(x + o * u, y) : c.moveTo(x + o * u, y)); c.stroke(); }
        c.globalAlpha = 1; };
      const gtr = (body, rx, ry, a, neckTo, k) => { const nb = [body[0] + Math.cos(a) * rx * .8, body[1] + Math.sin(a) * rx * .8];
        limb([nb, neckTo], '#6b4423', 1.3, k + 7); fill(ell(body, rx, ry, a), GTR, k); if (!ink) fill(ell(body, rx * .3, ry * .3, a, 8), '#3a2a20', k + 1);
        else pen(c, circ(P(body), rx * .3 * u, 8).concat([circ(P(body), rx * .3 * u, 8)[0]]), { w: .6 * S, wob: .2, seed: s + k + 2, taper: false }); };
      if (F.gb) gtr(F.gb[0], 3.4, 5, F.gb[1], F.gb[2], 60);
      if (F.gg) gtr(F.gg[0], 5, 3.6, F.gg[1], F.gg[2], 60);
      limb([F.hip, F.knees[1], F.feet[1]], JEANS, 3.1, 10); limb([F.feet[1], [F.feet[1][0] + 1.6, F.feet[1][1]]], BOOT, 2.2, 12);
      limb([F.sh, F.elbows[1], F.hands[1]], SHIRT, 2.4, 14);
      fill(F.torso, SHIRT, 20); if (!ink) { c.save(); c.beginPath(); F.torso.map(P).forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); c.clip(); hatch(c, F.torso.map(P), '#7d2f22', { gap: 1.6 * u, ang: .9, alpha: .35, seed: 1521, w: .5 * u }); c.restore(); }
      limb([F.hip, F.knees[0], F.feet[0]], JEANS, 3.1, 22); limb([F.feet[0], [F.feet[0][0] + 1.6, F.feet[0][1]]], BOOT, 2.2, 24);
      const hd = F.head; fill(circ(hd, 3.8), SKIN, 30);
      for (const [dx, dy, r] of [[-2, -3, 2.2], [.7, -3.8, 2.2], [2.8, -2.6, 1.8], [-3.4, -1, 1.9], [-3, 1.2, 1.5]]) if (!ink) fill(circ([hd[0] + dx, hd[1] + dy], r, 9), HAIR, 31);
      if (ink) { pen(c, [P([hd[0] - 3.9, hd[1] + 1.5]), P([hd[0] - 4.6, hd[1] - 2]), P([hd[0] - 2.6, hd[1] - 4.8]), P([hd[0] + .8, hd[1] - 5.9]), P([hd[0] + 3.6, hd[1] - 4.3]), P([hd[0] + 4.3, hd[1] - 1.8])], { w: .9 * S, wob: .9, seed: s + 33, taper: false });
        pen(c, [P([hd[0] + 1.6, hd[1] + 1.7]), P([hd[0] + 3.4, hd[1] + 1.2]), P([hd[0] + 4, hd[1] + 2.2])], { w: 1.1 * S, wob: .2, seed: s + 34, color: '#5a3820' });
        c.fillStyle = INK; c.beginPath(); c.arc(...P([hd[0] + 2.2, hd[1] - .6]), .55 * u, 0, 7); c.fill(); }
      if (F.gl) gtr(F.gl[0], 5, 3.8, F.gl[1], F.gl[2], 60);
      limb([F.sh, F.elbows[0], F.hands[0]], SHIRT, 2.4, 40);
      if (!ink) for (const h of F.hands) fill(circ(h, 1.2, 7), SKIN, 42);
    };
    const make = F => { const [base, b] = canvas(cw, ch, Q, pad); figure(b, F, false, 0);
      return [0, 1, 2].map(v => { const [c, x] = canvas(cw, ch, Q, pad); x.drawImage(base, -pad, 0, cw + pad * 2, ch); figure(x, F, true, 1600 + v * 53); return { c, w: cw + pad * 2, h: ch, ax: ox + pad, ay: oy }; }); };
    const walk = [0, 1, 0, -1].map(sw => make({ hip: [0, -14], knees: [[2 * sw, -7], [-2 * sw, -7]], feet: [[4 * sw, 0], [-4 * sw, 0]], torso: [[-4, -14], [4, -14], [4.5, -24], [-4, -24.5]], head: [.6, -28.4],
      sh: [.3, -22.5], elbows: [[-2 * sw + .5, -18.5], [2 * sw + .5, -18.5]], hands: [[-3 * sw + 1, -14.5], [3 * sw + 1, -14.5]], gb: [[-4.5, -17], -1.2, [1.5, -33]] }));
    const kneel = [0, 1].map(k => make({ hip: [0, -9], knees: [[5, -9], [2, -1]], feet: [[5, 0], [-4, -.5]], torso: [[-3, -9], [4, -10], [7, -19], [-.5, -20]], head: [6.3, -23.6],
      sh: [4.2, -18], elbows: [[7.5, -12], [8, -13.5]], hands: [[10.5 + k, -5], [11.5, -6.5 + k]], gg: [[-10, -2.4], 0, [-1, -2.4]] }));
    const sit = [-1.2, 0, 1.2].map(st => make({ hip: [0, -7], knees: [[6, -8.5], [5.5, -8]], feet: [[7, 0], [6.2, 0]], torso: [[-4, -7], [3.5, -7], [3.9, -17.5], [-4, -17.5]], head: [.8, -21.8],
      sh: [.2, -16.4], elbows: [[2.4, -11.2 + st * .3], [6, -14.5]], hands: [[4.6, -10.4 + st], [11.5, -15]], gl: [[4.2, -9.6], -.45, [14.5, -15.6]] }));
    const prop = (cw2, ch2, fills, inks) => { const [base, b] = canvas(cw2 * u, ch2 * u, Q, pad); fills(b, ([x, y]) => [x * u, y * u]);
      return [0, 1, 2].map(v => { const [c, x] = canvas(cw2 * u, ch2 * u, Q, pad); x.drawImage(base, -pad, 0, cw2 * u + pad * 2, ch2 * u); inks(x, ([x2, y2]) => [x2 * u, y2 * u], 1700 + v * 31); return { c, w: cw2 * u + pad * 2, h: ch2 * u, ax: cw2 * u / 2 + pad }; }); };
    const logPoly = [[1, 3], [2, 1], [16, .5], [17, 2.5], [16.5, 6], [2, 6.4]];
    const log = prop(18, 7, (b, Q2) => { paint(b, logPoly.map(Q2), '#7a5232', { layers: 10, alpha: .15, amp: .5, seed: 1701, maxLen: 3 }); paint(b, circ([16.6, 3.4], 2.2, 9).map(Q2), '#c9a273', { layers: 8, alpha: .15, amp: .3, seed: 1702, maxLen: 3 }); },
      (x, Q2, s2) => { pen(x, [...logPoly, logPoly[0]].map(Q2), { w: 1 * S, wob: .4, seed: s2, taper: false }); pen(x, [...circ([16.6, 3.4], 2.2, 9), circ([16.6, 3.4], 2.2, 9)[0]].map(Q2), { w: .7 * S, wob: .2, seed: s2 + 1, taper: false });
        pen(x, [[4, 3.4], [12, 3]].map(Q2), { w: .6 * S, wob: .4, seed: s2 + 2, alpha: .6 }); });
    const stones = [[2, 4.5, 2], [6, 5.3, 2.2], [10.5, 5.5, 2.3], [15, 5.2, 2.1], [18.5, 4.5, 1.9]];
    const pit = prop(21, 7, (b, Q2) => { for (const [x, y, r] of stones) paint(b, circ([x, y], r, 9).map(([a, c2]) => [a, c2 - (c2 - y) * .3]).map(Q2), '#8e8a92', { layers: 8, alpha: .16, amp: .3, seed: 1710 + x, maxLen: 3 }); },
      (x, Q2, s2) => { for (const [sx, y, r] of stones) { const c2 = circ([sx, y], r, 9).map(([a, b2]) => [a, b2 - (b2 - y) * .3]); pen(x, [...c2, c2[0]].map(Q2), { w: .8 * S, wob: .3, seed: s2 + sx, taper: false }); } });
    const sticks = prop(21, 9, (b, Q2) => { for (const [a, c2] of [[[4, 7], [16, 1.5]], [[17, 7], [5, 1.5]], [[7, 7.5], [13, .5]]]) { b.strokeStyle = '#6b4423'; b.lineWidth = 1.6 * u; b.lineCap = 'round'; b.globalAlpha = .8; b.beginPath(); b.moveTo(...Q2(a)); b.lineTo(...Q2(c2)); b.stroke(); b.globalAlpha = 1; } },
      (x, Q2, s2) => { for (const [i, [a, c2]] of [[[4, 7], [16, 1.5]], [[17, 7], [5, 1.5]], [[7, 7.5], [13, .5]]].entries()) pen(x, [a, c2].map(Q2), { w: .7 * S, wob: .3, seed: s2 + i, alpha: .8 }); });
    return { walk, kneel, sit, log, pit, sticks, u };
  };
  const cloudSprite = (seed, w, top = '#fff4ea', under = '#e8b2a6') => {
    const h = w * .32, [c, x] = canvas(w + 40, h + 40, Q), Rc = rng(seed), pts = [];
    for (let i = 0; i <= 10; i++) { const u = i / 10; pts.push([20 + u * w, 20 + h * .75 - Math.sin(u * Math.PI) * h * (.55 + Rc() * .45)]); }
    pts.push([20 + w * .85, 20 + h * .85], [20 + w * .15, 20 + h * .85]);
    paint(x, pts, top, { layers: 18, alpha: .09, amp: 7, seed, edge: false }); paint(x, pts.map(([a2, b2]) => [a2, b2 + h * .3]), under, { layers: 8, alpha: .06, amp: 8, seed: seed + 1, edge: false });
    return { c, w: w + 40, h: h + 40 };
  };
  sprites.pines = [1, 2, 3, 4].map(s => pineSprite(s * 11, 160 * S));
  sprites.aspens = [1, 2].map(s => aspenSprite(s * 17, 130 * S));
  sprites.cabin = cabinSprite();
  sprites.train = trainSprites();
  sprites.bison = bisonSprites();
  sprites.guy = guySprites();
  { const n = Math.max(6, Math.round(W / 170)); stormClouds = Array.from({ length: n }, (_, i) => ({ sp: cloudSprite(90 + i, (340 + (i % 4) * 70) * S, i % 2 ? '#8a8b9c' : '#7a7c8e', '#4a4d60'), y: L.horizon * (-.06 + (i % 4) * .1), off: (i * .618) % 1, v: 10 + (i % 4) * 4 })); }
  clouds = [0, 1, 2].map(i => ({ sp: cloudSprite(60 + i, (220 + i * 60) * S), y: L.horizon * (.12 + i * .17), v: 5 + i * 3, off: i * .41 }));

  // where things stand
  const Rt = rng(5); nearTrees = []; frontTrees = [];
  // the cabin stands on the shore: its walls (10px above the sprite's bottom edge) sit at the lowest ground under it
  { const cx = W * .2; L.cabin = { x: cx, y: Math.max(hillY(cx - 45 * S), hillY(cx), hillY(cx + 45 * S)) + 26 * S + 10 }; } // down on the grass, below the railway so the train passes behind
  { const fx = L.cabin.x + 66 * S; L.camp = { fire: fx, log: fx - 15 * 1.3 * S, y: hillY(fx) + 44 * S }; } // campfire on the grass in front of the cabin
  for (let i = 0; i < Math.max(14, Math.round(W / 55)); i++) { const x = Rt() * (W + 60) - 30; if (Math.abs(x - L.cabin.x) < 90 * S) continue;
    nearTrees.push({ x, s: .45 + Rt() * .3, kind: Rt() < .3 ? 'a' : 'p', v: Math.floor(Rt() * 4), ph: Rt() * 6.28 }); }
  for (let i = 0; i < Math.max(6, Math.round(W / 95)); i++) { const x = Rt() * (W + 60) - 30; if (Math.abs(x - W * .5) < W * .14 || Math.abs(x - L.cabin.x - 30 * S) < 115 * S) continue; // keep the cabin and campfire clear
    frontTrees.push({ x, s: .85 + Rt() * .5, kind: Rt() < .3 ? 'a' : 'p', v: Math.floor(Rt() * 4), ph: Rt() * 6.28 }); }
  nearTrees.sort((p, q) => p.s - q.s); frontTrees.sort((p, q) => p.s - q.s);
  const FL = ['#d9668a', '#9a7cc9', '#f2f0e6', '#e9a23b'];
  grass = Array.from({ length: Math.round(W / 7) }, (_, i) => ({ x: (i + Rt()) * 7, h: (22 + Rt() * 46) * S, ph: Rt() * 6.28, fl: Rt() < .14 ? FL[Math.floor(Rt() * 4)] : Rt() < .3 ? 'wheat' : null, seed: i }));
  stars = Array.from({ length: 80 }, () => ({ x: Rt() * W, y: Rt() * L.horizon * .75, s: (1.8 + Rt() * 3) * S, ph: Rt() * 6.28 }));
  flies = Array.from({ length: 26 }, () => ({ x: Rt(), y: Rt(), ph: Rt() * 6.28, sp: .3 + Rt() * .5 }));
  train = still ? { head: W * .66, dir: 1, v: 0, t0: 0 } : null; trainPuffs.length = 0;
  herd = [[.42, .62, 1], [.63, .3, .8], [.86, .5, .92]].map(([u, d, sc], i) => ({ home: W * u, x: W * u + (Rt() - .5) * 30 * S, depth: d, dir: i === 1 ? -1 : 1, walk: Rt() < .5, until: 0, step: Rt() * 6, head: .8, trot: 0, s: sc }));
  if (gl) gl.size(cv.width, cv.height);
  if (still) frame(performance.now());
}
let rt; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(build, 150); });

// ---------- sun and moon follow the time of day ----------
const pos = { sun: [0, 0, 0], moon: null }; let dragged = false;
const sunY = () => L.horizon - H * .4 * (1 - phase / 1.1);
const moonY = () => L.horizon - H * .36 * clamp(phase - 1);

// ---------- watercolour pass (WebGL) ----------
// The painting is drawn on a hidden 2D canvas, then a shader makes the paint bleed a little,
// darkens pigment where colours meet, settles it into the paper grain, and on load lets the
// whole picture spread in like wet paint from a few drops.
const gl = (() => {
  const el = document.getElementById('paint'), g = el.getContext('webgl', { premultipliedAlpha: false, antialias: false });
  if (!g) { document.body.classList.add('no-gl'); return null; }
  const vs = 'attribute vec2 p;varying vec2 v;void main(){v=p*.5+.5;gl_Position=vec4(p,0.,1.);}';
  const fs = `precision mediump float;varying vec2 v;uniform sampler2D tex;uniform vec2 res;uniform float time,reveal;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*n(p);p*=2.03;a*=.5;}return s;}
void main(){
  vec2 uv=v, px=1./res, asp=vec2(res.x/res.y,1.);
  vec2 off=(vec2(fbm(uv*asp*5.+1.7+time*.015),fbm(uv*asp*5.+5.3-time*.015))-.5)*px*7.;
  vec3 c=texture2D(tex,uv+off).rgb;
  vec3 a=(texture2D(tex,uv+off+vec2(px.x*2.,0.)).rgb+texture2D(tex,uv+off-vec2(px.x*2.,0.)).rgb+texture2D(tex,uv+off+vec2(0.,px.y*2.)).rgb+texture2D(tex,uv+off-vec2(0.,px.y*2.)).rgb)*.25;
  c*=1.-clamp(length(c-a)*2.4,0.,.32)*(.6+.8*fbm(uv*asp*3.));
  float lum=dot(c,vec3(.3,.59,.11)), g=n(uv*res/2.2)*.6+n(uv*res/7.)*.4;
  c*=1.-(1.-lum)*(g-.5)*.22;
  vec2 q=uv*asp;
  float d=min(min(distance(q,vec2(.62,.62)*asp),distance(q,vec2(.2,.35)*asp)),min(min(distance(q,vec2(.85,.2)*asp),distance(q,vec2(.35,.85)*asp)),distance(q,vec2(.8,.88)*asp)));
  float field=d+(fbm(q*4.)-.5)*.32+(n(q*22.)-.5)*.05, front=reveal*.8-.06;
  float inside=smoothstep(front+.015,front-.035,field), rim=smoothstep(.07,0.,abs(field-front+.01))*inside;
  vec3 paper=vec3(.949,.91,.824)*(.97+.06*n(uv*res/3.));
  gl_FragColor=vec4(mix(paper,c*(1.-.28*rim),inside),1.);
}`;
  const sh = (t, src) => { const o = g.createShader(t); g.shaderSource(o, src); g.compileShader(o); if (!g.getShaderParameter(o, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(o)); return o; };
  let pr;
  try { pr = g.createProgram(); g.attachShader(pr, sh(g.VERTEX_SHADER, vs)); g.attachShader(pr, sh(g.FRAGMENT_SHADER, fs)); g.linkProgram(pr); g.useProgram(pr); }
  catch (err) { console.warn(err); document.body.classList.add('no-gl'); return null; }
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), g.STATIC_DRAW);
  const loc = g.getAttribLocation(pr, 'p'); g.enableVertexAttribArray(loc); g.vertexAttribPointer(loc, 2, g.FLOAT, false, 0, 0);
  const tx = g.createTexture(); g.bindTexture(g.TEXTURE_2D, tx);
  [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]].forEach(([k, v]) => g.texParameteri(g.TEXTURE_2D, k, v));
  g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL, true);
  const U = n => g.getUniformLocation(pr, n), uRes = U('res'), uTime = U('time'), uRev = U('reveal');
  return {
    size(w, h) { el.width = w; el.height = h; g.viewport(0, 0, w, h); g.uniform2f(uRes, w, h); },
    draw(t, rev) { g.texImage2D(g.TEXTURE_2D, 0, g.RGB, g.RGB, g.UNSIGNED_BYTE, cv); g.uniform1f(uTime, t); g.uniform1f(uRev, rev); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); },
  };
})();

// ---------- motion ----------
let phase = +document.getElementById('time').value, par = 0, parT = 0;
const flocks = []; let nextFlock = 1, hawkT = -99; const puffs = []; let nextPuff = 0;
let train = null, nextTrain = null, trainBoxes = [], trainLights = [], whistleT = -99; const trainPuffs = []; let nextTrainPuff = 0;
function puff(x, y, r, alpha, seed) { // one ink smoke ring
  pen(ctx, Array.from({ length: 13 }, (_, j) => [x + Math.cos(j / 12 * 6.283) * r, y + Math.sin(j / 12 * 6.283) * r * .8]), { w: 1.1, wob: 1, seed, alpha, taper: false });
}
function drawTrain(t, mxo, boil, wind) {
  trainBoxes = []; trainLights = [];
  if (!still) {
    if (nextTrain === null) nextTrain = t + 6;
    if (!train && t > nextTrain) { const dir = Math.random() < .5 ? 1 : -1, len = sprites.train.reduce((a, c) => a + c[0].len + 5 * S, 0);
      train = { dir, t0: t, head: dir > 0 ? -60 : W + 60, len, v: Math.max(70 * S, (W + 120 + len) / 18) }; }
    if (!train) return;
  }
  const { dir } = train, head = train.head + dir * train.v * (t - train.t0);
  let off = 0;
  sprites.train.forEach((car, i) => {
    const sp = car[boil], cxw = head - dir * (off + sp.len / 2); off += sp.len + 5 * S;
    const x = cxw + mxo, y = hillY(cxw) + L.track, ang = Math.atan2(hillY(cxw + 20 * S) - hillY(cxw - 20 * S), 40 * S);
    if (x < -sp.w || x > W + sp.w) return;
    const bob = still ? 0 : Math.sin(t * 14 + i * 1.7) * .6;
    ctx.save(); ctx.translate(x, y + bob); ctx.rotate(ang); ctx.scale(dir, 1); ctx.drawImage(sp.c, -sp.w / 2, -sp.h + 1, sp.w, sp.h);
    // turning wheels: spokes, hubs and (on the engine) the side rods, rolling with the distance travelled
    ctx.translate(-sp.len / 2, -sp.h + 1); ctx.strokeStyle = INK; ctx.fillStyle = INK; ctx.lineCap = 'round'; ctx.globalAlpha = .85;
    const hb = sp.h - 3, dist = train.v * (t - train.t0);
    for (const [wx, r] of sp.wheels) { const a = dist / r; ctx.lineWidth = 1.1 * S; ctx.beginPath();
      for (let k = 0; k < 3; k++) { const b = a + k * Math.PI / 3, c = Math.cos(b) * r * .82, d = Math.sin(b) * r * .82; ctx.moveTo(wx - c, hb - r - d); ctx.lineTo(wx + c, hb - r + d); }
      ctx.stroke(); ctx.beginPath(); ctx.arc(wx, hb - r, 1.3 * S, 0, 7); ctx.fill(); }
    if (sp.rod) { const [[x1, r1], [x2]] = sp.wheels, a = dist / r1, px = Math.cos(a) * r1 * .55, py = Math.sin(a) * r1 * .55, cy = hb - r1;
      ctx.globalAlpha = 1; ctx.lineWidth = 2 * S; ctx.beginPath(); ctx.moveTo(x1 + px, cy + py); ctx.lineTo(x2 + px, cy + py); ctx.stroke();
      ctx.lineWidth = 1.6 * S; ctx.beginPath(); ctx.moveTo(x2 + px, cy + py); ctx.lineTo(68 * S + px * .6, cy - 3 * S); ctx.stroke(); }
    ctx.restore();
    trainBoxes.push([x - sp.len / 2, y - sp.h, x + sp.len / 2, y + 4]);
    const at = ([lx, ly]) => [x + dir * (lx - sp.len / 2), y - (sp.h - 3 - ly) + bob];
    for (const w of sp.win) trainLights.push(at(w));
    if (i === 0) { trainLights.lamp = at(sp.lamp); const st = at(sp.stack);
      if (!still && t > nextTrainPuff) { trainPuffs.push({ x: st[0] - mxo, y: st[1], t0: t }); nextTrainPuff = t + (t < whistleT + 1 ? .08 : .35); } }
  });
  for (let i = trainPuffs.length - 1; i >= 0; i--) { const p = trainPuffs[i], a = t - p.t0; if (a > 3) { trainPuffs.splice(i, 1); continue; }
    puff(p.x + mxo + (-dir * 6 * S + wind * 5) * a, p.y - a * 16 * S, (3 + a * 5) * S, .6 * (1 - a / 3), 830 + (i % 5) * 9 + boil); }
  if (!still) { const tail = head - dir * train.len; if (dir > 0 ? tail > W + 80 : tail < -80) { train = null; nextTrain = t + 25 + Math.random() * 20; } }
}
let herd = [];
function drawHerd(t, dt, mxo, boil) { // a few bison wander the shore meadow, stopping to graze
  const B = sprites.bison, gy = (L.meadow - L.shore) * .5;
  for (const b of herd) {
    if (!still) {
      if (t > b.until) { b.walk = !b.walk; b.until = t + (b.walk ? 4 + Math.random() * 5 : 6 + Math.random() * 8); if (b.walk && Math.random() < .35) b.dir *= -1; }
      const sp = (b.trot > t ? 34 : 6) * S * B.k;
      if (b.walk || b.trot > t) { b.x += b.dir * sp * dt; b.step += sp * dt / (7 * S); }
      if (Math.abs(b.x - b.home) > Math.max(50 * S, W * .07)) { b.dir = Math.sign(b.home - b.x); b.x += b.dir; }
      const want = b.trot > t ? .1 : b.walk ? .35 : .95 + Math.sin(t * 1.7 + b.home) * .08; b.head += (want - b.head) * Math.min(1, dt * 3);
    }
    const x = b.x + mxo, base = hillY(b.x) + (L.meadow - L.shore) * b.depth, sc = b.s, moving = !still && (b.walk || b.trot > t);
    ctx.save(); ctx.translate(x, base); ctx.scale(b.dir * sc, sc); ctx.translate(-30 * B.k, 0);
    ctx.strokeStyle = '#2b1c14'; ctx.lineCap = 'round'; ctx.lineWidth = 2.6 * B.k;
    B.legs.forEach((lx, j) => { const sw = moving ? Math.sin(b.step + (j % 2 ? Math.PI : 0) + (j > 1 ? Math.PI / 2 : 0)) * 3.2 * B.k : 0;
      ctx.beginPath(); ctx.moveTo(lx, -B.h + B.hip); ctx.lineTo(lx + sw, -1); ctx.stroke(); });
    const bd = B.bodies[boil], hd = B.heads[boil], bob = moving ? Math.abs(Math.sin(b.step)) * .8 : 0;
    ctx.drawImage(bd.c, -bd.ox, -B.h - bob, bd.w, bd.h);
    ctx.translate(B.neck[0], -B.h + B.neck[1] - bob); ctx.rotate(b.head); ctx.drawImage(hd.c, -hd.ox, -hd.oy, hd.w, hd.h);
    ctx.restore();
    b.box = [x - 34 * B.k * sc, base - B.h * sc, x + 34 * B.k * sc, base + 2];
  }
}
// ---------- weather: clear, rain, storm; runs by itself, or tap a cloud ----------
const wx = { rain: 0, storm: 0, snow: 0, level: 0, lt: 0, target: 0, next: null, bolt: null, nextBolt: 0 }; // level -1 snow .. 0 clear .. 1 rain .. 2 storm
let skyDrag = null; // dragging the sky sideways sets the weather: right for rain, further for a storm
const hash = n => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
function setWeather(target, t) { wx.target = target; wx.lt = target; wx.next = t + (target === 0 ? 50 + Math.random() * 40 : target === 1 ? 18 + Math.random() * 14 : target === -1 ? 30 + Math.random() * 20 : 16 + Math.random() * 10); }
function updateWeather(t, dt) {
  wx.next ??= t + 30 + Math.random() * 20;
  if (!still && t > wx.next) setWeather(wx.target === 0 ? (Math.random() < .3 ? -1 : 1) : wx.target === -1 ? 0 : wx.target === 1 ? (wx.wasStorm ? 0 : (Math.random() < .7 ? 2 : 0)) : 1, t), wx.wasStorm = wx.target === 1 && wx.storm > .5;
  if (wx.target === 0) wx.wasStorm = false;
  if (!skyDrag) wx.level += (wx.lt - wx.level) * (still ? 1 : Math.min(1, dt * .35));
  wx.rain = clamp(wx.level); wx.storm = clamp(wx.level - 1); wx.snow = clamp(-wx.level);
  if (wx.storm > .55 && !still && t > wx.nextBolt) strike(t, W * (.1 + Math.random() * .8));
}
function strike(t, x0) { // lightning: a jagged stroke with forks, from the clouds down to the peaks
  const y0 = L.horizon * (.13 + Math.random() * .08), y1 = L.horizon - H * (.03 + Math.random() * .12), pts = [[x0, y0]], forks = [];
  let x = x0; for (let y = y0; y < y1; y += (12 + Math.random() * 16) * S) { x += (Math.random() - .5) * 36 * S; pts.push([x, y]); }
  pts.push([x + (Math.random() - .5) * 12 * S, y1]);
  for (let i = 2; i < pts.length - 2; i++) if (Math.random() < .3) { const f = [pts[i]], d = Math.random() < .5 ? -1 : 1; let [fx, fy] = pts[i];
    for (let j = 0; j < 2 + Math.floor(Math.random() * 3); j++) { fx += d * (8 + Math.random() * 16) * S; fy += (10 + Math.random() * 14) * S; f.push([fx, fy]); } forks.push(f); }
  wx.bolt = { t0: t, pts, forks, seed: Math.floor(Math.random() * 999) }; wx.nextBolt = t + 2.5 + Math.random() * 5;
  setTimeout(thunder, 350 + Math.random() * 900);
}
function drawBolt(t) {
  const b = wx.bolt; if (!b) return; const a = t - b.t0; if (a > .6) return;
  const on = a < .12 || (a > .19 && a < .28) || (a > .36 && a < .44); // it flickers a few times
  const fl = a < .1 ? 1 - a * 5 : on ? .6 : 0;
  if (fl) { ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgba(205,214,255,${.32 * fl})`; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over'; }
  if (!on) return;
  ctx.globalCompositeOperation = 'lighter';
  pen(ctx, b.pts, { w: 12 * S, wob: 1, seed: b.seed, color: '#7f97ff', alpha: .35, taper: true });
  for (const f of b.forks) pen(ctx, f, { w: 6 * S, wob: .8, seed: b.seed + 3, color: '#7f97ff', alpha: .3, taper: true });
  ctx.globalCompositeOperation = 'source-over';
  pen(ctx, b.pts, { w: 3.2 * S, wob: 1, seed: b.seed, color: '#fffdf0', alpha: 1, taper: true });
  for (const f of b.forks) pen(ctx, f, { w: 1.6 * S, wob: .8, seed: b.seed + 3, color: '#fffdf0', alpha: .95, taper: true });
}
function thunder() { // a low rumble, only when the music is on
  const s = music.state(); if (!s.playing || s.muted) return;
  ac ??= new (window.AudioContext || window.webkitAudioContext)(); const n = ac.currentTime, len = 2.6, buf = ac.createBuffer(1, ac.sampleRate * len, ac.sampleRate), d = buf.getChannelData(0);
  let v = 0; for (let i = 0; i < d.length; i++) { v = v * .985 + (Math.random() * 2 - 1) * .15; d[i] = v; }
  const src = ac.createBufferSource(), lp = ac.createBiquadFilter(), g = ac.createGain(); src.buffer = buf; lp.type = 'lowpass'; lp.frequency.value = 260;
  g.gain.setValueAtTime(0, n); g.gain.linearRampToValueAtTime(.55, n + .12); g.gain.exponentialRampToValueAtTime(.001, n + len);
  src.connect(lp); lp.connect(g); g.connect(ac.destination); src.start(n);
}
function snowCover(poly, xo, k) { // a soft white layer settling on the ground
  ctx.save(); ctx.translate(xo, 0); ctx.fillStyle = `rgba(248,250,255,${.55 * k})`; ctx.beginPath(); poly.forEach(([x, y], i) => i ? ctx.lineTo(x, y - 2 * S) : ctx.moveTo(x, y)); ctx.closePath(); ctx.fill();
  ctx.strokeStyle = `rgba(255,255,255,${.8 * k})`; ctx.lineWidth = 3 * S; ctx.lineCap = 'round'; ctx.beginPath(); poly.slice(1, -1).forEach(([x, y], i) => i ? ctx.lineTo(x, y - 1 * S) : ctx.moveTo(x, y - 1 * S)); ctx.stroke(); ctx.restore();
}
function drawSnow(t) {
  const k = wx.snow; if (k < .02) return; const n = Math.round(W * H / 2400 * k), tt = still ? 0 : t;
  ctx.fillStyle = 'rgba(255,255,255,.92)'; ctx.beginPath();
  for (let i = 0; i < n; i++) { const hy = hash(i + 3), hx = hash(i + 501), r = Math.max(1.6, (1.6 + hash(i + 9) * 2.4) * S), sp = (28 + hy * 40) * S,
    y = (tt * sp + hy * (H + 40)) % (H + 40) - 20, x = ((hx * (W + 60) + Math.sin(tt * (.6 + hy) + i) * 18 * S) % (W + 60)) - 30;
    if (i % 6) { ctx.moveTo(x + r, y); ctx.arc(x, y, r, 0, 7); } }
  ctx.fill();
  for (let i = 0; i < n; i += 6) { const hy = hash(i + 3), hx = hash(i + 501), r = (2.6 + hash(i + 9) * 2) * S, sp = (28 + hy * 40) * S, // a few inked flakes
    y = (tt * sp + hy * (H + 40)) % (H + 40) - 20, x = ((hx * (W + 60) + Math.sin(tt * (.6 + hy) + i) * 18 * S) % (W + 60)) - 30, a = tt * .8 + i;
    for (let j = 0; j < 3; j++) { const b = a + j * Math.PI / 3; pen(ctx, [[x - Math.cos(b) * r, y - Math.sin(b) * r], [x + Math.cos(b) * r, y + Math.sin(b) * r]], { w: 1.1 * S, wob: .3, seed: i + j, color: '#ffffff', alpha: .95, taper: false }); } }
}
function drawRain(t) {
  const r = wx.rain; if (r < .02) return;
  const n = Math.round(W * H / 3200 * r * (1 + wx.storm * .8)), sl = .18 + wx.storm * .3, len = (18 + wx.storm * 10) * S, sp = (640 + wx.storm * 320) * S;
  ctx.strokeStyle = `rgba(48,58,86,${.42 + wx.storm * .15})`; ctx.lineWidth = Math.max(1.2, 1.3 * S); ctx.lineCap = 'round'; ctx.beginPath();
  for (let i = 0; i < n; i++) { const hy = hash(i), hx = hash(i + 999), y = ((still ? 0 : t) * sp * (.85 + hy * .3) + hy * (H + 60)) % (H + 60) - 30,
    x = ((hx * (W + 200) + y * sl) % (W + 200)) - 100, l = len * (.7 + hash(i + 77) * .6); ctx.moveTo(x, y); ctx.lineTo(x - sl * l, y - l); }
  ctx.stroke();
  ctx.strokeStyle = `rgba(230,238,250,${.5 * r})`; ctx.lineWidth = .9 * S; // rings where drops hit the lake
  for (let j = 0; j < Math.round(28 * r); j++) { const ph = (still ? .5 : t) + j * .37, cyc = Math.floor(ph / .7), a = (ph % .7) / .7, x = hash(cyc * 31 + j) * W, y = L.horizon + 8 + hash(cyc * 17 + j * 3) * (L.shore - L.horizon - 14);
    ctx.globalAlpha = 1 - a; ctx.beginPath(); ctx.ellipse(x, y, (1.5 + a * 7) * S, (.6 + a * 2.2) * S, 0, 0, 7); ctx.stroke(); }
  ctx.globalAlpha = 1;
}

// ---------- Cylar comes out of the cabin, lights a fire and plays guitar ----------
let campT = null;
const camp = { fire: 0, sticks: false, guy: null, door: 0 };
function updateCamp(t, mxo, boil) {
  const G = sprites.guy, u = G.u, C = L.camp, cab = sprites.cabin[boil];
  campT ??= t + 7; const tt = still ? 1e9 : t - campT;
  const doorX = L.cabin.x, doorY = L.cabin.y - 10, kneelX = C.fire - 9 * u, sitX = C.log;
  const walkDur = Math.hypot(kneelX - doorX, C.y - doorY) / (13 * u), tK = .5 + walkDur, tS = tK + 4.2;
  camp.door = tt > 0 && tt < 1.6 + Math.min(1.2, walkDur) ? clamp(Math.min(tt / .3, (1.6 + Math.min(1.2, walkDur) - tt) / .3)) : 0;
  camp.sticks = tt > tK + .6; camp.fire = clamp((tt - tK - 2.4) / 2); camp.tS = tt - tS;
  let g = null;
  if (tt >= .5 && tt < tK) { const k = (tt - .5) / walkDur, e = k < .5 ? 2 * k * k : 1 - 2 * (1 - k) ** 2;
    g = { sp: G.walk[Math.floor(tt * 6) % 4], x: doorX + (kneelX - doorX) * e, y: doorY + (C.y - doorY) * e, a: clamp((tt - .5) / .3) }; }
  else if (tt >= tK && tt < tS) g = { sp: G.kneel[Math.floor(tt * 3) % 2], x: kneelX, y: C.y, a: 1 };
  else if (tt >= tS) { const fr = still ? 1 : [0, 1, 2, 1][Math.floor(tt * 5) % 4]; g = { sp: G.sit[fr], x: sitX + 4 * u, y: C.y, a: 1 }; }
  camp.guy = g && { ...g, sp: g.sp[boil] };
  // the door, open while he steps out
  if (camp.door > 0) { const x = doorX + mxo, w = 14 * S * camp.door; ctx.fillStyle = 'rgba(58,42,32,.88)'; ctx.fillRect(x - 7 * S, doorY - 24 * S, w, 24 * S); }
}
function drawCamp(t, mxo, boil) { // props and figure, drawn among the near-shore things
  const G = sprites.guy, u = G.u, C = L.camp, put = (sp, x, y) => ctx.drawImage(sp.c, x + mxo - sp.ax, y - sp.h, sp.w, sp.h);
  put(G.pit[boil], C.fire, C.y + 1.5 * u); if (camp.sticks) put(G.sticks[boil], C.fire, C.y - .5 * u);
  put(G.log[boil], C.log, C.y + .8 * u);
  const g = camp.guy; if (g) { ctx.globalAlpha = g.a; ctx.drawImage(g.sp.c, g.x + mxo - g.sp.ax, g.y - g.sp.ay, g.sp.w, g.sp.h); ctx.globalAlpha = 1; }
  if (camp.tS > 0 && !still) for (let k = Math.floor(camp.tS / 1.1); k >= 0 && camp.tS - k * 1.1 < 2.6; k--) { // notes drift up from the guitar
    const a = camp.tS - k * 1.1, x = C.log + 14 * u + mxo + Math.sin(a * 2.5 + k) * 3 * u + a * 4 * u, y = C.y - 16 * u - a * 9 * u, al = .8 * (1 - a / 2.6);
    ctx.save(); ctx.translate(x, y); ctx.globalAlpha = al; ctx.fillStyle = INK; ctx.strokeStyle = INK; ctx.lineWidth = .9 * S; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.ellipse(0, 0, 1.6 * u, 1.15 * u, -.4, 0, 7); ctx.fill(); ctx.beginPath(); ctx.moveTo(1.4 * u, -.4 * u); ctx.lineTo(1.4 * u, -6 * u);
    if (k % 2) ctx.quadraticCurveTo(3.8 * u, -4.8 * u, 3.4 * u, -2.6 * u); ctx.stroke(); ctx.restore(); }
}
function drawFire(t, mxo, night) { // flames and their glow sit on top of the evening glaze so they always burn bright
  const f = camp.fire; if (f <= 0) return; const u = sprites.guy.u, x = L.camp.fire + mxo, y = L.camp.y - 1 * u;
  ctx.globalCompositeOperation = 'lighter'; const gr = (40 + night * 50) * S, gg = ctx.createRadialGradient(x, y - 4 * u, 0, x, y - 4 * u, gr);
  gg.addColorStop(0, `rgba(255,170,80,${(.35 + night * .45) * f})`); gg.addColorStop(1, 'rgba(255,120,40,0)'); ctx.fillStyle = gg; ctx.fillRect(x - gr, y - 4 * u - gr, gr * 2, gr * 2);
  ctx.globalCompositeOperation = 'source-over';
  for (const [col, sc, al] of [['#e2622a', 1, .85], ['#f5a33a', .7, .9], ['#ffe08a', .38, .95]]) for (let i = -1; i <= 1; i++) {
    const tt = still ? 0 : t, h = (10 + 3.5 * Math.sin(tt * 9 + i * 2.1) + 2 * Math.sin(tt * 15 + i)) * u * sc * f * (i ? .75 : 1), bx = x + i * 3.2 * u * sc, wob = Math.sin(tt * 7 + i * 3) * 1.5 * u * sc, w = 3.2 * u * sc;
    ctx.globalAlpha = al; ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(bx - w, y); ctx.quadraticCurveTo(bx - w * .9, y - h * .55, bx + wob, y - h); ctx.quadraticCurveTo(bx + w * .9, y - h * .5, bx + w, y); ctx.closePath(); ctx.fill(); }
  ctx.globalAlpha = 1;
  if (!still) for (let k = Math.floor(t / .23); k > Math.floor(t / .23) - 6; k--) { const a = t - k * .23, sx = x + Math.sin(k * 12.9) * 4 * u + Math.sin(a * 6 + k) * 1.5 * u, sy = y - 8 * u * f - a * 14 * u;
    ctx.fillStyle = `rgba(255,210,120,${f * Math.max(0, .9 - a / 1.4)})`; ctx.beginPath(); ctx.arc(sx, sy, .7 * u, 0, 7); ctx.fill(); }
}
let ac = null;
function toot() { // two soft steam-whistle notes, only when the music is on
  const s = music.state(); if (!s.playing || s.muted) return;
  ac ??= new (window.AudioContext || window.webkitAudioContext)(); const n = ac.currentTime + .02;
  [[0, .22], [.32, .5]].forEach(([at, d]) => { const g = ac.createGain(); g.connect(ac.destination);
    g.gain.setValueAtTime(0, n + at); g.gain.linearRampToValueAtTime(.05, n + at + .04); g.gain.setValueAtTime(.05, n + at + d - .08); g.gain.linearRampToValueAtTime(0, n + at + d);
    for (const f of [440, 554, 659]) { const o = ac.createOscillator(); o.type = 'triangle'; o.frequency.value = f; o.connect(g); o.start(n + at); o.stop(n + at + d + .05); } });
}
function spawnFlock(t) {
  const dir = Math.random() < .5 ? 1 : -1, n = 4 + Math.floor(Math.random() * 5), birds = [];
  for (let i = 0; i < n; i++) { const k = Math.ceil(i / 2), sd = i % 2 ? 1 : -1; birds.push({ dx: -dir * k * 28 * S, dy: sd * k * 13 * S, ph: Math.random() * 6.28, rate: 6 + Math.random() * 3, s: (.8 + Math.random() * .4) * S, ox: 0, oy: 0, vx: 0, vy: 0 }); }
  flocks.push({ x: dir > 0 ? -60 : W + 60, y: L.horizon * (.22 + Math.random() * .4), dir, sp: (50 + Math.random() * 35) * S, birds, t0: t, scared: 0 });
}
function bird(x, y, s, flap, seed, boil) {
  const u = flap * 8 * s;
  pen(ctx, [[x - 15 * s, y - u * .5 + 3 * s], [x - 8 * s, y - 6 * s - u], [x - 1 * s, y]], { w: 1.7, wob: .8, seed: seed + boil * 7 });
  pen(ctx, [[x + 1 * s, y], [x + 8 * s, y - 6 * s - u], [x + 15 * s, y - u * .5 + 3 * s]], { w: 1.7, wob: .8, seed: seed + 1 + boil * 7 });
}
function drawSprite(sp, x, base, scale, sway) {
  ctx.save(); ctx.translate(x, base); ctx.transform(1, 0, -sway, 1, 0, 0);
  ctx.drawImage(sp.c, -sp.ax * scale, -sp.h * scale, sp.w * scale, sp.h * scale); ctx.restore();
}

function frame(now) {
  if (!layers.back) return;
  const t = now / 1000, boil = still ? 0 : Math.floor(t * 8) % 3, dt = clamp(t - (lastT ?? t), 0, .1); lastT = t;
  // the day runs by itself: down to night and back up, pausing while someone drags and for a few seconds after
  idleT ??= t;
  if (!still && !drag && t - idleT > 5) { let p = phase + autoDir * dt * .022; if (p >= 2) { p = 2; autoDir = -1; } else if (p <= 0) { p = 0; autoDir = 1; } setPhase(p); }
  const night = clamp(phase - 1), late = clamp(phase);
  par += (parT - par) * .05;
  updateWeather(t, dt); updLabel();
  const wind = (Math.sin(t * .55) * .55 + Math.sin(t * 1.63) * .2 + Math.max(0, Math.sin(t * .13)) ** 8 * .9) * (1 + wx.rain * .5 + wx.storm * 1.3) + wx.storm * .7;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  ctx.drawImage(layers.paper, 0, 0, W, H);

  // sky (cross-fade between the three paintings)
  const skyH = L.horizon + 30, k0 = Math.min(1, Math.floor(phase)), f = phase - k0;
  ctx.drawImage(layers.skies[k0], 0, 0, W, skyH);
  if (f > 0 && k0 < 2) { ctx.globalAlpha = f; ctx.drawImage(layers.skies[k0 + 1], 0, 0, W, skyH); ctx.globalAlpha = 1; }

  if (night > 0) {
    for (const s of stars) { const a = night * (.5 + .5 * Math.sin(t * 2 + s.ph)); if (a < .06) continue;
      for (let k = 0; k < 2; k++) pen(ctx, k ? [[s.x - s.s, s.y], [s.x + s.s, s.y]] : [[s.x, s.y - s.s], [s.x, s.y + s.s]], { w: 1.1, wob: .5, seed: s.ph * 100 + k, color: '#fff3c4', alpha: a, taper: false }); }
    const my = moonY(); ctx.globalAlpha = night; ctx.fillStyle = '#fff4d6'; ctx.beginPath(); ctx.arc(W * .18, my, 22 * S, 0, 7); ctx.fill();
    ctx.fillStyle = mix(PH[2][0], PH[2][1], .3); ctx.beginPath(); ctx.arc(W * .18 + 9 * S, my - 5 * S, 19 * S, 0, 7); ctx.fill(); ctx.globalAlpha = 1;
    pos.moon = [W * .18, my];
  }

  // sun with a breathing glow and pen-stroke rays
  const sx = W * .64 + par * 6, sy = sunY(), sr = 46 * S, sunA = (1 - clamp((phase - 1.08) / .2)) * (1 - Math.max(wx.rain, wx.snow * .8) * .7); pos.sun = [sx, sy, sr];
  if (sunA > 0) {
    const br = 1 + Math.sin(t * 1.1) * .07, gl = ctx.createRadialGradient(sx, sy, sr * .6, sx, sy, sr * 5.5 * br);
    gl.addColorStop(0, `rgba(255,222,140,${.55 * sunA})`); gl.addColorStop(.35, `rgba(255,190,120,${.2 * sunA})`); gl.addColorStop(1, 'rgba(255,170,110,0)');
    ctx.fillStyle = gl; ctx.fillRect(sx - sr * 6, sy - sr * 6, sr * 12, sr * 12);
    for (let i = 0; i < 16; i++) { const an = i / 16 * 6.283 + t * .05, r0 = sr * 1.3, r1 = sr * (1.8 + .35 * Math.sin(t * 1.2 + i * 2.1));
      pen(ctx, [[sx + Math.cos(an) * r0, sy + Math.sin(an) * r0], [sx + Math.cos(an) * r1, sy + Math.sin(an) * r1]], { w: 1.6, seed: i * 13 + boil * 3, color: '#b9652f', alpha: sunA * .8 }); }
    ctx.globalAlpha = sunA; ctx.fillStyle = 'rgba(255,214,110,.85)'; ctx.beginPath(); ctx.arc(sx, sy, sr, 0, 7); ctx.fill();
    ctx.fillStyle = 'rgba(255,240,190,.7)'; ctx.beginPath(); ctx.arc(sx - sr * .2, sy - sr * .2, sr * .6, 0, 7); ctx.fill(); ctx.globalAlpha = 1;
    pen(ctx, Array.from({ length: 25 }, (_, i) => [sx + Math.cos(i / 24 * 6.283) * sr, sy + Math.sin(i / 24 * 6.283) * sr]), { w: 1.8, wob: 1.4, seed: 70 + boil, color: '#b9652f', alpha: sunA, taper: false });
  }

  if (!dragged && sunA > .5) { const bob = Math.sin(t * 3) * 4 * S;
    for (const dir of [-1, 1]) { const ay = sy + dir * (sr * 1.55 + 6 * S) + dir * bob;
      pen(ctx, [[sx - 7 * S, ay - dir * 6 * S], [sx, ay], [sx + 7 * S, ay - dir * 6 * S]], { w: 1.8, wob: .8, seed: 90 + dir + boil, alpha: .85, taper: false }); }
    ctx.font = `${Math.max(17, Math.round(22 * S))}px UglyDave, cursive`; ctx.fillStyle = INK; const tw = ctx.measureText('drag me').width, sd = sx + sr * 1.9 + tw < W - 8 ? 1 : -1, tx2 = sd > 0 ? sx + sr * 1.9 : sx - sr * 1.9 - tw;
    ctx.globalAlpha = .85; ctx.fillText('drag me', tx2, sy - sr * .9 + bob); ctx.globalAlpha = 1;
    pen(ctx, [[sx + sd * sr * 1.95, sy - sr * .75 + bob], [sx + sd * sr * 1.55, sy - sr * .45], [sx + sd * sr * 1.25, sy - sr * .3]], { w: 1.4, wob: .8, seed: 95 + boil, alpha: .8 }); }
  for (const c of clouds) { const span = W + c.sp.w * 2, x = ((t * c.v + c.off * span) % span) - c.sp.w + par * 8;
    ctx.globalAlpha = 1 - night * .75; ctx.drawImage(c.sp.c, x, c.y, c.sp.w, c.sp.h); ctx.globalAlpha = 1; c.box = [x, c.y, x + c.sp.w, c.y + c.sp.h]; }
  const overcast = Math.max(wx.rain, wx.snow * .85);
  if (overcast > .02) { // the sky greys over and heavy clouds roll in
    for (const c of stormClouds) { const span = W + c.sp.w * 2, x = (((still ? 0 : t) * c.v * (1 + wx.storm) + c.off * span) % span) - c.sp.w + par * 8;
      ctx.globalAlpha = Math.min(1, overcast * 1.1) * (1 - night * .3); ctx.drawImage(c.sp.c, x, c.y, c.sp.w, c.sp.h); }
    ctx.globalAlpha = 1; }

  // birds
  if (!still && t > nextFlock && wx.rain < .35 && wx.snow < .35) { spawnFlock(t); nextFlock = t + 8 + Math.random() * 9; }
  if (!still && t - hawkT > 40 && Math.random() < .002) hawkT = t;
  for (let i = flocks.length - 1; i >= 0; i--) {
    const fl = flocks[i]; fl.x += fl.dir * fl.sp / 60 * (1 + fl.scared * 1.5); let alive = false;
    fl.birds.forEach((b, j) => { if (fl.scared) { b.ox += b.vx / 60; b.oy += b.vy / 60; b.vy -= 2; }
      b.x = fl.x + b.dx + b.ox; b.y = fl.y + b.dy + Math.sin(t * 1.1 + b.ph) * 5 + b.oy;
      if (b.x > -80 && b.x < W + 80 && b.y > -60) alive = true;
      bird(b.x, b.y, b.s, Math.sin(t * b.rate * (fl.scared ? 1.7 : 1) + b.ph), 500 + j * 2, boil); });
    if (!alive && t - fl.t0 > 3) flocks.splice(i, 1);
  }
  if (t - hawkT < 30) { const an = t * .35, k = (t - hawkT) / 30; ctx.globalAlpha = Math.min(1, k * 5, (1 - k) * 5);
    bird(W * .3 + Math.cos(an) * 90 * S, L.horizon * .3 + Math.sin(an) * 26 * S, 1.6 * S, Math.sin(t * 2) * .3, 700, boil); ctx.globalAlpha = 1; }

  // mountains and lake
  const bx = -par * 10;
  ctx.drawImage(layers.back, bx - 40, 0, W + 80, H);
  // the mountains, upside down in the water, broken up by little waves
  const lakeH = L.shore - L.horizon + 20, src = layers.back, q = src.width / (W + 80);
  ctx.save(); ctx.beginPath(); ctx.rect(0, L.horizon + 3, W, lakeH); ctx.clip();
  for (let y = 0; y < lakeH; y += 3) { const k = y / lakeH, sy2 = L.horizon - y * 1.05 - 3, off = Math.sin(t * 1.3 + y * .09) * (1.5 + k * 6) + Math.sin(t * .7 + y * .03) * 2;
    if (sy2 < 0) break; ctx.globalAlpha = .38 * (1 - k * .7); ctx.drawImage(src, 0, sy2 * q, src.width, 3 * q, bx + off - 40, L.horizon + 3 + y, W + 80, 3); }
  ctx.restore(); ctx.globalAlpha = 1;
  // sun or moon path on the water + little ripple strokes
  const rx = night > .5 ? W * .18 : sx, rcol = night > .5 ? '#fff4d6' : '#ffd36a', ra = (night > .5 ? night : sunA) * (1 - wx.rain * .75);
  for (let i = 0, y = L.horizon + 7 * S; y < L.shore; y += 8 * S, i++) { const k = (y - L.horizon) / (L.shore - L.horizon), w = (14 + k * 64) * S * (.7 + .3 * Math.sin(t * 2 + i)), xo = Math.sin(t * 1.4 + i) * 5;
    pen(ctx, [[rx - w / 2 + xo, y], [rx + w / 2 + xo, y]], { w: 2.6, wob: 1, seed: 200 + i + boil, color: rcol, alpha: ra * (1 - k * .5) }); }
  for (let i = 0; i < 20; i++) { const y = L.horizon + ((i * 37) % 100) / 100 * (L.shore - L.horizon - 12) + 8, x = ((i * 211 + t * (9 + i % 5 * 3)) % (W + 80)) - 40;
    pen(ctx, [[x, y], [x + (12 + i % 3 * 8) * S, y - 1]], { w: 1, wob: .6, seed: 250 + i + boil, alpha: .5, color: '#3d5f78' }); }

  // near shore: hills, cabin and its smoke, trees
  const mxo = -par * 26;
  ctx.drawImage(layers.mid, mxo - 40, 0, W + 80, H);
  if (wx.snow > .02) snowCover(L.hill, mxo, wx.snow);
  const cab = sprites.cabin[boil], cx = L.cabin.x + mxo, cby = L.cabin.y;
  if (!still && t > nextPuff) { puffs.push({ t0: t }); nextPuff = t + .9; }
  for (let i = puffs.length - 1; i >= 0; i--) { const a2 = t - puffs[i].t0; if (a2 > 6) { puffs.splice(i, 1); continue; }
    const p0x = cx - cab.ax + cab.chim[0], p0y = cby - cab.h + cab.chim[1], px2 = p0x + a2 * 8 * S + wind * a2 * 5, py2 = p0y - a2 * 15 * S, r = (3 + a2 * 3.5) * S;
    puff(px2, py2, r, .55 * (1 - a2 / 6), 800 + (i % 5) * 9 + boil); }
  drawTrain(t, mxo, boil, wind);
  ctx.drawImage(cab.c, cx - cab.ax, cby - cab.h, cab.w, cab.h);
  updateCamp(t, mxo, boil);
  for (const tr of nearTrees) if (tr.x < L.cabin.x) drawSprite((tr.kind === 'a' ? sprites.aspens[tr.v % 2] : sprites.pines[tr.v])[boil], tr.x + mxo, hillY(tr.x) + (12 + tr.s * 20) * S, tr.s, still ? 0 : wind * .05 + Math.sin(t * 1.4 + tr.ph) * .018);
  for (const tr of nearTrees) if (tr.x >= L.cabin.x) drawSprite((tr.kind === 'a' ? sprites.aspens[tr.v % 2] : sprites.pines[tr.v])[boil], tr.x + mxo, hillY(tr.x) + (12 + tr.s * 20) * S, tr.s, still ? 0 : wind * .05 + Math.sin(t * 1.4 + tr.ph) * .018);
  drawCamp(t, mxo, boil);
  drawHerd(t, dt, mxo, boil);

  // meadow, big trees and grass
  const fxo = -par * 44;
  ctx.drawImage(layers.front, fxo - 40, 0, W + 80, H);
  if (wx.snow > .02) snowCover(L.mead, fxo, wx.snow);
  for (const tr of frontTrees) drawSprite((tr.kind === 'a' ? sprites.aspens[tr.v % 2] : sprites.pines[tr.v])[boil], tr.x + fxo, L.meadow + 16 * S, tr.s, still ? 0 : wind * .06 + Math.sin(t * 1.4 + tr.ph) * .02);
  for (const g of grass) {
    const x = g.x - par * 50, b = H + 4, bend = still ? 0 : (wind * 16 + Math.sin(t * 2.1 + g.ph) * 5) * (g.h / 60), tx = x + bend, ty = b - g.h;
    pen(ctx, [[x, b], [x + bend * .35, b - g.h * .5], [tx, ty]], { w: 1.5, wob: .7, seed: 1000 + g.seed * 3 + boil, color: '#4f5e2c' });
    if (g.fl === 'wheat') { ctx.fillStyle = 'rgba(214,166,72,.9)'; ctx.beginPath(); ctx.ellipse(tx, ty - 5 * S, 2.6 * S, 6.5 * S, bend / 60, 0, 7); ctx.fill(); }
    else if (g.fl) { ctx.fillStyle = rgba(g.fl, .9); for (let k = 0; k < 4; k++) { ctx.beginPath(); ctx.arc(tx + Math.cos(k * 1.57 + g.ph) * 2.6 * S, ty + Math.sin(k * 1.57 + g.ph) * 2.6 * S, 2.6 * S, 0, 7); ctx.fill(); }
      ctx.fillStyle = '#f0c040'; ctx.beginPath(); ctx.arc(tx, ty, 1.4 * S, 0, 7); ctx.fill(); }
  }

  // evening: a violet glaze over the land, warm windows, fireflies
  const shade = late * .22 + night * .5;
  if (shade > 0) { ctx.globalCompositeOperation = 'multiply'; const eg = ctx.createLinearGradient(0, L.horizon - H * .38, 0, L.horizon - H * .2); eg.addColorStop(0, '#ffffff'); eg.addColorStop(1, mix('#ffffff', '#4b4f9c', Math.min(1, shade * 1.3))); ctx.fillStyle = eg; ctx.fillRect(0, L.horizon - H * .38, W, H); ctx.globalCompositeOperation = 'source-over'; }
  if (wx.rain > .02 || wx.snow > .02) { ctx.globalCompositeOperation = 'multiply'; const wg = ctx.createLinearGradient(0, 0, 0, H);
    wg.addColorStop(0, mix('#ffffff', '#5f6580', Math.min(1, wx.rain * .55 + wx.storm * .4 + wx.snow * .3))); wg.addColorStop(1, mix('#ffffff', '#7e859c', Math.min(1, wx.rain * .35 + wx.storm * .3 + wx.snow * .12)));
    ctx.fillStyle = wg; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over'; }
  const glow = Math.max(clamp((phase - .7) / .5), wx.storm * .8);
  if (glow > 0) { ctx.globalCompositeOperation = 'lighter';
    for (const [wx, wy] of cab.win) { const gx = cx - cab.ax + wx, gy = cby - cab.h + wy, gg = ctx.createRadialGradient(gx, gy, 0, gx, gy, 30 * S);
      gg.addColorStop(0, `rgba(255,196,96,${.85 * glow})`); gg.addColorStop(1, 'rgba(255,150,70,0)'); ctx.fillStyle = gg; ctx.fillRect(gx - 30 * S, gy - 30 * S, 60 * S, 60 * S); }
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, H); ctx.rect(cx - cab.ax + 10, cby - cab.h + 4 * S, cab.w - 20, cab.h - 10 - 4 * S); ctx.clip('evenodd'); // the train runs behind the cabin: keep its lights off the house
    for (const [gx, gy] of trainLights) { const gg = ctx.createRadialGradient(gx, gy, 0, gx, gy, 9 * S);
      gg.addColorStop(0, `rgba(255,200,110,${.75 * glow})`); gg.addColorStop(1, 'rgba(255,150,70,0)'); ctx.fillStyle = gg; ctx.fillRect(gx - 9 * S, gy - 9 * S, 18 * S, 18 * S); }
    if (trainLights.lamp && train) { const [lx, ly] = trainLights.lamp, d = train.dir, beam = ctx.createLinearGradient(lx, 0, lx + d * 120 * S, 0);
      beam.addColorStop(0, `rgba(255,226,150,${.45 * glow})`); beam.addColorStop(1, 'rgba(255,200,120,0)'); ctx.fillStyle = beam;
      ctx.beginPath(); ctx.moveTo(lx, ly - 2 * S); ctx.lineTo(lx + d * 120 * S, ly - 22 * S); ctx.lineTo(lx + d * 120 * S, ly + 18 * S); ctx.lineTo(lx, ly + 2 * S); ctx.fill();
      const lg = ctx.createRadialGradient(lx, ly, 0, lx, ly, 10 * S); lg.addColorStop(0, `rgba(255,240,190,${glow})`); lg.addColorStop(1, 'rgba(255,220,150,0)'); ctx.fillStyle = lg; ctx.fillRect(lx - 10 * S, ly - 10 * S, 20 * S, 20 * S); }
    ctx.restore();
    const ff = clamp((phase - .6) / .6) * (1 - wx.rain) * (1 - wx.snow);
    for (const fl of flies) { const x = fl.x * W + Math.sin(t * fl.sp + fl.ph) * 40, y = L.shore + (H - L.shore) * fl.y + Math.cos(t * fl.sp * 1.3 + fl.ph) * 14;
      ctx.fillStyle = `rgba(255,240,150,${ff * (.35 + .65 * Math.max(0, Math.sin(t * 2.4 + fl.ph)))})`; ctx.beginPath(); ctx.arc(x, y, 2.6 * S, 0, 7); ctx.fill(); }
    ctx.globalCompositeOperation = 'source-over'; }

  drawFire(t, mxo, night);
  drawRain(t); drawSnow(t);
  drawBolt(t);

  // paper grain over everything so the paint sits in the paper
  ctx.globalCompositeOperation = 'multiply'; ctx.globalAlpha = .5; ctx.drawImage(layers.paper, 0, 0, W, H); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  if (gl) gl.draw(t, still ? 1 : (k => k * k * (3 - 2 * k))(clamp((t - (t0 ??= t)) / 3.6)));
  if (!still) requestAnimationFrame(frame);
}
let t0 = null, lastT = null, idleT = null, autoDir = 1;

// ---------- input ----------
const timeEl = document.getElementById('time'), label = document.getElementById('timeLabel');
const nameOf = p => p < .6 ? 'Golden hour' : p < 1.35 ? 'Sunset' : 'Night';
function updLabel() { const n = nameOf(phase) + (wx.rain > .5 ? (wx.storm > .5 ? ' · storm' : ' · rain') : wx.snow > .5 ? ' · snow' : ''); if (label.textContent !== n) label.textContent = n; }
const setPhase = p => { phase = clamp(p, 0, 2); timeEl.value = phase.toFixed(2); updLabel(); if (still) frame(performance.now()); };
timeEl.addEventListener('input', () => { idleT = performance.now() / 1000; setPhase(+timeEl.value); });
label.textContent = nameOf(phase);
const target = gl ? document.getElementById('paint') : cv;
let drag = null;
const near = (e, p, r) => p && Math.hypot(e.clientX - p[0], e.clientY - p[1]) < r;
target.addEventListener('pointerdown', e => {
  if (near(e, pos.sun, pos.sun[2] * 1.9 + 14) && phase < 1.25) drag = 'sun';
  else if (near(e, pos.moon, 50 * S) && phase > 1.15) drag = 'moon';
  if (drag) { target.setPointerCapture(e.pointerId); target.className = 'grabbing'; dragged = true; return; }
  const bi = herd.find(b => b.box && e.clientX > b.box[0] && e.clientX < b.box[2] && e.clientY > b.box[1] - 8 && e.clientY < b.box[3] + 6);
  if (bi) { const now = performance.now() / 1000; for (const b of herd) { b.trot = now + 1.6 + Math.random() * .6; b.dir = Math.sign(b.x - bi.x) || bi.dir; b.walk = true; b.until = b.trot + 2; } return; }
  if (trainBoxes.some(([x0, y0, x1, y1]) => e.clientX > x0 - 6 && e.clientX < x1 + 6 && e.clientY > y0 - 10 && e.clientY < y1 + 6)) {
    whistleT = performance.now() / 1000; nextTrainPuff = 0; toot(); if (still) frame(performance.now()); return; }
  if (e.clientY < L.horizon) skyDrag = { x0: e.clientX, l0: wx.level, on: false, id: e.pointerId };
  let scared = false;
  for (const fl of flocks) if (!fl.scared && fl.birds.some(b => Math.hypot(b.x - e.clientX, b.y - e.clientY) < 70 * S)) { scared = true;
    fl.scared = 1; for (const b of fl.birds) { b.vx = (Math.random() - .5) * 240; b.vy = -60 - Math.random() * 120; } }
  const inCloud = clouds.some(c => c.box && e.clientX > c.box[0] + 20 && e.clientX < c.box[2] - 20 && e.clientY > c.box[1] + 10 && e.clientY < c.box[3] - 10) || (wx.rain > .3 && e.clientY < L.horizon * .4);
  if (skyDrag) { skyDrag.tap = !scared && inCloud; skyDrag.zap = !scared && wx.storm > .5 && e.clientY < L.horizon * .8; } // a tap on a cloud (without dragging) steps the weather on: clear, rain, storm
});
target.addEventListener('pointermove', e => {
  if (skyDrag && skyDrag.id === e.pointerId) { const dx = e.clientX - skyDrag.x0;
    if (!skyDrag.on && Math.abs(dx) > 14) { skyDrag.on = true; target.setPointerCapture(e.pointerId); }
    if (skyDrag.on) { wx.level = wx.lt = clamp(skyDrag.l0 + dx / (Math.min(W, 900) * .45) * 2, -1, 2); wx.target = Math.round(wx.level); wx.next = performance.now() / 1000 + 45; if (still) frame(performance.now()); return; } }
  if (drag === 'sun') setPhase(1.1 * (1 - (L.horizon - e.clientY) / (H * .4)));
  else if (drag === 'moon') setPhase(1 + (L.horizon - e.clientY) / (H * .36));
  else if (e.pointerType === 'mouse') target.className = (near(e, pos.sun, pos.sun[2] * 1.9 + 14) && phase < 1.25) || (near(e, pos.moon, 50 * S) && phase > 1.15) ? 'grab' : '';
});
const endDrag = () => { skyDrag = null; if (drag) { drag = null; target.className = ''; idleT = performance.now() / 1000; } };
target.addEventListener('pointerup', e => { if (skyDrag && !skyDrag.on && skyDrag.zap) { strike(performance.now() / 1000, e.clientX); if (still) frame(performance.now()); } else if (skyDrag && !skyDrag.on && skyDrag.tap) { setWeather([1, 2, -1, 0][wx.target + 1], performance.now() / 1000); if (still) { wx.level = wx.lt; frame(performance.now()); } } endDrag(); }); target.addEventListener('pointercancel', endDrag);
addEventListener('pointermove', e => { if (e.pointerType === 'mouse') parT = e.clientX / W - .5; });
addEventListener('deviceorientation', e => { if (e.gamma != null) parT = clamp(e.gamma / 40, -.5, .5); });
const btn = document.getElementById('music');
const music = createMusic({ onChange: s => {
  const on = s.playing && !s.muted, label = !s.playing ? 'Play music' : on ? `Mute music (${s.title})` : 'Unmute music';
  btn.classList.toggle('on', !!s.playing); btn.classList.toggle('muted', !!s.muted);
  btn.setAttribute('aria-pressed', String(on)); btn.setAttribute('aria-label', label); btn.title = label;
} });
btn.addEventListener('click', () => { if (!music.state().playing) music.start(); else music.toggleMute(); });

// listen links: plain ink icons along the bottom
const nav = document.getElementById('links');
for (const pl of PLATFORMS) { const a = document.createElement('a'); a.href = pl.url; a.target = '_blank'; a.rel = 'noopener'; a.title = pl.name; a.setAttribute('aria-label', pl.name);
  a.innerHTML = pl.name === 'UnitedMasters' // letters cut out of the ink disc, like the Spotify and Shazam marks
    ? '<svg viewBox="0 0 24 24" aria-hidden="true"><mask id="um"><rect width="24" height="24" fill="#fff"/><text x="12" y="16.2" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-weight="700" font-size="11" fill="#000">UM</text></mask><circle cx="12" cy="12" r="11" fill="currentColor" mask="url(#um)"/></svg>'
    : pl.svg; nav.append(a); }

build();
document.fonts.ready.then(() => requestAnimationFrame(frame));
