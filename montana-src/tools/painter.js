// Repaints Mr. Panda's texture atlases in place: each 4-vertex paper piece keeps its geometry and UVs,
// only the drawing inside its UV area changes. Runs in Chromium (canvas), driven by paint.js.
export let pieces = {};
const fontCSS = [];

export async function init() {
  pieces = await (await fetch('pieces.json')).json();
  for (const [fam, w, f] of [['Gaegu', 700, 'fonts/gaegu700.woff2'], ['Gaegu', 400, 'fonts/gaegu400.woff2'], ['Patrick Hand', 400, 'fonts/patrick.woff2']]) {
    const b = await (await fetch(f)).arrayBuffer();
    let s = ''; const u = new Uint8Array(b); for (let i = 0; i < u.length; i++) s += String.fromCharCode(u[i]);
    fontCSS.push(`@font-face{font-family:'${fam}';font-weight:${w};src:url(data:font/woff2;base64,${btoa(s)}) format('woff2')}`);
  }
}

export async function loadAtlas(name) {
  const img = new Image(); img.src = 'png/' + name + '.png'; await img.decode();
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const ctx = c.getContext('2d', { willReadFrequently: true }); ctx.drawImage(img, 0, 0);
  return { name, c, ctx, W: img.width, H: img.height, img };
}

// affine map from the piece's world plane (h = x or z, y) to atlas pixels
export function frame(key, A) {
  const p = pieces[key]; if (!p) throw new Error('no piece ' + key);
  const xs = p.w.map(v => v[0]), zs = p.w.map(v => v[2]), ys = p.w.map(v => v[1]);
  const spread = a => Math.max(...a) - Math.min(...a);
  const useZ = spread(zs) > spread(xs) * 1.5;
  const hs = p.w.map(v => useZ ? v[2] : v[0]);
  // least squares fit u = a*h + b*y + c
  const rows = hs.map((h, i) => [h, ys[i], 1]);
  const solve = (t) => { // normal equations 3x3
    const M = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], r = [0, 0, 0];
    rows.forEach((R, i) => { for (let a = 0; a < 3; a++) { r[a] += R[a] * t[i]; for (let b = 0; b < 3; b++) M[a][b] += R[a] * R[b]; } });
    const det = m => m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
    const D0 = det(M); return [0, 1, 2].map(k => det(M.map((row, i) => row.map((v, j) => j === k ? r[i] : v))) / D0);
  };
  const U = solve(p.uvs.map(t => t[0] * A.W)), V = solve(p.uvs.map(t => t[1] * A.H));
  const poly = p.uvs.map(t => [t[0] * A.W, t[1] * A.H]);
  // for a 4-vertex quad: its own top-left corner and edge vectors (so rotated pieces get upright art)
  let q = null;
  if (p.n === 4) {
    const pts = hs.map((h, i) => [h, ys[i]]);
    const tl = pts.reduce((a, b) => (b[1] - b[0] > a[1] - a[0] ? b : a));
    const others = pts.filter(t => t !== tl).sort((a, b) => Math.hypot(a[0] - tl[0], a[1] - tl[1]) - Math.hypot(b[0] - tl[0], b[1] - tl[1]));
    let [a, b] = [others[0], others[1]];
    if (Math.abs(b[0] - tl[0]) > Math.abs(a[0] - tl[0])) [a, b] = [b, a];
    const e1 = [a[0] - tl[0], a[1] - tl[1]], e2 = [b[0] - tl[0], b[1] - tl[1]];
    if (e1[0] < 0) { e1[0] *= -1; e1[1] *= -1; }
    if (e2[1] > 0) { e2[0] *= -1; e2[1] *= -1; }
    // re-anchor so the frame spans the quad: origin = corner that is top-left in this frame
    const cs = pts.map(t => { const d = [t[0] - tl[0], t[1] - tl[1]]; const det = e1[0] * e2[1] - e1[1] * e2[0];
      return [(d[0] * e2[1] - d[1] * e2[0]) / det, (e1[0] * d[1] - e1[1] * d[0]) / det]; });
    const s0 = Math.min(...cs.map(c => c[0])), t0 = Math.min(...cs.map(c => c[1]));
    q = { o: [tl[0] + e1[0] * s0 + e2[0] * t0, tl[1] + e1[1] * s0 + e2[1] * t0], e1, e2, w: Math.hypot(...e1), h: Math.hypot(...e2) };
  }
  return { q, U, V, h0: Math.min(...hs), h1: Math.max(...hs), y0: Math.min(...ys), y1: Math.max(...ys), z: zs.reduce((a, b) => a + b) / zs.length, poly: hull(poly), useZ,
    toPx: (h, y) => [U[0] * h + U[1] * y + U[2], V[0] * h + V[1] * y + V[2]], scale: Math.sqrt(Math.abs(U[0] * V[1] - U[1] * V[0])) };
}
function hull(P) { // convex hull, so clipping works whatever the vertex order
  P = P.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = [];
  for (const p of P) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
  for (const p of P.reverse()) { while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}
const path = (ctx, poly, grow = 0) => {
  const cx = poly.reduce((a, p) => a + p[0], 0) / poly.length, cy = poly.reduce((a, p) => a + p[1], 0) / poly.length;
  ctx.beginPath(); poly.forEach(([x, y], i) => { const d = Math.hypot(x - cx, y - cy) || 1; const X = x + (x - cx) / d * grow, Y = y + (y - cy) / d * grow; i ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y); }); ctx.closePath();
};

export async function svgImage(svg) {
  svg = svg.replace('<style>', '<style>' + fontCSS.join(''));
  const img = new Image(); img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg); await img.decode(); return img;
}

// paper look: faint blue notebook lines + grain over the drawing (only where it is opaque)
export function paperizeExport(c, l) { paperize(c, l); }
function paperize(c, linePx, opts = {}) {
  const ctx = c.getContext('2d');
  ctx.save(); ctx.globalCompositeOperation = 'source-atop';
  if (opts.lines !== false) {
    ctx.strokeStyle = 'rgba(70,110,190,.16)'; ctx.lineWidth = Math.max(1, linePx * .07);
    for (let y = linePx * .6; y < c.height; y += linePx) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(c.width, y); ctx.stroke(); }
  }
  const id = ctx.getImageData(0, 0, c.width, c.height), d = id.data;
  for (let i = 0; i < d.length; i += 4) { const n = (Math.random() - .5) * 10; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
  ctx.putImageData(id, 0, 0); ctx.restore();
}

// draw an art svg into a piece (replacing what was there)
export function size(A, key) { const f = frame(key, A); return f.q ? [f.q.w, f.q.h] : [f.h1 - f.h0, f.y1 - f.y0]; }
export async function paint(A, key, svg, opts = {}) {
  const f = frame(key, A);
  const [sw, sh] = size(A, key);
  const ww = Math.ceil(sw * f.scale * 1.15), hh = Math.ceil(sh * f.scale * 1.15);
  const off = document.createElement('canvas'); off.width = ww; off.height = hh;
  const img = await svgImage(svg); off.getContext('2d').drawImage(img, 0, 0, ww, hh);
  paperize(off, 0.05 * f.scale * 1.15, opts);
  clear(A, key, f);
  A.ctx.save();
  if (opts.rect) { // paint the whole bounding box (for a piece whose corner lives in a second mesh)
    const xs = f.poly.map((p) => p[0]), ys = f.poly.map((p) => p[1]);
    A.ctx.beginPath(); A.ctx.rect(Math.min(...xs) - 1, Math.min(...ys) - 1, Math.max(...xs) - Math.min(...xs) + 2, Math.max(...ys) - Math.min(...ys) + 2);
  } else path(A.ctx, f.poly, 1);
  A.ctx.clip();
  // off-canvas pixel -> world (along the quad's own edges; q.o is its top-left corner, e2 points down) -> atlas pixel
  let ex, ey, o;
  if (f.q) { ex = [f.q.e1[0] / ww, f.q.e1[1] / ww]; ey = [f.q.e2[0] / hh, f.q.e2[1] / hh]; o = f.q.o; }
  else { ex = [(f.h1 - f.h0) / ww, 0]; ey = [0, -(f.y1 - f.y0) / hh]; o = [f.h0, f.y1]; }
  const [e, ff] = f.toPx(o[0], o[1]);
  A.ctx.setTransform(f.U[0] * ex[0] + f.U[1] * ex[1], f.V[0] * ex[0] + f.V[1] * ex[1], f.U[0] * ey[0] + f.U[1] * ey[1], f.V[0] * ey[0] + f.V[1] * ey[1], e, ff);
  A.ctx.drawImage(off, 0, 0); A.ctx.restore(); A.ctx.setTransform(1, 0, 0, 1, 0, 0);
  return { f, off };
}
export function clear(A, key, f = frame(key, A)) {
  A.ctx.save(); A.ctx.globalCompositeOperation = 'destination-out'; path(A.ctx, f.poly, 1.5); A.ctx.fill(); A.ctx.restore();
}
// recolor every pixel inside a piece
export function recolor(A, key, fn) {
  const f = frame(key, A);
  const xs = f.poly.map(p => p[0]), ys = f.poly.map(p => p[1]);
  const x0 = Math.max(0, Math.floor(Math.min(...xs)) - 1), y0 = Math.max(0, Math.floor(Math.min(...ys)) - 1);
  const w = Math.min(A.W, Math.ceil(Math.max(...xs)) + 1) - x0, h = Math.min(A.H, Math.ceil(Math.max(...ys)) + 1) - y0;
  if (w <= 0 || h <= 0) return;
  const id = A.ctx.getImageData(x0, y0, w, h), d = id.data;
  // inverse affine to get world (h,y) per pixel
  const det = f.U[0] * f.V[1] - f.U[1] * f.V[0];
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const k = (j * w + i) * 4; if (d[k + 3] === 0) continue;
    const px = x0 + i - f.U[2], py = y0 + j - f.V[2];
    const wh = (f.V[1] * px - f.U[1] * py) / det, wy = (-f.V[0] * px + f.U[0] * py) / det;
    const o = fn(d[k], d[k + 1], d[k + 2], wh, wy); if (o) { d[k] = o[0]; d[k + 1] = o[1]; d[k + 2] = o[2]; }
  }
  A.ctx.putImageData(id, x0, y0);
}
// remove baked shadows/old drawings from a lined paper wall: take the median along each notebook line
export function cleanWall(A, key) {
  const f = frame(key, A);
  const xs = f.poly.map(p => p[0]), ys = f.poly.map(p => p[1]);
  const x0 = Math.round(Math.min(...xs)), y0 = Math.round(Math.min(...ys)), w = Math.round(Math.max(...xs)) - x0, h = Math.round(Math.max(...ys)) - y0;
  const id = A.ctx.getImageData(x0, y0, w, h), d = id.data, o = new Uint8ClampedArray(d);
  const alongX = Math.abs(f.U[0]) > Math.abs(f.V[0]); // world x runs along atlas x?
  const N = alongX ? h : w, L = alongX ? w : h, at = (n, l) => ((alongX ? n * w + l : l * w + n) * 4);
  const med = a => { a.sort((p, q) => p - q); return a[a.length >> 1]; };
  // shadows only darken the paper, so a high percentile in a sliding window recovers the paper
  // while keeping Panda's soft lighting gradient across the wall
  const win = L, K = 1;
  const prof = [];
  for (let n = 0; n < N; n++) {
    const anchors = [];
    for (let k = 0; k <= K; k++) {
      const c = Math.round(k / K * (L - 1)), c0 = Math.max(0, c - win), c1 = Math.min(L - 1, c + win);
      const v = [[], [], []]; for (let l = c0; l <= c1; l += 2) { const q = at(n, l); v[0].push(o[q]); v[1].push(o[q + 1]); v[2].push(o[q + 2]); }
      anchors.push(v.map(a => { a.sort((p, q) => p - q); return a[Math.floor(a.length * .85)]; }));
    }
    prof.push(anchors);
  }
  // red margin lines run across the notebook lines: find them from the per-column redness
  const red = []; for (let l = 0; l < L; l++) { let s = 0, cnt = 0; for (let n = 0; n < N; n += 3) { const k = at(n, l); s += o[k] - (o[k + 1] + o[k + 2]) / 2; cnt++; } red.push(s / cnt); }
  const base = med(red.slice());
  for (let n = 0; n < N; n++) for (let l = 0; l < L; l++) {
    const fk = l / (L - 1) * K, k0 = Math.min(K - 1, Math.floor(fk)), tt = fk - k0, A0 = prof[n][k0], A1 = prof[n][k0 + 1];
    const p = [0, 1, 2].map(c => A0[c] * (1 - tt) + A1[c] * tt);
    const k = at(n, l), r = red[l] - base, g = (Math.random() - .5) * 5;
    if (r > 12) { const t = Math.min(1, (r - 12) / 30); d[k] = p[0] * (1 - t) + 222 * t + g; d[k + 1] = p[1] * (1 - t) + 120 * t + g; d[k + 2] = p[2] * (1 - t) + 110 * t + g; }
    else { d[k] = p[0] + g; d[k + 1] = p[1] + g; d[k + 2] = p[2] + g; }
  }
  A.ctx.putImageData(id, x0, y0);
}
// soft drop-shadow of a drawing onto a wall piece (like Panda's baked Blender shadows)
export function shadow(A, wallKey, item) {
  const f = frame(wallKey, A);
  const gap = Math.max(.05, item.z - f.z);
  const dx = .32 * gap + .04, dy = -.42 * gap - .04, blur = (.06 + .1 * gap) * f.scale;
  const ww = item.off.width, hh = item.off.height;
  const sil = document.createElement('canvas'); sil.width = ww; sil.height = hh;
  const s = sil.getContext('2d'); s.drawImage(item.off, 0, 0); s.globalCompositeOperation = 'source-in'; s.fillStyle = `rgba(40,52,88,${item.op || .32})`; s.fillRect(0, 0, ww, hh);
  const h0 = item.h0 + dx, y1 = item.y1 + dy, kx = (item.h1 - item.h0) / ww, ky = (item.y1 - item.y0) / hh;
  A.ctx.save(); path(A.ctx, f.poly, 0); A.ctx.clip();
  const [e, ff] = f.toPx(h0, y1);
  A.ctx.filter = `blur(${blur}px)`; A.ctx.globalCompositeOperation = 'multiply';
  A.ctx.setTransform(f.U[0] * kx, f.V[0] * kx, -f.U[1] * ky, -f.V[1] * ky, e, ff);
  A.ctx.drawImage(sil, 0, 0); A.ctx.restore(); A.ctx.setTransform(1, 0, 0, 1, 0, 0); A.ctx.filter = 'none';
}
// cut an existing (kept) piece out of an atlas into world space, so it can cast a shadow too
export function extract(A, key) {
  const f = frame(key, A);
  const ww = Math.ceil((f.h1 - f.h0) * f.scale), hh = Math.ceil((f.y1 - f.y0) * f.scale);
  const off = document.createElement('canvas'); off.width = ww; off.height = hh; const o = off.getContext('2d');
  const kx = (f.h1 - f.h0) / ww, ky = (f.y1 - f.y0) / hh;
  const a = f.U[0] * kx, b = f.V[0] * kx, c = -f.U[1] * ky, d = -f.V[1] * ky, [e, ff] = f.toPx(f.h0, f.y1);
  const det = a * d - b * c; // inverse of the off->atlas transform
  o.setTransform(d / det, -b / det, -c / det, a / det, (c * ff - d * e) / det, (b * e - a * ff) / det);
  o.save(); path(o, f.poly, 0); o.clip(); o.drawImage(A.c, 0, 0); o.restore();
  return { off, h0: f.h0, h1: f.h1, y0: f.y0, y1: f.y1, z: f.z };
}
export function save(A) { return A.c.toDataURL('image/png'); }
// draw on a wall without clearing it (multiply, so the notebook lines show through), at a world rectangle
export async function wallDraw(A, wallKey, svg, x0, y0, x1, y1) {
  const f = frame(wallKey, A);
  const ww = Math.ceil((x1 - x0) * f.scale), hh = Math.ceil((y1 - y0) * f.scale);
  const off = document.createElement('canvas'); off.width = ww; off.height = hh;
  off.getContext('2d').drawImage(await svgImage(svg), 0, 0, ww, hh);
  A.ctx.save(); path(A.ctx, f.poly, 0); A.ctx.clip(); A.ctx.globalCompositeOperation = 'multiply';
  const kx = (x1 - x0) / ww, ky = (y1 - y0) / hh, [e, ff] = f.toPx(x0, y1);
  A.ctx.setTransform(f.U[0] * kx, f.V[0] * kx, -f.U[1] * ky, -f.V[1] * ky, e, ff);
  A.ctx.drawImage(off, 0, 0); A.ctx.restore(); A.ctx.setTransform(1, 0, 0, 1, 0, 0);
}

// put a piece back exactly as Panda drew it (after a neighbour's recolor touched it)
export function restore(A, key) {
  const f = frame(key, A);
  A.ctx.save(); path(A.ctx, f.poly, 1); A.ctx.clip(); A.ctx.clearRect(0, 0, A.W, A.H); A.ctx.drawImage(A.img, 0, 0); A.ctx.restore();
}
