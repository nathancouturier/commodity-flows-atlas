// What the browser exposes of the atlas to assistive technology, printed for a person to read: a hand run, not a test.
//   BASE=<address of a dev server or a built site, with the slash> node web/scripts/a11y-run.cjs
//   (default http://localhost:5173/; WIDTHS=1440x900,820x1180,390x844 and PAGES=lane,route,... narrow the run; DETAIL=1 prints every table row)
// For a lane page, a route page, a passage page, a port page, the copper page, the passages board and the home page, at each
// width: the role and name of every chart with the paragraph and the table that follow it; the canvas's name and description;
// the first 24 stops of the Tab walk, the skip links included; the focus and the status line after Enter on a colour measure,
// a family header and a vessel class; the focus after Enter on Prices and on History and after Escape; the live regions that
// hold text; the console errors. It asserts nothing and exits 0: the source tests are in `npm test`. Chromium only: this is the
// tree of roles and names that one browser exposes, not what a person hears. Playwright must be installed where it runs
// (`NODE_PATH` if it is not found; exit code 2 if it is not). Nothing is written to the repository, and github.com is blocked.
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) { console.error('Playwright is not installed here: ' + e.message.split('\n')[0]); process.exit(2); }

const BASE = (process.env.BASE || 'http://localhost:5173/').replace(/\/?$/, '/');
const WIDTHS = (process.env.WIDTHS || '1440x900,820x1180,390x844').split(',').map((s) => s.split('x').map(Number));
const PAGES = {
  lane: '#c=crude-oil&sel=lane:crude-oil:SAU-CHN',
  route: '#sel=route:C3',
  passage: '#sel=chokepoint:hormuz',
  port: '#sel=infra:port-hedland:port',
  copper: '#sel=commodity:copper',
  board: '#f=freight&sel=board:chokepoints',
  home: '#',
};
const only = (process.env.PAGES || Object.keys(PAGES).join(',')).split(',');
const out = (...a) => console.log(...a);
const clip = (s, n = 400) => (s.length > n ? s.slice(0, n) + ' ...' : s);

// the status line's own node is watched from the start of every page, so that each sentence is read as it is written
const WATCH = () => {
  window.__said = [];
  const hook = () => {
    const n = document.querySelector('.app > div.sr-only[role="status"]');
    if (!n) return requestAnimationFrame(hook);
    new MutationObserver(() => n.textContent && window.__said.push(n.textContent)).observe(n, { childList: true, characterData: true, subtree: true });
  };
  addEventListener('DOMContentLoaded', hook);
};

async function open(b, hash, w, h, errs) {
  const p = await b.newPage({ viewport: { width: w, height: h } });
  await p.route('**/github.com/**', (r) => r.abort());
  p.on('console', (m) => m.type() === 'error' && errs.push(m.text().slice(0, 140)));
  p.on('pageerror', (e) => errs.push('pageerror ' + e.message.slice(0, 140)));
  await p.addInitScript(WATCH);
  await p.goto(BASE + hash, { waitUntil: 'load' });
  await p.waitForTimeout(5000);
  p.cdp = await p.context().newCDPSession(p);
  return p;
}

/** The role, name and states the browser exposes for the focused element. */
async function axOfFocus(p) {
  try {
    const { result } = await p.cdp.send('Runtime.evaluate', { expression: 'document.activeElement' });
    const { node } = await p.cdp.send('DOM.describeNode', { objectId: result.objectId });
    const a = (await p.cdp.send('Accessibility.getPartialAXTree', { backendNodeId: node.backendNodeId, fetchRelatives: false })).nodes[0];
    const st = (a.properties || []).filter((x) => ['expanded', 'pressed', 'checked', 'selected'].includes(x.name)).map((x) => `${x.name}=${x.value.value}`);
    return `${a.role?.value} "${clip(a.name?.value ?? '', 60)}" ${st.join(' ')}`.trim();
  } catch (e) { return 'unknown (' + e.message.slice(0, 40) + ')'; }
}

async function charts(p) {
  const list = await p.evaluate(() => [...document.querySelectorAll('[role="img"]')].map((im) => {
    const rows = [];
    const t = im.parentElement?.querySelector(':scope > .sr-only table');
    if (t) for (const tr of t.querySelectorAll('tr')) rows.push([...tr.children].map((c) => c.textContent.trim()).join(' | '));
    const next = im.nextElementSibling;
    return { cls: im.className?.baseVal ?? im.className, name: im.getAttribute('aria-label'), inside: im.querySelectorAll('button, input, a').length,
      para: next && next.tagName === 'P' ? next.textContent : null, hidden: next ? next.getAttribute('aria-hidden') : null,
      caption: t?.querySelector('caption')?.textContent ?? null, rows };
  }));
  if (!list.length) out('  charts: none');
  // identical images (the sparklines of a board) are printed once, with their number
  const same = (c) => JSON.stringify([c.cls, c.name, c.inside, c.para, c.caption]);
  for (const c of list.filter((c, i) => list.findIndex((d) => same(d) === same(c)) === i)) {
    const n = list.filter((d) => same(d) === same(c)).length;
    out(`  img.${String(c.cls).split(' ')[0]} "${c.name}" (controls inside: ${c.inside})${n > 1 ? ` x ${n}` : ''}`);
    if (c.para != null) out(`    paragraph (aria-hidden=${c.hidden}): ${clip(c.para)}`);
    if (c.caption != null) {
      out(`    table "${c.caption}": ${c.rows.length - 1} data rows`);
      for (const r of process.env.DETAIL ? c.rows : [c.rows[0], c.rows[1], c.rows[c.rows.length - 1]]) out(`      ${r}`);
    }
  }
}

async function canvas(p) {
  const r = await p.evaluate(() => {
    const cv = document.querySelector('canvas.maplibregl-canvas');
    const id = cv?.getAttribute('aria-describedby');
    const label = (s) => document.querySelector(s)?.getAttribute('aria-label') ?? null;
    const marks = [...document.querySelectorAll('.cp[role="button"]')];
    const text = (m) => (m.getAttribute('aria-describedby') ? document.getElementById(m.getAttribute('aria-describedby'))?.textContent ?? '' : '');
    const sample = marks.find((m) => text(m)) ?? marks[0];
    return { canvas: cv?.getAttribute('aria-label') ?? null, desc: id ? document.getElementById(id)?.textContent : null, hidden: id ? document.getElementById(id)?.getAttribute('aria-hidden') : null,
      main: label('main#map'), app: label('[role="application"]'), n: marks.length, described: marks.filter((m) => text(m)).length,
      sample: sample ? `"${sample.getAttribute('aria-label')}" described: ${text(sample) || '(none)'}` : null };
  });
  out(`  map: main "${r.main}" > application "${r.app}" > canvas "${r.canvas}" described (aria-hidden=${r.hidden}): ${clip(r.desc ?? '(none)')}`);
  out(`  chokepoint markers: ${r.n} buttons, ${r.described} with a description; e.g. ${r.sample ? clip(r.sample, 200) : 'none'}`);
}

async function live(p) {
  const regions = await p.evaluate(() => [...document.querySelectorAll('[role="status"], [aria-live]:not([aria-live="off"]), [role="alert"]')]
    .filter((n) => n.textContent.trim() && !n.closest('[aria-hidden="true"]')).map((n) => `${n.getAttribute('role') ?? 'live'}: ${n.textContent.trim().slice(0, 90)}`));
  out(`  live regions with text: ${regions.length ? regions.join(' // ') : 'none'}`);
}

async function tabWalk(p, n = 24) {
  await p.evaluate(() => document.activeElement?.blur());
  for (let i = 1; i <= n; i++) {
    await p.keyboard.press('Tab');
    await p.waitForTimeout(60);
    out(`    ${String(i).padStart(2)} ${await axOfFocus(p)}`);
  }
}

/** Runs one action from a fresh page and prints the focus and the sentences the status line wrote, after the time it needs. */
async function action(b, w, h, errs, label, hash, steps, wait = 3000) {
  const p = await open(b, hash, w, h, errs);
  try {
    const dd = (name) => p.locator('details.dd', { has: p.locator('summary .dd-name', { hasText: name }) });
    const openDd = async (name) => { await dd(name).locator('summary').first().focus(); await p.keyboard.press('Enter'); await p.waitForTimeout(300); };
    await steps({ p, dd, openDd });
    await p.waitForTimeout(wait);
    const said = await p.evaluate(() => window.__said);
    out(`  ${label}: focus ${await axOfFocus(p)}; status line: ${said.length ? said.map((s) => `"${s}"`).join(' then ') : 'nothing'}`);
  } catch (e) { out(`  ${label}: could not run (${e.message.split('\n')[0].slice(0, 100)})`); }
  await p.close();
}

async function drawers(b, w, h, errs) {
  for (const name of ['Prices', 'History']) {
    const p = await open(b, '#c=copper', w, h, errs);
    try {
      const btn = p.locator(`button.tool-btn[aria-label="${name}"]`);
      await btn.focus();
      await p.keyboard.press('Enter');
      // the focus is given in the first frame the drawer is visible: poll for it, so that a slow machine is not read as a failure
      let inDrawer = await axOfFocus(p);
      const t0 = Date.now();
      while (Date.now() - t0 < 8000 && /^button/.test(inDrawer)) { await p.waitForTimeout(250); inDrawer = await axOfFocus(p); }
      const took = Date.now() - t0;
      if (name === 'Prices') await p.waitForTimeout(2500);
      const names = await p.evaluate(() => [...document.querySelectorAll('.pd [role="img"]')].map((i) => i.getAttribute('aria-label')));
      await p.keyboard.press('Escape');
      await p.waitForTimeout(600);
      out(`  ${name}: after Enter focus ${inDrawer} (${took} ms)${names.length ? `; chart "${names.join('", "')}"` : ''}; after Escape focus ${await axOfFocus(p)}`);
    } catch (e) { out(`  ${name}: could not run (${e.message.split('\n')[0].slice(0, 100)})`); }
    await p.close();
  }
}

(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const errs = [];
  out(`a11y-run: ${BASE}  (Chromium ${b.version()}; no screen reader, Firefox or Safari)`);
  for (const [w, h] of WIDTHS) {
    out(`\n===== ${w}x${h} =====`);
    for (const [name, hash] of Object.entries(PAGES)) {
      if (!only.includes(name)) continue;
      out(`\n--- ${name} ${hash}`);
      const p = await open(b, hash, w, h, errs);
      if (['lane', 'route', 'passage', 'port'].includes(name)) await p.waitForSelector('[role="img"]', { timeout: 30000 }).catch(() => {});
      await p.waitForTimeout(500);
      await charts(p);
      await canvas(p);
      if (name === 'home') {
        out('  Tab walk, first 24 stops:');
        await tabWalk(p);
      }
      await live(p);
      await p.close();
    }
    out('\n--- focus and status line');
    await action(b, w, h, errs, 'Enter on a colour measure (Production)', '#c=copper&m=exports', async ({ p, dd, openDd }) => {
      await openDd('Colour countries by');
      await dd('Colour countries by').locator('.dd-body button.list-btn', { hasText: 'Production' }).focus();
      await p.keyboard.press('Enter');
    });
    await action(b, w, h, errs, 'Enter on a family header (Energy)', '#', async ({ p, openDd }) => {
      await openDd('All commodities');
      await p.locator('.fam-head', { hasText: 'Energy' }).first().focus();
      await p.keyboard.press('Enter');
    });
    await action(b, w, h, errs, 'Enter on a vessel class (the first)', '#', async ({ p, dd, openDd }) => {
      await openDd('Routes by vessel class');
      await dd('Routes by vessel class').locator('.dd-body button.list-btn').first().focus();
      await p.keyboard.press('Enter');
    });
    await drawers(b, w, h, errs);
  }
  out(`\nconsole errors: ${errs.length ? '\n  ' + [...new Set(errs)].join('\n  ') : 'none'}`);
  await b.close();
})();
