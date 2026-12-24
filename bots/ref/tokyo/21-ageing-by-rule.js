/*
Ageing by rule (2126)

Moss on what faces up, rust in runs down what stands, cracks; from height, slope and place alone. Also: bump from a height, and the sway of grass.

Cut from files/assets/index-Dcaex0-I.js (byte offset +length, name in the bundle = name given here):
   140637 +2726   ic   = ageSurface
   143363 +151    ac   = bumpFromHeight
   143514 +258    oc   = grassSway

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

// ---- ageSurface (ic, byte 140637)
function ageSurface(e, t, n, r, i, a, o, s) {
  let c = abs(normalWorldGeometry).toVar(),
    l = select(c.x.greaterThan(0.7), vec2(e.z, e.y.negate()), vec2(e.x, e.y.negate())),
    u = select(c.y.greaterThan(0.68), e.xz, l).toVar(),
    d = texture(i.erosion, u.mul(0.143)).r.toVar(),
    f = texture(i.erosion, u.mul(0.851)).rgb.toVar(),
    p = texture(i.erosion, u.mul(vec2(2.64, 0.149))).r.toVar(),
    m = texture(a, u.mul(0.7)).r.toVar(),
    h = texture(i.moss, u.mul(0.39)).rgb.mul(vec3(1.08, 1.77, 0.94)),
    g = vec3(0.098, 0.233, 0.019).mul(float(0.26).add(f.r.mul(0.85)).add(m.mul(2.24))),
    _ = mix(h, g, 0.43).toVar(),
    v = d.mul(0.58).add(f.r.mul(0.35)).add(p.mul(0.26)).add(f.b.mul(0.076)).add(0.052).add(m.mul(0.63)).toVar(),
    y = texture(i.erosion, u.mul(0.151)).g.toVar(),
    b = t.toVar(),
    x = smoothstep(0.08, 0.52, r).toVar(),
    S = smoothstep(0.77, 1.08, v.add(x.mul(0.078))).toVar();
  if (o) {
    let a = abs(e.x),
      o = smoothstep(0.21, 1.23, min(a, abs(a.sub(3.86)))).oneMinus(),
      s = puddleAt(i.bank, u).toVar(),
      c = smoothstep(0.015, 0.35, abs(s)).oneMinus(),
      l = d.mul(0.57).add(f.r.mul(0.46)).add(m.mul(0.69)).add(o.mul(0.29)).add(c.mul(0.31)),
      p = smoothstep(0.623, 0.851, l),
      h = texture(i.litter, u.mul(0.364)).rgb,
      g = mix(_, h, smoothstep(0.7, 0.95, d).mul(0.47)),
      v = smoothstep(-0.022, 0.091, s),
      x = mix(b.mul(1.27).mul(float(0.57).add(f.r)), g, p.mul(float(1).sub(v.mul(0.81))))
        .mul(float(1).sub(y.mul(0.81)))
        .toVar(),
      C = m
        .mul(0.002)
        .add(f.r.mul(0.0014))
        .add(S.mul(85e-5))
        .sub(y.mul(0.002))
        .add(p.mul(0.006))
        .add(dot(x, vec3(0.3, 0.62, 0.08)).mul(0.006))
        .sub(y.mul(0.009))
        .mul(float(1).sub(v.mul(0.7)));
    return (r.mulAssign(float(0.24).mul(S.oneMinus())), n.assign(0.9), t.assign(x), C);
  }
  let C = abs(e.y),
    w = step(0.68, c.y),
    T = smoothstep(0.05, 0.89, C).oneMinus(),
    E = texture(i.oxide, u.mul(vec2(0.445, 0.42))).rgb.toVar(),
    D = smoothstep(0.47, 0.99, v),
    O = mix(b, vec3(dot(b, vec3(0.26, 0.6, 0.14))), 0.43),
    k = pow(max(O, vec3(0.001)), vec3(0.84))
      .mul(vec3(0.89, 0.93, 0.887))
      .toVar(),
    ee = clamp(float(0.07).add(x.mul(0.84)).add(step(2.8, e.y).mul(0.26)), 0, 0.89).toVar();
  s && (S.mulAssign(0.47), ee.assign(0.3), k.mulAssign(1.14));
  let te = mix(vec3(0.115, 0.124, 0.103).mul(m.mul(4).add(0.5)), E, ee),
    ne = mix(k, te, S.mul(0.94)).mul(clamp(float(0.89).add(m.mul(0.22)).add(f.r.mul(0.26)).sub(D.mul(0.35)).sub(y.mul(0.25)), 0.14, 1.05)),
    re = smoothstep(0.92, 1.21, v.add(T.mul(0.348)).add(w.mul(0.141))),
    ie = mix(ne, _, re.mul(0.94)).toVar(),
    ae = abs(e.x),
    A = min(ae.sub(4.25), float(8.35).sub(ae)),
    oe = smoothstep(0.002, 0.03, A);
  If(oe.greaterThan(0).and(e.y.lessThan(-1.07)), () => {
    let t = abs(ae.sub(5.99)),
      n = abs(t.sub(0.5675)).lessThan(0.083).and(e.y.greaterThan(-1.27)),
      r = vec3(0).toVar();
    (If(n, () => {
      let e = mix(vec3(0.17, 0.062, 0.019), vec3(0.51, 0.24, 0.078), f.r.mul(0.66).add(f.b.mul(0.24)));
      r.assign(mix(e, E, 0.48).mul(float(0.74).add(m).add(d.mul(0.24))));
    }).Else(() => {
      let n = smoothstep(0.54, 0.87, f.r.mul(0.66).add(d.mul(0.41)).add(m.mul(0.22))),
        i = step(abs(fract(e.z.div(0.625)).sub(0.5)), 0.199).mul(step(t, 1.045)),
        a = b.mul(vec3(1.47, 1.34, 1.14)),
        o = mix(b.mul(vec3(1.37, 1.01, 0.76)), E, 0.18).mul(float(0.58).add(p.mul(0.66)).add(f.b.mul(0.16)));
      r.assign(mix(mix(a, o, i), _.mul(vec3(0.84, 1.17, 0.71)), n.mul(0.72)));
    }),
      ie.assign(mix(ie, r, oe)));
  });
  let se = m.mul(0.002).add(f.r.mul(0.0014)).add(S.mul(85e-5)).sub(y.mul(0.002));
  return (
    r.mulAssign(float(0.24).mul(S.oneMinus())),
    n.assign(clamp(float(0.66).add(f.r.mul(0.27)).sub(x.mul(0.14)), 0.47, 1)),
    t.assign(ie),
    se
  );
}

// ---- bumpFromHeight (ac, byte 143363)
function bumpFromHeight(e, t) {
  let n = dFdx(positionView),
    r = dFdy(positionView),
    i = cross(r, e),
    a = cross(e, n),
    o = dot(n, i),
    s = sign(o).mul(i.mul(dFdx(t)).add(a.mul(dFdy(t))));
  return normalize(e.sub(s.div(max(abs(o), 1e-6))));
}

// ---- grassSway (oc, byte 143514)
function grassSway() {
  let e = fract(uv().y.mul(2)),
    t = sin(positionLocal.x.mul(2.48).add(positionLocal.z.mul(1.76)).add(breezeTime.mul(2.3))),
    n = sin(positionLocal.z.mul(4.61).sub(breezeTime.mul(4.1)));
  return positionLocal.add(
    vec3(
      e.mul(t.mul(0.014).add(n.mul(0.008))),
      e.mul(t.mul(0.006)),
      e.mul(0.012).mul(cos(positionLocal.x.add(positionLocal.z).add(breezeTime.mul(2)))),
    ),
  );
}
