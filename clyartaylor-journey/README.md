# The Fabulous Artist Journey through Clyartaylor’s World

A fully self-contained, rebranded copy of the airship game. Everything it needs is in this folder: no connection to any outside site.

## Play it

**On GitHub Pages:** https://kidgonemad.github.io/cylartaylor/ (after Pages is turned on, see below)

**Locally:**
```bash
cd clyartaylor-journey
node serve.js            # Node 16+, no npm install
# open http://localhost:8080/        (other languages: ?lang=fr_fr, ?lang=ja_jp, …)
```
Opening `index.html` straight from disk (`file://`) won't work, because browsers block modules and WASM there. Use `serve.js` or any static web server. `serve.js` also sends a Content-Security-Policy, so the browser refuses any outside connection.

### Turning on GitHub Pages
Repo → **Settings → Pages** → Source: **Deploy from a branch** → Branch: `claude/loving-hamilton-409884`, folder `/ (root)` → Save.
After a minute or two the game is live at `https://kidgonemad.github.io/cylartaylor/` (the root `index.html` forwards to this folder). `.nojekyll` at the repo root is required: without it GitHub skips asset files whose names start with `_`.

## What was rebranded (Cartier → Clyartaylor)

| Where | Change |
|---|---|
| Header logo | SVG symbol replaced with the traced Clyartaylor script (`branding/clyartaylor-logo.svg`) |
| Landing title | "The fabulous artist / JOURNEY / through Clyartaylor’s world" (page title and share text: "The Fabulous Artist Journey through Clyartaylor’s World") |
| Zeppelin envelope | The raised 3D "Cartier" lettering (geometry in the zeppelin model's Ring mesh) was replaced with extruded 3D Clyartaylor lettering on the same curve, same gold material |
| Zeppelin gondola storefront | 2 painted signs on the texture (desktop and mobile versions); the number 13 is now **41**, Montana’s statehood number, redrawn in the game’s own italic with gilded relief |
| Clyartaylor House (goal building) | 2 storefront signs on the colour and glow textures; storefront number 13 → **41**; the 23 red gift boxes that lift the house are now red balloons |
| Discoveries | 6 seals cut from the PDF artwork, each filling its whole circle; cards read “The iconic seal”, “The punctual seal”, … (see below) |
| Loading screen | Zeppelin drawing carries the Clyartaylor script; the hanging box is removed |
| All text, 25 languages | 286 strings: brand name in every script (Latin, Japanese, Chinese, Korean, Arabic, Russian, Thai), page title, share text |
| Links | 236 links to cartier.com pages (privacy, terms, discoveries) set to `#`; discovery cards no longer open a tab. The share link uses this page's own address |
| Internal names | Icon id, CSS classes and the save-game key renamed (`clyartaylor-journey`) |

Untouched Cartier originals for every changed file are kept in `branding/originals/` for reference and reverting.

### Discoveries order
I: Montana state seal, Blackfeet Nation · II: Fort Peck Tribes, Little Shell Chippewa · III: Confederated Salish & Kootenai, Chippewa Cree.
Each seal is cut from the high-resolution artwork in the *Seals of Tribal Nations* PDF as an SVG: the seal's outer edge is measured, then clipped with a true vector circle (`branding/seals/badge_<name>.svg`, rendered to `badge_<name>.png` at 1024 px). There is no background, blur or gradient behind them; the seal is the whole circle. The Chippewa Cree artwork is a slightly oval photo, so it is straightened into a true circle first. In the panel the seal now fills its circle (the original game showed it at 85% inside a grey ring).

All 9 seals are in `branding/seals/` (`preview_all_seals.png` shows them). To change the order, run from this folder:
```bash
python3 branding/build_ach.py game branding montana_state,blackfeet,fort_peck,little_shell,cskt_flathead,chippewa_cree
```
Other names: `crow`, `fort_belknap`, `northern_cheyenne`.

## Contents
```
index.html    the game page
serve.js      zero-dependency local server (no-outside-network policy)
game/         all game code and assets (models, KTX2 textures, audio, fonts, 25 locales, decoders)
branding/     logo, seals, build script, originals
```
The 1:1 archive of Cartier's own web page (menus, site chrome) is not part of the game. It's kept as reference in `../cartier-journey-breakdown/original-site/`.
