// Boxes that show nothing but take the pointer over the map: node hidden_boxes.cjs <dist> <name|WxH|hash> ...
// Every 8 px: the element under the point; when it is not the map, whether it or a parent up to the app paints anything there.
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const [, , dist, ...cases] = process.argv;
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.geojson': 'application/json', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { let f = path.join(dist, decodeURIComponent(q.url.split('?')[0])); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
(async () => {
  await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}/`;
  const b = await chromium.launch({ args: ['--disable-3d-apis'] });
  for (const c of cases) {
    const [name, size, hash, press] = c.split('|');
    const [w, h] = size.split('x').map(Number);
    const phone = w < 500;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: phone, hasTouch: phone });
    const p = await ctx.newPage();
    await p.route((u) => !u.href.startsWith(base) && !u.href.startsWith('data:') && !u.href.startsWith('blob:'), (r) => r.abort());
    await p.goto(base + (hash || ''), { waitUntil: 'load' }); await p.waitForTimeout(3500);
    if (press) for (const s of press.split('&&')) { await p.click(s, { timeout: 4000 }).catch((e) => console.log(name, 'press failed', s, e.message.slice(0, 80))); await p.waitForTimeout(900); }
    const res = await p.evaluate(() => {
      const paints = (e) => { const s = getComputedStyle(e); if (s.visibility === 'hidden' || +s.opacity === 0) return false; const bg = s.backgroundColor; const alpha = /rgba\((.*)\)/.exec(bg); return (bg !== 'transparent' && !(alpha && +alpha[1].split(',')[3] === 0)) || s.backgroundImage !== 'none' || s.backdropFilter !== 'none' && s.backdropFilter !== undefined && s.backdropFilter !== '' && s.backdropFilter !== 'none'; };
      const found = new Map(); let n = 0;
      for (let y = 4; y < innerHeight; y += 8) for (let x = 4; x < innerWidth; x += 8) {
        const e = document.elementFromPoint(x, y); n++;
        if (!e || e.closest('.map-root') && !e.closest('.maplibregl-control-container') || e === document.body || e === document.documentElement) continue;
        let a = e, painted = false; while (a && !a.classList?.contains('app')) { if (paints(a) || ['svg', 'path', 'circle', 'line', 'text', 'img', 'input'].includes(a.tagName.toLowerCase())) { painted = true; break; } a = a.parentElement; }
        if (painted) continue;
        const k = `${e.tagName.toLowerCase()}.${(e.className?.baseVal ?? e.className ?? '').toString().slice(0, 60)}`;
        const f = found.get(k) || { n: 0, x0: 1e9, y0: 1e9, x1: 0, y1: 0, box: (() => { const r = e.getBoundingClientRect(); return `${Math.round(r.left)},${Math.round(r.top)} ${Math.round(r.width)}x${Math.round(r.height)}`; })(), pts: [] };
        f.n++; f.x0 = Math.min(f.x0, x); f.y0 = Math.min(f.y0, y); f.x1 = Math.max(f.x1, x); f.y1 = Math.max(f.y1, y); if (f.pts.length < 3) f.pts.push(`${x},${y}`); found.set(k, f);
      }
      return { n, map: !!document.querySelector('.map-root'), found: [...found].map(([k, f]) => `${k} box ${f.box}: ${f.n} points of 8 px (${Math.round(f.n * 64 / 1000)}k px2) from ${f.x0},${f.y0} to ${f.x1},${f.y1}, e.g. ${f.pts.join(' ')}`) };
    });
    console.log(`== ${name} ${size} (${res.n} points, map ${res.map})`); for (const f of res.found) console.log('   ' + f);
    await ctx.close();
  }
  await b.close(); srv.close();
})();
