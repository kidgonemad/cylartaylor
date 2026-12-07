#!/usr/bin/env node
// Zero-dependency offline server for The Fabulous Cartier Journey.
//   node serve.js [port]       -> http://localhost:8080/        standalone game
//                                 http://localhost:8080/site     full archived Cartier page
// A Content-Security-Policy header limits every page to this server: the browser
// refuses any connection to an outside site (no trackers, no live asset fetches).
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = __dirname, PORT = +process.argv[2] || 8080;
const MIME = { '.html':'text/html; charset=utf-8', '.js':'text/javascript', '.css':'text/css', '.json':'application/json',
  '.wasm':'application/wasm', '.woff2':'font/woff2', '.woff':'font/woff', '.png':'image/png', '.jpg':'image/jpeg',
  '.webp':'image/webp', '.avif':'image/avif', '.svg':'image/svg+xml', '.gif':'image/gif', '.glb':'model/gltf-binary',
  '.ktx2':'image/ktx2', '.m4a':'audio/mp4' };
const CSP = "default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; " +
  "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; " +
  "connect-src 'self' data: blob:; worker-src 'self' blob:; frame-src 'none'";
const SITE_PAGE = 'site/www.cartier.com/en-ca/thefabulouscartierjourney.html';

function siteHtml() {
  let h = fs.readFileSync(path.join(ROOT, SITE_PAGE), 'utf8');
  h = h.replace(/https:\/\/cartier-eoy23\.web\.app\//g, '/game/');                 // game assets -> local
  h = h.replace(/https?:\/\/([a-z0-9.-]+\.[a-z]{2,})(?=[\/"'\s?])/gi, '/_h/$1');  // every other host -> local mirror
  return h;
}
function resolve(urlPath, query) {
  if (urlPath === '/' || urlPath === '/index.html') return path.join(ROOT, 'play.html');
  if (urlPath.startsWith('/game/')) return path.join(ROOT, 'game', urlPath.slice(6));
  if (urlPath.startsWith('/oldBrowser/')) return path.join(ROOT, 'game', urlPath);
  if (urlPath.startsWith('/_h/')) {
    let p = path.join(ROOT, 'site', urlPath.slice(4));
    if (query) p += '__q_' + encodeURIComponent(query).slice(0, 80);
    return p;
  }
  // root-relative paths used by the archived Cartier page (e.g. /on/demandware.static/...)
  return path.join(ROOT, 'site', 'www.cartier.com', urlPath) + (query ? '__q_' + encodeURIComponent(query).slice(0, 80) : '');
}
http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  const urlPath = decodeURIComponent(u.pathname);
  const headers = { 'Content-Security-Policy': CSP, 'Cache-Control': 'no-cache' };
  if (urlPath === '/site' || urlPath === '/site/') {
    res.writeHead(200, { ...headers, 'Content-Type': MIME['.html'] }); return res.end(siteHtml());
  }
  const fp = resolve(urlPath, u.search.slice(1));
  if (!fp || !fp.startsWith(ROOT) || !fs.existsSync(fp) || !fs.statSync(fp).isFile()) {
    res.writeHead(404, headers); return res.end('not in offline copy');
  }
  let type = MIME[path.extname(urlPath)] || MIME[path.extname(fp)];
  if (!type) type = /css2|__q_.*css/.test(fp) ? 'text/css' : (/\.js__q_/.test(fp) ? 'text/javascript' : 'application/octet-stream');
  res.writeHead(200, { ...headers, 'Content-Type': type });
  fs.createReadStream(fp).pipe(res);
}).listen(PORT, () => console.log(`Offline Cartier Journey:\n  game  http://localhost:${PORT}/\n  site  http://localhost:${PORT}/site\n  other languages: http://localhost:${PORT}/?lang=fr_fr`));
