/**
 * Prices in another currency (src/lib/priceUnits.ts, the digits of src/lib/priceFormat.ts, the address of src/lib/priceHash.ts):
 * `node web/scripts/price-fx.test.mjs`.
 * Reads data/price-tools/fx-monthly.json (the ECB's monthly average rates, five significant digits), the price index and the series files.
 * Every figure expected here is worked out from those files by a loop of this test's own, with its own month arithmetic: no price, no rate and
 * no month is typed. Source tests keep the rates out of the first page load, the CSV on the published values, and the ECB named on every
 * converted line.
 *
 * The file holds five significant digits, so a rate in it is within 5e-5 (relative) of the mean it was written from, and a quotient of two of
 * them within 1e-4: that is the tolerance wherever a converted value is compared with the full-precision means of the cache
 * (pipeline/cache/fx/ecb-monthly.json).
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { altsOf, convertCurrency, convertUnit, convLine, convTitle, currencyEligible, firstRateMonth, fxClosingLine, fxPeriod, fxSectionText, monthLabel, perDollar, rateAt, rateNote, SIG_FIXED } from '../src/lib/priceUnits.ts';
import { CURRENCIES, ccyFromParam, parsePriceParams, writePriceParams } from '../src/lib/priceHash.ts';
import { fmtSeriesValue } from '../src/lib/priceFormat.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const json = (rel) => JSON.parse(read(rel));
const fx = json('../../data/price-tools/fx-monthly.json');
const cache = json('../../pipeline/cache/fx/ecb-monthly.json');
const units = json('../../data/price-tools/units.json');
const index = json('../../data/prices/index.json');
const byId = new Map(index.map((m) => [m.id, m]));

// ---- the test's own month arithmetic: a month is year * 12 + month (0 to 11)
const monthNo = (ym) => Number(ym.slice(0, 4)) * 12 + Number(ym.slice(5, 7)) - 1;
const ymOf = (n) => `${Math.floor(n / 12)}-${String((n % 12) + 1).padStart(2, '0')}`;
const stamp = (n) => Date.UTC(Math.floor(n / 12), n % 12, 1) / 1000;
const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const wordsOf = (n) => `${MONTH_NAMES[n % 12]} ${Math.floor(n / 12)}`;
const first = monthNo(fx.start);
const last = monthNo(fx.to);
const slot = (n) => n - first;
/** the entry of the file for a month, or null */
const entry = (code, n) => (n < first || n > last ? null : code === 'EUR' ? 1 : fx.ccy[code][slot(n)]);
const firstNonNull = (code) => (code === 'EUR' ? first : first + fx.ccy[code].findIndex((v) => v != null));

/** the decimals of a number: the digits after the point once it is rounded to nine places */
const decimals = (v) => (v.toFixed(9).replace(/0+$/, '').split('.')[1] ?? '').length;
const published = (values) => {
  const top = Math.max(...values.filter((v) => v != null).map(decimals));
  return top <= 3 ? top : null;
};
/** a series as the drawer holds it after loading: its meta (with the `dp` its file gives) and its months from the file */
function loaded(id) {
  const doc = json(`../../data/prices/${id}.json`);
  const meta = { ...byId.get(id) };
  delete meta.dp;
  const dp = published(doc.v);
  if (dp != null) meta.dp = dp;
  const n0 = monthNo(doc.start ?? meta.start);
  return { meta, x: doc.v.map((_, i) => stamp(n0 + i)), v: doc.v };
}
const monthlyUsd = index.filter((m) => !m.hidden && m.freq === 'M' && m.unit.startsWith('USD/'));
const sig4 = (text) => {
  const [int, frac = ''] = text.replace(/[,−-]/g, '').split('.');
  const all = (int + frac).replace(/^0+/, '');
  return frac ? all.length : all.replace(/0+$/, '').length;
};

test('the file holds the euro as its base and the currencies the drawer offers, every array as long as its months', () => {
  assert.equal(fx.base, 'EUR');
  assert.equal(fx.ccy.USD.length, last - first + 1);
  for (const c of CURRENCIES) assert.ok(c === fx.base || fx.ccy[c], `${c} is in the file`);
  for (const [code, a] of Object.entries(fx.ccy)) assert.equal(a.length, last - first + 1, code);
  assert.equal(CURRENCIES.length, new Set(CURRENCIES).size);
  assert.ok(!CURRENCIES.includes('USD'), 'US dollars are the published currency, not a choice');
});

test('rateAt reads the month of a date: the euro is 1, another currency is its entry, and outside the file or where the array holds null there is none', () => {
  const mid = first + Math.floor((last - first) / 2);
  for (const code of ['EUR', 'JPY', 'USD', 'BRL']) {
    for (const day of [0, 14, 27]) assert.equal(rateAt(fx, code, stamp(mid) + day * 86400), entry(code, mid), `${code} on day ${day + 1}`);
    assert.equal(rateAt(fx, code, stamp(last)), entry(code, last), `${code} in the last month`);
    assert.equal(rateAt(fx, code, stamp(first)), entry(code, first), `${code} in the first month`);
  }
  assert.equal(rateAt(fx, 'EUR', stamp(mid)), 1);
  assert.equal(rateAt(fx, 'JPY', stamp(first - 1)), null, 'the month before the file');
  assert.equal(rateAt(fx, 'EUR', stamp(first - 1)), null, 'the euro has no rate before the file either');
  assert.equal(rateAt(fx, 'JPY', stamp(last + 1)), null, 'the month after `to`');
  assert.equal(rateAt(fx, 'EUR', stamp(last + 1)), null);
  assert.equal(rateAt(fx, 'JPY', stamp(last + 1) + 5 * 86400), null, 'a few days into the month after `to`');
  assert.equal(rateAt(fx, 'XXX', stamp(mid)), null, 'a currency the file does not hold');
  // a currency starts later than the file: null before its first month, its entry from then on
  const late = CURRENCIES.filter((c) => c !== 'EUR' && firstNonNull(c) > first);
  assert.ok(late.length > 0, 'the file has a currency that starts after the first month');
  for (const c of late) {
    const f = firstNonNull(c);
    assert.equal(rateAt(fx, c, stamp(f - 1)), null, `${c} the month before its first`);
    assert.equal(rateAt(fx, c, stamp(f)), entry(c, f), `${c} in its first month`);
    assert.ok(entry(c, f) > 0);
  }
});

test('the rate of a currency other than the euro is the quotient of the two monthly means, each against the euro', () => {
  const months = [first + 1, first + Math.floor((last - first) / 2), last];
  for (const n of months) {
    for (const c of ['JPY', 'AUD', 'CNY', 'INR', 'BRL']) {
      const own = entry(c, n);
      const usd = entry('USD', n);
      assert.equal(perDollar(fx, c, stamp(n)), own == null ? null : own / usd, `${c} ${ymOf(n)}`);
    }
    assert.equal(perDollar(fx, 'EUR', stamp(n)), 1 / entry('USD', n), `EUR ${ymOf(n)}: a price in dollars is divided by the dollar's entry`);
  }
  // the quotient is not the euro rate on its own: with a dollar worth more than one euro-tenth the two differ
  assert.notEqual(perDollar(fx, 'JPY', stamp(last)), entry('JPY', last));
  assert.equal(perDollar(fx, 'JPY', stamp(last + 1)), null);
});

test('a monthly series in dollars is trimmed to the months that have a rate, and each value is the month\'s value times that month\'s rate', () => {
  assert.ok(monthlyUsd.length > 0);
  for (const m of monthlyUsd) {
    const s = loaded(m.id);
    for (const code of CURRENCIES) {
      // the months the test keeps: a value and a rate
      const n0 = monthNo(s.meta.start);
      const months = s.v.map((v, i) => ({ n: n0 + i, v })).filter((o) => o.v != null && entry(code, o.n) != null);
      const out = convertCurrency(s, code, fx);
      if (!months.length) {
        assert.equal(out, null, `${m.id} ${code}: no month with a rate, no series`);
        continue;
      }
      assert.ok(out, `${m.id} ${code}`);
      assert.equal(out.meta.start, ymOf(months[0].n), `${m.id} ${code}: starts at its first month with a rate`);
      assert.equal(out.meta.end, ymOf(months.at(-1).n), `${m.id} ${code}: ends at its last month with a rate`);
      assert.equal(out.x.length, months.at(-1).n - months[0].n + 1, `${m.id} ${code}: one value for each month from the first to the last`);
      assert.equal(out.x[0], stamp(months[0].n));
      assert.ok(monthNo(out.meta.end) <= last, 'nothing after `to`');
      assert.ok(monthNo(out.meta.start) >= first, 'nothing before the first month of the file');
      assert.equal(out.meta.unit, code + m.unit.slice(3), 'the unit is the code and the rest of the unit');
      assert.equal(out.meta.id, m.id, 'the id is the same');
      for (const o of months) {
        const mult = code === 'EUR' ? 1 / entry('USD', o.n) : entry(code, o.n) / entry('USD', o.n);
        const got = out.v[o.n - months[0].n];
        assert.ok(Math.abs(got - o.v * mult) <= Math.abs(o.v * mult) * 1e-12, `${m.id} ${code} ${ymOf(o.n)}`);
      }
      // the input is not changed
      assert.equal(s.meta.unit, m.unit);
      assert.equal(s.meta.conv, undefined);
    }
  }
});

test('a currency with a late first month starts the series there, and the earlier of the price and the rate file ends it: the first month of the rate, not of the price', () => {
  const copper = loaded('copper-m');
  assert.ok(monthNo(copper.meta.start) < first, 'copper starts before the file does');
  for (const c of CURRENCIES) {
    const out = convertCurrency(copper, c, fx);
    assert.equal(out.meta.start, ymOf(firstNonNull(c)), `${c} starts at the first month the ECB has a rate for it`);
    // either file may be the later one: the ECB's month comes with the first weekly run after the month ends (when the ECB's file holds a rate of the new month),
    // the Pink Sheet's on the second business day; the converted series ends at the earlier of the two
    assert.equal(out.meta.end, ymOf(Math.min(monthNo(copper.meta.end), last)), `${c} ends at the earlier of the price and the rate file`);
  }
  const cny = convertCurrency(copper, 'CNY', fx);
  assert.ok(monthNo(cny.meta.start) > first, 'the CNY chart starts after the file does');
  assert.equal(cny.meta.conv.ccy.first, cny.meta.start);
  assert.equal(cny.meta.conv.ccy.last, cny.meta.end);
  assert.equal(cny.meta.conv.ccy.publishedStart, copper.meta.start.slice(0, 7));
  assert.equal(cny.meta.conv.ccy.publishedEnd, copper.meta.end.slice(0, 7));
  assert.ok(cny.meta.conv.ccy.publishedStart < cny.meta.conv.ccy.first, 'the published series is earlier than the rates');
});

test('a series that cannot take a currency is returned as it is: daily, annual, US cents, an index', () => {
  const kinds = new Set();
  for (const m of index.filter((x) => !x.hidden)) {
    if (currencyEligible(m)) continue;
    // the cheap ones only: the answer does not depend on the values
    const s = { meta: { ...m }, x: [stamp(first), stamp(first + 1)], v: [1, 2] };
    for (const c of CURRENCIES) assert.equal(convertCurrency(s, c, fx), s, `${m.id} ${c}`);
    kinds.add(m.freq);
    kinds.add(m.unit);
  }
  assert.ok(kinds.has('D'), 'a daily series was among them');
  assert.ok(kinds.has('A'), 'an annual series was among them');
  assert.ok([...kinds].some((k) => /^US cents/.test(k)), 'a series in US cents was among them');
  assert.ok([...kinds].some((k) => /^index/.test(k)), 'an index was among them');
  // the rule in one place: monthly and a unit that starts with USD/
  for (const m of index.filter((x) => !x.hidden)) assert.equal(currencyEligible(m), m.freq === 'M' && m.unit.startsWith('USD/'), m.id);
  // a real daily series and a real annual one, whole
  for (const id of ['brent-d', index.find((m) => m.freq === 'A' && m.unit.startsWith('USD/') && !m.hidden).id]) {
    const s = loaded(id);
    assert.equal(convertCurrency(s, 'EUR', fx), s, id);
  }
});

test('a month with no rate is left out, nothing is carried forward and nothing is interpolated', () => {
  const s = loaded('copper-m');
  // a series wholly before the first month of the currency: no series
  const early = { meta: { ...s.meta, start: '1990-01', end: '1990-12' }, x: Array.from({ length: 12 }, (_, i) => stamp(monthNo('1990-01') + i)), v: Array.from({ length: 12 }, (_, i) => 100 + i) };
  assert.ok(monthNo('1990-12') < first);
  for (const c of CURRENCIES) assert.equal(convertCurrency(early, c, fx), null, c);
  // a series wholly after `to`
  const late = { meta: { ...s.meta, start: ymOf(last + 1), end: ymOf(last + 3) }, x: [1, 2, 3].map((i) => stamp(last + i)), v: [10, 11, 12] };
  assert.equal(convertCurrency(late, 'EUR', fx), null);
  // a series that runs a month past `to`: that month is not in the result and the last value is not repeated
  const past = { meta: { ...s.meta, start: ymOf(last - 1), end: ymOf(last + 1) }, x: [-1, 0, 1].map((i) => stamp(last + i)), v: [100, 200, 300] };
  const cut = convertCurrency(past, 'EUR', fx);
  assert.equal(cut.x.length, 2);
  assert.equal(cut.meta.end, ymOf(last));
  // a hole in the rates (made here, the file has none): the month has no value, its neighbours keep theirs
  const k = first + 50;
  const holed = { ...fx, ccy: { ...fx.ccy, JPY: fx.ccy.JPY.map((v, i) => (i === slot(k) ? null : v)) } };
  const run = { meta: { ...s.meta, start: ymOf(k - 2), end: ymOf(k + 2) }, x: [-2, -1, 0, 1, 2].map((i) => stamp(k + i)), v: [10, 20, 30, 40, 50] };
  const out = convertCurrency(run, 'JPY', holed);
  assert.equal(out.x.length, 5);
  assert.equal(out.v[2], null, 'the month with no rate holds no value: it is not the month before, nor an average of its neighbours');
  for (const i of [0, 1, 3, 4]) assert.ok(out.v[i] != null && out.v[i] > 0, `month ${i}`);
  assert.notEqual(out.v[1], out.v[3]);
  // a gap in the published series stays a gap
  const gappy = { meta: { ...s.meta, start: ymOf(k - 1), end: ymOf(k + 1) }, x: [-1, 0, 1].map((i) => stamp(k + i)), v: [10, null, 30] };
  const g = convertCurrency(gappy, 'EUR', fx);
  assert.deepEqual(g.v.map((v) => v == null), [false, true, false]);
});

test('converted back at the same month\'s rate a converted series is the published series, and against the full-precision means it is within the rounding of the file', () => {
  // the file's values are the means rounded to five significant digits: a relative error of at most 5e-5 for one rate, 1e-4 for a quotient of two
  for (const code of ['USD', 'JPY', 'CNY', 'INR', 'AUD', 'BRL']) {
    cache.ccy[code].forEach((exact, i) => {
      if (exact == null) {
        assert.equal(fx.ccy[code][i], null, `${code} month ${i}`);
        return;
      }
      assert.ok(Math.abs(fx.ccy[code][i] - exact) <= exact * 5e-5, `${code} ${ymOf(first + i)}: ${fx.ccy[code][i]} against ${exact}`);
    });
  }
  const s = loaded('copper-m');
  for (const code of CURRENCIES) {
    const out = convertCurrency(s, code, fx);
    const n0 = monthNo(s.meta.start);
    out.v.forEach((v, j) => {
      const n = monthNo(out.meta.start) + j;
      const orig = s.v[n - n0];
      if (v == null) return;
      // back with the rate of that month
      assert.ok(Math.abs(v / perDollar(fx, code, stamp(n)) - orig) <= Math.abs(orig) * 1e-12, `${code} ${ymOf(n)} back`);
      // against the means before the rounding
      const usd = cache.ccy.USD[n - first];
      const exact = code === 'EUR' ? orig / usd : (orig * cache.ccy[code][n - first]) / usd;
      assert.ok(Math.abs(v - exact) <= Math.abs(exact) * 1e-4, `${code} ${ymOf(n)} against the full-precision means`);
    });
  }
});

test('the copper example: the last monthly copper value at or before `to` divided by the dollar\'s entry of that month, and by no other', () => {
  // worked on the files of 30 November 2026: copper in October 2026 is 14,508 USD/t, the dollar's entry for October 2026 is 1.1202, so
  // 14,508 / 1.1202 = 12,951.3 EUR/t. The test reads both from the files and works it out again.
  const s = loaded('copper-m');
  const n0 = monthNo(s.meta.start);
  let n = last;
  while (s.v[n - n0] == null) n--;
  const price = s.v[n - n0];
  const usd = fx.ccy.USD[slot(n)];
  const out = convertCurrency(s, 'EUR', fx);
  assert.equal(out.meta.end, ymOf(n));
  const got = out.v.at(-1);
  assert.ok(Math.abs(got - price / usd) <= Math.abs(price / usd) * 1e-12);
  assert.equal(got, price / usd, 'a division, not a multiplication by an inverse that was rounded');
  // not the dollar entry of another month, and not the yen rate
  assert.notEqual(got, price / fx.ccy.USD[slot(n) - 1]);
  // in yen: the price times the yen entry over the dollar's
  const jpy = convertCurrency(s, 'JPY', fx).v.at(-1);
  assert.ok(Math.abs(jpy - (price * fx.ccy.JPY[slot(n)]) / usd) <= Math.abs(jpy) * 1e-12);
  assert.ok(Math.abs(jpy / got - fx.ccy.JPY[slot(n)]) <= Math.abs(jpy / got) * 1e-12, 'yen over euro is the yen entry');
});

test('a unit and a currency compose: unit then currency equals currency then unit, value by value', () => {
  for (const g of units.groups) {
    const id = g.ids.find((i) => byId.get(i).freq === 'M' && byId.get(i).unit.startsWith('USD/'));
    if (!id) continue;
    const s = loaded(id);
    for (const alt of g.alts) {
      // an alternative that is not in dollars (cents) leaves the series out of the currencies: the unit step comes first and decides
      if (!alt.u.startsWith('USD/')) {
        assert.equal(currencyEligible({ freq: 'M', unit: alt.u }), false, `${id} ${alt.id}`);
        continue;
      }
      for (const code of ['EUR', 'JPY']) {
        const a = convertCurrency(convertUnit(s, alt), code, fx);
        const b = convertUnit(convertCurrency(s, code, fx), alt);
        assert.equal(a.x.length, b.x.length, `${id} ${alt.id} ${code}`);
        assert.deepEqual(a.x, b.x);
        a.v.forEach((v, i) => assert.ok(Math.abs(v - b.v[i]) <= Math.abs(v) * 1e-12, `${id} ${alt.id} ${code} month ${i}`));
        // the published unit is kept for the unit rows, the new unit is the code with the alternative's own
        assert.equal(a.meta.conv.from, s.meta.unit);
        assert.equal(a.meta.conv.alt, alt.id);
        assert.equal(a.meta.unit, code + alt.u.slice(3));
        assert.equal(a.meta.conv.text, alt.text);
        assert.equal(a.meta.conv.estimate, alt.kind === 'assumption');
      }
    }
  }
  // a series whose alternative is not in dollars (cents) cannot take a currency after it
  const arabica = loaded('arabica-m');
  const clb = altsOf(units, 'arabica-m').find((a) => !a.u.startsWith('USD/'));
  if (clb) assert.equal(currencyEligible(convertUnit(arabica, clb).meta), false);
});

test('the digits: four significant digits and no decimal finer than the source allows once scaled by the largest rate of the months shown', () => {
  // the file is finer than what is shown: five significant digits against four
  const sigOf = (v) => String(v).replace(/^0\.0*|\./g, '').replace(/^0+/, '').length;
  const fileSig = Math.max(...Object.values(fx.ccy).flatMap((a) => a.filter((v) => v != null).map(sigOf)));
  assert.ok(fileSig > SIG_FIXED, `the rates have ${fileSig} significant digits, a converted price is shown with ${SIG_FIXED}`);
  for (const m of monthlyUsd) {
    const s = loaded(m.id);
    for (const code of CURRENCIES) {
      const out = convertCurrency(s, code, fx);
      if (!out) continue;
      const top = Math.max(...s.v.flatMap((v, i) => (v == null ? [] : [(code === 'EUR' ? 1 : entry(code, monthNo(s.meta.start) + i) ?? 0) / (entry('USD', monthNo(s.meta.start) + i) ?? Infinity)])));
      const dp = s.meta.dp;
      const step = dp == null ? 0 : 10 ** -dp * top;
      const maxDec = step > 0 ? Math.max(0, Math.ceil(-Math.log10(step) - 1e-9)) : Infinity;
      assert.ok(Math.abs(out.meta.conv.step - step) <= step * 1e-9, `${m.id} ${code}: the step is the series' last decimal times the largest rate`);
      const vals = out.v.filter((v) => v != null);
      for (const v of [vals.at(-1), Math.min(...vals), Math.max(...vals)]) {
        const text = fmtSeriesValue(out.meta, v);
        assert.ok(sig4(text) <= SIG_FIXED, `${m.id} ${code} ${text}: at most ${SIG_FIXED} significant digits`);
        assert.ok(((text.split('.')[1] ?? '').length) <= maxDec, `${m.id} ${code} ${text}: at most ${maxDec} decimals`);
      }
    }
  }
  // copper, whole dollars a tonne: in euros the step is above one, no decimals
  const eur = convertCurrency(loaded('copper-m'), 'EUR', fx);
  assert.ok(!fmtSeriesValue(eur.meta, eur.v.at(-1)).includes('.'));
  assert.ok(sig4(fmtSeriesValue(eur.meta, eur.v.at(-1))) <= SIG_FIXED);
  // an assumption in the unit step keeps its two digits through the currency
  const brent = altsOf(units, 'brent-m').find((a) => a.kind === 'assumption');
  assert.ok(brent, 'brent has an alternative that is an assumption');
  const bt = convertCurrency(convertUnit(loaded('brent-m'), brent), 'EUR', fx);
  assert.equal(bt.meta.conv.sig, 2);
  assert.equal(bt.meta.conv.estimate, true);
  assert.ok(sig4(fmtSeriesValue(bt.meta, bt.v.at(-1))) <= 2);
});

test('the words of a converted figure: the rate or rates and their month, the closing line with the ECB named, the lines of the series', () => {
  const copper = loaded('copper-m');
  const n = last;
  // the euro: one rate, the dollar's
  const eur = convertCurrency(copper, 'EUR', fx).meta.conv.ccy;
  assert.equal(rateNote(eur, stamp(n) + 5 * 86400), `ECB average of ${wordsOf(n)}, 1 EUR = ${fx.ccy.USD[slot(n)]} USD`);
  // another currency: both rates, in the order of the readout
  const jpy = convertCurrency(copper, 'JPY', fx).meta.conv.ccy;
  assert.equal(rateNote(jpy, stamp(n)), `ECB average of ${wordsOf(n)}, 1 EUR = ${fx.ccy.JPY[slot(n)]} JPY and 1 EUR = ${fx.ccy.USD[slot(n)]} USD`);
  // a month with no rate has no words
  assert.equal(rateNote(jpy, stamp(last + 1)), null);
  assert.equal(rateNote(jpy, stamp(first - 1)), null);
  assert.equal(monthLabel(fx.to), wordsOf(last));
  assert.equal(fxPeriod(fx), `${wordsOf(first)} to ${wordsOf(last)}`);
  // under the choice and at the foot of the sources
  assert.equal(fxSectionText(fx), `European Central Bank, euro foreign exchange reference rates, monthly average, ${fxPeriod(fx)}; calculated by the Atlas`);
  const close = fxClosingLine(fx);
  for (const w of ['European Central Bank', 'euro foreign exchange reference rates', 'monthly average of the daily rates', 'quotient of two monthly averages', 'modified by the Atlas', fxPeriod(fx)]) assert.ok(close.includes(w), w);
  assert.doesNotMatch(close, /public domain|open licence|free to reuse/i);
  // the source line, the chip
  const conv = convertCurrency(copper, 'EUR', fx).meta;
  assert.equal(convLine(conv.unit, conv.conv), `EUR/t, converted by the Atlas from USD/t at the ECB's monthly average rates`);
  assert.equal(convTitle(conv.conv), `Converted from USD/t by the Atlas at the ECB's monthly average rates`);
  const lb = altsOf(units, 'copper-m').find((a) => a.u === 'USD/lb');
  const both = convertCurrency(convertUnit(copper, lb), 'EUR', fx).meta;
  assert.equal(both.unit, 'EUR/lb');
  assert.match(convLine(both.unit, both.conv), /^EUR\/lb, converted by the Atlas from USD\/t \(.+\) at the ECB's monthly average rates$/);
  assert.match(convTitle(both.conv), /^Converted from USD\/t by the Atlas: a unit factor, then the ECB's monthly average rates$/);
  // the first month a currency has a rate
  for (const c of CURRENCIES) assert.equal(firstRateMonth(fx, c), ymOf(firstNonNull(c)), c);
  assert.equal(firstRateMonth(fx, 'XXX'), null);
});

test('the address: pc takes the six codes and nothing else, and is written only when a currency is applied', () => {
  for (const c of CURRENCIES) assert.equal(ccyFromParam(c), c);
  for (const bad of ['', 'usd', 'USD', 'eur', 'EURO', 'GBP', 'EUR,JPY', 'EUR ', null, '../x']) assert.equal(ccyFromParam(bad), null, String(bad));
  assert.equal(parsePriceParams(new URLSearchParams('p=copper-m&pc=JPY')).ccy, 'JPY');
  assert.equal(parsePriceParams(new URLSearchParams('p=copper-m&pc=zzz')).ccy, null);
  assert.equal(parsePriceParams(new URLSearchParams('p=copper-m')).ccy, null);
  const v = (o = {}) => ({ range: null, date: null, index: false, real: false, log: false, avg: false, units: {}, ccy: null, ...o });
  const w = (ccy) => {
    const p = new URLSearchParams();
    writePriceParams(p, ['copper-m'], v({ ccy }));
    return p;
  };
  assert.equal(w(null).has('pc'), false);
  assert.equal(w('EUR').get('pc'), 'EUR');
  assert.equal(w('GBP').has('pc'), false, 'a code that is not offered is not written');
  assert.equal(writeNone().has('pc'), false);
  function writeNone() {
    const p = new URLSearchParams();
    writePriceParams(p, ['copper-m'], null);
    return p;
  }
});

test('the drawer reads the rates late, the CSV stays on the published values, and a currency is not applied to real prices', () => {
  const drawer = read('../src/components/PriceDrawer.tsx');
  const readers = [];
  const walk = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) walk(p);
      else if (/\.tsx?$/.test(e.name) && fs.readFileSync(p, 'utf8').includes("load<RatesFile>('price-tools")) readers.push(path.basename(p));
    }
  };
  walk(path.join(here, '../src'));
  assert.deepEqual(readers, ['PriceDrawer.tsx'], 'the file of rates is named in one place');
  assert.doesNotMatch(read('../index.html'), /price-tools/, 'not part of the first page');
  assert.match(drawer, /load<RatesFile>\('price-tools\/fx-monthly\.json'\)/);
  assert.match(drawer, /if \(!wantFx \|\| fxFile\) return;/, 'only when wanted');
  assert.match(drawer, /if \(req\.ccy\) setWantFx\(true\);/, 'an address that names a currency wants the rates');
  assert.match(drawer, /if \(!open\) return;\s*setWantUnits\(true\);\s*setWantFx\(true\);\s*\}, \[open\]\);/, 'and so does the opening of the explorer');
  // the CSV: the series as published, never the converted ones
  assert.match(drawer, /offeredPrices\(loaded\)/);
  assert.doesNotMatch(drawer, /offeredPrices\((data|priced|staged)/);
  assert.doesNotMatch(drawer, /downloadPrices\((data|priced|staged)/);
  assert.match(drawer, /downloadPrices\(fileOf\.offered,/);
  // the chain: published, then the unit, then the currency, then the list that every other reader uses
  assert.match(drawer, /const ccyOn = !!ccy && !!fxFile && !realOn && ccyAny;/, 'none while Real prices is on');
  assert.match(drawer, /convertCurrency\(d, ccy!, fxFile!\)/);
  assert.match(drawer, /ccy: ccyOn \? ccy : null,/, 'the address carries the currency that is applied');
  assert.match(drawer, /if \(ccy && wantFx && !fxFile && !fxFail\) return;/, 'the address is not written while the rates are awaited');
  // a series that is left out keeps its chip, with the unit text "no rate" and the first month of the currency in its title
  assert.match(drawer, /<span class="pd-chip-unit">no rate<\/span>/);
  assert.match(drawer, /`The ECB has no rate for \$\{code\} before \$\{monthLabel\(first\)\}`/);
  // the words of a date with no rate
  assert.match(drawer, /`no exchange rate before \$\{monthLabel\(c\.first\)\}`/);
  assert.match(drawer, /`no exchange rate after \$\{monthLabel\(c\.last\)\}, the latest month of the ECB's average`/);
  // the readout, the day and the month of the lookup name the rate or rates of the month of the figure
  assert.match(drawer, /const rates = at != null && m\.conv\?\.ccy \? rateNote\(m\.conv\.ccy, at\) : null;/);
  assert.match(drawer, /post: notes\.length \? notes\.join\(' · '\) : null, source: sourceOf\(d\.meta, d\.x\[o\.i\]\)/, 'the cursor and the day');
  assert.match(drawer, /num: st\.avg, post, source: sourceOf\(d\.meta, d\.x\[st\.min\.i\]\)/, 'a month');
  // the closing line of the notes, with the ECB named, while a currency is on, and the ECB in the line under the chart
  assert.match(drawer, /const fxLine = !!fxFile && data\.some\(\(d\) => d\.meta\.conv\?\.ccy\);/);
  assert.match(drawer, /\{fxLine && <div class="pd-hint">\{fxClosingLine\(fxFile\)\}<\/div>\}/);
  assert.match(drawer, /fxLine \? 'rates: ECB, modified by the Atlas' : ''/);
  // the unit step comes before the currency step, and the unit rows are of the series after the unit step
  assert.ok(drawer.indexOf('convertUnit(d, alt)') < drawer.indexOf('convertCurrency(d, ccy!'), 'the unit, then the currency');
  assert.match(drawer, /const unitRows: UnitRow\[\] = unitsFile\s*\? staged\.flatMap/);
});

test('PriceUnits.tsx: the Currency section lists only currencies the file holds, as published first, and says what it converts; none is offered without a rate', () => {
  const comp = read('../src/components/PriceUnits.tsx');
  assert.match(comp, /export function PriceCurrency/);
  assert.match(comp, /CURRENCIES\.filter\(\(c\) => props\.firstMonth\(c\)\)/, 'a currency the file holds no rate for is not offered');
  assert.match(comp, /USD, as published/);
  assert.match(comp, /aria-pressed=\{props\.applied === c\}/);
  assert.match(comp, /Exchange rates could not be loaded/);
  assert.match(comp, /Monthly prices in USD are converted; daily and annual series stay in USD\./);
  assert.match(comp, /No charted series is a monthly price in US dollars/);
  assert.doesNotMatch(comp, /localStorage|sessionStorage|indexedDB/);
  assert.doesNotMatch(comp, /#[0-9a-fA-F]{3,8}\b/);
  // no sentence tells the visitor what to do
  for (const t of [...comp.matchAll(/>\s*([A-Z][^<>{}]{8,})\s*</g)].map((m) => m[1]).concat([...comp.matchAll(/'([A-Z][^']{12,})'/g)].map((m) => m[1]))) {
    assert.doesNotMatch(t, /^(Click|Choose|Pick|Select|Press|Use|Try|Tap|Hover|Drag|See|Open|Close)\b/, t);
  }
  const mod = read('../src/lib/priceUnits.ts');
  assert.doesNotMatch(mod, /^\s*import\s/m, 'a test loads the module as it is');
  assert.doesNotMatch(mod, /localStorage|sessionStorage|indexedDB/);
});
