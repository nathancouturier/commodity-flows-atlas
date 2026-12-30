// Screenshots of the built site: node shots.cjs <dist folder> <out folder> <list.json>   (list: [{name, hash, sizes?, wait?, js?, clip?, full?, scroll?}])
// `js` is run in the page before the picture (string, may return a promise); its result is printed. Sizes default to 1440x900 and 412x915.
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const [, , dist, outDir, listFile] = process.argv;
const list = JSON.parse(fs.readFileSync(listFile, 'utf8'));
fs.mkdirSync(outDir, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.geojson': 'application/json', '.woff2': 'font/woff2', '.pbf': 'application/x-protobuf', '.webmanifest': 'application/manifest+json', '.xml': 'application/xml', '.atom': 'application/atom+xml' };
const srv = http.createServer((q, r) => {
  let p = decodeURIComponent(q.url.split('?')[0]);
  let f = path.join(dist, p);
  if (!f.startsWith(path.resolve(dist))) { r.writeHead(403); return r.end(); }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(r);
});
(async () => {
  const LIVE = process.env.LIVE; if (!LIVE) await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
  const base = LIVE || `http://127.0.0.1:${srv.address().port}/`;
  const b = await chromium.launch({ ...(LIVE ? { proxy: { server: process.env.HTTPS_PROXY } } : {}), args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const jobs = [];
  for (const it of list) for (const s of it.sizes || ['1440x900', '412x915']) jobs.push([it, s]);
  const one = async ([it, s]) => {
    const [w, h] = s.split('x').map(Number);
    const phone = w < 500;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, isMobile: phone, hasTouch: phone });
    const p = await ctx.newPage();
    const errs = [];
    p.on('pageerror', (e) => errs.push('pageerror ' + e.message.slice(0, 200)));
    p.on('console', (m) => m.type() === 'error' && errs.push(m.text().slice(0, 200)));
    await p.route((u) => !u.href.startsWith(base) && !u.href.startsWith('data:') && !u.href.startsWith('blob:'), (r) => r.abort());
    await p.goto(base + (it.path || '') + (it.hash || ''), { waitUntil: 'load' });
    await p.waitForTimeout(it.wait || 4500);
    if (it.js) { try { const r = await p.evaluate(it.js); if (r !== undefined) console.log(`${it.name} ${s}: ${typeof r === 'string' ? r : JSON.stringify(r)}`); } catch (e) { console.log(`${it.name} ${s}: js failed: ${e.message.slice(0, 300)}`); } await p.waitForTimeout(it.after || 900); }
    const f = path.join(outDir, `${it.name}-${w}.png`);
    if (it.clip) await p.locator(it.clip).first().screenshot({ path: f }).catch((e) => console.log(`${it.name} ${s}: clip failed ${e.message.slice(0, 120)}`));
    else await p.screenshot({ path: f, fullPage: !!it.full });
    if (errs.length) console.log(`${it.name} ${s}: errors: ${[...new Set(errs)].slice(0, 4).join(' | ')}`);
    await ctx.close();
  };
  const next = async () => { while (jobs.length) await one(jobs.shift()).catch((e) => console.log('failed', e.message.slice(0, 300))); };
  await Promise.all([next(), next(), next()]);
  await b.close();
  srv.close();
})();
