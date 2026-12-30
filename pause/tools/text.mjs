// text.mjs DIST SEL...   the text of the panel of each selection (sel=...), map off
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const require = createRequire('/opt/node22/lib/node_modules/'); let pw; try { pw = require('playwright'); } catch { pw = (await import('playwright')).default; }
const [dist, ...sels] = process.argv.slice(2);
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.geojson': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const base = '/commodity-flows-atlas';
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.startsWith(base)) u = u.slice(base.length); let f = path.join(dist, u); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TYPES[path.extname(f)] ?? 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise((k) => srv.listen(0, '127.0.0.1', k)); const port = srv.address().port;
const b = await pw.chromium.launch({ args: ['--disable-3d-apis'] });
const c = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
for (const s of sels) { const p = await c.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
  await p.goto(`http://127.0.0.1:${port}${base}/#sel=${s}`, { waitUntil: 'networkidle', timeout: 60000 }); await p.waitForTimeout(700);
  const t = await p.evaluate(() => document.body.innerText); const i = t.indexOf('GitHub'); console.log(`##### ${s} ${errs.join(' ')}\n` + t.slice(i + 6).trim()); await p.close(); }
await b.close(); srv.close();
