// Big Sky: a hand-drawn Montana sunset. Ink lines that wobble like a flip-book,
// watercolour washes on cream paper, pencil hatching, and everything moving a little.
import { createMusic } from '../shared/music.js';

const cv = document.getElementById('sky');
const ctx = cv.getContext('2d');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const INK = '#2b2420';

// ---------- tiny random helpers ----------
const rng = (seed = 1) => { let s = (seed * 2654435761) >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; };
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const hex = h => h[0] === '#' ? [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)) : h.match(/\d+/g).map(Number);
const mix = (a, b, t) => { const A = hex(a), B = hex(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',')})`; };
const rgba = (c, a) => { const [r, g, b] = hex(c); return `rgba(${r},${g},${b},${a})`; };

// ---------- hand-drawn line + wash ----------
let boil = 0, S = 1;                 // boil: which wobble the ink is on (changes 8 times a second)
function wobble(pts, amp, seed, closed) {
  const R = rng(seed), out = [], n = pts.length, segs = closed ? n : n - 1;
  for (let i = 0; i < segs; i++) {
    const [ax, ay] = pts[i], [bx, by] = pts[(i + 1) % n], len = Math.hypot(bx - ax, by - ay), k = Math.max(1, Math.round(len / (16 * S)));
    for (let j = 0; j < k; j++) { const t = j / k; out.push([ax + (bx - ax) * t + (R() - .5) * amp * S, ay + (by - ay) * t + (R() - .5) * amp * S]); }
  }
  if (!closed) out.push([pts[n - 1][0] + (R() - .5) * amp * S, pts[n - 1][1] + (R() - .5) * amp * S]);
  return out;
}
function trace(p, closed) {
  ctx.beginPath(); ctx.moveTo(p[0][0], p[0][1]);
  for (let i = 1; i < p.length - 1; i++) ctx.quadraticCurveTo(p[i][0], p[i][1], (p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2);
  const l = p[p.length - 1]; ctx.lineTo(l[0], l[1]); if (closed) ctx.closePath();
}
function ink(pts, { closed = false, w = 1.8, amp = 2.2, seed = 1, color = INK, twice = true, alpha = 1 } = {}) {
  ctx.lineCap = ctx.lineJoin = 'round'; ctx.strokeStyle = color; ctx.globalAlpha = alpha;
  ctx.lineWidth = w * S; trace(wobble(pts, amp, seed * 31 + boil * 977, closed), closed); ctx.stroke();
  if (twice) { ctx.lineWidth = w * .45 * S; ctx.globalAlpha = alpha * .55; trace(wobble(pts, amp * 1.6, seed * 57 + boil * 389 + 5, closed), closed); ctx.stroke(); }
  ctx.globalAlpha = 1;
}
function wash(pts, color, { seed = 1, alpha = .78, amp = 5 } = {}) {
  const p = wobble(pts, amp, seed * 13 + 7, true);
  ctx.fillStyle = rgba(color, alpha); trace(p, true); ctx.fill();
  ctx.save(); ctx.translate(2.5 * S, 1.5 * S); ctx.fillStyle = rgba(color, alpha * .22); trace(p, true); ctx.fill(); ctx.restore();
  ctx.strokeStyle = rgba(mix(color, '#3a2a40', .35), .28); ctx.lineWidth = 2.2 * S; trace(p, true); ctx.stroke(); // pigment pools at the edge
}
function hatch(poly, gap, ang, seed, alpha = .5) {
  ctx.save(); trace(poly, true); ctx.clip();
  const xs = poly.map(p => p[0]), ys = poly.map(p => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const dx = Math.cos(ang), dy = Math.sin(ang), L = (x1 - x0) + (y1 - y0);
  for (let o = -L, i = 0; o < L; o += gap * S, i++) {
    const cx = (x0 + x1) / 2 + o * -dy, cy = (y0 + y1) / 2 + o * dx;
    ink([[cx - dx * L, cy - dy * L], [cx + dx * L, cy + dy * L]], { w: .7, amp: 1.4, seed: seed + i, twice: false, alpha });
  }
  ctx.restore();
}
const circle = (cx, cy, r, n = 20, bump = 0, seed = 1) => { const R = rng(seed); return Array.from({ length: n }, (_, i) => { const a = i / n * Math.PI * 2, rr = r * (1 + (R() - .5) * bump); return [cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]; }); };

// ---------- paper ----------
const paper = document.createElement('canvas');
function makePaper(w, h) {
  paper.width = w; paper.height = h; const p = paper.getContext('2d'), R = rng(9);
  p.fillStyle = '#f3ead6'; p.fillRect(0, 0, w, h);
  const d = p.getImageData(0, 0, w, h), a = d.data;
  for (let i = 0; i < a.length; i += 4) { const n = (R() - .5) * 18; a[i] += n; a[i + 1] += n; a[i + 2] += n * .8; }
  p.putImageData(d, 0, 0);
  p.strokeStyle = 'rgba(120,95,70,.07)'; p.lineWidth = 1;
  for (let i = 0; i < w * h / 2500; i++) { const x = R() * w, y = R() * h, a2 = R() * 6.28, l = 6 + R() * 22; p.beginPath(); p.moveTo(x, y); p.quadraticCurveTo(x + Math.cos(a2) * l, y + Math.sin(a2 + 1) * l, x + Math.cos(a2) * l * 1.6, y + Math.sin(a2) * l); p.stroke(); }
  const v = p.createRadialGradient(w / 2, h / 2, Math.min(w, h) * .3, w / 2, h / 2, Math.max(w, h) * .75);
  v.addColorStop(0, 'rgba(90,60,40,0)'); v.addColorStop(1, 'rgba(90,60,40,.22)'); p.fillStyle = v; p.fillRect(0, 0, w, h);
}

// ---------- scene layout ----------
let W = 0, H = 0, DPR = 1, L = {}, far, mid, hills, trees = [], grass = [], stars = [], flies = [], clouds = [];
function ridge(seed, base, height, minHalf, maxHalf) {
  const R = rng(seed), pts = [[-60, base]], tops = []; let x = -60;
  while (x < W + 60) { const half = (minHalf + R() * (maxHalf - minHalf)) * S, top = base - height * (.55 + R() * .45);
    pts.push([x + half * .45, base - (base - top) * (.45 + R() * .2)]); pts.push([x + half, top]); tops.push([x + half, top, half]);
    x += half * (1.6 + R() * .5); pts.push([x - half * .3, base - (base - top) * (.25 + R() * .2)]); }
  pts.push([W + 60, base]); return { pts, tops, base };
}
function layout() {
  DPR = Math.min(2, devicePixelRatio || 1); W = innerWidth; H = innerHeight;
  cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR);
  makePaper(Math.ceil(W), Math.ceil(H));
  S = clamp(Math.min(W / 1300, H / 800), .6, 1.3);
  const tall = H > W;
  L.horizon = H * (tall ? .58 : .62); L.shore = H * (tall ? .72 : .76); L.meadow = H * (tall ? .84 : .87);
  far = ridge(3, L.horizon, H * .3, 110, 210);
  mid = ridge(11, L.horizon + 2, H * .17, 80, 150);
  const R = rng(5); hills = [[-60, H]]; for (let x = -60; x <= W + 80; x += 60 * S) hills.push([x, L.shore + Math.sin(x / (230 * S)) * 16 * S + Math.sin(x / (97 * S)) * 6 * S]); hills.push([W + 80, H]);
  trees = []; for (let i = 0; i < 24; i++) { const row = R() < .5 ? 0 : 1, x = R() * (W + 80) - 40;
    if (row === 1 && Math.abs(x - W * .5) < W * .17) continue; if (Math.abs(x - W * .2) < (row ? 80 : 110) * S) continue;
    trees.push({ x, row, kind: R() < .25 ? 'aspen' : 'pine', h: (row ? 150 : 90) * (.75 + R() * .5) * S, ph: R() * 6.28, seed: i + 1 }); }
  trees.sort((a, b) => a.row - b.row);
  grass = Array.from({ length: Math.round(W / 9) }, (_, i) => ({ x: (i + R()) * 9, h: (24 + R() * 40) * S, ph: R() * 6.28, head: R() < .45, seed: i }));
  stars = Array.from({ length: 70 }, () => ({ x: R() * W, y: R() * L.horizon * .7, s: (2 + R() * 3) * S, ph: R() * 6.28 }));
  flies = Array.from({ length: 24 }, () => ({ x: R(), y: R(), ph: R() * 6.28, sp: .3 + R() * .5 }));
  clouds = [0, 1, 2].map(i => ({ y: H * (.1 + i * .09), w: (200 + i * 50) * S, sp: 6 + i * 3, off: i * .37, seed: 40 + i }));
  if (still) frame(performance.now());
}
addEventListener('resize', layout);

// ---------- colours by time of day: 0 golden hour, 1 dusk, 2 night ----------
const SKY = [['#9fb3d9', '#f2a7a0', '#f7c46c'], ['#5b5f9e', '#c66f8a', '#f0935f'], ['#1c2148', '#2c2f63', '#433d78']];
const skyAt = (p, k) => p <= 1 ? mix(SKY[0][k], SKY[1][k], p) : mix(SKY[1][k], SKY[2][k], p - 1);

// ---------- things that move ----------
let phase = +document.getElementById('time').value, par = { x: 0 }, parT = { x: 0 };
const flocks = []; let nextFlock = 1.2, hawkT = -99; const puffs = []; let nextPuff = 0;
function spawnFlock(t) {
  const dir = Math.random() < .5 ? 1 : -1, n = 4 + Math.floor(Math.random() * 5), birds = [];
  for (let i = 0; i < n; i++) { const k = Math.ceil(i / 2), sd = i % 2 ? 1 : -1; birds.push({ dx: -dir * k * 30 * S, dy: sd * k * 14 * S, ph: Math.random() * 6.28, rate: 6 + Math.random() * 3, s: (.8 + Math.random() * .4) * S, ox: 0, oy: 0, vx: 0, vy: 0 }); }
  flocks.push({ x: dir > 0 ? -60 : W + 60, y: H * (.14 + Math.random() * .22), dir, sp: (55 + Math.random() * 35) * S, birds, t0: t, scared: 0 });
}
function bird(x, y, s, flap, seed) { // a hand-drawn "m" gull
  const u = flap * 9 * s;
  ink([[x - 14 * s, y - u * .6 + 2 * s], [x - 7 * s, y - 6 * s - u], [x, y]], { w: 1.6, amp: 1, seed, twice: false });
  ink([[x, y], [x + 7 * s, y - 6 * s - u], [x + 14 * s, y - u * .6 + 2 * s]], { w: 1.6, amp: 1, seed: seed + 1, twice: false });
}
function pine(t, x, base, h, sway, seed) {
  ctx.save(); ctx.translate(x, base); ctx.transform(1, 0, -sway, 1, 0, 0);
  ink([[0, 0], [0, -h * .3]], { w: 2.2, seed }); const tiers = 4;
  for (let i = 0; i < tiers; i++) { const k = i / tiers, top = -h * (1 - k * .3), bot = -h * (.6 - k * .38), hw = h * (.13 + k * .15);
    const tri = [[0, top], [hw, bot], [hw * .3, bot - 4 * S], [-hw * .3, bot - 3 * S], [-hw, bot]];
    wash(tri, i % 2 ? '#3f6e55' : '#4f8060', { seed: seed * 7 + i, alpha: .85, amp: 3 }); ink(tri, { closed: true, w: 1.5, seed: seed * 5 + i }); }
  ctx.restore();
}
function aspen(t, x, base, h, sway, seed) {
  ctx.save(); ctx.translate(x, base); ctx.transform(1, 0, -sway * 1.4, 1, 0, 0);
  ink([[-3 * S, 0], [-2 * S, -h * .6]], { w: 1.4, seed }); ink([[3 * S, 0], [2 * S, -h * .6]], { w: 1.4, seed: seed + 2 });
  for (let i = 0; i < 3; i++) ink([[-2 * S, -h * (.2 + i * .14)], [1 * S, -h * (.2 + i * .14) + 1]], { w: 1.2, seed: seed + 10 + i, twice: false });
  const crown = circle(0, -h * .72, h * .26, 16, .35, seed);
  wash(crown, seed % 2 ? '#f2b84b' : '#e9973a', { seed, alpha: .85 }); ink(crown, { closed: true, w: 1.4, seed: seed + 3 });
  ctx.restore();
}

// ---------- draw ----------
function frame(now) {
  const t = now / 1000; boil = still ? 0 : Math.floor(t * 8) % 3;
  const night = clamp(phase - 1), late = clamp(phase);
  par.x += (parT.x - par.x) * .05;
  const wind = Math.sin(t * .55) * .55 + Math.sin(t * 1.63) * .2 + Math.max(0, Math.sin(t * .13)) ** 8 * .9;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  ctx.drawImage(paper, 0, 0, W, H);

  // sky wash: soft watercolour bands with the paper showing at the edges
  const sg = ctx.createLinearGradient(0, 0, 0, L.horizon);
  sg.addColorStop(0, rgba(skyAt(phase, 0), .75)); sg.addColorStop(.55, rgba(skyAt(phase, 1), .75)); sg.addColorStop(1, rgba(skyAt(phase, 2), .85));
  ctx.fillStyle = sg; trace(wobble([[14, 18], [W - 14, 14], [W - 10, L.horizon + 4], [10, L.horizon + 6]], 10, 3, true), true); ctx.fill();
  for (let i = 0; i < 5; i++) { const R = rng(70 + i), bx = R() * W, by = R() * L.horizon * .8, br = (140 + R() * 160) * S, bg = ctx.createRadialGradient(bx, by, 0, bx, by, br);
    bg.addColorStop(0, rgba(skyAt(phase, i % 3), .25)); bg.addColorStop(1, rgba(skyAt(phase, i % 3), 0)); ctx.fillStyle = bg; ctx.fillRect(bx - br, by - br, br * 2, br * 2); }

  // stars and moon
  if (night > 0) {
    for (const s of stars) { const a = night * (.55 + .45 * Math.sin(t * 2 + s.ph)); if (a < .05) continue;
      for (let k = 0; k < 3; k++) { const an = k / 3 * Math.PI; ink([[s.x - Math.cos(an) * s.s, s.y - Math.sin(an) * s.s], [s.x + Math.cos(an) * s.s, s.y + Math.sin(an) * s.s]], { w: 1.1, amp: .6, seed: s.x + k, twice: false, color: '#fff3c4', alpha: a }); } }
    const mx = W * .2, my = H * .16, mr = 24 * S, moon = circle(mx, my, mr, 18, .05, 4);
    ctx.globalAlpha = night; wash(moon, '#fff4d6', { alpha: .95 }); ctx.globalAlpha = 1;
    ink(moon, { closed: true, w: 1.4, seed: 4, color: '#5a4a6a', alpha: night });
  }

  // sun: wash, glow and hand-drawn rays that breathe and turn
  const sx = W * .63 + par.x * 6, sy = L.horizon - H * (.2 - late * .2) - 6, sr = 54 * S, sunA = 1 - clamp((phase - .85) / .3);
  if (sunA > 0) {
    const gl = ctx.createRadialGradient(sx, sy, sr * .5, sx, sy, sr * 4.5); gl.addColorStop(0, `rgba(255,214,120,${.5 * sunA})`); gl.addColorStop(1, 'rgba(255,190,120,0)');
    ctx.fillStyle = gl; ctx.fillRect(sx - sr * 5, sy - sr * 5, sr * 10, sr * 10);
    ctx.globalAlpha = sunA;
    for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2 + t * .06, r0 = sr * 1.25, r1 = sr * (1.75 + .3 * Math.sin(t * 1.3 + i * 1.9));
      ink([[sx + Math.cos(a) * r0, sy + Math.sin(a) * r0], [sx + Math.cos(a) * r1, sy + Math.sin(a) * r1]], { w: 1.8, seed: 300 + i, color: '#b8642e', alpha: sunA }); }
    const sun = circle(sx, sy, sr, 22, .04, 8); wash(sun, '#ffd46a', { alpha: .95 * sunA, seed: 8 }); ink(sun, { closed: true, w: 2, seed: 8, color: '#b8642e', alpha: sunA });
    ctx.globalAlpha = 1;
  }

  // clouds drift
  for (const c of clouds) {
    const span = W + c.w * 2, x = ((t * c.sp + c.off * span) % span) - c.w + par.x * 8, y = c.y, R = rng(c.seed), pts = [];
    for (let i = 0; i <= 8; i++) { const u = i / 8; pts.push([x + u * c.w, y - Math.sin(u * Math.PI) * c.w * (.16 + R() * .1)]); }
    pts.push([x + c.w * .9, y + 10 * S], [x + c.w * .1, y + 10 * S]);
    wash(pts, night > .5 ? '#8c88b8' : '#fff6ee', { seed: c.seed, alpha: .8 - night * .4, amp: 4 }); ink(pts, { closed: true, w: 1.4, seed: c.seed, alpha: .8 });
  }

  // birds
  if (!still && t > nextFlock) { spawnFlock(t); nextFlock = t + 8 + Math.random() * 9; }
  if (!still && t - hawkT > 40 && Math.random() < .002) hawkT = t;
  for (let f = flocks.length - 1; f >= 0; f--) {
    const fl = flocks[f]; fl.x += fl.dir * fl.sp / 60 * (1 + fl.scared * 1.5); let alive = false;
    fl.birds.forEach((b, i) => {
      if (fl.scared) { b.ox += b.vx / 60; b.oy += b.vy / 60; b.vy -= 2; }
      b.x = fl.x + b.dx + b.ox; b.y = fl.y + b.dy + Math.sin(t * 1.1 + b.ph) * 5 + b.oy;
      if (b.x > -80 && b.x < W + 80 && b.y > -60) alive = true;
      bird(b.x, b.y, b.s, Math.sin(t * b.rate * (fl.scared ? 1.7 : 1) + b.ph), 500 + i);
    });
    if (!alive && t - fl.t0 > 3) flocks.splice(f, 1);
  }
  if (t - hawkT < 30) { const a = t * .35, k = (t - hawkT) / 30; ctx.globalAlpha = Math.min(1, k * 5, (1 - k) * 5);
    bird(W * .3 + Math.cos(a) * 90 * S, H * .2 + Math.sin(a) * 30 * S, 1.6 * S, Math.sin(t * 2) * .3, 700); ctx.globalAlpha = 1; }

  // mountains: far range with snow and pencil hatching, then the nearer ridge
  ctx.save(); ctx.translate(-par.x * 10, 0);
  wash(far.pts, '#9d8fc4', { seed: 3, alpha: .8 });
  far.tops.forEach(([x, y, half], i) => {
    const sh = [[x, y], [x + half * .62, far.base], [x + half * .1, far.base]]; hatch(sh, 7, -1.05, 900 + i * 40, .35);
    const sy2 = y + (far.base - y) * .2, sw = half * .3, cap = [[x, y], [x + sw, sy2], [x + sw * .35, sy2 - 8 * S], [x, sy2 + 3 * S], [x - sw * .4, sy2 - 7 * S], [x - sw, sy2]];
    wash(cap, '#fffaf2', { seed: 60 + i, alpha: .95, amp: 2 }); ink(cap, { closed: true, w: 1.2, seed: 60 + i }); });
  ink(far.pts.slice(1, -1), { w: 2, seed: 3 });
  ctx.restore();
  ctx.save(); ctx.translate(-par.x * 18, 0);
  wash(mid.pts, '#5e6aa6', { seed: 11, alpha: .85 });
  mid.tops.forEach(([x, y, half], i) => hatch([[x, y], [x + half * .7, mid.base], [x + half * .05, mid.base]], 6, -1.1, 1300 + i * 40, .4));
  ink(mid.pts.slice(1, -1), { w: 2, seed: 11 });
  ctx.restore();

  // lake
  const lake = [[-20, L.horizon + 2], [W + 20, L.horizon + 2], [W + 20, L.shore + 30], [-20, L.shore + 30]];
  wash(lake, mix('#7fb7d4', skyAt(phase, 2), .3), { seed: 21, alpha: .75, amp: 3 });
  const rx = night > .5 ? W * .2 : sx, rcol = night > .5 ? '#fff4d6' : '#ffd46a', ra = night > .5 ? night : sunA;
  for (let i = 0, y = L.horizon + 8 * S; y < L.shore; y += 9 * S, i++) {
    const k = (y - L.horizon) / (L.shore - L.horizon), w = (16 + k * 70) * S * (.7 + .3 * Math.sin(t * 2 + i)), xo = Math.sin(t * 1.4 + i) * 5;
    ink([[rx - w / 2 + xo, y], [rx + w / 2 + xo, y]], { w: 2.4, amp: 1.2, seed: 200 + i, twice: false, color: rcol, alpha: ra * (1 - k * .5) }); }
  for (let i = 0; i < 18; i++) { const y = L.horizon + ((i * 37) % 100) / 100 * (L.shore - L.horizon - 10) + 6, x = ((i * 211 + t * (10 + i % 5 * 3)) % (W + 80)) - 40;
    ink([[x, y], [x + (14 + i % 3 * 8) * S, y - 1]], { w: 1, amp: .8, seed: 250 + i, twice: false, alpha: .45 }); }

  // near shore: hills, cabin with smoke, trees
  wash(hills, '#7aa36a', { seed: 31, alpha: .85, amp: 4 }); ink(hills.slice(1, -1), { w: 2, seed: 31 });
  const cx = W * .2 - par.x * 28, cb = L.shore + 6 * S, cw = 92 * S, ch = 50 * S;
  if (!still && t > nextPuff) { puffs.push({ t0: t }); nextPuff = t + .9; }
  for (let i = puffs.length - 1; i >= 0; i--) { const a = t - puffs[i].t0; if (a > 6) { puffs.splice(i, 1); continue; }
    const px = cx + cw * .32 + a * 8 * S + wind * a * 5, py = cb - ch - 34 * S - a * 15 * S, r = (4 + a * 3.5) * S;
    ink(circle(px, py, r, 10, .3, 800 + (i % 4)).concat([[px + r, py]]), { w: 1.1, seed: 810 + (i % 4), twice: false, alpha: .6 * (1 - a / 6) }); }
  const body = [[cx - cw / 2, cb], [cx + cw / 2, cb], [cx + cw / 2, cb - ch], [cx - cw / 2, cb - ch]];
  wash(body, '#b27a4f', { seed: 41, alpha: .9, amp: 2 });
  for (let i = 1; i < 4; i++) ink([[cx - cw / 2, cb - ch * i / 4], [cx + cw / 2, cb - ch * i / 4]], { w: 1, seed: 42 + i, twice: false, alpha: .7 });
  ink(body, { closed: true, w: 1.8, seed: 41 });
  const chim = [[cx + cw * .25, cb - ch - 10 * S], [cx + cw * .25, cb - ch - 34 * S], [cx + cw * .38, cb - ch - 34 * S], [cx + cw * .38, cb - ch - 14 * S]];
  wash(chim, '#8c8a94', { seed: 47, alpha: .9, amp: 1.5 }); ink(chim, { w: 1.5, seed: 47 });
  const roof = [[cx - cw * .62, cb - ch + 2 * S], [cx, cb - ch - 34 * S], [cx + cw * .62, cb - ch + 2 * S]];
  wash(roof, '#b94a35', { seed: 43, alpha: .9, amp: 2 }); ink(roof, { closed: true, w: 1.9, seed: 43 });
  const glow = clamp((phase - .7) / .5);
  for (const wx of [-.3, .28]) { const win = [[cx + cw * wx - 9 * S, cb - ch * .65], [cx + cw * wx + 9 * S, cb - ch * .65], [cx + cw * wx + 9 * S, cb - ch * .3], [cx + cw * wx - 9 * S, cb - ch * .3]];
    wash(win, mix('#f7e3a6', '#ffc35a', glow), { seed: 44, alpha: .95, amp: 1 }); ink(win, { closed: true, w: 1.3, seed: 44 + wx * 10 }); }
  ink([[cx - 6 * S, cb], [cx - 6 * S, cb - ch * .55], [cx + 6 * S, cb - ch * .55], [cx + 6 * S, cb]], { w: 1.4, seed: 46 });

  for (const tr of trees) if (tr.row === 0) {
    const sway = still ? 0 : wind * .05 + Math.sin(t * 1.4 + tr.ph) * .018, x = tr.x - par.x * 28;
    (tr.kind === 'aspen' ? aspen : pine)(t, x, L.shore + 8 * S, tr.h, sway, tr.seed); }

  // meadow, front trees and grass
  const mead = [[-30, L.meadow + 8], ...Array.from({ length: 12 }, (_, i) => [i / 11 * (W + 60) - 30, L.meadow + Math.sin(i * 1.7) * 7 * S]), [W + 30, L.meadow + 8], [W + 30, H + 20], [-30, H + 20]];
  wash(mead, '#9dbb6a', { seed: 51, alpha: .85, amp: 4 }); ink(mead.slice(1, 13), { w: 2, seed: 51 });
  for (const tr of trees) if (tr.row === 1) {
    const sway = still ? 0 : wind * .06 + Math.sin(t * 1.4 + tr.ph) * .02, x = tr.x - par.x * 44;
    (tr.kind === 'aspen' ? aspen : pine)(t, x, L.meadow + 14 * S, tr.h, sway, tr.seed); }
  for (const g of grass) {
    const x = g.x - par.x * 50, b = H + 4, bend = still ? 0 : (wind * 18 + Math.sin(t * 2.2 + g.ph) * 5) * (g.h / 60);
    ink([[x, b], [x + bend * .4, b - g.h * .5], [x + bend, b - g.h]], { w: 1.4, amp: 1, seed: 1000 + g.seed, twice: false, color: '#4d5a2a' });
    if (g.head) { ctx.fillStyle = '#c9973f'; ctx.beginPath(); ctx.ellipse(x + bend, b - g.h - 5 * S, 2.6 * S, 6.5 * S, bend / 60, 0, 7); ctx.fill();
      ink(circle(x + bend, b - g.h - 5 * S, 4 * S, 6, .5, g.seed), { closed: true, w: .9, seed: g.seed, twice: false, alpha: .7 }); }
  }

  // evening: a blue-violet wash over the land, warm windows, fireflies
  const shade = late * .25 + night * .5;
  if (shade > 0) { ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = mix('#ffffff', '#4a4f9a', Math.min(1, shade * 1.3)); ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over'; }
  if (glow > 0) { ctx.globalCompositeOperation = 'lighter';
    for (const wx of [-.3, .28]) { const gx = cx + cw * wx, gy = cb - ch * .48, gg = ctx.createRadialGradient(gx, gy, 0, gx, gy, 34 * S);
      gg.addColorStop(0, `rgba(255,190,90,${.75 * glow})`); gg.addColorStop(1, 'rgba(255,150,70,0)'); ctx.fillStyle = gg; ctx.fillRect(gx - 34 * S, gy - 34 * S, 68 * S, 68 * S); }
    const ff = clamp((phase - .6) / .6);
    for (const f of flies) { const x = (f.x * W + Math.sin(t * f.sp + f.ph) * 40), y = L.shore + (H - L.shore) * f.y + Math.cos(t * f.sp * 1.3 + f.ph) * 14;
      ctx.fillStyle = `rgba(255,240,150,${ff * (.35 + .65 * Math.max(0, Math.sin(t * 2.4 + f.ph)))})`; ctx.beginPath(); ctx.arc(x, y, 2.6 * S, 0, 7); ctx.fill(); }
    ctx.globalCompositeOperation = 'source-over'; }

  // paper grain on top so the washes sit in the paper
  ctx.globalCompositeOperation = 'multiply'; ctx.globalAlpha = .55; ctx.drawImage(paper, 0, 0, W, H); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';

  if (!still) requestAnimationFrame(frame);
}

// ---------- input ----------
const timeEl = document.getElementById('time'), label = document.getElementById('timeLabel');
const nameOf = p => p < .6 ? 'Golden hour' : p < 1.4 ? 'Dusk' : 'Night';
timeEl.addEventListener('input', () => { phase = +timeEl.value; label.textContent = nameOf(phase); if (still) frame(performance.now()); });
label.textContent = nameOf(phase);
addEventListener('pointermove', e => { if (e.pointerType === 'mouse') parT.x = e.clientX / W - .5; });
addEventListener('deviceorientation', e => { if (e.gamma != null) parT.x = clamp(e.gamma / 40, -.5, .5); });
cv.addEventListener('pointerdown', e => {
  for (const fl of flocks) if (!fl.scared && fl.birds.some(b => Math.hypot(b.x - e.clientX, b.y - e.clientY) < 70 * S)) {
    fl.scared = 1; for (const b of fl.birds) { b.vx = (Math.random() - .5) * 240; b.vy = -60 - Math.random() * 120; } }
});

const btn = document.getElementById('music');
const music = createMusic({ onChange: s => { btn.textContent = s.playing && !s.muted ? s.title : 'Play music'; btn.setAttribute('aria-pressed', String(s.playing && !s.muted)); } });
btn.addEventListener('click', () => { if (!music.state().playing) music.start(); else music.toggleMute(); });

layout();
document.fonts.ready.then(() => requestAnimationFrame(frame));
