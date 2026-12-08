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
import { CLEAN, CLEAN_TITLE, COL_HEAD, JET_TITLE, NO_FIGURE, PRODUCT_PAGES, cleanShare, colName, figureText, shareText, slateLine, totalTitle } from '../src/lib/products.ts';
import { fmt } from '../src/lib/figureText.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const file = JSON.parse(read('../../data/commodities/products/refined-products.json'));
const b = file.demand;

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
  assert.equal(file.grouping, 'Atlas grouping');
  for (const k of b.cols.filter((x) => x !== 'total')) assert.ok(file.products.some((p) => p.k === k), `${k} is a product of the file`);
  assert.equal(file.products.find((p) => p.k === 'fueloil').g, 'dirty');
  assert.deepEqual(file.products.filter((p) => p.g === 'clean').map((p) => p.k).sort(), ['gasoil', 'gasoline', 'jet', 'naphtha']);
});

test('the sentence under the table is built from the block: the number of EIA series, no typed count', () => {
  const n = new Set(Object.entries(b.series).filter(([k]) => k !== 'total').flatMap(([, ks]) => ks)).size;
  const words = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
  assert.equal(slateLine(b), `The ${words[n]} EIA product series add up to total oil demand, all liquids. EIA does not say what 'other' holds.`);
  const fewer = { ...b, series: { ...b.series, other: [] } };
  assert.notEqual(slateLine(fewer), slateLine(b));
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
