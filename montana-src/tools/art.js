// Montana replacement art for Mr. Panda's paper scenes.
// Every function takes (w,h) in world*100 units of the quad it replaces and returns an SVG string.
import { PAL, rng, pineSVG, bisonSVG, elkSVG, barnSVG, vanSVG } from '/shared/montana-art.js';
import { PLATFORMS } from '/shared/platforms.js';

export const INK = '#4a4443';
const HAND = "'Gaegu', 'Patrick Hand', cursive";

// wrap a drawing: ink outline on every filled shape + tiny wobble, like Panda's marker drawings
export function D(w, h, body, ink = 5, wob = 3) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w * 4}" height="${h * 4}">
<defs><filter id="wob" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="3"/><feDisplacementMap in="SourceGraphic" scale="${wob}" xChannelSelector="R" yChannelSelector="G"/></filter></defs>
<style>.k path[fill]:not([fill="none"]),.k circle,.k ellipse,.k rect,.k polygon{stroke:${INK};stroke-width:${ink}px;stroke-linejoin:round;stroke-linecap:round;paint-order:stroke}
.t{font-family:${HAND};fill:${INK}}</style>
<g class="k" filter="url(#wob)">${body}</g></svg>`;
}
// re-scale an existing art svg (from montana-art.js) into a w×h box, bottom aligned
function embed(svgStr, w, h, pad = 4) {
  const vb = svgStr.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);
  const inner = svgStr.replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '');
  const s = Math.min((w - pad * 2) / vb[2], (h - pad * 2) / vb[3]);
  const x = (w - vb[2] * s) / 2, y = h - pad - vb[3] * s;
  return `<g transform="translate(${x} ${y}) scale(${s}) translate(${-vb[0]} ${-vb[1]})">${inner}</g>`;
}
const wheel = (cx, cy, r, sp = 8) => {
  let s = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="#6b5450"/><circle cx="${cx}" cy="${cy}" r="${r * .62}" fill="#c9b9a8"/>`;
  for (let i = 0; i < sp; i++) { const a = i / sp * Math.PI * 2; s += `<path d="M${cx},${cy} L${cx + Math.cos(a) * r * .6},${cy + Math.sin(a) * r * .6}" stroke="${INK}" stroke-width="${r * .12}" fill="none"/>`; }
  return s + `<circle cx="${cx}" cy="${cy}" r="${r * .18}" fill="${INK}"/>`;
};

// ---------------- scene 1 ----------------
export function locomotive(w, h) { // faces left, wheels bottom ~5 units above quad bottom
  const b = h - 10, R = 15;
  return D(w, h, `
  <ellipse cx="${w * .44}" cy="${h * .2}" rx="${w * .14}" ry="${h * .09}" fill="#f4f1ee"/>
  <ellipse cx="${w * .62}" cy="${h * .12}" rx="${w * .12}" ry="${h * .07}" fill="#f4f1ee"/>
  <ellipse cx="${w * .82}" cy="${h * .08}" rx="${w * .1}" ry="${h * .06}" fill="#f4f1ee"/>
  <rect x="${w * .38}" y="${b - 118}" width="26" height="40" fill="#3d3a3f"/>
  <rect x="${w * .34}" y="${b - 126}" width="34" height="12" fill="#3d3a3f"/>
  <rect x="${w * .2}" y="${b - 80}" width="${w * .52}" height="52" rx="22" fill="#2f5f8a"/>
  <rect x="${w * .62}" y="${b - 124}" width="${w * .3}" height="96" fill="#b2432f"/>
  <rect x="${w * .58}" y="${b - 134}" width="${w * .38}" height="16" fill="#3d3a3f"/>
  <rect x="${w * .68}" y="${b - 110}" width="${w * .17}" height="34" fill="#fde9a9"/>
  <circle cx="${w * .24}" cy="${b - 56}" r="13" fill="#ffd66b"/>
  <path d="M${w * .2},${b - 30} L${w * .05},${b - 4} L${w * .2},${b - 4} Z" fill="#b2432f"/>
  <rect x="${w * .18}" y="${b - 32}" width="${w * .78}" height="14" fill="#3d3a3f"/>
  ${wheel(w * .32, b - R, R)}${wheel(w * .5, b - R, R)}${wheel(w * .78, b - R - 6, R + 6)}
  <path d="M${w * .32},${b - R} L${w * .78},${b - R - 6}" stroke="#c9b9a8" stroke-width="5" fill="none"/>`, 5);
}
export function trainCars(w, h) { // tender + boxcar + caboose, coupled, wheels at bottom
  const b = h - 10, R = 13;
  const car = (x, cw, top, col, label = '') => `<rect x="${x}" y="${b - top}" width="${cw}" height="${top - 24}" fill="${col}"/>
    <rect x="${x - 4}" y="${b - 30}" width="${cw + 8}" height="10" fill="#3d3a3f"/>${wheel(x + 22, b - R, R, 6)}${wheel(x + cw - 22, b - R, R, 6)}
    ${label ? `<text class="t" x="${x + cw / 2}" y="${b - top + 22}" font-size="22" font-weight="700" text-anchor="middle" fill="#fbf6ec" style="fill:#fbf6ec">${label}</text>` : ''}`;
  return D(w, h, `
  <path d="M0,${b - 30} L${w},${b - 30}" stroke="${INK}" stroke-width="4"/>
  ${car(6, 110, 74, '#3d3a3f')}<ellipse cx="61" cy="${b - 74}" rx="48" ry="12" fill="#2a2628"/>
  ${car(132, 168, 96, '#c96a3b', 'MONTANA')}<rect x="196" y="${b - 64}" width="40" height="34" fill="#a6512c"/>
  ${car(318, 136, 84, '#b2432f')}<rect x="356" y="${b - 108}" width="60" height="26" fill="#b2432f"/>
  <rect x="340" y="${b - 70}" width="26" height="22" fill="#fde9a9"/><rect x="408" y="${b - 70}" width="26" height="22" fill="#fde9a9"/>`, 5);
}
export function elk(w, h) { return D(w, h, embed(elkSVG(), w, h, 3), 6); }
export function aspenTrunk(w, h) { // like the cherry trunk: trunk bottom centre, branches up
  const cx = w / 2, b = h - 2;
  let marks = ''; const r = rng(8);
  for (let i = 0; i < 6; i++) marks += `<path d="M${cx - 10 + r() * 14},${b - 20 - i * 18} q6,-3 10,0" stroke="${INK}" stroke-width="4" fill="none"/>`;
  return D(w, h, `
  <path d="M${cx - 16},${b} C${cx - 12},${b - 60} ${cx - 10},${b - 100} ${cx - 6},${h * .25} L${cx + 6},${h * .25} C${cx + 10},${b - 100} ${cx + 14},${b - 60} ${cx + 18},${b} Z" fill="#f4efe6"/>
  <path d="M${cx - 6},${h * .5} C${cx - 30},${h * .4} ${cx - 50},${h * .3} ${cx - 72},${h * .22} L${cx - 68},${h * .18} C${cx - 44},${h * .26} ${cx - 26},${h * .34} ${cx - 4},${h * .44} Z" fill="#f4efe6"/>
  <path d="M${cx + 6},${h * .45} C${cx + 28},${h * .36} ${cx + 52},${h * .26} ${cx + 76},${h * .2} L${cx + 74},${h * .15} C${cx + 50},${h * .22} ${cx + 26},${h * .3} ${cx + 4},${h * .38} Z" fill="#f4efe6"/>
  <path d="M${cx},${h * .3} C${cx - 4},${h * .2} ${cx - 2},${h * .12} ${cx + 4},${h * .04} L${cx + 9},${h * .06} C${cx + 4},${h * .14} ${cx + 4},${h * .22} ${cx + 6},${h * .3} Z" fill="#f4efe6"/>
  ${marks}`, 5);
}
export function leaves(w, h, seed = 1) { // golden aspen leaf cluster (replaces blossoms)
  const r = rng(seed * 7 + 3), c = ['#f2c14e', '#e9a93b', '#f6d36b', '#cfd65a'][seed % 4];
  let blobs = '';
  for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2; blobs += `<circle cx="${w / 2 + Math.cos(a) * w * .26}" cy="${h / 2 + Math.sin(a) * h * .26}" r="${w * (.2 + r() * .05)}" fill="${c}"/>`; }
  return D(w, h, `${blobs}<circle cx="${w / 2}" cy="${h / 2}" r="${w * .28}" fill="${c}"/>
  <path d="M${w * .5},${h * .3} l0,${h * .4} M${w * .5},${h * .45} l-${w * .12},-${h * .1} M${w * .5},${h * .55} l${w * .12},-${h * .1}" stroke="#b07a25" stroke-width="2" fill="none"/>`, 3.5);
}
export function mailbox(w, h) {
  return D(w, h, `<rect x="${w * .44}" y="${h * .38}" width="${w * .14}" height="${h * .6}" fill="#8a5a3b"/>
  <path d="M${w * .12},${h * .42} L${w * .12},${h * .2} Q${w * .12},${h * .06} ${w * .32},${h * .06} L${w * .7},${h * .06} Q${w * .9},${h * .06} ${w * .9},${h * .2} L${w * .9},${h * .42} Z" fill="#5b7fa6"/>
  <rect x="${w * .72}" y="${h * .1}" width="${w * .07}" height="${h * .2}" fill="#d9483b"/>
  <text class="t" x="${w * .48}" y="${h * .34}" font-size="${w * .17}" font-weight="700" text-anchor="middle" style="fill:#fbf6ec">C.T.</text>`, 3.5);
}
export function fence(w, h) {
  return D(w, h, `<rect x="${w * .1}" y="${h * .18}" width="${w * .16}" height="${h * .8}" fill="#9a6a45"/>
  <rect x="${w * .74}" y="${h * .18}" width="${w * .16}" height="${h * .8}" fill="#9a6a45"/>
  <rect x="${w * .02}" y="${h * .36}" width="${w * .96}" height="${h * .12}" fill="#b07a50"/>
  <rect x="${w * .02}" y="${h * .64}" width="${w * .96}" height="${h * .12}" fill="#b07a50"/>`, 3.5);
}
export function stickyNote(w, h, lines, col = '#ffe27a', rot = -3, inset = .06) {
  // shrink the writing so the longest line fits inside the paper (Gaegu bold ~0.55em per letter)
  const longest = Math.max(1, ...lines.map((l) => l.t.length));
  const fs = Math.min(Math.min(w, h) * .2, (w * (1 - 2 * inset) * .84) / (longest * .55));
  const t = lines.map((l, i) => `<text class="t" x="${w / 2}" y="${h * .42 + (i - (lines.length - 1) / 2) * fs * 1.05}" font-size="${fs}" font-weight="700" text-anchor="middle" style="fill:${l.c || INK}">${l.t}</text>`).join('');
  return D(w, h, `<g transform="rotate(${rot} ${w / 2} ${h / 2})"><rect x="${w * inset}" y="${h * inset}" width="${w * (1 - 2 * inset)}" height="${h * (1 - 2 * inset)}" fill="${col}"/>${t}
   <path d="M${w * .22},${h * .82} l${w * .1},-${h * .05}${lines.length >= 3 ? '' : ` M${w * .7},${h * .14} l${w * .08},${h * .04}`}" stroke="${INK}" stroke-width="3"/></g>`, 4);
}
// handwriting only (no paper behind) – for text written straight on the wall
export function hand(w, h, lines, size = .18) {
  const fs = h * size;
  return D(w, h, lines.map((l, i) => `<text class="t" x="${l.x != null ? l.x * w : w / 2}" y="${(l.y != null ? l.y : (i + 1) / (lines.length + .6)) * h}" font-size="${fs * (l.s || 1)}" ${l.b ? 'font-weight="700"' : ''} text-anchor="${l.a || 'middle'}" style="fill:${l.c || INK}" transform="rotate(${l.r || 0} ${w / 2} ${h / 2})">${l.t}</text>`).join(''), 0, 2);
}
export function gatePost(w, h) {
  return D(w, h, `<rect x="${w * .3}" y="${h * .04}" width="${w * .4}" height="${h * .95}" fill="#9a6a45"/>
  <path d="M${w * .4},${h * .2} l0,${h * .7} M${w * .55},${h * .12} l0,${h * .6}" stroke="#6e4a30" stroke-width="3"/>`, 4);
}
export function gateBeam(w, h) { // tall piece, beam across the top with hanging sign
  return D(w, h, `<rect x="${w * .38}" y="${h * .1}" width="${w * .24}" height="${h * .89}" fill="#9a6a45"/>
  <rect x="${w * .02}" y="${h * .04}" width="${w * .96}" height="${h * .09}" fill="#8a5a3b"/>
  <path d="M${w * .2},${h * .13} l0,${h * .07} M${w * .8},${h * .13} l0,${h * .07}" stroke="${INK}" stroke-width="3"/>
  <rect x="${w * .08}" y="${h * .2}" width="${w * .84}" height="${h * .12}" fill="#c99a62"/>`, 4);
}

// ---------------- scene 2 ----------------
export function pineIsland(w, h) {
  const top = h * .78;
  return D(w, h, `${embed(pineSVG(5, 120, 300), w * .55, top + 6, 2).replace('<g ', `<g `)}
  <path d="M${w * .02},${h - 3} C${w * .05},${top - 10} ${w * .3},${top - 22} ${w * .55},${top - 18} C${w * .8},${top - 14} ${w * .97},${top - 4} ${w * .98},${h - 3} Z" fill="#c9b07a"/>
  <path d="M${w * .08},${h - 3} C${w * .1},${top + 4} ${w * .3},${top - 6} ${w * .5},${top - 4} C${w * .72},${top - 2} ${w * .88},${top + 8} ${w * .92},${h - 3} Z" fill="#86a24f"/>
  <circle cx="${w * .75}" cy="${top + 2}" r="9" fill="#9aa7a0"/><circle cx="${w * .2}" cy="${top + 8}" r="7" fill="#9aa7a0"/>`, 5);
}
export function trout(w, h) {
  return D(w, h, `<g transform="rotate(-18 ${w / 2} ${h / 2})">
  <path d="M${w * .1},${h * .55} C${w * .25},${h * .2} ${w * .62},${h * .18} ${w * .78},${h * .48} C${w * .62},${h * .78} ${w * .26},${h * .82} ${w * .1},${h * .55} Z" fill="#a6b7a0"/>
  <path d="M${w * .2},${h * .55} C${w * .35},${h * .48} ${w * .55},${h * .48} ${w * .74},${h * .5}" stroke="#e87a8a" stroke-width="${h * .1}" fill="none"/>
  <path d="M${w * .76},${h * .48} L${w * .96},${h * .28} L${w * .92},${h * .5} L${w * .97},${h * .72} Z" fill="#a6b7a0"/>
  <circle cx="${w * .2}" cy="${h * .48}" r="${h * .05}" fill="${INK}"/>
  ${[.35, .45, .55, .62, .4, .52].map((x, i) => `<circle cx="${w * x}" cy="${h * (i < 4 ? .36 : .66)}" r="2" fill="${INK}"/>`).join('')}</g>`, 4);
}

// ---------------- scene 3 ----------------
export function linkCard(w, h, p, sub = 'listen now →', col = '#fbf6ec') {
  const ic = p.svg.replace(/<svg[^>]*>/, '').replace('</svg>', '');
  const vb = (p.svg.match(/viewBox="([^"]+)"/) || [0, '0 0 24 24'])[1].split(/\s+/).map(Number);
  const s = h * .3 / vb[3];
  return D(w, h, `<rect x="${w * .04}" y="${h * .05}" width="${w * .92}" height="${h * .9}" rx="${h * .12}" fill="${col}"/>
  <circle cx="${w * .5}" cy="${h * .32}" r="${h * .2}" fill="${p.color || '#2b2420'}"/>
  <g transform="translate(${w * .5 - vb[2] * s / 2} ${h * .32 - vb[3] * s / 2}) scale(${s})" style="fill:#fff;stroke:none" class="ic">${ic}</g>
  <text class="t" x="${w / 2}" y="${h * .7}" font-size="${h * .17}" font-weight="700" text-anchor="middle">${p.name}</text>
  <text class="t" x="${w / 2}" y="${h * .86}" font-size="${h * .12}" text-anchor="middle">${sub}</text>`, 4);
}
export function boot(w, h) {
  return D(w, h, `<path d="M${w * .3},${h * .05} L${w * .66},${h * .05} L${w * .68},${h * .66} L${w * .95},${h * .78} L${w * .95},${h * .95} L${w * .2},${h * .95} L${w * .22},${h * .6} Z" fill="#a8683f"/>
  <path d="M${w * .35},${h * .2} q${w * .12},${h * .12} ${w * .24},0 M${w * .35},${h * .38} q${w * .12},${h * .12} ${w * .24},0" stroke="#6b3e24" stroke-width="3" fill="none"/>`, 3.5);
}
export function horseshoe(w, h) {
  return D(w, h, `<path d="M${w * .2},${h * .95} L${w * .1},${h * .45} C${w * .08},${h * .05} ${w * .92},${h * .05} ${w * .9},${h * .45} L${w * .8},${h * .95} L${w * .62},${h * .95} L${w * .7},${h * .45} C${w * .7},${h * .28} ${w * .3},${h * .28} ${w * .3},${h * .45} L${w * .38},${h * .95} Z" fill="#9aa1a8"/>`, 3.5);
}
export function hat(w, h) {
  return D(w, h, `<path d="M${w * .3},${h * .65} L${w * .32},${h * .2} Q${w * .5},${h * .08} ${w * .68},${h * .2} L${w * .7},${h * .65} Z" fill="#b07a45"/>
  <rect x="${w * .31}" y="${h * .5}" width="${w * .38}" height="${h * .1}" fill="#6b3e24"/>
  <path d="M${w * .04},${h * .7} Q${w * .5},${h * .9} ${w * .96},${h * .7} Q${w * .5},${h * .6} ${w * .04},${h * .7} Z" fill="#c48a52"/>`, 3.5);
}
export function lanternPost(w, h) {
  return D(w, h, `<rect x="${w * .42}" y="${h * .3}" width="${w * .16}" height="${h * .68}" fill="#8a5a3b"/>
  <rect x="${w * .2}" y="${h * .08}" width="${w * .6}" height="${h * .22}" fill="#ffd66b"/>
  <path d="M${w * .15},${h * .09} L${w * .5},${h * .01} L${w * .85},${h * .09} Z" fill="#3d3a3f"/>`, 3.5);
}

// ---------------- scene 4 ----------------
export function barn(w, h) { return D(w, h, embed(barnSVG(), w, h, 3), 6); }
export function scarecrow(w, h) {
  return D(w, h, `<rect x="${w * .46}" y="${h * .3}" width="${w * .08}" height="${h * .68}" fill="#8a5a3b"/>
  <rect x="${w * .08}" y="${h * .4}" width="${w * .84}" height="${h * .07}" fill="#8a5a3b"/>
  <path d="M${w * .28},${h * .38} L${w * .72},${h * .38} L${w * .68},${h * .74} L${w * .32},${h * .74} Z" fill="#5b7fa6"/>
  <path d="M${w * .1},${h * .38} L${w * .3},${h * .38} L${w * .3},${h * .5} L${w * .14},${h * .5} Z M${w * .7},${h * .38} L${w * .9},${h * .38} L${w * .86},${h * .5} L${w * .7},${h * .5} Z" fill="#c9483b"/>
  <circle cx="${w * .5}" cy="${h * .24}" r="${w * .15}" fill="#f2d49b"/>
  <path d="M${w * .26},${h * .14} L${w * .74},${h * .14} L${w * .62},${h * .02} L${w * .38},${h * .02} Z" fill="#c48a52"/>
  <circle cx="${w * .45}" cy="${h * .23}" r="2.5" fill="${INK}"/><circle cx="${w * .56}" cy="${h * .23}" r="2.5" fill="${INK}"/>
  <path d="M${w * .44},${h * .29} q${w * .06},${h * .03} ${w * .12},0" stroke="${INK}" stroke-width="2.5" fill="none"/>`, 4);
}
export function eagle(w, h) {
  return D(w, h, `<path d="M${w * .5},${h * .45} C${w * .35},${h * .2} ${w * .15},${h * .18} ${w * .02},${h * .3} C${w * .12},${h * .38} ${w * .2},${h * .5} ${w * .42},${h * .62} Z" fill="#5a3f2e"/>
  <path d="M${w * .5},${h * .45} C${w * .65},${h * .2} ${w * .85},${h * .18} ${w * .98},${h * .3} C${w * .88},${h * .38} ${w * .8},${h * .5} ${w * .58},${h * .62} Z" fill="#5a3f2e"/>
  <ellipse cx="${w * .5}" cy="${h * .58}" rx="${w * .1}" ry="${h * .2}" fill="#5a3f2e"/>
  <path d="M${w * .43},${h * .74} L${w * .5},${h * .95} L${w * .57},${h * .74} Z" fill="#fbf6ec"/>
  <circle cx="${w * .5}" cy="${h * .34}" r="${w * .08}" fill="#fbf6ec"/><path d="M${w * .5},${h * .36} l${w * .05},${h * .06} l-${w * .06},-${h * .01} Z" fill="#f2b33d"/>
  <circle cx="${w * .48}" cy="${h * .32}" r="1.8" fill="${INK}"/>`, 3.5);
}
export function gopher(w, h) {
  return D(w, h, `<ellipse cx="${w * .5}" cy="${h * .9}" rx="${w * .46}" ry="${h * .1}" fill="#8a6a4a"/>
  <path d="M${w * .26},${h * .9} C${w * .22},${h * .3} ${w * .78},${h * .3} ${w * .74},${h * .9} Z" fill="#b88a5a"/>
  <circle cx="${w * .32}" cy="${h * .36}" r="${w * .06}" fill="#b88a5a"/><circle cx="${w * .68}" cy="${h * .36}" r="${w * .06}" fill="#b88a5a"/>
  <circle cx="${w * .42}" cy="${h * .5}" r="2.5" fill="${INK}"/><circle cx="${w * .58}" cy="${h * .5}" r="2.5" fill="${INK}"/>
  <rect x="${w * .46}" y="${h * .6}" width="${w * .08}" height="${h * .07}" fill="#fbf6ec"/>`, 3.5);
}
export function hayBale(w, h) {
  return D(w, h, `<rect x="${w * .04}" y="${h * .2}" width="${w * .92}" height="${h * .76}" rx="${h * .12}" fill="#e6c25e"/>
  <path d="M${w * .3},${h * .2} l0,${h * .76} M${w * .7},${h * .2} l0,${h * .76}" stroke="#a8782f" stroke-width="3"/>
  <path d="M${w * .1},${h * .45} l${w * .1},-${h * .05} M${w * .45},${h * .6} l${w * .12},${h * .04} M${w * .78},${h * .4} l${w * .1},${h * .05}" stroke="#b78d3a" stroke-width="2"/>`, 3.5);
}
export function signPost(w, h, t = 'MT') {
  return D(w, h, `<rect x="${w * .42}" y="${h * .3}" width="${w * .16}" height="${h * .68}" fill="#8a5a3b"/>
  <path d="M${w * .06},${h * .08} L${w * .8},${h * .08} L${w * .96},${h * .22} L${w * .8},${h * .36} L${w * .06},${h * .36} Z" fill="#c99a62"/>
  <text class="t" x="${w * .46}" y="${h * .29}" font-size="${h * .2}" font-weight="700" text-anchor="middle">${t}</text>`, 3);
}
export function blob(w, h, lines, col = '#3f5a48') {
  return D(w, h, `<path d="M${w * .1},${h * .3} C${w * .1},${h * .02} ${w * .6},${h * .02} ${w * .85},${h * .12} C${w * .99},${h * .2} ${w * .98},${h * .62} ${w * .85},${h * .78} C${w * .7},${h * .98} ${w * .2},${h * .96} ${w * .1},${h * .76} C${w * .02},${h * .6} ${w * .06},${h * .45} ${w * .1},${h * .3} Z" fill="${col}"/>
  ${lines.map((l, i) => `<text class="t" x="${w * .5}" y="${h * (.42 + i * .26)}" font-size="${h * .26}" font-weight="700" text-anchor="middle" style="fill:${l.c || '#fbf6ec'}">${l.t}</text>`).join('')}`, 4);
}

// ---------------- moving things ----------------
export function bisonBody(w, h) {
  return D(w, h, `<path d="M${w * .96},${h * .55} C${w * .98},${h * .3} ${w * .8},${h * .22} ${w * .62},${h * .26} C${w * .5},${h * .08} ${w * .26},${h * .04} ${w * .18},${h * .22} C${w * .06},${h * .3} ${w * .02},${h * .5} ${w * .06},${h * .66} C${w * .1},${h * .74} ${w * .2},${h * .74} ${w * .26},${h * .7} C${w * .4},${h * .8} ${w * .78},${h * .8} ${w * .96},${h * .55} Z" fill="#6a4a36"/>
  <path d="M${w * .18},${h * .22} C${w * .26},${h * .06} ${w * .48},${h * .08} ${w * .6},${h * .26} C${w * .5},${h * .52} ${w * .3},${h * .6} ${w * .16},${h * .5} Z" fill="#4a3226"/>
  <path d="M${w * .06},${h * .3} C${w * .0},${h * .5} ${w * .02},${h * .66} ${w * .1},${h * .72} C${w * .2},${h * .68} ${w * .22},${h * .5} ${w * .16},${h * .3} Z" fill="#3b2a22"/>
  <path d="M${w * .12},${h * .3} q-${w * .06},-${h * .1} -${w * .02},-${h * .16}" stroke="#e8dcc4" stroke-width="5" fill="none"/>
  <circle cx="${w * .09}" cy="${h * .44}" r="2.6" fill="#fbf6ec"/>
  <path d="M${w * .96},${h * .5} q${w * .03},${h * .1} 0,${h * .2}" stroke="${INK}" stroke-width="4" fill="none"/>`, 5);
}
export function bisonLeg(w, h) { // joint at the top, hoof at the bottom
  return D(w, h, `<path d="M${w * .26},${h * .02} L${w * .74},${h * .02} L${w * .62},${h * .9} L${w * .36},${h * .9} Z" fill="#4a3226"/>
  <rect x="${w * .32}" y="${h * .86}" width="${w * .34}" height="${h * .12}" fill="#2b2420"/>`, 4);
}
export function dog(w, h) {
  return D(w, h, `<path d="M${w * .2},${h * .95} C${w * .1},${h * .6} ${w * .3},${h * .42} ${w * .5},${h * .45} C${w * .76},${h * .48} ${w * .86},${h * .7} ${w * .8},${h * .95} Z" fill="#2f2b2c"/>
  <path d="M${w * .38},${h * .95} C${w * .38},${h * .7} ${w * .62},${h * .7} ${w * .62},${h * .95} Z" fill="#fbf6ec"/>
  <circle cx="${w * .5}" cy="${h * .32}" r="${w * .22}" fill="#2f2b2c"/>
  <path d="M${w * .44},${h * .22} L${w * .5},${h * .5} L${w * .56},${h * .22} Z" fill="#fbf6ec"/>
  <path d="M${w * .3},${h * .2} L${w * .26},${h * .04} L${w * .4},${h * .14} Z M${w * .7},${h * .2} L${w * .74},${h * .04} L${w * .6},${h * .14} Z" fill="#2f2b2c"/>
  <circle cx="${w * .42}" cy="${h * .3}" r="2.4" fill="#fbf6ec"/><circle cx="${w * .58}" cy="${h * .3}" r="2.4" fill="#fbf6ec"/>
  <ellipse cx="${w * .5}" cy="${h * .45}" rx="3.5" ry="2.5" fill="${INK}"/>
  <path d="M${w * .8},${h * .8} q${w * .16},-${h * .1} ${w * .12},-${h * .3}" stroke="#2f2b2c" stroke-width="7" fill="none"/>`, 3.5);
}
export function guitar(w, h) { // standing acoustic guitar for the end sheet
  const cx = w / 2;
  return D(w, h, `<rect x="${cx - w * .06}" y="${h * .1}" width="${w * .12}" height="${h * .48}" fill="#7a4a2a"/>
  ${[0, 1, 2, 3, 4, 5].map(i => `<path d="M${cx - w * .04},${h * (.16 + i * .07)} l${w * .08},0" stroke="#d9c6a0" stroke-width="2"/>`).join('')}
  <rect x="${cx - w * .1}" y="${h * .02}" width="${w * .2}" height="${h * .1}" rx="6" fill="#5a3422"/>
  <path d="M${cx},${h * .52} C${cx - w * .32},${h * .48} ${cx - w * .36},${h * .66} ${cx - w * .24},${h * .72} C${cx - w * .46},${h * .8} ${cx - w * .4},${h * .99} ${cx},${h * .98} C${cx + w * .4},${h * .99} ${cx + w * .46},${h * .8} ${cx + w * .24},${h * .72} C${cx + w * .36},${h * .66} ${cx + w * .32},${h * .48} ${cx},${h * .52} Z" fill="#e0a25c"/>
  <circle cx="${cx}" cy="${h * .73}" r="${w * .11}" fill="#3a2418"/>
  <rect x="${cx - w * .16}" y="${h * .87}" width="${w * .32}" height="${h * .03}" fill="#5a3422"/>
  ${[-2, -1, 0, 1, 2].map(i => `<path d="M${cx + i * w * .018},${h * .1} L${cx + i * w * .025},${h * .885}" stroke="#efe6d6" stroke-width="1.2"/>`).join('')}`, 5);
}
export function van(w, h) { return D(w, h, embed(vanSVG(false), w, h, 2), 6); }
export function vanWheel(w, h) { return D(w, h, wheel(w / 2, h / 2, Math.min(w, h) * .44, 6), 5); }

export { PLATFORMS };
import { cabinSVG } from '/shared/montana-art.js';
export function cabin(w, h) { return D(w, h, embed(cabinSVG(), w, h, 3), 6); }

// little bush plane (replaces the Codrops plane), flying right
export function bushPlane(w, h) {
  return D(w, h, `<path d="M${w * .08},${h * .5} C${w * .1},${h * .34} ${w * .5},${h * .3} ${w * .8},${h * .36} C${w * .95},${h * .4} ${w * .96},${h * .58} ${w * .82},${h * .62} C${w * .5},${h * .68} ${w * .14},${h * .66} ${w * .08},${h * .5} Z" fill="#f2c14e"/>
  <path d="M${w * .06},${h * .52} L${w * .02},${h * .2} L${w * .18},${h * .22} L${w * .26},${h * .42} Z" fill="#c9483b"/>
  <path d="M${w * .4},${h * .48} L${w * .3},${h * .86} L${w * .46},${h * .86} L${w * .58},${h * .5} Z" fill="#c9483b"/>
  <path d="M${w * .62},${h * .38} L${w * .78},${h * .38} L${w * .82},${h * .5} L${w * .64},${h * .5} Z" fill="#bfe3f2"/>
  <rect x="${w * .95}" y="${h * .38}" width="${w * .03}" height="${h * .26}" fill="${INK}"/>
  <text class="t" x="${w * .44}" y="${h * .6}" font-size="${h * .12}" font-weight="700" text-anchor="middle">Big Sky Air</text>`, 5);
}
// distant hill drawn on the wall for the train to run along (flat top = the track)
export function trainHill(w, h) {
  const top = 12;
  let ties = ''; for (let x = w * .17; x < w * .83; x += 22) ties += `<path d="M${x},${top - 3} l0,8" stroke="#8a6a4a" stroke-width="5"/>`;
  return D(w, h, `<path d="M0,${h} C${w * .06},${h * .45} ${w * .1},${top} ${w * .2},${top} L${w * .8},${top} C${w * .9},${top} ${w * .94},${h * .45} ${w},${h} Z" fill="#cfe0b8"/>
  <path d="M${w * .3},${h * .45} q${w * .03},-${h * .06} ${w * .06},0 M${w * .55},${h * .7} q${w * .03},-${h * .06} ${w * .06},0 M${w * .72},${h * .35} q${w * .03},-${h * .06} ${w * .06},0" stroke="#8fae7a" stroke-width="4" fill="none"/>
  ${ties}<path d="M${w * .14},${top} L${w * .86},${top}" stroke="${INK}" stroke-width="5" fill="none"/>`, 5, 2);
}
// country guy for the end sheet (replaces the standing guitar): dark "KINGS HILL" cap, blond hair,
// mustache, maroon button shirt, gold chain, jeans, boots, little guitar in hand
export function countryGuy(w, h) {
  const cx = w / 2, sh = '#8a2f3b', shD = '#6e2430', skin = '#f2c9a4', hair = '#e8c77a';
  return D(w, h, `
  <path d="M${cx - 30},${h * .9} L${cx - 26},${h * .62} L${cx + 26},${h * .62} L${cx + 30},${h * .9} Z" fill="#4f6d8f"/>
  <path d="M${cx},${h * .66} L${cx},${h * .9}" stroke="#3a5272" stroke-width="2.5"/>
  <path d="M${cx - 34},${h * .97} L${cx - 33},${h * .89} L${cx - 4},${h * .89} L${cx - 2},${h * .97} Z" fill="#6b4226"/>
  <path d="M${cx + 2},${h * .97} L${cx + 4},${h * .89} L${cx + 33},${h * .89} L${cx + 34},${h * .97} Z" fill="#6b4226"/>
  <path d="M${cx - 36},${h * .64} C${cx - 40},${h * .5} ${cx - 38},${h * .38} ${cx - 28},${h * .335} L${cx + 28},${h * .335} C${cx + 38},${h * .38} ${cx + 40},${h * .5} ${cx + 36},${h * .64} Z" fill="${sh}"/>
  <path d="M${cx - 30},${h * .35} C${cx - 52},${h * .42} ${cx - 56},${h * .5} ${cx - 50},${h * .58} L${cx - 40},${h * .57} C${cx - 42},${h * .5} ${cx - 38},${h * .45} ${cx - 30},${h * .42} Z" fill="${sh}"/>
  <path d="M${cx + 30},${h * .35} C${cx + 52},${h * .42} ${cx + 56},${h * .5} ${cx + 50},${h * .58} L${cx + 40},${h * .57} C${cx + 42},${h * .5} ${cx + 38},${h * .45} ${cx + 30},${h * .42} Z" fill="${sh}"/>
  <rect x="${cx - 24}" y="${h * .44}" width="16" height="12" fill="${shD}"/><rect x="${cx + 8}" y="${h * .44}" width="16" height="12" fill="${shD}"/>
  ${[.4, .47, .54, .61].map(y => `<circle cx="${cx}" cy="${h * y}" r="1.8" fill="#f0dcae"/>`).join('')}
  <path d="M${cx - 10},${h * .335} L${cx},${h * .37} L${cx + 10},${h * .335}" fill="${skin}"/>
  <path d="M${cx - 9},${h * .34} Q${cx},${h * .39} ${cx + 9},${h * .34}" stroke="#e2b23a" stroke-width="1.8" fill="none"/>

  <path d="M${cx - 46},${h * .56} C${cx - 44},${h * .52} ${cx - 38},${h * .49} ${cx - 32},${h * .47}" stroke="${sh}" stroke-width="11" fill="none" stroke-linecap="round"/>
  <path d="M${cx + 46},${h * .56} C${cx + 44},${h * .6} ${cx + 34},${h * .615} ${cx + 22},${h * .6}" stroke="${sh}" stroke-width="11" fill="none" stroke-linecap="round"/>
  <circle cx="${cx - 31}" cy="${h * .465}" r="6" fill="${skin}"/><circle cx="${cx + 20}" cy="${h * .6}" r="6" fill="${skin}"/>
  <rect x="${cx - 7}" y="${h * .29}" width="14" height="${h * .05}" fill="${skin}"/>
  <path d="M${cx - 27},${h * .17} C${cx - 30},${h * .26} ${cx - 20},${h * .305} ${cx},${h * .305} C${cx + 20},${h * .305} ${cx + 30},${h * .26} ${cx + 27},${h * .17} Z" fill="${skin}"/>
  <path d="M${cx - 30},${h * .2} C${cx - 33},${h * .15} ${cx - 30},${h * .12} ${cx - 25},${h * .11} L${cx - 22},${h * .2} Z M${cx + 30},${h * .2} C${cx + 33},${h * .15} ${cx + 30},${h * .12} ${cx + 25},${h * .11} L${cx + 22},${h * .2} Z" fill="${hair}"/>
  <path d="M${cx - 30},${h * .135} C${cx - 30},${h * .05} ${cx + 30},${h * .05} ${cx + 30},${h * .135} Z" fill="#2f3138"/>
  <path d="M${cx - 31},${h * .135} L${cx + 40},${h * .135} C${cx + 42},${h * .155} ${cx + 30},${h * .16} ${cx + 22},${h * .152} L${cx - 31},${h * .15} Z" fill="#26282e"/>
  <text x="${cx}" y="${h * .102}" font-size="7.5" font-weight="700" text-anchor="middle" style="fill:#e8c77a;font-family:Gaegu,cursive">KINGS HILL</text>
  <circle cx="${cx - 10}" cy="${h * .205}" r="2.6" fill="${INK}"/><circle cx="${cx + 10}" cy="${h * .205}" r="2.6" fill="${INK}"/>
  <path d="M${cx - 15},${h * .185} q5,-3 9,0 M${cx + 6},${h * .185} q5,-3 9,0" stroke="#b89048" stroke-width="2" fill="none"/>
  <path d="M${cx - 14},${h * .255} C${cx - 8},${h * .24} ${cx - 3},${h * .245} ${cx},${h * .25} C${cx + 3},${h * .245} ${cx + 8},${h * .24} ${cx + 14},${h * .255} C${cx + 8},${h * .262} ${cx + 3},${h * .258} ${cx},${h * .256} C${cx - 3},${h * .258} ${cx - 8},${h * .262} ${cx - 14},${h * .255} Z" fill="#a0703a"/>
  <path d="M${cx - 6},${h * .275} q6,${h * .018} 12,0" stroke="${INK}" stroke-width="2" fill="none"/>
  <ellipse cx="${cx - 18}" cy="${h * .235}" rx="4" ry="2.2" fill="#f0a08a"/><ellipse cx="${cx + 18}" cy="${h * .235}" rx="4" ry="2.2" fill="#f0a08a"/>`, 4);
}
import { vanSVG as _vanSVG } from '/shared/montana-art.js';
// the van's roof guitar as its own cut-out (same drawing), and the van without it, so the guitar can fly to the guy
const GUITAR_G = `<g transform="rotate(-3 107 16)"><rect x="0" y="12" width="120" height="9" rx="3" fill="#5a3b2b"/>
      <rect x="-14" y="9" width="20" height="15" rx="3" fill="#3b2a22"/>
      <ellipse cx="150" cy="16" rx="38" ry="20" fill="#d9893c"/>
      <ellipse cx="190" cy="16" rx="30" ry="17" fill="#d9893c"/>
      <circle cx="162" cy="16" r="8" fill="#3b2a22"/>
      <rect x="188" y="10" width="6" height="13" rx="1.5" fill="#3b2a22"/>
      <path d="M2,14 L191,13.6 M2,15.7 L191,15.5 M2,17.4 L191,17.4 M2,19.1 L191,19.3" stroke="#f3e6cf" stroke-width=".8"/></g>`;
export function guitarOnly(w, h) {
  return D(w, h, `<g transform="translate(${w / 2 - 107 * (w / 250)} ${h / 2 - 16 * (w / 250)}) scale(${w / 250})">${GUITAR_G}</g>`, 6);
}
export function vanNoGuitar(w, h) {
  return D(w, h, embed(_vanSVG(false).replace(/<!-- guitar lying on the rack -->\s*<g[\s\S]*?<\/g>/, ''), w, h, 2), 6);
}
export function musicNote(w, h) {
  return D(w, h, `<path d="M${w * .32},${h * .78} L${w * .32},${h * .14} L${w * .82},${h * .04} L${w * .82},${h * .66}" stroke="${INK}" stroke-width="${w * .07}" fill="none"/>
  <path d="M${w * .32},${h * .14} L${w * .82},${h * .04} L${w * .82},${h * .18} L${w * .32},${h * .28} Z" fill="${INK}"/>
  <ellipse cx="${w * .22}" cy="${h * .8}" rx="${w * .16}" ry="${h * .12}" fill="#f2c14e"/><ellipse cx="${w * .72}" cy="${h * .7}" rx="${w * .16}" ry="${h * .12}" fill="#f2c14e"/>`, 4);
}
