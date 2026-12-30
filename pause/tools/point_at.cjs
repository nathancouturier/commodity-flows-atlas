// What element lies under some points of the built site: node point_at.cjs <dist> <WxH> <hash> <x,y> ...
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const [, , dist, size, hash, ...pts] = process.argv;
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.geojson': 'application/json', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { let f = path.join(dist, decodeURIComponent(q.url.split('?')[0])); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
(async () => {
  await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}/`;
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const [w, h] = size.split('x').map(Number);
  const p = await (await b.newContext({ viewport: { width: w, height: h } })).newPage();
  await p.route((u) => !u.href.startsWith(base) && !u.href.startsWith('data:') && !u.href.startsWith('blob:'), (r) => r.abort());
  await p.goto(base + hash, { waitUntil: 'load' }); await p.waitForTimeout(8000);
  for (const s of pts) { const [x, y] = s.split(',').map(Number); console.log(s, await p.evaluate(([x, y]) => { const out = []; let e = document.elementFromPoint(x, y); while (e && out.length < 5) { const r = e.getBoundingClientRect(); out.push(`${e.tagName.toLowerCase()}.${(e.className?.baseVal ?? e.className ?? '').toString().slice(0, 50)} [${Math.round(r.left)},${Math.round(r.top)} ${Math.round(r.width)}x${Math.round(r.height)}]`); e = e.parentElement; } return out.join(' < '); }, [x, y])); }
  await b.close(); srv.close();
})();
