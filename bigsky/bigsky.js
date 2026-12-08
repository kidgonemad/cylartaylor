// Big Sky: a flat cartoon Montana at sunset that keeps moving.
// Drawn on one canvas from the shared Montana artwork (shared/montana-art.js).
import { PAL, rng, peaksSVG, hillsSVG, pineSVG, aspenSVG, birdSVG, cloudSVG, cabinSVG, elkSVG, toDataURL } from '../shared/montana-art.js';
import { createMusic } from '../shared/music.js';

const cv = document.getElementById('sky');
const ctx = cv.getContext('2d');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

// ---------- artwork: SVG -> images ----------
const img = s => { const i = new Image(); i.src = toDataURL(s); return i; };
const art = {
  far: img(peaksSVG(2400, 600, 3)),
  mid: img(peaksSVG(2400, 460, 11, PAL.midRidge, PAL.midShade, true)),
  hills: img(hillsSVG(2400, 400, 7)),
  frontHills: img(hillsSVG(2400, 300, 19, '#2b5248', '#386556')),
  pines: [1, 2, 3, 4, 5].map(s => img(pineSVG(s))),
  aspens: [2, 6, 9].map(s => img(aspenSVG(s))),
  bird: [img(birdSVG(0)), img(birdSVG(1))],
  clouds: [1, 4, 8].map(s => img(cloudSVG(s))),
  cabin: img(cabinSVG()),
  elk: img(elkSVG()),
};
const ready = Promise.all(Object.values(art).flat().map(i => i.decode().catch(() => {})));

// ---------- layout ----------
let W = 0, H = 0, DPR = 1, L = {};
const R = rng(42);
const trees = [], wheat = [], stars = [], flies = [];
for (let i = 0; i < 26; i++) trees.push({ u: R(), kind: R() < .22 ? 'aspen' : 'pine', v: Math.floor(R() * 5), s: .75 + R() * .5, ph: R() * 6.28, row: R() < .45 ? 0 : 1 });
trees.sort((a, b) => a.row - b.row || a.u - b.u);
for (let i = 0; i < 160; i++) wheat.push({ u: R(), h: .55 + R() * .45, ph: R() * 6.28, d: R() });
for (let i = 0; i < 170; i++) stars.push({ x: R(), y: R() * .6, r: .5 + R() * 1.3, ph: R() * 6.28 });
for (let i = 0; i < 28; i++) flies.push({ x: R(), y: R(), ph: R() * 6.28, sp: .3 + R() * .5 });

function resize() {
  DPR = Math.min(2, window.devicePixelRatio || 1);
  W = innerWidth; H = innerHeight;
  cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR);
  const tall = H > W;
  L.horizon = H * (tall ? .6 : .64);          // top of the lake
  L.shore = H * (tall ? .74 : .78);           // near shore hills
  L.meadow = H * (tall ? .84 : .86);          // foreground meadow line
  L.scale = Math.max(.55, Math.min(1.25, Math.min(W / 1300, H / 800)));
  if (still) frame(performance.now());
}
addEventListener('resize', resize);

// ---------- colour helpers ----------
const hex = h => h[0] === '#' ? [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)) : h.match(/\d+/g).map(Number);
const mix = (a, b, t) => { const A = hex(a), B = hex(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',')})`; };
const SKY = [ // golden hour, dusk, night
  ['#3d4f9e', '#e0748a', '#f7a35c', '#ffd98a'],
  ['#232a6b', '#8c3f7a', '#e2655a', '#f39a5c'],
  ['#070b24', '#121845', '#232860', '#33306a'],
];
const skyAt = (p, k) => p <= 1 ? mix(SKY[0][k], SKY[1][k], p) : mix(SKY[1][k], SKY[2][k], p - 1);
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));

// ---------- state ----------
let phase = +document.getElementById('time').value; // 0 golden .. 1 dusk .. 2 night
let par = { x: 0, y: 0 }, parT = { x: 0, y: 0 };
const flocks = []; let nextFlock = 1.5, hawkT = -99;
const puffs = []; let nextPuff = 0;

function spawnFlock(t) {
  const dir = Math.random() < .5 ? 1 : -1, n = 4 + Math.floor(Math.random() * 6);
  const y = H * (.16 + Math.random() * .24), sp = (60 + Math.random() * 40) * L.scale;
  const birds = [];
  for (let i = 0; i < n; i++) { const k = Math.ceil(i / 2), sd = i % 2 ? 1 : -1;
    birds.push({ dx: -dir * k * 34 * L.scale, dy: sd * k * 16 * L.scale + (Math.random() - .5) * 8, ph: Math.random() * 6.28, rate: 7 + Math.random() * 3, s: (.55 + Math.random() * .25) * L.scale, vx: 0, vy: 0, ox: 0, oy: 0 }); }
  flocks.push({ x: dir > 0 ? -80 : W + 80, y, dir, sp, birds, t0: t, scared: 0 });
}

// ---------- drawing ----------
function drawLayer(im, y, h, shiftX, alpha = 1, flip = false) {
  const w = h * im.width / im.height;
  ctx.globalAlpha = alpha;
  for (let x = -((shiftX % w) + w) % w - w * .1; x < W; x += w) {
    if (flip) { ctx.save(); ctx.translate(0, y + h); ctx.scale(1, -1); ctx.drawImage(im, x, 0, w, h); ctx.restore(); }
    else ctx.drawImage(im, x, y - h, w, h);
  }
  ctx.globalAlpha = 1;
}

function frame(now) {
  const t = now / 1000;
  const night = clamp(phase - 1), dusk = clamp(phase) * (1 - night), day = 1 - clamp(phase);
  par.x += (parT.x - par.x) * .05; par.y += (parT.y - par.y) * .05;
  const wind = Math.sin(t * .55) * .55 + Math.sin(t * 1.63) * .2 + Math.max(0, Math.sin(t * .13)) ** 8 * .9;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);

  // sky
  const g = ctx.createLinearGradient(0, 0, 0, L.horizon);
  [0, .45, .82, 1].forEach((o, k) => g.addColorStop(o, skyAt(phase, k)));
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, L.horizon + 2);

  // stars + aurora at night
  if (night > 0) {
    for (const s of stars) { ctx.globalAlpha = night * (.5 + .5 * Math.sin(t * 2 + s.ph)); ctx.fillStyle = '#fff6dc';
      ctx.beginPath(); ctx.arc(s.x * W, s.y * L.horizon, s.r, 0, 7); ctx.fill(); }
    ctx.globalCompositeOperation = 'lighter';
    [['#3fe0a8', .18, 0], ['#5fb8ff', .28, 2], ['#b46cff', .1, 4]].forEach(([c, y0, o]) => {
      const ag = ctx.createLinearGradient(0, H * y0, 0, H * (y0 + .22));
      ag.addColorStop(0, 'rgba(0,0,0,0)'); ag.addColorStop(.6, c); ag.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = ag; ctx.globalAlpha = night * .32;
      ctx.beginPath(); ctx.moveTo(0, H * (y0 + .25));
      for (let x = 0; x <= W; x += 20) ctx.lineTo(x, H * y0 + Math.sin(x / 140 + t * .4 + o) * 26 + Math.sin(x / 57 + t * .9) * 9);
      ctx.lineTo(W, H * (y0 + .25)); ctx.fill(); });
    ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1;
    // moon
    ctx.globalAlpha = night; ctx.fillStyle = '#fff4d6'; ctx.beginPath(); ctx.arc(W * .2, H * .17, 26 * L.scale, 0, 7); ctx.fill();
    ctx.fillStyle = skyAt(phase, 0); ctx.beginPath(); ctx.arc(W * .2 + 11 * L.scale, H * .17 - 6 * L.scale, 23 * L.scale, 0, 7); ctx.fill();
    ctx.globalAlpha = 1;
  }

  // sun: sinks behind the ridge as it gets late
  const sx = W * .62 + par.x * 6, sy = L.horizon - H * (.2 - clamp(phase) * .2) - 10, sr = 62 * L.scale;
  const sunA = 1 - clamp((phase - .85) / .3);
  if (sunA > 0) {
    const breathe = 1 + Math.sin(t * 1.2) * .06;
    const gl = ctx.createRadialGradient(sx, sy, 0, sx, sy, sr * 5 * breathe);
    gl.addColorStop(0, 'rgba(255,246,200,.85)'); gl.addColorStop(.2, 'rgba(255,217,138,.45)'); gl.addColorStop(1, 'rgba(255,154,106,0)');
    ctx.globalAlpha = sunA; ctx.fillStyle = gl; ctx.fillRect(sx - sr * 6, sy - sr * 6, sr * 12, sr * 12);
    // beams
    ctx.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 12; i++) {
      const a = i / 12 * Math.PI * 2 + t * .05, len = sr * (4 + 1.6 * Math.sin(t * .8 + i * 1.7)), wd = .07 + .03 * Math.sin(t + i);
      const bg = ctx.createRadialGradient(sx, sy, sr, sx, sy, len);
      bg.addColorStop(0, 'rgba(255,236,170,.22)'); bg.addColorStop(1, 'rgba(255,200,140,0)');
      ctx.fillStyle = bg; ctx.beginPath(); ctx.moveTo(sx, sy);
      ctx.arc(sx, sy, len, a - wd, a + wd); ctx.closePath(); ctx.fill(); }
    ctx.globalCompositeOperation = 'source-over';
    ctx.fillStyle = PAL.sunCore; ctx.beginPath(); ctx.arc(sx, sy, sr * breathe ** .3, 0, 7); ctx.fill();
    ctx.fillStyle = PAL.sun; ctx.beginPath(); ctx.arc(sx, sy, sr * .82, 0, 7); ctx.fill();
    ctx.globalAlpha = 1;
  }

  // clouds drift
  art.clouds.forEach((c, i) => {
    const w = (260 + i * 60) * L.scale, h = w * c.height / c.width, span = W + w * 2;
    const x = ((t * (8 + i * 4) + i * span / 3) % span) - w + par.x * (4 + i);
    ctx.globalAlpha = (.9 - night * .7) * (i === 1 ? .8 : 1);
    ctx.drawImage(c, x, H * (.1 + i * .09), w, h); });
  ctx.globalAlpha = 1;

  // birds
  if (!still && t > nextFlock) { spawnFlock(t); nextFlock = t + 9 + Math.random() * 10; }
  if (!still && t - hawkT > 40 && Math.random() < .002) hawkT = t;
  for (let f = flocks.length - 1; f >= 0; f--) {
    const fl = flocks[f]; fl.x += fl.dir * fl.sp / 60 * (1 + fl.scared * 1.5);
    let alive = false;
    for (const b of fl.birds) {
      if (fl.scared) { b.ox += b.vx / 60; b.oy += b.vy / 60; b.vy -= 2; }
      const bx = fl.x + b.dx + b.ox, by = fl.y + b.dy + Math.sin(t * 1.1 + b.ph) * 5 + b.oy;
      if (bx > -120 && bx < W + 120 && by > -80) alive = true;
      const flap = Math.sin(t * b.rate * (fl.scared ? 1.6 : 1) + b.ph) > 0 ? 0 : 1;
      const im = art.bird[flap], w = 64 * b.s, h = 34 * b.s;
      ctx.globalAlpha = 1 - night * .4;
      ctx.save(); ctx.translate(bx, by); if (fl.dir < 0) ctx.scale(-1, 1); ctx.drawImage(im, -w / 2, -h / 2, w, h); ctx.restore(); b.x = bx; b.y = by;
    }
    if (!alive && t - fl.t0 > 3) flocks.splice(f, 1);
  }
  if (t - hawkT < 30) { // a hawk circles high up for a while
    const k = (t - hawkT) / 30, a = t * .35, hx = W * .3 + Math.cos(a) * 90 * L.scale, hy = H * .2 + Math.sin(a) * 30 * L.scale;
    ctx.globalAlpha = Math.min(1, k * 5, (1 - k) * 5) * (1 - night * .4);
    const hs = 1.05 * L.scale; ctx.drawImage(art.bird[Math.sin(t * 3) > .7 ? 1 : 0], hx - 32 * hs, hy - 17 * hs, 64 * hs, 34 * hs); ctx.globalAlpha = 1; }
  ctx.globalAlpha = 1;

  // mountains
  const farH = H * .3, midH = H * .2;
  drawLayer(art.far, L.horizon + 2, farH, -par.x * 8 + W * .05);
  drawLayer(art.mid, L.horizon + 2, midH, -par.x * 16 + W * .3);
  // warm rim light from the sun on the ridges
  ctx.globalCompositeOperation = 'soft-light'; ctx.globalAlpha = sunA * .6;
  const rim = ctx.createRadialGradient(sx, sy, 0, sx, sy, W * .6); rim.addColorStop(0, '#ffcf8a'); rim.addColorStop(1, 'rgba(255,207,138,0)');
  ctx.fillStyle = rim; ctx.fillRect(0, L.horizon - farH, W, farH);
  ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1;

  // lake
  const lg = ctx.createLinearGradient(0, L.horizon, 0, L.shore);
  lg.addColorStop(0, mix(mix(PAL.waterLight, SKY[1][2], .45), SKY[2][2], night));
  lg.addColorStop(1, mix(PAL.waterDark, SKY[2][0], night * .8));
  ctx.fillStyle = lg; ctx.fillRect(0, L.horizon, W, L.shore - L.horizon + 40);
  drawLayer(art.mid, L.horizon, midH * .55, -par.x * 16 + W * .3, .22, true);
  // sun / moon reflection and ripples
  const rx = night > .5 ? W * .2 : sx, rc = night > .5 ? '255,244,214' : '255,231,160', ra = night > .5 ? night * .6 : sunA * .9;
  for (let y = L.horizon + 4, i = 0; y < L.shore; y += 7 * L.scale, i++) {
    const k = (y - L.horizon) / (L.shore - L.horizon), w = (20 + k * 90) * L.scale * (.7 + .3 * Math.sin(t * 2 + i));
    ctx.fillStyle = `rgba(${rc},${ra * (1 - k * .6)})`; ctx.fillRect(rx - w / 2 + Math.sin(t * 1.5 + i * .9) * 6, y, w, 2.5 * L.scale);
  }
  ctx.fillStyle = `rgba(255,255,255,${.18 * (1 - night * .6)})`;
  for (let i = 0; i < 26; i++) { const yy = L.horizon + ((i * 37) % 100) / 100 * (L.shore - L.horizon), xx = ((i * 211 + t * (12 + i % 5 * 4)) % (W + 80)) - 40;
    ctx.fillRect(xx, yy, (18 + i % 4 * 8) * L.scale, 1.5); }

  // near shore hills with trees and the cabin
  ctx.fillStyle = PAL.hill; ctx.fillRect(0, L.shore + 14, W, H);
  drawLayer(art.hills, L.shore + 18, H * .14, -par.x * 26);
  const cw = 150 * L.scale, chh = cw * art.cabin.height / art.cabin.width, cx = W * .18 - par.x * 26, cy = L.shore - chh + 22 * L.scale;
  // chimney smoke
  if (!still && t > nextPuff) { puffs.push({ t0: t, x: cx + cw * .71, y: cy + chh * .17 }); nextPuff = t + .7; }
  for (let i = puffs.length - 1; i >= 0; i--) { const p = puffs[i], a = t - p.t0; if (a > 7) { puffs.splice(i, 1); continue; }
    ctx.globalAlpha = .35 * (1 - a / 7); ctx.fillStyle = night > .5 ? '#b9b6d6' : '#f6e3dc';
    ctx.beginPath(); ctx.arc(p.x + a * 9 * L.scale + wind * a * 6, p.y - a * 16 * L.scale, (5 + a * 4) * L.scale, 0, 7); ctx.fill(); }
  ctx.globalAlpha = 1;
  ctx.drawImage(art.cabin, cx, cy, cw, chh);

  for (const tr of trees) {
    const im = tr.kind === 'aspen' ? art.aspens[tr.v % 3] : art.pines[tr.v];
    const base = tr.row === 0 ? L.shore + 6 : L.meadow + 8, sc = (tr.row === 0 ? .6 : 1) * tr.s * L.scale;
    const w = im.width * sc * .8, h = im.height * sc * .8, x = tr.u * (W + 100) - 50 - par.x * (tr.row ? 40 : 28);
    if (tr.row === 1 && Math.abs(x - W * .5) < W * .16) continue; // keep the middle open to the lake
    if (tr.row === 0 && Math.abs(x - W * .18) < cw * .7) continue; // room for the cabin
    const sway = (wind * .05 + Math.sin(t * 1.4 + tr.ph) * .018) * (tr.kind === 'aspen' ? 1.4 : 1);
    ctx.save(); ctx.translate(x, base); ctx.transform(1, 0, still ? 0 : -sway, 1, 0, 0); ctx.drawImage(im, -w / 2, -h, w, h); ctx.restore();
  }
  // elk on the right shore
  const ew = 110 * L.scale; ctx.drawImage(art.elk, W * .8 - par.x * 30, L.shore - ew * 1.02 + 16 * L.scale, ew, ew * art.elk.height / art.elk.width);

  // foreground meadow + wheat
  drawLayer(art.frontHills, H + 4, H - L.meadow + 40, -par.x * 44);
  const mg = ctx.createLinearGradient(0, L.meadow, 0, H); mg.addColorStop(0, PAL.grassDark); mg.addColorStop(1, '#4d6b33');
  ctx.fillStyle = mg; ctx.fillRect(0, L.meadow + (H - L.meadow) * .45, W, H);
  ctx.lineCap = 'round';
  for (const s of wheat) {
    const x = s.u * (W + 60) - 30 - par.x * 50, hgt = (H - L.meadow) * (.35 + s.h * .5), by = H + 6;
    const bend = (still ? 0 : wind * 26 + Math.sin(t * 2.2 + s.ph) * 6) * s.h * L.scale;
    const tx = x + bend, ty = by - hgt;
    ctx.strokeStyle = s.d < .5 ? PAL.wheat : PAL.wheatDark; ctx.lineWidth = 3 * L.scale;
    ctx.beginPath(); ctx.moveTo(x, by); ctx.quadraticCurveTo(x, by - hgt * .5, tx, ty); ctx.stroke();
    ctx.fillStyle = ctx.strokeStyle; ctx.beginPath(); ctx.ellipse(tx, ty, 3.5 * L.scale, 8.5 * L.scale, bend / 80, 0, 7); ctx.fill();
  }

  // evening light: everything below the sky cools and darkens
  const shade = dusk * .22 + night * .55;
  if (shade > 0) { ctx.globalCompositeOperation = 'multiply'; const sg = ctx.createLinearGradient(0, L.horizon - H * .32, 0, L.horizon - H * .18);
    sg.addColorStop(0, '#ffffff'); sg.addColorStop(1, mix('#ffffff', '#3a3f8c', Math.min(1, shade * 1.3))); ctx.fillStyle = sg;
    ctx.fillRect(0, L.horizon - H * .32, W, H); ctx.globalCompositeOperation = 'source-over'; }
  // cabin windows glow after the sun goes
  const glow = clamp((phase - .7) / .5);
  if (glow > 0) { ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = glow;
    for (const wx of [.29, .75]) { const gx = cx + cw * wx, gy = cy + chh * .66, gg = ctx.createRadialGradient(gx, gy, 0, gx, gy, 40 * L.scale);
      gg.addColorStop(0, 'rgba(255,200,110,.9)'); gg.addColorStop(1, 'rgba(255,160,80,0)'); ctx.fillStyle = gg; ctx.fillRect(gx - 40 * L.scale, gy - 40 * L.scale, 80 * L.scale, 80 * L.scale); }
    ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1; }
  // fireflies from dusk on
  const ff = clamp((phase - .6) / .6);
  if (ff > 0) { ctx.globalCompositeOperation = 'lighter';
    for (const f of flies) { const x = (f.x * W + Math.sin(t * f.sp + f.ph) * 40) % W, y = L.shore + (H - L.shore) * f.y + Math.cos(t * f.sp * 1.3 + f.ph) * 14;
      ctx.globalAlpha = ff * (.4 + .6 * Math.max(0, Math.sin(t * 2.4 + f.ph))); ctx.fillStyle = '#fff3a0';
      ctx.beginPath(); ctx.arc(x, y, 2.4 * L.scale, 0, 7); ctx.fill(); }
    ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1; }

  if (!still) requestAnimationFrame(frame);
}

// ---------- input ----------
const timeEl = document.getElementById('time'), label = document.getElementById('timeLabel');
const nameOf = p => p < .6 ? 'Golden hour' : p < 1.4 ? 'Dusk' : 'Night';
timeEl.addEventListener('input', () => { phase = +timeEl.value; label.textContent = nameOf(phase);
  document.querySelector('meta[name=theme-color]').content = skyAt(phase, 0); if (still) frame(performance.now()); });
label.textContent = nameOf(phase);

addEventListener('pointermove', e => { if (e.pointerType === 'mouse') { parT.x = e.clientX / W - .5; parT.y = e.clientY / H - .5; } });
addEventListener('deviceorientation', e => { if (e.gamma != null) parT.x = clamp(e.gamma / 40, -.5, .5); });

cv.addEventListener('pointerdown', e => { // tap near a flock and it scatters
  for (const fl of flocks) {
    if (fl.scared) continue;
    if (fl.birds.some(b => b.x != null && Math.hypot(b.x - e.clientX, b.y - e.clientY) < 70 * L.scale)) {
      fl.scared = 1; for (const b of fl.birds) { b.vx = (Math.random() - .5) * 260; b.vy = -60 - Math.random() * 120; } }
  }
});

// music: Cylar's songs on a loop, only after a tap
const btn = document.getElementById('music');
const music = createMusic({ onChange: s => { btn.textContent = s.playing && !s.muted ? s.title : 'Play music'; btn.setAttribute('aria-pressed', String(s.playing && !s.muted)); } });
btn.addEventListener('click', () => { if (!music.state().playing) music.start(); else music.toggleMute(); });

resize();
ready.then(() => requestAnimationFrame(frame));
