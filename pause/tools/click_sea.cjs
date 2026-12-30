// The click on empty sea on the built site, with the map: node click_sea.cjs <dist> <out folder> <plan.json>
// plan: [{name, size, hash, steps: [["click", x, y] | ["dbl", x, y] | ["tap", x, y] | ["press", selector] | ["wait", ms] | ["shot", name]]}]
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const [, , dist, outDir, planFile] = process.argv;
fs.mkdirSync(outDir, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.geojson': 'application/json', '.woff2': 'font/woff2', '.pbf': 'application/x-protobuf' };
const srv = http.createServer((q, r) => {
  let f = path.join(dist, decodeURIComponent(q.url.split('?')[0]));
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(r);
});
(async () => {
  const LIVE = process.env.LIVE;
  if (!LIVE) await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
  const base = LIVE || `http://127.0.0.1:${srv.address().port}/`;
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const state = (p) => p.evaluate(() => ({
    hash: decodeURIComponent(location.hash),
    page: document.querySelector('aside.detail-panel.open .detail-title')?.textContent.trim() ?? null,
    commodity: [...document.querySelectorAll('.side-panel .dd')].find((d) => /All commodities/.test(d.textContent))?.querySelector('.dd-value')?.textContent.trim() ?? null,
    said: document.querySelector('[role=status].sr-only')?.textContent.trim() ?? null,
    cursor: document.querySelector('.maplibregl-canvas-container')?.style.cursor || document.querySelector('.maplibregl-canvas')?.style.cursor || '',
    tip: (() => { const t = document.querySelector('.tooltip'); return t && getComputedStyle(t).display !== 'none' ? t.textContent.trim().slice(0, 80) : ''; })(),
  }));
  const one = async (it) => {
    const [w, h] = it.size.split('x').map(Number);
    const phone = w < 500;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, isMobile: phone, hasTouch: phone });
    const p = await ctx.newPage();
    // everything the status line says, with its time
    await p.addInitScript(() => { window.__said = []; const t0 = performance.now(); setInterval(() => { const x = [...document.querySelectorAll('[role=status].sr-only')].map((e) => e.textContent.trim()).filter(Boolean).join(' | '); const l = window.__said; if (x && (!l.length || l[l.length - 1][1] !== x)) l.push([Math.round((performance.now() - t0) / 100) / 10, x]); }, 100); });
    p.on('pageerror', (e) => console.log(`${it.name}: pageerror ${e.message.slice(0, 200)}`));
    await p.route((u) => !u.href.startsWith(base) && !u.href.startsWith('data:') && !u.href.startsWith('blob:'), (r) => r.abort());
    await p.goto(base + (it.hash || ''), { waitUntil: 'load' });
    await p.waitForTimeout(it.wait || 9000);
    console.log(`${it.name} start:`, JSON.stringify(await state(p)));
    for (const s of it.steps) {
      if (s[0] === 'click') { await p.mouse.move(s[1] - 12, s[2] - 9); await p.mouse.move(s[1], s[2], { steps: 3 }); await p.waitForTimeout(350); const c = await state(p); await p.mouse.click(s[1], s[2]); await p.waitForTimeout(2600); console.log(`${it.name} click ${s[1]},${s[2]} (cursor "${c.cursor}", tooltip "${c.tip}"):`, JSON.stringify(await state(p))); }
      if (s[0] === 'dbl') { await p.mouse.move(s[1], s[2]); await p.mouse.dblclick(s[1], s[2]); await p.waitForTimeout(2600); console.log(`${it.name} double click:`, JSON.stringify(await state(p))); }
      if (s[0] === 'tap') { await p.touchscreen.tap(s[1], s[2]); await p.waitForTimeout(2600); console.log(`${it.name} tap ${s[1]},${s[2]}:`, JSON.stringify(await state(p))); }
      if (s[0] === 'press') { await p.click(s[1]); await p.waitForTimeout(2200); console.log(`${it.name} press ${s[1]}:`, JSON.stringify(await state(p))); }
      if (s[0] === 'back') { await p.goBack(); await p.waitForTimeout(3000); console.log(`${it.name} back:`, JSON.stringify(await state(p))); }
      if (s[0] === 'wait') await p.waitForTimeout(s[1]);
      if (s[0] === 'shot') await p.screenshot({ path: path.join(outDir, `${it.name}-${s[1]}.png`) });
    }
    console.log(`${it.name} status line:`, JSON.stringify(await p.evaluate(() => window.__said)));
    await ctx.close();
  };
  const jobs = JSON.parse(fs.readFileSync(planFile, 'utf8'));
  const next = async () => { while (jobs.length) { const it = jobs.shift(); await one(it).catch((e) => console.log(it.name, 'failed', e.message.slice(0, 300))); } };
  await Promise.all([next(), next()]);
  await b.close();
  srv.close();
})();
