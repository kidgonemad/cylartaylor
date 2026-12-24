/*
The train

Twelve cars of 20 m from boxes, merged by material.

Cut from files/assets/index-Dcaex0-I.js (byte offset +length, name in the bundle = name given here):
   575095 +332    yd,bd,xd,Sd,Cd,wd,Td,Ed,Dd,Od,kd,Ad
   575427 +650    jd   = trainPrints
   576077 +695    Md   = bogies
   576772 +2104   Nd   = trainCar
   578876 +661    Pd   = trainCab
   579537 +310    Fd   = buildTrain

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

// ---- yd,bd,xd,Sd,Cd,wd,Td,Ed,Dd,Od,kd,Ad (yd,bd,xd,Sd,Cd,wd,Td,Ed,Dd,Od,kd,Ad, byte 575095)
var yd = plainMaterial(0xc1c4c1, 0.39, 0.57),
  bd = plainMaterial(8291716, 0.42, 0.7),
  xd = plainMaterial(0xced3cf, 0.29, 0.76),
  Sd = plainMaterial(1777954, 0.49, 0.2),
  Cd = plainMaterial(0xe3e1d4, 0.38, 0.24),
  wd = plainMaterial(8475720, 0.76, 0),
  Td = plainMaterial(0xdf5412, 0.44, 0.24),
  Ed = plainMaterial(3421494, 0.59, 0.54),
  Dd = plainMaterial(0xfff6df, 0.46, 0.07, 1.67),
  Od = plainMaterial(2306616, 0.16, 0.55),
  kd = new MeshStandardMaterial({ color: 1718075, roughness: 0.12, metalness: 0.33, transparent: !0, opacity: 0.56, depthWrite: !1 }),
  Ad = 12;

// ---- trainPrints (jd, byte 575427)
function trainPrints() {
  return {
    destination: canvasMaterial(
      800,
      140,
      (e) => {
        (fill(e, `#0b1010`, 0, 0, 800, 140),
          fill(e, `#ce4611`, 11, 10, 284, 120),
          write(e, `快 速`, 152, 62, 75, `white`),
          write(e, `Rapid`, 151, 112, 30, `white`),
          write(e, `東　京`, 550, 58, 85, `#fff2c9`),
          write(e, `Tokyo`, 544, 114, 38, `#ffedcc`));
        for (let t = 0; t < 800; t += 4) fill(e, `#0403028c`, t, 0, 1, 140);
        for (let t = 0; t < 140; t += 4) fill(e, `#04030277`, 0, t, 800, 1);
      },
      1.65,
    ),
    notice: canvasMaterial(256, 160, (e) => {
      (fill(e, `#fffaf2`, 0, 0, 256, 160),
        fill(e, `#2c576d`, 0, 0, 256, 60),
        write(e, `優先席`, 128, 33, 47, `#fffaf2`),
        write(e, `Priority Seats`, 128, 83, 26));
      for (let t = 0; t < 4; t++) (fill(e, `#245470`, 18 + t * 57, 105, 49, 49, 7), write(e, `♿`, 42 + t * 57, 132, 31, `white`));
    }),
    number: canvasMaterial(
      256,
      88,
      (e) => {
        (fill(e, `#111517`, 0, 0, 256, 88), write(e, `1718 T`, 128, 45, 62, `#fc7d32`));
      },
      1.65,
    ),
  };
}

// ---- bogies (Md, byte 576077)
function bogies(e, t) {
  (box(e, Ed, 0, -0.126, 0, 2.69, 0.284, 19.57), box(e, bd, 0, -0.352, 0.42, 2.34, 0.448, 7.13));
  for (let t of [-6.67, 6.67]) {
    box(e, Ed, 0, -0.559, t, 1.76, 0.489, 3.24);
    for (let n of [-1, 1]) {
      let r = t + n * 0.99;
      (rod(e, Ed, -0.689, -0.68, r, 0.689, -0.68, r, 0.416, 16), rod(e, bd, -0.821, -0.68, r, 0.821, -0.68, r, 0.18, 12));
    }
  }
  (roundedBox(e, yd, 0, 2.496, 0, 2.849, 0.46, 19.55, 0.213),
    box(e, bd, 0, 2.785, 0, 1.84, 0.204, 4.9),
    box(e, yd, 0, 2.897, 0, 1.789, 0.042, 4.64));
  for (let t = -12; t <= 12; t++) box(e, Ed, 0, 2.801, t * 0.176, 1.848, 0.107, 0.081);
  if (t) {
    box(e, Ed, 0, 2.744, 5.72, 1.629, 0.144, 1.994);
    for (let t of [-1, 1]) {
      let n = t * 0.24;
      (rod(e, Ed, n, 2.785, 5.34, n, 3.43, 6.71, 0.046),
        rod(e, Ed, n, 3.43, 6.71, n, 3.935, 5.47, 0.032),
        rod(e, bd, n, 3.43, 6.71, n, 3.924, 5.71, 0.021));
    }
    for (let t of [-1, 1]) rod(e, Ed, -0.786, 3.97, 5.6 + t * 0.129, 0.786, 3.97, 5.6 + t * 0.129, 0.025);
  }
}

// ---- trainCar (Nd, byte 576772)
function trainCar(e, t, n) {
  bogies(e, t % 3 == 2);
  let r = t === 0 || t === Ad - 1;
  for (let i of [-1, 1]) {
    let a = groupAt(e, i * 1.426, 0, 0, (i * Math.PI) / 2);
    (box(a, yd, 0, 0.332, 0, 19.511, 0.802, 0.044),
      box(a, yd, 0, 2.141, 0, 19.501, 0.531, 0.054),
      box(a, Td, 0, 0.462, 0.025, 19.52, 0.216, 0.011),
      box(a, Td, 0, 2.348, 0.031, 19.52, 0.044, 0.008),
      box(a, xd, 0, 0.032, 0.047, 19.53, 0.049, 0.054),
      rod(a, Dd, -9.653, 2.196, -0.754, 9.653, 2.196, -0.754, 0.037));
    for (let e of [-1, 1]) box(a, yd, 9.132 * e, 1.288, 0, 1.244, 1.31, 0.057);
    for (let e of [-7.5, -2.5, 2.5, 7.5]) {
      (box(a, yd, e, 1.323, 0, 2.061, 1.22, 0.058), box(a, Sd, e, 1.065, 0.036, 1.397, 2.075, 0.038));
      for (let t of [-1, 1]) {
        let n = e + 0.34 * t;
        (box(a, bd, n, 1.067, 0.063, 0.656, 2.034, 0.029),
          box(a, xd, n, 1.062, 0.08, 0.638, 1.997, 0.01),
          roundedBox(a, Sd, n, 1.362, 0.095, 0.463, 1.058, 0.039, 0.019),
          box(a, Od, n, 1.36, 0.119, 0.402, 0.976, 0.015),
          box(a, Cd, n, 1.255, 0.129, 0.391, 0.093, 0.004),
          box(a, Td, n, 1.257, 0.132, 0.381, 0.026, 0.003),
          box(a, bd, n + t * 0.307, 1.057, 0.087, 0.024, 2, 0.025),
          box(a, Sd, n + t * 0.374, 0.89, 0.079, 0.026, 0.26, 0.012));
      }
      (box(a, Ed, e, 2.18, 0.041, 0.056, 0.122, 0.042), box(a, plainMaterial(0xd47345, 0.26, 0.32), e, 2.188, 0.066, 0.04, 0.064, 0.021));
    }
    for (let e of [-5, 0, 5]) {
      (box(a, wd, e, 0.445, -2.383, 3.289, 0.173, 0.516), box(a, wd, e, 0.729, -2.574, 3.292, 0.526, 0.126));
      for (let t of [0.749, 1.858]) box(a, Sd, e, t, 0.019, 3.005, 0.066, 0.053);
      for (let t of [-1, 1])
        (box(a, kd, e + t * 0.741, 1.306, 0.032, 1.47, 1.08, 0.012),
          box(a, bd, e + t * 1.464, 1.306, 0.035, 0.039, 1.124, 0.051),
          rod(a, xd, e + t * 1.487, 0.343, -0.457, e + t * 1.487, 2.201, -0.457, 0.021));
      (box(a, Sd, e, 1.298, 0.048, 0.051, 1.092, 0.041),
        box(a, xd, e + 0.004, 1.29, 0.069, 0.023, 1.094, 0.015),
        box(a, bd, e, 1.004, 0.039, 2.93, 0.024, 0.022));
      for (let t = -3; t <= 3; t++) {
        let n = e + 0.386 * t;
        (box(a, Cd, n, 2.033, -0.726, 0.028, 0.297, 0.025),
          rod(a, Cd, n, 1.909, -0.726, n - 0.062, 1.808, -0.726, 0.014, 5),
          rod(a, Cd, n, 1.909, -0.726, n + 0.062, 1.808, -0.726, 0.014, 5),
          box(a, Cd, n, 1.808, -0.726, 0.125, 0.022, 0.023));
      }
    }
    if (
      (decal(a, n.destination, 4.383, 2.122, 0.06, 1.39, 0.244),
      decal(a, n.notice, -5.963, 1.236, 0.058, 0.46, 0.287),
      decal(
        a,
        canvasMaterial(128, 128, (e) => {
          (fill(e, `#383f42`, 0, 0, 128, 128), write(e, String(t + 1), 64, 66, 95, `#fffff8`));
        }),
        8.435,
        1.809,
        0.056,
        0.228,
        0.228,
      ),
      r)
    ) {
      let e = (t === 0 ? -1 : 1) * i;
      (box(a, Sd, e * 9.082, 1.406, 0.04, 0.692, 1.268, 0.042), box(a, Od, e * 9.082, 1.418, 0.067, 0.642, 1.184, 0.025));
    }
  }
  for (let n of [-1, 1])
    if ((box(e, bd, 0, 1.203, n * 9.702, 2.815, 2.435, 0.079), !((t === 0 && n === 1) || (t === Ad - 1 && n === -1)))) {
      box(e, Sd, 0, 1.028, n * 9.862, 1.876, 2.269, 0.274);
      for (let t = 0; t < 3; t++) box(e, Ed, 0, 1.056, n * (9.775 + t * 0.092), 1.972, 2.367, 0.045);
    }
  r && trainCab(e, t === 0, n);
}

// ---- trainCab (Pd, byte 578876)
function trainCab(e, t, n) {
  let r = groupAt(e, 0, 0, t ? 9.75 : -9.75, t ? 0 : Math.PI);
  (roundedBox(r, Cd, 0, 1.273, 0, 2.88, 2.758, 0.449, 0.204),
    roundedBox(r, Sd, 0, 1.564, 0.175, 2.694, 2.035, 0.195, 0.095),
    roundedBox(r, Od, 0, 1.532, 0.25, 2.543, 1.325, 0.085, 0.038),
    box(r, bd, 0, 1.532, 0.302, 0.042, 1.336, 0.025),
    box(r, Td, 0, 0.425, 0.231, 2.727, 0.38, 0.033),
    box(r, bd, 0, -0.187, 0.01, 2.564, 0.388, 0.272),
    box(r, Ed, 0, -0.184, 0.198, 0.698, 0.457, 0.262),
    decal(r, n.destination, 0.089, 2.371, 0.287, 1.428, 0.246),
    decal(r, n.number, -0.898, 0.739, 0.289, 0.571, 0.173));
  for (let e of [-1, 1])
    (box(r, t ? plainMaterial(0xffefc5, 0.2, 0.2, 6.3) : plainMaterial(0xcb2208, 0.2, 0.2, 3), e * 1.012, 2.363, 0.279, 0.29, 0.142, 0.021),
      rod(r, Sd, e * 0.713, 0.939, 0.316, e * 0.366, 1.296, 0.316, 0.019),
      box(r, Ed, e * 0.488, 1.171, 0.339, 0.734, 0.032, 0.026, 0, 0, e * 0.211),
      box(r, xd, e * 0.835, -0.485, 0.026, 0.689, 0.352, 0.257, 0.34));
}

// ---- buildTrain (Fd, byte 579537)
async function buildTrain(e, t) {
  let n = new Group(),
    r = trainPrints();
  for (let e = 0; e < Ad; e++) trainCar(groupAt(n, 0, 0, -10 - e * 20), e, r);
  let i = await mergeStatic(n);
  return (
    e.add(i),
    i.traverse((e) => {
      e instanceof Mesh && ((e.castShadow = !1), (e.material = e.material.clone()));
    }),
    await compressCanvasTextures([i]),
    makeStationMaterials(i, t, !0),
    (e) => {
      let t = ((e + 7) % 58) * _c - 180;
      (i.position.set(-5.99, 0, t), (trainNose.value = t), (i.visible = t < 420));
    }
  );
}
