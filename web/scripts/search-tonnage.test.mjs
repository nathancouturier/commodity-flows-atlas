/**
 * The tonnage that orders the results of the search (src/lib/searchTonnage.ts) and the file of it that the build writes (scripts/search-file.mjs):
 * every unit of the atlas's yearly figures has its weight, the figure of each kind of result is the one the module states, the file holds every lane that has a
 * page and agrees with the files it is made from, the plugin writes it in the build folder only and never fails the build.
 *
 *     node --test web/scripts/search-tonnage.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { SEARCH_FILE, assetMt, buildSearchFile, mtOf, passageMt, routeMt, searchFileIssue, vesselMt } from '../src/lib/searchTonnage.ts';
import * as searchWords from '../src/lib/searchWords.ts';
import { SEARCH_OUT, searchFile, searchFileText } from './search-file.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const DATA = path.join(root, 'data');
const json = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
const files = (dir, ext) => fs.readdirSync(path.join(DATA, dir)).filter((f) => f.endsWith(ext) && f !== 'index.json').map((f) => json(`${dir}/${f}`));
const lanes = files('freight/lanes', '.json');
const assets = files('infrastructure', '.geojson').flatMap((f) => f.features.map((x) => x.properties));
const near = (a, b) => Math.abs(a - b) <= 0.006 * Math.max(Math.abs(a), Math.abs(b));
const text = searchFileText(DATA);
const file = JSON.parse(text);

test('every unit of a yearly figure of the data has its weight, so that no result loses its place for its unit', () => {
  const units = new Map();
  const seen = (u, where) => units.has(u) || units.set(u, where);
  for (const f of lanes) seen(f.unit ?? 'Mt', `lanes ${f.group}`);
  for (const p of assets) for (const c of [p.capacity, p.output]) if (c) seen(c.u, p.name);
  for (const c of json('freight/chokepoints.json')) if (c.trafficVol) seen(c.trafficVol.u, c.name);
  for (const g of Object.values(json('commodities/companies.json'))) for (const list of Object.values(g)) for (const c of list) if (c.fig) seen(c.fig.u, c.name);
  for (const c of json('commodities/index.json')) for (const f of Object.values(json(`commodities/${c.id}.json`).summary)) if (f?.u && f.v != null && /exports|seaborne/.test(f.label ?? '')) seen(f.u, c.name);
  assert.ok(units.size > 10);
  assert.deepEqual([...units].filter(([u]) => !(mtOf({ v: 1, u }, file.volumes) > 0)), [], 'a unit with no weight, and where it is');
  assert.equal(mtOf({ v: 5, u: 'kt' }), 0.005);
  assert.equal(mtOf({ v: 5, u: 'kb/d' }), 0, 'without the file');
  assert.equal(mtOf({ v: 5, u: 'ships' }, file.volumes), 0);
  assert.equal(mtOf(null), 0);
  assert.equal(mtOf({ v: NaN, u: 'Mt' }), 0);
});

test('a volume weighs what the site says it weighs: the factor of the table of the units, and the one the page of natural gas prints', () => {
  const barrels = json('price-tools/units.json').factors.bbl_per_t_crude.v;
  const gas = json('commodities/natural-gas.json').summary.exports;
  const perMt = Number(gas.alt.n.match(/= ([\d.]+) bcm of gas/)[1]);
  assert.ok(near(file.volumes['kb/d'], (365 / barrels) * 1e-3) && near(file.volumes.Mb, 1 / barrels), JSON.stringify(file.volumes));
  assert.ok(near(file.volumes.bcm, 1 / perMt) && file.volumes['bcm/y'] === file.volumes.bcm, JSON.stringify(file.volumes));
  assert.ok(near(file.commodities['natural-gas'], gas.alt.v));
});

test('the figure of an asset: the larger of its capacity and its output, and for a port the weeks of PortWatch; not the ore a mine treats', () => {
  const some = { ports: { port1: 44 }, volumes: { 'kb/d': 0.05 } };
  assert.equal(assetMt({ capacity: { v: 20, u: 'Mt/y' }, output: { v: 1500, u: 'kt/y' } }), 20);
  assert.equal(assetMt({ output: { v: 1500, u: 'kt/y' } }), 1.5);
  assert.equal(assetMt({ capacity: { v: 400, u: 'kb/d' }, output: { v: 300, u: 'kb/d' } }, some), 20);
  assert.equal(assetMt({ portwatch: 'port1', output: { v: 30, u: 'Mt/y' } }, some), 44);
  assert.equal(assetMt({ portwatch: 'port2' }, some), 0);
  assert.equal(assetMt({ portwatch: 'port1', capacity: { v: 400, u: 'kb/d' } }), 0, 'without the file');
  for (const n of ['ore processing capacity after the expansion', 'ore the plant can process, as stated by the source']) assert.equal(assetMt({ capacity: { v: 53, u: 'Mt/y', n } }), 0, n);
  assert.equal(assetMt({ capacity: { v: 55, u: 'Mt/y', n: 'nominal mining capacity (ore mined; saleable output is lower)' } }), 55);
  // on the real assets: no copper or gold mine weighs its rock (the largest copper mine of the world gives less than 2 Mt of copper a year)
  for (const p of assets) if (p.type === 'mine' && ['copper', 'gold', 'silver', 'zinc', 'lead', 'tin', 'nickel', 'uranium'].includes(p.k[0])) assert.ok(assetMt(p) < 2, `${p.name}: ${assetMt(p)} Mt`);
});

test('the figures of a route, a passage and a vessel class', () => {
  assert.equal(routeMt({ history: [{ y: 2023, v: 5 }, { y: 2024, v: 7 }] }), 7);
  assert.equal(routeMt({}), 0);
  assert.equal(passageMt({ trafficVol: { v: 2, u: 'Mt/day' }, estimates: [{ mt: [600, 1] }, { mt: [200] }] }), 800);
  assert.equal(passageMt({ trafficVol: { v: 3, u: 'Mt/day' }, estimates: [{ mt: [600] }] }), 1095);
  assert.equal(passageMt({}), 0);
  assert.equal(vesselMt({ size: { typical: 180000, u: 'dwt' } }), 0.18);
  assert.equal(vesselMt({ size: { typical: 174000, u: 'cbm' }, std: { dwt: 90000 } }), 0.09);
  assert.equal(vesselMt({ size: { typical: 174000, u: 'cbm' } }), 0);
});

test('the file is made by its rules: kt and Mt lanes, the part over land, the trade of a union with the rest of the world, the last 52 weeks', () => {
  const weeks = (v) => Array.from({ length: 60 }, (_, i) => (i < 8 ? 1000 : v));
  const made = buildSearchFile({
    lanes: [{ group: 'a', lanes: [{ o: 'AUS', d: 'CHN', flow: { v: 756.13 } }] }, { group: 'b', unit: 'kt', lanes: [{ o: 'FRA', d: 'DEU', flow: { v: 250 } }, { o: 'FRA', d: 'USA', flow: { v: 0 } }] }],
    pairs: [{ k: 'a', seaborne: 5000, cols: ['o', 'd', 'kt'], rows: [['AUS', 'CHN', 3000], ['FRA', 'USA', 2000]], rest: [['FRA', 'DEU', 1000]] }],
    commodities: [
      { id: 'a', summary: { exports: { v: 4, u: 'Mt' }, seaborne: { v: 9000, u: 'kt' } } },
      { id: 'c', summary: {} },
      { id: 'natural-gas', summary: { exports: { v: 200, u: 'bcm', alt: { v: 150, u: 'Mt LNG equivalent' } } } },
    ],
    unions: { EU: ['FRA', 'DEU'] },
    barrels: 7.3,
    words: { NO_PAGE: [] },
    traffic: [{ id: 'port1', u: 'kt', exports: { dry: weeks(1) }, imports: { dry: weeks(2), tanker: [null, 500] } }],
  });
  assert.deepEqual(made.lanes, { a: { AUS: { CHN: 756 } }, b: { FRA: { DEU: 0.25, USA: 0 } } });
  assert.deepEqual(made.commodities, { a: 9, 'natural-gas': 150 });
  assert.deepEqual(made.countries, { AUS: 3, CHN: 3, FRA: 3, USA: 2, EU: 2, DEU: 1 });
  assert.deepEqual(made.ports, { port1: 0.656 });
  assert.deepEqual(made.volumes, { 'kb/d': 0.05, Mb: 0.137, bcm: 0.75, 'bcm/y': 0.75 });
});

test('the file of the data holds every lane that has a page, with its tonnage of the latest year', () => {
  assert.equal(searchFileIssue(file), null);
  let n = 0;
  for (const f of lanes) {
    for (const l of f.lanes) {
      const mt = file.lanes[f.group]?.[l.o]?.[l.d];
      assert.ok(typeof mt === 'number', l.id);
      assert.equal(l.id, `${f.group}:${l.o}-${l.d}`, 'the search writes the id of a lane from its group and its two countries');
      assert.ok(near(mt, mtOf({ v: l.flow.v, u: f.unit ?? 'Mt' })), `${l.id}: ${mt} for ${l.flow.v} ${f.unit ?? 'Mt'}`);
      n++;
    }
  }
  const held = Object.values(file.lanes).flatMap((o) => Object.values(o).flatMap((d) => Object.values(d)));
  assert.equal(held.length, n);
});

test('the file takes the tables of words to the browser', () => {
  const tables = Object.fromEntries(Object.entries(searchWords).filter(([, v]) => typeof v === 'object' && !Array.isArray(v) && v !== searchWords.WORDS));
  assert.deepEqual(file.words, JSON.parse(JSON.stringify({ ...tables, NO_PAGE: searchWords.NO_PAGE })));
});

test('the commodities, the countries and the ports of the file are those of the atlas, and most of them have a figure', () => {
  const ids = json('commodities/index.json').map((c) => c.id);
  for (const k of Object.keys(file.commodities)) assert.ok(ids.includes(k) || lanes.some((f) => f.group === k), k);
  assert.ok(ids.filter((k) => !file.commodities[k]).length <= 8, `no figure: ${ids.filter((k) => !file.commodities[k])}`);
  const iso = new Set(json('countries/index.json').map((c) => c.c));
  assert.ok(Object.keys(file.countries).filter((c) => iso.has(c)).length > 200);
  const watched = new Set(assets.map((p) => p.portwatch).filter(Boolean));
  assert.ok(Object.keys(file.ports).filter((p) => watched.has(p)).length > 100);
  // the union is more than its largest member, and less than the sum of all of them
  const members = json('countries/profiles/EU27.json').members;
  assert.ok(file.countries.EU27 > 0.5 * Math.max(...members.map((m) => file.countries[m] ?? 0)));
  assert.ok(file.countries.EU27 < members.reduce((a, m) => a + (file.countries[m] ?? 0), 0));
});

test('the file is small, and a file with a fault is not written', () => {
  assert.ok(text.length < 100_000, `${text.length} bytes`);
  assert.match(searchFileIssue({ ...file, lanes: {} }), /lanes is empty/);
  assert.match(searchFileIssue({ ...file, words: undefined }), /words is empty/);
  assert.match(searchFileIssue({ ...file, countries: { CHN: null } }), /countries: CHN/);
  assert.match(searchFileIssue({ ...file, volumes: { 'kb/d': null } }), /volumes: kb\/d/);
  assert.match(searchFileIssue({ ...file, lanes: { a: { AUS: { CHN: null } } } }), /a:AUS-CHN/);
});

test('the plugin writes the file in the build folder, on a build only, and never under the data of the repository', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'search-file-'));
  try {
    const lines = [];
    const out = path.join(tmp, 'dist');
    fs.mkdirSync(path.join(out, 'data'), { recursive: true });
    const plugin = searchFile({ dataDir: DATA, log: (l) => lines.push(l) });
    plugin.configResolved({ root: path.join(root, 'web'), command: 'serve', build: { outDir: out } });
    plugin.closeBundle();
    assert.ok(!fs.existsSync(path.join(out, SEARCH_OUT)), 'the dev server writes nothing');
    plugin.configResolved({ root: path.join(root, 'web'), command: 'build', build: { outDir: out } });
    plugin.closeBundle();
    assert.equal(fs.readFileSync(path.join(out, SEARCH_OUT), 'utf8'), text);
    assert.deepEqual(lines, []);
    assert.ok(!fs.existsSync(path.join(DATA, SEARCH_FILE)), 'the file is made by the build, it is not in data/');
    // data/ of the build folder is a link to the repository's: nothing is written through it
    const linked = path.join(tmp, 'linked');
    fs.mkdirSync(linked);
    fs.symlinkSync(DATA, path.join(linked, 'data'));
    plugin.configResolved({ root: path.join(root, 'web'), command: 'build', build: { outDir: linked } });
    plugin.closeBundle();
    assert.equal(lines.length, 1);
    assert.match(lines[0], /^::warning::search file: data\/ of the build folder is a link/);
    assert.ok(!fs.existsSync(path.join(DATA, SEARCH_FILE)));
    // data that cannot be read: one line, no file, no exception
    const broken = searchFile({ dataDir: path.join(tmp, 'nothing'), log: (l) => lines.push(l) });
    const other = path.join(tmp, 'other');
    fs.mkdirSync(path.join(other, 'data'), { recursive: true });
    broken.configResolved({ root: path.join(root, 'web'), command: 'build', build: { outDir: other } });
    broken.closeBundle();
    assert.match(lines[1], /^::warning::search file: /);
    assert.ok(!fs.existsSync(path.join(other, SEARCH_OUT)));
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('the dev server answers the same address with the same text', () => {
  const plugin = searchFile({ dataDir: DATA, log: () => assert.fail('a warning') });
  plugin.configResolved({ root: path.join(root, 'web'), command: 'serve', build: {} });
  let answer;
  plugin.configureServer({ middlewares: { use: (f) => (answer = f) } });
  const ask = (url) => {
    const got = { next: false, body: null, type: null };
    answer({ url }, { setHeader: (k, v) => (got.type = v), end: (b) => (got.body = b) }, () => (got.next = true));
    return got;
  };
  assert.deepEqual(ask(`/${SEARCH_OUT}?t=1`), { next: false, body: text, type: 'application/json' });
  assert.equal(ask('/data/freight/routes.json').next, true);
});
