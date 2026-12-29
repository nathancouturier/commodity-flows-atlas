/**
 * The CSV of the price drawer holds only the series whose source states a permission to reuse its data (src/lib/priceFile.ts,
 * src/lib/licence.ts, data/sources.json): `node web/scripts/price-file.test.mjs`. The daily EIA spot prices, which the EIA credits to
 * Refinitiv and whose terms are to be confirmed, stay on the chart and are never in the file; so do the IMF's monthly prices (terms to be confirmed).
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { splitOffered } from '../src/lib/priceFile.ts';
import { licenceAllows } from '../src/lib/licence.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const registry = JSON.parse(fs.readFileSync(path.join(here, '../../data/sources.json'), 'utf8'));
const index = JSON.parse(fs.readFileSync(path.join(here, '../../data/prices/index.json'), 'utf8'));
const allowed = (id) => licenceAllows(registry.find((s) => s.id === id)?.licence);
const offer = (series) => splitOffered(series, (m) => [m.s], allowed);
const ids = (xs) => xs.map((m) => m.id);

// the rule on small cases
const brent = { id: 'brent-d', s: 'eia-spot' };
const wb = { id: 'brent-m', s: 'wb-pink' };
assert.deepEqual(ids(offer([wb]).offered), ['brent-m'], 'a World Bank series keeps its file');
assert.deepEqual(offer([brent]).offered, [], 'no file for a daily EIA series alone');
assert.deepEqual(ids(offer([brent]).withheld), ['brent-d']);
const mixed = offer([brent, wb]);
assert.deepEqual(ids(mixed.offered), ['brent-m'], 'a chart that mixes the two offers a file of the World Bank series only');
assert.deepEqual(ids(mixed.withheld), ['brent-d']);
// a spread names two sources: with one of them refused, no file
assert.deepEqual(splitOffered([{ id: 'x' }], () => ['wb-pink', 'eia-spot'], allowed).offered, []);
assert.deepEqual(splitOffered([], () => [], allowed), { offered: [], withheld: [] });

// every series of the price index: it is in the file exactly when the registry text of its source states a permission (licenceAllows); the series
// withheld are those whose source is refused, and nothing is counted by hand
const daily = index.filter((m) => m.s === 'eia-spot');
assert.ok(daily.length > 0, 'the daily EIA series');
for (const m of index) {
  const { offered } = offer([m]);
  assert.equal(offered.length === 1, allowed(m.s), `${m.id} (${m.s}): ${offered.length ? 'in the file' : 'not in the file'}`);
}
const all = offer(index);
assert.deepEqual(ids(all.withheld), ids(index.filter((m) => !allowed(m.s))));
assert.deepEqual(ids(all.offered), ids(index.filter((m) => allowed(m.s))));
assert.equal(all.offered.length + all.withheld.length, index.length);
assert.ok(daily.every((m) => !allowed(m.s)) && daily.every((m) => ids(all.withheld).includes(m.id)), 'every daily EIA series is withheld');
// the four daily product prices that follow the first eight (US Gulf Coast, Los Angeles) are daily EIA series like the others: drawn with the credit, never in the file
for (const id of ['usgc-gasoline-d', 'la-rbob-d', 'usgc-ulsd-d', 'la-carb-d']) {
  const m = index.find((x) => x.id === id);
  assert.ok(m && m.s === 'eia-spot', `${id} is a daily EIA series`);
  assert.deepEqual(offer([m]).offered, [], `${id}: no file`);
  assert.deepEqual(ids(offer([m, wb]).offered), ['brent-m'], `${id} beside a World Bank series: the file holds the World Bank series only`);
}
// the IMF's monthly series (terms to be confirmed): drawn with their credit and never in the file, alone or beside a series that may be offered
const imf = index.filter((m) => m.s === 'imf-pcps');
assert.ok(imf.length > 0, 'the IMF series');
for (const m of imf) {
  assert.deepEqual(offer([m]).offered, [], `${m.id}: no file`);
  assert.deepEqual(ids(offer([m]).withheld), [m.id]);
  assert.deepEqual(ids(offer([m, wb]).offered), ['brent-m'], `${m.id} beside a World Bank series: the file holds the World Bank series only`);
  assert.deepEqual(ids(offer([wb, m]).withheld), [m.id]);
}
assert.ok(imf.every((m) => ids(all.withheld).includes(m.id)), 'every IMF series is withheld');

// the decision is made in src/lib/pricesCsv.ts and the drawer, which this test reads as text: the file is built from the offered series only,
// whoever calls it, and the button is the one of the other tables (it says why there is none)
const csv = fs.readFileSync(path.join(here, '../src/lib/pricesCsv.ts'), 'utf8');
assert.ok(/for \(const d of offeredPrices\(data\)\.offered\)/.test(csv), 'pricesCsv loops over the offered series only');
assert.ok(/const \{ offered \} = offeredPrices\(data\);\s*if \(!offered\.length\) return;/.test(csv), 'downloadPrices saves nothing when no series may be offered');
assert.ok(/splitOffered\(data, \(d\) => sourcesOf\(d\.meta\), \(id\) => termsNotConfirmed\(\[id\]\)\.length === 0\)/.test(csv), 'the rule is the one of the other CSV buttons');
const drawer = fs.readFileSync(path.join(here, '../src/components/PriceDrawer.tsx'), 'utf8');
assert.ok(/<CsvAction[\s\S]*?downloadPrices\(fileOf\.offered,/.test(drawer), 'the drawer downloads the offered series');
assert.ok(!/downloadPrices\(data,/.test(drawer), 'the drawer never hands the whole selection to the file');
// what the visitor reads on the button: a daily EIA series alone has no active CSV button (the button is given the sources of the series the file would
// hold, and with none offered the sources of the selection, which greys it and puts the "No download" line in the notes), and a mixed selection says how many of its series are in the file
assert.ok(/const fileSources = priceSources\(fileOf\.offered\.length \? fileOf\.offered : data\);/.test(drawer) && drawer.match(/sources=\{fileSources\}/g)?.length === 2, 'the button and the line of the notes are built from the offered series, or from the selection when none is offered');
assert.ok(/const noFile = data\.length > 0 && termsNotConfirmed\(fileSources\)\.length > 0;/.test(drawer), 'the notes hold the line exactly when the button is greyed');
assert.ok(/CSV · \$\{fileOf\.offered\.length\} of \$\{data\.length\}/.test(drawer), 'a mixed selection reads "CSV · N of M"');

// the credit of a daily series, wherever the page shows it: "EIA (source: Refinitiv)" (the short label of ui.tsx, the board's status line and footer)
const ui = fs.readFileSync(path.join(here, '../src/components/ui.tsx'), 'utf8');
assert.ok(/'eia-spot': 'EIA \(source: Refinitiv\)',/.test(ui), 'the short label of the daily EIA series names Refinitiv');
assert.ok(/'imf-pcps': 'IMF',/.test(ui), 'the short label of the IMF series names the IMF');
const board = fs.readFileSync(path.join(here, '../src/components/PriceBoard.tsx'), 'utf8');
assert.ok(/'eia-spot': \{ by: 'EIA \(source: Refinitiv\)'/.test(board) && /\(EIA, daily; source: Refinitiv\)/.test(board), 'the board names Refinitiv beside the EIA');
// what the "No download" line calls the IMF's commodity prices: the name of the publisher alone would name the International Monetary Fund, whose PortWatch tables are offered
const csvLib = fs.readFileSync(path.join(here, '../src/lib/csv.ts'), 'utf8');
assert.ok(/'imf-pcps': 'the IMF commodity prices \(PCPS\)'/.test(csvLib), 'csv.ts words the refusal of the IMF commodity prices');
assert.ok(/'eia-spot': 'the EIA spot prices \(source: Refinitiv\)'/.test(csvLib));
console.log('price file: all checks passed');
