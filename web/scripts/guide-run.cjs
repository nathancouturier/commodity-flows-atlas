#!/usr/bin/env node
/**
 * Hand run: the sentences of the Guide against the behaviour of the interface.
 *
 *   cd web && npx vite --port 5515 --strictPort        (a dev server: the map's own handlers are read from /src/map/controller.ts)
 *   BASE=http://localhost:5515/ node web/scripts/guide-run.cjs
 *
 * It is not a test and not part of `npm test`: GitHub's checks hold no browser. A person runs it before a release and reads what it prints
 * against the Guide (the About window, second tab), entry by entry. One line is printed for each behaviour, and the line starts with the id of the
 * entry of web/src/lib/guide.ts that it reads against: the id, what was done, what was seen. A line that starts with "!!" is a case where the
 * script's own expectation, written from the sentence of the Guide, did not hold: either the interface or the sentence has changed, and one of the
 * two is corrected. At the end it lists the ids of the Guide that no line above names (a new entry has no probe yet), the origins that were
 * asked for, and the storage of the browser. The exit code is 1 when a line starts with "!!", when an id has no line, or when a page error
 * was raised; it is 2 when Playwright or the server cannot be reached.
 *
 * What it does not do: it sends no request outside BASE (every other host is aborted, github.com included, and the hosts are listed at the end),
 * it writes no file (an optional LEGEND_REF=<folder> is only read: a folder of `<n>.html` files, the outerHTML of the legend in each state, to compare
 * with; without it each state prints a short fingerprint of its legend), and it needs no dependency but Playwright (NODE_PATH if it is not found).
 *   CASES=<ids>   with the escape group: run only the cases with these ids (CASES=5b,5c)
 *   ONLY=<word>   run only the groups whose name contains the word (about, screen, controls, map, pages, prices, pricetool, phone, keys, legend, escape)
 */
'use strict';
const crypto = require('crypto');
const fs = require('fs');
let chromium;
try {
  ({ chromium } = require('playwright'));
} catch (e) {
  console.error('Playwright is not installed here (set NODE_PATH to the folder that holds it).');
  process.exit(2);
}

let BASE = process.env.BASE || 'http://localhost:5173/';
if (!BASE.endsWith('/')) BASE += '/';
const ORIGIN = new URL(BASE).origin;
const ONLY = (process.env.ONLY || '').toLowerCase();
const LEGEND_REF = process.env.LEGEND_REF || '';

const lines = [];
const named = new Set();
const aborted = new Set();
const errors = [];
let flagged = 0;

/** One line: the Guide entry id, what was done, what was seen. ok === false marks the line "!!"; ok === null says that no expectation is coded. */
function say(id, did, saw, ok = true) {
  named.add(id);
  const flag = ok === false ? '!!' : ok === null ? '--' : 'ok';
  if (ok === false) flagged++;
  const line = `${flag} ${id} | ${did} | ${typeof saw === 'string' ? saw : JSON.stringify(saw)}`;
  lines.push(line);
  console.log(line);
}
const head = (t) => console.log(`\n== ${t}`);
const want = (name) => !ONLY || name.toLowerCase().includes(ONLY);

async function launch() {
  return chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
}

/** A page in its own context at a size; every request outside BASE is aborted. */
async function scene(browser, w, h, hash = '', opts = {}) {
  const touch = w < 500;
  const ctx = await browser.newContext({
    viewport: { width: w, height: h },
    isMobile: touch,
    hasTouch: touch,
    deviceScaleFactor: touch ? 2 : 1,
    permissions: opts.clipboard ? ['clipboard-read', 'clipboard-write'] : [],
  });
  // a made date for a page that reads the clock (a series is late when its next value is overdue): `new Date()` and Date.now() read it
  if (opts.date) {
    await ctx.addInitScript((iso) => {
      const fixed = new Date(iso).getTime();
      const Real = Date;
      class Fixed extends Real {
        constructor(...a) {
          if (a.length === 0) super(fixed);
          else super(...a);
        }
        static now() {
          return fixed;
        }
      }
      window.Date = Fixed;
    }, opts.date);
  }
  await ctx.route('**/*', (route) => {
    let u;
    try {
      u = new URL(route.request().url());
    } catch {
      return route.abort();
    }
    if (u.origin === ORIGIN) return route.continue();
    aborted.add(u.host);
    return route.abort();
  });
  const p = await ctx.newPage();
  p.on('pageerror', (e) => errors.push(`${w}x${h} ${String(e).split('\n')[0]}`));
  const s = { ctx, p, w, h, touch };
  await go(s, hash, opts.wait);
  return s;
}

async function go(s, hash = '', wait = 5000) {
  // from a blank page, so that every state starts from a fresh load (a change of the hash alone would keep the camera and the open panels)
  await s.p.goto('about:blank');
  await s.p.goto(BASE + hash, { waitUntil: 'load' });
  await s.p.waitForSelector('canvas.maplibregl-canvas', { timeout: 30000 });
  await s.p.waitForTimeout(wait);
}

const T = (ms) => new Promise((r) => setTimeout(r, ms));
const hashOf = (p) => p.evaluate(() => decodeURIComponent(location.hash));
const storageOf = (p) =>
  p.evaluate(async () => {
    const dbs = indexedDB.databases ? (await indexedDB.databases()).length : 0;
    const keys = await caches.keys();
    const sw = (await navigator.serviceWorker.getRegistrations()).length;
    return { local: localStorage.length, session: sessionStorage.length, cookie: document.cookie.length, indexedDB: dbs, caches: keys.length, serviceWorkers: sw, windowName: window.name.length };
  });
const storageOk = (st) => Object.values(st).every((v) => v === 0);

function mapInfo(p) {
  return p
    .evaluate(async () => {
      const { getMap } = await import('/src/map/controller.ts');
      const m = getMap();
      const c = m.getCenter();
      return { lng: +c.lng.toFixed(2), lat: +c.lat.toFixed(2), zoom: +m.getZoom().toFixed(2), bearing: +m.getBearing().toFixed(2), pitch: +m.getPitch().toFixed(2) };
    })
    .catch(() => null);
}
/** The map's state once it has stopped moving (the map reports no movement and two readings, 400 ms apart, are equal). */
async function settledInfo(p, max = 40) {
  const read = () =>
    p
      .evaluate(async () => {
        const { getMap } = await import('/src/map/controller.ts');
        return getMap().isMoving();
      })
      .catch(() => false);
  let prev = '';
  for (let i = 0; i < max; i++) {
    await T(400);
    const cur = JSON.stringify(await mapInfo(p));
    if (cur === prev && !(await read())) return JSON.parse(cur);
    prev = cur;
  }
  return JSON.parse(prev);
}
const jump = (p, o) =>
  p.evaluate(async (o) => {
    const { getMap } = await import('/src/map/controller.ts');
    getMap().jumpTo(o);
  }, o);

/** What is open, in one object, and where the focus is. */
function snapshot(p) {
  return p.evaluate(() => {
    const q = (s) => document.querySelector(s);
    const ae = document.activeElement;
    const name = (el) => {
      if (!el || el === document.body) return 'body';
      let t = el.tagName.toLowerCase();
      const al = el.getAttribute('aria-label');
      if (al) t += '[' + al + ']';
      else if (el.tagName === 'SUMMARY' || el.tagName === 'BUTTON' || el.tagName === 'A') t += '"' + (el.textContent || '').trim().slice(0, 24) + '"';
      const c = typeof el.className === 'string' ? el.className.trim().split(/\s+/)[0] : '';
      return c ? t + '.' + c : t;
    };
    const input = q('.search input[role=combobox]');
    const open = [];
    const dd = [...document.querySelectorAll('details.dd[open]')];
    if (dd.length) open.push('dropdown');
    if (input && (input.value || q('.sr-chip') || input.getAttribute('aria-expanded') === 'true' || q('.search.over'))) open.push('search');
    if (q('.pd-pop:not(.pdo-pop)')) open.push('picker');
    if (q('.pdo-pop')) open.push('window');
    if (q('.pb')) open.push('board');
    if (q('.pd.open')) open.push('explorer');
    if (q('aside.detail-panel.open')) open.push('page');
    if (q('.app.tl-open')) open.push('timeline');
    if (q('dialog.about[open]')) open.push('about');
    if (q('.cov-reason')) open.push('reason');
    return { open, focus: name(ae) };
  });
}

/** Press Escape n times; return the open layers after each press and where the focus is. */
async function escapes(p, n) {
  const seq = [await snapshot(p)];
  for (let i = 0; i < n; i++) {
    await p.keyboard.press('Escape');
    await p.waitForTimeout(450);
    seq.push(await snapshot(p));
  }
  return seq;
}
const showSeq = (seq) => seq.map((s, i) => `${i === 0 ? 'before' : 'Esc' + i}: ${s.open.join('+') || 'nothing'} (focus ${s.focus})`).join(' ; ');
const sameSet = (a, b) => [...a].sort().join('+') === [...b].sort().join('+');

/** The Guide as the app holds it (the dev server serves the module): every entry id. */
async function guideIds(p) {
  try {
    return await p.evaluate(async () => {
      const g = await import('/src/lib/guide.ts');
      return g.GUIDE.flatMap((s) => s.entries.map((e) => e.id));
    });
  } catch {
    return null;
  }
}

const GROUPS = [];

// ---------------------------------------------------------------------------------------------------------------------------------------------
// The first screen of the About window, the title, the phone's label, the Guide tab and what the page stores (three sizes)
GROUPS.push([
  'about',
  async (browser) => {
    for (const [w, h] of [
      [1440, 900],
      [820, 1180],
      [390, 844],
    ]) {
      const size = `${w}x${h}`;
      const s = await scene(browser, w, h);
      const p = s.p;
      const hash0 = await hashOf(p);
      const title = await p.title();
      const brand = await p.evaluate(() => document.querySelector('meta[property="og:site_name"]')?.content || '');
      say('about:title', `${size}: read the home tab's title`, title, title.startsWith(brand) && /freight/i.test(title) && title !== brand);
      if (s.touch) {
        const lab = await p.evaluate(() => {
          const e = document.querySelector('.sheet-summary');
          return e ? { text: e.textContent.trim(), fits: e.scrollWidth <= e.clientWidth, oneLine: e.getClientRects().length <= 1 && e.getBoundingClientRect().height < 30 } : null;
        });
        say('about:phone-label', `${size}: read the label of the Controls sheet`, lab, !!lab && /freight/i.test(lab.text) && lab.fits && lab.oneLine);
      }
      // the five counts in Search's list of kinds
      if (s.touch) await p.click('button[aria-label=Search]');
      else await p.click('.search input');
      await p.waitForSelector('.sr-kind', { timeout: 20000 });
      await p.waitForTimeout(600);
      const kinds = await p.evaluate(() => Object.fromEntries([...document.querySelectorAll('.sr-kind')].map((e) => [e.querySelector('.sr-label').textContent.trim(), +e.querySelector('.sr-badge').textContent.replace(/\D/g, '')])));
      await p.keyboard.press('Escape');
      await p.waitForTimeout(500);
      // the same counts in the files, by the rule of the page that loads the assets
      const files = await p.evaluate(async () => {
        const j = (f) => fetch('data/' + f).then((r) => r.json());
        const src = await (await fetch('src/map/modules/infrastructure.ts')).text();
        const names = [...(/const FILES = \[([^\]]*)\]/.exec(src)?.[1] ?? '').matchAll(/['"]([a-z]+)['"]/g)].map((m) => m[1]);
        const seen = new Set();
        let infra = 0;
        const lc = (g) => (g.type === 'LineString' ? g.coordinates : g.type === 'MultiLineString' ? g.coordinates.flat() : []);
        for (const n of names) {
          const r = await fetch(`data/infrastructure/${n}.geojson`);
          if (!r.ok) continue;
          for (const f of (await r.json()).features || []) {
            const pr = f.properties;
            if (!pr || !pr.id || !f.geometry) continue;
            const k = `${pr.type}:${pr.id}`;
            if (seen.has(k)) continue;
            seen.add(k);
            if (f.geometry.type !== 'Point' && !lc(f.geometry).length) continue;
            infra++;
          }
        }
        return { Commodities: (await j('commodities/index.json')).length, 'Freight routes': (await j('freight/routes.json')).length, 'Vessel classes': (await j('freight/vessel-classes.json')).length, Chokepoints: (await j('freight/chokepoints.json')).length, Infrastructure: infra };
      });
      // the About window
      await p.click('button[aria-label=About]');
      await p.waitForSelector('dialog.about[open]', { timeout: 30000 });
      await p.waitForTimeout(1500);
      const a = await p.evaluate(() => {
        const body = document.querySelector('#about-panel');
        const br = body.getBoundingClientRect();
        const hs = [...body.querySelectorAll('h3')].map((x) => [x.innerText.trim(), Math.round(x.getBoundingClientRect().top - br.top + body.scrollTop)]);
        const m = /holds ([\d,]+) commodities, ([\d,]+) freight routes, ([\d,]+) vessel classes, ([\d,]+) chokepoints and ([\d,]+) infrastructure assets/.exec(body.innerText);
        const n = (i) => (m ? +m[i].replace(/,/g, '') : null);
        return { first: hs[0], second: hs[1], third: hs[2], news: hs.find((x) => x[0] === 'What changed'), bodyH: body.clientHeight, counts: { Commodities: n(1), 'Freight routes': n(2), 'Vessel classes': n(3), Chokepoints: n(4), Infrastructure: n(5) }, tabs: [...document.querySelectorAll('[role=tab]')].map((t) => t.textContent.trim()) };
      });
      say('about:first-screen', `${size}: opened About, measured the headings in the body (px from its top)`, { 'What the atlas is': a.first, 'What it does not do': a.third, 'What changed': a.news, bodyHeight: a.bodyH }, /^what the atlas is$/i.test(a.first[0]) && a.first[1] <= 60 && (w !== 1440 || (a.third && a.third[1] < 600)));
      const same = Object.keys(files).every((k) => files[k] === kinds[k] && files[k] === a.counts[k]);
      say('about:counts', `${size}: the five counts of the About tab, of Search's "Browse by kind", of the files`, { about: a.counts, search: kinds, files }, same);
      say('topbar-about', `${size}: pressed About`, `the window is open on "${a.tabs.length ? a.tabs[0] : ''}"; tabs: ${a.tabs.join(', ')}`, a.tabs[0] === 'About' && a.tabs[1] === 'Guide');
      // the Guide: from its button, from the arrow key
      const sel = () => p.evaluate(() => document.querySelector('[role=tab][aria-selected=true]')?.textContent.trim() ?? null);
      await p.click('.about-body button.about-link:has-text("Guide")');
      await p.waitForTimeout(500);
      const viaButton = await sel();
      await p.click('#about-tab-about');
      await p.focus('#about-tab-about');
      await p.keyboard.press('ArrowRight');
      const viaKey = await sel();
      const gl = await p.evaluate(() => {
        const body = document.querySelector('#about-panel');
        const row = document.querySelector('.guide-row');
        const dt = row.querySelector('dt').getBoundingClientRect();
        const dd = row.querySelector('dd').getBoundingClientRect();
        const tabs = document.querySelector('.about-tabs');
        const g = document.querySelector('#about-tab-guide').getBoundingClientRect();
        const heads = [...body.querySelectorAll('h3')].map((x) => x.innerText.trim());
        return { stacked: dd.top > dt.top + 4 && Math.abs(dd.left - dt.left) < 4, beside: Math.abs(dd.top - dt.top) < 12 && dd.left > dt.right, bodyScroll: [body.scrollWidth, body.clientWidth], docScroll: [document.documentElement.scrollWidth, document.documentElement.clientWidth], guideTabRight: Math.round(g.right), rowWidth: tabs.clientWidth, rowScrollLeft: tabs.scrollLeft, sections: heads };
      });
      const lay = w < 640 ? gl.stacked : gl.beside;
      say('about:guide-layout', `${size}: opened the Guide by the arrow key (and from the Guide button of the About tab), measured the layout`, { viaButton, viaKey, ...gl }, viaButton === 'Guide' && viaKey === 'Guide' && lay && gl.bodyScroll[0] <= gl.bodyScroll[1] && gl.docScroll[0] <= gl.docScroll[1] && gl.guideTabRight <= gl.rowWidth && gl.rowScrollLeft === 0);
      const hashDuring = await hashOf(p);
      await p.keyboard.press('Escape');
      await p.waitForTimeout(600);
      const after = await p.evaluate(() => ({ open: !!document.querySelector('dialog.about[open]'), focus: document.activeElement?.getAttribute('aria-label') || document.activeElement?.tagName }));
      say('about:escape', `${size}: pressed Escape in the About window`, { ...after, hashBefore: hash0, hashDuring, hashAfter: await hashOf(p) }, !after.open && after.focus === 'About' && hash0 === hashDuring && hash0 === (await hashOf(p)));
      const st = await storageOf(p);
      say('about:storage', `${size}: read the browser's stores after opening, switching and closing`, st, storageOk(st));
      await s.ctx.close();
    }
  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// The screen: the name, Search, Prices, History, the places of the Controls, the legend, the map's buttons and a page (desktop and phone)
GROUPS.push([
  'screen',
  async (browser) => {
    const rect = (p, sel) =>
      p.evaluate((sel) => {
        const e = document.querySelector(sel);
        if (!e) return null;
        const r = e.getBoundingClientRect();
        const cs = getComputedStyle(e);
        return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom), width: Math.round(r.width), height: Math.round(r.height), shown: cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 };
      }, sel);
    for (const [w, h] of [
      [1440, 900],
      [390, 844],
    ]) {
      const size = `${w}x${h}`;
      const phone = w < 500;
      const s = await scene(browser, w, h, '#c=copper&m=production');
      const p = s.p;
      // the name: a click loads the page again, and the bar is read once it is drawn
      const home = async () => {
        await p.click('.brand-link');
        await p.waitForTimeout(1200);
        await p.waitForSelector('button.search-tool', { state: 'attached', timeout: 30000 });
      };
      await home();
      say('topbar-name', `${size}: opened copper, clicked the name`, { hash: await hashOf(p), url: p.url() }, (await hashOf(p)) === '' && p.url() === BASE);
      // Search: a field on a desktop, a button on a phone, and the list of kinds with their counts
      const field = await rect(p, '.search input');
      const button = await rect(p, 'button.search-tool');
      if (phone) await p.click('button[aria-label=Search]');
      else await p.focus('.search input');
      await p.waitForSelector('.sr-kind', { timeout: 20000 });
      const kinds = await p.evaluate(() => [...document.querySelectorAll('.sr-kind .sr-label')].map((e) => e.textContent.trim()));
      say('topbar-search', `${size}: looked for the field and the button, focused the empty field (opened the button on a phone)`, { fieldShown: field && field.shown, buttonShown: button && button.shown, kinds }, phone ? !(field && field.shown) && !!(button && button.shown) && kinds.length > 5 : !!(field && field.shown) && !(button && button.shown) && kinds.length > 5);
      // a French name with and without its accent, a word with no page, the largest lane first
      const typed = async (q) => {
        await p.fill('.search input', q);
        await p.waitForTimeout(700);
        return p.evaluate(() => ({ line: document.querySelector('.sr-msg')?.textContent ?? null, first: document.querySelector('.sr-pop [role=option] .sr-label')?.textContent ?? null }));
      };
      const [accent, plain, none] = [await typed('blé'), await typed('ble'), await typed('petcoke')];
      const largest = await p.evaluate(async () => {
        const { lanes } = await (await fetch('data/freight/search.json')).json();
        const all = Object.entries(lanes).flatMap(([g, from]) => Object.entries(from).flatMap(([o, to]) => Object.entries(to).map(([d, mt]) => ({ id: `${g}:${o}-${d}`, mt, china: o === 'CHN' || d === 'CHN' }))));
        return all.filter((l) => l.china).sort((a, b) => b.mt - a.mt)[0].id;
      });
      await typed('china');
      await p.click('.sr-pop [aria-label=Lanes] [role=option]');
      await p.waitForTimeout(800);
      const opened = decodeURIComponent(await hashOf(p));
      say('topbar-search', `${size}: typed "blé", "ble" and "petcoke", then "china" and opened its first lane`, { accent, plain, none, largest, opened }, accent.first === 'Wheat' && plain.first === 'Wheat' && none.line === 'No page for petcoke in the atlas.' && opened.includes(`sel=lane:${largest}`));
      await home();
      // Prices and History: the same button opens and closes
      for (const [label, probe, id] of [
        ['Prices', '.pd.open', 'topbar-prices'],
        ['History', '.app.tl-open', 'topbar-history'],
      ]) {
        await p.click(`button[aria-label=${label}]`);
        await p.waitForTimeout(label === 'Prices' ? 2500 : 1500);
        const on = await p.evaluate(([b, pr]) => ({ pressed: document.querySelector(`button[aria-label=${b}]`).getAttribute('aria-pressed'), open: !!document.querySelector(pr) }), [label, probe]);
        await p.click(`button[aria-label=${label}]`);
        await p.waitForTimeout(800);
        const off = await p.evaluate(([b, pr]) => ({ pressed: document.querySelector(`button[aria-label=${b}]`).getAttribute('aria-pressed'), open: !!document.querySelector(pr) }), [label, probe]);
        say(id, `${size}: pressed ${label}, then pressed it again`, { first: on, second: off }, on.pressed === 'true' && on.open && off.pressed === 'false' && !off.open);
      }
      // Controls and Legend: where they are
      const ctl = await rect(p, '.side-panel');
      const dock = await rect(p, '.legend-dock');
      const pill = await rect(p, '.legend-pill');
      if (phone) {
        say('place-controls', `${size}: read the box of the Controls`, ctl, !!ctl && ctl.width >= w - 4 && ctl.bottom >= h - 4 && ctl.top > h / 3);
        const folded = await p.evaluate(() => document.querySelector('.legend-dock')?.innerText.replace(/\s+/g, ' ').trim().length);
        say('place-legend', `${size}: read the legend's button and what shows before it is pressed`, { pill, textLengthWhenFolded: folded, dock }, !!pill && pill.left < 40 && pill.top < 120 && folded < 20);
      } else {
        say('place-controls', `${size}: read the box of the Controls`, ctl, !!ctl && ctl.left < 40 && ctl.top < 140);
        say('place-legend', `${size}: read the box of the legend`, dock, !!dock && dock.left < 40 && dock.bottom > h - 60);
      }
      // the map's buttons: at the top right, Reset view under the zoom buttons
      const zin = await rect(p, 'button.maplibregl-ctrl-zoom-in');
      const zout = await rect(p, 'button.maplibregl-ctrl-zoom-out');
      const reset = await rect(p, 'button.reset-view');
      say('place-map', `${size}: read the boxes of the zoom buttons and of Reset view`, { zin, zout, reset }, !!(zin && zout && reset) && zin.right > w - 40 && zin.top < 140 && reset.top >= zout.bottom - 2);
      // a page: right on a desktop, a bottom sheet on a phone
      await go(s, '#c=copper&m=production&sel=commodity:copper', 6000);
      await p.waitForSelector('aside.detail-panel.open', { timeout: 30000 });
      await p.waitForTimeout(1500);
      const pg = await rect(p, 'aside.detail-panel.open');
      say('place-page', `${size}: opened the page of copper by its address, read its box`, pg, phone ? !!pg && pg.width >= w - 4 && pg.top > h / 4 : !!pg && pg.right >= w - 24 && pg.left > w / 2);
      await s.ctx.close();
    }
  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// The six dropdowns of the Controls (a desktop screen)
GROUPS.push([
  'controls',
  async (browser) => {
    const openDd = async (p, name) => {
      const d = p.locator('details.dd', { has: p.locator('.dd-name', { hasText: new RegExp('^' + name + '$') }) });
      if (!(await d.evaluate((e) => e.open))) await d.locator(':scope > summary').click();
      await p.waitForTimeout(400);
      return d;
    };
    const s = await scene(browser, 1440, 900);
    const p = s.p;
    const names = await p.evaluate(() => [...document.querySelectorAll('details.dd .dd-name')].map((e) => e.textContent.trim()));
    say('dropdown-names', 'listed the dropdowns of the Controls on the opening view', names, names.length === 6);
    // All commodities
    let d = await openDd(p, 'All commodities');
    const fams = await d.locator('.fam-head').evaluateAll((es) => es.map((e) => e.firstChild.textContent.trim()));
    await d.locator('.list-btn', { hasText: /^Copper/ }).first().click();
    await p.waitForSelector('aside.detail-panel.open .detail-title', { timeout: 30000 }).catch(() => null);
    await p.waitForTimeout(1000);
    const hCu = await hashOf(p);
    const pageCu = await p.evaluate(() => document.querySelector('aside.detail-panel.open .detail-title')?.textContent.trim() ?? null);
    d = await openDd(p, 'All commodities');
    await d.locator('.list-btn', { hasText: /^LNG/ }).first().click();
    await p.waitForTimeout(3500);
    const hLng = await hashOf(p);
    d = await openDd(p, 'All commodities');
    await d.locator('.fam-head', { hasText: 'Energy' }).click();
    await p.waitForTimeout(1500);
    const hFam = await hashOf(p);
    say('dropdown-commodities', 'opened All commodities: the Energy header, then Copper, then LNG', { families: fams, afterEnergy: hFam, afterCopper: hCu, pageOfCopper: pageCu, afterLng: hLng }, /f=energy/.test(hFam) && /c=copper/.test(hCu) && /m=production/.test(hCu) && pageCu === 'Copper' && /c=lng/.test(hLng));
    // Routes by vessel class
    await go(s, '', 4000);
    d = await openDd(p, 'Routes by vessel class');
    const nowRow = () => p.evaluate(() => { const e = document.querySelector('.fn-entry'); const dd = [...document.querySelectorAll('details.dd')].find((x) => x.querySelector('.dd-name')?.textContent.trim() === 'Routes by vessel class'); if (!e || !dd) return null; return { insideTheDropdown: dd.contains(e), pixelsBelowTheDropdown: Math.round(e.getBoundingClientRect().top - dd.getBoundingClientRect().bottom) }; });
    const homeHasNow = await nowRow();
    d = await openDd(p, 'Routes by vessel class');
    await d.locator('.fam-head', { hasText: 'Freight' }).click();
    await p.waitForTimeout(1500);
    const hFreight = await hashOf(p);
    const freightHasNow = await nowRow();
    d = await openDd(p, 'Routes by vessel class');
    await d.locator('.list-btn', { hasText: /^Capesize/ }).first().click();
    await p.waitForTimeout(3500);
    const hCape = await hashOf(p);
    say('dropdown-freight', 'opened Routes by vessel class: the Freight header, then Capesize', { freightMarketNowRowOnTheHomeView: homeHasNow, afterFreight: hFreight, freightMarketNowRowOnTheFreightView: freightHasNow, afterCapesize: hCape }, /f=freight/.test(hFreight) && !!freightHasNow && !homeHasNow && /v=capesize/.test(hCape) && /sel=vessel:capesize/.test(hCape));
    // Route finder
    await go(s, '', 4000);
    d = await openDd(p, 'Route finder');
    const sels = d.locator('select.rf-select');
    await sels.nth(0).selectOption({ label: 'Iron ore' });
    await p.waitForTimeout(800);
    await sels.nth(1).selectOption({ index: 1 });
    await p.waitForTimeout(800);
    await sels.nth(2).selectOption({ index: 1 });
    await p.waitForTimeout(2500);
    const rf = await d.evaluate((e) => e.innerText);
    say('dropdown-finder', 'opened the Route finder: iron ore, the first origin, the first destination', { hash: await hashOf(p), sections: ['TYPICAL VESSEL CLASS', 'CHOKEPOINTS CROSSED', 'ROUTES ON THIS CORRIDOR'].map((t) => [t, rf.toUpperCase().includes(t)]) }, ['TYPICAL VESSEL CLASS', 'CHOKEPOINTS CROSSED', 'ROUTES ON THIS CORRIDOR'].every((t) => rf.toUpperCase().includes(t)));
    // Map layers
    await go(s, '', 4000);
    d = await openDd(p, 'Map layers');
    const sw = await d.locator('button[role=switch]').evaluateAll((es) => es.map((e) => [e.textContent.trim(), e.getAttribute('aria-checked'), !!e.title]));
    // the hover text of each switch is the description the Guide prints under the entry
    const sameText = await p
      .evaluate(async () => {
        const { LAYERS } = await import('/src/components/LayerSwitches.tsx');
        const titles = [...document.querySelectorAll('details.dd[open] button[role=switch]')].map((e) => [e.textContent.trim(), e.title]);
        return LAYERS.every((l) => titles.some((t) => t[0] === l.label && t[1] === l.desc));
      })
      .catch(() => null);
    // every layer is drawn at the start; "Show all routes" comes with a commodity
    const LAYER_NAMES = ['Physical flows', 'Freight routes', 'Chokepoints', 'Infrastructure'];
    const drawnAtStart = sw.filter((x) => x[1] === 'true').map((x) => x[0]);
    const hBefore = await hashOf(p);
    await d.locator('button[role=switch]', { hasText: 'Chokepoints' }).click();
    await p.waitForTimeout(700);
    const cpOff = await p.evaluate(() => [...document.querySelectorAll('.cp')].filter((e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && getComputedStyle(e).opacity !== '0').length);
    const hAfter = await hashOf(p);
    await d.locator('button[role=switch]', { hasText: 'Chokepoints' }).click();
    await p.waitForTimeout(500);
    await go(s, '#c=iron-ore', 5000);
    d = await openDd(p, 'Map layers');
    const swOre = await d.locator('button[role=switch]').evaluateAll((es) => es.map((e) => [e.textContent.trim(), e.getAttribute('aria-checked')]));
    const drawnRoutes = () =>
      p.evaluate(async () => {
        const { lineCounts } = await import('/src/lib/store.ts');
        return lineCounts.value.routes?.n ?? null;
      }).catch(() => null);
    const oreRoutes = await drawnRoutes();
    await d.locator('button[role=switch]', { hasText: 'Show all routes' }).click();
    await p.waitForTimeout(2500);
    const allRoutes = await drawnRoutes();
    const oreOn = swOre.filter((x) => x[1] === 'true').map((x) => x[0]);
    say('dropdown-layers', 'opened Map layers on the opening view: read the switches, turned Chokepoints off and on; on iron ore, read them and turned Show all routes on', { switches: sw, onIronOre: swOre, hoverTextIsTheDescriptionOfTheGuide: sameText, visibleMarkersWithTheLayerOff: cpOff, hashBefore: hBefore, hashAfter: hAfter, routesOfIronOre: oreRoutes, allRoutes }, sw.length === LAYER_NAMES.length && sw.every((x) => x[2]) && JSON.stringify(drawnAtStart) === JSON.stringify(LAYER_NAMES) && swOre.length === LAYER_NAMES.length + 1 && JSON.stringify(oreOn) === JSON.stringify(LAYER_NAMES) && sameText !== false && cpOff === 0 && hBefore === hAfter && (oreRoutes === null || (oreRoutes > 0 && allRoutes > oreRoutes)));
    // Infrastructure types
    await go(s, '#c=copper&m=production', 5000);
    d = await openDd(p, 'Infrastructure types');
    const chipsCu = await d.locator('.chip-infra').evaluateAll((es) => es.map((e) => e.textContent.trim()));
    const chipTitle = await d.locator('.chip-infra').first().getAttribute('title');
    await d.locator('.chip-infra').first().click();
    await p.waitForTimeout(500);
    const pressed = await d.locator('.chip-infra').first().getAttribute('aria-pressed');
    await d.locator('.chip-infra').first().click();
    await go(s, '#f=energy', 5000);
    d = await openDd(p, 'Infrastructure types');
    const chipsEn = await d.locator('.chip-infra').evaluateAll((es) => es.map((e) => e.textContent.trim()));
    const dMap = await openDd(p, 'Map layers');
    await dMap.locator('button[role=switch]', { hasText: 'Infrastructure' }).click();
    await p.waitForTimeout(700);
    const ddGone = await p.evaluate(() => ![...document.querySelectorAll('.dd-name')].some((e) => e.textContent.trim() === 'Infrastructure types'));
    say('dropdown-infrastructure', 'opened Infrastructure types on copper and on the energy family, pressed a chip twice, turned the Infrastructure layer off', { copper: chipsCu, energy: chipsEn, firstChipTitle: chipTitle, pressedAfterOneClick: pressed, listGoneWithTheLayerOff: ddGone }, chipsCu.length >= 2 && JSON.stringify(chipsCu) !== JSON.stringify(chipsEn) && pressed === 'false' && ddGone);
    // Colour countries by
    const colour = async (hash) => {
      await go(s, hash, 5000);
      const dd = await openDd(p, 'Colour countries by');
      return dd.locator('[role=group] button').evaluateAll((es) => es.map((e) => [e.textContent.trim(), e.disabled, e.title]));
    };
    const none = await colour('');
    const cu = await colour('#c=copper&m=production');
    const lng = await colour('#c=lng&m=exports');
    const noneOk = none[0][0] === 'Off' && !none[0][1] && none.slice(1).every((o) => o[1] && o[2] === 'Choose a commodity first');
    const cuOk = cu.every((o) => !o[1]);
    const lngOff = lng.filter((o) => o[1]);
    say('dropdown-colour', 'opened Colour countries by with no commodity, with copper and with LNG', { noCommodity: none.map((o) => `${o[0]}${o[1] ? ' (greyed: ' + o[2] + ')' : ''}`), copper: cu.map((o) => `${o[0]}${o[1] ? ' (greyed)' : ''}`), lng: lng.map((o) => `${o[0]}${o[1] ? ' (greyed: ' + o[2] + ')' : ''}`) }, noneOk && cuOk && lngOff.length > 0 && lngOff.every((o) => /no free country-level data/i.test(o[2])));
    await s.ctx.close();
  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// The legend: the same twenty-two states every time (a fingerprint of the legend's markup in each; compared with a folder of earlier markup when
// LEGEND_REF is set), and the four entries of the Guide that rest on what the legend draws
const D = [1440, 900];
const M = [390, 844];
const LEGEND_STATES = [
  ['1', D, '', 'the opening view'],
  ['2', D, '#c=copper&m=production', 'copper, production'],
  ['3', D, '#c=copper&m=production&y=2018', 'copper, production, 2018'],
  ['4', D, '#f=freight', 'freight'],
  ['5', D, '#c=crude-oil&sel=route:C3', 'crude oil, route C3'],
  ['6a', M, '', 'phone, folded'],
  ['6b', M, '', 'phone, opened', true],
  ['7a', D, '#c=aluminium', 'aluminium'],
  ['7b', D, '#c=thermal-coal', 'thermal coal'],
  ['7c', D, '#c=aluminium&sel=country:CHN', 'aluminium, China'],
  ['8a', D, '#c=coal', 'an id that is not a commodity'],
  ['8b', D, '#c=copper&m=production&sel=country:CHL', 'copper, Chile'],
  ['8c', D, '#c=iron-ore&m=exports', 'iron ore, exports'],
  ['8d', D, '#f=energy&m=production', 'the energy family, production'],
  ['8e', D, '#c=wheat&y=2010', 'wheat, 2010'],
  ['8f', D, '#c=lng&m=production&y=2018', 'LNG, production, 2018'],
  ['8g', D, '#sel=chokepoint:hormuz', 'Hormuz'],
  ['8h', D, '#c=bauxite&sel=country:GIN', 'bauxite, Guinea'],
  ['9a', D, '#c=lead&m=production', 'lead'],
  ['9b', D, '#c=cobalt&m=production', 'cobalt'],
  ['9c', D, '#c=lithium&m=production&y=2005', 'lithium, 2005'],
  ['9d', D, '#c=phosphate&m=production&y=2005', 'phosphate, 2005'],
];
GROUPS.push([
  'legend',
  async (browser) => {
    const out = {};
    for (const [w, h] of [D, M]) {
      const s = await scene(browser, w, h, '', { wait: 500 });
      for (const [n, vp, hash, label, click] of LEGEND_STATES) {
        if (vp[0] !== w) continue;
        await go(s, hash, 3000);
        if (click) {
          await s.p.click('.legend-pill');
          await T(500);
        }
        let prev = '';
        let stable = 0;
        let html = '';
        for (let i = 0; i < 40 && stable < 4; i++) {
          html = await s.p.evaluate(() => document.querySelector('.legend-dock')?.outerHTML ?? 'NO LEGEND');
          if (html === prev) stable++;
          else {
            stable = 0;
            prev = html;
          }
          await T(500);
        }
        const lh = (await s.p.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--legend-h'))).trim();
        const text = await s.p.evaluate(() => document.querySelector('.legend-dock')?.innerText.replace(/\s+/g, ' ').trim() ?? '');
        const full = html + '\n<!-- --legend-h: ' + lh + ' -->\n';
        out[n] = { text, html, hash };
        let cmp = 'no reference folder';
        let ok = null;
        if (LEGEND_REF) {
          const f = [`${LEGEND_REF}/before-${n}.html`, `${LEGEND_REF}/${n}.html`].find((x) => fs.existsSync(x));
          if (f) {
            ok = fs.readFileSync(f, 'utf8') === full;
            cmp = ok ? 'identical to ' + f : 'DIFFERENT from ' + f;
          } else cmp = 'no file for this state in the reference folder';
        }
        say(`legend:${n}`, `${w}x${h}: opened ${label}${click ? ' and pressed the legend button' : ''}, read the legend's markup`, `sha1 ${crypto.createHash('sha1').update(full).digest('hex').slice(0, 12)}, ${full.length} characters, --legend-h ${lh}; ${cmp}`, ok);
      }
      await s.ctx.close();
    }
    // the four entries of the Guide, read from the markup of the states above
    const s = await scene(browser, 1440, 900, '', { wait: 500 });
    const words = await s.p
      .evaluate(async () => {
        const m = await import('/src/lib/legendText.ts');
        return { note: m.LEGEND.historyNote, under: m.LEGEND.under, statuses: [m.LEGEND.statusDamaged, m.LEGEND.statusIdle, m.LEGEND.statusPlanned, m.LEGEND.statusConstruction, m.LEGEND.statusClosed], dashed: m.LEGEND.dashedPipeline };
      })
      .catch(() => null);
    await s.ctx.close();
    if (!words) {
      console.log('-- the legend module could not be read from the server (a dev server serves /src/lib/legendText.ts): the four entries below are not read');
      return;
    }
    const re = /\d+ lanes? (?:have|has) no figure for \d{4}, not drawn/;
    const gap = re.exec(out['9c'].text);
    const gap1 = re.exec(out['9d'].text);
    say('legend-gap', 'read the legend of lithium and of phosphate in 2005', { lithium: gap && gap[0], phosphate: gap1 && gap1[0], shownWithoutAYear: /no figure for/.test(out['2'].text) }, !!gap && !!gap1 && !/no figure for/.test(out['2'].text));
    const cap = /Share of world [^·]+ · [^·]*\d{4}/.exec(out['2'].text);
    say('legend-ramp', 'read the legend of copper, production', { caption: cap && cap[0], under: out['2'].text.includes(words.under) }, !!cap);
    say('legend-rings', 'read the status keys of the opening view', { statuses: words.statuses.map((x) => [x, out['1'].text.includes(x)]), dashed: out['1'].text.includes(words.dashed), svgs: (out['1'].html.match(/<svg/g) || []).length }, words.statuses.every((x) => out['1'].text.includes(x)) && out['1'].text.includes(words.dashed));
    say('legend-history', 'read the legend of copper with and without a year', { withYear: out['3'].text.includes(words.note), withoutYear: out['2'].text.includes(words.note), note: words.note }, out['3'].text.includes(words.note) && !out['2'].text.includes(words.note));
  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// The units of the menu, and the map (a desktop screen with a mouse and the keyboard; the touch gestures are in the group "phone")
GROUPS.push([
  'map',
  async (browser) => {
    const s = await scene(browser, 1440, 900, '', { wait: 6000 });
    const p = s.p;
    // units: every unit of the menu splits into a base and a symbol of the tables
    await p.locator('details.dd', { has: p.locator('.dd-name', { hasText: /^All commodities$/ }) }).locator(':scope > summary').click();
    await p.waitForTimeout(500);
    const units = await p.evaluate(() => [...new Set([...document.querySelectorAll('details.dd[open] .list-btn .meta')].map((e) => e.textContent.trim()))]);
    const split = await p.evaluate(async (units) => {
      const g = await import('/src/lib/guide.ts');
      return units.map((u) => {
        const r = g.splitUnit(u);
        return [u, r ? (g.UNIT_BASE[r.base] ? r.base : 'base?') + (r.symbol ? ' + ' + (g.UNIT_SYMBOL[r.symbol] ? r.symbol : 'symbol?') : '') : 'no split'];
      });
    }, units);
    say('units-reading', 'listed the distinct units of the commodity menu and split each by the rule of the Guide', split.map((x) => x.join(' = ')), split.length > 5 && split.every((x) => !/\?|no split/.test(x[1])));
    await p.keyboard.press('Escape');
    await go(s, '', 5000);

    const A = await mapInfo(p);
    if (!A) {
      console.log('-- the map is read through /src/map/controller.ts, which only a dev server serves: the map entries are not read');
      await s.ctx.close();
      return;
    }
    const box = await p.locator('canvas.maplibregl-canvas').boundingBox();
    // zoom
    const z0 = (await mapInfo(p)).zoom;
    await p.mouse.move(700, 450);
    await p.mouse.wheel(0, -500);
    await p.waitForTimeout(1200);
    const zWheel = (await mapInfo(p)).zoom;
    await p.mouse.dblclick(700, 450);
    await p.waitForTimeout(1200);
    const zDbl = (await mapInfo(p)).zoom;
    await p.click('button.maplibregl-ctrl-zoom-in');
    await p.waitForTimeout(900);
    const zIn = (await mapInfo(p)).zoom;
    await p.click('button.maplibregl-ctrl-zoom-out');
    await p.waitForTimeout(900);
    const zOut = (await mapInfo(p)).zoom;
    say('map:zoom', 'turned the wheel, double-clicked, pressed the zoom buttons', { start: z0, wheel: zWheel, doubleClick: zDbl, zoomIn: zIn, zoomOut: zOut }, zWheel > z0 && zDbl > zWheel && zIn > zDbl && zOut < zIn);
    // a double-click over a country also opens its page, as two clicks do
    await go(s, '#c=crude-oil', 7000);
    const saudiPt = await p.evaluate(async () => {
      const { getMap } = await import('/src/map/controller.ts');
      const q = getMap().project([45, 24]);
      return [q.x, q.y];
    });
    const dz0 = await mapInfo(p);
    await p.mouse.dblclick(saudiPt[0], saudiPt[1]);
    await p.waitForTimeout(3500);
    const dz1 = await settledInfo(p);
    say('map:zoom', 'double-clicked on Saudi Arabia, read the zoom and the address', { zoomBefore: dz0.zoom, zoomAfter: dz1.zoom, hash: await hashOf(p) }, dz1.zoom > dz0.zoom && /sel=country:SAU/.test(await hashOf(p)));
    await go(s, '', 5000);
    // pan
    await p.mouse.move(700, 450);
    await p.mouse.down();
    await p.mouse.move(500, 400, { steps: 12 });
    await p.mouse.up();
    await p.waitForTimeout(800);
    const panned = await mapInfo(p);
    say('map:pan', 'dragged the map with the mouse by 200 px', { before: A, after: panned }, panned.lng !== A.lng || panned.lat !== A.lat);
    // the scale bar
    const scale = async (z) => {
      await jump(p, { zoom: z });
      await p.waitForTimeout(600);
      return p.evaluate(() => {
        const e = document.querySelector('.maplibregl-ctrl-scale');
        const r = e && e.getBoundingClientRect();
        const rr = document.querySelector('button.reset-view').getBoundingClientRect();
        return e ? { shown: getComputedStyle(e).display !== 'none' && r.width > 0, text: e.textContent, underReset: r.top >= rr.bottom - 1 } : null;
      });
    };
    const s2 = await scale(2);
    const s39 = await scale(3.9);
    const s5 = await scale(5);
    say('map:scale', 'set the zoom to 2, 3.9 and 5, read the scale bar', { zoom2: s2, zoom3_9: s39, zoom5: s5 }, !(s2 && s2.shown) && !(s39 && s39.shown) && !!s5 && s5.shown && /nm/.test(s5.text) && s5.underReset);
    // reset view
    await p.click('button.reset-view');
    const reset = await settledInfo(p);
    say('map:reset', 'panned, zoomed and set the zoom, then pressed Reset view', { start: A, afterReset: reset }, JSON.stringify(reset) === JSON.stringify(A));
    // rotation and tilt: the mouse does neither; the Shift keys do; Reset view removes the rotation and leaves the tilt
    const cx = box.x + box.width / 2 - 100;
    const cy = box.y + box.height / 2;
    await p.mouse.move(cx, cy);
    await p.mouse.down();
    await p.mouse.move(cx + 120, cy - 60, { steps: 10 });
    await p.mouse.up();
    await p.mouse.move(cx, cy);
    await p.mouse.down({ button: 'right' });
    await p.mouse.move(cx + 120, cy - 60, { steps: 10 });
    await p.mouse.up({ button: 'right' });
    await p.keyboard.down('Control');
    await p.mouse.move(cx, cy);
    await p.mouse.down();
    await p.mouse.move(cx + 120, cy - 60, { steps: 10 });
    await p.mouse.up();
    await p.keyboard.up('Control');
    await p.waitForTimeout(500);
    const afterMouse = await mapInfo(p);
    await p.click('button.reset-view');
    await p.waitForTimeout(2300);
    await p.evaluate(() => document.querySelector('canvas.maplibregl-canvas').focus());
    await p.keyboard.press('Shift+ArrowRight');
    await p.waitForTimeout(700);
    const rot = await mapInfo(p);
    await p.keyboard.press('Shift+ArrowUp');
    await p.waitForTimeout(700);
    const tilt = await mapInfo(p);
    await p.click('button.reset-view');
    const afterReset = await settledInfo(p);
    say('map:rotation', 'dragged with the left button, the right button and Control held; then Shift+Right, Shift+Up, Reset view', { afterMouseDrags: { bearing: afterMouse.bearing, pitch: afterMouse.pitch }, afterShiftRight: { bearing: rot.bearing, pitch: rot.pitch }, afterShiftUp: { bearing: tilt.bearing, pitch: tilt.pitch }, afterReset: { bearing: afterReset.bearing, pitch: afterReset.pitch } }, afterMouse.bearing === 0 && afterMouse.pitch === 0 && rot.bearing !== 0 && tilt.pitch > 0 && afterReset.bearing === 0 && afterReset.pitch > 0);
    await p.click('button.reset-view');
    await p.waitForTimeout(500);
    await p.reload({ waitUntil: 'load' });
    await p.waitForTimeout(6000);

    // clicks and tooltips on each kind of object
    await go(s, '#c=crude-oil', 8000);
    const HITS = ['ls-lanes-hit', 'ls-routes-hit', 'ls-land-hit', 'infra-lines-hit', 'infra-pts-all', 'land'];
    const state = () =>
      p.evaluate(() => ({
        hash: decodeURIComponent(location.hash),
        pages: document.querySelectorAll('aside.detail-panel.open').length,
        title: document.querySelector('aside.detail-panel.open .detail-title')?.textContent.trim() ?? null,
        tip: (() => {
          const t = document.querySelector('.tooltip');
          return t && getComputedStyle(t).display !== 'none' && t.textContent.trim() ? t.textContent.replace(/\s+/g, ' ').trim().slice(0, 400) : null;
        })(),
      }));
    const only = (target) =>
      p.evaluate(
        async ([target, HITS]) => {
          const { getMap } = await import('/src/map/controller.ts');
          const m = getMap();
          const free = (x, y) => !document.elementsFromPoint(x, y).some((e) => e.closest('.side-panel, .legend-dock, .detail-panel, header, .topbar, .maplibregl-ctrl-top-right, .cp, .share-label, .tl, .pd'));
          for (let y = 100; y < 800; y += 6)
            for (let x = 320; x < 1050; x += 6) {
              if (!free(x, y)) continue;
              const layers = [...new Set(m.queryRenderedFeatures([x, y], { layers: HITS }).map((f) => f.layer.id))];
              const alone = target === 'none' ? layers.length === 0 : (layers.length === 1 || (layers.length === 2 && layers.includes('land') && target !== 'land')) && layers.includes(target);
              if (alone) {
                const f = target === 'none' ? [] : m.queryRenderedFeatures([x, y], { layers: [target] });
                if (target === 'none' || f.length) return { x, y };
              }
            }
          return null;
        },
        [target, HITS],
      );
    const kinds = [
      ['a lane', 'ls-lanes-hit'],
      ['a route', 'ls-routes-hit'],
      ['an asset', 'infra-pts-all'],
      ['a country', 'land'],
    ];
    const hovered = {};
    const clicked = {};
    // a page is open first, so that the click shows that a new page replaces it
    await go(s, '#c=crude-oil&sel=commodity:crude-oil', 8000);
    for (const [name, layer] of kinds) {
      const pt = await only(layer);
      if (!pt) {
        hovered[name] = clicked[name] = 'no free point of this kind in the view';
        continue;
      }
      await p.mouse.move(pt.x - 30, pt.y - 30);
      await p.waitForTimeout(300);
      await p.mouse.move(pt.x, pt.y, { steps: 3 });
      await p.waitForTimeout(600);
      hovered[name] = (await state()).tip;
      await p.mouse.click(pt.x, pt.y);
      await p.waitForTimeout(2800);
      const st = await state();
      clicked[name] = { hash: st.hash, pagesOpen: st.pages, title: st.title };
      if (name !== 'a country') {
        await p.click('button[aria-label="Close details"]');
        await p.waitForTimeout(1500);
      }
    }
    // the chokepoint marker is an element of the page
    await p.goto(BASE + '#c=crude-oil', { waitUntil: 'load' });
    await p.waitForTimeout(6000);
    await p.hover('.cp[aria-label="Strait of Hormuz"]');
    await p.waitForTimeout(600);
    hovered['a chokepoint'] = (await state()).tip;
    await p.click('.cp[aria-label="Strait of Hormuz"]');
    await p.waitForTimeout(2800);
    const stCp = await state();
    clicked['a chokepoint'] = { hash: stCp.hash, pagesOpen: stCp.pages, title: stCp.title };
    const pageOpenedEach = Object.entries(clicked).every(([k, v]) => typeof v === 'object' && v.pagesOpen === 1 && /sel=/.test(v.hash));
    say('map:click', 'with the crude oil page open, clicked a lane, a route, an asset, a country and the Hormuz marker', clicked, pageOpenedEach);
    const yr = /(19|20)\d\d/;
    say('map:hover', 'moved the pointer over a lane, a route, an asset, a country and the Hormuz marker', hovered, Object.entries(hovered).every(([k, v]) => typeof v === 'string' && yr.test(v)));
    // a country isolates itself: the lanes in view drop; Close details brings them back; a click on empty sea closes a page
    await go(s, '#c=crude-oil', 8000);
    const lanesIn = () =>
      p.evaluate(async () => {
        const { getMap } = await import('/src/map/controller.ts');
        const m = getMap();
        return [new Set(m.queryRenderedFeatures({ layers: ['ls-lanes-hit'] }).map((f) => f.properties.id)).size, new Set(m.queryRenderedFeatures({ layers: ['ls-routes-hit'] }).map((f) => f.properties.id)).size];
      });
    const before = await lanesIn();
    const saudi = await p.evaluate(async () => {
      const { getMap } = await import('/src/map/controller.ts');
      const q = getMap().project([45, 24]);
      return [q.x, q.y];
    });
    await p.mouse.click(saudi[0], saudi[1]);
    await p.waitForTimeout(3500);
    const during = await lanesIn();
    const hCountry = await hashOf(p);
    await p.click('button[aria-label="Close details"]');
    let after = await lanesIn();
    for (let i = 0; i < 30 && JSON.stringify(after) !== JSON.stringify(before); i++) {
      await p.waitForTimeout(700);
      after = await lanesIn();
    }
    await p.mouse.click(saudi[0], saudi[1]);
    await p.waitForTimeout(3000);
    await settledInfo(p);
    const sea = await only('none');
    let seaResult = 'no free sea point';
    if (sea) {
      await p.mouse.click(sea.x, sea.y);
      await p.waitForTimeout(2500);
      seaResult = (await state()).pages === 0 ? 'the page closed' : 'the page stayed open';
    }
    // the commodity goes with its own page in one click on empty sea; over its map, the page of a country goes first and the next click clears it
    const seaSteps = {};
    const clickSea = async (step) => {
      await settledInfo(p);
      const at = await only('none');
      if (at) await p.mouse.click(at.x, at.y);
      await p.waitForTimeout(2500);
      const st = await state();
      seaSteps[step] = at ? { hash: st.hash, pagesOpen: st.pages } : 'no free sea point';
    };
    await go(s, '#f=energy&c=crude-oil&sel=commodity:crude-oil', 8000);
    await clickSea('from the page of crude oil');
    await go(s, '#f=energy&c=crude-oil&sel=country:SAU', 8000);
    await clickSea('from Saudi Arabia, first click');
    await clickSea('from Saudi Arabia, second click');
    const [alone, over, last] = Object.values(seaSteps);
    say('map:click', 'clicked empty sea with the page of crude oil open, then with that of Saudi Arabia over the map of crude oil, twice', seaSteps, alone.hash === '' && /c=crude-oil/.test(over.hash) && !/sel=/.test(over.hash) && last.hash === '');
    say('map:country', 'with crude oil chosen, clicked Saudi Arabia, pressed Close details, clicked it again and clicked empty sea', { lanesAndRoutesInView: { before, withTheCountry: during, afterClose: after }, hash: hCountry, clickOnEmptySea: seaResult }, /sel=country:/.test(hCountry) && during[0] < before[0] && during[1] < before[1] && JSON.stringify(after) === JSON.stringify(before) && seaResult === 'the page closed');
    await s.ctx.close();
  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// Pages: the actions of a page, the address, the sources under a figure
GROUPS.push([
  'pages',
  async (browser) => {
    const s = await scene(browser, 1440, 900, '#c=copper&m=production&sel=commodity:copper', { wait: 8000, clipboard: true });
    const p = s.p;
    await p.waitForSelector('aside.detail-panel.open .detail-title', { timeout: 30000 });
    const tabTitle = await p.title();
    say('about:title', '1440x900: opened the page of copper by its address, read the tab title', tabTitle, tabTitle === 'Copper · ' + (await p.evaluate(() => document.querySelector('meta[property="og:site_name"]')?.content || '')));
    const labels = await p.evaluate(() => [...document.querySelectorAll('aside.detail-panel.open .detail-actions > *, aside.detail-panel.open button[aria-label="Close details"]')].map((e) => e.getAttribute('aria-label') || e.textContent.trim()));
    await p.click('button[aria-label="Copy link"]');
    await p.waitForTimeout(600);
    const link = await p.evaluate(() => navigator.clipboard.readText());
    const tip1 = await p.textContent('.da-tip').catch(() => null);
    await p.click('button[aria-label="Copy citation"]');
    await p.waitForTimeout(600);
    const cite = await p.evaluate(() => navigator.clipboard.readText());
    const tip2 = await p.textContent('.da-tip').catch(() => null);
    // the link of the report is made when the pointer or the focus reaches it
    await p.locator('aside.detail-panel.open .detail-actions a').hover();
    await p.waitForTimeout(300);
    const rep = await p.evaluate(() => {
      const a = document.querySelector('aside.detail-panel.open .detail-actions a');
      const href = a ? decodeURIComponent(a.href) : '';
      return a ? { target: a.target, host: new URL(a.href).host, carriesTheAddress: /sel=commodity(:|%3A)copper/i.test(href) } : null;
    });
    await p.click('button[aria-label="Close details"]');
    await p.waitForTimeout(1500);
    const closed = await hashOf(p);
    say(
      'page:actions',
      'opened the page of copper, pressed Copy link, Copy citation, read the report link, pressed Close details',
      { controls: labels, copyLink: { clipboard: link, status: tip1 }, copyCitation: { clipboard: cite, status: tip2 }, reportLink: rep, hashAfterClose: closed },
      /sel=commodity:copper/.test(decodeURIComponent(link)) && /^Copper\. Commodity Flows Atlas\. Sources: /.test(cite) && cite.includes(link.trim()) && /Accessed /.test(cite) && !!rep && rep.target === '_blank' && rep.carriesTheAddress && !/sel=/.test(closed),
    );
    // the address restores the view in a new window
    const wanted = '#f=metals&c=copper&m=exports&y=2007&sel=country:CHL';
    const a = await scene(browser, 1440, 900, wanted, { wait: 8000 });
    const first = await a.p.evaluate(() => ({ hash: decodeURIComponent(location.hash), page: document.querySelector('aside.detail-panel.open .detail-title')?.textContent.trim() ?? null, year: document.querySelector('.tl input[aria-label=Year]')?.value ?? null, colour: [...document.querySelectorAll('[role=group][aria-label="Colour countries by"] button[aria-pressed=true]')].map((e) => e.textContent.trim()).join(',') }));
    await a.ctx.close();
    const b = await scene(browser, 1440, 900, first.hash, { wait: 8000 });
    const second = await b.p.evaluate(() => ({ hash: decodeURIComponent(location.hash), page: document.querySelector('aside.detail-panel.open .detail-title')?.textContent.trim() ?? null, year: document.querySelector('.tl input[aria-label=Year]')?.value ?? null, colour: [...document.querySelectorAll('[role=group][aria-label="Colour countries by"] button[aria-pressed=true]')].map((e) => e.textContent.trim()).join(',') }));
    await b.ctx.close();
    say('page:link', 'opened an address with a family, a commodity, a colouring, a year and a country page; opened the address the app then showed in a new window', { requested: wanted, first, second }, JSON.stringify(first) === JSON.stringify(second) && /f=metals/.test(first.hash) && /c=copper/.test(first.hash) && /m=exports/.test(first.hash) && /y=2007/.test(first.hash) && /sel=country:CHL/.test(first.hash) && first.page === 'Chile');
    // sources under figures: a commodity, a country, a lane, a route, a chokepoint, a vessel class
    const kinds = [
      ['a commodity', '#c=copper&m=production&sel=commodity:copper'],
      ['a country', '#c=copper&m=production&sel=country:CHL'],
      ['a route', '#c=crude-oil&sel=route:C3'],
      ['a chokepoint', '#sel=chokepoint:hormuz'],
      ['a vessel class', '#f=freight&sel=vessel:capesize'],
    ];
    const res = {};
    for (const [name, hash] of kinds) {
      await go(s, hash, 7000);
      await s.p.waitForSelector('aside.detail-panel.open .detail-title', { timeout: 30000 }).catch(() => null);
      await s.p.waitForTimeout(1500);
      res[name] = await s.p.evaluate(() => {
        const lines = [...document.querySelectorAll('aside.detail-panel.open [class*="src"]')].map((e) => e.textContent.trim()).filter(Boolean);
        return { sourceLines: lines.length, withAYear: lines.filter((t) => /(19|20)\d\d/.test(t)).length, example: (lines.find((t) => /(19|20)\d\d/.test(t)) || '').slice(0, 90) };
      });
    }
    say('page:source', 'opened the page of a commodity, a country, a route, a chokepoint and a vessel class; counted the source lines and those that name a year (the full check of every page is web/scripts/check-provenance.mjs)', res, Object.values(res).every((r) => r.sourceLines > 0 && r.withAYear > 0));
    // the first part of a page is open and every block under it is folded; the title of a folded block is the button that opens and closes it
    const SECTION = 'aside.detail-panel.open section.section';
    const folded = {};
    for (const [name, hash, last] of [
      ['a commodity', '#sel=commodity:copper', 'Seaborne lanes'],
      ['a commodity with no lanes', '#sel=commodity:natural-gas', 'Pipeline pairs'],
      ['a passage with cargo', '#sel=chokepoint:hormuz', 'Main lanes'],
    ]) {
      await go(s, hash, 7000);
      await s.p.waitForSelector(`${SECTION}.sec-fold`, { timeout: 30000 }).catch(() => null);
      await s.p.waitForTimeout(1500);
      const blocks = await s.p.evaluate((sel) => {
        const kpi = document.querySelector('aside.detail-panel.open .kpi');
        return [...document.querySelectorAll(sel)].filter((e) => !e.parentElement.closest('section.section')).map((e) => {
          const button = e.querySelector(':scope > h3.section-title button.sec-fold-btn');
          return { title: (button ?? e.querySelector(':scope > h3.section-title span'))?.textContent.trim() ?? '', folded: button ? button.getAttribute('aria-expanded') === 'false' : false, afterTheKeyFigures: !!kpi && !!(kpi.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_FOLLOWING) };
        });
      }, SECTION);
      const open = blocks.filter((x) => !x.folded).map((x) => x.title);
      const at = blocks.findIndex((x) => x.title.startsWith(last));
      const button = s.p.locator(`${SECTION}.sec-fold > h3.section-title button.sec-fold-btn`).last();
      const states = [await button.getAttribute('aria-expanded')];
      for (let i = 0; i < 2; i++) {
        await button.click();
        await s.p.waitForTimeout(300);
        states.push(await button.getAttribute('aria-expanded'));
      }
      folded[name] = { open, folded: blocks.length - open.length, theRestIsFolded: at >= 0 && blocks.slice(at + 1).length > 0 && blocks.slice(at + 1).every((x) => x.folded), afterTheKeyFigures: blocks.every((x) => x.afterTheKeyFigures), theLastTitlePressedTwice: states };
    }
    say('page:folds', 'opened the page of a commodity, of a commodity with no lanes and of a passage with cargo; listed the blocks that are open, then pressed the title of the last folded block twice', folded, Object.values(folded).every((f) => f.theRestIsFolded && f.afterTheKeyFigures && f.open.length === 3 && /^Top exporters/.test(f.open[0]) && /^Top importers/.test(f.open[1]) && f.theLastTitlePressedTwice.join() === 'false,true,false'));
    // the two monthly blocks: a lane that two countries declare, a commodity page with its fold, and a country's name
    const BLOCK = 'aside.detail-panel.open section.section:has(h3.section-title:has-text("Latest months"))';
    const blockOf = async (hash) => {
      await go(s, hash, 7000);
      await s.p.waitForSelector(BLOCK, { timeout: 30000 }).catch(() => null);
      await s.p.waitForTimeout(1500);
    };
    await blockOf('#sel=lane:coal:USA-DEU');
    const blk = () => s.p.locator(BLOCK).first();
    const lane = (await blk().count())
      ? await blk().evaluate((b) => ({ chart: b.querySelector('[role=img]')?.getAttribute('aria-label') ?? null, cells: [...b.querySelectorAll('.mt-k')].map((e) => e.textContent.trim()), buttons: [...b.querySelectorAll('button.mt-name')].map((e) => e.textContent.trim()) }))
      : null;
    say('page:monthly-lane', 'opened the page of a lane that its importer and its exporter both declare; read the chart, the labels of the cells and the names of the reporters', lane, !!lane && /^Monthly .* declared by .* and by /.test(lane.chart ?? '') && lane.cells.includes('Last 12 months') && lane.cells.includes('Change') && lane.cells.some((c) => /, same source$/.test(c)) && lane.buttons.length === 2);
    // the header of the table carries, for a screen reader, the month the twelve months end in: "Last 12 months to Sep 2026"
    const LAST12_HEAD = /^Last 12 months to (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) 20\d\d$/;
    await blockOf('#sel=commodity:thermal-coal');
    const fold = s.p.locator(`${BLOCK} button.sec-fold-btn`);
    const closed0 = await fold.getAttribute('aria-expanded');
    await fold.click();
    await s.p.waitForTimeout(500);
    const tbl = await blk().evaluate((b) => {
      const t = b.querySelector('[role=table]');
      const chips = [...b.querySelectorAll('[role=group][aria-label=Reporter] button.chip')].map((e) => e.textContent.trim() + ':' + e.getAttribute('aria-pressed'));
      return t ? { heads: [...t.querySelectorAll('[role=columnheader]')].map((e) => e.textContent.trim()), rows: t.querySelectorAll('[role=row]').length - 1, chips, all: b.querySelector('button.act-btn')?.textContent.trim() ?? null, allInsideTable: !!t.querySelector('button.act-btn') } : null;
    });
    await s.p.locator(`${BLOCK} button.act-btn`).click();
    await s.p.waitForTimeout(400);
    const after = await blk().evaluate((b) => ({ rows: b.querySelectorAll('[role=table] [role=row]').length - 1, label: b.querySelector('button.act-btn')?.textContent.trim() }));
    say('page:monthly-table', 'opened the page of thermal coal; read the fold before and after opening it, the columns, the rows, the chips and the Show all button; pressed Show all', { foldBefore: closed0, ...tbl, afterShowAll: after }, closed0 === 'false' && !!tbl && tbl.heads.some((h) => LAST12_HEAD.test(h)) && tbl.heads.includes('Change') && tbl.rows === 10 && tbl.chips.length > 1 && tbl.chips.filter((c) => /:true$/.test(c)).length === 1 && /^Show all \(\d+\)$/.test(tbl.all ?? '') && !tbl.allInsideTable && after.rows > 10 && after.label === 'Show fewer');
    const nm = s.p.locator(`${BLOCK} button.mt-pb`).first();
    const who = (await nm.textContent()).trim();
    await nm.click();
    await s.p.waitForTimeout(1500);
    const opened = await hashOf(s.p);
    const title = await s.p.locator('aside.detail-panel.open .detail-title').first().textContent().catch(() => null);
    await s.p.goBack();
    await s.p.waitForTimeout(1500);
    const back = await hashOf(s.p);
    const foldBack = await s.p.locator(`${BLOCK} button.sec-fold-btn`).getAttribute('aria-expanded').catch(() => null);
    say('page:monthly-country', 'pressed the name of a partner in the table; read the page that opened; pressed Back', { partner: who, opened, title: (title ?? '').trim(), back, foldAfterBack: foldBack }, /sel=country:/.test(opened) && (title ?? '').trim() === who && /sel=commodity:thermal-coal/.test(back) && foldBack === 'false');
    await s.ctx.close();
  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// Prices and History (a desktop screen)
GROUPS.push([
  'prices',
  async (browser) => {
    const s = await scene(browser, 1440, 900, '#c=copper&m=production', { wait: 7000 });
    const p = s.p;
    await p.click('button[aria-label=Prices]');
    await p.waitForSelector('.pd.open', { timeout: 30000 });
    await p.waitForTimeout(3500);
    const stats = () => p.evaluate(() => document.querySelector('.pd-stats')?.innerText.replace(/\s+/g, ' '));
    const chips = () => p.evaluate(() => [...document.querySelectorAll('.pd-chip-name')].map((e) => e.textContent.trim()));
    const addInfo = () => p.evaluate(() => { const b = document.querySelector('.pd-add'); return b ? { text: b.textContent.trim(), title: b.title, disabled: b.disabled } : null; });
    const hashPr = async () => (/pr=([^&]*)/.exec(await hashOf(p)) || [])[1] || null;
    // the chip and the range are written a moment after the drawer opens, longer on a loaded machine
    await p.waitForSelector('.pd-chip-name', { timeout: 30000 });
    await p.waitForTimeout(1500);
    const start = { series: await chips(), range: await hashPr(), stats: await stats() };
    // the picker
    await p.click('.pd-add[aria-haspopup]');
    await p.waitForTimeout(600);
    const picker = await p.evaluate(() => { const d = document.querySelector('.pd-pop'); return d && { input: d.querySelector('input')?.placeholder ?? null, options: d.querySelectorAll('[role=option]').length }; });
    await p.fill('.pd-pop input', 'brent');
    await p.waitForTimeout(500);
    const filtered = await p.evaluate(() => [...document.querySelectorAll('.pd-pop [role=option]')].slice(0, 3).map((e) => e.textContent.trim().replace(/\s+/g, ' ').slice(0, 50)));
    await p.click('.pd-pop [role=option] >> nth=0');
    await p.waitForTimeout(1500);
    const afterPick = { series: await chips(), pickerStillOpen: await p.evaluate(() => !!document.querySelector('.pd-pop')) };
    // up to a limit that the button shows
    for (const q of ['gold', 'silver', 'iron']) {
      if (!(await p.evaluate(() => !!document.querySelector('.pd-add:not([disabled])')))) break;
      await p.click('.pd-add');
      await p.waitForTimeout(500);
      await p.fill('.pd-pop input', q);
      await p.waitForTimeout(400);
      await p.click('.pd-pop [role=option] >> nth=0').catch(() => null);
      await p.waitForTimeout(1200);
      if (await p.evaluate(() => !!document.querySelector('.pd-pop'))) await p.keyboard.press('Escape');
    }
    const limit = { series: await chips(), button: await addInfo() };
    // the range buttons, a drag and a double-click
    const r0 = await hashPr();
    await p.click('.tc-ranges button:has-text("5Y")');
    await p.waitForTimeout(1200);
    const r5 = await hashPr();
    const box = await p.locator('.pd-chart .u-over').boundingBox();
    await p.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.5);
    await p.mouse.down();
    await p.mouse.move(box.x + box.width * 0.8, box.y + box.height * 0.5, { steps: 8 });
    await p.mouse.up();
    await p.waitForTimeout(1200);
    const rDrag = await hashPr();
    await p.mouse.dblclick(box.x + box.width * 0.5, box.y + box.height * 0.5);
    await p.waitForTimeout(1200);
    const rWhole = await hashPr();
    // the readout under the chart, from the pointer and from the Date field
    await p.mouse.move(box.x + box.width * 0.3, box.y + box.height * 0.5);
    await p.waitForTimeout(500);
    const hover = await p.evaluate(() => document.querySelector('.pd-read')?.innerText.replace(/\s+/g, ' '));
    await p.fill('.pd-lookup input', 'Mar 2008');
    await p.click('.pd-lookup button[type=submit]');
    await p.waitForTimeout(1200);
    const date = await p.evaluate(() => document.querySelector('.pd-read')?.innerText.replace(/\s+/g, ' '));
    const under = await p.evaluate(() => { const t = document.querySelector('.pd')?.innerText ?? ''; return ['Last', 'Change', 'Low', 'High', 'What the price measures'].map((w) => [w, new RegExp(w, 'i').test(t)]); });
    say(
      'prices:drawer',
      'opened Prices on copper; used the picker, filled it to its limit, pressed 5Y, dragged across the chart, double-clicked, hovered, typed a date',
      { start, picker, filteredByBrent: filtered, afterPick, atTheLimit: limit, range: { opening: r0, after5Y: r5, afterDrag: rDrag, afterDoubleClick: rWhole }, readoutFromThePointer: hover, readoutFromTheDateField: date, underTheChart: under },
      !!picker && picker.input && afterPick.series.length === start.series.length + 1 && !afterPick.pickerStillOpen && !!limit.button && /\d\/\d/.test(limit.button.text + limit.button.title) && r5 !== r0 && rDrag !== r5 && rWhole !== rDrag && /Mar 2008/.test(date) && under.every((u) => u[1]),
    );
    await go(s, '#c=copper&m=production', 7000);

    // History
    const S = () =>
      p.evaluate(async () => {
        const wk = document.querySelector('.legend-dock [title*="same for every year"]')?.title ?? null;
        const { getMap } = await import('/src/map/controller.ts');
        const lanes = new Set(getMap().queryRenderedFeatures({ layers: ['ls-lanes-hit'] }).map((f) => f.properties.id)).size;
        return { hash: decodeURIComponent(location.hash), year: document.querySelector('.tl input[aria-label=Year]')?.value ?? null, lanes, widthTitle: wk ? wk.slice(0, 60) : null };
      });
    const closedState = await S();
    await p.click('button[aria-label=History]');
    await p.waitForSelector('.app.tl-open', { timeout: 20000 });
    await p.waitForTimeout(2500);
    const labels = await p.evaluate(() => [...document.querySelectorAll('.tl button:not(.tl-tick), .tl input')].map((e) => e.getAttribute('aria-label') || e.textContent.trim()).filter(Boolean));
    const ticks = await p.evaluate(() => document.querySelectorAll('.tl-tick').length);
    const openState = await S();
    await p.click('button[aria-label="Play animation"]');
    await p.waitForTimeout(3400);
    const playing = await S();
    const whilePlaying = await p.evaluate(() => document.querySelector('.tl-play')?.getAttribute('aria-label') ?? null);
    await p.evaluate(() => document.querySelector('.tl-play')?.click());
    const y1 = (await S()).year;
    await p.waitForTimeout(2600);
    const y2 = (await S()).year;
    await p.click('button[aria-label="Next event"]');
    await p.waitForTimeout(3000);
    const next = { ...(await S()), pageOpen: await p.evaluate(() => !!document.querySelector('aside.detail-panel.open')) };
    say('history:controls', 'opened History, pressed Play, then Pause animation (the button that Play became), then Next event', { controls: labels, ticks, yearWhenOpened: openState.year, afterPlay: playing.year, theButtonWhilePlaying: whilePlaying, pausedAt: y1, stillPausedAfter2_6s: y2, afterNextEvent: { year: next.year, hash: next.hash, pageOpen: next.pageOpen } }, ['Play animation', 'Previous event', 'Next event', 'Year'].every((l) => labels.includes(l)) && whilePlaying === 'Pause animation' && ticks > 0 && +playing.year !== +openState.year && y1 === y2 && next.pageOpen);
    // sharing the bottom edge with Prices
    await p.click('button[aria-label=Prices]');
    await p.waitForTimeout(3000);
    const pricesWhileHistory = await p.evaluate(() => ({ timeline: !!document.querySelector('.app.tl-open'), explorer: !!document.querySelector('.pd.open') }));
    await p.click('button[aria-label=History]');
    await p.waitForTimeout(2500);
    const historyWhilePrices = await p.evaluate(() => ({ timeline: !!document.querySelector('.app.tl-open'), explorer: !!document.querySelector('.pd.open') }));
    say('history:controls', 'with History open pressed Prices; with Prices open pressed History', { afterPrices: pricesWhileHistory, afterHistory: historyWhilePrices }, !pricesWhileHistory.timeline && pricesWhileHistory.explorer && historyWhilePrices.timeline && !historyWhilePrices.explorer);
    // the Year slider
    await p.focus('.tl input[aria-label=Year]');
    await p.keyboard.press('ArrowLeft');
    await p.waitForTimeout(1500);
    const left = await S();
    await p.keyboard.press('Home');
    await p.waitForTimeout(1500);
    const home = await S();
    await p.click('button[aria-label="Close history timeline"]');
    await p.waitForTimeout(1800);
    const closed = await S();
    say(
      'history:year',
      'set the year with the arrow key and Home, read the address and the width key, closed the timeline',
      { whenClosed: closedState, afterLeft: left, afterHome: home, afterClose: closed },
      /y=\d{4}/.test(left.hash) && /y=\d{4}/.test(home.hash) && +home.year < +left.year && !!left.widthTitle && !/y=/.test(closed.hash) && closed.lanes === closedState.lanes,
    );
    await s.ctx.close();
  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// A phone (390x844, touch) and a tablet (820x1180): the sheets, the touch gestures on the map and on the price chart, the columns
GROUPS.push([
  'phone',
  async (browser) => {
    const s = await scene(browser, 390, 844, '', { wait: 7000 });
    const p = s.p;
    const cdp = await s.ctx.newCDPSession(p);
    const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], i) => ({ x, y, id: i })) });
    const heightWord = (sel) => p.evaluate((sel) => document.querySelector(sel)?.getAttribute('aria-label') ?? null, sel);
    // the Controls sheet: a tap on the handle cycles, a drag steps, the up and down arrow keys step
    const handle = '.side-panel .sheet-handle';
    const tapped = [await heightWord(handle)];
    for (let i = 0; i < 4; i++) {
      await p.locator(handle).tap();
      await p.waitForTimeout(700);
      tapped.push(await heightWord(handle));
    }
    const hb = await p.locator(handle).boundingBox();
    const before = await heightWord(handle);
    await cdp.send('Input.synthesizeScrollGesture', { x: hb.x + hb.width / 2, y: hb.y + 10, xDistance: 0, yDistance: 200, gestureSourceType: 'touch', speed: 800 });
    await p.waitForTimeout(800);
    const draggedDown = await heightWord(handle);
    const hb2 = await p.locator(handle).boundingBox();
    await cdp.send('Input.synthesizeScrollGesture', { x: hb2.x + hb2.width / 2, y: hb2.y + 10, xDistance: 0, yDistance: -200, gestureSourceType: 'touch', speed: 800 });
    await p.waitForTimeout(800);
    const draggedUp = await heightWord(handle);
    const words = new Set(tapped.map((t) => (/(minimi[sz]ed|half height|full height)/.exec(t || '') || [])[1]).filter(Boolean));
    // a page opens at half height; the Controls sheet comes back when it closes; History folds the Controls sheet
    await go(s, '#c=copper&m=production&sel=commodity:copper', 8000);
    await p.waitForSelector('aside.detail-panel.open', { timeout: 30000 });
    const pageHandle = await heightWord('.detail-sheet-head .sheet-handle');
    const controlsWithPage = await p.evaluate(() => { const e = document.querySelector('.side-panel'); return e ? getComputedStyle(e).visibility + '/' + getComputedStyle(e).display : null; });
    await p.click('button[aria-label="Close details"]');
    await p.waitForTimeout(2500);
    const controlsAfterClose = await p.evaluate(() => { const e = document.querySelector('.side-panel'); return e ? getComputedStyle(e).visibility + '/' + getComputedStyle(e).display : null; });
    await go(s, '', 6000);
    await p.click('button[aria-label=History]');
    await p.waitForTimeout(2000);
    const controlsWithHistory = await heightWord(handle);
    say(
      'phone:sheets',
      'tapped the Controls handle four times, dragged it down and up, opened a page, closed it, opened History',
      { taps: tapped, draggedDownFrom: before, draggedDown, draggedUp, heightsSeen: [...words], pageOpensAt: pageHandle, controlsWhileThePageIsOpen: controlsWithPage, controlsAfterClose, controlsWhileHistoryIsOpen: controlsWithHistory },
      words.size === 3 && draggedDown !== before && draggedUp !== draggedDown && /half height/.test(pageHandle || '') && /hidden|none/.test(controlsWithPage || '') && !/hidden|none/.test(controlsAfterClose || '') && /minimi[sz]ed/.test(controlsWithHistory || ''),
    );
    // the arrow keys on a handle
    await go(s, '', 6000);
    await p.focus(handle);
    const keys = [await heightWord(handle)];
    for (const k of ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowDown']) {
      await p.keyboard.press(k);
      await p.waitForTimeout(400);
      keys.push(`${k}: ${await heightWord(handle)}`);
    }
    await go(s, '#c=copper&m=production&sel=commodity:copper', 8000);
    await p.waitForSelector('aside.detail-panel.open', { timeout: 30000 });
    await p.focus('.detail-sheet-head .sheet-handle');
    const keysPage = [await heightWord('.detail-sheet-head .sheet-handle')];
    for (const k of ['ArrowUp', 'ArrowUp', 'ArrowDown']) {
      await p.keyboard.press(k);
      await p.waitForTimeout(400);
      keysPage.push(`${k}: ${await heightWord('.detail-sheet-head .sheet-handle')}`);
    }
    const w3 = (a) => a.map((x) => (/(minimi[sz]ed|half height|full height)/.exec(x) || [])[1]);
    const c = w3(keys);
    say('key:sheet', 'focused the handle of the Controls sheet and of a page, pressed the up and down arrow keys', { controls: keys, page: keysPage }, c[1] === 'full height' && c[2] === 'full height' && c[3] === 'half height' && c[5] === 'minimised' && w3(keysPage)[2] === 'full height');
    // "/" on a phone opens the search over the screen; Escape closes it from the field
    await go(s, '', 6000);
    await p.evaluate(() => document.activeElement?.blur());
    await p.keyboard.press('/');
    await p.waitForTimeout(800);
    const slashOpen = await snapshot(p);
    await p.keyboard.press('Escape');
    await p.waitForTimeout(600);
    const slashClosed = await snapshot(p);
    say('key:slash', '390x844: pressed the slash key with the focus on the page, then Escape', { afterSlash: slashOpen, afterEscape: slashClosed }, slashOpen.open.includes('search') && !slashClosed.open.includes('search') && /Search/.test(slashClosed.focus));
    // the price chart: a tap reads the value at that point
    await go(s, '#c=copper&m=production', 7000);
    await p.tap('button[aria-label=Prices]');
    await p.waitForSelector('.pd.open', { timeout: 30000 });
    await p.waitForSelector('.pd-chart .u-over', { timeout: 30000 });
    await p.waitForTimeout(5000);
    const cb = await p.locator('.pd-chart .u-over').boundingBox();
    const read = () => p.evaluate(() => document.querySelector('.pd-read')?.innerText.replace(/\s+/g, ' ').slice(0, 110));
    const pt = [cb.x + cb.width * 0.4, cb.y + cb.height * 0.5];
    await touch('touchStart', [pt]);
    await p.waitForTimeout(500);
    const whileTouching = await read();
    await touch('touchEnd', []);
    await p.waitForTimeout(900);
    const afterTheTap = await read();
    say('phone:charts', 'opened Prices, put a finger on the chart (the readout is read with the finger down, and again after it is lifted)', { fingerDown: whileTouching, fingerLifted: afterTheTap }, /AT CURSOR/i.test(whileTouching || ''));

    // the map by touch, zoomed in far enough for a finger to move it
    await go(s, '', 7000);
    await jump(p, { zoom: 4.5 });
    await p.waitForTimeout(800);
    const t0 = await mapInfo(p);
    const swipe = async (from, to, steps = 12) => {
      await touch('touchStart', [from]);
      for (let i = 1; i <= steps; i++) {
        await touch('touchMove', [[from[0] + ((to[0] - from[0]) * i) / steps, from[1] + ((to[1] - from[1]) * i) / steps]]);
        await T(30);
      }
      await touch('touchEnd', []);
      await p.waitForTimeout(700);
    };
    await swipe([250, 250], [100, 200]);
    const t1 = await mapInfo(p);
    say('map:pan', '390x844 touch: dragged one finger across the map at zoom 4.5', { before: t0, after: t1 }, t1.lng !== t0.lng || t1.lat !== t0.lat);
    await cdp.send('Input.synthesizePinchGesture', { x: 195, y: 250, scaleFactor: 2.2, relativeSpeed: 300, gestureSourceType: 'touch' });
    await p.waitForTimeout(900);
    const t2 = await mapInfo(p);
    await cdp.send('Input.synthesizePinchGesture', { x: 195, y: 250, scaleFactor: 0.5, relativeSpeed: 300, gestureSourceType: 'touch' });
    await p.waitForTimeout(900);
    const t3 = await mapInfo(p);
    say('map:zoom', '390x844 touch: pinched out and in', { before: t1.zoom, afterPinchOut: t2.zoom, afterPinchIn: t3.zoom }, t2.zoom > t1.zoom && t3.zoom < t2.zoom);
    await p.click('button.reset-view');
    await settledInfo(p);
    // a twist of two fingers does not rotate; two fingers dragged up or down tilt
    const cx = 195;
    const cy = 260;
    const r = 60;
    const at = (deg) => [[cx + r * Math.cos((deg * Math.PI) / 180), cy + r * Math.sin((deg * Math.PI) / 180)], [cx - r * Math.cos((deg * Math.PI) / 180), cy - r * Math.sin((deg * Math.PI) / 180)]];
    await touch('touchStart', at(0));
    for (let d = 5; d <= 60; d += 5) {
      await touch('touchMove', at(d));
      await T(30);
    }
    await touch('touchEnd', []);
    await p.waitForTimeout(800);
    const twist = await mapInfo(p);
    const pair = (dy) => [[cx - 50, 300 + dy], [cx + 50, 300 + dy]];
    await touch('touchStart', pair(0));
    for (let d = -5; d >= -100; d -= 5) {
      await touch('touchMove', pair(d));
      await T(30);
    }
    await touch('touchEnd', []);
    await p.waitForTimeout(800);
    const tilt = await mapInfo(p);
    say('map:rotation', '390x844 touch: twisted two fingers by 60 degrees; dragged two fingers up', { afterTwist: { bearing: twist.bearing, pitch: twist.pitch }, afterTwoFingersUp: { bearing: tilt.bearing, pitch: tilt.pitch } }, twist.bearing === 0 && Math.abs(tilt.pitch) > 0);
    // a tap on a country opens its page and shows no tooltip
    await go(s, '#c=crude-oil', 8000);
    const sa = await p.evaluate(async () => {
      const { getMap } = await import('/src/map/controller.ts');
      const q = getMap().project([45, 24]);
      return [q.x, q.y];
    });
    await p.touchscreen.tap(sa[0], sa[1]);
    await p.waitForTimeout(3000);
    const tap = await p.evaluate(() => ({ hash: decodeURIComponent(location.hash), tooltip: (() => { const t = document.querySelector('.tooltip'); return !!t && getComputedStyle(t).display !== 'none' && !!t.textContent.trim(); })() }));
    say('map:hover', '390x844 touch: tapped Saudi Arabia', tap, /sel=country:/.test(tap.hash) && !tap.tooltip);
    const stp = await storageOf(p);
    say('about:storage', '390x844 touch: read the browser stores at the end of the phone group', stp, storageOk(stp));
    await s.ctx.close();

    // a tablet: the columns
    const t = await scene(browser, 820, 1180, '', { wait: 7000 });
    const tp = t.p;
    const box = (sel) => tp.evaluate((sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect(); return { left: Math.round(r.left), top: Math.round(r.top), width: Math.round(r.width), height: Math.round(r.height) }; }, sel);
    const start = { controls: await box('.side-panel'), legendOpen: await tp.evaluate(() => (document.querySelector('.legend-dock')?.innerText.trim().length ?? 0) > 40) };
    await go(t, '#c=copper&m=production&sel=commodity:copper', 8000);
    await tp.waitForSelector('aside.detail-panel.open', { timeout: 30000 });
    await tp.waitForTimeout(1500);
    const withPage = { controls: await box('.side-panel'), page: await box('aside.detail-panel.open'), controlsClass: await tp.evaluate(() => document.querySelector('.side-panel')?.className ?? '') };
    await tp.click('.side-panel .panel-head');
    await tp.waitForTimeout(900);
    const unfolded = await box('.side-panel');
    const sa2 = await tp.evaluate(async () => {
      const { getMap } = await import('/src/map/controller.ts');
      const q = getMap().project([100, 60]);
      return [q.x, q.y];
    });
    await tp.mouse.click(sa2[0], sa2[1]);
    await tp.waitForTimeout(3000);
    const pages = await tp.evaluate(() => document.querySelectorAll('aside.detail-panel.open').length);
    say(
      'tablet:columns',
      '820x1180: read the Controls and the legend, opened a page, pressed the folded Controls, clicked a country with a page open',
      { start, withAPage: withPage, afterPressingTheFoldedControls: unfolded, pagesOpenAfterASecondClick: pages },
      !!start.controls && start.controls.left < 40 && start.legendOpen && !!withPage.page && withPage.page.left > 820 / 2 && withPage.controls.width < start.controls.width && !!unfolded && unfolded.width >= start.controls.width - 2 && pages === 1,
    );
    const stt = await storageOf(tp);
    say('about:storage', '820x1180: read the browser stores at the end of the tablet group', stt, storageOk(stt));
    await t.ctx.close();
  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// The keyboard (a desktop screen; the sheet handles and the slash key on a phone are in the group "phone")
const focusOf = (p) =>
  p.evaluate(() => {
    const a = document.activeElement;
    if (!a || a === document.body) return 'body';
    const c = typeof a.className === 'string' ? a.className.trim().split(/\s+/)[0] : '';
    return `${a.tagName.toLowerCase()}[${a.getAttribute('aria-label') || (a.textContent || '').trim().slice(0, 28)}]${c ? '.' + c : ''}`;
  });
const searchState = (p) =>
  p.evaluate(() => {
    const i = document.querySelector('.search input');
    const id = i && i.getAttribute('aria-activedescendant');
    const o = id && document.getElementById(id);
    return { list: i && i.getAttribute('aria-expanded'), active: o ? o.textContent.trim().slice(0, 40) : null, chip: document.querySelector('.sr-chip')?.textContent.trim() ?? null, value: i ? i.value : null };
  });

GROUPS.push([
  'keys',
  async (browser) => {
    const s = await scene(browser, 1440, 900, '', { wait: 6000 });
    const p = s.p;
    // the slash key
    await p.evaluate(() => document.activeElement?.blur());
    await p.keyboard.press('/');
    await p.waitForTimeout(500);
    const fromBody = { focus: await focusOf(p), list: await p.getAttribute('.search input', 'aria-expanded') };
    await p.keyboard.type('x/y');
    const typed = await p.inputValue('.search input');
    await p.keyboard.press('Escape');
    await p.waitForTimeout(300);
    await p.focus('button[aria-label=History]');
    await p.keyboard.press('/');
    await p.waitForTimeout(400);
    const fromButton = await focusOf(p);
    await p.keyboard.press('Escape');
    await p.click('button[aria-label=Prices]');
    await p.waitForSelector('.pd.open', { timeout: 30000 });
    await p.waitForTimeout(2500);
    await p.click('.pd-add[aria-haspopup]');
    await p.waitForTimeout(500);
    await p.keyboard.press('/');
    await p.waitForTimeout(300);
    const inOtherField = { focus: await focusOf(p), value: await p.inputValue('.pd-search') };
    await p.keyboard.press('Escape');
    await p.keyboard.press('Escape');
    await p.waitForTimeout(400);
    const withModifier = {};
    for (const k of ['Control+/', 'Alt+/', 'Meta+/']) {
      await p.evaluate(() => document.activeElement?.blur());
      await p.keyboard.press(k);
      await p.waitForTimeout(300);
      withModifier[k] = await focusOf(p);
    }
    await p.click('button[aria-label=About]');
    await p.waitForSelector('dialog.about[open]', { timeout: 30000 });
    await p.waitForTimeout(500);
    await p.keyboard.press('/');
    await p.waitForTimeout(300);
    const withAbout = await p.evaluate(() => ({ searchFocused: document.activeElement === document.querySelector('.search input'), value: document.querySelector('.search input').value }));
    say(
      'key:slash',
      '1440x900: pressed the slash key with the focus on the page, on the History button, in the series picker field, with Control, Alt, Meta, and with the About window open',
      { fromThePage: fromBody, typedXSlashY: typed, fromTheHistoryButton: fromButton, inTheSeriesPickerField: inOtherField, withModifier, withTheAboutWindow: withAbout },
      /Search the atlas/.test(fromBody.focus) && fromBody.list === 'true' && typed === 'x/y' && /Search the atlas/.test(fromButton) && inOtherField.value.includes('/') && Object.values(withModifier).every((f) => !/Search the atlas/.test(f)) && !withAbout.searchFocused && withAbout.value === '',
    );
    await p.keyboard.press('Escape');

    // the keys of the About window
    await go(s, '', 5000);
    await p.click('button[aria-label=About]');
    await p.waitForSelector('dialog.about[open]', { timeout: 30000 });
    await p.waitForTimeout(500);
    const tab = () => p.evaluate(() => document.querySelector('[role=tab][aria-selected=true]').textContent.trim());
    await p.focus('#about-tab-about');
    const seq = {};
    for (const k of ['ArrowRight', 'ArrowLeft', 'ArrowLeft', 'End', 'ArrowRight', 'Home']) {
      await p.keyboard.press(k);
      await p.waitForTimeout(150);
      seq[k + (seq[k] ? '#2' : '')] = await tab();
    }
    const inside = async (key) => {
      await p.focus('#about-tab-about');
      const out = [];
      for (let i = 0; i < 16; i++) {
        await p.keyboard.press(key);
        out.push(await p.evaluate(() => !!document.activeElement.closest('dialog.about')));
      }
      return out.every(Boolean);
    };
    const tabIn = await inside('Tab');
    const shiftIn = await inside('Shift+Tab');
    await p.focus('#about-tab-about');
    await p.keyboard.press('Shift+Tab');
    const fromFirst = await focusOf(p);
    say('key:about-tabs', 'in the About window: pressed the arrow keys, End, Home on a tab; pressed Tab and Shift+Tab sixteen times', { keys: seq, tabStaysInside: tabIn, shiftTabStaysInside: shiftIn, shiftTabFromTheFirstTab: fromFirst }, seq.ArrowRight === 'Guide' && seq.ArrowLeft === 'About' && seq['ArrowLeft#2'] === 'Notices' && seq.End === 'Notices' && seq['ArrowRight#2'] === 'About' && seq.Home === 'About' && tabIn && shiftIn);
    await p.keyboard.press('Escape');

    // the keys of Search
    await go(s, '', 5000);
    await p.click('.search input');
    await p.waitForSelector('.sr-kind', { timeout: 20000 });
    await p.waitForTimeout(500);
    const k0 = await searchState(p);
    await p.keyboard.press('ArrowDown');
    const k1 = await searchState(p);
    await p.keyboard.press('ArrowUp');
    const k2 = await searchState(p);
    await p.keyboard.press('Enter');
    await p.waitForTimeout(900);
    const k3 = await searchState(p);
    await p.keyboard.press('Backspace');
    await p.waitForTimeout(500);
    const k4 = await searchState(p);
    await p.keyboard.press('Escape');
    await p.click('.search input');
    await p.keyboard.type('hormuz');
    await p.waitForTimeout(900);
    const k5 = await searchState(p);
    await p.keyboard.press('Enter');
    await p.waitForTimeout(2500);
    const k6 = await hashOf(p);
    say('key:search', 'in the Search field: ArrowDown, ArrowUp, Enter on a kind, Backspace in the empty field, then typed hormuz and pressed Enter', { focusedEmpty: k0.active, afterArrowDown: k1.active, afterArrowUp: k2.active, afterEnterOnAKind: { chip: k3.chip }, afterBackspace: { chip: k4.chip, active: k4.active }, typedHormuz: k5.active, afterEnterOnAResult: k6 }, !!k0.active && k1.active !== k0.active && k2.active === k0.active && !!k3.chip && !k4.chip && /sel=chokepoint:hormuz/.test(k6));

    // a chokepoint marker
    await go(s, '', 6000);
    await p.focus('.cp[aria-label="Strait of Hormuz"]');
    await p.keyboard.press('Enter');
    await p.waitForTimeout(2500);
    const enter = await hashOf(p);
    await p.keyboard.press('Escape');
    await p.waitForTimeout(1500);
    await p.focus('.cp[aria-label="Strait of Hormuz"]');
    const sy0 = await p.evaluate(() => scrollY);
    await p.keyboard.press('Space');
    await p.waitForTimeout(2500);
    const space = { hash: await hashOf(p), scrollY: await p.evaluate(() => scrollY) };
    say('key:chokepoint', 'focused the Hormuz marker; pressed Enter; Escape; focused it again; pressed Space', { enter, space, scrollYBefore: sy0 }, /sel=chokepoint:hormuz/.test(enter) && /sel=chokepoint:hormuz/.test(space.hash) && space.scrollY === sy0);

    // the page focus: Enter on a result or on a row of a page and Space on a marker take the focus to the heading; a click does not
    const headingFocused = () => p.evaluate(() => document.activeElement?.matches('h2.detail-title, .detail-title') ?? false);
    await go(s, '', 5000);
    await p.keyboard.press('Escape');
    await p.click('.search input');
    await p.keyboard.type('copper');
    await p.waitForTimeout(900);
    await p.keyboard.press('Enter');
    let viaEnter = false;
    for (let i = 0; i < 40 && !viaEnter; i++) {
      await p.waitForTimeout(700);
      viaEnter = await headingFocused();
    }
    await go(s, '', 5000);
    await p.focus('.cp[aria-label="Strait of Malacca"]');
    await p.keyboard.press('Space');
    let viaSpace = false;
    for (let i = 0; i < 40 && !viaSpace; i++) {
      await p.waitForTimeout(700);
      viaSpace = await headingFocused();
    }
    // the row leaves the document with its page: the page that opens is of another kind
    await go(s, '#sel=country:USA', 5000);
    await p.locator('.detail-panel button.bar-row', { hasText: 'Crude oil' }).first().focus();
    await p.keyboard.press('Enter');
    let viaRow = false;
    for (let i = 0; i < 40 && !viaRow; i++) {
      await p.waitForTimeout(700);
      viaRow = await headingFocused();
    }
    const rowHash = await hashOf(p);
    await go(s, '', 5000);
    await p.click('.search input');
    await p.keyboard.type('hormuz');
    await p.waitForTimeout(900);
    await p.click('.sr-opt >> nth=0');
    await p.waitForTimeout(5000);
    const viaClick = { headingFocused: await headingFocused(), focus: await focusOf(p), hash: await hashOf(p) };
    say('key:page-focus', 'opened a page with Enter on a Search result, with Space on a marker, with Enter on the crude oil of the page of the United States, and with a click on a Search result; asked whether the heading holds the focus', { enterOnAResult: viaEnter, spaceOnAMarker: viaSpace, enterOnARow: viaRow, rowHash, clickOnAResult: viaClick }, viaEnter && viaSpace && viaRow && /sel=commodity:crude-oil/.test(rowHash) && !viaClick.headingFocused && /sel=/.test(viaClick.hash));

    // the Year slider (the browser's keys) and Escape from it
    await go(s, '#c=copper&m=production', 7000);
    await p.click('button[aria-label=History]');
    await p.waitForSelector('.tl input[aria-label=Year]', { timeout: 20000 });
    await p.waitForTimeout(2000);
    await p.focus('.tl input[aria-label=Year]');
    const yr = () => p.evaluate(() => +document.querySelector('.tl input[aria-label=Year]').value);
    const bounds = await p.evaluate(() => { const r = document.querySelector('.tl input[aria-label=Year]'); return [+r.min, +r.max]; });
    const deltas = {};
    for (const k of ['ArrowLeft', 'ArrowLeft', 'ArrowRight', 'ArrowDown', 'ArrowUp', 'PageDown', 'PageUp']) {
      const a = await yr();
      await p.keyboard.press(k);
      await p.waitForTimeout(500);
      deltas[k + (deltas[k] !== undefined ? '#2' : '')] = (await yr()) - a;
    }
    await p.keyboard.press('Home');
    await p.waitForTimeout(500);
    const home = await yr();
    const hHome = await hashOf(p);
    await p.keyboard.press('End');
    await p.waitForTimeout(500);
    const end = await yr();
    await p.keyboard.press('Escape');
    await p.waitForTimeout(800);
    const tlClosed = await p.evaluate(() => !document.querySelector('.app.tl-open'));
    say('key:year', 'in History: focused the Year slider; pressed the arrow keys, Page Down, Page Up, Home, End, then Escape', { yearChangeByKey: deltas, home, end, range: bounds, addressAtHome: hHome, timelineClosedByEscape: tlClosed, addressAfter: await hashOf(p) }, deltas.ArrowLeft === -1 && deltas.ArrowRight === 1 && deltas.ArrowDown === -1 && deltas.ArrowUp === 1 && deltas.PageDown < -1 && deltas.PageUp > 1 && home === bounds[0] && end === bounds[1] && new RegExp('y=' + bounds[0]).test(hHome) && tlClosed);

    // any key while something moves: the last price counts as the price explorer opens; what the key left of it is read after the press
    await go(s, '', 5000);
    await p.evaluate(() => { location.hash = '#p=brent-d'; });
    // on a machine that draws slowly the movement ends by itself, and there is nothing for the key to end
    const counted = await p.waitForFunction(() => document.querySelector('.pd-count'), null, { timeout: 15000, polling: 'raf' }).then(() => true, () => false);
    await p.keyboard.press('Tab');
    const counting = await p.evaluate(() => document.querySelectorAll('.pd-count').length);
    say('key:moving', '1440x900: opened the price explorer, pressed Tab while its last price counted', { counted, stillCountingAfterTheKey: counting, focus: await focusOf(p) }, counted ? counting === 0 && (await focusOf(p)) !== 'body' : null);

    // the map's own keys
    await go(s, '', 7000);
    const A = await mapInfo(p);
    if (!A) {
      console.log('-- the map is read through /src/map/controller.ts, which only a dev server serves: key:map is not read');
    } else {
      await p.focus('canvas.maplibregl-canvas');
      const step = async (k) => {
        const a = await settledInfo(p);
        await p.keyboard.press(k);
        await p.waitForTimeout(300);
        return [a, await settledInfo(p)];
      };
      const r = {};
      for (const k of ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', '+', '-', 'Shift+ArrowRight', 'Shift+ArrowUp']) r[k] = await step(k);
      const d = (k, f) => +(r[k][1][f] - r[k][0][f]).toFixed(2);
      say(
        'key:map',
        'with the map focused: pressed the arrow keys, plus, minus, Shift+Right, Shift+Up',
        { ArrowLeft: { lng: d('ArrowLeft', 'lng') }, ArrowRight: { lng: d('ArrowRight', 'lng') }, ArrowUp: { lat: d('ArrowUp', 'lat') }, ArrowDown: { lat: d('ArrowDown', 'lat') }, plus: { zoom: d('+', 'zoom') }, minus: { zoom: d('-', 'zoom') }, ShiftRight: { bearing: d('Shift+ArrowRight', 'bearing') }, ShiftUp: { pitch: d('Shift+ArrowUp', 'pitch') } },
        d('ArrowLeft', 'lng') < 0 && d('ArrowRight', 'lng') > 0 && d('ArrowUp', 'lat') > 0 && d('ArrowDown', 'lat') < 0 && d('+', 'zoom') > 0 && d('-', 'zoom') < 0 && d('Shift+ArrowRight', 'bearing') !== 0 && d('Shift+ArrowUp', 'pitch') > 0,
      );
    }
    await s.ctx.close();
  },
]);

// The Tab order at the three sizes, and what the two skip links do
GROUPS.push([
  'keys: tab order',
  async (browser) => {
    for (const [w, h] of [
      [1440, 900],
      [820, 1180],
      [390, 844],
    ]) {
      const s = await scene(browser, w, h, '', { wait: 5500 });
      const p = s.p;
      const stops = [];
      for (let i = 0; i < 12; i++) {
        await p.keyboard.press('Tab');
        stops.push(await focusOf(p));
      }
      const sha = crypto.createHash('sha1').update(stops.join('|')).digest('hex').slice(0, 10);
      const skip = stops[0];
      let extra = {};
      if (w === 1440) {
        await p.focus('.skip-link[href="#map"]');
        await p.keyboard.press('Enter');
        await p.waitForTimeout(300);
        extra.enterOnSkipMapMarkers = await focusOf(p);
        await p.focus('.skip-link[href="#controls"]');
        await p.keyboard.press('Enter');
        await p.waitForTimeout(300);
        extra.enterOnSkipToControls = await p.evaluate(() => { const a = document.activeElement; return a ? (a.id || a.className || a.tagName) + ' in ' + (a.closest('#controls, .side-panel') ? 'the Controls' : 'elsewhere') : null; });
      }
      say('key:tab', `${w}x${h}: pressed Tab twelve times from the load (fingerprint ${sha}; the same stops as an earlier run give the same fingerprint)`, { stops, ...extra }, /Skip to controls/i.test(skip) && (w !== 1440 || (/zoom/i.test(extra.enterOnSkipMapMarkers) && /Controls/.test(extra.enterOnSkipToControls))));
      await s.ctx.close();
    }
    // the groups in order, with a page and the price explorer open (opened by the address, so that the first Tab starts from the load)
    const s = await scene(browser, 1440, 900, '#c=copper&m=production&sel=commodity:copper', { wait: 6000 });
    const p = s.p;
    await p.click('button[aria-label=Prices]');
    await p.waitForSelector('.pd.open', { timeout: 30000 });
    await p.waitForTimeout(2500);
    const openHash = await hashOf(p);
    await go(s, openHash, 8000);
    await p.waitForSelector('.pd.open', { timeout: 30000 });
    await p.waitForTimeout(3000);
    const groups = [];
    let prev = null;
    for (let i = 0; i < 260; i++) {
      await p.keyboard.press('Tab');
      const g = await p.evaluate(() => {
        const a = document.activeElement;
        if (!a || a === document.body) return 'end of the page';
        const w = (sel, name) => (a.closest(sel) ? name : null);
        return w('.cp', 'chokepoint markers') || (a.matches('.share-label') ? 'share labels' : null) || (a.classList.contains('skip-link') ? 'link "' + a.textContent.trim() + '"' : null) || w('header.topbar', 'top bar') || w('#controls', 'Controls') || w('aside.detail-panel', 'page') || w('section.pd', 'price explorer') || w('.tl', 'timeline') || (a.classList.contains('maplibregl-canvas') ? 'map' : null) || (a.matches('.maplibregl-ctrl-zoom-in,.maplibregl-ctrl-zoom-out') ? 'zoom buttons' : null) || (a.matches('.reset-view') ? 'Reset view' : null) || w('.legend-dock', 'legend') || 'other: ' + a.tagName + '.' + a.className;
      });
      if (g !== prev) groups.push(g);
      prev = g;
      if (g === 'end of the page') break;
    }
    const want = ['link "Skip to controls"', 'top bar', 'Controls', 'page', 'price explorer', 'link "Skip map markers"', 'map', 'chokepoint markers', 'share labels', 'zoom buttons', 'Reset view', 'legend'];
    const idx = want.map((x) => groups.indexOf(x));
    say('key:tab', '1440x900: with a page and the price explorer open, pressed Tab until the end of the page, noted each change of group', groups, idx.every((i) => i >= 0) && idx.every((v, i) => i === 0 || v > idx[i - 1]));
    await s.ctx.close();

    // any key while something moves: the figures of a page are held back, so that its mark draws itself; what is left of the movement is read in the same press
    const t = await scene(browser, 1440, 900, '', { wait: 6000 });
    let free;
    const held = new Promise((r) => (free = r));
    await t.p.route('**/data/commodities/iron-ore.json', async (route) => {
      await held;
      await route.continue().catch(() => {});
    });
    await t.p.evaluate(() => {
      window.__moving = () => document.getAnimations().filter((a) => a.effect?.target?.closest?.('.waiting')).length;
      addEventListener('keydown', () => { window.__left = window.__moving(); });
      location.hash = '#sel=commodity:iron-ore';
    });
    await t.p.waitForSelector('.waiting[data-on]', { timeout: 30000 });
    // on a machine that draws slowly the movement ends by itself, and there is nothing for the key to end
    const moved = await t.p.waitForFunction(() => window.__moving(), null, { timeout: 8000, polling: 'raf' }).then(() => true, () => false);
    await t.p.keyboard.press('Tab');
    const left = await t.p.evaluate(() => window.__left);
    const on = await focusOf(t.p);
    free();
    await t.p.waitForFunction(() => !document.querySelector('.waiting'), null, { timeout: 30000 });
    say('key:moving', '1440x900: held back the figures of a page, pressed Tab while its mark drew itself, then let the figures come', { moved, piecesStillMovingAfterTheKey: left, focus: on, signGoneWithThePage: true }, moved ? left === 0 && on !== 'body' : null);
    await t.ctx.close();
  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// What Escape closes, case by case: the fourteen cases (and the ones marked "x") of the Guide's Escape entry. Each case: what was open before,
// what is open after each press, and where the focus goes. The expected lists are written from the sentences of the Guide's entry "Escape".
GROUPS.push([
  'escape',
  async (browser) => {
    const PAGE = '#c=copper&m=production&sel=commodity:copper';
    const fresh = async (ctx, errs, hash = '', wait = 5500) => {
      const p = await ctx.newPage();
      p.on('pageerror', (e) => errors.push(String(e).split('\n')[0]));
      await p.goto(BASE + hash, { waitUntil: 'load' });
      await p.waitForSelector('canvas.maplibregl-canvas', { timeout: 30000 });
      await p.waitForTimeout(wait);
      return p;
    };
    const prices = async (p) => {
      await p.click('button[aria-label=Prices]');
      await p.waitForSelector('.pd.open', { timeout: 30000 });
      await p.waitForTimeout(2500);
    };
    const picker = async (p) => {
      await p.click('.pd-add[aria-haspopup]');
      await p.waitForTimeout(500);
    };
    const dd = async (p, i) => {
      await p.click(`details.dd >> nth=${i} >> summary`);
      await p.waitForTimeout(500);
    };
    const typeIn = async (p, q) => {
      await p.click('.search input');
      await p.keyboard.type(q);
      await p.waitForTimeout(900);
    };
    const aboutOpen = async (p) => {
      await p.click('button[aria-label=About]');
      await p.waitForSelector('dialog.about[open]', { timeout: 30000 });
      await p.waitForTimeout(800);
    };
    // [id, what is set up, hash, setup, expected open layers after Escape 1, 2, 3 (a list of the tokens), phone]
    const CASES = [
      ['1', 'a Controls dropdown open, the focus on its summary', '', async (p) => dd(p, 0), [[]]],
      ['1b', 'x: a dropdown open, the focus on a control in it', '', async (p) => { await dd(p, 0); await p.evaluate(() => document.querySelector('details.dd[open] .dd-body button, details.dd[open] .dd-body input')?.focus()); await p.waitForTimeout(200); }, [[]]],
      ['1c', 'x: a page open and a dropdown open with the focus in it', PAGE, async (p) => dd(p, 1), [['page'], []]],
      ['2', 'a dropdown open, then Prices and the series picker (the focus is in the picker field)', '', async (p) => { await dd(p, 0); await prices(p); await picker(p); }, [['dropdown', 'explorer'], ['dropdown']]],
      ['2b', 'x: Prices and the picker open, then the focus on a dropdown summary', '', async (p) => { await prices(p); await picker(p); await dd(p, 0); }, [['explorer'], []]],
      ['2c', 'x: the price explorer, then a dropdown open with the focus on its summary', '#c=copper&m=production', async (p) => { await prices(p); await dd(p, 1); }, [['explorer'], []]],
      ['2d', 'x: a page and the price explorer, then a dropdown open with the focus on its summary', PAGE, async (p) => { await prices(p); await dd(p, 1); }, [['page', 'explorer'], ['page'], []]],
      ['3', 'Search with a query and its list open', '', async (p) => typeIn(p, 'cop'), [[]]],
      ['3b', 'x: a page open, Search with a query', PAGE, async (p) => typeIn(p, 'cop'), [['page'], []]],
      ['3d', 'x: the price explorer open, Search with a query', '#c=copper&m=production', async (p) => { await prices(p); await typeIn(p, 'cop'); }, [['explorer'], []]],
      ['3c', 'x: Search empty with its list of kinds open', '', async (p) => { await p.click('.search input'); await p.waitForTimeout(700); }, [[]]],
      ['4', 'Search with a kind chosen (a chip)', '', async (p) => { await p.click('.search input'); await p.waitForTimeout(700); await p.click('.sr-kind >> nth=0'); await p.waitForTimeout(700); }, [[]]],
      ['4b', 'x: a kind chosen and a query typed', '', async (p) => { await p.click('.search input'); await p.waitForTimeout(700); await p.click('.sr-kind >> nth=0'); await p.waitForTimeout(500); await p.keyboard.type('cop'); await p.waitForTimeout(700); }, [[]]],
      ['5', 'the price explorer with its series picker open', '#c=copper&m=production', async (p) => { await prices(p); await picker(p); }, [['explorer'], []]],
      ['5b', 'the price explorer with the Options window open (the focus on a switch in it)', '#c=copper&m=production', async (p) => { await prices(p); await p.click('.pd-opts-btn'); await p.waitForTimeout(1500); }, [['explorer'], []]],
      ['5c', 'x: a page and the price explorer with the Options window open', PAGE, async (p) => { await prices(p); await p.click('.pd-opts-btn'); await p.waitForTimeout(1500); }, [['page', 'explorer'], ['page'], []]],
      ['5e', 'x: the series picker and the Options window both open (the second opened with the keyboard)', '#c=copper&m=production', async (p) => { await prices(p); await picker(p); await p.evaluate(() => document.querySelector('.pd-opts-btn')?.focus()); await p.keyboard.press('Enter'); await p.waitForTimeout(1500); }, [['window', 'explorer'], ['explorer'], []]],
      ['5f', 'x: the Options window open and a Controls dropdown opened with the keyboard, the focus in the dropdown', '#c=copper&m=production', async (p) => { await prices(p); await p.click('.pd-opts-btn'); await p.waitForTimeout(1500); await p.focus('details.dd >> nth=1 >> summary'); await p.keyboard.press('Enter'); await p.waitForTimeout(500); }, [['window', 'explorer'], ['explorer'], []]],
      ['5g', 'x: the Options window open and the Search field holding the focus with a query', '#c=copper&m=production', async (p) => { await prices(p); await p.click('.pd-opts-btn'); await p.waitForTimeout(1500); await p.focus('.search input'); await p.keyboard.type('cop'); await p.waitForTimeout(900); }, [['window', 'explorer'], ['explorer'], []]],
      ['5h', 'the price explorer with the notes on the chart open (the focus on the window)', '#c=copper&m=production', async (p) => { await prices(p); await p.click('.pd-info'); await p.waitForTimeout(600); }, [['explorer'], []]],
      ['6', 'the price explorer with the price board open', '#c=copper&m=production', async (p) => { await prices(p); await p.click('button:has-text("Price board")'); await p.waitForTimeout(1200); }, [['explorer'], []]],
      ['6c', 'x: a page and the price explorer with the price board open', PAGE, async (p) => { await prices(p); await p.click('button:has-text("Price board")'); await p.waitForTimeout(1200); }, [['page', 'explorer'], ['page'], []]],
      ['6d', 'x: the Options window left open and the price board opened with the keyboard (the window closes with the opening)', '#c=copper&m=production', async (p) => { await prices(p); await p.click('.pd-opts-btn'); await p.waitForTimeout(1500); await p.evaluate(() => document.querySelector('.pd-board-btn')?.focus()); await p.keyboard.press('Enter'); await p.waitForTimeout(1200); }, [['explorer'], []]],
      ['6b', 'x: the price board open, the focus on a button of the board', '#c=copper&m=production', async (p) => { await prices(p); await p.click('button:has-text("Price board")'); await p.waitForTimeout(1200); await p.evaluate(() => document.querySelector('.pb button')?.focus()); await p.waitForTimeout(200); }, [['explorer'], []]],
      ['7', 'the price explorer alone', '#c=copper&m=production', async (p) => prices(p), [[]]],
      ['8', 'a page alone, opened by the address', PAGE, async () => {}, [[]]],
      ['8b', 'x: a page alone, opened with Enter on a Search result', '', async (p) => { await typeIn(p, 'copper'); await p.keyboard.press('Enter'); await p.waitForTimeout(3000); }, [['search'], []]],
      ['9', 'a page and the price explorer (the page first)', PAGE, async (p) => prices(p), [['page'], []]],
      ['9c', 'x: a page and the price explorer both in the address (the explorer was open at load)', PAGE + '&p=copper-m', async () => {}, [['page'], []]],
      ['9b', 'x: the price explorer, then a page opened by Search', '#c=copper&m=production', async (p) => { await prices(p); await typeIn(p, 'Hormuz'); await p.keyboard.press('Enter'); await p.waitForTimeout(3000); }, [['page'], ['search'], []]],
      ['10', 'the History timeline alone', '', async (p) => { await p.click('button[aria-label=History]'); await p.waitForTimeout(1500); }, [[]]],
      ['11', 'a page and the History timeline', PAGE, async (p) => { await p.click('button[aria-label=History]'); await p.waitForTimeout(1500); }, [['timeline'], []]],
      ['12', 'the About window over a page', PAGE, async (p) => aboutOpen(p), [['page'], []]],
      ['12b', 'x: the About window over a page and the History timeline', PAGE, async (p) => { await p.click('button[aria-label=History]'); await p.waitForTimeout(1200); await aboutOpen(p); }, [['page', 'timeline'], ['timeline'], []]],
      ['13', 'the About window on the Quality tab with a reason open', '', async (p) => { await aboutOpen(p); await p.click('#about-tab-quality'); await p.waitForTimeout(1500); await p.keyboard.press('Tab'); await p.evaluate(() => document.querySelector('dialog.about .cov-btn[aria-expanded]')?.focus()); await p.waitForTimeout(500); }, [['about'], []]],
      ['14', 'phone: the search overlay, the focus in its field', '', async (p) => { await p.click('button[aria-label=Search]'); await p.waitForTimeout(800); }, [[]], true],
      ['14b', 'phone: the overlay with a query', '', async (p) => { await p.click('button[aria-label=Search]'); await p.waitForTimeout(600); await p.keyboard.type('cop'); await p.waitForTimeout(700); }, [[]], true],
      ['14c', 'phone: the overlay, the focus on Cancel', '', async (p) => { await p.click('button[aria-label=Search]'); await p.waitForTimeout(600); await p.evaluate(() => document.querySelector('.sr-cancel')?.focus()); await p.waitForTimeout(200); }, [[]], true],
      ['14e', 'phone: the price explorer with the Options window open (it spans the drawer)', '#c=copper&m=production', async (p) => { await prices(p); await p.click('.pd-opts-btn'); await p.waitForTimeout(1500); }, [['explorer'], []], true],
      ['14d', 'phone: the overlay with a kind chosen, the focus on the chip', '', async (p) => { await p.click('button[aria-label=Search]'); await p.waitForTimeout(700); await p.click('.sr-kind >> nth=0'); await p.waitForTimeout(500); await p.evaluate(() => document.querySelector('.sr-chip')?.focus()); await p.waitForTimeout(200); }, [[]], true],
    ];
    for (const phone of [false, true]) {
      const s = await scene(browser, phone ? 390 : 1440, phone ? 844 : 900, '', { wait: 500 });
      for (const [id, label, hash, setup, expected] of CASES.filter((c) => !!c[5] === phone && (!process.env.CASES || process.env.CASES.split(',').includes(c[0])))) {
        let p;
        try {
          p = await fresh(s.ctx, null, hash);
          await setup(p);
          const seq = await escapes(p, expected.length + 1);
          const ok = expected.every((want, i) => sameSet(seq[i + 1].open, want));
          say('key:escape', `${phone ? '390x844' : '1440x900'} case ${id}: ${label}; pressed Escape ${expected.length + 1} times`, `${showSeq(seq)}  [expected after each press: ${expected.map((e) => e.join('+') || 'nothing').join(' ; ')}]`, ok);
        } catch (e) {
          say('key:escape', `case ${id}: ${label}`, 'ERROR ' + String(e).split('\n')[0], false);
        }
        if (p) await p.close();
      }
      await s.ctx.close();
    }
  },
]);
// ---------------------------------------------------------------------------------------------------------------------------------------------
// The price explorer's own controls and words (the entries of the Guide on the explorer, its statistics, the Options window with its switches, units and currency, the notes, the board, the CSV,
// basis, late series and price units), the address it writes, the name of its chart, what the status line says of it, and the focus after a price
// series chosen in the Search
GROUPS.push([
  'pricetool',
  async (browser) => {
    const txt = (p, sel) => p.evaluate((s) => document.querySelector(s)?.innerText.replace(/\s+/g, ' ').trim() ?? null, sel);
    const waitOpen = async (p) => {
      await p.waitForSelector('.pd.open', { timeout: 30000 });
      await p.waitForTimeout(2500);
    };
    const hashNow = (p) => hashOf(p);
    // The months that the checks below name are read from the index of the prices that the site serves and from the address, never written
    // here: the series grow every week or month, and a month written here is false at the next update.
    const priceIndex = await (await fetch(BASE + 'data/prices/index.json')).json();
    const metaOf = (id) => priceIndex.find((m) => m.id === id);
    const MONTH_WORDS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const monthWords = (ym) => `${MONTH_WORDS[Number(ym.slice(5, 7)) - 1]} ${ym.slice(0, 4)}`;
    // the switches, the units and the currency are in the Options window, the full lines of the sources in the notes: each is opened where it is closed
    const options = async (p) => {
      if (await p.$('.pd-opts')) return;
      await p.click('.pd-opts-btn');
      await p.waitForSelector('.pd-opts');
      await p.waitForTimeout(400);
    };
    const notes = async (p) => {
      if (!(await p.$('.pd-notes'))) {
        await p.click('.pd-info');
        await p.waitForSelector('.pd-notes');
        await p.waitForTimeout(300);
      }
      return txt(p, '.pd-notes');
    };
    const switches = async (p) => (await options(p), p.evaluate(() => Object.fromEntries([...document.querySelectorAll('.pd-toggle')].map((e) => [e.textContent.trim(), e.getAttribute('aria-checked') + (e.disabled ? ' (greyed)' : '')]))));
    const chartName = (p) => p.evaluate(() => document.querySelector('.pd-chart [role=img]')?.getAttribute('aria-label') ?? null);
    const spoken = (p) =>
      p.evaluate(() => {
        const r = window.__said ? window.__said.slice() : [];
        if (window.__said) window.__said.length = 0;
        return r;
      });
    const listen = (p) =>
      p.evaluate(() => {
        window.__said = [];
        const n = document.querySelector('[role=status][aria-live=polite][aria-atomic=true].sr-only');
        new MutationObserver(() => window.__said.push(n.textContent)).observe(n, { childList: true, characterData: true, subtree: true });
      });

    // ---- 1440x900: the drawer, the statistics, the switches
    let s = await scene(browser, 1440, 900, '#p=copper-m,brent-m', { wait: 5000 });
    let p = s.p;
    await waitOpen(p);
    await listen(p);
    const chips = await p.evaluate(() => [...document.querySelectorAll('.pd-chip')].map((c) => ({ text: c.innerText.replace(/\s+/g, ' ').trim(), cross: !!c.querySelector('.pd-chip-x'), pressed: c.querySelector('.pd-chip-main')?.getAttribute('aria-pressed') })));
    const closeLabel = await p.evaluate(() => document.querySelector('.pd-close:not(.pd-size)')?.getAttribute('aria-label'));
    const fold1 = await p.evaluate(() => ({ present: !!document.querySelector('.pd-side details'), open: !!document.querySelector('.pd-side details[open]') }));
    await p.click('.pd-side summary');
    await p.waitForTimeout(800);
    const foldFirst = await txt(p, '.pd-side details');
    await p.click('.pd-chip-main >> nth=1');
    await p.waitForTimeout(1200);
    const foldSecond = await txt(p, '.pd-side details');
    const pressed = await p.evaluate(() => [...document.querySelectorAll('.pd-chip-main')].map((b) => b.getAttribute('aria-pressed')));
    await p.click('.pd-chip-x >> nth=1');
    await p.waitForTimeout(1500);
    const oneChip = await p.evaluate(() => ({ chips: document.querySelectorAll('.pd-chip').length, crosses: document.querySelectorAll('.pd-chip-x').length }));
    const dateBits = await p.evaluate(() => ({ field: !!document.querySelector('.pd-lookup input[aria-label^="Date lookup"]'), go: document.querySelector('.pd-lookup button[type=submit]')?.textContent.trim() }));
    say(
      'prices:drawer',
      'opened copper and Brent; read the chips, pressed the second chip with the Seasonal pattern fold open, removed it with its cross, read the Date field and the Close button',
      { chips, closeLabel, foldFirst: foldFirst?.slice(0, 40), foldSecond: foldSecond?.slice(0, 40), pressed, afterRemoval: oneChip, dateBits },
      chips.length === 2 && chips.every((c) => c.cross) && /USD\/t/.test(chips[0].text) && / R$/.test(chips[1].text) && !/ R$/.test(chips[0].text) && closeLabel === 'Close price explorer' && /Copper/.test(foldFirst) && /Brent/.test(foldSecond) && pressed.join() === 'false,true' && oneChip.chips === 1 && oneChip.crosses === 0 && dateBits.field && dateBits.go === 'Go',
    );
    // the statistics: one series gives the tiles, the Volatility tile and the closed fold; two give a row each
    const single = await txt(p, '.pd-stats');
    const foldClosedOnOpening = fold1.present && !fold1.open;
    await p.click('.pd-add[aria-haspopup]');
    await p.waitForTimeout(500);
    await p.fill('.pd-pop input', 'gold');
    await p.waitForTimeout(400);
    await p.click('.pd-pop [role=option] >> nth=0');
    await p.waitForTimeout(1800);
    const rows = await p.evaluate(() => ({ rows: document.querySelectorAll('.pd-st').length, tiles: document.querySelectorAll('.pd-tile').length, head: document.querySelector('.pd-st-cols')?.innerText.replace(/\s+/g, ' ') }));
    await p.mouse.move(700, 700);
    const box = await p.locator('.pd-chart .u-over').boundingBox();
    await p.mouse.move(box.x + box.width * 0.4, box.y + box.height * 0.5);
    await p.waitForTimeout(500);
    const hover = await txt(p, '.pd-read');
    await p.fill('.pd-lookup input', 'Mar 2008');
    await p.click('.pd-lookup button[type=submit]');
    await p.mouse.move(5, 5);
    await p.waitForTimeout(900);
    const looked = await txt(p, '.pd-read');
    say(
      'prices:stats',
      'read the statistics of one series, then of two; hovered the chart and looked up Mar 2008; read the fold on opening',
      { single: single?.slice(0, 200), foldClosedOnOpening, twoSeries: rows, hover: hover?.slice(0, 90), looked: looked?.slice(0, 110) },
      /LAST[\s\S]*CHANGE[\s\S]*LOW[\s\S]*HIGH/i.test(single) && new RegExp('LAST[\\s\\S]*' + monthWords(metaOf('copper-m').stats.last.t) + '[\\s\\S]*CHANGE', 'i').test(single) && /VOLATILITY/i.test(single) && /a year/.test(single) && foldClosedOnOpening && rows.rows === 2 && rows.tiles === 0 && /LAST CHANGE LOW HIGH/i.test(rows.head) && /at cursor/i.test(hover) && /lookup · mar 2008/i.test(looked),
    );
    // the reasons the fold and the tile give when they have nothing: an annual series, and a window of too few years
    await go(s, '#p=barley-a', 5000);
    await waitOpen(p);
    const annualFold = await txt(p, '.pd-side');
    const annualVol = await txt(p, '.pd-stats');
    await go(s, '#p=copper-m&pr=2024-01-01_2026-10-01', 5000);
    await waitOpen(p);
    await p.click('.pd-side summary');
    await p.waitForTimeout(800);
    const fewFold = await txt(p, '.pd-side details');
    say('prices:stats', 'opened an annual series, then a window of under three years: read what the fold and the Volatility tile say', { annualVolatility: annualVol?.slice(annualVol.indexOf('VOLATILITY')), annualFold: /Not for annual series/.test(annualFold), fewFold: fewFold?.slice(0, 80) }, /VOLATILITY — /i.test(annualVol) && /Not for annual series/.test(annualFold) && /Fewer than \w+ years in view|Fewer than \d+ years in view/.test(fewFold));
    // the switches
    await go(s, '#p=copper-m', 5000);
    await waitOpen(p);
    await listen(p);
    const sw0 = await switches(p);
    const h0 = await hashNow(p);
    const pf = async () => (/pf=([a-z]*)/.exec(await hashNow(p)) || [])[1] || '';
    const click = async (label, wait = 1000) => {
      await options(p);
      await p.click(`.pd-toggle:has-text("${label}")`);
      await p.waitForTimeout(wait);
    };
    const flags = {};
    await click('Index to 100');
    flags.index = await pf();
    flags.baseLine = await notes(p);
    await click('Index to 100');
    flags.indexOff = await pf();
    // Real prices replaces the series by its annual real twin: the average goes grey, and a sentence takes the place of the units and of the currency
    await click('Real prices', 1500);
    flags.real = await pf();
    flags.realSwitches = await switches(p);
    flags.realUnits = await p.evaluate(() => ({ rows: document.querySelectorAll('.pd-opts .pdu-row, .pd-opts .pdu-cur').length, note: document.querySelector('.pd-opts .pdu-note')?.textContent ?? null }));
    await click('Real prices', 1500);
    await click('Log scale');
    flags.log = await pf();
    await click('12-month average');
    flags.avg = await pf();
    await click('Events');
    flags.events = await pf();
    flags.eventsOff = (await switches(p)).Events;
    const nameLog = await chartName(p);
    // the base of the index is the first month of the range in view, which the address held before any switch was pressed
    const range0 = /pr=(\d{4}-\d{2})-\d{2}_/.exec(h0);
    say(
      'prices:switches',
      'switched Index to 100, Real prices, Log scale, 12-month average and Events one after the other on copper; read the address, the base date line, the greyed controls',
      { before: sw0, hashBefore: h0, flags, chartName: nameLog },
      Object.keys(sw0).join() === 'Index to 100,Events,Real prices,Log scale,12-month average' &&
        flags.index === 'i' && /start of the visible range/.test(flags.baseLine) && !!range0 && flags.baseLine.includes(`(${monthWords(range0[1])})`) && flags.indexOff === '' &&
        flags.real === 'r' && flags.realSwitches['12-month average'].includes('greyed') && flags.realUnits.rows === 0 && /^Real prices are in constant 2010 dollars/.test(flags.realUnits.note ?? '') &&
        flags.log === 'l' && flags.avg === 'la' && flags.events === 'la' && flags.eventsOff === 'false' && !/Events/.test(await hashNow(p)),
    );
    // Index to 100 is on by itself and greyed when the units are more than the axes; greyed for a deviation; Log scale greyed for a value at or below zero
    await go(s, '#p=copper-m,brent-m,gold-m', 5000);
    await waitOpen(p);
    const forced = await switches(p);
    const forcedName = await chartName(p);
    await go(s, '#p=igrea-m', 5000);
    await waitOpen(p);
    const dev = await switches(p);
    await go(s, '#p=wti-d', 5000);
    await waitOpen(p);
    const zero = await switches(p);
    await go(s, '#p=barley-a', 5000);
    await waitOpen(p);
    const annual = await switches(p);
    await go(s, '#p=freight-ppi-m', 5000);
    await waitOpen(p);
    const noReal = await switches(p);
    say(
      'prices:switches',
      'opened three series in three units, a deviation from a trend, a daily price that goes below zero, an annual series and an index with no real twin: read which switches are on and greyed',
      { threeUnits: forced['Index to 100'], deviation: dev['Index to 100'], dailyBelowZero: zero['Log scale'], annual: annual['12-month average'], noRealTwin: noReal['Real prices'] },
      /^true \(greyed\)/.test(forced['Index to 100']) && /\(greyed\)/.test(dev['Index to 100']) && /\(greyed\)/.test(zero['Log scale']) && /\(greyed\)/.test(annual['12-month average']) && /\(greyed\)/.test(noReal['Real prices']) && /indexed/.test(forcedName),
    );
    say('prices:drawer', 'read the name of the chart with the units forced to an index', forcedName, /^Price chart: Copper, USD\/t, indexed; Brent crude, USD\/bbl, indexed; Gold, USD\/troy oz, indexed\. Lines indexed to 100/.test(forcedName));

    // ---- the Options window, its units and its currency, at three sizes
    for (const [w, h] of [
      [1440, 900],
      [820, 1180],
      [390, 844],
    ]) {
      const size = `${w}x${h}`;
      const t = await scene(browser, w, h, '#p=copper-m,brent-m', { wait: 5000 });
      await waitOpen(t.p);
      await options(t.p);
      await t.p.waitForTimeout(1100);
      const win = await t.p.evaluate(() => {
        const r = document.querySelector('.pd-opts').getBoundingClientRect();
        const d = document.querySelector('.pd').getBoundingClientRect();
        return { role: document.querySelector('.pd-opts').getAttribute('role'), label: document.querySelector('.pd-opts').getAttribute('aria-label'), left: Math.round(r.left), width: Math.round(r.width), inside: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight, drawerWidth: Math.round(d.width), heads: [...document.querySelectorAll('.pdu-h')].map((e) => e.textContent), published: [...document.querySelectorAll('.pdu-opt[aria-pressed=true]')].map((e) => e.textContent.trim()) };
      });
      await t.p.click('.pdu-opt:has-text("USD/lb")');
      await t.p.waitForTimeout(800);
      const factor = await txt(t.p, '.pdu-text');
      await t.p.click('.pdu-row >> nth=1 >> .pdu-opt:has-text("USD/t")');
      await t.p.waitForTimeout(800);
      const assumption = await t.p.evaluate(() => [...document.querySelectorAll('.pdu-text')].map((e) => e.innerText.replace(/\s+/g, ' ')).find((x) => /assumption/.test(x)) ?? null);
      const hashU = await hashNow(t.p);
      say(
        'prices:units',
        `${size}: opened the Options window on copper and Brent, chose USD/lb for copper and USD/t for Brent, read the window, the factor and the kinds`,
        { win, factor, assumption: assumption?.slice(0, 120), hash: hashU },
        win.role === 'dialog' && win.label === 'Options' && win.heads.join() === 'Unit,Currency' && win.published.some((x) => /as published/.test(x)) && win.inside && /definition/.test(factor) && /assumption/.test(assumption ?? '') && /pu=/.test(hashU) && (w >= 500 || win.width >= w * 0.9),
      );
      if (w === 1440) {
        await t.p.click('.pdu-cur .pdu-opt:has-text("EUR")');
        await t.p.waitForTimeout(1500);
        const cur = await t.p.evaluate(() => ({ codes: [...document.querySelectorAll('.pdu-cur .pdu-opt')].map((e) => e.textContent.trim()), source: document.querySelector('.pdu-cur .pdu-text')?.innerText, chips: [...document.querySelectorAll('.pd-chip-unit')].map((e) => e.textContent) }));
        cur.closing = /Exchange rates:.*modified by the Atlas/.exec((await notes(t.p)) ?? '')?.[0] ?? null;
        cur.foot = await txt(t.p, '.pd-source');
        const hashC = await hashNow(t.p);
        await t.p.keyboard.press('Escape');
        await t.p.waitForTimeout(300);
        const nameEur = await chartName(t.p);
        say(
          'prices:currency',
          'chose EUR in the Currency section on copper and Brent; read the codes, the sentence of the source, the chips, the line under the chart, the closing line of the notes and the address',
          { codes: cur.codes.join(' '), source: cur.source?.slice(0, 90), chips: cur.chips, foot: cur.foot, closing: cur.closing?.slice(0, 120), hash: hashC, chartName: nameEur },
          cur.codes.join() === 'USD, as published,EUR,CNY,JPY,INR,AUD,BRL' && /European Central Bank/.test(cur.source) && cur.chips.every((c) => /^EUR\//.test(c)) && /modified by the Atlas/.test(cur.closing ?? '') && /rates: ECB, modified by the Atlas/.test(cur.foot ?? '') && /pc=EUR/.test(hashC) && /EUR\/lb/.test(nameEur),
        );
        // an annual series and a daily series stay as they are and are listed as not converted; with no monthly price in US dollars the codes are greyed
        await go(t, '#p=wti-d', 5000);
        await waitOpen(t.p);
        await options(t.p);
        await t.p.waitForTimeout(1100);
        const daily = await t.p.evaluate(() => ({ codes: [...document.querySelectorAll('.pdu-cur .pdu-opt')].map((e) => e.textContent.trim() + (e.disabled ? ' (greyed)' : '')), note: [...document.querySelectorAll('.pdu-cur .pdu-text')].map((e) => e.innerText).find((x) => /^Not converted/.test(x)) ?? null }));
        say('prices:currency', 'opened a daily series alone and read the Currency section', daily, daily.codes.every((c) => /greyed/.test(c)) && /daily series/.test(daily.note ?? ''));
        await go(t, '#p=copper-m', 5000);
        await waitOpen(t.p);
        await options(t.p);
        await t.p.click('.pd-toggle:has-text("Real prices")');
        await t.p.waitForTimeout(1500);
        const real = await t.p.evaluate(() => ({ units: document.querySelectorAll('.pd-opts .pdu-row, .pd-opts .pdu-cur').length, note: document.querySelector('.pd-opts .pdu-note')?.textContent ?? null }));
        say('prices:units', 'opened copper with Real prices on: read what stands in the place of the units', { realPrices: real }, real.units === 0 && /^Real prices/.test(real.note ?? ''));
      }
      await t.ctx.close();
    }

    // ---- what the fold says when it has nothing, the picker's list, the fold's readout, the sentence in the place of the units, the board's row, the sentences
    s = await scene(browser, 1440, 900, '#p=copper-m', { wait: 5000 });
    p = s.p;
    await waitOpen(p);
    const foldAt = async (hash) => {
      await go(s, hash, 4000);
      await waitOpen(p);
      if (await p.evaluate(() => !!document.querySelector('.pd-side details'))) {
        await p.click('.pd-side summary');
        await p.waitForTimeout(700);
      }
      return (await txt(p, '.pd-side .pd-fold')) ?? '';
    };
    const reasons = {
      deviation: await foldAt('#p=igrea-m&pr=1970-01-01_2026-10-01'),
      deviationB: await foldAt('#p=gscpi-m'),
      gaps: await foldAt('#p=phosrock-m&pr=2021-10-01_2026-10-01'),
      short: await foldAt('#p=copper-m&pr=2025-10-01_2026-10-01'),
      zero: await foldAt('#p=spread:brent-dubai-m&pr=2006-10-01_2026-10-01'),
      negativeDay: await foldAt('#p=wti-d&pr=1986-01-01_2026-10-01'),
    };
    say(
      'prices:stats',
      'opened the fold on a deviation series (twice), on a series with a gap of a calendar month, on a window of one year, on a spread with a month below zero and on a daily price that had one negative day: read what it says',
      Object.fromEntries(Object.entries(reasons).map(([k, v]) => [k, v.slice(0, 90)])),
      /^Not for a deviation from a trend or an average, which crosses zero$/.test(reasons.deviation) && /^Not for a deviation/.test(reasons.deviationB) && /fewer than \w+ usable values in view$/.test(reasons.gaps) && /Fewer than \w+ years in view$/.test(reasons.short) && /at or below zero$/.test(reasons.zero) && /Jan \d+\.\d, Feb/.test(reasons.negativeDay),
    );
    await go(s, '#p=copper-m', 4000);
    await waitOpen(p);
    await p.click('.pd-side summary');
    await p.waitForTimeout(800);
    const svg = await p.locator('.pdf-svg').boundingBox();
    const at0 = await txt(p, '.pdf-at');
    await p.mouse.move(svg.x + svg.width * 0.45, svg.y + svg.height / 2);
    await p.waitForTimeout(300);
    const at1 = await txt(p, '.pdf-at');
    await p.mouse.move(5, 5);
    await p.waitForTimeout(300);
    const at2 = await txt(p, '.pdf-at');
    say('prices:stats', 'opened the fold on copper, put the pointer over its line, then took it away', { before: at0, over: at1, away: at2 }, !at0 && /^[A-Z][a-z]{2} \d+\.\d$/.test(at1 ?? '') && !at2);
    await p.click('.pd-add[aria-haspopup]');
    await p.waitForTimeout(500);
    const families = await p.evaluate(() => [...document.querySelectorAll('.pd-pop .pd-fam')].map((e) => e.textContent.trim()));
    await p.fill('.pd-search', 'Brent minus WTI');
    await p.waitForTimeout(400);
    const spreadOpt = await p.evaluate(() => ({ marked: document.querySelector('.pd-opt')?.getAttribute('aria-selected'), title: document.querySelector('.pd-opt')?.title ?? '' }));
    await p.click('.pd-opt >> nth=0');
    await p.waitForTimeout(1500);
    const added = await p.evaluate(() => [...document.querySelectorAll('.pd-chip-main')].map((e) => e.innerText.replace(/\s+/g, ' ').slice(0, 40)));
    const spreadBasis = await txt(p, '.pd-basis');
    await p.click('.pd-add[aria-haspopup]');
    await p.waitForTimeout(500);
    await p.fill('.pd-search', 'Brent minus WTI');
    await p.waitForTimeout(400);
    const marked = await p.evaluate(() => document.querySelector('.pd-opt')?.getAttribute('aria-selected'));
    await p.click('.pd-opt >> nth=0');
    await p.waitForTimeout(1500);
    const removed = await p.evaluate(() => [...document.querySelectorAll('.pd-chip-main')].map((e) => e.innerText.replace(/\s+/g, ' ').slice(0, 40)));
    say(
      'prices:drawer',
      'opened the picker, read its groups, chose a spread (it was added), read its line under What the price measures, chose it again from the list (it was removed)',
      { families, listed: spreadOpt.marked, added, basis: spreadBasis?.slice(spreadBasis.indexOf('Brent minus'), spreadBasis.indexOf('Brent minus') + 150), marked, removed },
      families.includes('Spreads and ratios') && spreadOpt.marked === 'false' && /Arithmetic on two published series/.test(spreadOpt.title) && added.length === 2 && /Brent crude, daily spot \(FOB\) minus WTI crude/.test(spreadBasis) && marked === 'true' && removed.length === 1,
    );
    await go(s, '#p=igrea-m', 4000);
    await waitOpen(p);
    await options(p);
    const none = await p.evaluate(() => ({ units: document.querySelectorAll('.pd-opts .pdu-row, .pd-opts .pdu-cur').length, note: document.querySelector('.pd-opts .pdu-note')?.textContent ?? null }));
    await go(s, '#p=copper-m', 4000);
    await waitOpen(p);
    await options(p);
    await p.waitForTimeout(800);
    await p.evaluate(() => document.querySelector('.pd-board-btn')?.focus());
    await p.keyboard.press('Enter');
    await p.waitForTimeout(1000);
    const covered = await p.evaluate(() => ({ board: !!document.querySelector('.pb'), window: !!document.querySelector('.pd-opts') }));
    await p.focus('.pb-name >> nth=1');
    await p.keyboard.press('Enter');
    await p.waitForTimeout(1500);
    const rowFocus = await p.evaluate(() => ({ board: !!document.querySelector('.pb'), focus: document.activeElement?.getAttribute('aria-label') ?? document.activeElement?.tagName, open: !!document.querySelector('.pd.open') }));
    say(
      'prices:units',
      'opened a deviation series and read the Options window; opened Options on copper and the Price board with the keyboard; chose a row of the board with Enter',
      { deviation: none, windowWhenTheBoardOpens: covered, afterRow: rowFocus },
      none.units === 0 && /No charted series has another unit or another currency/.test(none.note ?? '') && covered.board && !covered.window && !rowFocus.board && rowFocus.focus === 'Price explorer' && rowFocus.open,
    );
    await go(s, '#p=copper-m', 4000);
    await waitOpen(p);
    await p.fill('.pd-lookup input', 'zzz');
    await p.click('.pd-lookup button[type=submit]');
    await p.waitForTimeout(500);
    const badDate = await txt(p, '.pd-lookup em');
    const emptyReadout = await txt(p, '.pd-read .pd-empty');
    say('prices:drawer', 'typed a word in the Date field and pressed Go; read the message and the readout before any hover', { badDate, emptyReadout }, /^Not a date: the lookup reads a year, a quarter, a month or a day, as 2008/.test(badDate) && /^The readout gives the exact value under the pointer/.test(emptyReadout));
    await s.ctx.close();

    // ---- the Price board and the CSV
    s = await scene(browser, 1440, 900, '#p=copper-m', { wait: 5000 });
    p = s.p;
    await waitOpen(p);
    await p.click('button:has-text("Price board")');
    await p.waitForSelector('.pb');
    await p.waitForTimeout(1500);
    const board = await p.evaluate(() => ({
      head: document.querySelector('.pb-head')?.innerText.replace(/\s+/g, ' '),
      families: [...document.querySelectorAll('.pb-groups button')].map((b) => b.textContent.trim()),
      sortBy: document.querySelector('.pb-sort span')?.textContent,
      cols: [...document.querySelectorAll('.pb-table thead th')].map((e) => e.textContent.replace(/[↑↓]/g, '').trim()),
      rows: document.querySelectorAll('.pb-table tbody tr:not(.pb-grp)').length,
      first: document.querySelector('.pb-table tbody tr:not(.pb-grp)')?.innerText.replace(/\s+/g, ' ').slice(0, 120),
      foot: (/[^.]*not listed here[^.]*\./.exec(document.querySelector('.pb').innerText.replace(/\s+/g, ' ')) || [null])[0],
      close: document.querySelector('.pb .pd-close')?.getAttribute('aria-label'),
      back: document.querySelector('.pb-back')?.textContent.trim(),
    }));
    await p.click('.pb-groups button:has-text("Energy")');
    await p.waitForTimeout(600);
    const energyRows = await p.evaluate(() => document.querySelectorAll('.pb-table tbody tr:not(.pb-grp)').length);
    await p.selectOption('.pb-sort select', '1 month');
    await p.waitForTimeout(600).catch(() => null);
    const sorted = await p.evaluate(() => document.querySelector('.pb-table thead th[aria-sort=descending]')?.innerText.replace(/[↑↓]/g, '').trim() ?? null);
    await p.click('.pb-name >> nth=1');
    await p.waitForTimeout(1500);
    const afterRow = await p.evaluate(() => ({ board: !!document.querySelector('.pb'), chips: document.querySelectorAll('.pd-chip').length, hash: decodeURIComponent(location.hash) }));
    await p.click('button:has-text("Price board")');
    await p.waitForSelector('.pb');
    await p.click('.pb-back');
    await p.waitForTimeout(500);
    const backed = await p.evaluate(() => !document.querySelector('.pb'));
    await p.click('button:has-text("Price board")');
    await p.waitForSelector('.pb');
    await p.click('.pb .pd-close');
    await p.waitForTimeout(500);
    const closed = await p.evaluate(() => !document.querySelector('.pb') && !!document.querySelector('.pd.open'));
    say(
      'prices:board',
      'opened the Price board; read its head, families, columns, first row and footer; chose the Energy family, sorted by 1 month, opened a series by its name, used Back to chart and the close button',
      { board, energyRows, sortedBy: sorted, afterRow, backed, closed },
      board.families.length >= 4 && board.families[0] === 'All' && board.sortBy === 'Sort by' && board.cols.join() === 'Series,Last,1 week,1 month,3 months,Year to date,1 year,52 weeks' && board.rows > 20 && !!board.foot && board.close === 'Close the price board' && board.back === 'Back to chart' && energyRows < board.rows && afterRow.chips === 1 && !afterRow.board && backed && closed,
    );
    await p.click('.pd-close:not(.pd-size)');
    // the CSV: offered, offered in part, and greyed with its line in the notes
    const csv = async (hash) => {
      await go(s, hash, 5000);
      await waitOpen(p);
      await notes(p);
      return p.evaluate(() => { const b = [...document.querySelectorAll('.pd-tools button')].find((x) => /^CSV/.test(x.textContent.trim())); return { button: b?.textContent.trim() ?? null, greyed: !!b?.disabled, line: document.querySelector('.pd-notes .no-download')?.textContent.trim() ?? null }; });
    };
    const csvAll = await csv('#p=copper-m');
    const csvPart = await csv('#p=wti-d,copper-m');
    const csvNone = await csv('#p=wti-d');
    await go(s, '#p=copper-m', 5000);
    await waitOpen(p);
    const dl = p.waitForEvent('download', { timeout: 15000 }).catch(() => null);
    await p.click('.pd-tools button:has-text("CSV")');
    const file = await dl;
    say(
      'prices:csv',
      'read the CSV button with copper, with the EIA daily price and copper together, and with the EIA price alone; pressed it on copper',
      { copper: csvAll, together: csvPart, alone: csvNone, download: file ? file.suggestedFilename() : null },
      csvAll.button === 'CSV' && !csvAll.greyed && !csvAll.line && /^CSV · 1 of 2$/.test(csvPart.button ?? '') && csvNone.greyed && /^No download/.test(csvNone.line ?? '') && !!file,
    );

    // ---- what each price measures, where a price is quoted, a late series
    await go(s, '#p=wti-d', 5000);
    await waitOpen(p);
    const basis = await txt(p, '.pd-basis');
    await p.click('.pd-bs-at .port-link');
    await p.waitForTimeout(2500);
    const quoted = await p.evaluate(() => ({ hash: decodeURIComponent(location.hash), page: !!document.querySelector('aside.detail-panel.open'), title: document.querySelector('aside.detail-panel .detail-title')?.textContent ?? null }));
    const src = await notes(p);
    say(
      'prices:basis',
      'opened the EIA daily price of WTI, read the block, pressed the place named after Quoted at, read the notes on the chart',
      { block: basis?.slice(0, 200), quoted, sourceLine: src?.slice(0, 120) },
      /WHAT THE PRICE MEASURES/i.test(basis) && /Quoted at Cushing/.test(basis) && /sel=infra:/.test(quoted.hash) && quoted.page && /daily/.test(src) && /USD\/bbl/.test(src),
    );
    await s.ctx.close();
    // A monthly series is late once the 15th of the second month after its last month has passed (web/src/lib/prices.ts, isLate): the clock is
    // set to the 17th of that month, then to its 2nd, counted from the last month that the index gives for the series.
    const uraniumEnd = metaOf('imf-uranium-m').end;
    const dueMonth = new Date(Date.UTC(Number(uraniumEnd.slice(0, 4)), Number(uraniumEnd.slice(5, 7)) - 1 + 2, 1));
    const clockAt = (day) => `${dueMonth.getUTCFullYear()}-${String(dueMonth.getUTCMonth() + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}T12:00:00Z`;
    const late = await scene(browser, 1440, 900, '#p=imf-uranium-m', { wait: 5000, date: clockAt(17) });
    await waitOpen(late.p);
    const lateLine = await txt(late.p, '.pd-source');
    await late.p.click('button:has-text("Price board")');
    await late.p.waitForSelector('.pb');
    await late.p.waitForTimeout(1200);
    const lateRows = await late.p.evaluate(() => [...document.querySelectorAll('.pb-late')].map((r) => r.innerText.replace(/\s+/g, ' ').slice(0, 80)));
    await go(late, '#c=uranium&sel=commodity:uranium', 6000);
    await late.p.waitForTimeout(2500);
    const figure = await late.p.evaluate(() => [...document.querySelectorAll('.detail-panel *')].filter((e) => e.children.length === 0 && /\blate\b/.test(e.textContent) && /IMF/.test(e.parentElement?.textContent ?? '')).map((e) => e.parentElement.textContent.replace(/\s+/g, ' ').slice(0, 120)).slice(0, 2));
    const early = await scene(browser, 1440, 900, '#p=imf-uranium-m', { wait: 5000, date: clockAt(2) });
    await waitOpen(early.p);
    const notLate = await txt(early.p, '.pd-source');
    say(
      'prices:late',
      `with the clock at ${clockAt(17).slice(0, 10)} opened the IMF uranium price (its last month is ${uraniumEnd}), its row on the Price board and the key figure of the uranium page; with the clock at ${clockAt(2).slice(0, 10)} opened the series again`,
      { line: lateLine?.slice(0, 160), boardRows: lateRows.slice(0, 3), keyFigure: figure, lateOnTheSecond: /late/.test(notLate) },
      // the IMF series are read by no job: their late words say the day they were fetched, not that nothing new was published
      /late: not fetched again since \d{1,2} \w{3} \d{4}; no scheduled job reads it/.test(lateLine) && lateRows.some((r) => /Uranium|late/i.test(r)) && figure.length > 0 && !/late/.test(notLate),
    );
    await late.ctx.close();
    await early.ctx.close();

    // ---- the units of a price, as the Guide tab prints them
    const g = await scene(browser, 1440, 900, '', { wait: 2000 });
    await g.p.click('button[aria-label=About]');
    await g.p.waitForSelector('dialog.about[open]');
    await g.p.click('#about-tab-guide');
    await g.p.waitForTimeout(1200);
    const tab = await g.p.evaluate(() => {
      const h = [...document.querySelectorAll('dialog.about .guide-sub')].find((e) => e.textContent === 'Prices per');
      const dl = h?.nextElementSibling;
      return { heading: !!h, items: dl ? [...dl.querySelectorAll('div')].map((d) => d.innerText.replace(/\s+/g, ' ')) : [], entry: [...document.querySelectorAll('dialog.about .guide-dl dt')].map((e) => e.textContent).filter((x) => /price unit|Price board|Options|Currency|Late/.test(x)) };
    });
    say('units-prices', 'opened the Guide tab of the About window and read the table of the quantities of a price unit', tab, tab.heading && tab.items.some((x) => /bbl\s*barrel/.test(x)) && tab.items.some((x) => /lb\s*pound/.test(x)) && tab.entry.length >= 4);
    for (const id of ['prices:stats', 'prices:switches', 'prices:units', 'prices:currency', 'prices:board', 'prices:csv', 'prices:basis', 'prices:late']) named.add(id);
    await g.ctx.close();

    // ---- the address: a state written, reloaded, and read again
    const a = await scene(browser, 1440, 900, '#p=copper-m,brent-m&pu=copper-m.lb&pc=EUR&pf=la', { wait: 5000 });
    await waitOpen(a.p);
    await options(a.p);
    const restored = await a.p.evaluate(() => ({ chips: [...document.querySelectorAll('.pd-chip-unit')].map((e) => e.textContent), sw: Object.fromEntries([...document.querySelectorAll('.pd-toggle')].map((e) => [e.textContent.trim(), e.getAttribute('aria-checked')])), hash: decodeURIComponent(location.hash) }));
    say(
      'page:link',
      'opened an address with two series, a unit, a currency and two switches; read what the explorer restored and the address it wrote back',
      restored,
      restored.chips[0] === 'EUR/lb' && restored.sw['Log scale'] === 'true' && restored.sw['12-month average'] === 'true' && restored.sw['Index to 100'] === 'false' && /pu=copper-m\.lb/.test(restored.hash) && /pc=EUR/.test(restored.hash) && /pf=la/.test(restored.hash) && /pr=/.test(restored.hash),
    );
    await a.ctx.close();

    // ---- the status line and the price explorer
    s = await scene(browser, 1440, 900, '#c=copper&m=production', { wait: 5000 });
    p = s.p;
    await listen(p);
    const acts = [];
    const act = async (label, fn) => {
      await fn();
      await p.waitForTimeout(2200);
      acts.push([label, await spoken(p)]);
    };
    await act('opened with a click', async () => { await p.click('button[aria-label=Prices]'); await p.waitForSelector('.pd.open'); });
    await act('a series added', async () => { await p.click('.pd-add[aria-haspopup]'); await p.waitForTimeout(500); await p.fill('.pd-pop input', 'brent'); await p.waitForTimeout(400); await p.click('.pd-pop [role=option] >> nth=0'); });
    await act('a unit chosen', async () => { await options(p); await p.waitForTimeout(1100); await p.click('.pdu-opt:has-text("USD/lb")'); });
    await act('a currency chosen', async () => { await p.click('.pdu-cur .pdu-opt:has-text("EUR")'); });
    await act('the window closed', async () => { await p.keyboard.press('Escape'); });
    await act('the log scale', async () => { await options(p); await p.click('.pd-toggle:has-text("Log scale")'); });
    await act('Real prices', async () => { await options(p); await p.click('.pd-toggle:has-text("Real prices")'); });
    await act('the board opened', async () => { await p.click('button:has-text("Price board")'); await p.waitForSelector('.pb'); });
    await act('the board closed with Escape', async () => { await p.keyboard.press('Escape'); });
    await act('the explorer closed with Escape', async () => { await p.keyboard.press('Escape'); });
    await act('the explorer opened with Enter', async () => { await p.focus('button[aria-label=Prices]'); await p.keyboard.press('Enter'); await p.waitForSelector('.pd.open'); });
    const live = await p.evaluate(() => [...document.querySelectorAll('.pd [aria-live], .pd [role=status], .pd [role=alert]')].map((e) => (e.getAttribute('aria-live') ? 'aria-live=' + e.getAttribute('aria-live') : 'role=' + e.getAttribute('role')) + ' .' + (e.className || '(none)')));
    say(
      'key:status',
      'made the choices of the price explorer one after the other, with the mouse and with Enter and Escape, and read every sentence the status line spoke',
      { spoken: acts.filter(([, t]) => t.length), choices: acts.map(([l]) => l), regionsOfTheExplorer: live },
      acts.every(([, t]) => t.length === 0),
    );
    await s.ctx.close();

    // ---- the chart's name in five states, and a series file that fails
    s = await scene(browser, 1440, 900, '#p=copper-m', { wait: 5000 });
    p = s.p;
    await waitOpen(p);
    const names = [['one series', await chartName(p)]];
    await options(p);
    await p.waitForTimeout(1100);
    await p.click('.pdu-opt:has-text("USD/lb")');
    await p.click('.pdu-cur .pdu-opt:has-text("EUR")');
    await p.keyboard.press('Escape');
    await p.waitForTimeout(800);
    names.push(['pounds and euros', await chartName(p)]);
    await options(p);
    await p.click('.pd-toggle:has-text("Log scale")');
    await p.click('.pd-toggle:has-text("12-month average")');
    await p.waitForTimeout(1000);
    names.push(['log and average', await chartName(p)]);
    await p.click('.pd-toggle:has-text("Index to 100")');
    await p.waitForTimeout(1000);
    names.push(['indexed too', await chartName(p)]);
    await go(s, '#p=copper-m&pf=r', 5000);
    await waitOpen(p);
    names.push(['real prices', await chartName(p)]);
    say(
      'prices:drawer',
      'read the name of the price chart in five states: one series, pounds and euros, log scale and average, indexed, real prices',
      Object.fromEntries(names),
      names.every(([, n]) => /^Price chart: Copper/.test(n)) && /Copper, USD\/t\.\s/.test(names[0][1]) && /Copper, EUR\/lb\./.test(names[1][1]) && /Logarithmic scale\./.test(names[2][1]) && /Dashed lines: the 12-month average/.test(names[2][1]) && /Copper, EUR\/lb, indexed\. Lines indexed to 100/.test(names[3][1]) && /Real prices, annual, in constant 2010 US dollars\./.test(names[4][1]) && names.every(([, n]) => / to /.test(n)),
    );
    await s.ctx.close();
    // a series file that fails: the statement of the application, announced from a region that was in the page before, and no file path
    const f = await scene(browser, 1440, 900, '', { wait: 3000 });
    await f.ctx.route('**/data/prices/copper-m.json', (r) => r.fulfill({ status: 404, body: 'no' }));
    await go(f, '#p=copper-m', 4000);
    await f.p.waitForSelector('.pd.open', { timeout: 30000 });
    await f.p.waitForTimeout(2500);
    const fail = await f.p.evaluate(() => {
      const r = document.querySelector('.pd-chart [role=status]');
      return { region: !!r, text: r?.textContent ?? null, path: /prices\/|\.json|HTTP/.test(document.querySelector('.pd').innerText) };
    });
    await go(f, '#p=brent-m', 4000);
    await f.p.waitForSelector('.pd.open', { timeout: 30000 });
    await f.p.waitForTimeout(2500);
    const before = await f.p.evaluate(() => ({ region: !!document.querySelector('.pd-chart [role=status]'), empty: (document.querySelector('.pd-chart [role=status]')?.textContent ?? 'x') === '' }));
    say('prices:drawer', 'blocked the file of the copper series, opened it; opened Brent with the file there', { blocked: fail, regionBeforeAnyFailure: before }, fail.region && fail.text === 'The price series could not be loaded.' && !fail.path && before.region && before.empty);
    await f.ctx.close();

  },
]);

// ---------------------------------------------------------------------------------------------------------------------------------------------
// The focus after a price series chosen in the Search (two sizes), and what the status line says of it
GROUPS.push([
  'pricefocus',
  async (browser) => {
    const spoken = (p) =>
      p.evaluate(() => {
        const r = window.__said ? window.__said.slice() : [];
        if (window.__said) window.__said.length = 0;
        return r;
      });
    const listen = (p) =>
      p.evaluate(() => {
        window.__said = [];
        const n = document.querySelector('[role=status][aria-live=polite][aria-atomic=true].sr-only');
        new MutationObserver(() => window.__said.push(n.textContent)).observe(n, { childList: true, characterData: true, subtree: true });
      });
    // ---- the focus after a price series chosen with Enter in the Search, at two sizes
    for (const [w, h] of [
      [1440, 900],
      [390, 844],
    ]) {
      const phone = w < 500;
      const size = `${w}x${h}`;
      const open = async (pg) => {
        if (phone) {
          await pg.click('button[aria-label=Search]');
          await pg.waitForTimeout(600);
        } else await pg.click('.search input');
        await pg.keyboard.type('copper price');
        await pg.waitForSelector('.sr-opt[data-k=price]', { timeout: 30000 });
        await pg.waitForTimeout(300);
      };
      const focusNow = (pg) => pg.evaluate(() => (document.activeElement === document.body ? 'body' : (document.activeElement.className || document.activeElement.tagName).split(' ')[0] + '[' + (document.activeElement.getAttribute('aria-label') || '') + ']'));
      const results = {};
      const trial = async (name, hash, setup, how) => {
        const t = await scene(browser, w, h, hash, { wait: 4000 });
        if (setup) await setup(t.p);
        await open(t.p);
        await listen(t.p);
        await how(t.p);
        await t.p.waitForTimeout(2500);
        results[name] = { focus: await focusNow(t.p), explorer: await t.p.evaluate(() => !!document.querySelector('.pd.open')), hash: (await hashOf(t.p)).slice(0, 40), statusSpoke: await spoken(t.p) };
        await t.ctx.close();
      };
      await trial('Enter, no Tab', '#c=copper&m=production', null, async (pg) => pg.keyboard.press('Enter'));
      await trial('Enter then one Tab', '#c=copper&m=production', null, async (pg) => { await pg.keyboard.press('Enter'); await pg.keyboard.press('Tab'); });
      await trial('Enter with the explorer open on Brent', '#p=brent-m', async (pg) => { await pg.waitForSelector('.pd.open'); await pg.waitForTimeout(2000); }, async (pg) => pg.keyboard.press('Enter'));
      await trial('a click on the result', '#c=copper&m=production', null, async (pg) => pg.click('.sr-opt[data-k=price] >> nth=0'));
      say(
        'key:page-focus',
        `${size}: chose the price series of the Search with Enter (no Tab, one Tab, the explorer already open on another series) and with a click`,
        results,
        results['Enter, no Tab'].focus.includes('Price explorer') && !results['Enter then one Tab'].focus.includes('Price explorer') && results['Enter then one Tab'].focus !== 'body' && results['Enter with the explorer open on Brent'].focus.includes('Price explorer') && /p=copper-m/.test(results['Enter with the explorer open on Brent'].hash) && results['a click on the result'].focus === 'body' && Object.values(results).every((r) => r.explorer && r.statusSpoke.length === 0),
      );
    }
  },
]);
// @@MORE

(async () => {
  let browser;
  try {
    browser = await launch();
    const probe = await browser.newPage();
    await probe.goto(BASE, { waitUntil: 'load', timeout: 20000 });
    await probe.close();
  } catch (e) {
    console.error('Cannot reach ' + BASE + ' or start the browser: ' + String(e).split('\n')[0]);
    process.exit(2);
  }
  const groups = GROUPS;
  for (const [name, fn] of groups) {
    if (!want(name)) continue;
    head(name);
    try {
      await fn(browser);
    } catch (e) {
      flagged++;
      console.log(`!! group ${name} | stopped | ${String(e).split('\n')[0]} (${(String(e.stack).match(/guide-run\.cjs:\d+/) || ['?'])[0]})`);
    }
  }

  // every id of the Guide has a line
  head('coverage of the Guide');
  const s = await scene(browser, 1440, 900, '', { wait: 1500 });
  const ids = await guideIds(s.p);
  await s.ctx.close();
  let missing = [];
  if (ids) {
    missing = ids.filter((id) => !named.has(id));
    console.log(`${ids.length} entries in the Guide, ${ids.length - missing.length} named by a line above` + (missing.length ? `; no line for: ${missing.join(', ')}` : ''));
  } else console.log('The Guide module could not be read from the server (a dev server serves /src/lib/guide.ts); the coverage was not checked.');
  if (ONLY) console.log(`(ONLY=${ONLY}: the coverage line counts only the groups that ran)`);
  console.log(`requests refused because they were outside ${ORIGIN}: hosts ${[...aborted].sort().join(', ') || 'none'}`);
  console.log(`page errors: ${errors.length}` + (errors.length ? ' ' + JSON.stringify(errors.slice(0, 5)) : ''));
  console.log(`lines: ${lines.length}, marked "!!": ${flagged}`);
  await browser.close();
  process.exitCode = flagged || errors.length || (!ONLY && missing.length) ? 1 : 0;
})();
