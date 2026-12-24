/*
Shapes and helpers

Rounded boxes, boxes, rods between two points, ellipsoids, materials from a colour, materials from a drawn canvas, decals, seeded random. Everything in the station is made of these.

Cut from files/assets/index-Dcaex0-I.js (byte offset +length, name in the bundle = name given here):
     2358 +13     pn   = scratchVec
     2371 +198    mn   = roundedBoxFaceUv
     2569 +1569   hn,gn,_n,vn,yn,bn,xn,Sn
     4138 +139    V    = box
     4277 +194    H    = roundedBox
     4471 +265    U    = rod
     4736 +106    Cn   = ellipsoid
     4842 +183    W    = plainMaterial
     5025 +246    G    = canvasMaterial
     5271 +10     wn   = solids
     5281 +65     Tn   = addSolid
     5346 +75     K    = seededRandom
     6918 +103    Pn,Fn,q,In
     7021 +116    J    = fill
     7137 +179    Y    = write
     7316 +92     X    = groupAt
     7408 +134    Ln   = decal
     7542 +90     Rn,zn,Bn,Vn
     7632 +152    Hn   = drawStationCode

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

// ---- scratchVec (pn, byte 2358)
var scratchVec = new Vector3();

// ---- roundedBoxFaceUv (mn, byte 2371)
function roundedBoxFaceUv(e, t, n, r, i, a) {
  let o = (2 * Math.PI * i) / 4,
    s = Math.max(a - 2 * i, 0),
    c = Math.PI / 4;
  (scratchVec.copy(t), (scratchVec[r] = 0), scratchVec.normalize());
  let l = (0.5 * o) / (o + s),
    u = 1 - scratchVec.angleTo(e) / c;
  return Math.sign(scratchVec[n]) === 1 ? u * l : s / (o + s) + l + l * (1 - u);
}

// ---- hn,gn,_n,vn,yn,bn,xn,Sn (hn,gn,_n,vn,yn,bn,xn,Sn, byte 2569)
var RoundedBoxGeometry = class e extends BoxGeometry {
    constructor(e = 1, t = 1, n = 1, r = 2, i = 0.1) {
      let a = r * 2 + 1;
      if (
        ((i = Math.min(e / 2, t / 2, n / 2, i)),
        super(1, 1, 1, a, a, a),
        (this.type = `RoundedBoxGeometry`),
        (this.parameters = { width: e, height: t, depth: n, segments: r, radius: i }),
        a === 1)
      )
        return;
      let o = this.toNonIndexed();
      ((this.index = null),
        (this.attributes.position = o.attributes.position),
        (this.attributes.normal = o.attributes.normal),
        (this.attributes.uv = o.attributes.uv));
      let s = new Vector3(),
        c = new Vector3(),
        l = new Vector3(e, t, n).divideScalar(2).subScalar(i),
        u = this.attributes.position.array,
        f = this.attributes.normal.array,
        p = this.attributes.uv.array,
        m = u.length / 6,
        h = new Vector3(),
        g = 0.5 / a;
      for (let r = 0, a = 0; r < u.length; r += 3, a += 2)
        switch (
          (s.fromArray(u, r),
          c.copy(s),
          (c.x -= Math.sign(c.x) * g),
          (c.y -= Math.sign(c.y) * g),
          (c.z -= Math.sign(c.z) * g),
          c.normalize(),
          (u[r + 0] = l.x * Math.sign(s.x) + c.x * i),
          (u[r + 1] = l.y * Math.sign(s.y) + c.y * i),
          (u[r + 2] = l.z * Math.sign(s.z) + c.z * i),
          (f[r + 0] = c.x),
          (f[r + 1] = c.y),
          (f[r + 2] = c.z),
          Math.floor(r / m))
        ) {
          case 0:
            (h.set(1, 0, 0), (p[a + 0] = roundedBoxFaceUv(h, c, `z`, `y`, i, n)), (p[a + 1] = 1 - roundedBoxFaceUv(h, c, `y`, `z`, i, t)));
            break;
          case 1:
            (h.set(-1, 0, 0),
              (p[a + 0] = 1 - roundedBoxFaceUv(h, c, `z`, `y`, i, n)),
              (p[a + 1] = 1 - roundedBoxFaceUv(h, c, `y`, `z`, i, t)));
            break;
          case 2:
            (h.set(0, 1, 0), (p[a + 0] = 1 - roundedBoxFaceUv(h, c, `x`, `z`, i, e)), (p[a + 1] = roundedBoxFaceUv(h, c, `z`, `x`, i, n)));
            break;
          case 3:
            (h.set(0, -1, 0),
              (p[a + 0] = 1 - roundedBoxFaceUv(h, c, `x`, `z`, i, e)),
              (p[a + 1] = 1 - roundedBoxFaceUv(h, c, `z`, `x`, i, n)));
            break;
          case 4:
            (h.set(0, 0, 1),
              (p[a + 0] = 1 - roundedBoxFaceUv(h, c, `x`, `y`, i, e)),
              (p[a + 1] = 1 - roundedBoxFaceUv(h, c, `y`, `x`, i, t)));
            break;
          case 5:
            (h.set(0, 0, -1), (p[a + 0] = roundedBoxFaceUv(h, c, `x`, `y`, i, e)), (p[a + 1] = 1 - roundedBoxFaceUv(h, c, `y`, `x`, i, t)));
        }
    }
    static fromJSON(t) {
      return new e(t.width, t.height, t.depth, t.segments, t.radius);
    }
  },
  gn = new BoxGeometry(),
  _n = new SphereGeometry(1, 12, 8),
  vn = new Map(),
  yn = new Map(),
  bn = new Vector3(0, 1, 0),
  xn = new Vector3(),
  Sn = { polygonOffset: !0, polygonOffsetUnits: -4 };

// ---- box (V, byte 4138)
function box(e, t, n, r, i, a, o, s, c = 0, l = 0, u = 0) {
  let d = new Mesh(gn, t);
  return (d.position.set(n, r, i), d.scale.set(a, o, s), d.rotation.set(c, l, u), e.add(d), d);
}

// ---- roundedBox (H, byte 4277)
function roundedBox(e, t, n, r, i, a, o, s, c, l = 0, u = 0, d = 0) {
  let f = [a, o, s, c].join(`/`);
  vn.has(f) || vn.set(f, new RoundedBoxGeometry(a, o, s, 1, c));
  let p = new Mesh(vn.get(f), t);
  return (p.position.set(n, r, i), p.rotation.set(l, u, d), e.add(p), p);
}

// ---- rod (U, byte 4471)
function rod(e, t, n, r, i, a, o, s, c, l = 8) {
  let u = `r` + l;
  vn.has(u) || vn.set(u, new CylinderGeometry(1, 1, 1, l));
  let d = new Mesh(vn.get(u), t);
  return (
    xn.set(a - n, o - r, s - i),
    d.position.set((n + a) / 2, (r + o) / 2, (i + s) / 2),
    d.scale.set(c, xn.length(), c),
    d.quaternion.setFromUnitVectors(bn, xn.normalize()),
    e.add(d),
    d
  );
}

// ---- ellipsoid (Cn, byte 4736)
function ellipsoid(e, t, n, r, i, a, o, s) {
  let c = new Mesh(_n, t);
  return (c.position.set(n, r, i), c.scale.set(a, o, s), e.add(c), c);
}

// ---- plainMaterial (W, byte 4842)
function plainMaterial(e, t = 0.65, n = 0.1, r = 0) {
  let i = [new Color(e).getHex(), t, n, r].join(`/`);
  return (
    yn.has(i) || yn.set(i, new MeshStandardMaterial({ color: e, roughness: t, metalness: n, emissive: e, emissiveIntensity: r })),
    yn.get(i)
  );
}

// ---- canvasMaterial (G, byte 5025)
function canvasMaterial(e, t, n, r = 0) {
  let i = document.createElement(`canvas`);
  ((i.width = e), (i.height = t), n(i.getContext(`2d`)));
  let a = new CanvasTexture(i);
  return (
    (a.colorSpace = SRGBColorSpace),
    (a.anisotropy = 8),
    new MeshStandardMaterial({ map: a, emissiveMap: r ? a : null, emissive: 0xffffff, emissiveIntensity: r, roughness: 0.53 })
  );
}

// ---- solids (wn, byte 5271)
var solids = [];

// ---- addSolid (Tn, byte 5281)
function addSolid(e, t, n, r, i = 4) {
  solids.push({ x: e, z: t, w: n / 2, d: r / 2, height: i });
}

// ---- seededRandom (K, byte 5346)
function seededRandom(e) {
  return () => (e = (Math.imul(e, 1664525) + 0x3c6ef35f) >>> 0) / 4294967296;
}

// ---- Pn,Fn,q,In (Pn,Fn,q,In, byte 6918)
var INK = `#121820`,
  LINE_ORANGE = `#f06415`,
  PAPER = `#fafbf3`,
  SERIF = `"Yu Mincho", "Hiragino Mincho ProN", "MS Mincho", serif`;

// ---- fill (J, byte 7021)
function fill(e, t, n, r, i, a, o = 0) {
  ((e.fillStyle = t), o === 0 ? e.fillRect(n, r, i, a) : (e.beginPath(), e.roundRect(n, r, i, a, o), e.fill()));
}

// ---- write (Y, byte 7137)
function write(e, t, n, r, i, a = INK, o = 700, s = `Arial, "BIZ UDGothic", Meiryo, sans-serif`) {
  ((e.fillStyle = a), (e.textAlign = `center`), (e.textBaseline = `middle`), (e.font = o + ` ` + i + `px ` + s), e.fillText(t, n, r));
}

// ---- groupAt (X, byte 7316)
function groupAt(e, t, n, r, i = 0) {
  let a = new Group();
  return (a.position.set(t, n, r), (a.rotation.y = i), e.add(a), a);
}

// ---- decal (Ln, byte 7408)
function decal(e, t, n, r, i, a, o, s = 0, c = 0, l = 0) {
  let u = new Mesh(new PlaneGeometry(a, o), t);
  return (u.position.set(n, r, i), u.rotation.set(c, s, l, `YXZ`), e.add(u), u);
}

// ---- Rn,zn,Bn,Vn (Rn,zn,Bn,Vn, byte 7542)
var Rn = plainMaterial(0xa9aeab, 0.41, 0.65),
  zn = plainMaterial(4803918, 0.49, 0.46),
  Bn = plainMaterial(1646110, 0.47),
  Vn = plainMaterial(0xe0ddd2, 0.44, 0.28);

// ---- drawStationCode (Hn, byte 7632)
function drawStationCode(e, t, n, r, i) {
  let a = i / 2;
  (fill(e, LINE_ORANGE, n - a, r - a, i, i, 0.15 * i),
    fill(e, PAPER, n - 0.78 * a, r - 0.78 * a, i * 0.78, i * 0.78, 0.06 * i),
    write(e, `JC`, n, r - 0.175 * i, i * 0.26),
    write(e, t, n, r + 0.155 * i, i * 0.405));
}
