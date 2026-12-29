/**
 * The row labels of the Concentration block (shortKey in src/components/views/MetalFigures.tsx): no two rows of a block carry the same label,
 * because the mouse-over title, which tells them apart, is not there on a phone. A capacity table keeps its status ("Liquefaction capacity
 * (operating)", "(construction)") in the label. The label of a title is tested on titles typed here; on the real files of every page, the labels
 * of a block are pairwise different (a warning with PAGES_CHECKS=warn, which the data updates set).
 * The block is bundled with esbuild (a dependency of vite) into a temporary folder, with its stylesheets left out.
 *
 *     node --test web/scripts/concentration-labels.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';
import { dataCheck } from './pages-checks.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const web = path.resolve(here, '..');
const root = path.resolve(web, '..');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'conc-labels-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'metal-figures.mjs');
await build({
  stdin: {
    contents: "export { shortKey } from './components/views/MetalFigures.tsx';",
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
const { shortKey } = await import(out);

const dir = path.join(root, 'data', 'commodities');
const pages = fs
  .readdirSync(dir)
  .filter((f) => f.endsWith('.json') && f !== 'index.json')
  .map((f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')))
  .filter((d) => d && d.concentration);

test('no two rows of the Concentration block of the LNG page carry the same label', () => {
  const lng = pages.find((d) => d.id === 'lng');
  const labels = Object.keys(lng.concentration).map((k) => shortKey(lng, k));
  assert.equal(new Set(labels).size, labels.length, labels.join(' | '));
  // the two rows of the exporters say which figures each is of
  assert.equal(shortKey(lng, 'giignl-exports'), 'Top exporters, GIIGNL 2025');
  assert.equal(shortKey(lng, 'exports'), 'Exporters (customs data)');
});

test('the four LNG capacity rows keep their status in the label', () => {
  const lng = pages.find((d) => d.id === 'lng');
  const keys = Object.keys(lng.concentration).filter((k) => k.endsWith('-capacity'));
  assert.equal(keys.length, 4);
  for (const k of keys) {
    const t = lng.extra.find((e) => e.key === k).title;
    // the status is the bracket of the table's own title, read from it
    const status = t.match(/\((operating|construction)\)/)[1];
    const label = shortKey(lng, k);
    assert.ok(label.endsWith(`(${status})`), `${k}: ${label}`);
    assert.ok(!/ — /.test(label), `${k}: ${label}`);
  }
});

/** The label of an extra table of this title, on a made page. */
const labelOf = (title, key = 'made') => shortKey({ extra: [{ key, title }] }, key);

test('a title with its material in a bracket before "exporters" or "importers", and a table of consumers by product, keep what tells them apart', () => {
  const forms = [
    ['Coke and semi-coke (customs data) exporters', 'Coke and semi-coke exports (customs data)'],
    ['Coke and semi-coke (customs data) importers', 'Coke and semi-coke imports (customs data)'],
    ['Potassium sulphate (SOP) exporters', 'Potassium sulphate exports (SOP)'],
    ['Potassium sulphate (SOP) importers', 'Potassium sulphate imports (SOP)'],
    ['Top consumers — motor gasoline, EIA 2026', 'Top consumers, motor gasoline'],
    ['Top consumers — distillate fuel oil, EIA 2026', 'Top consumers, distillate fuel oil'],
    ['Top consumers — jet fuel, EIA 2026', 'Top consumers, jet fuel'],
    ['Top consumers — residual fuel oil, EIA 2026', 'Top consumers, residual fuel oil'],
  ];
  for (const [title, label] of forms) assert.equal(labelOf(title), label, title);
});

test('the other titles keep the label they had', () => {
  const forms = [
    ['Metallurgical coke exporters, EIA 2026', 'Metallurgical coke exporters, EIA 2026'],
    ['All coal exporters, customs data 2025', 'All coal exporters, customs data 2025'],
    ['Top producers — LPG, EIA 2014', 'Top producers'],
    ['Top consumers — oil demand, all liquids', 'Top consumers'],
    ['Unwrought aluminium exporters: not alloyed (HS 760110)', 'Exports, not alloyed (HS 760110)'],
  ];
  for (const [title, label] of forms) assert.equal(labelOf(title), label, title);
  // a capacity table keeps its status
  assert.equal(labelOf('Liquefaction capacity (operating) — Mt a year', 'made-capacity'), 'Liquefaction capacity (operating)');
});

test('on every commodity page that has a Concentration block, no two rows carry the same label', () => {
  assert.ok(pages.length > 0, 'pages with a Concentration block');
  for (const d of pages) {
    const labels = Object.keys(d.concentration).map((k) => shortKey(d, k));
    const twice = [...new Set(labels.filter((l, i) => labels.indexOf(l) !== i))];
    dataCheck(twice.length === 0, `commodities/${d.id}.json: two rows of the Concentration block read ${twice.join(' and ')}`);
  }
});

/** The keys of a block's rows of an extra table that ranks producers, beside the row of the page's own production table. */
const producerRows = (d) => (d.concentration.production ? (d.extra ?? []).filter((e) => d.concentration[e.key] && /^Top producers\b/.test(e.title)) : []);

test('on Potash the two production rows of the Concentration block are told apart by their basis', () => {
  const potash = pages.find((d) => d.id === 'potash');
  const twins = producerRows(potash);
  assert.deepEqual(twins.map((e) => e.key), ['k2o-production']);
  const main = shortKey(potash, 'production');
  const other = shortKey(potash, 'k2o-production');
  assert.equal(main, `Production, ${potash.production.basis}`);
  assert.equal(other, `Production, ${potash.extra.find((e) => e.key === 'k2o-production').table.basis} (USGS)`);
  assert.notEqual(main, other);
});

test('no block holds a row "Production" and a row of producers that says nothing of its basis', () => {
  let n = 0;
  for (const d of pages) {
    const twins = producerRows(d);
    if (!twins.length) continue;
    n++;
    for (const key of ['production', ...twins.map((e) => e.key)]) {
      const label = shortKey(d, key);
      dataCheck(/^Production, \S/.test(label), `commodities/${d.id}.json: the row ${key} of the Concentration block reads "${label}", with no basis`);
    }
  }
  dataCheck(n > 0, 'no page holds the production twins that the rule is for');
});

test('the rule reads what the tables hold: a made page, and pages where one of the two rows is absent keep their labels', () => {
  const extra = [{ key: 'made-production', title: 'Top producers — Mt of metal content, as published by USGS', table: { basis: 'metal content' } }];
  const made = { production: { basis: 'gross weight' }, extra, concentration: { production: {}, 'made-production': {} } };
  assert.equal(shortKey(made, 'production'), 'Production, gross weight');
  assert.equal(shortKey(made, 'made-production'), 'Production, metal content (USGS)');
  // a title that names no publisher gets none
  assert.equal(shortKey({ ...made, extra: [{ ...extra[0], title: 'Top producers — Mt of metal content' }] }, 'made-production'), 'Production, metal content');
  // no row of the page's own production, or no row of the other table: each keeps the label it had
  assert.equal(shortKey({ ...made, concentration: { 'made-production': {} } }, 'made-production'), 'Top producers');
  assert.equal(shortKey({ ...made, concentration: { production: {} } }, 'production'), 'Production');
});
