// Montana Ride: scroll or drag through flat paper-cut Montana scenes on sticks.
// The scroll-along-a-path, looping world and paper-on-a-stick idea come from
// Mr. Panda's Psychologically Safe Portfolio by Andrew Woan (MIT licence).
import * as THREE from '../shared/vendor/three.module.min.js';
import * as A from '../shared/montana-art.js';
import { PLATFORMS } from '../shared/platforms.js';
import { createMusic } from '../shared/music.js';

const $ = s => document.querySelector(s);
const L = 80;                       // length of one loop of the world (4 scenes x 20)
const COPIES = [-L, 0, L];          // the world is drawn three times so the loop is seamless

// ---------------- renderer ----------------
const canvas = $('#c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 400);
const TAN = Math.tan(THREE.MathUtils.degToRad(35 / 2));
let dist = 14, halfH = 4;
function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  dist = Math.max(14, 7 / (TAN * camera.aspect));   // keep about 14 units of world visible across, even on a tall phone
  halfH = dist * TAN;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

// ---------------- notebook paper ----------------
// lined notebook paper: pale blue lines, used on the wall and on every coloured sheet
const LINE_GAP = 22;
function linedCanvas(size = 256, base = '#ffffff', line = 'rgba(110,150,215,.55)') {
  const c = document.createElement('canvas'); c.width = c.height = size;
  const g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, size, size);
  g.fillStyle = line;
  for (let y = LINE_GAP / 2; y < size; y += LINE_GAP) g.fillRect(0, y, size, 1.6);
  return c;
}
const LINED = linedCanvas();
function linedTexture(repeatX, repeatY) {
  const t = new THREE.CanvasTexture(LINED);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeatX, repeatY);
  t.anisotropy = 4;
  return t;
}

// ---------------- paper cut-out textures ----------------
let loaded = 0, total = 0;
const onProgress = () => { $('#fill').style.width = (loaded / total * 100).toFixed(0) + '%'; };
// draws a doodle onto a canvas, adds a thin white paper edge, lets the notebook lines show through,
// and makes a soft blurred shadow version of the same shape
function paper(svgStr, { border = 6, scale = 1, ink = 5, wobble = 4, doodle = true, lines = true, shadow = true } = {}) {
  total++;
  return new Promise(res => {
    const im = new Image();
    im.onload = () => {
      const w = Math.ceil(im.width * scale), h = Math.ceil(im.height * scale);
      const pad = border + 4;
      const c = document.createElement('canvas');
      c.width = w + pad * 2; c.height = h + pad * 2;
      const g = c.getContext('2d');
      if (border) {
        for (let a = 0; a < 16; a++) {
          const t = a / 16 * Math.PI * 2;
          g.drawImage(im, pad + Math.cos(t) * border, pad + Math.sin(t) * border, w, h);
        }
        g.globalCompositeOperation = 'source-in';
        g.fillStyle = '#fffdf8'; g.fillRect(0, 0, c.width, c.height);
        g.globalCompositeOperation = 'source-over';
      }
      g.drawImage(im, pad, pad, w, h);
      if (lines) {
        // notebook lines printed over the coloured paper
        g.globalCompositeOperation = 'source-atop';
        g.fillStyle = 'rgba(90,130,200,.16)';
        for (let y = LINE_GAP / 2; y < c.height; y += LINE_GAP) g.fillRect(0, y, c.width, 1.6);
        g.globalCompositeOperation = 'source-over';
      }
      const tex = new THREE.CanvasTexture(c);
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = 4;
      tex.userData = { w: c.width, h: c.height, art: w };
      if (shadow) {
        // blurred dark copy of the shape (shadowBlur works in every browser, unlike canvas filters)
        const blur = Math.max(8, Math.min(28, w * .04));
        const sc = document.createElement('canvas');
        sc.width = c.width + blur * 4; sc.height = c.height + blur * 4;
        const sg = sc.getContext('2d');
        sg.shadowColor = 'rgba(40,30,60,1)'; sg.shadowBlur = blur;
        sg.shadowOffsetX = 10000;
        sg.drawImage(c, blur * 2 - 10000, blur * 2);
        const st = new THREE.CanvasTexture(sc);
        st.userData = { w: sc.width, h: sc.height };
        tex.userData.shadow = st;
      }
      loaded++; onProgress();
      res(tex);
    };
    im.src = A.toDataURL(doodle ? A.doodle(svgStr, ink, wobble) : svgStr);
  });
}

// a flat paper cut-out; `width` is the drawing's width in world units
const PLANE = new THREE.PlaneGeometry(1, 1);
function cutout(tex, width, { shadow = true, opacity = 1 } = {}) {
  const k = width / tex.userData.art;
  const w = tex.userData.w * k, h = tex.userData.h * k;
  const g = new THREE.Group();
  const m = new THREE.Mesh(PLANE, new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity, alphaTest: .02, depthWrite: false }));
  m.scale.set(w, h, 1);
  m.position.y = h / 2;
  g.add(m);
  if (shadow && tex.userData.shadow) {
    const st = tex.userData.shadow;
    const s = new THREE.Mesh(PLANE, new THREE.MeshBasicMaterial({ map: st, transparent: true, opacity: .3, depthWrite: false }));
    s.scale.set(st.userData.w * k, st.userData.h * k, 1);
    s.position.set(w * .06 + .08, h / 2 - h * .04 - .05, -.05);
    g.add(s);
  }
  g.userData = { w, h, mesh: m };
  return g;
}

// the wooden stick each cut-out is held up by
const STICK_MAT = new THREE.MeshBasicMaterial({ color: 0xc89a66 });
function onStick(obj, len = 6) {
  const g = new THREE.Group();
  const s = new THREE.Mesh(PLANE, STICK_MAT);
  s.scale.set(.09, len, 1);
  s.position.set(0, -len / 2 + .05, -.03);
  g.add(s, obj);
  return g;
}

// a block of coloured notebook paper (used under each layer and for the road)
const block = (color, w, h) => {
  const m = new THREE.Mesh(PLANE, new THREE.MeshBasicMaterial({ color, map: linedTexture(w / 6, h / 1.8) }));
  m.scale.set(w, h, 1);
  return m;
};

// ---------------- the notebook wall behind everything ----------------
// it picks up a soft wash of colour as the day goes from morning to sunset and dusk
const WALL_TINTS = ['#fff6e6', '#f6f9ff', '#ffe9da', '#ece4ff'];
const wallMats = [];
const lerpHex = (a, b, t) => new THREE.Color(a).lerp(new THREE.Color(b), t);
function paintSky(p) {
  const f = ((p % 1) + 1) % 1 * WALL_TINTS.length, i = Math.floor(f), t = f - i;
  const col = lerpHex(WALL_TINTS[i], WALL_TINTS[(i + 1) % WALL_TINTS.length], t);
  for (const m of wallMats) m.color.copy(col);
}

// ---------------- build the world ----------------
const swayers = [], flappers = [], shimmers = [], drifters = [];
let sunGroup, rays, sunMesh, van, wheels = [];

async function build() {
  const T = {};
  const jobs = {
    sun: paper(A.sunFaceSVG(), { border: 8, ink: 6 }), rays: paper(A.raysSVG(), { border: 0, doodle: false, lines: false, shadow: false }),
    farPeaks: paper(A.peaksSVG(2000, 600, 3), { border: 6, ink: 13, wobble: 7 }),
    midPeaks: paper(A.peaksSVG(2000, 500, 11, A.PAL.midRidge, A.PAL.midShade, true), { border: 6, ink: 13, wobble: 7 }),
    hills: paper(A.hillsSVG(2000, 400, 7), { border: 6, ink: 11, wobble: 7 }),
    hills2: paper(A.hillsSVG(2000, 300, 19, '#4f7a52', '#5f8a5f'), { border: 6, ink: 11, wobble: 7 }),
    pine1: paper(A.pineSVG(1)), pine2: paper(A.pineSVG(5)), pine3: paper(A.pineSVG(9)),
    aspen1: paper(A.aspenSVG(2)), aspen2: paper(A.aspenSVG(6)),
    bison: paper(A.bisonSVG()), elk: paper(A.elkSVG()), barn: paper(A.barnSVG()), cabin: paper(A.cabinSVG()),
    cloud1: paper(A.cloudSVG(1, true)), cloud2: paper(A.cloudSVG(4, true)),
    wheat: paper(A.wheatSVG(), { border: 5, doodle: false }), river: paper(A.riverSVG(1200, 160, true), { border: 6, ink: 6 }), shimmer: paper(A.shimmerSVG(1200, 160, 9, 200), { border: 0, doodle: false, lines: false, shadow: false }),
    bird0: paper(A.birdSVG(0), { border: 3, ink: 2, wobble: 1, shadow: false }), bird1: paper(A.birdSVG(1), { border: 3, ink: 2, wobble: 1, shadow: false }),
    van: paper(A.vanSVG(false), { border: 7, ink: 4, wobble: 3 }), train: paper(A.trainSVG(5), { border: 6, ink: 6, wobble: 3 }), wheel: paper(A.vanWheel(), { border: 3, ink: 3, wobble: 1, shadow: false }),
  };
  await Promise.all(Object.entries(jobs).map(async ([k, p]) => { T[k] = await p; }));

  // sun + slowly turning glow, kept with the camera
  sunGroup = new THREE.Group();
  rays = cutout(T.rays, 30, { shadow: false, opacity: .6 }); rays.children[0].position.y = 0;
  sunMesh = cutout(T.sun, 9); sunMesh.children.forEach(ch => ch.position.y -= sunMesh.userData.h / 2);
  sunGroup.add(rays, sunMesh);
  sunGroup.renderOrder = -9;
  scene.add(sunGroup);

  const R = A.rng(42);
  for (const off of COPIES) {
    const W = new THREE.Group(); W.position.x = off; scene.add(W);

    // notebook wall with red margin lines
    const wallMat = new THREE.MeshBasicMaterial({ color: '#fff6e6', map: linedTexture(L / 9, 70 / 9) });
    wallMats.push(wallMat);
    const wall = new THREE.Mesh(PLANE, wallMat); wall.scale.set(L + .3, 70, 1); wall.position.set(L / 2, 22, -95); W.add(wall);
    for (let mx = 6; mx < L; mx += 26) { const ml = new THREE.Mesh(PLANE, new THREE.MeshBasicMaterial({ color: '#e98a8a' })); ml.scale.set(.18, 70, 1); ml.position.set(mx, 22, -94.9); W.add(ml); }

    // long ridge strips at three depths, each with a solid fill underneath
    const strip = (tex, z, height, baseY, fill, tiles) => {
      const tw = L / tiles;
      for (let i = 0; i < tiles; i++) {
        const c = cutout(tex, tw * 1.002, { shadow: false });
        c.position.set(i * tw + tw / 2, baseY, z);
        c.userData.mesh.scale.y = height; c.userData.mesh.position.y = height / 2;
        W.add(c);
      }
      const f = block(fill, L + .2, 60); f.position.set(L / 2, baseY - 30 + .05, z - .01); W.add(f);
    };
    strip(T.farPeaks, -70, 17, -4, A.PAL.farPeak, 2);
    strip(T.midPeaks, -40, 9.5, -3, A.PAL.midRidge, 3);
    strip(T.hills, -18, 4.5, -1.2, A.PAL.hill, 4);
    strip(T.hills2, -7, 2.2, -.9, '#4f7a52', 6);
    // dirt road the van drives on, and grass in front of it
    const road = block('#d6ad78', L + .2, .7); road.position.set(L / 2, -.42, -1.5); W.add(road);
    const edge = block('#b98d5a', L + .2, .08); edge.position.set(L / 2, -.07, -1.49); W.add(edge);
    strip(T.hills2, .6, .9, -1.35, '#3f6b45', 10);

    // railway between the far hills and the meadow, with a freight train rolling along it
    const rail = block('#6b5446', L + .2, .14); rail.position.set(L / 2, 1.42, -15.2); W.add(rail);
    const bank = block('#5d7f4e', L + .2, 2.4); bank.position.set(L / 2, .2, -15.3); W.add(bank);
    const train = cutout(T.train, 13); train.position.set(10, 1.4, -15); W.add(train);
    drifters.push({ o: train, speed: 2.2, base: 10 });

    // clouds drifting high up
    for (let i = 0; i < 6; i++) {
      const c = cutout(i % 2 ? T.cloud1 : T.cloud2, 5 + R() * 4, { shadow: false, opacity: .85 });
      c.position.set(i / 6 * L + R() * 6, 11 + R() * 8, -50);
      W.add(c); drifters.push({ o: c, speed: .25 + R() * .3, base: c.position.x });
    }

    // helpers to place props on sticks
    const put = (tex, x, z, width, { sway = 0, y = 0 } = {}) => {
      const c = cutout(tex, width);
      const s = onStick(c, 4);
      s.position.set(x, y, z);
      W.add(s);
      if (sway) swayers.push({ o: c, amp: sway, sp: .8 + R() * .9, ph: R() * 6 });
      return s;
    };
    const forest = (x0, x1, z0, z1, n) => {
      for (let i = 0; i < n; i++) {
        const t = [T.pine1, T.pine2, T.pine3][i % 3];
        put(t, x0 + (x1 - x0) * (i + R() * .6) / n, z0 + R() * (z1 - z0), .9 + R() * .9, { sway: .045 });
      }
    };

    // Scene 1 (0-20): Glacier lake with a cabin
    const lake = cutout(T.river, 16, { shadow: false }); lake.position.set(9, -.6, -9.5); W.add(lake);
    const sh1 = cutout(T.shimmer, 16, { shadow: false }); sh1.position.set(9, -.6, -9.45); W.add(sh1); shimmers.push(sh1);
    forest(.5, 6, -12, -8, 7);
    put(T.cabin, 15.5, -8, 2.6);
    forest(16.5, 20, -12, -9, 4);

    // Scene 2 (20-40): wheat plains, bison and a red barn
    for (let i = 0; i < 3; i++) { const w = cutout(T.wheat, 7, { shadow: false }); w.position.set(23 + i * 6.5, -.4, -5.5 - i * .3); W.add(w); swayers.push({ o: w, amp: .012, sp: 1.6, ph: i }); }
    put(T.bison, 24.5, -8.5, 2.2, { sway: .02 });
    put(T.bison, 28.5, -9.5, 1.8, { sway: .02 });
    put(T.barn, 35, -11, 3.6);
    put(T.aspen1, 31.5, -7.5, 1.3, { sway: .05 });
    put(T.aspen2, 38.5, -8, 1.5, { sway: .05 });

    // Scene 3 (40-60): river valley with an elk
    const river = cutout(T.river, 20, { shadow: false }); river.position.set(50, -.7, -6); W.add(river);
    const sh2 = cutout(T.shimmer, 20, { shadow: false }); sh2.position.set(50, -.7, -5.95); W.add(sh2); shimmers.push(sh2);
    forest(40.5, 46, -11, -8, 6);
    put(T.elk, 48, -9, 1.6, { sway: .02 });
    forest(53, 59.5, -12, -8, 7);

    // Scene 4 (60-80): big sky sunset meadow with aspens
    put(T.aspen1, 62, -8, 1.4, { sway: .05 });
    put(T.aspen2, 65.5, -9.5, 1.7, { sway: .05 });
    put(T.cabin, 71, -12, 2.4);
    put(T.aspen1, 76, -8.5, 1.5, { sway: .05 });
    forest(77, 80, -11, -8, 3);

    // flocks of birds gliding over every scene
    for (let f = 0; f < 4; f++) {
      const flock = new THREE.Group();
      const n = 3 + (f % 3);
      for (let b = 0; b < n; b++) {
        const bird = cutout(T.bird0, .9 + R() * .3, { shadow: false });
        bird.position.set(b * 1.2, -Math.abs(b - n / 2) * .5, 0);
        flock.add(bird); flappers.push({ m: bird.userData.mesh, ph: R() });
      }
      flock.position.set(f / 4 * L + 5, 7 + R() * 5, -24);
      W.add(flock); drifters.push({ o: flock, speed: 1.4 + R() * .6, base: flock.position.x, bob: true });
    }
  }
  T.birdTex = [T.bird0, T.bird1];
  flappers.tex = T.birdTex;

  // the van with the guitar, on its own stick, rolling with the camera
  van = new THREE.Group();
  const body = cutout(T.van, 3.8);
  van.add(onStick(body, 6));
  const k = 3.8 / 360;
  [88, 282].forEach(cx => {
    const wg = new THREE.Group();
    const w = cutout(T.wheel, 64 * k * 1.02, { shadow: false });
    w.userData.mesh.position.y = 0;
    w.userData.mesh.material.depthTest = false;
    wg.add(w);
    wg.position.set((cx - 180) * k, (230 - 192) * k + body.userData.h * 0 + 8 * k, .01);
    van.add(wg); wheels.push(w);
  });
  // wheel centre in the drawing is 38 units above the bottom edge (+ paper border)
  wheels.forEach(w => { w.parent.position.y = (230 - 192 + 8) * k; });
  scene.add(van);
}

// ---------------- input: wheel, drag, touch ----------------
let target = 0, progress = 0, velocity = 0;
const mouse = { x: 0, y: 0 };
const STEP = 0.0009;
addEventListener('wheel', e => { e.preventDefault(); target += Math.sign(e.deltaY) * Math.min(Math.abs(e.deltaY), 120) * STEP * .35; }, { passive: false });
let drag = null;
addEventListener('pointerdown', e => { if (e.target.closest('a,button')) return; drag = { y: e.clientY, x: e.clientX }; });
addEventListener('pointermove', e => {
  mouse.x = e.clientX / innerWidth * 2 - 1; mouse.y = e.clientY / innerHeight * 2 - 1;
  if (!drag) return;
  const dy = e.clientY - drag.y, dx = e.clientX - drag.x;
  target += (-dy - dx * .6) * STEP * .9;
  drag.y = e.clientY; drag.x = e.clientX;
});
addEventListener('pointerup', () => { drag = null; });
addEventListener('pointercancel', () => { drag = null; });
addEventListener('keydown', e => { if (e.key === 'ArrowDown' || e.key === 'ArrowRight') target += .02; if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') target -= .02; });

// ---------------- animation ----------------
const clock = new THREE.Clock();
let flapT = 0, flapFrame = 0;
function frame() {
  const dt = Math.min(clock.getDelta(), .05), t = clock.elapsedTime;
  const prev = progress;
  progress += (target - progress) * .08;
  velocity = progress - prev;
  // keep numbers small: wrap both together, the world repeats every loop
  if (progress > 1 || progress < 0) { const w = Math.floor(progress); progress -= w; target -= w; }

  const x = progress * L;
  const lookY = halfH * .3 + .8;
  const bob = Math.sin(progress * Math.PI * 8) * .25;
  camera.position.set(x + mouse.x * .35, lookY + bob - mouse.y * .2, dist);
  camera.lookAt(x, lookY + bob, 0);

  // the wall's colour wash follows the time of day; the sun travels with the camera
  paintSky(progress);
  if (sunGroup) {
    const sunArc = Math.sin(progress * Math.PI * 2 - Math.PI / 2) * -1; // high at midday, low at sunset
    sunGroup.position.set(x + 7, lookY + 6 + sunArc * 5, -85);
    sunMesh.rotation.z = Math.sin(t * .8) * .06;
    rays.rotation.z = t * .05;
    const pulse = 1 + Math.sin(t * 1.3) * .05;
    sunMesh.scale.setScalar(pulse);
    rays.children[0].material.opacity = .6 + Math.sin(t * .9) * .2;
  }

  for (const s of swayers) s.o.rotation.z = Math.sin(t * s.sp + s.ph) * s.amp;
  for (const s of shimmers) s.userData.mesh.material.opacity = .35 + Math.sin(t * 2.4 + s.position.x) * .3;
  for (const d of drifters) {
    d.o.position.x = d.base + ((t * d.speed) % L);
    if (d.o.position.x > d.base + L / 2) d.o.position.x -= L;
    if (d.bob) d.o.position.y += Math.sin(t * 1.5 + d.base) * .003;
  }
  flapT += dt;
  if (flapT > .22 && flappers.tex) { flapT = 0; flapFrame ^= 1; for (const f of flappers) f.m.material.map = flappers.tex[(flapFrame + (f.ph > .5 ? 1 : 0)) % 2]; }

  if (van) {
    van.position.set(x + .2, -.36 + Math.abs(Math.sin(t * 9)) * .03 * Math.min(1, Math.abs(velocity) * 400) + Math.sin(t * 1.7) * .03, -1.2);
    van.rotation.z = THREE.MathUtils.clamp(-velocity * 40, -.08, .08) + Math.sin(t * 1.3) * .01;
    for (const w of wheels) w.rotation.z -= velocity * L / .3;
  }

  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}

// ---------------- UI ----------------
function buildLinks() {
  const nav = $('#links');
  for (const p of PLATFORMS) {
    const a = document.createElement('a');
    a.href = p.url; a.target = '_blank'; a.rel = 'noopener'; a.title = p.name; a.setAttribute('aria-label', p.name);
    a.innerHTML = p.svg;
    const sv = a.querySelector('svg'); if (sv) { sv.removeAttribute('width'); sv.removeAttribute('height'); sv.setAttribute('fill', 'currentColor'); sv.style.color = '#2b1f35'; }
    nav.append(a);
  }
}
const music = createMusic({ onChange: s => {
  $('#player').classList.toggle('on', s.playing && !s.muted);
  $('#player').classList.toggle('muted', s.muted);
  $('#ptitle').textContent = s.playing ? s.title : 'Tap for music';
} });
$('#playBtn').addEventListener('click', () => music.toggleMute());
$('#nextBtn').addEventListener('click', () => music.next());
buildLinks();

build().then(() => {
  const go = $('#go');
  go.disabled = false; go.textContent = 'Start the ride';
  go.addEventListener('click', () => { music.start(); $('#intro').classList.add('hide'); target += .02; });
});
frame();
