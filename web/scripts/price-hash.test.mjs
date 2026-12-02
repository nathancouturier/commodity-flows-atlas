/**
 * The price explorer's part of the address (src/lib/priceHash.ts): `node web/scripts/price-hash.test.mjs`.
 * What a link carries is read back as written, an unknown part is ignored, and nothing is written for a default. A source test
 * keeps the files of the axis and of the address free of any browser storage.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { parsePriceParams, writePriceParams } from '../src/lib/priceHash.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, '..', rel), 'utf8');
const parse = (q) => parsePriceParams(new URLSearchParams(q));
const view = (o = {}) => ({ range: null, date: null, index: false, real: false, log: false, ...o });
const write = (series, v) => {
  const p = new URLSearchParams();
  writePriceParams(p, series, v);
  return p;
};

test('a link without p carries no drawer', () => {
  assert.equal(parse(''), null);
  assert.equal(parse('c=copper&y=2020'), null);
});

test('p opens the drawer with its series, at most three, ids only', () => {
  assert.deepEqual(parse('p=copper-m').series, ['copper-m']);
  assert.equal(parse('p=').series, undefined, 'an empty p opens the commodity\'s own series');
  assert.deepEqual(parse('p=a,b,c,d').series, ['a', 'b', 'c']);
  assert.deepEqual(parse('p=copper-m,not an id,brent-m').series, ['copper-m', 'brent-m']);
  assert.deepEqual(parse('p=spread:brent-wti-d').series, ['spread:brent-wti-d']);
  assert.deepEqual(parse('p=../x,copper-m').series, ['copper-m']);
});

test('the period, the date and the flags are read', () => {
  const s = parse('p=copper-m&pr=2010-01-01_2020-06-30&pd=2008-Q3&pf=il');
  assert.equal(s.range[1] - s.range[0], Date.UTC(2020, 5, 30) / 1000 - Date.UTC(2010, 0, 1) / 1000);
  assert.equal(s.date, '2008-Q3');
  assert.equal(s.index, true);
  assert.equal(s.real, false);
  assert.equal(s.log, true);
});

test('each flag alone', () => {
  for (const [pf, want] of [
    ['i', { index: true, real: false, log: false }],
    ['r', { index: false, real: true, log: false }],
    ['l', { index: false, real: false, log: true }],
    ['il', { index: true, real: false, log: true }],
    ['irl', { index: true, real: true, log: true }],
    ['', { index: false, real: false, log: false }],
  ]) {
    const s = parse(`p=copper-m&pf=${pf}`);
    assert.deepEqual({ index: s.index, real: s.real, log: s.log }, want, `pf=${pf}`);
  }
  assert.deepEqual({ ...parse('p=copper-m') }.log, false, 'no pf, no log');
});

test('an unknown flag, a malformed period and a malformed date are ignored', () => {
  const s = parse('p=copper-m&pf=zx&pr=2020-01-01_2010-01-01&pd=March');
  assert.equal(s.index || s.real || s.log, false);
  assert.equal(s.range, undefined, 'a period that ends before it starts');
  assert.equal(s.date, undefined);
  assert.equal(parse('p=copper-m&pr=2010_2020').range, undefined);
  assert.equal(parse('p=copper-m&pr=2010-13-45_2020-01-01').range?.length ?? 2, 2, 'reads as a day even when it is not one; the drawer clamps it');
  const t = parse('p=copper-m&pf=lq');
  assert.equal(t.log, true, 'a known flag next to an unknown one still counts');
});

test('the writer gives the flags in the order i, r, l and nothing when none is set', () => {
  assert.equal(write(['copper-m'], view()).get('pf'), null);
  assert.equal(write(['copper-m'], null).get('pf'), null);
  assert.equal(write(['copper-m'], view({ index: true })).get('pf'), 'i');
  assert.equal(write(['copper-m'], view({ real: true })).get('pf'), 'r');
  assert.equal(write(['copper-m'], view({ log: true })).get('pf'), 'l');
  assert.equal(write(['copper-m'], view({ log: true, index: true })).get('pf'), 'il');
  assert.equal(write(['copper-m'], view({ log: true, real: true, index: true })).get('pf'), 'irl');
});

test('what the writer writes, the parser reads back', () => {
  const t0 = Date.UTC(2012, 2, 5) / 1000;
  const t1 = Date.UTC(2021, 10, 30) / 1000;
  for (const flags of [{}, { index: true }, { real: true }, { log: true }, { index: true, log: true }, { index: true, real: true, log: true }]) {
    const v = view({ range: [t0, t1], date: '2008-03', ...flags });
    const back = parsePriceParams(write(['copper-m', 'brent-m'], v));
    assert.deepEqual(back.series, ['copper-m', 'brent-m']);
    assert.deepEqual(back.range, [t0, t1]);
    assert.equal(back.date, '2008-03');
    assert.equal(back.index, !!flags.index);
    assert.equal(back.real, !!flags.real);
    assert.equal(back.log, !!flags.log);
  }
  // only p when the drawer has settled on nothing else
  assert.deepEqual([...write(['wti-d'], view()).keys()], ['p']);
  assert.equal(write([], view()).get('p'), '', 'the commodity\'s own series');
});

test('the files of the log axis and of the address use no browser storage (the chart\'s colours are counted by palette.test.mjs)', () => {
  for (const f of ['src/lib/logAxis.ts', 'src/lib/priceHash.ts']) {
    const text = read(f);
    for (const word of ['localStorage', 'sessionStorage', 'indexedDB']) assert.ok(!text.includes(word), `${f} has ${word}`);
    assert.ok(!/^\s*import\s+(?!type\b)/m.test(text), `${f} imports only types, so that a test can load it`);
  }
});

test('store.ts calls the module and holds no copy of the address code', () => {
  const store = read('src/lib/store.ts');
  assert.ok(store.includes("from './priceHash'"));
  assert.ok(/export type \{ PriceDrawerState, PriceView \} from '\.\/priceHash'/.test(store));
  assert.ok(/parsePriceParams\(p\)/.test(store) && /writePriceParams\(p, priceSeries\.value, priceView\.value\)/.test(store));
  for (const gone of ['SERIES_ID', 'ISO_DAY', 'toSec', 'isoDay', "p.set('pf'", "p.set('pr'"]) assert.ok(!store.includes(gone), `store.ts still has ${gone}`);
});
