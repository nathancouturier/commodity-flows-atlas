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
import { CURRENCIES, MAX_UNIT_PAIRS, ccyFromParam, parsePriceParams, unitsFromParam, unitsToParam, writePriceParams } from '../src/lib/priceHash.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, '..', rel), 'utf8');
const parse = (q) => parsePriceParams(new URLSearchParams(q));
const view = (o = {}) => ({ range: null, date: null, index: false, real: false, log: false, avg: false, units: {}, ccy: null, ...o });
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
  assert.equal(s.index || s.real || s.log || s.avg, false);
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
  assert.equal(write(['copper-m'], view({ avg: true })).get('pf'), 'a');
  assert.equal(write(['copper-m'], view({ avg: true, log: true })).get('pf'), 'la', 'the average comes after the log scale');
  assert.equal(write(['copper-m'], view({ avg: true, log: true, real: true, index: true })).get('pf'), 'irla');
  assert.equal(write(['copper-m'], view({ avg: true, index: true })).get('pf'), 'ia');
});

test('pf=a is the 12-month average, alone and with the other flags; an unknown flag next to it is ignored', () => {
  assert.equal(parse('p=copper-m&pf=a').avg, true);
  assert.equal(parse('p=copper-m&pf=ila').avg, true);
  const s = parse('p=copper-m&pf=ila');
  assert.deepEqual({ index: s.index, real: s.real, log: s.log, avg: s.avg }, { index: true, real: false, log: true, avg: true });
  assert.equal(parse('p=copper-m&pf=il').avg, false);
  assert.equal(parse('p=copper-m').avg, false, 'no pf, no average');
  assert.equal(parse('p=copper-m&pf=zqa').avg, true, 'a known flag next to unknown ones still counts');
  assert.equal(parse('p=copper-m&pf=zq').avg, false);
  // read, written back, read again, for every set of the four flags
  for (const set of [[], ['index'], ['avg'], ['log', 'avg'], ['index', 'log', 'avg'], ['index', 'real', 'log', 'avg']]) {
    const flags = Object.fromEntries(set.map((k) => [k, true]));
    const back = parsePriceParams(write(['hh-m'], view(flags)));
    assert.deepEqual({ index: back.index, real: back.real, log: back.log, avg: back.avg }, { index: !!flags.index, real: !!flags.real, log: !!flags.log, avg: !!flags.avg });
  }
  // the address as it was: pf=a and pf=ila come back as written
  for (const pf of ['a', 'ila', 'la', 'ia']) {
    const st = parse(`p=hh-m&pf=${pf}`);
    assert.equal(write(['hh-m'], view({ index: st.index, real: st.real, log: st.log, avg: st.avg })).get('pf'), pf);
  }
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

test('pu: the unit of a series, `<series>.<unit>`, read and written back as it was given', () => {
  assert.deepEqual(parse('p=copper-m&pu=copper-m.lb').units, { 'copper-m': 'lb' });
  assert.deepEqual(parse('p=copper-m,brent-m&pu=copper-m.lb,brent-m.t').units, { 'copper-m': 'lb', 'brent-m': 't' });
  assert.deepEqual(parse('p=copper-m').units, {}, 'a link without pu is every series as published');
  assert.deepEqual(unitsFromParam(null), {});
  assert.deepEqual(unitsFromParam(''), {});
  // round trip, in the order of the chart, through the address as the store writes it
  for (const units of [{}, { 'copper-m': 'lb' }, { 'copper-m': 'lb', 'brent-m': 't' }, { 'brent-m': 't', 'gold-m': 'g', 'copper-m': 'lb' }]) {
    const series = ['copper-m', 'brent-m', 'gold-m'];
    const p = write(series, view({ units }));
    assert.deepEqual(parsePriceParams(p).units, units);
    assert.equal(p.get('pu'), unitsToParam(units, series) || null);
  }
  assert.equal(write(['copper-m', 'brent-m'], view({ units: { 'brent-m': 't', 'copper-m': 'lb' } })).get('pu'), 'copper-m.lb,brent-m.t', 'the order of the chart');
  assert.equal(write(['copper-m'], view()).get('pu'), null, 'nothing for the published units');
  assert.equal(write(['copper-m'], null).get('pu'), null);
  assert.deepEqual([...write(['copper-m'], view({ units: { 'copper-m': 'lb' }, index: true })).keys()], ['p', 'pf', 'pu']);
});

test('pu: a unit the series does not have is kept by the parser (the drawer checks it); a part that is not a pair is not', () => {
  assert.deepEqual(parse('p=copper-m&pu=copper-m.zz').units, { 'copper-m': 'zz' });
  assert.deepEqual(parse('p=copper-m&pu=copper-m').units, {}, 'no unit');
  assert.deepEqual(parse('p=copper-m&pu=copper-m.').units, {});
  assert.deepEqual(parse('p=copper-m&pu=.lb').units, {});
  assert.deepEqual(parse('p=copper-m&pu=copper-m.l-b').units, {}, 'a unit id is letters and digits');
  assert.deepEqual(parse('p=copper-m&pu=../x.lb,copper-m.lb').units, { 'copper-m': 'lb' });
  assert.deepEqual(parse('p=copper-m&pu=a.b.c').units, {}, 'a series id holds no dot');
  assert.deepEqual(parse('p=copper-m&pu=constructor.lb').units, { constructor: 'lb' }, 'an id that is a name of Object is an id');
});

test('pu: at most three pairs, and the writer writes only for a series that is in p, only once, only with a unit id', () => {
  assert.equal(MAX_UNIT_PAIRS, 3);
  assert.deepEqual(Object.keys(parse('p=a,b,c&pu=a.x,b.y,c.z,d.w').units), ['a', 'b', 'c']);
  assert.deepEqual(parse('p=a&pu=a.x,a.y').units, { a: 'y' }, 'the last word on a series');
  // a pu of a series not in p is dropped by the writer: the address never carries a unit for a series that is not charted
  assert.equal(write(['copper-m'], view({ units: { 'copper-m': 'lb', 'brent-m': 't' } })).get('pu'), 'copper-m.lb');
  assert.equal(write(['copper-m'], view({ units: { 'brent-m': 't' } })).get('pu'), null);
  assert.equal(unitsToParam({ a: 'x', b: 'y', c: 'z', d: 'w' }, ['a', 'b', 'c', 'd']), 'a.x,b.y,c.z');
  assert.equal(unitsToParam({ a: 'x' }, ['a', 'a']), 'a.x');
  assert.equal(unitsToParam({ a: 'not valid' }, ['a']), '');
  assert.equal(unitsToParam({}, ['a']), '');
  assert.equal(unitsToParam({ 'spread:a-b-m': 'x' }, ['spread:a-b-m']), 'spread:a-b-m.x', 'a colon in a series id stays');
});

test('pu is written as it reads: the store restores the colon and the comma in it as it does in p', () => {
  const store = read('src/lib/store.ts');
  const m = /\.replace\((\/\(\^\|&\)\(([a-z|]+)\)=\[\^&\]\*\/g), \(m\) => m\.replace\(\/%3A\/gi, ':'\)\.replace\(\/%2C\/gi, ','\)\)/.exec(store);
  assert.ok(m, 'the line of the store that restores the colon and the comma is there');
  const keys = m[2].split('|');
  for (const k of ['rf', 'p', 'pu']) assert.ok(keys.includes(k), `${k} is restored`);
  // run it on an address the writer wrote: the comma between two pairs reads as a comma
  const restore = new Function('h', `return h.replace(${m[1]}, (m) => m.replace(/%3A/gi, ':').replace(/%2C/gi, ','));`);
  const h = write(['copper-m', 'brent-m'], view({ units: { 'copper-m': 'lb', 'brent-m': 't' } })).toString();
  assert.ok(h.includes('pu=copper-m.lb%2Cbrent-m.t'), 'the URL encoder writes the comma as %2C');
  assert.ok(restore(h).includes('pu=copper-m.lb,brent-m.t'));
  assert.ok(restore(h).includes('p=copper-m,brent-m'));
});

test('the units are read and written by the module, not by the store', () => {
  const store = read('src/lib/store.ts');
  assert.ok(!/unitsFromParam|unitsToParam|'pu'/.test(store), 'store.ts calls parsePriceParams and writePriceParams only');
  assert.ok(/parsePriceParams\(p\)/.test(store));
});

test('pc: the currency of the prices is read back as written, only the six codes are taken, and it is written only when applied', () => {
  for (const c of CURRENCIES) {
    assert.equal(parse(`p=copper-m&pc=${c}`).ccy, c);
    const p = write(['copper-m'], view({ ccy: c }));
    assert.equal(p.get('pc'), c);
    assert.equal(parse(p.toString()).ccy, c, 'the address that was written reads back');
  }
  for (const bad of ['', 'usd', 'USD', 'eur', 'GBP', 'EUR,JPY', 'copper-m']) assert.equal(parse(`p=copper-m&pc=${bad}`).ccy, null, bad);
  assert.equal(parse('p=copper-m').ccy, null);
  assert.equal(ccyFromParam('EUR'), 'EUR');
  // nothing is written for a default (US dollars as published), nor for a code that is not offered
  assert.equal(write(['copper-m'], view()).has('pc'), false);
  assert.equal(write(['copper-m'], view({ ccy: 'GBP' })).has('pc'), false);
  assert.equal(write(['copper-m'], null).has('pc'), false);
  // with the other parts, after them and in a fixed place: the series, the period, the date, the flags, the units, the currency
  const all = write(['copper-m', 'brent-m'], view({ range: [Date.UTC(2010, 0, 1) / 1000, Date.UTC(2020, 0, 1) / 1000], date: '2008-03', index: true, units: { 'copper-m': 'lb' }, ccy: 'JPY' }));
  assert.deepEqual([...all.keys()], ['p', 'pr', 'pd', 'pf', 'pu', 'pc']);
  const back = parse(all.toString());
  assert.equal(back.ccy, 'JPY');
  assert.deepEqual(back.units, { 'copper-m': 'lb' });
  assert.equal(back.index, true);
});

test('the key that does not belong to the commodity: `pc` is not `c`, and a link with both reads each', () => {
  const p = new URLSearchParams('c=copper&p=copper-m&pc=EUR');
  assert.equal(p.get('c'), 'copper');
  assert.equal(parsePriceParams(p).ccy, 'EUR');
});
