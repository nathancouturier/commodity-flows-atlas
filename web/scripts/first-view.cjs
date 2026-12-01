/**
 * What the first view asks for, and when it gets it, on a slow connection. Run by hand (Playwright is not a dependency of the
 * project: `require('playwright')` has to resolve from where you run it); the checks of the repository do not run it.
 *
 *     node web/scripts/first-view.cjs <port> <label> <width> <height> <runs> [hash] [out]
 *
 * <port> is a static server of a built folder (node web/scripts/serve-dist.cjs <folder> <port>): the dev server is not a measure of the
 * first view. <hash> is the address's hash, with its "#" ('' for the default view). <out> is the JSON file written (default
 * <label>.json in the folder the script runs from). Environment: PAGE_FILES, a comma-separated list of path fragments (the page's own
 * data files for a starting hash: `commodities/copper.json,commodities/history/copper.json`), each reported with the time it was
 * received; SHOT, a path: a screenshot of the first run once the load has settled.
 *
 * The profile of the audit: 1.6 Mbit/s down, 750 kbit/s up, 150 ms of latency, processor 4 times slower, cache off, github.com
 * blocked. Read the comparisons between runs of the same series on the same machine, not the absolute figures. For each run:
 * requests and bytes, the first paint and the first text (paint entries), the time at which the panels hold text and the map canvas
 * exists, the layout shift, the time the country shapes, the last lane file (or the overview) with the route lines and the last asset
 * file were received, `dupes` (a URL asked for twice in one run) and `pageFiles`. Which requests are unused in a starting state is
 * left to the person reading the list: it is judged per starting hash.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const [port, label, W, H, RUNS, hash = '', outp] = process.argv.slice(2);
if (!port || !label || !W || !H || !RUNS) {
  console.error('usage: node first-view.cjs <port> <label> <width> <height> <runs> [hash] [out]');
  process.exit(2);
}
const base = `http://localhost:${port}/`;
const PAGE_FILES = (process.env.PAGE_FILES || '').split(',').map((s) => s.trim()).filter(Boolean);
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const results = [];
  for (let run = 0; run < Number(RUNS); run++) {
    const ctx = await browser.newContext({ viewport: { width: +W, height: +H }, deviceScaleFactor: +W < 600 ? 2 : 1, isMobile: +W < 600, hasTouch: +W < 600 });
    const page = await ctx.newPage();
    await ctx.route('**://github.com/**', (r) => r.abort());
    await page.addInitScript(() => {
      window.__m = { ui: null, canvas: null, longTasks: 0, lt: [], cls: 0 };
      new PerformanceObserver((l) => { for (const e of l.getEntries()) { window.__m.longTasks += e.duration; window.__m.lt.push([Math.round(e.startTime), Math.round(e.duration)]); } }).observe({ type: 'longtask', buffered: true });
      try {
        new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__m.cls += e.value; }).observe({ type: 'layout-shift', buffered: true });
      } catch { /* not supported */ }
      const check = () => {
        const app = document.getElementById('app');
        if (!app) return;
        if (window.__m.ui === null && app.innerText && app.innerText.length > 150) window.__m.ui = performance.now();
        if (window.__m.canvas === null && document.querySelector('canvas.maplibregl-canvas')) window.__m.canvas = performance.now();
      };
      new MutationObserver(check).observe(document, { childList: true, subtree: true, characterData: true });
    });
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
    await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6 * 1024 * 1024 / 8, uploadThroughput: 750 * 1024 / 8 });
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    const reqs = new Map();
    let t0 = null;
    cdp.on('Network.requestWillBeSent', (e) => { if (t0 === null) t0 = e.timestamp; reqs.set(e.requestId, { url: e.request.url.replace(base, '/'), start: e.timestamp - t0, prio: e.request.initialPriority, type: e.type, init: e.initiator.type }); });
    cdp.on('Network.responseReceived', (e) => { const r = reqs.get(e.requestId); if (r) { r.status = e.response.status; r.resp = e.timestamp - t0; r.enc = e.response.headers['content-encoding'] || ''; } });
    cdp.on('Network.loadingFinished', (e) => { const r = reqs.get(e.requestId); if (r) { r.end = e.timestamp - t0; r.bytes = e.encodedDataLength; } });
    const tNav = Date.now();
    await page.goto(base + hash, { waitUntil: 'commit' });
    // wait for quiet: nothing pending and no request finished for 2.5 s (at least 4 s in), 60 s at most
    let last = Date.now(), n = 0;
    for (let i = 0; i < 600; i++) {
      await new Promise((r) => setTimeout(r, 100));
      const fin = [...reqs.values()].filter((r) => r.end).length;
      if (fin !== n) { n = fin; last = Date.now(); }
      const pending = [...reqs.values()].filter((r) => !r.end).length;
      if (Date.now() - last > 2500 && pending === 0 && Date.now() - tNav > 4000) break;
    }
    const m = await page.evaluate(() => {
      const pe = performance.getEntriesByType('paint').map((p) => [p.name, Math.round(p.startTime)]);
      const nav = performance.getEntriesByType('navigation')[0];
      return { paint: pe, ui: window.__m.ui && Math.round(window.__m.ui), canvas: window.__m.canvas && Math.round(window.__m.canvas), cls: Math.round(window.__m.cls * 1000) / 1000, tbt: Math.round(window.__m.longTasks), lt: window.__m.lt.length, dcl: Math.round(nav.domContentLoadedEventEnd), load: Math.round(nav.loadEventEnd), resp: Math.round(nav.responseEnd), text: document.getElementById('app').innerText.length };
    });
    const list = [...reqs.values()].filter((r) => r.url.startsWith('/') && !r.url.startsWith('data:')).sort((a, b) => a.start - b.start);
    const total = list.reduce((a, r) => a + (r.bytes || 0), 0);
    const lastEnd = Math.max(...list.map((r) => r.end || 0));
    const ms = (s) => (s == null ? null : Math.round(s * 1000));
    const endOf = (re) => { const x = list.filter((r) => re.test(r.url)); return x.length ? ms(Math.max(...x.map((r) => r.end || 0))) : null; };
    const seen = new Map();
    for (const r of list) seen.set(r.url, (seen.get(r.url) || 0) + 1);
    const dupes = [...seen].filter(([, c]) => c > 1).map(([u, c]) => `${u} x${c}`);
    const pageFiles = {};
    for (const frag of PAGE_FILES) pageFiles[frag] = endOf(new RegExp(frag.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(\\?|$)'));
    const key = {
      shapes: endOf(/geo\/countries\.topo\.json/),
      seas: endOf(/geo\/seas\.json/),
      routeGeo: endOf(/freight\/routes\.geo\.json/),
      lastLane: endOf(/freight\/lanes/),
      lastAsset: endOf(/infrastructure\//),
    };
    results.push({ run, hash, m, key, dupes, pageFiles, count: list.length, total, lastEnd: Math.round(lastEnd * 1000), list: list.map((r) => ({ u: r.url, s: Math.round(r.start * 1000), e: r.end ? Math.round(r.end * 1000) : null, b: r.bytes, st: r.status, p: r.prio, enc: r.enc, init: r.init })) });
    if (run === 0 && process.env.SHOT) await page.screenshot({ path: process.env.SHOT });
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync(outp || `${label}.json`, JSON.stringify(results, null, 1));
  for (const r of results) console.log(label, 'run', r.run, JSON.stringify({ reqs: r.count, kB: Math.round(r.total / 1000), lastEnd: r.lastEnd, ...r.key, dupes: r.dupes, pageFiles: r.pageFiles, ...r.m, paint: undefined, fcp: (r.m.paint.find((p) => p[0] === 'first-contentful-paint') || [])[1], lt: undefined }));
})();
