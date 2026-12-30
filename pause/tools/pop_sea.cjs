// A list or a menu open over the map, then a click on empty sea: node pop_sea.cjs <dist>
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const [, , dist] = process.argv;
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.geojson': 'application/json', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { let f = path.join(dist, decodeURIComponent(q.url.split('?')[0])); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
(async () => {
  await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}/`;
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  await p.route((u) => !u.href.startsWith(base) && !u.href.startsWith('data:') && !u.href.startsWith('blob:'), (r) => r.abort());
  const st = () => p.evaluate(() => ({ hash: decodeURIComponent(location.hash), page: document.querySelector('aside.detail-panel.open .detail-title')?.textContent.trim() ?? null, list: !!document.querySelector('.search-results, .search [role=listbox]'), typed: document.querySelector('.search input')?.value, menu: document.querySelectorAll('details.dd[open]').length }));
  const seen = () => p.evaluate(() => ({ c: /c=crude-oil/.test(location.hash) ? 'crude-oil' : null, page: document.querySelector('aside.detail-panel.open .detail-title')?.textContent.trim() ?? null, search: !!document.querySelector('.sr-pop.on'), menu: document.querySelectorAll('.pd-pop').length, prices: !!document.querySelector('.pd.open') }));
  const open = async (h) => { await p.goto('about:blank'); await p.goto(base + h, { waitUntil: 'load' }); await p.waitForTimeout(8000); };
  await open('#f=energy&c=crude-oil&sel=commodity:crude-oil');
  await p.click('.search input'); await p.keyboard.type('copper', { delay: 40 }); await p.waitForTimeout(1200);
  console.log('Search open        ', JSON.stringify(await seen()));
  await p.mouse.click(560, 800); await p.waitForTimeout(2000);
  console.log('click on the sea 1 ', JSON.stringify(await seen()));
  await p.mouse.click(560, 800); await p.waitForTimeout(2000);
  console.log('click on the sea 2 ', JSON.stringify(await seen()));
  await open('#f=energy&c=crude-oil&sel=commodity:crude-oil');
  await p.getByRole('button', { name: 'Price history' }).first().click(); await p.waitForTimeout(3500);
  const add = p.locator('.pd-add').first(); await add.click(); await p.waitForTimeout(900);
  console.log('Add series open    ', JSON.stringify(await seen()));
  await p.mouse.click(560, 300); await p.waitForTimeout(2000);
  console.log('click on the sea 1 ', JSON.stringify(await seen()), JSON.stringify(await p.evaluate(() => { const e = document.elementFromPoint(560, 300); return e?.className?.toString().slice(0, 40); })));
  const pops = await p.locator('.pd-popper > button').count();
  if (pops) { await p.locator('.pd-popper > button').last().click(); await p.waitForTimeout(700); console.log('a menu open        ', JSON.stringify(await seen())); await p.mouse.click(560, 300); await p.waitForTimeout(1500); console.log('click on the sea 1 ', JSON.stringify(await seen())); }
  await p.mouse.click(560, 300); await p.waitForTimeout(2000);
  console.log('click on the sea 2 ', JSON.stringify(await seen()));
  await b.close(); srv.close();
})();
