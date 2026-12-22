/**
 * The rules of the browser check (check-provenance.mjs) on made-up pages: what it fails, what it excuses, how it chooses its pages.
 * No browser runs here (Playwright is not loaded by the script until it runs); the check itself is run by hand before a release.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { BALTIC_EVERY, GENERATED, HASH_KEYS, LANE_EVERY, YEAR, buildPages, entryProblems, excuses, hashDiff, judge } from './check-provenance.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const data = path.join(here, '../../data');

const dom = (over = {}) => ({
  scroll: [{ what: 'detail-panel', sw: 300, cw: 300 }],
  kpis: [],
  lines: [],
  notes: [],
  notStated: [],
  bad: [],
  errors: [],
  storage: null,
  hashLost: [],
  hashAdded: [],
  hash: '#sel=lane:x',
  loadFailed: null,
  ...over,
});
const page = { kind: 'lane', id: 'x', h: '#sel=lane:x' };
const rules = (f) => f.map((x) => x.rule);

test('a year, a date, a quarter, a half, a fiscal year or year not stated passes; a bare source name does not', () => {
  for (const t of ['Atlas estimate · SeaRoute 1.6.0 · 2026', 'at 17 kn · Atlas assumption · 2026', '1H25', '2Q26', 'FY25', 'read November 2026', '17 Jan 2026', 'year not stated']) {
    assert.ok(YEAR.test(t), t);
  }
  for (const t of ['Atlas routing', 'SeaRoute network · Atlas routing', 'Source: Wikipedia ship-size and strait articles', 'USD/t', 'version 1.6.0']) {
    assert.ok(!YEAR.test(t), t);
  }
});

test('the forms the pages print are dated: a year alone, a range, a marketing year, a month and a year, a day, read in a month, a quarter, a half, a fiscal year', () => {
  for (const t of [
    'CEPII · 2024',
    'Source: CEPII BACI bilateral trade database · 2005–2024 · Mt',
    'USDA · 2026/27',
    'FY2025-26',
    '2016 · Wikipedia',
    'CEPII BACI 2024 · USGS 2024, 2025',
    'to Oct 2026 · World Bank',
    'to 24 Nov 2026 · EIA',
    'EIA, World Oil Transit Chokepoints · updated 3 March 2026',
    'published 14 June 2021',
    'Wikipedia · read 2026',
    'Source: Wikipedia, Suezmax (CC BY-SA 4.0) · read November 2026',
    'Port pages read in November 2026',
    '3Q26 · latest',
    '4Q25',
    '2H24',
    'data to 2026-11-15',
    'weeks to 15 Nov 2026',
    '2005 to 2024',
  ]) assert.ok(YEAR.test(t), t);
});

test('a number that looks like a year is not one when it has a unit or is part of a longer number, and the word read is not a date', () => {
  for (const t of [
    '1850 nm main ports',
    'distance 2000 nm',
    '2026 TEU vessel',
    '2000 kn',
    '1850 dwt',
    '1999 ships',
    '2025 t',
    '2024 Mt',
    '1990 km',
    '2020 d',
    '2026 days',
    '2026nm',
    '1,850',
    '12,026 t',
    '3.2026',
    '$2026',
    '12026',
    '20265',
    'read the notes',
    'x read',
    'read',
    'Source: Wikipedia · read',
  ]) assert.ok(!YEAR.test(t), t);
  // a year followed by a word that only starts like a unit is still a year
  for (const t of ['2024 data', '2024 to 2026', '2024 and 2025', '2024 months', '2024 tonnage by year']) assert.ok(YEAR.test(t), t);
});

test('a tile with no source line, no year, or no data-src and data-y fails, each by its own rule', () => {
  const tile = (o) => ({ label: 'Distance', value: '3,557 nm', src: 'Atlas estimate · 2026', dsrc: 'eurostat-searoute', dy: '2026', ...o });
  assert.deepEqual(judge(page, dom({ kpis: [tile()] }), []), []);
  assert.deepEqual(rules(judge(page, dom({ kpis: [tile({ src: null })] }), [])), ['kpi-src']);
  assert.deepEqual(rules(judge(page, dom({ kpis: [tile({ src: 'Atlas routing' })] }), [])), ['kpi-year']);
  // a quantity that looks like a year is no year
  assert.deepEqual(rules(judge(page, dom({ kpis: [tile({ src: '1850 nm main ports' })] }), [])), ['kpi-year']);
  assert.deepEqual(rules(judge(page, dom({ kpis: [tile({ src: 'Atlas estimate · read the notes' })] }), [])), ['kpi-year']);
  assert.deepEqual(rules(judge(page, dom({ kpis: [tile({ dy: null })] }), [])), ['kpi-data']);
  assert.deepEqual(rules(judge(page, dom({ kpis: [tile({ dsrc: '' })] }), [])), ['kpi-data']);
});

test('a source line with no year fails; "year not stated", undefined, a console error, stored data and a lost page fail too', () => {
  assert.deepEqual(rules(judge(page, dom({ lines: [{ text: 'Source: Wikipedia ship-size and strait articles' }] }), [])), ['line-year']);
  assert.deepEqual(rules(judge(page, dom({ lines: [{ text: 'Source: Wikipedia, Suezmax · read' }] }), [])), ['line-year'], 'the word read is not a date');
  assert.deepEqual(rules(judge(page, dom({ lines: [{ text: 'Source: UNCTADstat · 2026 TEU' }] }), [])), ['line-year'], 'a quantity is not a year');
  assert.deepEqual(judge(page, dom({ lines: [{ text: 'Source: Wikipedia, Suezmax · read November 2026' }] }), []), []);
  assert.deepEqual(rules(judge(page, dom({ notStated: ['x · year not stated'] }), [])), ['not-stated']);
  assert.deepEqual(rules(judge(page, dom({ bad: ['Distance undefined'] }), [])), ['bad-text']);
  assert.deepEqual(rules(judge(page, dom({ errors: ['pageerror: x'] }), [])), ['console']);
  assert.deepEqual(rules(judge(page, dom({ storage: 'localStorage holds 1' }), [])), ['storage']);
  assert.deepEqual(rules(judge(page, dom({ hashLost: ['sel=lane:x'] }), [])), ['hash']);
  assert.deepEqual(rules(judge(page, dom({ scroll: [{ what: 'detail-panel', sw: 500, cw: 390 }] }), [])), ['scroll']);
  assert.deepEqual(rules(judge(page, dom({ loadFailed: 'empty' }), [])), ['load']);
});

test('two figures of a row of the products table closer than 4 px, or a text wider than its cell, fail; a page without the table passes', () => {
  const gaps = (o) => dom({ figureGaps: [{ row: 'World', at: '11,059 | 22,520', gap: 6, wide: [], ...o }] });
  const close = judge(page, gaps({ gap: 2.1 }), []);
  assert.deepEqual(rules(close), ['figure-gap']);
  assert.match(close[0].detail, /World/);
  assert.match(close[0].detail, /11,059 \| 22,520/);
  assert.deepEqual(judge(page, gaps({ gap: 4.0 }), []), []);
  assert.deepEqual(judge(page, dom(), []), []);
  assert.deepEqual(judge(page, dom({ figureGaps: [] }), []), []);
  const wide = judge(page, gaps({ at: '', wide: ['104,801'] }), []);
  assert.deepEqual(rules(wide), ['figure-gap']);
  assert.match(wide[0].detail, /104,801/);
});

test('the lane table must carry its distances note', () => {
  const t = { kind: 'lane-table', id: 'c', h: '#c=c', expectNote: true };
  assert.deepEqual(rules(judge(t, dom(), [])), ['expect']);
  assert.deepEqual(judge(t, dom({ notes: ['Distances: Atlas estimate · SeaRoute 1.6.0 · 2026'] }), []), []);
});

test('an entry excuses only the element, the page kind and the check it names, and is counted as used only then', () => {
  const entry = { kind: 'page', element: 'kpi', pages: ['route'], label: 'Corridor share', skip: ['kpi-src', 'kpi-data'], reason: 'The tile prints n/a and says why: no figure.' };
  const tile = { label: 'Corridor share', value: 'n/a', src: null, dsrc: null, dy: null };
  const used = new Set();
  const route = { kind: 'route', id: 'r' };
  assert.deepEqual(judge(route, dom({ kpis: [tile] }), [entry], used), []);
  assert.ok(used.has(entry));
  assert.deepEqual(rules(judge(page, dom({ kpis: [tile] }), [entry])), ['kpi-src', 'kpi-data'], 'another page kind is not excused');
  assert.deepEqual(rules(judge(route, dom({ kpis: [{ ...tile, label: 'Other' }] }), [entry])), ['kpi-src', 'kpi-data'], 'another tile is not excused');
  const unused = new Set();
  assert.deepEqual(judge(route, dom({ kpis: [{ label: 'Corridor share', value: '5%', src: 'x · 2024', dsrc: 's', dy: '2024' }] }), [entry], unused), []);
  assert.equal(unused.size, 0, 'an entry that excuses nothing is stale');
  assert.ok(!excuses({ ...entry, skip: ['kpi-year'] }, route, { element: 'kpi', label: 'Corridor share' }, 'kpi-src'), 'a check it does not name');
});

test('an entry of the allow file needs its element, page kinds, checks, a name and a reason', () => {
  assert.deepEqual(entryProblems({ kind: 'page', element: 'line', pages: ['event'], skip: ['line-year'], text: 'Source: example.org', reason: 'A reason of a whole sentence.' }), []);
  assert.ok(entryProblems({ kind: 'page', element: 'line', pages: ['event'], skip: ['line-year'], text: 'Source: example.org', reason: 'short' }).length);
  assert.ok(entryProblems({ kind: 'page', element: 'kpi', pages: [], skip: [], reason: 'A reason of a whole sentence.' }).length);
  const real = JSON.parse(fs.readFileSync(path.join(here, 'provenance-allow.json'), 'utf8')).filter((e) => e.kind === 'page');
  assert.deepEqual(real.flatMap((e) => entryProblems(e).map((p) => `${e.label ?? e.text ?? e.textStart ?? e.textHas}: ${p}`)), []);
  const key = (e) => `${e.element}|${e.label ?? e.text ?? e.textStart ?? e.textHas}|${[...e.pages].sort()}`;
  assert.equal(new Set(real.map(key)).size, real.length, 'an entry is listed twice');
});

test('the lines of the commodity page that the allow file excuses are excused on every kind of page that visits it: commodity, lane-table, commodity-products, commodity-coal and commodity-tables', () => {
  const real = JSON.parse(fs.readFileSync(path.join(here, 'provenance-allow.json'), 'utf8')).filter((e) => e.kind === 'page' && e.element === 'line');
  const words = ['EIA International Energy Data, petroleum and other liquids consumption', 'ranked within each type among figures of the same kind'];
  const entries = words.map((w) => real.find((e) => (e.textStart ?? e.textHas) === w));
  for (const [i, e] of entries.entries()) assert.ok(e, `the entry of "${words[i]}" is in the allow file`);
  // the Refined products page is visited a second time as a page of kind commodity-products: its older lines are the same lines
  const kinds = new Set(buildPages(data).map((p) => p.kind));
  assert.ok(kinds.has('commodity-products') && kinds.has('commodity') && kinds.has('lane-table') && kinds.has('commodity-coal') && kinds.has('commodity-tables'));
  // the credit line of the infrastructure lists is on the two coal pages too, which the check visits as kind commodity-coal, on the pages visited for their
  // reserves and capacity tables (commodity-tables), and on the country page chosen for its capacity lines, which lists its assets the same way
  const visited = [['commodity', 'commodity-products', 'lane-table'], ['commodity', 'commodity-coal', 'commodity-products', 'commodity-tables', 'country-capacity', 'lane-table']];
  for (const [i, e] of entries.entries()) assert.deepEqual([...e.pages].sort(), visited[i], e.textStart ?? e.textHas);
  // and the entry excuses the line on a page of that kind, and only the check it names
  const products = { kind: 'commodity-products', id: 'refined-products' };
  const text = `${entries[0].textStart} (kb/d)`;
  assert.ok(excuses(entries[0], products, { element: 'line', text }, 'line-year'));
  assert.ok(!excuses(entries[0], products, { element: 'line', text }, 'line-source'));
});

test('the notes folded under a table and the credit line of the operators of a country are excused on the pages that show them, and for the year only', () => {
  const real = JSON.parse(fs.readFileSync(path.join(here, 'provenance-allow.json'), 'utf8')).filter((e) => e.kind === 'page' && e.element === 'line');
  // the note of the LNG page is named by its first words only: what follows them in the note may be reworded
  const lng = (x) => x.textStart?.startsWith('Exports of LNG');
  const named = (words) => (x) => (x.textStart ?? x.textHas) === words;
  const cases = [
    [lng, ['commodity-tables']],
    [named('EIA International Energy Data, nuclear electricity installed capacity'), ['commodity-tables']],
    [named('the operator field of each asset as the infrastructure layer of the atlas gives it'), ['country-capacity']],
  ];
  const reworded = { element: 'line', text: 'Exports of LNG as another wording of the note goes on' };
  assert.ok(excuses(real.find(lng), { kind: 'commodity-tables', id: 'x' }, reworded, 'line-year'), 'a note reworded after its first words is still excused');
  for (const [is, pages] of cases) {
    const e = real.find(is);
    assert.ok(e, pages.join());
    const words = (e.textStart ?? e.textHas).trim();
    assert.deepEqual(e.pages, pages, words);
    const line = { element: 'line', text: `${words}, and the rest of the line` };
    assert.ok(excuses(e, { kind: pages[0], id: 'x' }, line, 'line-year'), words);
    assert.ok(!excuses(e, { kind: 'commodity', id: 'x' }, line, 'line-year'), `${words}: not on another kind of page`);
    assert.ok(!excuses(e, { kind: pages[0], id: 'x' }, line, 'line-source'), `${words}: the year only`);
  }
});

test('the tile "World top-10 in" is excused for kpi-data on the country page chosen for its capacity lines, as on the other country page', () => {
  const real = JSON.parse(fs.readFileSync(path.join(here, 'provenance-allow.json'), 'utf8')).filter((e) => e.kind === 'page' && e.element === 'kpi');
  const entry = real.find((e) => e.label === 'World top-10 in');
  assert.ok(entry, 'the entry of the tile is in the allow file');
  const tile = { element: 'kpi', label: 'World top-10 in' };
  for (const kind of ['country', 'country-capacity']) assert.ok(excuses(entry, { kind, id: 'x' }, tile, 'kpi-data'), kind);
});

test('every family of reserves and capacity tables, by source, is on a commodity page of the list, and the country with the most capacity lines is opened', () => {
  const full = buildPages(data);
  const json = (rel) => JSON.parse(fs.readFileSync(path.join(data, rel), 'utf8'));
  const index = json('commodities/index.json');
  // the pairs (family, source id) of one commodity file, by the test's own reading of the keys
  const pairs = (id) => {
    const doc = json(`commodities/${id}.json`);
    return [...Object.entries(doc), ...(doc.extra ?? []).map((x) => [x.key, x.table])]
      .filter(([k, t]) => t?.s && /(^|-)(reserves|capacity)$/.test(k))
      .map(([k, t]) => `${k.endsWith('reserves') ? 'reserves' : 'capacity'} ${t.s}`);
  };
  const opened = full.filter((p) => p.h.includes('sel=commodity:')).map((p) => p.id);
  const all = [...new Set(index.flatMap((c) => pairs(c.id)))];
  assert.ok(all.length >= 5, `${all.join(', ')}: at least five pairs`);
  assert.deepEqual(all.filter((x) => !opened.some((id) => pairs(id).includes(x))), [], 'a pair no page of the list carries');
  for (const id of ['natural-gas', 'lng', 'uranium', 'aluminium']) assert.ok(opened.includes(id), id);
  for (const p of full.filter((x) => x.kind === 'commodity-tables')) assert.equal(p.h, `#c=${p.id}&sel=commodity:${p.id}`);

  const lines = (c) => json(`countries/profiles/${c.c}.json`).capacity?.length ?? 0;
  const countries = json('countries/index.json');
  const most = Math.max(...countries.map(lines));
  assert.ok(most > 0);
  const page = full.filter((p) => p.kind === 'country-capacity');
  assert.equal(page.length, 1);
  assert.equal(page[0].id, countries.find((c) => lines(c) === most).c, 'the first in index order of those with the most lines');
  assert.equal(page[0].h, `#sel=country:${page[0].id}`);
  assert.ok(full.some((p) => p.kind === 'country'), 'the country page of the list stays');
});

test('the address: the page opened must stay, the site may rewrite its own state, nothing may be added under another key', () => {
  assert.deepEqual(hashDiff('#c=alumina&sel=lane:alumina:BRA-CAN', '#sel=lane%3Aalumina%3ABRA-CAN'), { lost: [], added: [] });
  assert.deepEqual(hashDiff('#sel=lane:x', '#m=exports&sel=lane%3Ax'), { lost: [], added: [] });
  assert.deepEqual(hashDiff('#sel=lane:x', '#sel=lane%3Ay').lost, ['sel=lane:x']);
  assert.deepEqual(hashDiff('#sel=lane:x', '#sel=lane%3Ax&src=baci').added, ['src=baci']);
  assert.deepEqual(hashDiff('#rf=coal:o:IDN-CHN', '#rf=coal:o:IDN-CHN&sel=lane%3Acoal%3AIDN-CHN'), { lost: [], added: [] });
});

test('the pages are read from the data and chosen by a rule: the same twice, every id in the files, a tenth in quick mode', () => {
  const full = buildPages(data);
  assert.deepEqual(buildPages(data), full);
  const kinds = new Set(full.map((p) => p.kind));
  for (const k of ['lane', 'vessel', 'chokepoint', 'route', 'route-generated', 'route-other', 'lane-table', 'commodity', 'country', 'event', 'infra', 'finder']) assert.ok(kinds.has(k), k);
  // the commodity pages: one of each family of the index (a metal, an energy commodity, a crop), the richest of the family, and never the lane table's
  const index = JSON.parse(fs.readFileSync(path.join(data, 'commodities/index.json'), 'utf8'));
  const families = [...new Set(index.map((c) => c.family))];
  assert.ok(families.length >= 3, `${families.join(', ')}: a metal, an energy commodity and a crop at least`);
  const laneTable = full.find((p) => p.kind === 'lane-table').id;
  const commodities = full.filter((p) => p.kind === 'commodity');
  assert.deepEqual(commodities.map((p) => p.family), families, 'one page per family, in the order of the index');
  for (const p of commodities) {
    const c = index.find((x) => x.id === p.id);
    assert.equal(c.family, p.family);
    assert.notEqual(p.id, laneTable, 'the lane table has its own page');
    const richest = Math.max(...index.filter((x) => x.family === p.family && x.id !== laneTable).map((x) => x.has.length));
    assert.equal(c.has.length, richest, `${p.id} is the richest of ${p.family}`);
    assert.equal(p.h, `#c=${p.id}&sel=commodity:${p.id}`);
  }
  // the commodity pages that have a products file: one page for each file of the folder, its id read from the file name
  const withProducts = fs.readdirSync(path.join(data, 'commodities/products')).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5)).sort();
  assert.ok(withProducts.length > 0);
  assert.deepEqual(full.filter((p) => p.kind === 'commodity-products').map((p) => p.id), withProducts);
  for (const p of full.filter((x) => x.kind === 'commodity-products')) assert.equal(p.h, `#c=${p.id}&sel=commodity:${p.id}`);
  // the two coal pages that read the coal blocks file
  assert.deepEqual(full.filter((p) => p.kind === 'commodity-coal').map((p) => p.id), ['thermal-coal', 'met-coal']);
  for (const p of full.filter((x) => x.kind === 'commodity-coal')) assert.equal(p.h, `#c=${p.id}&sel=commodity:${p.id}`);
  const lanes = fs.readdirSync(path.join(data, 'freight/lanes')).filter((f) => f.endsWith('.json')).length;
  assert.equal(full.filter((p) => p.kind === 'lane').length, Math.ceil(lanes / LANE_EVERY), 'the first lane of every third customs group');
  assert.equal(full.filter((p) => p.kind === 'vessel').length, JSON.parse(fs.readFileSync(path.join(data, 'freight/vessel-classes.json'), 'utf8')).length);
  assert.equal(full.filter((p) => p.kind === 'chokepoint').length, JSON.parse(fs.readFileSync(path.join(data, 'freight/chokepoints.json'), 'utf8')).length);
  const routes = JSON.parse(fs.readFileSync(path.join(data, 'freight/routes.json'), 'utf8'));
  const ids = new Set(routes.map((r) => r.id));
  for (const p of full.filter((x) => x.kind.startsWith('route'))) assert.ok(ids.has(p.id), p.id);
  assert.equal(full.filter((p) => p.kind === 'route').length, Math.ceil(routes.filter((r) => r.definition).length / BALTIC_EVERY), 'every fifth route with a definition');
  assert.equal(full.filter((p) => p.kind === 'route-generated').length, GENERATED);
  const quick = buildPages(data, true);
  assert.ok(quick.length < full.length / 5 && quick.length >= kinds.size);
  for (const p of quick) assert.ok(full.some((x) => x.h === p.h));
  for (const k of kinds) assert.ok(quick.some((p) => p.kind === k), `quick mode keeps a page of ${k}`);
  assert.equal(new Set(full.map((p) => `${p.kind}|${p.h}`)).size, full.length, 'no page twice');
});

test('the keys the check lets the site write into the address are the keys the site writes: the store\'s and the price explorer\'s', () => {
  const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
  const store = read('../src/lib/store.ts');
  const own = [...store.slice(store.indexOf('function currentHash'), store.indexOf('/** Page (selection) shown by the history entry')).matchAll(/p\.set\('([a-z]+)'/g)].map((m) => m[1]);
  const prices = read('../src/lib/priceHash.ts');
  const theirs = [...prices.slice(prices.indexOf('export function writePriceParams')).matchAll(/p\.set\('([a-z]+)'/g)].map((m) => m[1]);
  assert.ok(own.length >= 7 && theirs.length >= 6, 'both writers were read');
  assert.deepEqual([...new Set([...own, ...theirs])].sort(), [...HASH_KEYS].sort(), 'a key a writer sets is in HASH_KEYS, and none is there that no writer sets');
  assert.deepEqual(hashDiff('#p=copper-m', '#p=copper-m&pr=2006-10-01_2026-10-01&pf=l&pu=copper-m.lb&pc=EUR').added, [], 'the price explorer\'s parameters are not reported as added');
});
