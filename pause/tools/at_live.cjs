// what stands under a point of the live site: node at_live.cjs WxH hash x,y ...
const { chromium } = require('playwright');
(async () => {
  const [size, hash, ...pts] = process.argv.slice(2); const [w, h] = size.split('x').map(Number);
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const p = await (await b.newContext({ viewport: { width: w, height: h } })).newPage();
  await p.goto('https://nathancouturier.github.io/commodity-flows-atlas/' + hash, { waitUntil: 'load' }); await p.waitForTimeout(12000);
  for (const s of pts) { const [x, y] = s.split(',').map(Number);
    console.log(s, await p.evaluate(([x, y]) => { const out = []; let e = document.elementFromPoint(x, y); for (let i = 0; e && i < 5; i++, e = e.parentElement) out.push(e.tagName.toLowerCase() + '.' + String(e.className?.baseVal ?? e.className).replace(/ /g, '.')); return out.join(' < ') + ' | ' + (document.elementFromPoint(x, y)?.textContent ?? '').trim().slice(0, 60); }, [x, y])); }
  await b.close();
})();
