// Layout shift of a page while it loads on a phone, on a slow connection: node cls.cjs <dist> <runs> <hash>...
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const [, , dist, runs, ...hashes] = process.argv;
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.geojson': 'application/json', '.woff2': 'font/woff2', '.pbf': 'application/x-protobuf' };
const srv = http.createServer((q, r) => {
  let f = path.join(dist, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(path.resolve(dist))) { r.writeHead(403); return r.end(); }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(r);
});
(async () => {
  await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}/`;
  const b = await chromium.launch({ args: ['--disable-3d-apis'] });
  for (const hash of hashes) {
    const got = [];
    for (let k = 0; k < Number(runs); k++) {
      const ctx = await b.newContext({ viewport: { width: 412, height: 915 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
      const p = await ctx.newPage();
      await p.route((u) => !u.href.startsWith(base) && !u.href.startsWith('data:') && !u.href.startsWith('blob:'), (r) => r.abort());
      await p.addInitScript(() => {
        window.__s = [];
        new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__s.push([+e.value.toFixed(4), Math.round(e.startTime), (e.sources || []).slice(0, 2).map((s) => `${s.node?.nodeName ?? '?'}.${s.node?.className ?? ''} ${Math.round(s.previousRect.y)}>${Math.round(s.currentRect.y)}`).join(' | ')]); }).observe({ type: 'layout-shift', buffered: true });
      });
      const cdp = await ctx.newCDPSession(p);
      await cdp.send('Network.enable');
      await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6 * 1024 * 1024 / 8, uploadThroughput: 750 * 1024 / 8 });
      await p.goto(base + hash, { waitUntil: 'load' });
      await p.waitForTimeout(14000);
      const s = await p.evaluate(() => window.__s);
      got.push({ sum: +s.reduce((a, x) => a + x[0], 0).toFixed(4), top: s.sort((x, y) => y[0] - x[0]).slice(0, 2) });
      await ctx.close();
    }
    console.log(hash, got.map((g) => g.sum).join(' '), JSON.stringify(got[0].top).slice(0, 420));
  }
  await b.close();
  srv.close();
})();
