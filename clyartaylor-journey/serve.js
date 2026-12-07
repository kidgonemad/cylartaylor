#!/usr/bin/env node
// Zero-dependency local server for The Fabulous Clyartaylor Journey.
//   node serve.js [port]   ->  http://localhost:8080/
// A Content-Security-Policy header limits the page to this server, so the browser
// refuses any connection to an outside site.
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = __dirname, PORT = +process.argv[2] || 8080;
const MIME = { '.html':'text/html; charset=utf-8', '.js':'text/javascript', '.css':'text/css', '.json':'application/json',
  '.wasm':'application/wasm', '.woff2':'font/woff2', '.woff':'font/woff', '.png':'image/png', '.jpg':'image/jpeg',
  '.webp':'image/webp', '.avif':'image/avif', '.svg':'image/svg+xml', '.glb':'model/gltf-binary', '.ktx2':'image/ktx2', '.m4a':'audio/mp4' };
const CSP = "default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; " +
  "img-src 'self' data: blob:; media-src 'self' data: blob:; connect-src 'self' data: blob:; worker-src 'self' blob:; frame-src 'none'";
http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p.endsWith('/')) p += 'index.html';
  const fp = path.join(ROOT, p);
  const headers = { 'Content-Security-Policy': CSP, 'Cache-Control': 'no-cache' };
  if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || !fs.statSync(fp).isFile()) { res.writeHead(404, headers); return res.end('not found'); }
  res.writeHead(200, { ...headers, 'Content-Type': MIME[path.extname(fp)] || 'application/octet-stream' });
  fs.createReadStream(fp).pipe(res);
}).listen(PORT, () => console.log(`The Fabulous Clyartaylor Journey: http://localhost:${PORT}/   (other languages: ?lang=fr_fr)`));
