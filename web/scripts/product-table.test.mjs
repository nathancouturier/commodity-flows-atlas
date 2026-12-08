/**
 * The table "Products by country" of the Refined products page: the pure module src/lib/products.ts against the real file
 * (data/commodities/products/refined-products.json). Every expected figure is recomputed here from the rows of the file with this test's own
 * arithmetic; nothing is typed: the countries, the years and the figures come from the file.
 *
 *     node --test web/scripts/product-table.test.mjs
 *
 * Mutations each test catches: a share with LPG (or "other") in the denominator or the numerator; a missing product printed as 0; a world row that
 * is a share of the rows; PRODUCT_PAGES with the LPG page (or any page other than the Refined products one); a request made before the page is
 * checked against PRODUCT_PAGES.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import os from 'node:os';
import { build } from 'esbuild';
import { CLEAN, CLEAN_TITLE, COL_HEAD, JET_TITLE, NARROW_LINE, NO_FIGURE, PRODUCT_PAGES, cleanShare, colName, csvTitle, figureText, shareText, slateLine, totalTitle } from '../src/lib/products.ts';
import { fmt } from '../src/lib/figureText.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const web = path.resolve(here, '..');
const root = path.resolve(web, '..');
const file = JSON.parse(read('../../data/commodities/products/refined-products.json'));
const b = file.demand;

// blockCsv.ts bundled with esbuild (a dependency of vite) into a temporary folder, as lane-csv.test.mjs does for the lane table
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'product-csv-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'block-csv.mjs');
await build({
  stdin: { contents: "export { productsCsv } from './lib/blockCsv.ts'; export { sources } from './lib/data.ts';", resolveDir: path.join(web, 'src'), loader: 'ts' },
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
const { productsCsv, sources } = await import(out);
const registry = JSON.parse(fs.readFileSync(path.join(root, 'data/sources.json'), 'utf8'));
sources.value = Object.fromEntries(registry.map((x) => [x.id, x]));

/** A CSV text read back into records (quoted cells, doubled quotes, CRLF). */
function parseCsv(text) {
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
  return rows.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i]])));
}

test('the file has a demand block with the world and rows that carry every column', () => {
  assert.ok(b && b.rows.length > 0);
  assert.ok(b.cols.includes('total'));
  for (const r of [{ c: 'WLD', v: b.world }, ...b.rows]) for (const k of b.cols) assert.ok(k in r.v, `${r.c} has ${k}`);
});

test('the clean share of a row is (gasoline + jet + gas oil) over those and fuel oil, in per cent, for every row of the file', () => {
  for (const r of [{ c: 'WLD', v: b.world }, ...b.rows]) {
    const v = r.v;
    const own = ((v.gasoline + v.jet + v.gasoil) / (v.gasoline + v.jet + v.gasoil + v.fueloil)) * 100;
    assert.ok(Math.abs(cleanShare(v) - own) < 1e-9, `${r.c}: ${cleanShare(v)} against ${own}`);
    assert.ok(cleanShare(v) >= 0 && cleanShare(v) <= 100);
  }
});

test('the share of a row never includes LPG or other products (mutation: LPG in the denominator)', () => {
  const v = b.rows[0].v;
  const base = cleanShare(v);
  assert.equal(cleanShare({ ...v, lpg: v.lpg * 10 + 1000 }), base);
  assert.equal(cleanShare({ ...v, other: v.other * 10 + 1000 }), base);
  assert.equal(cleanShare({ ...v, total: v.total * 3 }), base, 'the total is not a term either');
  assert.deepEqual(CLEAN, ['gasoline', 'jet', 'gasoil']);
  // naphtha is not a column of the table and is not counted
  assert.ok(!b.cols.includes('naphtha'));
  assert.equal(cleanShare({ ...v, naphtha: 99999 }), base);
});

test('a share needs its four terms: a missing one gives null, never a share of three; a zero denominator gives null', () => {
  const v = b.rows[0].v;
  for (const k of ['gasoline', 'jet', 'gasoil', 'fueloil']) {
    assert.equal(cleanShare({ ...v, [k]: null }), null, k);
    const without = { ...v };
    delete without[k];
    assert.equal(cleanShare(without), null, `${k} absent`);
  }
  assert.equal(cleanShare({ gasoline: 0, jet: 0, gasoil: 0, fueloil: 0 }), null);
  assert.equal(cleanShare({ gasoline: 0, jet: 0, gasoil: 0, fueloil: 5 }), 0, 'all dirty is a share of 0, not "no figure"');
  assert.equal(cleanShare({ gasoline: 5, jet: 0, gasoil: 0, fueloil: 0 }), 100);
});

test('a country with a missing product prints "no figure", never 0 (mutation: printing 0)', () => {
  assert.equal(NO_FIGURE, 'no figure');
  assert.equal(figureText(null, fmt), 'no figure');
  assert.equal(figureText(undefined, fmt), 'no figure');
  assert.notEqual(figureText(null, fmt), fmt(0));
  assert.notEqual(figureText(null, fmt), '');
  const v = b.rows[0].v;
  assert.equal(figureText(v.gasoline, fmt), fmt(v.gasoline));
  assert.equal(shareText(null), 'no figure');
  assert.equal(shareText(72.46), '72.5%');
  assert.equal(shareText(0), '0.0%', 'a real zero stays a zero');
});

test('the Total cell lists every figure of the row, so that a column hidden on a narrow screen is still read', () => {
  const v = b.rows[0].v;
  const t = totalTitle(v, b.cols, file.products, b.u, fmt);
  for (const k of b.cols) assert.ok(t.includes(`${colName(k, file.products)} ${fmt(v[k])}`), k);
  assert.ok(t.endsWith(b.u));
  const gap = totalTitle({ ...v, jet: null }, b.cols, file.products, b.u, fmt);
  assert.ok(gap.includes(`${colName('jet', file.products)} no figure`));
  assert.equal(b.cols.length, 7, 'six products and the total');
});

test('the words of the table: the share is the atlas grouping, the jet column says EIA gives two series, every column has a head', () => {
  assert.match(CLEAN_TITLE, /Atlas grouping/);
  assert.match(CLEAN_TITLE, /naphtha, LPG and other products are not counted/);
  assert.match(JET_TITLE, /two series added; a country that reports one only shows that one/);
  for (const k of b.cols) assert.ok(COL_HEAD[k], k);
  // the head of the jet column says it holds kerosene too: EIA's jet fuel alone (7.3 mb/d in the page's first note) is a smaller figure
  assert.equal(COL_HEAD.jet, 'Jet/kero');
  assert.equal(colName('jet', file.products), 'Jet fuel and kerosene');
  assert.equal(file.grouping, 'Atlas grouping');
  for (const k of b.cols.filter((x) => x !== 'total')) assert.ok(file.products.some((p) => p.k === k), `${k} is a product of the file`);
  assert.equal(file.products.find((p) => p.k === 'fueloil').g, 'dirty');
  assert.deepEqual(file.products.filter((p) => p.g === 'clean').map((p) => p.k).sort(), ['gasoil', 'gasoline', 'jet', 'naphtha']);
});

// the words that give the base of the "Clean" column, typed here (not read back from the function)
const BASE_WORDS =
  'Clean is gasoline, jet fuel and kerosene, and gas oil and diesel as a share of those and fuel oil; LPG, other products and naphtha (EIA has no series for it) are not in it (Atlas grouping).';

test('the sentence under the table is built from the block: the number of EIA series, no typed count, and the base of the clean share in words', () => {
  const n = new Set(Object.entries(b.series).filter(([k]) => k !== 'total').flatMap(([, ks]) => ks)).size;
  const words = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
  assert.equal(slateLine(b), `The ${words[n]} EIA product series add up to total oil demand, all liquids. ${BASE_WORDS}`);
  const fewer = { ...b, series: { ...b.series, other: [] } };
  assert.notEqual(slateLine(fewer), slateLine(b));
});

test("the base of the clean share is visible text under the table, once, and what EIA does not say about 'other' is said once in the block", () => {
  const line = slateLine(b);
  assert.ok(line.includes('as a share of those and fuel oil'));
  assert.ok(line.includes('naphtha (EIA has no series for it)'));
  assert.equal(line.split('as a share of those and fuel oil').length, 2, 'said once');
  const text = `${b.n} ${line}`;
  assert.equal(text.split("EIA does not say what 'other' holds").length - 1, 1, "the words about 'other' stand once in the note and the sentence of the block");
  assert.match(b.n, /EIA does not say what 'other' holds/);
});

test('the narrow screens, where LPG and Other are hidden, get a line that says they are in the total and in the CSV', () => {
  assert.equal(NARROW_LINE, 'LPG and other products are in the total and in the CSV file.');
  const src = read('../src/components/ProductBalance.tsx');
  assert.match(src, /<div class="muted small prp-note prp-narrow">\{NARROW_LINE\}<\/div>/);
  const css = read('../src/styles/products.css');
  assert.match(css, /\.prp-narrow \{\s*display: none;/);
  assert.match(css, /@media \(max-width: 430px\) \{[\s\S]*\.prp-narrow \{\s*display: block;/);
});

test('the grid of a row: six product columns, the total and the share wide enough for the widest bold figure of the World row plus a gap (measured in a browser at 36 px and 42 px)', () => {
  const css = read('../src/styles/products.css');
  const row = css.match(/\.prp-row \{[^}]*grid-template-columns:\s*([^;]+);/)[1];
  assert.equal(row, 'minmax(0, 1fr) 36px 30px 36px 30px 36px 36px 42px 35px');
  const phone = css.match(/@media \(max-width: 430px\) \{\s*\.prp-row \{[^}]*grid-template-columns:\s*([^;]+);/)[1];
  assert.equal(phone, 'minmax(0, 1fr) repeat(4, 41px) 48px 40px');
  // the name column takes what is left and never an ellipsis
  assert.doesNotMatch(css, /text-overflow:\s*ellipsis/);
  // the heads are written as the neighbouring blocks write theirs (energy-monthly.css .mo-head)
  assert.match(css, /\.prp-head \{[^}]*text-transform: uppercase;[^}]*letter-spacing: 0\.02em;/);
});

test('the CSV button says what the file holds, not "every figure"', () => {
  const t = csvTitle(b);
  assert.doesNotMatch(t, /every figure/i);
  assert.match(t, /^The six product figures and the total of each row, with source and licence, as a CSV file$/);
  assert.equal(b.cols.filter((k) => k !== 'total').length, 6);
  const src = read('../src/components/ProductBalance.tsx');
  assert.match(src, /title=\{csvTitle\(b\)\}/);
  assert.doesNotMatch(src, /Every figure/);
});

test('the CSV of the table: the jet rows carry the note of the two series, the World row carries the table\'s note, no clean share is added', () => {
  const { name, text } = productsCsv('Refined products', 'Demand by product', b, file.products);
  assert.match(name, /^commodity-flows-atlas-refined-products-demand-by-product-\d{4}\.csv$/);
  const records = parseCsv(text);
  assert.equal(records.length, (b.rows.length + 1) * b.cols.length, 'one line per row and column, no clean share');
  const jet = records.filter((r) => r.product === colName('jet', file.products));
  assert.equal(jet.length, b.rows.length + 1);
  for (const r of jet) assert.ok(r.note.includes(JET_TITLE), `${r.name}: ${r.note}`);
  for (const r of records.filter((x) => x.product !== colName('jet', file.products) && x.code !== 'WLD')) assert.ok(!r.note.includes(JET_TITLE), `${r.name} ${r.product}`);
  for (const r of records.filter((x) => x.code === 'WLD')) assert.ok(r.note.includes(b.n), `World ${r.product}`);
  for (const r of records.filter((x) => x.code !== 'WLD')) assert.ok(!r.note.includes(b.n), r.name);
  assert.ok(!records.some((r) => /clean/i.test(r.product)));
  // a figure EIA does not give for a country keeps its note, with the jet note after it
  const gap = structuredClone(b);
  gap.rows[0].v.jet = null;
  const g = parseCsv(productsCsv('Refined products', 'Demand by product', gap, file.products).text).find((r) => r.code === gap.rows[0].c && r.product === colName('jet', file.products));
  assert.equal(g.value, '');
  assert.ok(g.note.startsWith('no figure in the EIA file') && g.note.includes(JET_TITLE));
});

test('only the Refined products page has a products file (mutation: PRODUCT_PAGES with the LPG page)', () => {
  assert.deepEqual([...PRODUCT_PAGES], ['refined-products']);
  assert.ok(!PRODUCT_PAGES.has('lpg') && !PRODUCT_PAGES.has('crude-oil'));
  const dir = path.join(here, '../../data/commodities/products');
  const files = fs.readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5));
  for (const id of files) assert.ok(PRODUCT_PAGES.has(id), `${id} has a file and a page`);
  for (const id of PRODUCT_PAGES) assert.ok(files.includes(id), `${id} is a page of the set and has a file`);
});

test('the block asks for its file only after the page is checked, imports nothing of EnergyMonthly and stores nothing', () => {
  const src = read('../src/components/ProductBalance.tsx');
  assert.match(src, /PRODUCT_PAGES\.has\(id\) \? loadOptional/);
  assert.doesNotMatch(src, /from '\.\/EnergyMonthly'/);
  assert.doesNotMatch(src, /localStorage|sessionStorage|indexedDB|location\.hash/);
});

test('the role of a country name is on the cell, the button is inside it, and the head of the share says in its accessible name what its title says', () => {
  const src = read('../src/components/ProductBalance.tsx');
  assert.doesNotMatch(src, /<button[^>]*role="rowheader"/);
  assert.match(src, /<span class="prp-name" role="rowheader" title=\{l\.name\}>\s*\{l\.c && isCountry\(l\.c\) \? \(\s*<button class="prp-link"/);
  assert.match(src, /title=\{CLEAN_TITLE\} aria-label=\{CLEAN_TITLE\}/);
});
