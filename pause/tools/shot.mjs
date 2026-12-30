// shot.mjs DIST OUT ISO3...   the page of each country at 1440 x 900 and at 412 x 915, on a built site served from DIST
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const require = createRequire('/opt/node22/lib/node_modules/'); let pw; try { pw = require('playwright'); } catch { pw = (await import('playwright')).default; }
const [dist, out, ...isos] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.geojson': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2', '.pbf': 'application/x-protobuf', '.webmanifest': 'application/manifest+json' };
const base = '/commodity-flows-atlas';
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.startsWith(base)) u = u.slice(base.length); let f = path.join(dist, u); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TYPES[path.extname(f)] ?? 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise((k) => srv.listen(0, '127.0.0.1', k)); const port = srv.address().port;
const b = await pw.chromium.launch({ args: process.env.MAP ? ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] : ['--disable-3d-apis'] });
const sizes = [['desk', 1440, 900, false], ['phone', 412, 915, true]];
await Promise.all(sizes.map(async ([n, w, h, mobile]) => {
  const c = await b.newContext({ viewport: { width: w, height: h }, isMobile: mobile, hasTouch: mobile, reducedMotion: 'reduce', deviceScaleFactor: 1 });
  for (const iso of isos) { const p = await c.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
    await p.goto(`http://127.0.0.1:${port}${base}/#sel=country:${iso}`, { waitUntil: 'networkidle', timeout: 60000 }).catch((e) => errs.push(String(e)));
    await p.waitForTimeout(process.env.MAP ? 6000 : 1200);
    await p.screenshot({ path: `${out}/${iso}-${n}.png` });
    fs.writeFileSync(`${out}/${iso}-${n}.txt`, await p.evaluate(() => document.body.innerText));
    console.log(iso, n, errs.length ? errs.slice(0, 3) : 'no error', p.url().split('#')[1]); await p.close(); }
  await c.close(); }));
await b.close(); srv.close();
