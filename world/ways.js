// How he is moved about, shown and not told: on a phone a pad for each thumb,
// on a computer the keys and the mouse, and one finger that goes from the one
// to the next. Part of the start (main.js), and gone with it.
const svg = (d) => `<svg viewBox="0 0 40 40" aria-hidden="true">${d}</svg>`;
const FEET = svg(`<path class="f1" transform="translate(4 8) scale(.86)" d="M8 0c5 0 7.600 4 7.400 9.500C15.200 14 13.500 17 13 20.500H3.600C3.300 17 .8 14 .6 9.500C.4 4 3 0 8 0zM3.700 23.500h9.200c.6 6-.4 11.500-4.500 12.300C4.200 35.500 3 30 3.700 23.500z"/><path class="f2" transform="translate(22 1) scale(.86)" d="M8 0c5 0 7.600 4 7.400 9.500C15.200 14 13.500 17 13 20.500H3.600C3.300 17 .8 14 .6 9.500C.4 4 3 0 8 0zM3.700 23.500h9.200c.6 6-.4 11.500-4.500 12.300C4.200 35.500 3 30 3.700 23.500z"/>`);
const EYE = svg(`<g class="lid"><path fill-rule="evenodd" d="M1 20C8 9 14 6.500 20 6.500S32 9 39 20C32 31 26 33.500 20 33.500S8 31 1 20zM6.500 20C11 13 15.500 10.500 20 10.500S29 13 33.500 20C29 27 24.500 29.500 20 29.500S11 27 6.500 20z"/><circle cx="20" cy="20" r="6.500"/></g>`);
// (the runner is jointed: each limb hangs straight down from its joint and is turned in style.css)
const limb = (c, x, y, a, b, w) => `<g class="${c} a" style="transform-origin:${x}px ${y}px"><path stroke-width="${w}" d="M${x} ${y}v${a}"/><path class="b" style="transform-origin:${x}px ${y + a}px" stroke-width="${w}" d="M${x} ${y + a}v${b}"/></g>`;
const RUN = svg(`<g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" transform="translate(1.200 .6) scale(.95)"><g class="bob">${limb("leg far", 18.7, 23, 7.8, 8.2, 4.6)}${limb("arm far", 22, 13.7, 7, 6, 3.7)}<path stroke-width="4.800" d="M22.300 13.600L18.700 23"/>${limb("leg", 18.7, 23, 7.8, 8.2, 4.6)}${limb("arm", 22, 13.7, 7, 6, 3.7)}<circle cx="26.500" cy="6.500" r="4.200" fill="currentColor" stroke="none"/></g></g>`);
const LIGHT = svg(`<path d="M20 9.500a9 9 0 0 1 5.500 16.200c-1.300 1-1.700 2-1.800 3.300h-7.400c-.1-1.300-.5-2.300-1.800-3.300A9 9 0 0 1 20 9.500zM16.300 31h7.400v2.600h-7.400zM17.600 35.200h4.800l-1.200 2.600h-2.400z"/><path class="ray" d="M1 17.200h6V20H1z"/><path class="ray" d="M5.200 4.800l2-2 4.300 4.300-2 2z"/><path class="ray" d="M18.600 0h2.800v6h-2.800z"/><path class="ray" d="M34.800 4.800l-2-2-4.300 4.300 2 2z"/><path class="ray" d="M33 17.200h6V20h-6z"/>`);
const ar = (c) => `<svg class="ar ${c}" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 2l9 14H1z"/></svg>`;
const key = (t, c = "") => `<b class="k hand ${c}">${t}</b>`, tag = (d, c = "") => `<span class="sym ${c}">${d}</span>`;
export const WAYS = `<div class="ways" role="img" aria-label="On a phone the left thumb walks and the right thumb looks. On a computer W A S D walks, the mouse looks, Shift runs and L is the headlamp.">
  <div class="pad l"><i class="ring"></i>${ar("n")}${ar("s")}${ar("w")}${ar("e")}<div class="mv"><span class="sym">${FEET}</span></div></div>
  <div class="pad r"><i class="ring"></i>${ar("w")}${ar("e")}<div class="mv"><span class="sym">${EYE}</span></div></div>
  <div class="cl"><span class="wasd">${key("W")}${key("A")}${key("S")}${key("D")}</span>${tag(FEET)}</div>
  <div class="cl"><i class="mouse"></i>${tag(EYE)}</div>
  <div class="cl">${key("Shift", "sh")}${tag(RUN)}</div>
  <div class="cl">${key("L", "lk")}${tag(LIGHT, "bulb")}</div>
  <i class="one"></i>
</div>`;

/** Sets the finger going, and again whenever the page is another size; clears up once the start is gone. */
export function showWays(card, still) {
  const ways = card.querySelector(".ways"), $ = (q) => ways.querySelector(q), one = $(".one");
  let going = [];
  const E = "ease-in-out", go = (e, T, k) => going.push(e.animate(k.map(([offset, x]) => ({ offset, easing: E, ...x })), { duration: T, iterations: Infinity }));
  const m = (x, y, s = 1) => ({ transform: `translate(${x}px,${y}px) scale(${s})` }), o = (opacity) => ({ opacity });
  function build() {
    for (const a of going) a.cancel();
    going = [];
    if (card.hidden || !ways.offsetWidth) return;
    const at = (q) => { const r = $(q).getBoundingClientRect(); return [r.left + r.width * 0.62 - one.offsetWidth * 0.46, r.top + r.height * 0.72]; };
    const P = (p, dx = 0, dy = 0, s = 1, t = 0) => ({ transform: `translate(${p[0] + dx}px,${p[1] + dy}px) rotate(${t}deg) scale(${s})` });
    const phone = $(".pad").offsetWidth > 0;
    if (still) { Object.assign(one.style, P(at(phone ? ".l .sym" : ".wasd .k"), 0, 6)); return; }
    if (phone) {
      const T = 5200, a = at(".l .sym"), b = at(".r .sym"), l = $(".pad.l"), r = $(".pad.r");
      go(one, T, [[0, P(a, 6, 10, 1.06, 6)], [0.06, P(a, 0, 0, 0.94, 4)], [0.2, P(a, 0, -26, 0.94, 2)], [0.36, P(a, 0, -26, 0.94, 2)], [0.44, P(a, 0, 0, 0.96, 4)], [0.47, P(a, 4, 8, 1.06, 4)], [0.56, P(b, 4, 8, 1.06, -6)], [0.6, P(b, 0, 0, 0.94, -6)], [0.69, P(b, -26, 0, 0.94, -14)], [0.82, P(b, 26, 0, 0.94, 4)], [0.89, P(b, 0, 0, 0.95, -6)], [0.92, P(b, 4, 8, 1.06, -6)], [1, P(a, 6, 10, 1.06, 6)]]);
      go($(".l .mv"), T, [[0, m(0, 0)], [0.06, m(0, 0, 0.96)], [0.2, m(0, -26)], [0.36, m(0, -26)], [0.44, m(0, 0)], [1, m(0, 0)]]);
      go($(".r .mv"), T, [[0, m(0, 0)], [0.56, m(0, 0)], [0.6, m(0, 0, 0.96)], [0.69, m(-26, 0)], [0.82, m(26, 0)], [0.89, m(0, 0)], [1, m(0, 0)]]);
      for (const [q, x, y] of [[".l .n", 0.1, 0.42], [".r .w", 0.61, 0.76], [".r .e", 0.74, 0.9]]) go($(q), T, [[0, { scale: 1 }], [x, { scale: 1 }], [(x + y) / 2, { scale: 1.5 }], [y, { scale: 1 }], [1, { scale: 1 }]]);
      go(l, T, [[0, o(1)], [0.46, o(1)], [0.54, o(0.5)], [0.92, o(0.5)], [1, o(1)]]);
      go(r, T, [[0, o(0.5)], [0.48, o(0.5)], [0.56, o(1)], [0.92, o(1)], [1, o(0.5)]]);
      return;
    }
    const T = 7200, stops = [".wasd .k", ".mouse", ".sh", ".lk"], groups = ways.querySelectorAll(".cl"), way = [];
    stops.forEach((q, i) => {
      const p = at(q), u = i / 4, mouse = i === 1, d = mouse ? 0 : 4;
      way.push([u, P(p, 4, 8, 1.06)], [u + 0.04, P(p, 0, d, 0.94)], ...(mouse ? [[u + 0.08, P(p, -9, 0, 0.94, -6)], [u + 0.14, P(p, 9, 0, 0.94, 6)]] : []), [u + 0.17, P(p, 0, d, 0.94)], [u + 0.195, P(p, 4, 8, 1.06)]);
      go($(q), T, mouse ? [[0, m(0, 0)], [u + 0.04, m(0, 0)], [u + 0.08, m(-9, 0)], [u + 0.14, m(9, 0)], [u + 0.17, m(0, 0)], [1, m(0, 0)]] : [[0, m(0, 0)], [u + 0.02, m(0, 0)], [u + 0.04, m(0, 4)], [u + 0.17, m(0, 4)], [u + 0.19, m(0, 0)], [1, m(0, 0)]]);
      go(groups[i], T, i ? [[0, o(0.5)], [u - 0.03, o(0.5)], [u + 0.01, o(1)], [u + 0.2, o(1)], [Math.min(1, u + 0.24), o(0.5)], [1, o(0.5)]] : [[0, o(1)], [0.2, o(1)], [0.24, o(0.5)], [0.97, o(0.5)], [1, o(1)]]);
    });
    // (L lights the bulb: its rays one after another, and the tag warms)
    ways.querySelectorAll(".ray").forEach((r, i) => { const a = 0.792 + i * 0.012, off = { opacity: 0, scale: 0.4 }, on = { opacity: 1, scale: 1 }; go(r, T, [[0, off], [a, off], [a + 0.01, { opacity: 1, scale: 1.25 }], [a + 0.025, on], [0.955, on], [0.965, off], [1, off]]); });
    const cold = getComputedStyle(ways).getPropertyValue("--tag").trim(), warm = { backgroundColor: "#ffd76a", boxShadow: "0 0 16px 5px #ffc84a99" }, dark = { backgroundColor: cold, boxShadow: "0 0 0 0 #ffc84a00" };
    go($(".bulb"), T, [[0, dark], [0.79, dark], [0.805, warm], [0.955, warm], [0.965, dark], [1, dark]]);
    way.push([1, P(at(stops[0]), 4, 8, 1.06)]);
    go(one, T, way);
  }
  // (a thumb put on a pad goes in, as the words do)
  for (const p of ways.querySelectorAll(".pad")) p.addEventListener("touchend", (e) => { e.preventDefault(); card.querySelector(".go").click(); });
  const sized = new ResizeObserver(build);
  sized.observe(card); sized.observe(document.documentElement);
  document.fonts?.ready.then(build);
  const gone = new MutationObserver(() => { if (!card.hidden) return; for (const a of going) a.cancel(); sized.disconnect(); gone.disconnect(); ways.remove(); });
  gone.observe(card, { attributes: true, attributeFilter: ["hidden"] });
}

/** A line of lettering whose letters move one after another (style.css); read out as the words it was. */
export function letters(el, back = false) {
  const text = el.textContent.trim(), all = [...text];
  el.setAttribute("aria-label", text);
  el.classList.toggle("back", back);
  el.innerHTML = all.map((c, i) => `<span class="lt" aria-hidden="true" style="--n:${back ? all.length - 1 - i : i};--t:${i % 2 ? 1 : -1}">${c}</span>`).join("");
}
