#!/usr/bin/env node
/**
 * The browser check of "every figure with its source and its year": the pages a visitor sees, rendered, one by one.
 *
 * The static scan of the views (source-lines.test.mjs) and the validators of the data stop a figure with no year at the
 * source. Nothing in CI renders a page, so a `y=` that is computed and comes out undefined at run time, or a line a helper
 * builds, passes them. This script is the proof that the rule reached the pages. It is run by hand before a release, like
 * the checks of the earlier releases; it is not part of `npm test` (its name does not end in `.test.mjs`) and not of any
 * workflow, because the repository has no browser dependency and none is added.
 *
 *   node web/scripts/check-provenance.mjs                      full run against BASE (default http://localhost:4173/)
 *   BASE=http://localhost:5320/ PAGES=quick node web/scripts/check-provenance.mjs
 *
 * Environment: BASE (site address, with the slash), PAGES (`quick` runs a tenth of the pages of each kind), WIDTHS
 * (`1440x900,390x844`), DATA (the data folder the page list is read from: the one the site at BASE serves; default `data/`
 * of this repository), ONLY (page kinds, comma separated), OUT (a JSON file with every finding), TEXT_OUT (a JSONL file
 * with the text of every page, for a comparison with a saved crawl), SHOTS (a folder: the first page of each kind is
 * photographed), NODE_PATH (where Playwright is, as for the other release scripts).
 *
 * Pages, all read from the data files (no id is typed here): the first main lane of every customs group, a
 * lane that is an estimate and one of the history, every vessel class, every chokepoint, every third route that
 * has a Baltic definition (in file order), 20 generated routes (evenly spaced in file order), the routes with
 * neither a share nor a history nor a definition and the first stand-in route, the richest commodity page of each family (a metal, an energy
 * commodity, a crop), the commodity page that carries the lane table, the commodity pages added until each source of a reserves or capacity table is on
 * one, one country, the country with the most lines under "Capacity, share of world", one event, the first asset of each infrastructure layer and the
 * Route finder on two pairs. At 1440x900 and 390x844 each.
 *
 * What is checked on each page (the detail panel, and the finder's card for the finder):
 *   scroll       no horizontal scroll (scrollWidth <= clientWidth of the detail panel, and of the document)
 *   kpi-src      every `.kpi` has a `.kpi-src` line
 *   kpi-year     the text of that line holds a year, a date, a quarter, a half, a fiscal year or `year not stated` (see YEAR)
 *   kpi-data     the tile carries `data-src` and `data-y` (what "Copy citation" reads)
 *   line-year    every `.src-line` holds a year, a date, a quarter, a half, a fiscal year or `year not stated`
 *   not-stated   the words `year not stated` are printed nowhere: the published data never produce them
 *   bad-text     no `undefined`, `NaN`, `[object` or `Infinity` in the text
 *   expect       the lines a kind of page must have (the lane table's note)
 *   figure-gap   in the products table (.prp-table), the texts of two neighbouring cells of a row are 4 px apart or more, and no text is wider than
 *                its cell
 *   console      no console error and no page error
 *   storage      nothing in localStorage, sessionStorage or IndexedDB
 *   hash         every part of the address the check set is still there; the page's own scripts added none
 *   load         the page settled and has text
 * A tile or a line may be excused only by an entry of web/scripts/provenance-allow.json with `"kind": "page"`, the page kinds
 * it holds on, the exact label (a tile) or the text (a line: all of it, its start or a part, as rendered), the checks it excuses and its reason. An entry that
 * excuses nothing in a full run is stale and fails the run, so the list cannot grow silently.
 *
 * Exit code 0: nothing failed. 1: a rule failed or an entry is stale. 2: Playwright or the site could not be reached.
 */
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));

/**
 * What a figure counts as measured in, when a number that looks like a year is followed by it: `1850 nm`, `2026 TEU`, `2000 kn` are quantities,
 * not years. The units the pages print after a number.
 */
const AFTER_A_NUMBER = '(?:nm|nautical miles?|t|kt|Mt|Mtpa|TEU|dwt|kdwt|cbm|kn|d|days?|km|m|b\\/d|kb\\/d|mb\\/d|USD|tonnes?|ships?|vessels?)';
/**
 * A year, or a date that holds one (`3 March 2026`, `to Nov 2026`, `read November 2026`, `2005–2024`, `2024/25`), a quarter (`2Q26`), a half (`1H25`)
 * or a fiscal year (`FY2025`), or the label of a figure whose year is not known. A year is four digits from 1800 to 2099 that are not part of a
 * longer number (`1,850`, `3.2026`, `$2026`) and are not followed by a unit (`1850 nm`, `2026 TEU`). The word `read` alone is not a date: a
 * line that says it was read says when.
 */
export const YEAR = new RegExp(
  String.raw`(?<![\d,.$])\b(?:1[89]|20)\d{2}\b(?![.,]?\d)(?!\s?${AFTER_A_NUMBER}\b)|\b[1-4]Q\d{2}\b|\b[12]H\d{2}\b|\bFY\d{2,4}\b|year not stated`,
  'i'
);
const NOT_STATED = /year not stated/i;
const BAD = /\bundefined\b|\bNaN\b|\[object |\bInfinity\b/;

const readJson = (dataDir, rel) => JSON.parse(fs.readFileSync(path.join(dataDir, rel), 'utf8'));

/** How much of each large kind a full run takes (a full run of 201 pages at two widths took 701 s, about twelve minutes, on four cores):
 * every customs group, every third route with a Baltic definition, twenty generated routes. Vessel classes, chokepoints and the other
 * kinds are taken whole. Raise a number only with the time in view. */
export const LANE_EVERY = 1;
export const BALTIC_EVERY = 3;
export const GENERATED = 20;

/** `n` items of a list, evenly spaced and in order (all of them when the list is shorter). */
function spaced(list, n) {
  if (list.length <= n) return list.slice();
  return Array.from({ length: n }, (_, k) => list[Math.floor((k * list.length) / n)]);
}

/** The pages of a run, read from the data folder. `quick` keeps a tenth of each kind (at least one, evenly spaced). */
export function buildPages(dataDir, quick = false) {
  const pages = [];
  const add = (kind, id, h, extra = {}) => pages.push({ kind, id, h, ...extra });

  // lanes: the first main lane of every customs group, and the groups in the order of their file names
  const groups = fs
    .readdirSync(path.join(dataDir, 'freight/lanes'))
    .filter((f) => f.endsWith('.json'))
    .sort()
    .map((f) => readJson(dataDir, `freight/lanes/${f}`));
  const laneHash = (g, l) => `#c=${l.p || g.k}&sel=lane:${l.id}`;
  groups.forEach((g, i) => {
    const l = g.lanes.find((x) => x.set === 'main') ?? g.lanes[0];
    if (l && i % LANE_EVERY === 0) add('lane', l.id, laneHash(g, l));
  });
  const pick = (test) => {
    for (const g of groups) {
      const l = g.lanes.find(test);
      if (l) return [g, l];
    }
    return null;
  };
  const est = pick((l) => l.flow?.s === 'atlas');
  if (est) add('lane-estimate', est[1].id, laneHash(...est));
  const hist = pick((l) => l.set && l.set !== 'main');
  if (hist) add('lane-history', hist[1].id, laneHash(...hist));

  for (const v of readJson(dataDir, 'freight/vessel-classes.json')) add('vessel', v.id, `#f=freight&sel=vessel:${v.id}`);
  for (const c of readJson(dataDir, 'freight/chokepoints.json')) add('chokepoint', c.id, `#sel=chokepoint:${c.id}`);

  const routes = readJson(dataDir, 'freight/routes.json');
  const rh = (r) => `#f=freight&sel=route:${r.id}`;
  routes.filter((r) => r.definition).filter((_, i) => i % BALTIC_EVERY === 0).forEach((r) => add('route', r.id, rh(r)));
  spaced(routes.filter((r) => r.generated), GENERATED).forEach((r) => add('route-generated', r.id, rh(r)));
  routes.filter((r) => !r.definition && !r.generated && !r.shareCommodity && !r.history).forEach((r) => add('route-other', r.id, rh(r)));
  const stand = routes.find((r) => r.standIn);
  if (stand) add('route-standin', stand.id, rh(stand));

  // the commodity page with the biggest lane table, another commodity page, a country, an event
  const biggest = groups.reduce((a, g) => (g.lanes.length > a.lanes.length ? g : a), groups[0]);
  const commodityId = biggest.lanes[0].p || biggest.k;
  add('lane-table', commodityId, `#c=${commodityId}&sel=commodity:${commodityId}`, { expectNote: true });
  // one commodity page of each family (a metal, an energy commodity, a crop: the families of the index, in file order): the page with the most blocks,
  // the longest `has`, the first in file order on a tie, apart from the commodity of the lane table. The blocks differ by family (the metals' value and
  // unit value, the concentration tables), so a line that one family prints is seen on its own page
  const index = readJson(dataDir, 'commodities/index.json');
  for (const family of [...new Set(index.map((c) => c.family))]) {
    const rich = index.filter((c) => c.family === family && c.id !== commodityId).reduce((a, c) => ((c.has?.length ?? 0) > (a?.has?.length ?? -1) ? c : a), null);
    if (rich) add('commodity', rich.id, `#c=${rich.id}&sel=commodity:${rich.id}`, { family });
  }
  // the commodity pages that have a products file (the table "Products by country" is on them): read from the folder, no page named here
  const productsDir = path.join(dataDir, 'commodities/products');
  if (fs.existsSync(productsDir))
    for (const f of fs.readdirSync(productsDir).filter((x) => x.endsWith('.json')).sort()) add('commodity-products', f.slice(0, -5), `#c=${f.slice(0, -5)}&sel=commodity:${f.slice(0, -5)}`);
  // the two coal pages that read the coal blocks file (data/commodities/coal/blocks.json): the file's folded blocks are on them
  if (fs.existsSync(path.join(dataDir, 'commodities/coal/blocks.json'))) for (const id of ['thermal-coal', 'met-coal']) add('commodity-coal', id, `#c=${id}&sel=commodity:${id}`);
  // every source of a reserves or capacity table is seen on a commodity page: a pair (family of the table, source) that no commodity page above carries
  // brings in the first commodity of the index whose file has it
  const pairsOf = (id) => {
    const doc = readJson(dataDir, `commodities/${id}.json`);
    const tables = [...Object.entries(doc), ...(doc.extra ?? []).map((x) => [x.key, x.table])];
    return tables.flatMap(([key, t]) => {
      const family = /^(?:.*-)?(reserves|capacity)$/.exec(key)?.[1];
      return family && t?.s ? [`${family} ${t.s}`] : [];
    });
  };
  const seen = new Set(pages.filter((p) => p.h.includes('sel=commodity:')).flatMap((p) => pairsOf(p.id)));
  for (const { id } of index) {
    const pairs = pairsOf(id);
    if (pairs.every((x) => seen.has(x))) continue;
    add('commodity-tables', id, `#c=${id}&sel=commodity:${id}`);
    pairs.forEach((x) => seen.add(x));
  }
  const countries = readJson(dataDir, 'countries/index.json');
  const country = countries[0];
  if (country) add('country', country.c, `#sel=country:${country.c}`);
  // the country with the most lines under "Capacity, share of world", the first in index order on a tie
  let most = null;
  let lines = 0;
  for (const c of countries) {
    const n = readJson(dataDir, `countries/profiles/${c.c}.json`).capacity?.length ?? 0;
    if (n > lines) [most, lines] = [c.c, n];
  }
  if (most) add('country-capacity', most, `#sel=country:${most}`);
  const event = readJson(dataDir, 'freight/events.json')[0];
  if (event) add('event', event.id, `#sel=event:${event.id}`);

  // one asset of each infrastructure layer (the layers are the files of the folder)
  for (const f of fs.readdirSync(path.join(dataDir, 'infrastructure')).filter((x) => x.endsWith('.geojson')).sort()) {
    const p = readJson(dataDir, `infrastructure/${f}`).features?.[0]?.properties;
    if (p?.id) add('infra', p.id, `#sel=infra:${p.id}:${p.type}`, { layer: f.replace('.geojson', '') });
  }

  // the Route finder on two pairs of two commodities whose group has the commodity's name (no second group to choose)
  const sized = groups.filter((g) => g.lanes.length && (g.lanes[0].p || g.k) === g.k).sort((a, b) => b.lanes.length - a.lanes.length);
  for (const g of sized.slice(0, 2)) {
    const l = g.lanes.find((x) => x.set === 'main') ?? g.lanes[0];
    add('finder', `${g.k}:${l.o}-${l.d}`, `#rf=${g.k}:o:${l.o}-${l.d}`, { root: '.rf' });
  }

  if (!quick) return pages;
  const out = [];
  for (const kind of new Set(pages.map((p) => p.kind))) out.push(...spaced(pages.filter((p) => p.kind === kind), Math.max(1, Math.ceil(pages.filter((p) => p.kind === kind).length / 10))));
  return pages.filter((p) => out.includes(p));
}

const norm = (t) => (t ?? '').replace(/↗/g, '').replace(/\s+/g, ' ').trim();

/** Does an entry of the allow file excuse this element of this page for this rule? */
export function excuses(entry, page, el, rule) {
  if (entry.kind !== 'page' || entry.element !== el.element) return false;
  if (!entry.pages.includes(page.kind)) return false;
  if (!(entry.skip ?? []).includes(rule)) return false;
  if (el.element === 'kpi') return entry.label != null && norm(entry.label).toLowerCase() === norm(el.label).toLowerCase();
  const t = norm(el.text);
  if (entry.text != null) return norm(entry.text) === t;
  if (entry.textStart != null) return t.startsWith(norm(entry.textStart));
  return entry.textHas != null && t.includes(norm(entry.textHas));
}

/** The shape every `page` entry of the allow file must have. */
export function entryProblems(e) {
  const out = [];
  if (!['kpi', 'line'].includes(e.element)) out.push('element must be kpi or line');
  if (!Array.isArray(e.pages) || !e.pages.length) out.push('pages must name the page kinds');
  if (!Array.isArray(e.skip) || !e.skip.length) out.push('skip must name the checks it excuses');
  if (e.element === 'kpi' && typeof e.label !== 'string') out.push('a tile is named by its rendered label');
  if (e.element === 'line' && ['text', 'textStart', 'textHas'].filter((k) => typeof e[k] === 'string' && e[k].length >= 8).length !== 1) out.push('a line is named by one of text (exact), textStart or textHas, of at least 8 characters');
  if (typeof e.reason !== 'string' || e.reason.trim().length < 20) out.push('a reason of a sentence is required');
  return out;
}

/**
 * Judge what the page showed. `dom` is what the browser reported (see `read()` below). Returns the failures, each
 * `{ rule, detail }`, and the entries that excused something (`used`: a Set of entries).
 */
export function judge(page, dom, allow, used = new Set()) {
  const fails = [];
  const fail = (rule, detail, el) => {
    const hit = el && allow.find((e) => excuses(e, page, el, rule));
    if (hit) used.add(hit);
    else fails.push({ rule, detail });
  };
  if (dom.loadFailed) fails.push({ rule: 'load', detail: dom.loadFailed });
  for (const s of dom.scroll) if (s.sw > s.cw) fails.push({ rule: 'scroll', detail: `${s.what}: scrollWidth ${s.sw} > clientWidth ${s.cw}` });
  for (const k of dom.kpis) {
    const el = { element: 'kpi', label: k.label };
    const who = `tile "${norm(k.label)}" (${norm(k.value).slice(0, 40)})`;
    if (k.src == null) fail('kpi-src', `${who} has no .kpi-src line`, el);
    else if (!YEAR.test(k.src)) fail('kpi-year', `${who}: "${norm(k.src).slice(0, 80)}" has no year`, el);
    if (!k.dsrc || !k.dy) fail('kpi-data', `${who} has data-src="${k.dsrc ?? ''}" data-y="${k.dy ?? ''}"`, el);
  }
  for (const l of dom.lines) {
    if (!YEAR.test(l.text)) fail('line-year', `"${norm(l.text).slice(0, 110)}" has no year`, { element: 'line', text: l.text });
  }
  if (dom.notStated.length) for (const t of dom.notStated) fails.push({ rule: 'not-stated', detail: `"${t.slice(0, 100)}"` });
  for (const t of dom.bad) fails.push({ rule: 'bad-text', detail: `"${t}"` });
  for (const g of dom.figureGaps ?? [])
    if (g.gap < 4 || g.wide.length)
      fails.push({ rule: 'figure-gap', detail: `row "${g.row}": ${g.wide.length ? `wider than its cell: ${g.wide.join(', ')}; ` : ''}the smallest gap is ${g.gap} px${g.at ? ` (${g.at})` : ''}` });
  for (const e of dom.errors) fails.push({ rule: 'console', detail: e });
  if (dom.storage) fails.push({ rule: 'storage', detail: dom.storage });
  for (const m of dom.hashLost) fails.push({ rule: 'hash', detail: `"${m}" was set and is no longer in the address (${dom.hash})` });
  for (const m of dom.hashAdded) fails.push({ rule: 'hash', detail: `the page added "${m}" to the address (${dom.hash})` });
  if (page.expectNote && !dom.notes.some((t) => /Distances: .*\b(?:19|20)\d{2}\b/.test(t))) fails.push({ rule: 'expect', detail: 'the lane table has no "Distances: ... <year>" note' });
  return fails;
}

/** The keys the site's own state writes into the address (lib/store.ts `currentHash`). */
export const HASH_KEYS = ['f', 'c', 'm', 'v', 'y', 'sel', 'co', 'rf', 'p', 'pr', 'pd', 'pf', 'pu', 'pc'];

/**
 * The address a page was left at, against the one the check set. The site writes its own state back into the address (it
 * drops a `c=` that a lane page does not need, adds the `m=` or `v=` it was on), so the rule is the one that matters to this
 * item: the page the check opened (`sel`, or `rf` for the finder) is still the one in the address, and nothing was added
 * under a key the site's state does not write (a source or a year in the address would be one). Compared decoded.
 */
export function hashDiff(set, final) {
  const parse = (h) => new URLSearchParams(decodeURIComponent(h.replace(/^#/, '')));
  const a = parse(set);
  const b = parse(final);
  const lost = ['sel', 'rf'].filter((k) => a.has(k) && a.get(k) !== b.get(k)).map((k) => `${k}=${a.get(k)}`);
  const added = [...b.keys()].filter((k) => !HASH_KEYS.includes(k)).map((k) => `${k}=${b.get(k)}`);
  return { lost, added };
}

// ---------------------------------------------------------------------------------------------------------------

/** Runs in the page: what the check needs from the panel, in plain data. */
function read(rootSelectors) {
  const roots = rootSelectors.flatMap((s) => [...document.querySelectorAll(s)]);
  const within = (sel) => roots.flatMap((r) => [...r.querySelectorAll(sel)]);
  const text = (e) => (e?.textContent ?? '').replace(/\s+/g, ' ').trim();
  const kpis = within('.kpi').map((k) => ({
    label: text(k.querySelector('.kpi-label')),
    value: text(k.querySelector('.kpi-value')),
    src: k.querySelector('.kpi-src') ? text(k.querySelector('.kpi-src')) : null,
    dsrc: k.getAttribute('data-src'),
    dy: k.getAttribute('data-y'),
  }));
  const lines = within('.src-line').map((l) => ({ text: text(l) }));
  // the products table: in each row, the smallest gap between the texts of two neighbouring cells that show (a column that a phone hides has no
  // width), and the texts that are wider than their cell
  const figureGaps = within('.prp-table .prp-row').flatMap((row) => {
    const cells = [...row.querySelectorAll('[role=cell], [role=columnheader]')].flatMap((c) => {
      const width = c.getBoundingClientRect().width;
      const range = document.createRange();
      range.selectNodeContents(c);
      const box = range.getBoundingClientRect();
      return width > 0 && box.width > 0 ? [{ t: text(c), left: box.left, right: box.right, wide: box.width > width + 0.5 }] : [];
    });
    if (cells.length < 2) return [];
    let gap = Infinity;
    let at = '';
    for (let i = 1; i < cells.length; i++) {
      const g = cells[i].left - cells[i - 1].right;
      if (g < gap) [gap, at] = [g, `${cells[i - 1].t} | ${cells[i].t}`];
    }
    return [{ row: text(row.firstElementChild), at, gap: Math.round(gap * 100) / 100, wide: cells.filter((c) => c.wide).map((c) => c.t) }];
  });
  const all = roots.map((r) => r.innerText).join('\n');
  return {
    scroll: [
      ...roots.filter((r) => r.classList.contains('detail-panel')).map((r) => ({ what: 'detail-panel', sw: r.scrollWidth, cw: r.clientWidth })),
      { what: 'document', sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth },
    ],
    kpis,
    lines,
    figureGaps,
    notes: within('.lt-note').map(text),
    notStated: all.split('\n').filter((l) => /year not stated/i.test(l)),
    bad: all.split('\n').filter((l) => /\bundefined\b|\bNaN\b|\[object |\bInfinity\b/.test(l)).slice(0, 5),
    text: all,
    hash: location.hash,
    rootCount: roots.length,
  };
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  let chromium;
  try {
    ({ chromium } = createRequire(import.meta.url)('playwright'));
  } catch {
    console.error('Playwright was not found. Run it where it is installed, or set NODE_PATH to its folder.');
    process.exit(2);
  }
  const BASE = process.env.BASE || 'http://localhost:4173/';
  const quick = process.env.PAGES === 'quick';
  const dataDir = process.env.DATA || path.join(here, '../../data');
  const widths = (process.env.WIDTHS || '1440x900,390x844').split(',').map((w) => w.split('x').map(Number));
  const only = process.env.ONLY ? new Set(process.env.ONLY.split(',')) : null;
  const allowAll = JSON.parse(fs.readFileSync(path.join(here, 'provenance-allow.json'), 'utf8'));
  const allow = allowAll.filter((e) => e.kind === 'page');
  const bad = allow.flatMap((e) => entryProblems(e).map((p) => `${e.element} ${e.label ?? e.text ?? e.textStart ?? e.textHas}: ${p}`));
  if (bad.length) {
    console.error('provenance-allow.json has page entries that are not valid:\n  ' + bad.join('\n  '));
    process.exit(1);
  }
  let pages = buildPages(dataDir, quick);
  if (only) pages = pages.filter((p) => only.has(p.kind));
  try {
    const r = await fetch(BASE);
    if (!r.ok) throw new Error(String(r.status));
  } catch (e) {
    console.error(`The site at ${BASE} does not answer (${e.message}). Start it, or set BASE.`);
    process.exit(2);
  }

  const started = Date.now();
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const used = new Set();
  const failures = [];
  const kindsSeen = new Map();
  const textOut = process.env.TEXT_OUT ? fs.createWriteStream(process.env.TEXT_OUT) : null;
  if (process.env.SHOTS) fs.mkdirSync(process.env.SHOTS, { recursive: true });
  const perWidth = [];

  for (const [W, H] of widths) {
    const t0 = Date.now();
    let ctx, page, errs = [], inflight = 0;
    const open = async () => {
      if (ctx) await ctx.close();
      // reduced motion: the map jumps instead of flying, which saves a second of CPU per page and changes no text
      ctx = await browser.newContext({ viewport: { width: W, height: H }, reducedMotion: 'reduce' });
      // the site never asks GitHub for anything the check needs; a request to it is refused and its error is not the page's
      await ctx.route((u) => /(^|\.)github\.com$/.test(u.hostname), (r) => r.abort());
      page = await ctx.newPage();
      page.on('pageerror', (e) => errs.push('pageerror: ' + String(e).slice(0, 200)));
      page.on('console', (m) => {
        if (m.type() === 'error' && !/github\.com/.test(m.location().url + m.text())) errs.push(`console: ${m.text().slice(0, 160)} (${m.location().url.slice(0, 100)})`);
      });
      inflight = 0;
      page.on('request', () => { inflight++; });
      page.on('requestfinished', () => { inflight = Math.max(0, inflight - 1); });
      page.on('requestfailed', () => { inflight = Math.max(0, inflight - 1); });
      await page.goto(BASE, { waitUntil: 'networkidle' });
      await page.waitForTimeout(1200);
    };
    const roots = (pg) => ['.detail-panel', ...(pg.root ? [pg.root] : [])];
    const panelText = (pg) => page.evaluate((rs) => rs.map((s) => document.querySelector(s)?.innerText || '').join('\n'), roots(pg));
    const loading = () =>
      page.evaluate(() => {
        const d = document.querySelector('.detail-panel');
        if (!d) return true;
        if (d.querySelector('.skeleton, .waiting')) return true;
        const h = d.querySelector('.detail-title');
        if (h && /^Loading/.test(h.textContent.trim())) return true;
        return [...d.querySelectorAll('p, span, div')].some((e) => e.children.length === 0 && /^Loading[^a-z]*$/.test(e.textContent.trim()));
      });
    const settle = async (pg, max = 20000, need = 2) => {
      const s0 = Date.now();
      let prev = null, same = 0;
      while (Date.now() - s0 < max) {
        await page.waitForTimeout(150);
        const t = await panelText(pg);
        if (t === prev && t.length > 0 && !(await loading()) && inflight === 0) { if (++same >= need) return t; } else same = 0;
        prev = t;
      }
      return prev || '';
    };
    const openFolds = async (pg) => {
      for (let k = 0; k < 3; k++) {
        const n = await page.evaluate(() => {
          const bs = [...document.querySelectorAll('.detail-panel .fold-title[aria-expanded="false"], .detail-panel .sec-fold-btn[aria-expanded="false"]')];
          bs.forEach((x) => x.click());
          return bs.length;
        });
        if (!n) break;
        await settle(pg, 20000, 1);
      }
    };

    let n = 0;
    for (const pg of pages) {
      if (n % 100 === 0) await open();
      n++;
      errs = [];
      await page.evaluate((h) => { location.hash = h; }, pg.h);
      let text = await settle(pg);
      await openFolds(pg);
      if ((await panelText(pg)).length < 120 || (await loading())) {
        await page.goto(BASE + pg.h, { waitUntil: 'networkidle' }).catch(() => {});
        await page.waitForTimeout(1200);
        await settle(pg, 40000);
        await openFolds(pg);
      }
      const dom = await page.evaluate(read, roots(pg));
      dom.errors = errs.slice(0, 5);
      dom.loadFailed = dom.text.length < 120 || dom.rootCount < roots(pg).length ? `the panel held ${dom.text.length} characters and ${dom.rootCount} of ${roots(pg).length} roots` : null;
      dom.storage = await page.evaluate(async () => {
        const out = [];
        try { if (localStorage.length) out.push(`localStorage holds ${localStorage.length}`); } catch { /* blocked storage is empty storage */ }
        try { if (sessionStorage.length) out.push(`sessionStorage holds ${sessionStorage.length}`); } catch { /* same */ }
        try { const dbs = (await indexedDB.databases?.()) ?? []; if (dbs.length) out.push(`IndexedDB holds ${dbs.map((d) => d.name).join(', ')}`); } catch { /* same */ }
        return out.join('; ') || null;
      });
      const hd = hashDiff(pg.h, dom.hash);
      dom.hashLost = hd.lost;
      dom.hashAdded = hd.added;
      const f = judge(pg, dom, allow, used);
      for (const x of f) failures.push({ ...x, kind: pg.kind, id: pg.id, w: W });
      kindsSeen.set(pg.kind, (kindsSeen.get(pg.kind) ?? 0) + 1);
      if (textOut) textOut.write(JSON.stringify({ kind: pg.kind, id: pg.id, w: W, h: pg.h, text: dom.text }) + '\n');
      if (process.env.SHOTS && !fs.existsSync(path.join(process.env.SHOTS, `${pg.kind}-${W}.png`))) {
        await page.screenshot({ path: path.join(process.env.SHOTS, `${pg.kind}-${W}.png`) });
      }
      if (n % 25 === 0) console.log(`  ${W}px: ${n}/${pages.length} pages, ${Math.round((Date.now() - t0) / 1000)} s`);
    }
    await ctx.close();
    perWidth.push([`${W}x${H}`, Math.round((Date.now() - t0) / 1000)]);
  }
  await browser.close();
  if (textOut) textOut.end();

  // report
  const seconds = Math.round((Date.now() - started) / 1000);
  const kindCounts = [...kindsSeen].map(([k, v]) => `${k} ${v / widths.length}`).join(', ');
  console.log(`\n${pages.length} pages at ${widths.length} widths (${pages.length * widths.length} page views) in ${seconds} s (${perWidth.map(([w, s]) => `${w}: ${s} s`).join(', ')}) against ${BASE}`);
  console.log(`Page kinds: ${kindCounts}`);

  const byRule = new Map();
  for (const f of failures) {
    const r = byRule.get(f.rule) ?? { n: 0, kinds: new Map(), first: f };
    r.n++;
    r.kinds.set(f.kind, (r.kinds.get(f.kind) ?? 0) + 1);
    byRule.set(f.rule, r);
  }
  const stale = allow.filter((e) => !used.has(e));
  const staleFails = !quick && !only ? stale : [];
  console.log(`\nExcused by provenance-allow.json: ${used.size} of ${allow.length} entries matched something${quick || only ? ' (a partial run does not judge the others)' : ''}`);
  for (const e of used) console.log(`  ${e.element} ${JSON.stringify(e.label ?? e.text ?? e.textStart ?? e.textHas).slice(0, 90)} on ${e.pages.join(', ')}: ${e.skip.join(', ')}`);
  if (staleFails.length) {
    console.log(`\nStale entries (they excuse nothing on any page of this run): ${staleFails.length}`);
    for (const e of staleFails) console.log(`  ${e.element} ${JSON.stringify(e.label ?? e.text ?? e.textStart ?? e.textHas).slice(0, 90)} on ${e.pages.join(', ')}`);
  }
  if (!failures.length) console.log('\nNo rule failed.');
  else {
    console.log(`\nFailures: ${failures.length} in ${byRule.size} rules`);
    for (const [rule, r] of byRule) {
      console.log(`  ${rule}: ${r.n} (${[...r.kinds].map(([k, v]) => `${k} ${v}`).join(', ')})`);
      console.log(`    first: ${r.first.kind} ${r.first.id} at ${r.first.w}px: ${r.first.detail}`);
    }
    if (process.env.DETAIL) for (const f of failures) console.log(`  ${f.rule} | ${f.kind} ${f.id} ${f.w}px | ${f.detail}`);
  }
  if (process.env.OUT) fs.writeFileSync(process.env.OUT, JSON.stringify({ base: BASE, seconds, pages: pages.length, widths, failures, stale: staleFails.map((e) => e.label ?? e.text ?? e.textStart ?? e.textHas) }, null, 1));
  process.exit(failures.length || staleFails.length ? 1 : 0);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main();
