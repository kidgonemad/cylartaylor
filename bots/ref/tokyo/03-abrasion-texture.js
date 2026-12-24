/*
The scratch and print map (2048 x 2048, one channel)

Arcs, foot prints and specks drawn once on a canvas; every floor and painted part reads it at its own scale.

Cut from files/assets/index-Dcaex0-I.js (byte offset +length, name in the bundle = name given here):
     6162 +7      jn   = abrasionTexture
     6169 +20     Mn   = setAbrasionTexture
     6189 +729    Nn   = getAbrasionTexture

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

// ---- abrasionTexture (jn, byte 6162)
var abrasionTexture;

// ---- setAbrasionTexture (Mn, byte 6169)
function setAbrasionTexture(e) {
  abrasionTexture = e;
}

// ---- getAbrasionTexture (Nn, byte 6189)
function getAbrasionTexture() {
  if (abrasionTexture) return abrasionTexture;
  let e = document.createElement(`canvas`),
    t = (e.width = e.height = 2048),
    n = e.getContext(`2d`),
    r = seededRandom(912);
  ((n.fillStyle = `white`), n.fillRect(0, 0, t, t));
  for (let e = 0; e < 760; e++) {
    let e = r() * t,
      i = r() * t,
      a = r() * 6.28,
      o = r() * 350 + 18;
    (n.beginPath(),
      n.arc(e, i, o, a, a + r() * 0.47),
      (n.strokeStyle = `rgba(20,15,5,` + (0.04 + r() * 0.17) + `)`),
      (n.lineWidth = 0.4 + r() * 3),
      n.stroke());
  }
  for (let e = 0; e < 100; e++) {
    (n.save(), n.translate(r() * t, r() * t), n.rotate(r() * 0.8 - 0.4), (n.fillStyle = `rgba(40,25,10,` + (0.015 + r() * 0.05) + `)`));
    for (let e = 0; e < 11; e++) n.fillRect(-7, e * 4, (e > 6 ? 13 : 17) * (0.8 + r() * 0.2), r() * 3);
    n.restore();
  }
  for (let e = 0; e < 3700; e++)
    ((n.fillStyle = `rgba(20,15,0,` + r() * 0.6 + `)`), n.fillRect(t * r(), t * r(), 0.5 + r() ** 4 * 4, 0.8 + r() ** 3 * 4));
  let i = new CanvasTexture(e);
  return ((i.wrapS = i.wrapT = RepeatWrapping), (i.anisotropy = 8), (abrasionTexture = i), abrasionTexture);
}
