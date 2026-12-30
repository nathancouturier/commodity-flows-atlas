// The Search list open over a commodity, then two clicks on empty sea, on the live site: node pop_live.cjs <base>
const { chromium } = require('playwright');
(async () => {
  const base = process.argv[2];
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  const seen = () => p.evaluate(() => ({ c: /c=crude-oil/.test(location.hash) ? 'crude-oil' : null, page: document.querySelector('aside.detail-panel.open .detail-title')?.textContent.trim() ?? null, search: !!document.querySelector('.sr-pop.on') }));
  await p.goto(base + '#f=energy&c=crude-oil&sel=commodity:crude-oil', { waitUntil: 'load' }); await p.waitForTimeout(14000);
  await p.click('.search input'); await p.keyboard.type('copper', { delay: 40 }); await p.waitForTimeout(1500);
  console.log('Search open        ', JSON.stringify(await seen()));
  await p.mouse.click(560, 800); await p.waitForTimeout(2500); console.log('click on the sea 1 ', JSON.stringify(await seen()));
  await p.mouse.click(560, 800); await p.waitForTimeout(2500); console.log('click on the sea 2 ', JSON.stringify(await seen()));
  await b.close();
})();
