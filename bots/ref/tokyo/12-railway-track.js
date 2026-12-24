/*
Track: ballast, rails, sleepers, loose stones, trough

The numbers are metres. Rails are seven stacked boxes 360 m long, polished strip on top; sleepers every 0.625 m; ballast bed is a photo at 3 m a tile with a lumpy surface, shoulders at 0.3, and merged loose stones over it.

Cut from files/assets/index-Dcaex0-I.js (byte offset +length, name in the bundle = name given here):
    50674 +183    Mi,Ni,Pi,Fi,Ii,Li,Ri,zi
    50857 +158    Bi   = ballastMaterial
    51015 +345    Vi   = ballastBed
    51360 +407    Hi   = railPair
    51767 +406    Ui   = sleepers
    52173 +685    Wi   = looseStones
    52858 +726    Gi   = cableTrough
    53584 +851    Ki   = buildTrack

Shared names were given back by hand where they could be worked out; one-letter names inside functions are the
minifier's. Reference copy for study: it is not run from here.

MIT License

Copyright (c) 2026 norio

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
*/

// ---- Mi,Ni,Pi,Fi,Ii,Li,Ri,zi (Mi,Ni,Pi,Fi,Ii,Li,Ri,zi, byte 50674)
var BALLAST_BASE = plainMaterial(6314834, 0.92, 0.015),
  RUST_SIDE = plainMaterial(7226155, 0.83, 0.31),
  RUST_DARK = plainMaterial(3155233, 0.75, 0.25),
  RAIL_POLISHED = plainMaterial(0xc8c5b8, 0.22, 0.86),
  RAIL_HEAD = plainMaterial(6510409, 0.49, 0.53),
  CABLE_BLACK = plainMaterial(2170653, 0.83, 0.05),
  TROUGH_CONCRETE = plainMaterial(8486769, 0.73, 0.32),
  JUNCTION_BOX = plainMaterial(0xc89235, 0.61, 0.17);

// ---- ballastMaterial (Bi, byte 50857)
function ballastMaterial() {
  let e = photoTexture(`ballast`);
  return new MeshStandardMaterial({
    map: e,
    normalMap: photoTexture(`ballast-normal`),
    normalScale: new Vector2(1.23, 1.23),
    roughness: 0.92,
    aoMap: e,
    aoMapIntensity: 0.82,
  });
}

// ---- ballastBed (Vi, byte 51015)
function ballastBed(e, t, n, r, i, a, o, s) {
  let c = seededRandom(s),
    l = new PlaneGeometry(i, a, 9, Math.ceil(a * 1.6)),
    { position: u, uv: d } = l.attributes;
  for (let e = 0; e < d.count; e++) {
    let t = u.getX(e),
      a = u.getY(e),
      o = Math.min(0, i / 2 - 0.68 - Math.abs(t));
    (u.setZ(e, o * 0.3 + (c() - 0.5) * 0.04), d.setXY(e, (n + t) / 3, (a - r) / 3));
  }
  l.computeVertexNormals();
  let f = new Mesh(l, t);
  ((f.rotation.x = -Math.PI / 2), f.position.set(n, o, r), e.add(f));
}

// ---- railPair (Hi, byte 51360)
function railPair(e, t) {
  for (let n of [-1, 1]) {
    let r = t + n * 0.5675;
    (box(e, RAIL_HEAD, r, -1.109, 0, 0.069, 0.018, 360),
      box(e, RAIL_POLISHED, r, -1.099, 0, 0.063, 0.004, 360),
      box(e, RUST_SIDE, r, -1.131, 0, 0.064, 0.026, 360),
      box(e, RUST_SIDE, r, -1.194, 0, 0.018, 0.104, 360),
      box(e, RUST_DARK, r, -1.247, 0, 0.095, 0.019, 360),
      box(e, RUST_SIDE, r, -1.258, 0, 0.144, 0.016, 360));
    for (let t = -5; t <= 5; t++) {
      let n = 12.5 * t + 4.5;
      box(e, RAIL_HEAD, r, -1.194, n, 0.047, 0.079, 0.67);
      for (let t = -2; t <= 2; t++) rod(e, RUST_DARK, r - 0.036, -1.19, n + t * 0.128, r + 0.036, -1.19, n + t * 0.128, 0.019, 6);
    }
  }
}

// ---- sleepers (Ui, byte 51767)
function sleepers(e, t) {
  let n = [BALLAST_BASE, plainMaterial(7169623, 0.91, 0.04), plainMaterial(5525575, 0.95, 0.02)],
    r = seededRandom(43299);
  for (let i = -288; i < 288; i++) {
    let a = (i + 0.5) * 0.625;
    if ((box(e, n[Math.floor(r() * 3)], t, -1.365, a, 2.08, 0.16, 0.246, 0, (r() - 0.5) * 0.019), !(Math.abs(a) > 61)))
      for (let n of [-1, 1]) {
        let r = t + n * 0.5675;
        box(e, RUST_DARK, r, -1.274, a, 0.325, 0.024, 0.187);
        for (let t of [-1, 1]) {
          let n = r + t * 0.112;
          (box(e, RAIL_HEAD, n - 0.025 * t, -1.236, a, 0.093, 0.023, 0.097, 0, 0, -0.29 * t),
            rod(e, RUST_SIDE, n, -1.244, a, n, -1.207, a, 0.024, 6));
        }
      }
  }
}

// ---- looseStones (Wi, byte 52173)
function looseStones(e, t) {
  let n = seededRandom(52642),
    r = [7103062, 4801090, 8946042],
    i = new OctahedronGeometry(),
    a = i.attributes.position;
  for (let o of r) {
    let r = i.clone(),
      c = [],
      l = [];
    for (let e = 0; e < 1050; e++) {
      let e = t + (n() - 0.5) * 2.86,
        r = (n() - 0.5) * 112;
      if (Math.abs(r - Math.round(r / 0.625) * 0.625) > 0.21 && Math.abs(e - t) < 1.06) continue;
      let i = n() * 6.283,
        o = 0.017 + n() * 0.037,
        s = 0.02 + n() * 0.042,
        u = 0.014 + n() * 0.035,
        d = (n() - 0.5) * 0.025,
        f = -1.372 + n() * 0.022;
      for (let t = 0; t < a.count; t++) {
        let n = o * a.getX(t) + d * a.getY(t),
          p = s * a.getZ(t);
        (c.push(e + n * Math.cos(i) - p * Math.sin(i), f + u * a.getY(t), r + p * Math.cos(i) + n * Math.sin(i)), l.push(n, p));
      }
    }
    (r.setAttribute(`position`, new Float32BufferAttribute(c, 3)),
      r.setAttribute(`uv`, new Float32BufferAttribute(l, 2)),
      r.deleteAttribute(`normal`),
      r.computeVertexNormals(),
      e.add(new Mesh(r, plainMaterial(o, 0.91, 0.025))));
  }
}

// ---- cableTrough (Gi, byte 52858)
function cableTrough(e, t) {
  let n = 7.58 * t;
  (box(e, BALLAST_BASE, n, -1.382, 0, 0.391, 0.32, 360), box(e, TROUGH_CONCRETE, n, -1.202, 0, 0.397, 0.042, 360));
  for (let t of [-0.13, -0.04, 0.037]) rod(e, CABLE_BLACK, n + t, -1.142, -180, n + t, -1.142, 180, 0.04, 7);
  for (let r = -25; r <= 25; r++) {
    let i = r * 2.5;
    if ((box(e, RAIL_HEAD, n, -1.092, i, 0.354, 0.016, 0.038), box(e, RUST_DARK, n, -1.179, i + 0.05, 0.391, 0.009, 0.018), r % 3 == 0)) {
      let r = 7.166 * t;
      (box(e, BALLAST_BASE, r, -1.267, i, 0.314, 0.216, 0.516),
        box(e, TROUGH_CONCRETE, r, -1.11, i, 0.274, 0.164, 0.429),
        box(e, RAIL_HEAD, r, -1.028, i, 0.309, 0.031, 0.459),
        box(e, JUNCTION_BOX, r, -1.009, i, 0.144, 0.009, 0.257));
      for (let t of [-1, 1]) rod(e, CABLE_BLACK, r, -1.113, i + t * 0.191, n, -1.133, i + t * 0.854, 0.022);
    }
  }
  for (let n = -3; n <= 3; n++) {
    let r = 5.99 * t,
      i = n * 15 + 2;
    (box(e, RUST_DARK, r, -1.242, i, 0.51, 0.082, 0.451),
      box(e, JUNCTION_BOX, r, -1.189, i, 0.483, 0.049, 0.414),
      box(e, TROUGH_CONCRETE, r, -1.161, i, 0.202, 0.012, 0.158));
    for (let t of [-1, 1]) rod(e, CABLE_BLACK, r + 0.123 * t, -1.24, i, r + 0.267 * t, -1.296, i + 0.416, 0.018);
  }
}

// ---- buildTrack (Ki, byte 53584)
function buildTrack(e) {
  let t = ballastMaterial();
  for (let n of [-1, 1]) {
    let r = 5.99 * n;
    (box(e, BALLAST_BASE, 6.285 * n, -1.965, 0, 4.13, 0.57, 360),
      ballastBed(e, t, 6.285 * n, 0, 4.13, 360, -1.351, n + 142),
      box(e, BALLAST_BASE, 0, -1.965, n * 117, 8.44, 0.57, 126),
      ballastBed(e, t, 0, n * 117, 8.44, 126, -1.36, 839 + n),
      box(e, BALLAST_BASE, 0, -1.297, n * 117.36, 1.45, 0.34, 125.23));
    for (let t of [-1, 1]) {
      box(e, TROUGH_CONCRETE, t * 1.08, -1.267, n * 117.36, 0.44, 0.29, 125.23);
      for (let r = 0; r < 3; r++)
        rod(e, CABLE_BLACK, t * (1.01 + 0.106 * r), -1.095, n * 54.72, t * (1.01 + 0.106 * r), -1.095, n * 179.98, 0.05);
    }
    for (let t = 0; t < 79; t++) {
      let r = n * (55.58 + t * 1.58);
      if (
        (box(e, TROUGH_CONCRETE, 0, -1.096, r, 1.385, 0.077, 1.549),
        t % 8 == 1 && (box(e, RAIL_HEAD, 1.125, -1.03, r, 0.511, 0.046, 0.078), box(e, RAIL_HEAD, -1.125, -1.03, r, 0.511, 0.046, 0.078)),
        t % 19 == 2)
      ) {
        (box(e, RAIL_HEAD, -2.81, -1.177, r, 1.341, 0.499, 0.91),
          box(e, TROUGH_CONCRETE, -2.81, -0.38, r, 1.168, 1.143, 0.735),
          box(e, RAIL_HEAD, -2.81, 0.229, r, 1.26, 0.086, 0.847),
          box(e, RUST_DARK, -2.81, -0.38, r + n * 0.37, 0.018, 1.048, 0.021));
        for (let t of [-0.047, 0.047]) box(e, RAIL_POLISHED, -2.81 + t, -0.417, r + n * 0.385, 0.021, 0.137, 0.051);
      }
    }
    (railPair(e, r), sleepers(e, r), looseStones(e, r), cableTrough(e, n));
  }
}
