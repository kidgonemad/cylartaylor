import * as P from './painter.js';
import * as art from './art.js';

const BRAND = { Spotify: '#1DB954', 'Apple Music': '#fa2d48', YouTube: '#ff0000', Instagram: '#d6249f', UnitedMasters: '#111111', Shazam: '#0088ff', Facebook: '#1877f2', TikTok: '#111111' };
const plat = n => ({ ...art.PLATFORMS.find(p => p.name === n), color: BRAND[n] });
const sz = (A, key) => P.size(A, key).map(v => Math.round(v * 100));
const put = (A, key, fn, ...a) => P.paint(A, key, fn(...sz(A, key), ...a));

const hsl = (r, g, b) => { r /= 255; g /= 255; b /= 255; const mx = Math.max(r, g, b), mn = Math.min(r, g, b); let h = 0, s = 0; const l = (mx + mn) / 2;
  if (mx !== mn) { const d = mx - mn; s = l > .5 ? d / (2 - mx - mn) : d / (mx + mn); h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; h /= 6; } return [h, s, l]; };
const rgb = (h, s, l) => { if (!s) return [l * 255, l * 255, l * 255]; const q = l < .5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q;
  const f = t => { t = (t + 1) % 1; return t < 1 / 6 ? p + (q - p) * 6 * t : t < .5 ? q : t < 2 / 3 ? p + (q - p) * (2 / 3 - t) * 6 : p; }; return [f(h + 1 / 3) * 255, f(h) * 255, f(h - 1 / 3) * 255]; };

export async function run(post) {
  await P.init();
  const A = {};
  for (const n of ['scene_1', 'scene_1_bg', 'not_waterfall', 'scene_2', 'scene_3', 'scene_4', 'Moving_extras', 'kpop', 'single_sheet']) A[n] = await P.loadAtlas(n);

  // ---------- scene 1: meadow, ranch gate, aspens, train ----------
  const s1 = A.scene_1;
  await put(s1, 'Plane037#0', art.locomotive);
  await put(s1, 'Plane029#0', art.trainCars);
  for (const k of ['Plane089#0', 'Plane090#0', 'Plane129#0', 'Plane130#0']) P.clear(s1, k);   // dragon legs
  await put(s1, 'Plane116#0', art.elk);
  await put(s1, 'Plane124#13', art.aspenTrunk);
  for (let i = 4; i <= 11; i++) await put(s1, 'Plane124#' + i, art.leaves, i);
  await put(s1, 'Plane124#1', art.mailbox);
  await put(s1, 'Plane124#14', art.fence);

  const nw = A.not_waterfall;
  await put(nw, 'not_waterfall#11', art.aspenTrunk);
  await put(nw, 'not_waterfall#24', art.aspenTrunk);
  for (const i of [2, 3, 4, 5, 6, 7, 8, 9, 15, 16, 17, 18, 19, 20, 21, 22]) await put(nw, 'not_waterfall#' + i, art.leaves, i);
  P.clear(nw, 'not_waterfall#25');                     // pagoda -> log cabin (separate mesh)
  await put(nw, 'not_waterfall#12', art.gatePost);
  await put(nw, 'not_waterfall#13', art.gateBeam);
  // the folded sticky shares its texture with its folded corner, so it stays a plain yellow note
  // one sticky note, not a big one with a small folded one on top
  // the note is two meshes (an L shape + the square in its corner) sharing one patch of texture: paint it as one square
  P.clear(nw, 'not_waterfall#0');
  await P.paint(nw, 'not_waterfall#1', art.stickyNote(...sz(nw, 'not_waterfall#1'), [{ t: 'STORE' }, { t: 'coming' }, { t: 'soon!!' }], '#ffe27a', 0, .07), { rect: true });
  await put(nw, 'intro#0', art.hand, [{ t: 'Welcome to', b: 1, s: 1.15, y: .24, c: '#4d6b58' }, { t: 'Montana!!', b: 1, s: 1.15, y: .45, c: '#4d6b58' }, { t: '- Cylar Taylor', b: 1, s: .85, y: .64, x: .56, c: '#4d6b58' }, { t: 'p.s. turn the music up!!', y: .86, s: .62 }], .2);
  await put(nw, 'about#0', art.hand, [
    { t: "Hey!! I'm Cylar Taylor", y: .14, a: 'start', x: .03 }, { t: 'and I make music :)', y: .27, a: 'start', x: .03 },
    { t: 'Hop in the van and', y: .45, a: 'start', x: .03 }, { t: 'ride along through', y: .58, a: 'start', x: .03 },
    { t: 'Big Sky country.', y: .71, a: 'start', x: .03 }, { t: 'Links at the trail end!!', y: .88, a: 'start', x: .03 }], .1);

  // ---------- scene 2: lake ----------
  const s2 = A.scene_2;
  await put(s2, 'Plane018#0', art.pineIsland);
  await put(s2, 'Dolphin#0', art.trout);

  // ---------- scene 3: golden prairie + mountain ----------
  const s3 = A.scene_3;
  const wheat = (r, g, b) => { const [h, s, l] = hsl(r, g, b); return rgb(.12, Math.min(1, s * 1.25 + .05), l); };
  for (let i = 0; i < 4; i++) P.recolor(s3, 'Plane115#' + i, wheat);
  const mountain = (r, g, b, wh, wy) => {
    const [h, s, l] = hsl(r, g, b);
    if (wy > 3.95 + .09 * Math.sin(wh * 11) + .05 * Math.sin(wh * 29)) return rgb(.62, .12, Math.min(.97, l * 1.25 + .15));
    return rgb(.7, .16, l * .9);
  };
  for (let i = 0; i <= 23; i++) if (P.pieces['Plane118#' + i]) P.recolor(s3, 'Plane118#' + i, mountain);
  P.recolor(s3, 'Pyramid_Door#0', mountain);
  P.restore(s3, 'Plane095#0'); // the gold inside the mountain stays gold (Montana gold rush!)
  await put(s3, 'Plane112#0', art.stickyNote, [{ t: 'listen' }, { t: 'here!!' }], '#f7a35c', 3);
  await put(s3, 'Human_Resarcher#0', art.linkCard, plat('Spotify'));
  await put(s3, 'Senior_Human_Researcher#0', art.linkCard, plat('Apple Music'));
  await put(s3, 'Plane072#0', art.lanternPost);
  await put(s3, 'Plane073#0', art.horseshoe);
  await put(s3, 'Plane096#0', art.hat);
  await put(s3, 'Plane111#0', art.boot);


  // ---------- scene 4: ranch at dusk ----------
  const s4 = A.scene_4;
  await put(s4, 'Plane120#0', art.barn);
  await put(s4, 'Ghost#0', art.scarecrow);
  await put(s4, 'Plane122#0', art.blob, [{ t: 'follow' }, { t: 'along!!' }], '#3f5a48');
  await put(s4, 'Plane123#0', art.hand, [{ t: 'Thanks for riding!!', b: 1, y: .42 }, { t: "see you down the road :)", y: .85, s: .8 }], .32);
  await put(s4, 'Plane125#0', art.linkCard, plat('YouTube'), 'watch →');
  await put(s4, 'Plane126#0', art.linkCard, plat('Instagram'), 'follow →');
  await put(s4, 'Plane127#0', art.eagle);
  await put(s4, 'Plane128#0', art.hayBale);
  await put(s4, 'Plane131#0', art.gopher);
  await put(s4, 'Plane132#0', art.signPost, 'MT');
  const grass = (r, g, b) => { const l = (r + g + b) / 3; return [Math.min(255, l * 1.42), Math.min(255, l * 1.72), Math.min(255, l * 1.3)]; };
  for (let i = 0; i < 4; i++) P.recolor(s4, 'Plane133#' + i, grass);

  // ---------- moving things ----------
  const m = A.Moving_extras;
  await put(m, 'Camel_Body#0', art.bisonBody);
  for (const k of ['front_right_camel#0', 'back_right_camel#0', 'front_left_camel#0', 'back_left_camel#0']) await put(m, k, art.bisonLeg);
  await put(m, 'Skeleton_Stick#0', art.dog);
  await put(m, 'Actual_Plane#10', art.bushPlane);

  const kp = A.kpop;
  await put(kp, 'rumi002#0', art.countryGuy);
  await put(kp, 'rumi003#0', art.stickyNote, [{ t: 'Thanks for' }, { t: 'riding!! new' }, { t: 'music soon btw' }], '#fbf6ec', 2);

  // ---------- walls: clean old baked shadows, bake new ones ----------
  const walls = [['scene_1_bg', 'First_Scene_-_Bg001#0'], ['scene_1_bg', 'First_Scene_-_Bg001#1'], ['scene_1_bg', 'First_Scene_-_Bg001#2'],
    ['scene_2', 'Plane049#0'], ['scene_2', 'Plane058#0'], ['scene_3', 'Plane117#0'], ['scene_4', 'Plane134#0'], ['single_sheet', 'Single_Sheet_Baked#0']];
  for (const [a, k] of walls) P.cleanWall(A[a], k);
  // hill + track on the back wall for the train (train wheels sit at y ~3.14)
  for (const [a, k] of [['scene_1_bg', 'First_Scene_-_Bg001#0'], ['scene_2', 'Plane049#0']]) await P.wallDraw(A[a], k, art.trainHill(900, 260), -7.6, 0.6, 1.4, 3.22);
  const props = [];
  const add = (a, ks) => ks.forEach(k => { if (P.pieces[k]) props.push(P.extract(A[a], k)); });
  add('scene_1', ['Plane029#0', 'Plane037#0', 'Plane116#0', 'Plane124#2', 'Plane124#3', 'Plane097#0', 'Plane098#0', 'Plane099#0', 'Plane101#0']);
  add('not_waterfall', ['not_waterfall#11', 'not_waterfall#24', 'not_waterfall#12', 'not_waterfall#14', ...[2, 3, 4, 5, 6, 7, 8, 9, 15, 16, 17, 18, 19, 20, 21, 22].map(i => 'not_waterfall#' + i)]);
  add('scene_2', ['Plane007#0', 'Plane017#0', 'Plane018#0', 'Plane026#0', 'Treasure_Chest_Top#0']);
  add('scene_3', ['Plane072#0', 'Plane073#0', 'Plane096#0', 'Plane111#0']);
  add('scene_4', ['Plane120#0', 'Plane127#0', 'Plane128#0', 'Plane131#0', 'Plane132#0']);
  add('kpop', ['rumi002#0', 'rumi003#0']);
  if (window.EXTRA_PROPS) props.push(...await window.EXTRA_PROPS(P, art));
  for (const [a, k] of walls) { if (a === 'single_sheet') continue; /* tiled sheet: baked shadows would repeat in random spots */ const f = P.frame(k, A[a]); for (const it of props) if (it.h1 > f.h0 - .5 && it.h0 < f.h1 + .5 && it.z - f.z < 1.3) P.shadow(A[a], k, it); }

  for (const [n, a] of Object.entries(A)) await post(n + '.png', P.save(a));
  return Object.keys(A);
}
