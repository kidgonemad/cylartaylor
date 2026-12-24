// (c) 2026 DVERSO STUDIO S.R.L. All rights reserved. Used with permission
// (NOTICE). The desktop of the laptop on vibe2vibe.it: its menu bar, dock,
// icons, windows and what a pointer does to them. Theirs, but for the windows
// that hold Cylar's songs, covers, tour and links, the search, and the letter
// and film that are left out. (Names as their page has them.)
import * as THREE from "three";
import { Paint as v, WHITE as m, drawing as x, hex as d, letterAt as _, lines as h, short, tail as y, wide as f } from "./paint.js";
import { WALL as c, loadKit as l, sizeOf as u } from "./kit.js";
import { C as b, L as g, SONGS, SPOTIFY } from "./words.js";
const { Scene: e, Mesh: t, OrthographicCamera: r } = THREE;
const o = (e, t, n) => Math.max(t, Math.min(n, e)); // (kept between)
const a = { h: 82, cell: 56, gap: 10, end: 13, top: 11, hop: 22 };
const s = (e, t, n, r) => a.cell * r * (1 + g.motion.magnify * n * Math.cos((Math.min(1, Math.abs(e - t) / (g.motion.reach * r)) * Math.PI) / 2) ** 2); // (an icon swells under the pointer)
var S = {
    title: { face: `inter-600`, size: 14, line: 18 },
    label: { face: `inter-400`, size: 14, line: 18 },
    body: { face: `inter-400`, size: 13, line: 18 },
    strong: { face: `inter-600`, size: 13, line: 18 },
    button: { face: `inter-500`, size: 13, line: 16 },
    head: { face: `inter-700`, size: 15, line: 20 },
    mono: { face: `mono-400`, size: 11, line: 14 },
    note: { face: `inter-400`, size: 12, line: 17 },
    digits: { face: `inter-300`, size: 52, line: 56, track: -0.03 },
    unit: { face: `inter-500`, size: 10, line: 12, track: 0.1 },
    term: { face: `mono-400`, size: 13, line: 20 },
    termStrong: { face: `mono-500`, size: 13, line: 20 },
    query: { face: `inter-400`, size: 22, line: 27 },
  },
  C = { w: 104, h: 99 },
  ee = SONGS.map((e) => e.art),
  te = 140,
  ne = [
    [0, 30, 70, 0, d(`#00000073`)],
    [0, 8, 20, 0, d(`#00000040`)],
    [0, 0, 0, 1, d(`#00000080`)],
  ],
  re = [
    [0, 24, 60, 0, d(`#00000066`)],
    [0, 0, 1, 0.5, d(`#00000059`)],
  ],
  ie = [0, 10, 28, 0, d(`#00000047`)],
  ae = [
    [0, 4, 10, 0, d(`#00000059`)],
    [0, 2, 4, 0, d(`#00000059`)],
  ],
  oe = [
    [`close`, b.close],
    [`minimise`, b.minimise],
    [`zoom`, b.zoom],
  ],
  w = 13,
  se = 8,
  ce = d(`#00000040`),
  le = d(`#FFFFFF59`),
  ue = d(`#00000099`),
  de = d(`#4A4F57`),
  fe = d(`#00000024`),
  pe = 0.82,
  T = (e, t) => (t ? [e[0] * pe, e[1] * pe, e[2] * pe, e[3]] : e),
  E = (e, t) => e.held === t && e.hover === t;
function D(e, t, n) {
  let r = e.w / e.h > c,
    i = r ? 1 : e.w / e.h / c,
    a = r ? c / (e.w / e.h) : 1;
  return [0.5 + (t / e.w - 0.5) * i, 0.5 + (n / e.h - 0.5) * a];
}
function me(e) {
  e.p.wall([...D(e, 0, 0), ...D(e, e.w, e.h)], 0, 0, e.w, e.h);
}
function O(e, t, n, r, i, a, o) {
  let [s, c, l, u] = e.kit.glass,
    [d, f] = D(e, t, n),
    [p, h] = D(e, t + r, n + i);
  (e.p.picture([s + (l - s) * d, c + (u - c) * f, s + (l - s) * p, c + (u - c) * h], t, n, r, i, m, a), e.p.fill(t, n, r, i, o, a));
}
function he(e, t, n, r, i, a) {
  let o = e.kit.shades[t];
  if (o) {
    let s = i / u(t)[0],
      c = 12 * s;
    e.p.picture(o.place, n - c, r - c + o.drop * s, i + c * 2, a + c * 2);
  }
  e.p.picture(e.kit.places[t], n, r, i, a);
}
function ge(e, t, n, r, i, a, o = 1.2) {
  let s = () => e.fill(n - i / 2, r - o / 2, i, o, a, o / 2),
    c = t === `close` ? [Math.PI / 4, -Math.PI / 4] : t === `zoom` ? [0, Math.PI / 2] : [0];
  for (let t of c) e.about(n, r, t, 1, 1, s);
}
function _e(e, t, n, r) {
  (e.about(t + 3.2, n + 9.4, Math.PI / 4, 1, 1, () => e.fill(t + 0.4, n + 8.7, 5, 1.5, r, 0.75)),
    e.about(t + 7.4, n + 7.2, -Math.PI / 3.4, 1, 1, () => e.fill(t + 2.9, n + 6.45, 9, 1.5, r, 0.75)));
}
function ve(e, t, n, r, i, a, o, s, c = b.body, l = c) {
  let u = e.p,
    d = `win:${t}`;
  for (let e of ne) u.shadow(r, i, a, o, 12, e);
  (u.fill(r, i, a, o, c, 12, 0, l), u.fill(r, i, a, 40, b.titlebar, 12, 1), u.zone(d, r, i, a, o), u.zone(`${d}:bar`, r, i, a, 40));
  let f = !!e.hover?.startsWith(`${d}:light`);
  (oe.forEach(([t, a], o) => {
    let c = r + 16 + o * 21,
      l = i + 27 / 2,
      p = `${d}:light:${t}`;
    (u.fill(c, l, w, w, T(s || f ? a : de, E(e, p)), w / 2),
      u.ring(c, l, w, w, ce, 0.5, w / 2),
      u.inset(c, l, w, w, le, 1.5, 1.5, w / 2),
      f && ge(u, t, c + w / 2, l + w / 2, 7, ue),
      u.zone(p, c - se / 2, l - se / 2, 21, 21, `${g.words.window[t]}: ${n}`));
  }),
    u.text(n, r + 91, i + 11, S.title, s ? b.onDarkDim : b.idle));
}
function k(e, t, n, r, i, a = !1, o = b.toolbar, s = o) {
  e.p.fill(t, n, r, i, o, a ? 12 : 0, 2, s);
}
function ye(e, t, n, r, i) {
  for (let a of re) e.p.shadow(t, n, r, i, 14, a);
  (O(e, t, n, r, i, 14, b.glassAlert), e.p.ring(t, n, r, i, d(`#FFFFFFB2`), 1, 14));
}
function A(e, t, n, r, i, a = 8) {
  (e.p.shadow(t, n, r, i, a, ie), e.p.fill(t, n, r, i, b.popover, a), e.p.ring(t, n, r, i, fe, 1, a));
}
var be = (e, t, n, r) => e.p.fill(t, n, r, 1, d(`#0000001F`));
function j(e, t, n, r, i, a, o) {
  let s = e.hover === t,
    c = s ? b.onDark : b.ink;
  (s && e.p.fill(r, i, a, 26, b.selection, 5), o && _e(e.p, r + 9, i + 5, c), e.p.text(n, r + (o === void 0 ? 9 : 27), i + 4, S.body, c), e.p.zone(t, r, i, a, 26, n));
}
var xe = (e, t, n, r, i, a, o) => e.p.text(t, n + i / 2, r + (a - S.button.line) / 2, S.button, o, 0.5);
function Se(e, t, n, r, i, a = !1) {
  let o = e.p,
    s = Math.round(f(e.kit.type, n, S.button)) + 38,
    c = r - s,
    l = E(e, t);
  return (
    o.about(c, i, 0, 1, a ? 0.5 : 1, () => {
      (o.shadow(c, i, s, 32, 20, [0, 1, 2, 0, d(`#0000004D`)]),
        o.fill(c, i, s, 32, T(d(`#6FB4FF`), l), 20, 0, T(d(`#1F62D0`), l)),
        o.ring(c, i, s, 32, d(`#0E3E8C`), 1, 20),
        o.inset(c + 1, i + 1, s - 2, 30, d(`#FFFFFF73`), 1, 0, 19),
        xe(e, n, c, i, s, 32, b.onDark));
    }),
    o.zone(t, c, i, s, 32, n),
    s
  );
}
function M(e, t, n, r, i, a, o, s) {
  let c = e.p,
    l = E(e, t);
  (s === `accent`
    ? (c.fill(r, i, a, o, T(b.selection, l), 7), c.inset(r, i, a, o, d(`#FFFFFF40`), 1, 0, 7))
    : s === `quiet`
      ? c.fill(r, i, a, o, d(l ? `#00000029` : `#00000014`), 7)
      : (c.fill(r, i, a, o, T(de, l), 7), c.ring(r, i, a, o, b.line, 1, 7)),
    xe(e, n, r, i, a, o, s === `quiet` ? b.ink : b.onDark),
    c.zone(t, r, i, a, o, n));
}
function Ce(e, t, n, r, i, a, o) {
  let s = e.p;
  o && s.fill(i + 16, a, 72, 72, ce, 8);
  let [c, l] = u(n),
    p = i + 52 - c / 2,
    g = a + 36 - l / 2;
  if (ee.includes(n)) {
    for (let e of ae) s.shadow(p - 3, g - 3, c + 6, l + 6, 0, e);
    (s.fill(p - 3, g - 3, c + 6, l + 6, m), s.picture(e.kit.places[n], p, g, c, l));
  } else he(e, n, p, g, c, l);
  (h(e.kit.type, r, S.label, te).forEach((t, n) => {
    let r = f(e.kit.type, t, S.label),
      c = a + 78 + n * S.label.line;
    (o ? s.fill(i + 46 - r / 2, c, r + 12, 21, b.selection, 4) : s.text(t, i + 52, c + 2, S.label, d(`#000000CC`), 0.5, !0), s.text(t, i + 52, c + 1, S.label, b.onDark, 0.5));
  }),
    t && s.zone(t, i + 16, a, 72, C.h, r));
}
var N = g.words,
  we = b.line,
  P = d(`#FFFFFFE0`),
  Te = d(`#00000047`),
  Ee = d(`#FFFFFF26`),
  F = d(`#FFFFFF38`),
  De = d(`#6FB4FF`),
  Oe = 1,
  ke = 112,
  je = [
    [100, 120, 15, 0.45],
    [245, 150, 19, 0.7],
    [440, 220, 28, 1],
    [655, 150, 19, 0.7],
    [800, 120, 15, 0.45],
  ],
  Me = 880,
  Ne = [-0.45, -0.7],
  Pe = [
    [0, 13.2, 26.4, 0, d(`#00000073`)],
    [0, 6.6, 15.4, 0, d(`#00000073`)],
  ];
function Fe(e, t) {
  let n = t / Me,
    r = Math.max(96, Math.min(220, t - 96, e.h - 30 - 40 - 280));
  return e.compact ? [r + 56, r, 24 + r / 2] : [300 * n, 220 * n, 144 * n];
}
var Ie = 1.5,
  Le = 720,
  Re = 199,
  ze = { face: `inter-600`, size: 15, line: 18 },
  Be = { face: `inter-400`, size: 12, line: 15 },
  He = 269,
  Ue = 118,
  I = [400, 300];
var Kn = (e, t) => (e.compact ? 116 : t);
function L(e, t, n, r) {
  let i = Math.max(1, Math.floor((n - 28) / r)),
    a = e.items.filter((e) => e.at === t).length;
  return { each: i, count: Math.max(1, Math.ceil(a / i)) };
}
function We(e, t, n, r, i, a, o, s, c) {
  let l = t.items.filter((e) => e.at === n),
    { each: u } = L(t, n, a, s);
  (l.forEach((o, d) => {
    let f = Math.min(u, l.length - Math.floor(d / u) * u),
      p = c ? r + (a - f * s + s - C.w) / 2 : r + 50,
      m = `win:${n}:file:${o.id}`;
    Ce(e, m, o.art, o.name, p + (d % u) * s, i + 100 + Math.floor(d / u) * Ue, t.chosen.includes(m));
  }),
    Je(e, r, i, a, o, Ge(l.length, N.items)));
}
var Ge = (e, [t, n]) => `${e} ${e === 1 ? t : n}`,
  R = (e, t) => Math.min(t, e.w - g.look.margin * 2);
function Ke(e, t, n, r, i, a, o, s, c, l, u = b.onDarkDim) {
  let p = e.p,
    m = e.kit.type,
    h = o.size + 3,
    g = a + (o.line - h) / 2,
    _ = n && r;
  if (!t.value) {
    (_ && p.fill(i, g, Ie, h, b.selection), p.text(l, i, a, o, u));
    return;
  }
  let v = y(m, t.value, o, c),
    x = t.value.length - v.length,
    S = (e) => i + f(m, v.slice(0, Math.max(0, e - x)), o);
  (t.from !== t.to && p.fill(S(t.from), g, S(t.to) - S(t.from), h, d(`#2F6FE099`)), p.text(v, i, a, o, s), _ && t.from === t.to && p.fill(S(t.to), g, Ie, h, b.selection));
}
function Je(e, t, n, r, i, a) {
  (k(e, t, n + i - 29, r, 29, !0), e.p.text(a, t + r / 2, n + i - 22, S.mono, b.onDarkDim, 0.5));
}
function Ye(e, t, n, r, i) {
  (k(e, t, n + 40, r, 32), e.p.picture(e.kit.places.chevrons, t + 16, n + 40 + 8, 44, 16), e.p.text(i, t + 70, n + 40 + 9, S.mono, b.onDarkDim));
}
function Xe(e, t, n, r, i) {
  (k(e, t, n + 40, r, 42),
    e.p.picture(e.kit.places.chevrons, t + 16, n + 40 + 13, 44, 16),
    e.p.fill(t + 72, n + 40 + 8, r - 88, 26, Te, 6),
    e.p.text(i, t + 72 + (r - 88) / 2, n + 40 + 14, S.mono, b.onDark, 0.5));
}
var Ze = (e) => `${Math.floor(e / 60)}:${String(Math.floor(e % 60)).padStart(2, `0`)}`,
  Qe = (e) => e.items.find((t) => t.id === e.viewing),
  $e = {
    ...Object.fromEntries(
      [
        [`folder`, 152, () => `${N.desktop}  \u203a  ${N.apps.folder}`],
        [`covers`, 152, () => `${N.desktop}  \u203a  ${N.apps.folder}  \u203a  ${N.covers}`],
        [`trash`, 152, () => N.trash],
      ].map(([a, o, s]) => [
        a,
        {
          title: () => N.apps[a],
          size: (e, t) => [R(e, 640), He + (L(t, a, R(e, 640), Kn(e, o)).count - 1) * Ue],
          draw(e, t, n, r, i, c) {
            (Ye(e, n, r, i, s()), We(e, t, a, n, r, i, c, Kn(e, o), !0));
          },
        },
      ]),
    ),
    net: {
      title: () => N.apps.net,
      size: (e) => [R(e, 720), 145 + N.net.marks.length * (e.compact ? 41 : 47) + 28 + 29],
      lift: 23,
      draw(e, t, n, r, i, a) {
        let o = e.p,
          s = N.net,
          c = e.kit.type;
        Xe(e, n, r, i, s.address);
        let l = r + 40 + 42,
          u = i - 64;
        (o.text(s.title, n + 32, l + 28, S.head, b.onDark),
          s.marks.forEach((t, r) => {
            let q = e.compact ? 41 : 47,
              a = l + 63 + r * q,
              s = `win:net:mark:${r}`;
            (o.fill(n + 32, a - 1, u, 1, we),
              o.text(t.name, n + 32, a + (q - 19) / 2, S.strong, t.url && e.hover === s ? De : b.onDark),
              f(c, t.name, S.strong) + f(c, t.note, S.mono) + 12 <= u && o.text(t.note, n + i - 32, a + (q - 15) / 2, S.mono, b.onDarkDim, 1),
              t.url && o.zone(s, n + 32, a, u, q - 1, t.name));
          }),
          Je(e, n, r, i, a, Ge(s.marks.length, s.count)));
      },
    },
    term: {
      title: () => N.apps.term,
      size: (e) => [R(e, 600), e.compact ? 330 : 286],
      fill: [b.terminal, b.terminal],
      draw(e, t, n, r, i, a) {
        let o = e.p,
          s = S.term,
          c = f(e.kit.type, `m`, s),
          l = Math.max(8, Math.floor((i - 36) / c)),
          u = t.fields.term,
          d = `${N.term.prompt} `,
          p = d + u.value,
          m = (e, t = 0) => Array.from({ length: Math.max(1, Math.ceil((e.length + t) / l)) }, (t, n) => e.slice(n * l, (n + 1) * l)),
          h = m(p, 1),
          g = [...t.lines.flatMap((e) => m(e.text).map((t) => ({ text: t, tone: e.tone }))), ...h.map((e) => ({ text: e, tone: `plain` }))],
          _ = Math.max(0, g.length - Math.max(1, Math.floor((a - 40 - 26) / 26)));
        g.slice(_).forEach((e, t) => o.text(e.text, n + 18, r + 40 + 16 + t * 26, e.tone === `strong` ? S.termStrong : s, e.tone === `dim` ? b.onDarkDim : b.onDark));
        let v = d.length + u.to,
          y = g.length - h.length + Math.floor(v / l) - _;
        (y >= 0 && (t.focus !== `term` || t.blink) && o.fill(n + 18 + (v % l) * c, r + 40 + 18 + y * 26, 8, 16, t.focus === `term` ? b.onDark : b.idle),
          o.zone(`win:term:field`, n, r + 40, i, a - 40));
      },
    },
    cam: {
      title: () => N.apps.cam,
      size(e) {
        let t = Math.min(R(e, 480), (e.h - 30 - 110 - ke) / Oe);
        return [t, ke + t * Oe];
      },
      lift: 19.5,
      draw(e, t, n, r, i, a) {
        let o = e.p,
          s = a - ke,
          c = r + a - 72,
          l = N.cam;
        (o.photo(e.kit.places[SONGS[t.pose].large], n, r + 40, i, s, t.effect),
          t.flash > 0 && o.fill(n, r + 40, i, s, [P[0], P[1], P[2], P[3] * t.flash]),
          k(e, n, c, i, 72, !0, d(`#2F3237`), d(`#232529`)));
        let u = E(e, `win:cam:shutter`) ? 0.82 : 1;
        (o.picture(e.kit.places.shutter, n + i / 2 - 28, c + 8, 56, 56, [u, u, u, 1]),
          o.zone(`win:cam:shutter`, n + i / 2 - 28, c + 8, 56, 56, l.shutter),
          M(e, `win:cam:effects`, l.effects, n + i - 100, c + 20, 76, 32, `dark`));
      },
    },
    player: {
      title: () => N.apps.player,
      size(e) {
        let t = R(e, Me);
        return [t, 40 + Fe(e, t)[0] + (e.compact ? 182 : 222)];
      },
      fill: [d(`#1C1F24`), d(`#0E1013`)],
      draw(e, t, n, r, i) {
        let a = e.p,
          o = i / Me,
          s = r + 40,
          c = N.player,
          l = e.compact ? 16 : 40,
          u = t.track,
          d = n + i / 2,
          [f, p, m] = Fe(e, i),
          h = s + m;
        for (let [t, r, i, s] of je) {
          let c = r === 220;
          (c ? u.live : e.compact) ||
            a.about(0, 0, 0, 1, s, () => {
              let e = c ? p : r * o,
                s = (i * e) / r,
                l = c ? d : n + t * o,
                u = Math.max(1, 1.5 * o);
              (a.dashes(l - e / 2, h - e / 2, e, F, u, Math.round((Math.PI * e) / 12)), a.ring(l - s / 2, h - s / 2, s, s, F, u, s / 2));
            });
        }
        if (u.live) {
          let { turn: e, speed: n, light: r } = t.disc,
            i = p / 220;
          for (let [e, t, n, r, o] of Pe) a.shadow(d - p / 2, h - p / 2, p, p, p / 2, [e * i, t * i, n * i, r, o]);
          let [o, s] = r ? [((r.x - d) / p) * 2, ((r.y - h) / p) * 2] : Ne;
          (a.disc(d - p / 2, h - p / 2, p, e, o, s, Math.min(1, Math.abs(n) / g.player.spin)), a.zone(`win:player:turn`, d - p / 2, h - p / 2, p, p));
        }
        let _ = s + f;
        (a.text(short(e.kit.type, u.title, S.head, i - 40), d, _ + 4, S.head, b.onDark, 0.5), a.text(c.artist, d, _ + 30, S.body, b.onDarkDim, 0.5));
        let v = _ + 86,
          y = i - (l + 39) * 2,
          x = u.long ? y * Math.min(1, u.at / u.long) : 0;
        (a.about(0, 0, 0, 1, u.live ? 1 : 0.4, () => {
          (a.text(u.live ? Ze(u.at) : c.time, n + l, _ + 68, S.mono, b.onDarkDim),
            a.fill(n + l + 39, _ + 73, y, 4, Ee, 2),
            a.fill(n + l + 39, _ + 73, x, 4, b.play, 2),
            a.fill(n + l + 33 + x, _ + 69, 12, 12, b.onDark, 6),
            u.long && a.zone(`win:player:seek`, n + l + 39, _ + 61, y, 28),
            a.text(u.long ? Ze(u.long) : u.live ? c.unknown : c.time, n + i - l, _ + 68, S.mono, b.onDarkDim, 1));
        }),
          [
            [`previous`, d - 88],
            [`next`, d + 64],
          ].forEach(([t, n]) => {
            let r = E(e, `win:player:${t}`) ? 0.6 : 1;
            (a.picture(e.kit.places[t], n, v + 22, 24, 24, [1, 1, 1, r]), a.zone(`win:player:${t}`, n - 12, v + 10, 48, 48, c[t]));
          }));
        let C = E(e, `win:player:play`) ? 0.82 : 1,
          w = E(e, `win:player:out`) ? 0.7 : 1;
        (a.picture(e.kit.places[u.playing ? `pause` : `play`], d - 28, v + 6, 56, 56, [C, C, C, 1]),
          a.zone(`win:player:play`, d - 28, v + 6, 56, 56, u.playing ? c.pause : c.play),
          a.picture(e.kit.places.spotify, n + i - l - 28, v + 20, 28, 28, [1, 1, 1, w]),
          a.zone(`win:player:out`, n + i - l - 36, v + 12, 44, 44, c.out));
      },
    },
    tour: {
      title: () => N.apps.tour,
      size(e) {
        let t = e.compact ? 16 : 32,
          n = Math.min(R(e, Le), ((e.h - 30 - 110 - Re) * 16) / 9 + t * 2);
        return [n, Re + ((n - t * 2) * 9) / 16];
      },
      draw(e, t, n, r, i) {
        let a = e.p,
          o = N.tour,
          s = e.compact ? 16 : 32,
          c = n + s,
          l = r + 40 + 70,
          d = i - s * 2,
          f = (d * 9) / 16,
          p = t.near * t.near * (3 - 2 * t.near);
        (Xe(e, n, r, i, o.address),
          a.picture(e.kit.places.mapFar, c, l, d, f, m, 8),
          p && a.picture(e.kit.places.mapNear, c, l, d, f, [1, 1, 1, p], 8),
          a.zone(`win:tour:look`, c, l, d, f, t.close ? o.back : o.open),
          a.text(o.title, c, l + f + 14, ze, b.onDark),
          a.text(t.close ? o.near : o.far, c, l + f + 36, Be, b.onDarkDim));
      },
    },
    view: {
      title: (e) => Qe(e).name,
      size(e, t) {
        let [n, r] = u(Qe(t).large),
          i = Math.max(n, I[0]),
          a = Math.max(r, I[1]),
          o = Math.min(1, R(e, i) / i, (e.h - 30 - 110 - 40 - 29) / a);
        return [i * o, 40 + a * o + 29];
      },
      fill: [b.terminal, b.terminal],
      draw(e, t, n, r, i, a) {
        let o = Qe(t),
          [s, c] = u(o.large),
          l = a - 40 - 29,
          d = Math.min(i / s, l / c, s < I[0] ? 1 : 1 / 0);
        (e.p.picture(e.kit.places[o.large], n + (i - s * d) / 2, r + 40 + (l - c * d) / 2, s * d, c * d), Je(e, n, r, i, a, o.info));
      },
    },
  };
function et(e, t, n, r, i, a, o, s) {
  let c = $e[n];
  (ve(e, n, c.title(t), r, i, a, o, s, ...(c.fill ?? [])), c.draw(e, t, r, i, a, o));
}
function tt(e, t) {
  let n = e.x + e.w,
    r = e.y + e.h,
    i = [],
    a = [e.y, r, ...t.flatMap((e) => [e.y, e.y + e.h]).filter((t) => t > e.y && t < r)].sort((e, t) => e - t);
  return (
    a.forEach((r, o) => {
      let s = a[o + 1] ?? r;
      if (s <= r) return;
      let c = e.x;
      for (let e of t.filter((e) => e.y < s && e.y + e.h > r).sort((e, t) => e.x - t.x))
        (Math.min(e.x, n) > c && i.push({ x: c, y: r, w: Math.min(e.x, n) - c, h: s - r }), (c = Math.max(c, e.x + e.w)));
      c < n && i.push({ x: c, y: r, w: n - c, h: s - r });
    }),
    i
  );
}
var nt = 1 / 120;
function rt(e, t, n, r, i) {
  if (e.speed === t && !e.pull && !t) return !1;
  for (let a = n; a > 0; a -= nt) {
    let n = Math.min(nt, a);
    ((e.pull += (r * (t - e.speed) - i * e.pull) * n), (e.speed += e.pull * n), (e.turn += e.speed * n));
  }
  return (Math.abs(t - e.speed) < 0.001 && Math.abs(e.pull) < 0.001 && Object.assign(e, { speed: t, pull: 0 }), (e.turn = ((e.turn % 1) + 1) % 1), !0);
}
var z = g.words,
  it = d(`#FFFFFF59`),
  at = d(`#FFFFFF73`),
  ot = d(`#00000040`),
  st = d(`#00000024`),
  ct = d(`#11131829`),
  B = { ...S.head, line: 18 },
  V = [`folder`, `player`, `tour`, `cam`, `net`, `term`, `trash`],
  lt = { folder: `dockFolder`, cam: `dockCam`, player: `dockPlayer`, tour: `dockTour`, net: `dockNet`, term: `dockTerm`, trash: `trash` },
  { h: ut, cell: H, gap: U, end: W, top: dt, hop: ft } = a,
  pt = W * 2 + V.length * H + (V.length - 1) * U + U + 1,
  mt = 0.2;
function G(e, t) {
  let n = (e.w - g.look.margin * 2) / pt,
    r = Math.min(1, n) - Math.max(0, mt - Math.abs(1 - n)) ** 2 / (4 * mt),
    i = (e.w - pt * r) / 2,
    a = V.map((e, n) => {
      let a = i + (W + n * (H + U) + (n === V.length - 1 ? U + 1 : 0) + H / 2) * r;
      return s(t.pointer, a, t.swell, r);
    }),
    o = (W * 2 + (V.length - 1) * U + U + 1) * r + a.reduce((e, t) => e + t, 0),
    c = ut * r,
    l = (e.w - o) / 2,
    u = e.h - c - 8 - 4 * e.phone,
    d = l + W * r;
  return {
    x: l,
    y: u,
    w: o,
    h: c,
    scale: r,
    items: V.map((e, n) => {
      n === V.length - 1 && (d += (U + 1) * r);
      let i = a[n],
        o = t.hops[e] ?? 0,
        s = { item: e, size: i, x: d, y: u + (dt + H) * r - i - Math.sin(o * Math.PI) * ft * r };
      return ((d += i + U * r), s);
    }),
  };
}
function ht(e, t) {
  let n = e.p,
    r = G(e, t),
    { x: i, y: a, w: o, h: s, scale: c } = r,
    l = 20 * c;
  (n.shadow(i, a, o, s, l, [0, 10, 30, 0, d(`#0000004D`)]), O(e, i, a, o, s, l, b.glassDock), n.ring(i, a, o, s, at, 1, l), n.zone(`dock`, i, a, o, s));
  let u = r.items[V.length - 1];
  n.fill(u.x - (U + 1) * c, a + dt * c, c, H * c, ot);
  for (let { item: i, size: o, x: l, y: u } of r.items)
    (he(e, i === `trash` && t.full ? `trashFull` : lt[i], l, u, o, o),
      t.running.has(i) && n.fill(l + o / 2 - 2 * c, a + 71 * c, 4 * c, 4 * c, [b.onLight[0], b.onLight[1], b.onLight[2], 0.8], 2 * c),
      n.zone(`dock:${i}`, l - (U * c) / 2, a, o + U * c, s, z.dock[i]));
  let p = r.items.find(({ item: t }) => e.hover === `dock:${t}`);
  if (p && t.swell > 0) {
    let t = z.dock[p.item],
      r = f(e.kit.type, t, S.body) + 20,
      i = p.x + p.size / 2 - r / 2,
      a = p.y - 36;
    (A(e, i, a, r, 24, 6), n.text(t, i + r / 2, a + 3, S.body, b.ink, 0.5));
  }
}
function gt(e, t, n, r) {
  let i = e.p;
  (O(e, 0, 0, e.w, 30, 0, b.glassBar),
    i.fill(0, 29, e.w, 1, it),
    i.zone(`bar`, 0, 0, e.w, 30),
    r === `logo` && i.fill(8, 3, 42, 24, st, 5),
    i.picture(e.kit.places.logo, 20, 7, 16, 16),
    i.zone(`bar:logo`, 6, 0, 46, 30, z.logo.menu),
    i.text(t, 62, 6, S.title, b.onLight));
  let a = 1 - e.phone,
    o = 30 * e.phone,
    s = e.w - 16;
  if ((a && (s -= (i.text(n, s, 6 - o, S.label, b.onLight, 1) + 16) * a), e.phone)) {
    let t = -30 * a;
    (e.held === `bar:off` && i.fill(s - 20, 3 + t, 26, 24, st, 5),
      i.picture(e.kit.places.power, s - 14, 8 + t, 14, 14),
      i.zone(`bar:off`, s - 22, t, 30, 30, z.logo.off),
      (s -= 30 * e.phone));
  }
  ((s -= 14),
    r === `search` && i.fill(s - 6, 3, 26, 24, st, 5),
    i.picture(e.kit.places.search, s, 8, 14, 14),
    i.zone(`bar:search`, s - 8, 0, 30, 30, z.search.hint),
    a && (i.picture(e.kit.places.wifi, s - 32, 9 - o, 16, 12), i.picture(e.kit.places.battery, s - 66, 9 - o, 18, 12)));
}
function _t(e) {
  (A(e, 8, 30, 210, 73),
    e.p.zone(`menu`, 8, 30, 210, 73),
    j(e, `logo:about`, z.logo.about, 14, 36, 198),
    be(e, 17, 66, 180),
    j(e, `logo:off`, z.logo.off, 14, 71, 198));
}
function vt(e, t, n, r) {
  let i = t - 180,
    a = n - 116;
  (A(e, i, a, 180, 116), e.p.zone(`menu`, i, a, 180, 116), z.cam.modes.forEach((t, n) => j(e, `fx:${n}`, t, i + 6, a + 6 + n * 26, 168, r === n)));
}
function yt(e, t, n, l) {
  let r = e.p,
    i = Math.min(560, e.w - g.look.margin * 2),
    a = (e.w - i) / 2,
    o = e.compact ? 44 : Math.round(e.h * 0.19),
    c = t.value ? (l.length ? l.length * 40 + 12 : 50) : 0,
    s = 57 + c;
  (A(e, a, o, i, s, 14),
    r.zone(`menu`, a, o, i, s),
    r.picture(e.kit.places.lens, a + 18, o + 18.4, 19, 19),
    Ke(e, t, !0, n, a + 48.2, o + 14, S.query, b.ink, i - 68, z.search.hint, b.inkFaint),
    r.zone(`search:field`, a, o, i, 56),
    t.value && (be(e, a + 1, o + 56, i - 2), l.length || r.text(z.search.none, a + 19, o + 72, { ...S.body, line: 16 }, b.inkDim)));
  l.forEach((t, n) => {
    let s = o + 63 + n * 40,
      c = `search:go:${n}`,
      l = e.hover === c || (!e.hover?.startsWith(`search:go`) && !n);
    let [d, h] = u(t.art),
      _ = 28 / Math.max(d, h);
    (l && r.fill(a + 6, s, i - 12, 38, b.selection, 7),
      r.picture(e.kit.places[t.art], a + 18 + (28 - d * _) / 2, s + 5 + (28 - h * _) / 2, d * _, h * _, m, 3),
      r.text(t.name, a + 58, s + 10, S.strong, l ? b.onDark : b.ink),
      r.text(t.what, a + i - 20, s + 11, S.note, l ? b.onDark : b.inkDim, 1),
      r.zone(c, a + 6, s, i - 12, 38, t.name));
  });
}
var K = { w: 400, refused: 135, refusedFile: 135, about: 268 },
  bt = (e) => 1 + 2.2 * (e - 1) ** 3 + 1.2 * (e - 1) ** 2,
  xt = (e) => 1 - (1 - e) ** 3;
function St(e, t, n, r) {
  let i = e.p,
    a = z.about,
    o = n + K.w / 2;
  (e.p.picture(e.kit.places.logoBig, o - 28, r + 24, 56, 56, m, 13), a.lines.forEach((e, t) => i.text(e, o, r + 96 + t * 22, t ? S.body : S.strong, t ? b.inkSoft : b.ink, 0.5)), i.fill(n + 21, r + 202, 358, 1, ct));
  M(e, `${t}:ok`, a.ok, n + 21, r + 218, 358, 30, `accent`);
}
function Ct(e, t) {
  if (t.pop <= 0) return;
  if (t.kind === `about`) return wt(e, t, K.about, xt, (n, r) => St(e, `alert:${t.key}`, n, r));
  let r = e.p,
    i = `alert:${t.key}`,
    a = z[t.kind],
    o = h(e.kit.type, a.title.replace(`%`, t.about), B, 358),
    s = (o.length - 1) * B.line;
  wt(e, t, K[t.kind] + s, bt, (c, l) => {
    o.forEach((e, n) => r.text(e, t.x, l + 25 + n * B.line, B, b.ink, 0.5));
    let u = l + s;
    a.text.split(`\n`).forEach((e, n) => r.text(e, t.x, u + 49 + n * S.note.line, S.note, b.inkSoft, 0.5));
    M(e, `${i}:ok`, a.ok, c + 21, u + 86, 358, 30, `accent`);
  });
}
function wt(e, t, n, r, i) {
  let a = t.x - K.w / 2,
    o = t.y - n / 2,
    s = Math.min(1, (e.w - 40) / K.w);
  e.p.about(t.x, t.y, 0, s * (0.8 + 0.2 * r(t.pop)), Math.min(1, t.pop * 4), () => {
    (ye(e, a, o, K.w, n), e.p.zone(`alert:${t.key}`, a, o, K.w, n), i(a, o));
  });
}
var Tt = { face: `inter-600`, size: 14, line: 17 },
  Et = { face: `inter-400`, size: 12, line: 15 };
function Dt(e, t, n) {
  let r = e.p,
    i = z.note,
    a = 16 - 8 * e.phone,
    o = 42 - 4 * e.phone,
    s = Math.min(344, e.w - 32) * (1 - e.phone) + (e.w - a * 2) * e.phone,
    c = e.w - a - s + n.x + (1 - t) * ((s + 32) * (1 - e.phone) + Math.sign(n.x) * e.w * e.phone),
    l = o - n.y - (n.x ? 0 : (1 - t) * (o + 72) * e.phone);
  (r.shadow(c, l, s, 72, 24, [0, 10, 30, 0, d(`#0000002E`)]),
    O(e, c, l, s, 72, 24, d(`#F5F7FA9E`)),
    r.ring(c, l, s, 72, d(`#FFFFFF80`), 1, 24),
    r.zone(`note:play`, c, l, s, 72, i.play));
  let [f, p, h, g] = e.kit.places[SONGS[0].art],
    [_, v] = u(SONGS[0].art),
    y = ((1 - v / _) / 2) * (h - f),
    b = E(e, `note:play`) ? 0.82 : 1;
  (r.picture([f + y, p, h - y, g], c + 14, l + 17, 38, 38, m, 8),
    r.text(i.title, c + 62, l + 18.5, Tt, d(`#12141A`)),
    r.text(i.text, c + 62, l + 38.5, Et, d(`#00000094`)),
    r.text(i.when, c + s - 62, l + 17, Et, d(`#00000073`), 1),
    r.picture(e.kit.places.spotify, c + s - 47, l + 22, 28, 28, [b, b, b, 1]),
    e.compact ||
      (r.fill(c - 6, l - 6, 20, 20, d(`#EDF0F2`), 10),
      r.ring(c - 6, l - 6, 20, 20, d(`#0000001F`), 1, 10),
      ge(r, `close`, c + 4, l + 4, 9, d(`#00000099`), 1.4),
      r.zone(`note:close`, c - 8, l - 8, 24, 24, i.close)));
}
function Ot(e, t) {
  let n = [b.selection[0], b.selection[1], b.selection[2], 0.9];
  e.p.ring(t.x - 3, t.y - 3, t.w + 6, t.h + 6, n, 2.5, 7);
}
var q = g.motion,
  J = g.words,
  Y = g.player,
  kt = 9,
  At = 4,
  X = 8,
  jt = 100,
  Z = [13, 7],
  Mt = 40,
  Nt = [80, 24],
  Pt = d(`#FFFFFF2E`),
  Ft = d(`#FFFFFFB3`),
  Q = (e) => (e >= 1 ? 1 : 1 - 2 ** (-10 * e)),
  $ = (e, t, n) => e + (t - e) * n,
  It = (e) => String(e).padStart(2, `0`),
  Lt = (e) => (e === `view` || e === `covers` ? `folder` : e),
  Rt = (e) => (e?.startsWith(`win:`) ? e.split(`:`)[1] : null),
  zt = (e) => (e === `search:field` ? `search` : e === `win:term:field` ? `term` : null),
  Bt = (e) => !!e && (e === `menu` || /^(logo|fx|search):/.test(e)),
  Vt = { logo: `bar:logo`, search: `bar:search`, effects: `win:cam:effects` },
  Ht = (e) => (e?.startsWith(`icon:`) ? e.slice(5) : e?.split(`:`)[2] === `file` ? e.split(`:`)[3] : null),
  Ut = (e) => (e.at === `desk` ? `icon:${e.id}` : `win:${e.at}:file:${e.id}`),
  Wt = (e) => !!Ht(e),
  Gt = (e) =>
    e === `desk` ? `desk` : e === `icon:bin` || e === `dock:trash` || e?.startsWith(`win:trash`) ? `trash` : e === `icon:folder` || e?.startsWith(`win:folder`) ? `folder` : e?.startsWith(`win:covers`) ? `covers` : null,
  Kt = () => [
    { id: `bin`, name: J.trash, art: `trash`, kind: `bin`, at: `desk` },
    { id: `tour`, name: J.apps.tour, art: `tour`, kind: `app`, at: `desk` },
    { id: `folder`, name: J.folder, art: `folder`, kind: `folder`, at: `desk`, locked: !0 },
    ...SONGS.map((e, t) => ({ id: `song${t}`, name: `${e.title}.mp3`, art: `audio`, kind: `audio`, at: `folder`, locked: !0, song: t })),
    { id: `covers`, name: J.covers, art: `folder`, kind: `folder`, at: `folder`, locked: !0 },
    ...SONGS.map((e, t) => ({ id: `cover${t}`, name: e.title, art: e.art, kind: `image`, at: `covers`, locked: !0, large: e.large, info: `Out ${e.out}` })),
    ...[`star`, `heart`, `hammer`].map((e, t) => ({ id: e, name: J.doodles[t], art: e, kind: `image`, at: `trash`, large: `${e}Large`, info: `PNG` })),
  ],
  qt = class a extends e {
    kit;
    calm;
    noted;
    camera = new r(0, 1, 0, 1, -1, 1);
    onFields = () => {};
    onFocus = () => {};
    onField = () => {};
    onControls = () => {};
    onCursor = () => {};
    onOpen = () => {};
    onSeek = () => {};
    onPlay = () => {};
    onSong = () => {};
    onStep = () => {};
    onNote = () => {};
    onOff = () => {};
    touch = !1;
    paint;
    look;
    v;
    desk = {
      fields: { term: { value: ``, from: 0, to: 0 }, search: { value: ``, from: 0, to: 0 } },
      focus: null,
      blink: !0,
      items: Kt(),
      viewing: `cover0`,
      chosen: [],
      lines: [],
      effect: 0,
      pose: 0,
      near: 0,
      close: !1,
      flash: 0,
      track: { live: !0, playing: !1, at: 0, long: 0, title: SONGS[0].title },
      disc: { turn: 0, speed: 0, pull: 0, light: null },
    };
    wins = [];
    alerts = [];
    keys = 0;
    menu = null;
    come = 0;
    push = { x: 0, y: 0 };
    drag = null;
    scrub = null;
    band = null;
    ghost = null;
    pressAt = { x: 0, y: 0 };
    pointerAt = null;
    moved = !1;
    swallow = null;
    last = null;
    dockLook = { pointer: 0, swell: 0, running: new Set(), full: !1, hops: {} };
    ring = null;
    phase = 0;
    phone = null;
    clock = ``;
    dirty = !0;
    unsaid = !1;
    said = { fields: ``, controls: ``, cursor: `` };
    found = [];
    constructor(e, n, r) {
      (super(), (this.kit = e), (this.calm = n), (this.noted = r), (this.paint = new v(e.type)), (this.look = x(e.sheet, e.letters, e.wall)));
      let i = [this.paint.under, this.paint.over].map(({ geometry: e }) => new t(e, this.look.material));
      (i.forEach((e, t) => {
        ((e.frustumCulled = !1), (e.renderOrder = t), this.add(e));
      }),
        (this.v = { p: this.paint, kit: e, w: 1, h: 1, compact: !1, phone: 0, hover: null, held: null }));
      let a = J.term.first;
      this.desk.lines = [{ text: J.term.login.replace(`%`, this.date().replace(`  `, ` `)), tone: `dim` }, { text: `${J.term.prompt} ${a}`, tone: `plain` }, ...this.answer(a)];
    }
    static async load(e, t, n, r) {
      return new a(await l(t, n), e, r);
    }
    fit(e, t, n) {
      (Object.assign(this.camera, { right: e, bottom: t }), this.camera.updateProjectionMatrix(), (this.look.density.value = n));
      let r = this.v.compact;
      (Object.assign(this.v, { w: e, h: t, compact: e < g.look.compact }), this.phone === null && (this.v.phone = this.phone = +this.v.compact));
      for (let e of this.wins) r === this.v.compact ? this.keep(e) : this.place(e);
      (this.alerts.forEach((n) => {
        ((n.x = o(n.x, 0, e)), (n.y = o(n.y, 30, t)));
      }),
        (this.dirty = !0));
    }
    dispose() {
      (this.paint.dispose(), this.look.material.dispose(), this.kit.dispose());
    }
    step(e) {
      let { desk: t, dockLook: n } = this,
        r = !1,
        i = !1,
        a = (t, n, i) => (t === n ? t : ((r = !0), this.calm || i <= 0 ? n : n > t ? Math.min(n, t + e / i) : Math.max(n, t - e / i)));
      for (let e of this.wins)
        (this.keep(e),
          (e.open = a(e.open, +!!e.shown, q.open)),
          (e.zoom = a(e.zoom, +!!e.zoomed, q.zoom)),
          (e.shake = a(e.shake, 0, q.shake)));
      for (let t of this.alerts) t.wait > 0 ? ((t.wait -= e), (r = !0)) : (t.pop = a(t.pop, 1, q.pop));
      ((t.flash = a(t.flash, 0, q.flash)), (t.near = a(t.near, +t.close, q.open)), (this.come = a(this.come, +this.noted, q.open)));
      let o = Math.hypot(this.push.x, this.push.y);
      if (!this.come) this.push = { x: 0, y: 0 };
      else if (o && this.noted && !this.drag?.note) {
        let t = this.calm || o < 0.5 ? 0 : Math.exp(-q.ease * e);
        ((this.push = { x: this.push.x * t, y: this.push.y * t }), (r = !0));
      }
      let s = (this.phone = a(this.phone ?? 0, +this.v.compact, q.layout));
      ((this.v.phone = s * s * (3 - 2 * s)));
      for (let e of Object.keys(n.hops)) n.hops[e] = a(n.hops[e], 0, q.bounce);
      this.ghost?.back && ((this.ghost.back = a(this.ghost.back, 1, q.back)), this.ghost.back === 1 && (this.ghost = null));
      let c = this.v.hover?.startsWith(`dock`) && !this.touch && !this.calm && !this.v.compact ? 1 : 0;
      if (
        (n.swell !== c && ((r = !0), (n.swell = Math.abs(c - n.swell) < 0.01 ? c : $(n.swell, c, 1 - Math.exp(-q.ease * e)))),
        t.track.live && this.wins.some((e) => e.app === `player` && e.open))
      ) {
        let n = t.disc,
          r = this.pointerAt;
        if ((rt(n, t.track.playing && !this.calm ? Y.spin : 0, e, Y.stiff, Y.damp) && (i = !0), r && !n.light)) ((n.light = { ...r }), (this.dirty = !0));
        else if (r && Math.hypot(r.x - n.light.x, r.y - n.light.y) > 0.5) {
          let t = this.calm ? 1 : 1 - Math.exp(-Y.light * e);
          ((n.light = { x: $(n.light.x, r.x, t), y: $(n.light.y, r.y, t) }), (i = !0));
        }
      }
      if (t.focus) {
        this.phase = (this.phase + e) % (q.caret * 2);
        let n = this.phase < q.caret;
        n !== t.blink && ((t.blink = n), (this.dirty = !0));
      }
      let u = this.date();
      u !== this.clock && ((this.clock = u), (this.dirty = !0));
      let f = r || i || this.dirty;
      if (f) {
        (this.draw(), (r || this.dirty) && (this.unsaid = !0), (this.dirty = !1));
        let e = this.pointerAt && this.paint.hit(this.pointerAt.x, this.pointerAt.y);
        e !== this.v.hover && ((this.v.hover = e), (this.dirty = !0));
      }
      return (this.unsaid && !r && !this.drag && (this.say(), (this.unsaid = !1)), f);
    }
    date() {
      let e = new Date();
      return `${J.days[e.getDay()]} ${e.getDate()} ${J.months[e.getMonth()]}  ${It(e.getHours())}:${It(e.getMinutes())}`;
    }
    draw() {
      let { v: e, desk: t, paint: n } = this;
      (n.begin(), me(e), n.zone(`desk`, 0, 0, e.w, e.h));
      let r = t.items.some((e) => e.at === `trash`),
        i = (e) => (e.kind === `bin` && r ? `trashFull` : e.art);
      for (let n of t.items) {
        if (n.at !== `desk`) continue;
        let r = this.iconAt(n);
        Ce(e, `icon:${n.id}`, i(n), n.name, r.x, r.y, t.chosen.includes(`icon:${n.id}`));
      }
      if (this.band) {
        let [e, t, r, i] = this.band,
          a = Math.min(e, r),
          o = Math.min(t, i),
          s = Math.abs(r - e),
          c = Math.abs(i - t);
        (n.fill(a, o, s, c, Pt), n.ring(a, o, s, c, Ft, 1));
      }
      let a = this.front(),
        o = G(e, { ...this.dockLook, swell: 0 });
      for (let r of this.wins) {
        if (!r.open) continue;
        let { x: i, y: s, w: c, h: l } = this.rect(r);
        if (r.open === 1) {
          et(e, t, r.app, i, s, c, l, r === a);
          continue;
        }
        let u = o.items.find((e) => e.item === Lt(r.app)),
          d = r.open * r.open * (3 - 2 * r.open);
        n.genie(i - jt, c + 200, s - jt, u.x + u.size / 2, u.y + u.size / 2, u.size * 0.5, 1 - d, () => et(e, t, r.app, i, s, c, l, r === a));
      }
      if (
        (gt(e, a ? J.apps[a.app] : J.home, this.clock, this.menu === `effects` ? null : this.menu),
        (this.dockLook.running = new Set([`folder`, ...this.wins.filter((e) => e.shown || e.mini).map((e) => Lt(e.app))])),
        (this.dockLook.full = r),
        ht(e, this.dockLook),
        this.come && Dt(e, Q(this.come), this.push),
        this.menu === `logo`)
      )
        _t(e);
      else if (this.menu === `search`) yt(e, t.fields.search, t.blink, this.found);
      else if (this.menu === `effects`) {
        let r = n.boxOf(`win:cam:effects`);
        r && vt(e, r.x + r.w + (e.compact ? 12 : 0), r.y - 8, t.effect);
      }
      if (this.ghost) {
        let { item: t, x: r, y: a, home: o, back: s } = this.ghost,
          c = Q(s);
        n.about(0, 0, 0, 1, 0.6, () => Ce(e, ``, i(t), t.name, $(r, o.x, c), $(a, o.y, c), !1));
      }
      if (this.alerts.length) {
        n.zone(`veil`, 0, 0, e.w, e.h);
        for (let n of this.alerts) Ct(e, n);
      }
      let s = this.ring && n.boxOf(this.ring);
      (s && Ot(e, s), n.end());
    }
    say() {
      let e = this.paint,
        t = this.front(),
        r = this.alerts.length ? null : this.menu === `search` ? `search` : t?.app === `term` ? `term` : null,
        i = r && e.boxOf(r === `search` ? `search:field` : `win:${r}:field`),
        a = r && i ? [{ name: r, ...i }] : [],
        o = e.controls().filter((t) => e.hit(t.x + t.w / 2, t.y + t.h / 2) === t.id),
        s =
          zt(this.v.hover) && this.v.hover !== `win:term:field`
            ? `text`
            : this.v.hover?.startsWith(`win:net:mark`) || /:(seek|play|out|previous|next|look|turn|shutter)$/.test(this.v.hover ?? ``)
              ? `pointer`
              : `default`,
        c = { fields: JSON.stringify(a), controls: JSON.stringify(o), cursor: s };
      (c.fields !== this.said.fields && this.onFields(a),
        c.controls !== this.said.controls && this.onControls(o),
        c.cursor !== this.said.cursor && this.onCursor(s),
        (this.said = c));
    }
    front() {
      return this.wins.findLast((e) => e.shown);
    }
    size(e) {
      return $e[e.app].size(this.v, this.desk);
    }
    rect(e) {
      let [t, n] = this.size(e),
        r = Q(e.zoom),
        i = 30 + X,
        a = Math.sin(e.shake * Math.PI * At) * kt * e.shake,
        o = G(this.v, { ...this.dockLook, swell: 0 }).y - X - i;
      return { x: $(e.x - t / 2, X, r) + a, y: $(e.y - n / 2, i, r), w: $(t, this.v.w - 16, r), h: $(n, o, r) };
    }
    place(e) {
      let t = this.v,
        [n, r] = this.size(e),
        i = 30 + X + r / 2,
        a = { x: t.w / 2, y: Math.max(i, t.compact ? t.h / 2 : t.h / 2 - 30 - ($e[e.app].lift ?? 0)) },
        o = this.wins.filter((t) => t !== e && t.shown).map((e) => this.rect(e)),
        s = a,
        c = 1 / 0;
      if (o.length && !t.compact) {
        let e = X + n / 2,
          l = Math.max(e, t.w - X - n / 2),
          u = Math.max(i, G(t, { ...this.dockLook, swell: 0 }).y - X - r / 2),
          d = (e, t) =>
            o.reduce(
              (i, a) => i + Math.max(0, Math.min(e + n / 2, a.x + a.w) - Math.max(e - n / 2, a.x)) * Math.max(0, Math.min(t + r / 2, a.y + a.h) - Math.max(t - r / 2, a.y)),
              0,
            ),
          f = [a, ...Array.from({ length: Z[0] * Z[1] }, (t, n) => ({ x: $(e, l, (n % Z[0]) / (Z[0] - 1)), y: $(i, u, Math.floor(n / Z[0]) / (Z[1] - 1)) }))];
        for (let e of f) {
          let t = d(e.x, e.y) + Math.hypot(e.x - a.x, e.y - a.y) * Mt;
          t < c && ((c = t), (s = e));
        }
      }
      Object.assign(e, s);
    }
    keep(e) {
      let t = this.v,
        [n, r] = this.size(e);
      ((e.x = Math.max(n / 2, Math.min(e.x, t.w - n / 2))), (e.y = Math.max(30 + r / 2, Math.min(e.y, t.h - r / 2))));
    }
    launch(e) {
      let t = this.wins.find((t) => t.app === e) ?? { app: e, x: 0, y: 0, shown: !1, mini: !1, open: 0, zoomed: !1, zoom: 0, shake: 0 };
      (t.shown || (t.mini || this.place(t), !t.mini && !this.calm && (this.dockLook.hops[Lt(e)] = 1), Object.assign(t, { shown: !0, mini: !1 })),
        this.v.compact && (this.noted = !1),
        this.raise(t),
        this.attend(e === `term` ? `term` : null));
    }
    raise(e) {
      ((this.wins = [...this.wins.filter((t) => t !== e), e]), (this.dirty = !0));
    }
    close(e, t = !1) {
      (Object.assign(e, { shown: !1, mini: t, zoomed: t && e.zoomed }),
        this.menu === `effects` && e.app === `cam` && (this.menu = null),
        e.app === `tour` && !t && (this.desk.close = !1),
        Jt(this.desk.focus) === e.app && this.attend(null),
        (this.dirty = !0));
    }
    warn(e, t, n = this.v.w / 2, r = this.v.compact ? this.v.h / 2 : this.v.h * 0.364, i = 0) {
      this.alerts.length >= g.most || (this.alerts.push({ key: this.keys++, kind: e, about: t, x: n, y: r, pop: 0, wait: i }), this.attend(null), (this.dirty = !0));
    }
    attend(e) {
      e !== this.desk.focus && ((this.desk.focus = e), (this.phase = 0), (this.desk.blink = !0), (this.dirty = !0), this.onFocus(e));
    }
    write(e, t, n = t.length) {
      let r = (this.desk.fields[e] = { value: t, from: n, to: n });
      ((this.dirty = !0), this.onField(e, r));
    }
    input(e, t, n, r) {
      ((this.desk.fields[e] = { value: t, from: n, to: r }), e === `search` && this.find(), (this.phase = 0), (this.desk.blink = !0), (this.dirty = !0));
    }
    focused(e) {
      e !== this.desk.focus && ((this.desk.focus = e), (this.dirty = !0));
    }
    submit(e) {
      e === `search` ? this.found.length && this.act(`search:go:0`) : e === `term` && this.run();
    }
    find() {
      let e = this.desk.fields.search.value.trim().toLowerCase(),
        t = [
          ...SONGS.map((e, t) => ({ name: e.title, what: `Song`, art: e.art, go: () => (this.onSong(t), this.launch(`player`)) })),
          ...V.map((e) => ({ name: J.dock[e], what: `Desktop`, art: lt[e], go: () => this.launch(e) })),
          { name: J.covers, what: `Folder`, art: `folder`, go: () => this.launch(`covers`) },
          ...J.net.marks.map((e) => ({ name: e.name, what: `Link`, art: `dockNet`, go: () => this.onOpen(e.url) })),
        ];
      this.found = e ? t.filter((t) => t.name.toLowerCase().replace(/[\u2019']/g, ``).includes(e.replace(/[\u2019']/g, ``))).slice(0, 6) : [];
    }
    answer(e) {
      return (J.term.commands[e] ?? [J.term.unknown.replace(`%`, e)]).map((e) => ({
        text: e.replace(/^\*/, ``).replace(`%`, this.date().replace(`  `, ` `)),
        tone: e.startsWith(`*`) ? `strong` : `plain`,
      }));
    }
    run() {
      let e = this.desk,
        t = e.fields.term.value.trim();
      (e.lines.push({ text: `${J.term.prompt} ${e.fields.term.value}`, tone: `plain` }),
        t.toLowerCase() === `clear` ? (e.lines = []) : t && !this.obey(t.toLowerCase()) && e.lines.push(...this.answer(t.toLowerCase())),
        (e.lines = e.lines.slice(-200)),
        this.write(`term`, ``));
    }
    obey(e) {
      let [t, ...n] = e.split(` `),
        r = n.join(` `).replace(/[\u2019']/g, ``);
      if (t === `play`) {
        let e = SONGS.findIndex((e, t) => (r ? String(t + 1) === r || e.title.toLowerCase().replace(/[\u2019']/g, ``).startsWith(r) : !t));
        return (this.desk.lines.push({ text: e < 0 ? J.term.none.replace(`%`, r) : `playing ${SONGS[e].title}`, tone: `strong` }), e < 0 || this.onSong(e), !0);
      }
      t === `tour` ? this.launch(`tour`) : t === `links` && this.launch(`net`);
      return t === `links`;
    }
    iconAt(e) {
      let t = this.v;
      return e.x === void 0
        ? e.kind === `folder`
          ? { x: (t.w - C.w) / 2, y: (t.h - C.h) / 2 }
          : { x: $(44, 16, t.phone), y: $(70, 50 + 72 * Q(this.come), t.phone) + (e.kind === `app` ? 117 : 0) }
        : { x: e.x, y: e.y };
    }
    pointer(e, t, n) {
      let r = this.v,
        i = e === `leave` ? null : this.paint.hit(t, n);
      ((this.dockLook.pointer = t),
        (i !== r.hover || (i?.startsWith(`dock`) && t !== this.pointerAt?.x)) && (this.dirty = !0),
        (this.pointerAt = e === `leave` ? null : { x: t, y: n }),
        (r.hover = i),
        e === `down` ? this.pressed(i, t, n) : e === `move` ? this.dragged(t, n) : e === `up` ? this.released(i, t) : this.drag || (r.held = null));
    }
    pressed(e, t, n) {
      let r = this.v,
        i = this.desk;
      ((r.held = e),
        (this.pressAt = { x: t, y: n }),
        (this.moved = !1),
        (this.ring = null),
        (this.swallow = null),
        (this.dirty = !0),
        this.menu && !Bt(e) && (e === Vt[this.menu] && (this.swallow = e), this.shut()));
      let a = Rt(e),
        o = a && this.wins.find((e) => e.app === a);
      (o && (this.raise(o), e === `win:${a}:bar` && !o.zoomed && (this.drag = { win: o, dx: t - o.x, dy: n - o.y })),
        e === `win:player:seek` && ((this.drag = { seek: !0, dx: 0, dy: 0 }), this.scrubTo(t)),
        e === `note:play` && r.compact && (this.drag = { note: !0, dx: t, dy: n }));
      let s = i.items.find((t) => t.id === Ht(e));
      if (s) {
        let r = this.paint.boxOf(e),
          a = { x: r.x - 16, y: r.y };
        ((i.chosen = [e]), (this.drag = { item: s, home: a, dx: t - a.x, dy: n - a.y }));
      } else (e === `desk` || e === `win:${a}`) && (i.chosen = []);
      (e === `desk` && (this.drag = { band: !0, dx: t, dy: n }), Bt(e) || this.attend(zt(e) ?? (a && Jt(i.focus) === a ? i.focus : null)));
    }
    dragged(e, t) {
      let n = this.drag;
      if (n) {
        if (n.seek) return this.scrubTo(e);
        (!this.moved && Math.hypot(e - this.pressAt.x, t - this.pressAt.y) < q.slop) ||
          ((this.moved = !0),
          (this.dirty = !0),
          n.note
            ? ((n.aside ??= Math.abs(e - n.dx) > Math.abs(t - n.dy)), (this.push = n.aside ? { x: e - n.dx, y: 0 } : { x: 0, y: Math.max(0, n.dy - t) }))
            : n.win
              ? (Object.assign(n.win, { x: e - n.dx, y: t - n.dy }), this.keep(n.win))
              : n.band
                ? ((this.band = [n.dx, n.dy, e, t]),
                  (this.desk.chosen = this.desk.items
                    .filter((r) => {
                      let i = this.iconAt(r);
                      return r.at === `desk` && Math.min(n.dx, e) < i.x + C.w - 16 && Math.max(n.dx, e) > i.x + 16 && Math.min(n.dy, t) < i.y + C.h && Math.max(n.dy, t) > i.y;
                    })
                    .map(Ut)))
                : (this.ghost = { item: n.item, home: n.home, x: e - n.dx, y: t - n.dy, back: 0 }));
      }
    }
    released(e, t) {
      let n = this.v,
        r = n.held,
        i = this.drag;
      if (((n.held = null), (this.drag = null), (this.band = null), (this.dirty = !0), i?.seek)) {
        (this.onSeek(this.scrub), (this.scrub = null));
        return;
      }
      if (i && this.moved) {
        i.item ? this.drop(i.item, e) : i.note && (Math.abs(this.push.x) > Nt[0] || this.push.y > Nt[1]) && this.act(`note:close`);
        return;
      }
      if (!r || e !== r || r === this.swallow) return;
      let a = zt(e);
      if (a && a !== `term`) {
        let n = this.paint.boxOf(e),
          r = this.desk.fields[a];
        this.write(a, r.value, _(this.kit.type, r.value, S.query, t - n.x - 48.2));
      }
      if (Wt(e) && !this.touch) {
        let t = performance.now(),
          n = this.last?.id === e && t - this.last.at < q.double * 1e3;
        if (((this.last = n ? null : { id: e, at: t }), !n)) return;
      }
      this.act(e);
    }
    drop(e, t) {
      let n = this.ghost,
        r = this.v,
        i = this.desk,
        a = Gt(t),
        s = e.id === `folder` || e.id === `covers` || (e.kind !== `audio` && e.kind !== `image`),
        c = a === `trash` && e.locked;
      (c && this.warn(e.kind === `folder` ? `refused` : `refusedFile`, e.name),
        !a || c || (s && a !== `desk`) || (a !== `desk` && a === e.at)
          ? ((n.back = 1e-4), this.calm && (this.ghost = null))
          : (Object.assign(e, a === `desk` ? { at: a, x: o(n.x, -C.w / 2, r.w - C.w / 2), y: o(n.y, 30, r.h - C.h) } : { at: a, x: void 0, y: void 0 }),
            (i.items = [...i.items.filter((t) => t !== e), e]),
            (i.chosen = [Ut(e)]),
            (this.ghost = null)));
    }
    openItem(e) {
      if (e.kind === `folder`) this.launch(e.id);
      else if (e.kind === `bin`) this.launch(`trash`);
      else if (e.kind === `app`) this.launch(e.id);
      else if (e.kind === `audio`) {
        (this.onSong(e.song), this.launch(`player`));
      } else ((this.desk.viewing = e.id), this.launch(`view`));
    }
    scrubTo(e) {
      let t = this.paint.boxOf(`win:player:seek`);
      ((this.desk.track.at = this.scrub = o((e - t.x) / t.w, 0, 1) * this.desk.track.long), (this.dirty = !0));
    }
    listen(e) {
      e !== this.desk.track.playing && ((this.desk.track.playing = e), this.onPlay(e));
    }
    heard(e, t, n, r) {
      (Object.assign(this.desk.track, { at: this.scrub ?? e, long: t, playing: n, title: r }), (this.dirty = !0));
    }
    shut() {
      (this.menu === `search` && this.attend(null), (this.menu = null), (this.dirty = !0));
    }
    open(e) {
      ((this.menu = e), (this.dirty = !0), e === `search` && (this.write(`search`, ``), (this.found = []), this.attend(`search`)));
    }
    act(e) {
      let [t, n, r, i] = e.split(`:`),
        a = this.desk;
      this.dirty = !0;
      let o = a.items.find((t) => t.id === Ht(e));
      if (o) return this.openItem(o);
      if (t === `dock`) return this.launch(n);
      if (t === `bar` && n === `off`) return (this.shut(), this.onOff());
      if (t === `bar`) return this.menu === n ? this.shut() : this.open(n);
      if (t === `logo`) {
        (this.shut(),
          n === `about` && !this.alerts.some((e) => e.kind === `about`)
            ? this.warn(`about`, ``, this.v.w / 2, this.v.h * 0.47)
            : n === `off` && this.onOff());
        return;
      }
      if (t === `search`) return this.found[r] && ((n = this.found[r]), this.shut(), n.go());
      if (t === `note`) return n === `play` ? this.onOpen(SPOTIFY.url) : ((this.noted = !1), this.onNote());
      if (t === `fx`) return ((a.effect = Number(n)), this.shut());
      if (t === `alert`) {
        let e = this.alerts.find((e) => e.key === Number(n));
        if (!e) return;
        this.alerts = this.alerts.filter((t) => t !== e);
        return;
      }
      if (t !== `win`) return;
      let s = this.wins.find((e) => e.app === n);
      s &&
        (r === `light`
          ? i === `zoom`
            ? (s.zoomed = !s.zoomed)
            : this.close(s, i === `minimise`)
          : r === `look`
            ? (a.close = !a.close)
            : r === `play` || r === `turn`
              ? this.listen(!a.track.playing)
              : r === `previous` || r === `next`
                ? this.onStep(r === `next` ? 1 : -1)
                : r === `out`
                  ? this.onOpen(SPOTIFY.url)
                        : r === `shutter`
                          ? ((a.pose = (a.pose + 1) % SONGS.length), (a.flash = +!this.calm))
                          : r === `effects`
                            ? this.open(`effects`)
                            : r === `mark` && this.onOpen(J.net.marks[Number(i)].url));
    }
    key(e) {
      let t = this.alerts.at(-1);
      if (e === `Escape` && this.menu) this.shut();
      else if ((e === `Escape` || e === `Enter`) && t) this.act(`alert:${t.key}:ok`);
      else return !1;
      return !0;
    }
    mark(e) {
      ((this.ring = e), (this.dirty = !0));
    }
  };
function Jt(e) {
  return e === `term` ? e : null;
}
export { qt as VibeOs };
