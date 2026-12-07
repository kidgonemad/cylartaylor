# The Fabulous Cartier Journey: fully offline copy

Everything the game needs is in this folder, so it no longer depends on cartier.com or cartier-eoy23.web.app.

## Run it

```bash
cd cartier-journey-offline
node serve.js            # any Node 16+; no npm install needed
```

| URL | What |
|---|---|
| http://localhost:8080/ | The game on its own, full-screen (`play.html`) |
| http://localhost:8080/site | The archived Cartier page with the game embedded, as saved in the webarchive |
| http://localhost:8080/?lang=fr_fr | The game in another language (see `game/locales/`) |

Opening the HTML file directly (`file://`) will **not** work: the browser blocks ES modules and WASM loaded from files. Always go through `serve.js`, or another static server that serves `game/` at `/game/`.

## Guaranteed no outside connections

`serve.js` sends a `Content-Security-Policy` header that only allows this local server (`'self'`). The browser therefore refuses to contact any outside site, even if a script tries. Trackers in the archived page (Datadog, AB Tasty, reCAPTCHA, Google Tag Manager, Akamai, Cloudflare beacon) are deliberately **not** included, so they just fail locally.

This was tested in headless Chromium with all non-localhost traffic cut: **0 outside requests, 0 missing files** in both modes, and a full playthrough of all three chapters.

## Contents

```
serve.js      zero-dependency local server (with no-outside-network policy)
play.html     standalone game page (same config the Cartier page uses, pointed at /game/)
game/         complete mirror of cartier-eoy23.web.app (≈236 MB)
  experience.js / .css, app.*.js, vendors/, *Scene.*.js, BaseLevel, TextMaterial, OldBrowser*
  baluchon-xejizxh.manifest.json   asset manifest (lists every file below)
  b/          286 assets: 9 .glb models (+ Draco .drc.glb variants), 92 KTX2 textures,
              PNG/WebP/AVIF images, sprite sheets + JSON atlases, 3 level datasets, 28 m4a audio files
  vendors/basis/, vendors/draco/   texture and mesh decoders (WASM)
  fonts/      FancyCut Pro and BrilliantCut Pro (woff2 + woff)
  locales/    25 language files (en_ca default)
  oldBrowser/ fallback image for unsupported browsers
site/         the non-game parts of the archived Cartier page (HTML, CSS, JS, fonts, menu images)
```

Not included: Almarai (Arabic web font from Google Fonts, used only by the Cartier page chrome) and the tracking/analytics scripts.

## Rebranding (Clyartaylor)

| What | Where | How |
|---|---|---|
| Top header logo | `game/app.818fe28c.js`, SVG symbol `#cartier` | Replaced with the traced Clyartaylor script logo (`branding/clyartaylor-logo.svg`), drawn white. Size set in `game/app.3e078bab.css` (`.icon-cartier`) |
| Discoveries images (6) | `game/b/0T2D-MmKqUQF`, `42RfTrpp_pzM`, `aKECxI6qYu4z`, `JgmT2vmIysk5`, `9JLqo09ytONN`, `RcR5K2nCPb39` (`.png/.webp/.avif`) | Each seal is centered over a blurred version of the original image, so each chapter keeps its colour mood |

Current Discoveries order: I: Montana state seal, Blackfeet Nation · II: Fort Peck Tribes, Little Shell Chippewa · III: Confederated Salish & Kootenai, Chippewa Cree.

`branding/seals/` holds all 9 cut-out seals (also Crow, Fort Belknap, Northern Cheyenne). To change the order or swap one in:

```bash
python3 branding/build_ach.py game branding 600 montana_state,blackfeet,fort_peck,little_shell,cskt_flathead,chippewa_cree
```

The untouched Cartier originals are in `branding/originals/`.
