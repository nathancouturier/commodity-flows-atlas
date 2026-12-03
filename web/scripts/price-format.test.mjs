/**
 * How a price is printed (src/lib/priceFormat.ts): `node web/scripts/price-format.test.mjs`.
 * A monthly or daily series is printed with the decimals its file holds (`dp`), an annual one with the decimals of the value itself, a series
 * without `dp` as a price, a negative number with U+2212. The values and the number of decimals are read from the series files and counted by a
 * loop of this test's own: no price is typed here (a weekly run may rewrite the last value, not the shape of a file).
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { fixedDecimals, fmtPrice, fmtSeriesValue } from '../src/lib/priceFormat.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const series = (id) => JSON.parse(read(`../../data/prices/${id}.json`));
const MINUS = '−';

/** the decimals of a number: the digits after the point once it is rounded to nine places */
const decimals = (v) => (v.toFixed(9).replace(/0+$/, '').split('.')[1] ?? '').length;
/** the decimals a file publishes (the largest of its values), or null above three: what the builder writes as `dp` */
function published(values) {
  const top = Math.max(...values.filter((v) => v != null).map(decimals));
  return top <= 3 ? top : null;
}
const lastOf = (values) => values.filter((v) => v != null).at(-1);
/** a value written with `dec` decimals and thousands grouped, by plain string work */
function written(v, dec) {
  const [int, frac] = Math.abs(v).toFixed(dec).split('.');
  return `${v < 0 ? MINUS : ''}${int.replace(/\B(?=(\d{3})+$)/g, ',')}${frac ? `.${frac}` : ''}`;
}
/** the meta the site holds for a series: its frequency and the `dp` the builder derives from its file */
function metaOf(id) {
  const doc = series(id);
  const dp = published(doc.v);
  return { doc, dp, m: { freq: doc.freq, ...(dp == null ? {} : { dp }) } };
}

// An example is chosen by a property, from the index in its order, and what is asserted is that the page prints what its file gives: the weekly and
// monthly jobs rewrite the values and the decimals of the series, never the rule. With no series of the property the test is skipped, not failed.
const index = JSON.parse(read('../../data/prices/index.json'));
const cache = new Map();
const info = (id) => {
  if (!cache.has(id)) cache.set(id, metaOf(id));
  return cache.get(id);
};
function pick(want) {
  for (const e of index) {
    if (e.hidden) continue;
    const i = info(e.id);
    if (want(e, i)) return { id: e.id, ...i };
  }
  return null;
}
const numbers = (doc) => doc.v.filter((x) => x != null);

test('a daily series with more decimals than the price format gives is printed with all those its file holds', (t) => {
  const pickedS = pick((e, i) => e.freq === 'D' && i.dp > 2 && numbers(i.doc).some((x) => x >= 1 && decimals(x) === i.dp));
  if (!pickedS) return t.skip('no daily series publishes more than two decimals');
  const { doc, dp, m } = pickedS;
  const v = lastOf(doc.v);
  const out = fmtSeriesValue(m, v);
  assert.equal(out, written(v, dp));
  assert.equal(out.split('.')[1].length, dp);
  // from 1 up the price format gives two decimals: a quote of the file with more loses its last digit there and keeps it here
  const above = doc.v.find((x) => x != null && x >= 1 && decimals(x) === dp);
  assert.equal(fmtSeriesValue(m, above), written(above, dp));
  assert.notEqual(fmtSeriesValue(m, above), fmtPrice(above));
});

test('a monthly series of whole numbers is printed with none: no ".00"', (t) => {
  const picked = pick((e, i) => e.freq === 'M' && i.dp === 0 && Math.abs(lastOf(i.doc.v)) >= 1 && Math.abs(lastOf(i.doc.v)) < 10000);
  if (!picked) return t.skip('no monthly series of whole numbers below 10,000');
  const { doc, m } = picked;
  const v = lastOf(doc.v);
  const out = fmtSeriesValue(m, v);
  assert.equal(out, written(v, 0));
  assert.ok(!out.includes('.'));
  assert.ok(fmtPrice(v).endsWith('.00'), 'the price format would have added two decimals');
});

test('a monthly series of two decimals keeps two, not the three the price format gives below 1', (t) => {
  const picked = pick((e, i) => e.freq === 'M' && i.dp === 2 && numbers(i.doc).some((x) => Math.abs(x) < 1));
  if (!picked) return t.skip('no monthly series of two decimals holds a value below 1');
  const { doc, dp, m } = picked;
  const v = lastOf(doc.v);
  assert.equal(fmtSeriesValue(m, v), written(v, dp));
  assert.equal(fmtSeriesValue(m, v).split('.')[1].length, dp);
  const below = doc.v.find((x) => x != null && Math.abs(x) < 1);
  assert.equal(fmtSeriesValue(m, below).split('.')[1].length, dp, 'below 1 as well');
  assert.equal(fmtPrice(below).split('.')[1].length, 3, 'the price format, which the series without dp keep, gives three there');
});

test('a negative price is written with the true minus sign, in a series and in a price', (t) => {
  const picked = pick((e, i) => i.dp != null && numbers(i.doc).some((x) => x < 0));
  if (!picked) return t.skip('no series of the index has gone below zero');
  const { doc, dp, m } = picked;
  const lo = Math.min(...numbers(doc));
  const out = fmtSeriesValue(m, lo);
  assert.equal(out, written(lo, dp));
  assert.ok(out.startsWith(MINUS) && !out.includes('-'));
  assert.ok(fmtPrice(lo).startsWith(MINUS) && !fmtPrice(lo).includes('-'));
  assert.equal(fmtPrice(-12345.6), `${MINUS}12,346`);
  assert.equal(fixedDecimals(1)(-0.5), `${MINUS}0.5`);
  assert.equal(fmtPrice(5), '5.00');
});

test('an annual series keeps the rule of the value itself: a stored x.0 has no decimals and a value with two keeps two', (t) => {
  const picked = pick((e, i) => e.freq === 'A' && numbers(i.doc).some((x) => decimals(x) === 0) && numbers(i.doc).some((x) => decimals(x) === 2));
  if (!picked) return t.skip('no annual series holds both a whole value and a value of two decimals');
  const { doc } = picked;
  const whole = doc.v.find((x) => x != null && decimals(x) === 0);
  const two = doc.v.find((x) => x != null && decimals(x) === 2);
  // with no dp, and with a dp that would invent decimals (what the builder writes for the file is its largest count)
  for (const m of [{ freq: 'A' }, { freq: 'A', dp: published(doc.v) }, { freq: 'A', dp: 3 }]) {
    assert.equal(fmtSeriesValue(m, whole), written(whole, 0), JSON.stringify(m));
    assert.equal(fmtSeriesValue(m, two), written(two, 2), JSON.stringify(m));
  }
  // every value of every annual file: the decimals of the value
  for (const f of fs.readdirSync(path.join(here, '../../data/prices'))) {
    if (!f.endsWith('-a.json')) continue;
    const d = JSON.parse(read(`../../data/prices/${f}`));
    if (d.freq !== 'A') continue;
    for (const v of d.v) if (v != null) assert.equal(fmtSeriesValue({ freq: 'A', dp: 2 }, v), written(v, Math.min(6, decimals(v))), `${f}: ${v}`);
  }
});

test('a series with no dp is printed as a price is: its file holds more than three decimals and none is published', (t) => {
  const picked = pick((e, i) => i.dp == null && numbers(i.doc).length > 0);
  if (!picked) return t.skip('no series holds more than three decimals');
  const { doc, dp, m } = picked;
  assert.equal(dp, null, 'the file holds more than three decimals');
  assert.ok(!('dp' in m));
  for (const v of doc.v) if (v != null) assert.equal(fmtSeriesValue(m, v), fmtPrice(v));
  for (const f of ['D', 'M']) for (const v of [0.25, 1.125, 2048, -7.5, 20480.5]) assert.equal(fmtSeriesValue({ freq: f }, v), fmtPrice(v));
});

test('every monthly and daily series of the index is printed with exactly its own decimals', () => {
  const idx = JSON.parse(read('../../data/prices/index.json'));
  let seen = 0;
  for (const e of idx) {
    if (e.freq === 'A') continue;
    const { doc, dp, m } = metaOf(e.id);
    if (dp == null) continue;
    for (const v of [lastOf(doc.v), Math.min(...doc.v.filter((x) => x != null))]) {
      const out = fmtSeriesValue(m, v);
      assert.equal(out, written(v, dp), `${e.id}: ${v}`);
      assert.equal((out.split('.')[1] ?? '').length, dp);
    }
    seen++;
  }
  assert.ok(seen > 10);
});

test('the price format is as it was, with the true minus: two decimals, three below 1, none from 10,000', () => {
  const old = (v) => {
    const a = Math.abs(v);
    const dec = a >= 10000 ? 0 : a < 1 ? 3 : 2;
    return new Intl.NumberFormat('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }).format(v);
  };
  for (const v of [0, 0.5, 0.999, 0.0004, 1, 9.995, 10, 1234.5, 9999.99, 10000, 123456.789]) {
    assert.equal(fmtPrice(v), old(v), String(v));
    assert.equal(fmtPrice(-v), old(-v).replace('-', MINUS), String(-v));
  }
  for (const bad of [null, undefined, NaN]) {
    assert.equal(fmtPrice(bad), '—');
    assert.equal(fmtSeriesValue({ freq: 'M', dp: 2 }, bad), '—');
    assert.equal(fmtSeriesValue({ freq: 'A' }, bad), '—');
  }
});

test('a dp that is not an integer from 0 to 3 is not used: the series is printed as a price', () => {
  for (const dp of [4, -1, 1.5, Number.NaN, 100]) assert.equal(fmtSeriesValue({ freq: 'M', dp }, 1234.5), fmtPrice(1234.5), String(dp));
  assert.equal(fmtSeriesValue({ freq: 'D', dp: 0 }, 1234.5), '1,235');
  assert.equal(fmtSeriesValue({ freq: 'M', dp: 3 }, 12345.6789), '12,345.679', 'a dp is kept from 10,000 up: that is what the file publishes');
});

test('the module is pure, and every price the site prints goes through it', () => {
  const src = read('../src/lib/priceFormat.ts');
  assert.doesNotMatch(src, /^import /m, 'no import, so that a test loads it as it is');
  assert.doesNotMatch(src, /localStorage|sessionStorage|indexedDB/);
  const prices = read('../src/lib/prices.ts');
  assert.match(prices, /import \{ fmtPrice, fmtSeriesValue \} from '\.\/priceFormat';/);
  assert.match(prices, /export \{ fmtPrice, fmtSeriesValue \};/);
  assert.doesNotMatch(prices, /new Intl\.NumberFormat/, 'the formats are in priceFormat.ts');
  // a difference takes the larger dp of its two legs, a ratio none
  assert.match(prices, /dp: d\.kind === 'diff' && a\.dp != null && b\.dp != null \? Math\.max\(a\.dp, b\.dp\) : undefined/);
  // fmtPrice is called by nothing else than the module that defines it: a value of a series goes through fmtSeriesValue
  const walk = (dir) => fs.readdirSync(path.join(here, dir), { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(`${dir}/${e.name}`) : [`${dir}/${e.name}`]));
  for (const f of walk('../src')) {
    if (!/\.tsx?$/.test(f) || f.endsWith('lib/priceFormat.ts')) continue;
    assert.doesNotMatch(read(f), /\bfmtPrice\(/, `${f} prints a price with fmtPrice`);
  }
  const board = read('../src/components/PriceBoard.tsx');
  assert.equal((board.match(/fmtSeriesValue\(m, /g) ?? []).length, 3, 'the last value and the two ends of the 52-week range');
  assert.match(read('../src/components/views/FreightNowView.tsx'), /price: \(v\) => fmtSeriesValue\(m, v\)/);
  const events = read('../src/components/EventPrices.tsx');
  assert.match(events, /rowPrice\(r\.s\.meta, \[/);
  assert.match(events, /if \(m\.freq !== 'A' && m\.dp != null\) return \(v\) => fmtSeriesValue\(m, v\);/);
  const drawer = read('../src/components/PriceDrawer.tsx');
  assert.equal((drawer.match(/fmtSeriesValue\(d\.meta, st\.avg\)/g) ?? []).length, 2, 'the average of a month and of a longer period');
  assert.match(drawer, /low \$\{fmtSeriesValue\(d\.meta, st\.min\.v\)\}.*high \$\{fmtSeriesValue\(d\.meta, st\.max\.v\)\}/);
  assert.equal(read('../src/types.ts').includes('dp?: number;'), true);
});
