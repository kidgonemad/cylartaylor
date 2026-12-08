// Flat cartoon Montana artwork, drawn in code as SVG.
// Shared by /ride/ (paper scroll world) and /desk/ (page with animated background).

export const PAL = {
  skyTop: '#2a2c6b', skyMid: '#a8467a', skyLow: '#f2805a', skyGlow: '#ffd27a',
  sun: '#fff1b8', sunCore: '#ffe27a',
  farPeak: '#7b67a8', farShade: '#5f4f8f', snow: '#fbeef3', snowShade: '#d9c6e0',
  midRidge: '#4a4f8c', midShade: '#3b3f78',
  hill: '#335f55', hillLight: '#3f7363',
  pine: '#1e3f36', pineLight: '#2b5747', trunk: '#5a3b2b',
  grass: '#86a24f', grassDark: '#6c8a3e', wheat: '#e6b95e', wheatDark: '#c9973f',
  water: '#5aa9cf', waterLight: '#a9dcf0', waterDark: '#3f87ad',
  bison: '#3b2a22', bisonLight: '#5b4234',
  barn: '#b2432f', barnDark: '#8a3324', roof: '#5b4a46', white: '#fbf6ec',
  bird: '#2a1f33', cloud: '#ffd9c4', cloudShade: '#f3b6a6',
};

// small seeded random so the art is the same on every load
export function rng(seed = 1) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}

const svg = (w, h, body, defs = '') =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${defs ? `<defs>${defs}</defs>` : ''}${body}</svg>`;

// ---------- sky + sun ----------
export function skySVG(w = 1600, h = 1000) {
  const defs = `<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="${PAL.skyTop}"/><stop offset=".45" stop-color="${PAL.skyMid}"/>
    <stop offset=".8" stop-color="${PAL.skyLow}"/><stop offset="1" stop-color="${PAL.skyGlow}"/></linearGradient>`;
  return svg(w, h, `<rect width="${w}" height="${h}" fill="url(#sky)"/>`, defs);
}

export function sunSVG(r = 120) {
  const s = r * 4;
  const defs = `<radialGradient id="glow"><stop offset="0" stop-color="#fff6c8" stop-opacity=".95"/>
    <stop offset=".25" stop-color="#ffd98a" stop-opacity=".55"/><stop offset="1" stop-color="#ff9a6a" stop-opacity="0"/></radialGradient>`;
  return svg(s, s, `<circle cx="${s / 2}" cy="${s / 2}" r="${s / 2}" fill="url(#glow)"/>
    <circle cx="${s / 2}" cy="${s / 2}" r="${r}" fill="${PAL.sunCore}"/>
    <circle cx="${s / 2}" cy="${s / 2}" r="${r * .82}" fill="${PAL.sun}"/>`, defs);
}

// doodle sun with petals and a happy face (notebook style)
export function sunFaceSVG(r = 120) {
  const s = r * 3, c = s / 2;
  let petals = '';
  for (let i = 0; i < 10; i++) {
    const a = i / 10 * Math.PI * 2;
    petals += `<ellipse cx="${c + Math.cos(a) * r * 1.12}" cy="${c + Math.sin(a) * r * 1.12}" rx="${r * .3}" ry="${r * .2}" transform="rotate(${a * 180 / Math.PI} ${c + Math.cos(a) * r * 1.12} ${c + Math.sin(a) * r * 1.12})" fill="#f7a35c"/>`;
  }
  return svg(s, s, `${petals}<circle cx="${c}" cy="${c}" r="${r}" fill="#ffd66b"/>
    <ellipse cx="${c - r * .35}" cy="${c - r * .15}" rx="${r * .17}" ry="${r * .2}" fill="#fff"/><ellipse cx="${c + r * .35}" cy="${c - r * .15}" rx="${r * .17}" ry="${r * .2}" fill="#fff"/>
    <circle cx="${c - r * .3}" cy="${c - r * .1}" r="${r * .08}" fill="#2b2420"/><circle cx="${c + r * .4}" cy="${c - r * .1}" r="${r * .08}" fill="#2b2420"/>
    <path d="M${c - r * .38},${c + r * .28} Q${c},${c + r * .62} ${c + r * .38},${c + r * .28}" fill="#c4553f"/>
    <ellipse cx="${c - r * .62}" cy="${c + r * .2}" rx="${r * .14}" ry="${r * .08}" fill="#f58a7a"/><ellipse cx="${c + r * .62}" cy="${c + r * .2}" rx="${r * .14}" ry="${r * .08}" fill="#f58a7a"/>`);
}

// little smiley face for clouds
export const cloudFace = (cx = 190, cy = 70) => `<circle cx="${cx - 26}" cy="${cy}" r="6" fill="#2b2420"/><circle cx="${cx + 26}" cy="${cy}" r="6" fill="#2b2420"/><path d="M${cx - 18},${cy + 14} Q${cx},${cy + 30} ${cx + 18},${cy + 14}" fill="none" stroke="#2b2420" stroke-width="5" stroke-linecap="round"/>`;

// Turn any drawing into a marker doodle: ink outline on every filled shape and a slight hand-drawn wobble.
export function doodle(svgStr, ink = 5, wobble = 4) {
  const style = `<defs><filter id="wob" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.03" numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="${wobble}" xChannelSelector="R" yChannelSelector="G"/></filter></defs>`
    + `<style>path[fill]:not([fill="none"]),circle,ellipse,rect{stroke:#2b2420;stroke-width:${ink}px;stroke-linejoin:round;stroke-linecap:round;paint-order:stroke}</style>`;
  return svgStr.replace(/(<svg[^>]*>)/, `$1${style}<g filter="url(#wob)">`).replace(/<\/svg>$/, '</g></svg>');
}

// rays as their own sprite so they can rotate slowly behind the sun
export function raysSVG(r = 120, n = 14) {
  const s = r * 6, c = s / 2;
  let p = '';
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2, b = a + Math.PI / n * .45;
    const r1 = r * 1.15, r2 = r * 3;
    p += `M${c + Math.cos(a) * r1},${c + Math.sin(a) * r1}L${c + Math.cos(a) * r2},${c + Math.sin(a) * r2}L${c + Math.cos(b) * r2},${c + Math.sin(b) * r2}L${c + Math.cos(b) * r1},${c + Math.sin(b) * r1}Z`;
  }
  const defs = `<radialGradient id="rf"><stop offset=".2" stop-color="#fff2b0" stop-opacity=".55"/><stop offset="1" stop-color="#ffb070" stop-opacity="0"/></radialGradient>`;
  return svg(s, s, `<path d="${p}" fill="url(#rf)"/>`, defs);
}

// ---------- mountains ----------
// jagged Rocky-Mountain range with snow caps
export function peaksSVG(w = 2000, h = 600, seed = 3, col = PAL.farPeak, shade = PAL.farShade, snow = true) {
  const R = rng(seed);
  const pts = [[0, h]];
  let x = 0;
  const tops = [];
  while (x < w) {
    const peakH = h * (0.45 + R() * 0.5);
    const half = 120 + R() * 180;
    tops.push([x + half, h - peakH, half]);
    pts.push([x + half * .5, h - peakH * (.55 + R() * .2)]);
    pts.push([x + half, h - peakH]);
    x += half * 2 * (0.7 + R() * 0.3);
    pts.push([x - half * .4, h - peakH * (.35 + R() * .2)]);
  }
  pts.push([w, h]);
  const d = 'M' + pts.map(p => p.map(v => v.toFixed(1)).join(',')).join('L') + 'Z';
  let body = `<path d="${d}" fill="${col}"/>`;
  // shaded right faces + snow caps
  for (const [tx, ty, half] of tops) {
    if (tx > w + 50) continue;
    const by = Math.min(h, ty + (h - ty) * .75);
    body += `<path d="M${tx},${ty}L${tx + half * .7},${by}L${tx + half * .15},${by}Z" fill="${shade}" opacity=".75"/>`;
    if (snow) {
      const sy = ty + (h - ty) * .22;
      const sw = half * .26;
      body += `<path d="M${tx},${ty}L${tx + sw},${sy}L${tx + sw * .4},${sy - 12}L${tx},${sy + 4}L${tx - sw * .45},${sy - 10}L${tx - sw},${sy}Z" fill="${PAL.snow}"/>`;
      body += `<path d="M${tx},${ty}L${tx + sw},${sy}L${tx + sw * .4},${sy - 12}L${tx + 4},${sy}Z" fill="${PAL.snowShade}"/>`;
    }
  }
  return svg(w, h, body);
}

// soft rolling hills
export function hillsSVG(w = 2000, h = 400, seed = 7, col = PAL.hill, light = PAL.hillLight) {
  const R = rng(seed);
  let d = `M0,${h}L0,${h * .5}`;
  let x = 0;
  while (x < w) {
    const nx = x + 250 + R() * 250, cy = h * (0.05 + R() * 0.35);
    d += `Q${(x + nx) / 2},${cy} ${Math.min(nx, w)},${h * (0.35 + R() * 0.25)}`;
    x = nx;
  }
  d += `L${w},${h}Z`;
  return svg(w, h, `<path d="${d}" fill="${col}"/><path d="${d}" fill="${light}" opacity=".35" transform="translate(0 ${h * .08}) scale(1 .92)"/>`);
}

// ---------- trees ----------
export function pineSVG(seed = 1, w = 120, h = 260) {
  const R = rng(seed);
  const tiers = 4 + Math.floor(R() * 2);
  let body = `<rect x="${w / 2 - 7}" y="${h - 40}" width="14" height="40" fill="${PAL.trunk}"/>`;
  for (let i = 0; i < tiers; i++) {
    const t = i / tiers;
    const ty = 10 + t * (h - 70);
    const by = ty + (h - 40) / tiers * 1.5;
    const hw = (0.22 + t * 0.32) * w;
    body += `<path d="M${w / 2},${ty}L${w / 2 + hw},${by}Q${w / 2},${by - 14} ${w / 2 - hw},${by}Z" fill="${PAL.pine}"/>`;
    body += `<path d="M${w / 2},${ty}L${w / 2 - hw},${by}Q${w / 2 - hw * .4},${by - 8} ${w / 2},${by - 10}Z" fill="${PAL.pineLight}"/>`;
  }
  return svg(w, h, body);
}

export function aspenSVG(seed = 2, w = 140, h = 240) {
  const R = rng(seed);
  let body = `<path d="M${w / 2 - 6},${h}L${w / 2 - 4},${h * .35}L${w / 2 + 4},${h * .35}L${w / 2 + 6},${h}Z" fill="#efe6d6"/>`;
  for (let i = 0; i < 4; i++) body += `<rect x="${w / 2 - 5}" y="${h * (.45 + i * .13)}" width="${4 + R() * 4}" height="3" fill="#4b3a30"/>`;
  const c = ['#f2b84b', '#e89a3a', '#f6cf62'];
  for (let i = 0; i < 7; i++) {
    const cx = w / 2 + (R() - .5) * w * .55, cy = h * (.12 + R() * .3), r = w * (.18 + R() * .12);
    body += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${c[i % 3]}"/>`;
  }
  return svg(w, h, body);
}

// ---------- animals ----------
export function birdSVG(frame = 0) {
  // frame 0 wings up, 1 wings down
  const d = frame === 0
    ? 'M4,22 Q18,2 32,20 Q46,2 60,22 Q46,12 32,26 Q18,12 4,22Z'
    : 'M4,10 Q18,30 32,20 Q46,30 60,10 Q46,24 32,26 Q18,24 4,10Z';
  return svg(64, 34, `<path d="${d}" fill="${PAL.bird}"/>`);
}

export function bisonSVG() {
  return svg(260, 170, `
    <path d="M40,90 Q40,40 100,38 Q130,20 170,34 Q215,40 228,80 L230,120 L214,122 L212,150 L198,150 L196,122 L120,124 L118,152 L104,152 L100,120 Q70,118 60,128 L58,152 L44,152 L46,118 Q38,108 40,90Z" fill="${PAL.bison}"/>
    <path d="M100,38 Q130,20 170,34 Q150,60 160,92 Q120,96 96,80 Q86,56 100,38Z" fill="${PAL.bisonLight}"/>
    <path d="M44,70 Q30,72 26,92 Q24,112 40,118 Q52,104 50,86Z" fill="${PAL.bison}"/>
    <path d="M30,74 Q20,66 22,58" stroke="#efe2cf" stroke-width="5" fill="none" stroke-linecap="round"/>
    <circle cx="34" cy="88" r="3" fill="#fff"/>
    <path d="M226,84 Q244,92 240,112" stroke="${PAL.bison}" stroke-width="6" fill="none" stroke-linecap="round"/>`);
}

export function elkSVG() {
  return svg(220, 230, `
    <path d="M50,120 Q60,96 110,98 Q150,98 170,110 L172,150 L162,150 L160,190 L150,190 L148,152 L80,152 L78,190 L68,190 L66,150 Q50,146 50,120Z" fill="#7a4e32"/>
    <path d="M150,104 Q160,70 176,60 L186,64 Q178,80 172,108Z" fill="#7a4e32"/>
    <path d="M176,60 Q198,58 204,70 Q196,76 182,72Z" fill="#6a4029"/>
    <path d="M150,104 Q160,70 176,62 L180,80 Q170,90 166,112Z" fill="#e8d6b8" opacity=".5"/>
    <path d="M180,58 Q172,30 182,10 M178,40 Q166,34 160,22 M180,30 Q192,24 196,12 M184,60 Q200,36 214,30 M198,44 Q206,50 216,48" stroke="#e9dcc3" stroke-width="5" fill="none" stroke-linecap="round"/>`);
}

// ---------- buildings / props ----------
export function barnSVG() {
  return svg(300, 240, `
    <path d="M30,110 L150,40 L270,110 L270,230 L30,230Z" fill="${PAL.barn}"/>
    <path d="M18,116 L150,30 L282,116 L270,122 L150,46 L30,122Z" fill="${PAL.roof}"/>
    <rect x="105" y="140" width="90" height="90" fill="${PAL.barnDark}"/>
    <path d="M105,140 L195,230 M195,140 L105,230" stroke="${PAL.white}" stroke-width="7"/>
    <rect x="105" y="140" width="90" height="90" fill="none" stroke="${PAL.white}" stroke-width="7"/>
    <rect x="132" y="78" width="36" height="36" fill="${PAL.white}"/><rect x="138" y="84" width="24" height="24" fill="#3b2a2a"/>`);
}

export function cabinSVG() {
  return svg(240, 190, `
    <rect x="30" y="80" width="180" height="100" fill="#8a5a3a"/>
    ${[0, 1, 2, 3, 4].map(i => `<rect x="30" y="${86 + i * 19}" width="180" height="4" fill="#6b4329"/>`).join('')}
    <path d="M14,88 L120,20 L226,88 L210,94 L120,36 L30,94Z" fill="#4a3a36"/>
    <rect x="160" y="30" width="22" height="44" fill="#7d6f69"/>
    <rect x="96" y="120" width="44" height="60" fill="#5a3825"/>
    <rect x="50" y="110" width="34" height="30" fill="#ffd77a"/><rect x="160" y="110" width="34" height="30" fill="#ffd77a"/>`);
}

export function cloudSVG(seed = 1, face = false) {
  const R = rng(seed);
  let body = '';
  for (let i = 0; i < 6; i++) {
    const cx = 60 + i * 45 + R() * 20, cy = 70 - Math.sin(i / 5 * Math.PI) * 30 + R() * 10, r = 30 + R() * 22;
    body += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${PAL.cloud}"/>`;
  }
  body = `<ellipse cx="190" cy="92" rx="150" ry="22" fill="${PAL.cloudShade}"/>` + body + `<ellipse cx="190" cy="86" rx="140" ry="18" fill="${PAL.cloud}"/>` + (face ? cloudFace() : '');
  return svg(370, 120, body);
}

export function wheatSVG(w = 600, h = 120, seed = 5) {
  const R = rng(seed);
  let body = `<rect y="${h * .45}" width="${w}" height="${h * .55}" fill="${PAL.wheatDark}"/>`;
  for (let x = 4; x < w; x += 9) {
    const top = h * (.1 + R() * .25);
    body += `<path d="M${x},${h} L${x + (R() - .5) * 6},${top}" stroke="${PAL.wheat}" stroke-width="4" stroke-linecap="round"/>`;
    body += `<ellipse cx="${x}" cy="${top}" rx="4" ry="9" fill="${PAL.wheat}"/>`;
  }
  return svg(w, h, body);
}

export function riverSVG(w = 1200, h = 160, rounded = false) {
  if (rounded) {
    const d = `M6,${h * .7} Q${w * .06},${h * .2} ${w * .25},${h * .22} Q${w * .5},${h * .05} ${w * .75},${h * .2} Q${w * .96},${h * .18} ${w - 6},${h * .7} Q${w * .8},${h - 4} ${w * .5},${h - 6} Q${w * .15},${h - 2} 6,${h * .7}Z`;
    return svg(w, h, `<path d="${d}" fill="${PAL.water}"/><path d="${d}" fill="${PAL.waterDark}" opacity=".45" transform="translate(${w * .1} ${h * .35}) scale(.8 .6)"/>`);
  }
  return svg(w, h, `<path d="M0,40 Q${w * .25},10 ${w * .5},36 T${w},30 L${w},${h} L0,${h}Z" fill="${PAL.water}"/>
    <path d="M0,70 Q${w * .3},50 ${w * .6},72 T${w},66 L${w},${h} L0,${h}Z" fill="${PAL.waterDark}" opacity=".5"/>`);
}

// shimmer strokes drawn on water (own sprite so it can flicker)
export function shimmerSVG(w = 1200, h = 160, seed = 9, inset = 0) {
  const R = rng(seed);
  let body = '';
  for (let i = 0; i < 18; i++) {
    const l = 20 + R() * 60, x = inset + R() * (w - 2 * inset - l), y = 50 + R() * (h - 60);
    body += `<rect x="${x}" y="${y}" width="${l}" height="5" rx="2.5" fill="${PAL.waterLight}"/>`;
  }
  return svg(w, h, body);
}

// ---------- the van with the guitar on the roof rack ----------
export function vanSVG(wheels = true) {
  return svg(360, 230, `
    <!-- guitar lying on the rack -->
    <g transform="translate(118 32) scale(.48) rotate(-3)">
      <rect x="0" y="12" width="120" height="9" rx="3" fill="#5a3b2b"/>
      <rect x="-14" y="9" width="20" height="15" rx="3" fill="#3b2a22"/>
      <ellipse cx="150" cy="16" rx="38" ry="20" fill="#d9893c"/>
      <ellipse cx="190" cy="16" rx="30" ry="17" fill="#d9893c"/>
      <circle cx="162" cy="16" r="8" fill="#3b2a22"/>
      <path d="M0,14 L210,14 M0,18 L210,18" stroke="#f3e6cf" stroke-width="1.4"/>
    </g>
    <!-- rack -->
    <rect x="100" y="52" width="130" height="6" rx="3" fill="#3a3a42"/>
    <rect x="108" y="56" width="6" height="12" fill="#3a3a42"/><rect x="216" y="56" width="6" height="12" fill="#3a3a42"/>
    <!-- body: two-tone VW bus -->
    <path d="M40,70 Q40,64 50,64 L300,64 Q336,66 340,120 L344,180 Q344,190 334,190 L32,190 Q22,190 22,180 L22,110 Q22,72 40,70Z" fill="#f6efe2"/>
    <path d="M22,140 L344,140 L344,180 Q344,190 334,190 L32,190 Q22,190 22,180Z" fill="#4d9db3"/>
    <path d="M300,64 Q336,66 340,120 L340,140 L300,140Z" fill="#4d9db3"/>
    <path d="M318,142 Q336,150 334,170" stroke="#f6efe2" stroke-width="10" fill="none"/>
    <!-- windows -->
    <rect x="46" y="80" width="54" height="40" rx="8" fill="#2f4058"/>
    <rect x="110" y="80" width="54" height="40" rx="8" fill="#2f4058"/>
    <rect x="174" y="80" width="54" height="40" rx="8" fill="#2f4058"/>
    <path d="M250,80 L300,80 Q320,82 326,120 L250,120Z" fill="#2f4058"/>
    <path d="M56,86 L72,86 L58,110Z M120,86 L136,86 L122,110Z M184,86 L200,86 L186,110Z" fill="#7fa4c4" opacity=".7"/>
    <!-- door line, light, bumper -->
    <path d="M242,72 L242,186" stroke="#d8cdb9" stroke-width="3"/>
    <circle cx="336" cy="160" r="9" fill="#ffe9a6"/>
    <rect x="16" y="182" width="334" height="10" rx="5" fill="#c9c9cf"/>
    ${wheels ? `<!-- wheels -->
    <g class="wheel" transform="translate(88 192)"><circle r="30" fill="#24242a"/><circle r="15" fill="#d9d9de"/><circle r="5" fill="#8a8a92"/></g>
    <g class="wheel" transform="translate(282 192)"><circle r="30" fill="#24242a"/><circle r="15" fill="#d9d9de"/><circle r="5" fill="#8a8a92"/></g>` : ''}`);
}

// freight train: diesel locomotive pulling grain hopper cars across the plains
export function trainSVG(cars = 4) {
  const carW = 230, locoW = 300, gap = 14, h = 170;
  const W = locoW + cars * (carW + gap) + 10;
  let b = `<rect x="0" y="${h - 16}" width="${W}" height="6" fill="#5a4a42"/>`;
  const wheels = (x0, x1) => [x0 + 28, x0 + 62, x1 - 62, x1 - 28].map(x => `<circle cx="${x}" cy="${h - 22}" r="14" fill="#2b2420"/><circle cx="${x}" cy="${h - 22}" r="5" fill="#9a9aa2"/>`).join('');
  // hopper cars (behind the engine, to the left)
  for (let i = 0; i < cars; i++) {
    const x = i * (carW + gap) + 5;
    const col = ['#b85c38', '#c9a24a', '#7a8a96', '#b85c38'][i % 4];
    b += `<path d="M${x},${h - 120} L${x + carW},${h - 120} L${x + carW - 14},${h - 50} L${x + carW - 50},${h - 36} L${x + 50},${h - 36} L${x + 14},${h - 50}Z" fill="${col}"/>`;
    for (let r = 1; r < 6; r++) b += `<rect x="${x + r * carW / 6 - 3}" y="${h - 118}" width="6" height="66" fill="#00000022"/>`;
    b += `<rect x="${x - 4}" y="${h - 126}" width="${carW + 8}" height="10" rx="3" fill="#5c5250"/>`;
    b += `<rect x="${x + 6}" y="${h - 44}" width="${carW - 12}" height="10" fill="#3b3434"/>` + wheels(x, x + carW);
  }
  // locomotive at the front (right)
  const lx = cars * (carW + gap) + 5;
  b += `<rect x="${lx}" y="${h - 110}" width="${locoW - 70}" height="66" rx="6" fill="#e07a2e"/>`;
  b += `<path d="M${lx + locoW - 72},${h - 140} L${lx + locoW - 20},${h - 140} Q${lx + locoW},${h - 136} ${lx + locoW},${h - 110} L${lx + locoW},${h - 44} L${lx + locoW - 72},${h - 44}Z" fill="#e07a2e"/>`;
  b += `<rect x="${lx + locoW - 62}" y="${h - 132}" width="40" height="28" rx="4" fill="#2f4058"/>`;
  b += `<rect x="${lx}" y="${h - 78}" width="${locoW}" height="12" fill="#2b2420"/>`;
  b += `<rect x="${lx + 20}" y="${h - 124}" width="30" height="16" fill="#5c5250"/><rect x="${lx + 70}" y="${h - 100}" width="120" height="14" fill="#c9652a"/>`;
  b += `<circle cx="${lx + locoW - 4}" cy="${h - 96}" r="7" fill="#ffe9a6"/>`;
  b += `<rect x="${lx + 6}" y="${h - 46}" width="${locoW - 12}" height="12" fill="#3b3434"/>` + wheels(lx, lx + locoW);
  return svg(W, h, b);
}

export const vanWheel = () => svg(64, 64, `<circle cx="32" cy="32" r="30" fill="#24242a"/><circle cx="32" cy="32" r="15" fill="#d9d9de"/><rect x="29" y="18" width="6" height="28" fill="#8a8a92"/><rect x="18" y="29" width="28" height="6" fill="#8a8a92"/>`);

export const toDataURL = s => 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(s);
