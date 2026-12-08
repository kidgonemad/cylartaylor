// tiny local server for the texture painter: serves this folder, /shared/ from the site, and saves POSTed PNGs to out/
const http = require('http'), fs = require('fs'), path = require('path');
const HERE = __dirname, SHARED = path.join(HERE, '../../shared/');
const T = { '.js': 'text/javascript', '.html': 'text/html', '.png': 'image/png', '.json': 'application/json', '.woff2': 'font/woff2' };
http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  if (q.method === 'POST') {
    const b = []; q.on('data', c => b.push(c));
    q.on('end', () => { fs.mkdirSync(path.join(HERE, 'out'), { recursive: true }); fs.writeFileSync(path.join(HERE, 'out', path.basename(u)), Buffer.from(Buffer.concat(b).toString().split(',')[1], 'base64')); r.end('ok'); });
    return;
  }
  const f = u.startsWith('/shared/') ? path.join(SHARED, u.slice(8)) : path.join(HERE, u);
  if (fs.existsSync(f) && fs.statSync(f).isFile()) { r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); return fs.createReadStream(f).pipe(r); }
  r.writeHead(404); r.end();
}).listen(8111, () => console.log('painter on http://127.0.0.1:8111/index.html'));
