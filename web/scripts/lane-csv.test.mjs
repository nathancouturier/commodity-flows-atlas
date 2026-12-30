/**
 * The CSV of the lane table of a commodity page (lanesCsv in src/components/LaneTable.tsx), built from a real lane file: the
 * `distance_source` column that names the routing edition, the registry's licence text for the distance in the `licence` cell, and the
 * `note` column with what the page of the lane says of its figure (an estimate, a tonnage that is probably counted twice).
 * The table is bundled with esbuild (a dependency of vite) into a temporary folder, with its stylesheet left out.
 *
 * The test holds no version, date or licence text: it reads them from data/sources.json.
 *
 *     node --test web/scripts/lane-csv.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';

const here = path.dirname(fileURLToPath(import.meta.url));
const web = path.resolve(here, '..');
const root = path.resolve(web, '..');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'lane-csv-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'lane-table.mjs');
await build({
  stdin: {
    contents: "export { lanesCsv, laneRows } from './components/LaneTable.tsx'; export { sources } from './lib/data.ts'; export { termsNotConfirmed } from './lib/csv.ts';",
    resolveDir: path.join(web, 'src'),
    loader: 'ts',
  },
  bundle: true,
  format: 'esm',
  platform: 'node',
  outfile: out,
  logLevel: 'error',
  jsx: 'automatic',
  jsxImportSource: 'preact',
  loader: { '.css': 'empty' },
  absWorkingDir: web,
  nodePaths: [path.join(web, 'node_modules')],
  define: { 'import.meta.env': '{"BASE_URL":"./","DEV":false,"MODE":"production"}' },
  banner: {
    js: 'globalThis.window ??= globalThis; globalThis.document ??= { documentElement: { dataset: {} }, addEventListener() {}, querySelector() { return null; } }; globalThis.location ??= { hash: "", search: "" }; globalThis.localStorage ??= { getItem() { return null; }, setItem() {} }; globalThis.matchMedia ??= () => ({ matches: false, addEventListener() {}, addListener() {} }); globalThis.addEventListener ??= () => {};',
  },
});
const { lanesCsv, laneRows, sources, termsNotConfirmed } = await import(out);

const json = (rel) => JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
const registry = json('data/sources.json');
sources.value = Object.fromEntries(registry.map((s) => [s.id, s]));
const entry = registry.find((s) => s.id === 'eurostat-searoute');

/** A CSV text read back into its head and one record per row (quoted cells, doubled quotes, CRLF). */
function parse(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let quoted = false;
  const body = text.replace(/\r\n$/, '');
  for (let i = 0; i < body.length; i++) {
    const c = body[i];
    if (quoted) {
      if (c === '"' && body[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') quoted = false;
      else cell += c;
    } else if (c === '"') quoted = true;
    else if (c === ',') { row.push(cell); cell = ''; }
    else if (c === '\r' && body[i + 1] === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; i++; }
    else cell += c;
  }
  row.push(cell);
  rows.push(row);
  const head = rows.shift();
  return { head, records: rows.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i]]))) };
}

const file = json('data/freight/lanes/aluminium.json');
const { rows, rest } = laneRows([file], null);
// a lane with no distance: a copy of the file whose first lane has none
const bare = structuredClone(file);
bare.lanes[0].distanceNm = 0;
const bareRows = laneRows([bare], null);

test('the head of the lane CSV ends with the distance_source column, after licence', () => {
  const { head } = parse(lanesCsv(rows, rest));
  assert.equal(head.at(-1), 'distance_source');
  assert.equal(head.at(-2), 'licence');
  assert.equal(head.filter((h) => h === 'distance_source').length, 1);
});

/** What a file offers of no table: sources quoted in a sentence of a page (`forFile` in src/lib/rankedCsv.ts). */
const QUOTED = /UN Comtrade|Office des Changes|OCP S\.A/;

test('the note of a lane is in a column of its own, before the source: the estimate of an estimated row, nothing on a plain one and on a remainder', () => {
  const text = lanesCsv(rows, rest);
  const { head, records } = parse(text);
  assert.deepEqual(head.slice(head.indexOf('atlas_estimate'), head.indexOf('source') + 1), ['atlas_estimate', 'note', 'source']);
  assert.ok(records.length > 0 && records.every((r) => Object.values(r).every((v) => v !== undefined)), 'every row has every column');
  for (const [i, r] of rows.entries()) assert.equal(records[i].note, r.note ?? '', r.id);
  for (const r of records.filter((x) => x.to.startsWith('Other destinations'))) assert.equal(r.note, '');
  // an estimated lane of the atlas says how it was made
  const copper = laneRows([json('data/freight/lanes/copper-ore.json')], null);
  const est = parse(lanesCsv(copper.rows, copper.rest)).records.filter((r) => r.atlas_estimate === 'yes' && !r.to.startsWith('Other destinations'));
  assert.ok(est.length > 0 && est.every((r) => r.note.startsWith('Atlas estimate')), est.map((r) => r.note).join('\n'));
});

test('the row of a lane whose tonnage is probably counted twice says so, without the figures that are quoted from UN Comtrade; a past year has the note of that year', () => {
  const caveats = json('data/freight/caveats.json');
  let read = 0;
  for (const e of Object.values(caveats).filter((x) => x.kind === 'counted-twice')) {
    const f = json(`data/freight/lanes/${e.group}.json`);
    const now = laneRows([f], null);
    const { records } = parse(lanesCsv(now.rows, now.rest));
    for (const [i, r] of now.rows.entries()) {
      const p = e.o ? r.o === e.o && e.pairs[r.d] : r.d === e.d && e.pairs[r.o];
      assert.doesNotMatch(records[i].note, QUOTED, r.id);
      if (!p?.said) continue;
      read++;
      assert.ok(records[i].note.startsWith(`${p.n.split(' (CEPII BACI). ')[0]} (CEPII BACI)`), `${r.id}: ${records[i].note}`);
      assert.match(records[i].note, new RegExp(`probably ${p.said}`));
      assert.equal(Number(records[i].volume), r.v, 'the tonnage is the one of the page');
    }
    const past = laneRows([f], e.y - 1);
    assert.ok(past.rows.length > 0);
    for (const r of parse(lanesCsv(past.rows, past.rest)).records) assert.doesNotMatch(r.note, /probably (?:counted|too high)/, `${r.from} to ${r.to} in ${r.year}`);
  }
  assert.ok(!Object.values(caveats).some((x) => x.kind === 'counted-twice') || read > 40, `${read} lanes`);
});

test('a row with a distance names the network, the package version and the date of its changelog, all read from the registry', () => {
  const { records } = parse(lanesCsv(rows, rest));
  const withDistance = records.filter((r) => r.distance_nm);
  assert.ok(withDistance.length > 0, 'the file has lanes with a distance');
  const [y, m, d] = entry.released.split('-').map(Number);
  const month = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][m - 1];
  const expected = `SeaRoute network, searoute ${entry.version} (changelog of ${d} ${month} ${y}); Atlas estimate`;
  for (const r of withDistance) assert.equal(r.distance_source, expected, r.to);
});

test('a row with no distance and a rest row (the exporter\'s remainder) have an empty distance_source', () => {
  const { records } = parse(lanesCsv(bareRows.rows, bareRows.rest));
  const none = records.filter((r) => !r.distance_nm && !r.to.startsWith('Other destinations'));
  assert.equal(none.length, 1, 'one lane of the copy has no distance');
  assert.equal(none[0].distance_source, '');
  assert.ok(!none[0].licence.includes('the distance'), 'and its licence cell does not speak of a distance');
  const remainders = records.filter((r) => r.to.startsWith('Other destinations'));
  assert.ok(remainders.length > 0, 'the file has remainders');
  for (const r of remainders) {
    assert.equal(r.distance_nm, '');
    assert.equal(r.distance_source, '');
    assert.ok(!r.licence.includes('the distance'));
  }
});

test('the licence cell of a row with a distance ends with the registry\'s own text for the network', () => {
  assert.ok(entry.licence && entry.licence.length > 20, 'the registry has a text');
  const { records } = parse(lanesCsv(rows, rest));
  for (const r of records.filter((x) => x.distance_nm)) assert.ok(r.licence.endsWith(`; the distance: ${entry.licence}`), r.to);
});

test('an estimated row with a distance keeps its estimate licence and gains the distance one', () => {
  const est = { ...rows.find((r) => r.nm) };
  est.est = true;
  const { records } = parse(lanesCsv([est], []));
  assert.ok(records[0].licence.includes('computed from'), records[0].licence);
  assert.ok(records[0].licence.endsWith(`; the distance: ${entry.licence}`));
});

test('with no registry entry the cell names the network and the estimate and the licence cell has no dangling text', () => {
  const saved = sources.value;
  try {
    sources.value = Object.fromEntries(registry.filter((s) => s.id !== 'eurostat-searoute').map((s) => [s.id, s]));
    const { records } = parse(lanesCsv(rows, rest));
    for (const r of records.filter((x) => x.distance_nm)) {
      assert.equal(r.distance_source, 'SeaRoute network; Atlas estimate');
      assert.ok(!r.licence.includes('the distance'));
    }
  } finally {
    sources.value = saved;
  }
});

test('the registry text of the network still says its terms are to be confirmed, and the download is decided by the sources of the rows, not by the distance', () => {
  // the network's text allows no download: had the table named it among its sources, the button would be refused
  assert.ok(termsNotConfirmed(['eurostat-searoute']).length > 0);
  // the sources the table gives the button: the atlas and the customs file of its rows (what LaneTable passes), never the network
  const ids = ['atlas', ...rows.map((r) => r.s)];
  assert.ok(!ids.includes('eurostat-searoute'));
  const publisher = String(entry.publisher).split(/[:(]/)[0].trim();
  assert.ok(!termsNotConfirmed(ids).some((who) => who === publisher));
  const src = fs.readFileSync(path.join(web, 'src/components/LaneTable.tsx'), 'utf8');
  const action = src.slice(src.indexOf('<CsvAction'), src.indexOf('</CsvAction>'));
  assert.ok(action.length > 0 && !action.includes('eurostat-searoute'), 'the CsvAction of the table does not name the network');
});

test('the two reserves lists: the line that refuses the download names the publication whose terms were not read, not the host of the article', () => {
  // the publisher of the two entries starts with the host of the article (the Wikimedia Foundation), and the licence of the article's text is known:
  // cut at its first bracket, that name alone would say the wrong thing under the table
  for (const [id, who] of [
    ['wikipedia-reserves-oil', "the OPEC bulletin that Wikipedia's list cites"],
    ['wikipedia-reserves-gas', "the EIA table that Wikipedia's list cites"],
  ]) {
    const e = registry.find((x) => x.id === id);
    assert.ok(e && String(e.publisher).startsWith('Wikimedia Foundation'), `${id}: the registry's publisher starts with the host of the article`);
    assert.deepEqual(termsNotConfirmed([id]), [who], `${id}: what the line names`);
    assert.ok(!termsNotConfirmed([id, 'atlas']).some((w) => /Wikimedia/.test(w)), `${id}: never the Wikimedia Foundation`);
  }
  // a table that rested on both would name both, once each
  assert.equal(termsNotConfirmed(['wikipedia-reserves-oil', 'wikipedia-reserves-gas', 'wikipedia-reserves-oil']).length, 2);
});
