import * as A from '../shared/montana-art.js';
import { PLATFORMS } from '../shared/platforms.js';
import { createMusic } from '../shared/music.js';

const url = A.toDataURL;
const $ = s => document.querySelector(s);
const el = (tag, cls, attrs = {}) => { const e = document.createElement(tag); if (cls) e.className = cls; Object.assign(e, attrs); return e; };
const img = (src, cls, style = {}) => { const i = el('img', cls, { src, alt: '', draggable: false }); Object.assign(i.style, style); return i; };

// ---------------- Montana background ----------------
function buildScene() {
  const s = $('#scene');
  s.append(img(url(A.skySVG()), 'layer sky'));

  const sunwrap = el('div', 'sunwrap');
  sunwrap.append(img(url(A.raysSVG()), 'rays'), img(url(A.sunSVG()), 'sun'));
  s.append(sunwrap);

  [[1, '2vh', 22, 95, '-8s'], [4, '36vh', 16, 140, '-60s'], [6, '30vh', 20, 120, '-30s']].forEach(([seed, top, w, dur, delay]) => {
    s.append(img(url(A.cloudSVG(seed)), 'cloud', { top, width: w + 'vw', animationDuration: dur + 's', animationDelay: delay }));
  });

  const ridge = (svgStr, bottom, height, dur, z = 0) => {
    const r = el('div', 'ridge');
    Object.assign(r.style, { bottom, height, animationDuration: dur + 's', zIndex: z });
    r.append(img(url(svgStr)), img(url(svgStr)));
    s.append(r);
  };
  ridge(A.peaksSVG(2000, 600, 3), '18vh', '46vh', 240);
  ridge(A.peaksSVG(2000, 500, 11, A.PAL.midRidge, A.PAL.midShade, true), '12vh', '34vh', 150);
  ridge(A.hillsSVG(2000, 400, 7), '0', '26vh', 90);

  // river with shimmer
  const river = img(url(A.riverSVG()), 'layer', { bottom: '0', height: '11vh', position: 'absolute' });
  s.append(river);
  s.append(img(url(A.shimmerSVG()), 'shimmer', { bottom: '0', height: '11vh' }));

  // animals on the hills
  s.append(img(url(A.bisonSVG()), 'animal', { left: '8vw', bottom: '12vh', width: 'clamp(70px,13vw,150px)' }));
  s.append(img(url(A.elkSVG()), 'animal', { right: '30vw', bottom: '14vh', width: 'clamp(46px,8vw,96px)', animationDelay: '-2s' }));
  s.append(img(url(A.cabinSVG()), 'animal', { right: '4vw', bottom: '11vh', width: 'clamp(80px,14vw,170px)', animation: 'none' }));

  // swaying pines and aspens in front
  const R = A.rng(21);
  const trees = [];
  for (let i = 0; i < 14; i++) {
    const aspen = i % 5 === 2;
    const h = 14 + R() * 14;
    const t = img(url(aspen ? A.aspenSVG(i + 1) : A.pineSVG(i + 1)), 'tree', {
      left: (i / 14 * 104 - 4 + R() * 3) + 'vw', bottom: (R() * 4 - 1) + 'vh', height: h + 'vh',
      animationDuration: (2.6 + R() * 2.2) + 's', animationDelay: (-R() * 4) + 's',
    });
    trees.push(t);
  }
  trees.sort((a, b) => parseFloat(b.style.height) - parseFloat(a.style.height)).forEach(t => s.append(t));

  // flocks of birds crossing the sunset
  const up = url(A.birdSVG(0)), down = url(A.birdSVG(1));
  const birds = [];
  [[18, 38, 0], [28, 52, -20], [12, 30, -38]].forEach(([top, dur, delay], fi) => {
    const f = el('div', 'flock');
    Object.assign(f.style, { top: top + 'vh', left: 0, animationDuration: dur + 's', animationDelay: delay + 's' });
    const n = 3 + fi;
    for (let b = 0; b < n; b++) {
      const bi = img(b % 2 ? down : up, 'bird', { left: (b * 30 + (b % 2) * 6) + 'px', top: (Math.abs(b - n / 2) * 12) + 'px', width: (22 + (b % 3) * 5) + 'px' });
      bi.dataset.f = b % 2;
      f.append(bi); birds.push(bi);
    }
    s.append(f);
  });
  setInterval(() => birds.forEach(b => { b.dataset.f = 1 - b.dataset.f; b.src = b.dataset.f === '1' ? down : up; }), 260);
}

// ---------------- platform stickers you can grab and toss ----------------
const COLORS = { Spotify: '#1db954', 'Apple Music': '#fa2d48', UnitedMasters: '#111', Shazam: '#0088ff', YouTube: '#ff0000', Instagram: '#d6249f', Facebook: '#1877f2', TikTok: '#111' };

function buildStickers() {
  const box = $('#stickers');
  const items = PLATFORMS.map((p, i) => {
    const a = el('a', 'sticker', { href: p.url, target: '_blank', rel: 'noopener' });
    a.setAttribute('aria-label', p.name);
    const ic = el('span', 'ic'); ic.style.background = COLORS[p.name] || '#333'; ic.innerHTML = p.svg;
    const sv = ic.querySelector('svg'); if (sv) { sv.removeAttribute('width'); sv.removeAttribute('height'); sv.style.color = '#fff'; sv.setAttribute('fill', 'currentColor'); }
    a.append(ic, document.createTextNode(p.name));
    box.append(a);
    return { el: a, x: 0, y: 0, vx: 0, vy: 0, r: 0, vr: 0, w: 0, h: 0, drag: null, i };
  });

  const layout = () => {
    const W = innerWidth, H = innerHeight;
    const top = Math.min(H * .42, 330), bottom = H - 110;
    const cols = W < 600 ? 2 : 4;
    const rows = Math.ceil(items.length / cols);
    items.forEach((it, i) => {
      it.w = it.el.offsetWidth; it.h = it.el.offsetHeight;
      const c = i % cols, r = Math.floor(i / cols);
      const cx = (c + .5) / cols * W, cy = top + (r + .5) / rows * (bottom - top);
      it.x = cx - it.w / 2 + (Math.sin(i * 7.3) * W * .03);
      it.y = cy - it.h / 2 + (Math.cos(i * 3.1) * 14);
      it.r = Math.sin(i * 12.9) * 9;
    });
  };
  layout();
  addEventListener('resize', layout);

  // dragging + throwing
  items.forEach(it => {
    it.el.addEventListener('pointerdown', e => {
      it.el.setPointerCapture(e.pointerId);
      it.drag = { px: e.clientX, py: e.clientY, ox: e.clientX - it.x, oy: e.clientY - it.y, moved: 0, t: performance.now() };
      it.vx = it.vy = 0;
      it.el.style.zIndex = 10 + Math.floor(performance.now() / 1000 % 1000);
    });
    it.el.addEventListener('pointermove', e => {
      const d = it.drag; if (!d) return;
      const now = performance.now(), dt = Math.max(8, now - d.t);
      const nx = e.clientX - d.ox, ny = e.clientY - d.oy;
      it.vx = (nx - it.x) / dt * 16; it.vy = (ny - it.y) / dt * 16;
      d.moved += Math.hypot(e.clientX - d.px, e.clientY - d.py);
      d.px = e.clientX; d.py = e.clientY; d.t = now;
      it.x = nx; it.y = ny; it.vr = it.vx * .4;
    });
    const end = () => { if (it.drag) { it.wasDrag = it.drag.moved > 8; it.drag = null; } };
    it.el.addEventListener('pointerup', end);
    it.el.addEventListener('pointercancel', end);
    it.el.addEventListener('click', e => { if (it.wasDrag) { e.preventDefault(); it.wasDrag = false; } });
  });

  const tick = () => {
    const W = innerWidth, H = innerHeight;
    for (const it of items) {
      if (!it.drag) {
        it.x += it.vx; it.y += it.vy; it.r += it.vr;
        it.vx *= .94; it.vy *= .94; it.vr *= .9;
        if (it.x < 0) { it.x = 0; it.vx = Math.abs(it.vx) * .6; }
        if (it.x + it.w > W) { it.x = W - it.w; it.vx = -Math.abs(it.vx) * .6; }
        if (it.y < 0) { it.y = 0; it.vy = Math.abs(it.vy) * .6; }
        if (it.y + it.h > H - 80) { it.y = H - 80 - it.h; it.vy = -Math.abs(it.vy) * .6; }
      }
      it.r = Math.max(-25, Math.min(25, it.r));
      const lift = it.drag ? 1.08 : 1;
      it.el.style.transform = `translate(${it.x}px,${it.y}px) rotate(${it.r}deg) scale(${lift})`;
    }
    requestAnimationFrame(tick);
  };
  tick();
}

// ---------------- music ----------------
function buildPlayer() {
  const p = $('#player'), t = $('#ptitle');
  const music = createMusic({ onChange: s => {
    p.classList.toggle('on', s.playing && !s.muted);
    p.classList.toggle('muted', s.muted);
    t.textContent = s.playing ? s.title : 'Tap anywhere for music';
  } });
  $('#playBtn').addEventListener('click', () => music.toggleMute());
  $('#nextBtn').addEventListener('click', () => music.next());
}

buildScene();
buildStickers();
buildPlayer();
