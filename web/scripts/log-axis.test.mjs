/**
 * The logarithmic vertical axis of the price chart (src/lib/logAxis.ts): `node web/scripts/log-axis.test.mjs`.
 * When the switch can be used, where the ticks fall, and that a tick uPlot gives as null is never formatted. Expectations about the
 * published series are worked from the files by loops of this test's own, never typed.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { axisNum, canLog, logSplits, tickLabels } from '../src/lib/logAxis.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const series = (id) => JSON.parse(fs.readFileSync(path.join(here, `../../data/prices/${id}.json`), 'utf8'));
/** the smallest and the largest value of a file, and whether any is missing, by a plain loop */
function span(values) {
  let lo = Infinity;
  let hi = -Infinity;
  for (const v of values) {
    if (v == null) continue;
    if (v < lo) lo = v;
    if (v > hi) hi = v;
  }
  return { lo, hi };
}

test('canLog: a positive series can, a zero or a negative value cannot, a missing value is not a value', () => {
  assert.equal(canLog([1, 2.5, 100]), true);
  assert.equal(canLog([1, 0, 3]), false, 'a zero');
  assert.equal(canLog([1, -0.01, 3]), false, 'a negative value');
  assert.equal(canLog([1, null, 3]), true, 'a null is ignored');
  assert.equal(canLog([null, null]), true);
  assert.equal(canLog([]), true);
  assert.equal(canLog([5, NaN]), true, 'NaN is a missing value too');
  assert.equal(canLog([0]), false);
});

test('canLog on the published series follows the smallest value of each file', () => {
  const ids = ['wti-d', 'rice-thai25-m', 'gscpi-m', 'igrea-m', 'brent-m', 'copper-m'];
  const refused = [];
  for (const id of ids) {
    const f = series(id);
    const { lo } = span(f.v);
    assert.equal(canLog(f.v), lo > 0, `${id}: smallest value ${lo}`);
    if (lo <= 0) refused.push(id);
  }
  // the three the switch exists to refuse: a price that went negative, two deviations
  for (const id of ['wti-d', 'gscpi-m', 'igrea-m']) assert.ok(refused.includes(id), `${id} is refused`);
  // a price that the source records as zero where it has none is a missing value in its file (METHODOLOGY section 7): the switch is offered again
  for (const id of ['rice-thai25-m', 'brent-m', 'copper-m']) assert.ok(!refused.includes(id), `${id} is accepted`);
});

test('canLog looks at the whole series, never at a window of it', () => {
  const f = series('wti-d');
  const { lo } = span(f.v);
  assert.ok(lo < 0);
  const i = f.v.findIndex((v) => v != null && v < 0);
  assert.equal(canLog(f.v.slice(0, i)), true, 'the part before the first negative price would pass');
  assert.equal(canLog(f.v), false, 'the whole series does not');
});

test('logSplits on the range of Brent holds 2, 5, 10, 20, 50, 100 and nothing outside the range', () => {
  const { lo, hi } = span(series('brent-m').v);
  const mn = lo / 1.08;
  const mx = hi * 1.08;
  const t = logSplits(mn, mx);
  for (const want of [2, 5, 10, 20, 50, 100]) assert.ok(t.includes(want), `${want} is a tick of ${mn.toFixed(2)} to ${mx.toFixed(1)}`);
  for (const v of t) assert.ok(v >= mn && v <= mx, `${v} is inside`);
  // every 1, 2 or 5 times a power of ten inside the range is there, found another way: by testing each number of the form
  const mantissas = [1, 2, 5];
  let expected = 0;
  for (let e = -3; e <= 6; e++) for (const m of mantissas) if (Number(`${m}e${e}`) >= mn && Number(`${m}e${e}`) <= mx) expected++;
  assert.equal(t.length, expected);
  assert.deepEqual([...t].sort((a, b) => a - b), t, 'ascending');
});

test('logSplits on 5,000 to 15,000 has only two of 1, 2, 5, so it takes the finer set', () => {
  const t = logSplits(5000, 15000);
  assert.ok(t.includes(5000) && t.includes(10000));
  assert.deepEqual(t, [5000, 7000, 10000, 15000]);
  // a range with four or more of the coarse set keeps it
  assert.deepEqual(logSplits(1, 1000), [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000]);
});

test('logSplits keeps a power of ten and a fraction exact', () => {
  assert.deepEqual(logSplits(0.25, 4), [0.3, 0.5, 0.7, 1, 1.5, 2, 3]);
  for (const v of logSplits(0.01, 100)) assert.ok(Number.isFinite(v) && v > 0);
  assert.ok(logSplits(0.01, 100).includes(0.02) && logSplits(0.01, 100).includes(0.05));
});

test('logSplits never leaves the axis blank, whatever the window', () => {
  let n = 0;
  for (let lo = 0.01; lo < 1e6; lo *= 1.37) {
    for (const ratio of [1.01, 1.03, 1.05, 1.1, 1.17, 1.3, 1.5, 2, 3, 10, 50, 1000]) {
      const mn = lo;
      const mx = lo * ratio;
      const t = logSplits(mn, mx);
      n++;
      assert.ok(t.length >= 2, `${mn} to ${mx}: ${t.length} tick(s)`);
      for (let i = 0; i < t.length; i++) {
        assert.ok(t[i] >= mn && t[i] <= mx, `${t[i]} inside ${mn} to ${mx}`);
        if (i) assert.ok(t[i] > t[i - 1], 'strictly ascending, no duplicate');
      }
    }
  }
  assert.ok(n > 100);
});

test('logSplits gives nothing for a range that is not one', () => {
  assert.deepEqual(logSplits(0, 10), []);
  assert.deepEqual(logSplits(-1, 10), []);
  assert.deepEqual(logSplits(5, 2), []);
  assert.deepEqual(logSplits(NaN, 2), []);
  assert.deepEqual(logSplits(1, Infinity), []);
});

test('tickLabels passes null through and never gives null to the formatter', () => {
  const given = [];
  const fmt = (v) => {
    given.push(v);
    return v.toFixed(0);
  };
  assert.deepEqual(tickLabels([null, 2, 5, null, 10], fmt), [null, '2', '5', null, '10']);
  assert.deepEqual(given, [2, 5, 10], 'the formatter saw numbers only');
  assert.deepEqual(tickLabels([], fmt), []);
  assert.deepEqual(tickLabels([null], fmt), [null]);
});

// ---- the labels of an axis are its ticks

/** the number a label of the axis stands for, written here again so that the test does not use the module's reader */
const readLabel = (l) => parseFloat(l) * ({ k: 1e3, M: 1e6, B: 1e9 }[l.slice(-1)] ?? 1);
const DAY = 86400;
const labelsOk = (ticks, labels) => new Set(labels).size === labels.length && ticks.every((t, i) => Math.abs(readLabel(labels[i]) - t) <= 0.005 * Math.abs(t));

test('axisNum is what it was with no decimals added, and gains the decimals asked for', () => {
  assert.equal(axisNum(2.5e9), '2.5B');
  assert.equal(axisNum(3.4e6), '3.4M');
  assert.equal(axisNum(15500), '16k');
  assert.equal(axisNum(15500, 1), '15.5k');
  assert.equal(axisNum(472), '472');
  assert.equal(axisNum(7.25), '7.3');
  assert.equal(axisNum(0.254), '0.25');
  assert.equal(axisNum(-12500, 1), '-12.5k');
  assert.equal(axisNum(0), '0');
});

test('a deep zoom on a log axis labels every tick with its own value: two labels of the same number, or a label that is not its tick, are not printed', () => {
  // two windows of the published data: copper-m over its last two months (14,474 and 14,508), and Japan LNG over a month
  const lng = series('lng-japan-m');
  const lngTail = lng.v.filter((q) => q != null).slice(-2);
  const cases = [
    [14474 / 1.08, 14508 * 1.08],
    [Math.min(...lngTail) / 1.08, Math.max(...lngTail) * 1.08],
  ];
  for (const [mn, mx] of cases) {
    const t = logSplits(mn, mx);
    const old = t.map((v) => axisNum(v));
    assert.ok(!labelsOk(t, old), `the control: with no decimal added ${t.join(' ')} reads ${old.join(' ')}`);
    const labels = tickLabels(t, axisNum);
    assert.ok(labelsOk(t, labels), `${t.join(' ')} reads ${labels.join(' ')}`);
  }
  assert.deepEqual(tickLabels(logSplits(14474 / 1.08, 14508 * 1.08), axisNum), ['13.5k', '14k', '14.5k', '15k', '15.5k']);
  assert.deepEqual(tickLabels([15.5, 16, 16.5, 17, 17.5], axisNum), ['15.5', '16', '16.5', '17', '17.5'], 'the labels are written with one decimal more');
  assert.equal(axisNum(15.5), '16', 'the formatter alone still rounds');
});

test('an axis whose labels are already its ticks is written as before: no decimal is added to it', () => {
  for (const t of [[2, 5, 10, 20, 50, 100], [1e3, 2e3, 5e3, 1e4, 2e4, 5e4, 1e5], [0.1, 0.2, 0.5, 1, 2, 5], [1e6, 2e6, 5e6], [0, 5e3, 1e4, 15e3, 2e4]]) {
    assert.deepEqual(tickLabels(t, axisNum), t.map((v) => axisNum(v)), t.join(' '));
  }
  assert.deepEqual(tickLabels([null, 2, null, 5], axisNum), [null, '2', null, '5']);
});

test('a label that repeats no other is still refused when it stands more than half a percent from its tick', () => {
  // 10,300 written "10k" repeats no label and stands 2.9% from its tick: a decimal is added
  assert.deepEqual(tickLabels([10300, 12000, 14000], axisNum), ['10.3k', '12k', '14k']);
  // the limit is half a percent: 10,040 stays "10k" (0.4% away); 10,060 would be 0.6% away as "10k" and is written "10.1k" (0.4% away)
  assert.deepEqual(tickLabels([10040, 12000], axisNum), ['10k', '12k']);
  assert.deepEqual(tickLabels([10060, 12000], axisNum), ['10.1k', '12k']);
});

// The half percent of src/lib/logAxis.ts (LABEL_TOLERANCE, not exported): how far a label may stand from its tick, in parts of the tick.
const TOLERANCE = 0.005;

test('a label is accepted just inside half a percent of its tick and refused just outside, on either side of the tick', () => {
  // each tick is the value that stands `gap` from the label "12k" (12,000): above the label (the tick is the larger, so the label is under it)
  // or below it. The gaps are 0.02% either side of the tolerance, about 1e-4 of the tick, far from the 1e-9 where floating point could decide.
  const label = 12000;
  const inside = TOLERANCE * 0.9998; // 0.4999%: accepted
  const outside = TOLERANCE * 1.0002; // 0.5001%: refused
  const above = (gap) => label / (1 - gap); // |label - tick| / tick = gap, the label under the tick
  const below = (gap) => label / (1 + gap); // |label - tick| / tick = gap, the label over the tick
  for (const [side, make] of [['label under its tick', above], ['label over its tick', below]]) {
    const near = make(inside);
    const far = make(outside);
    // the setup itself: each tick reads "12k" with no decimal added, and its distance from 12,000 is on the side said
    assert.equal(axisNum(near), '12k', side);
    assert.equal(axisNum(far), '12k', side);
    assert.ok(Math.abs(label - near) / near < TOLERANCE && Math.abs(label - far) / far > TOLERANCE, `${side}: the two ticks straddle the tolerance`);
    assert.deepEqual(tickLabels([near, 20000], axisNum), ['12k', '20k'], `${side}, 0.4999% away: kept as "12k"`);
    // one decimal more is enough: 12.1k (above 12,060) or 11.9k (under 11,941) is within 0.4% of its tick
    const want = side === 'label under its tick' ? '12.1k' : '11.9k';
    assert.deepEqual(tickLabels([far, 20000], axisNum), [want, '20k'], `${side}, 0.5001% away: written with a decimal more`);
  }
});

test('two ticks whose short label is the same, each within tolerance of its tick, get a label each', () => {
  // 1,000 and 1,004 are 0.4% apart: "1k" stands within half a percent of both. A formatter that gives "1k" to both until three decimals are added
  const fmt = (v, more) => (more === 0 ? '1k' : `${+(v / 1e3).toFixed(more)}k`);
  const ticks = [1000, 1004];
  const first = ticks.map((v) => fmt(v, 0));
  assert.deepEqual(first, ['1k', '1k']);
  assert.ok(ticks.every((v, i) => Math.abs(readLabel(first[i]) - v) <= TOLERANCE * v), 'the control: each is within tolerance of its tick');
  const labels = tickLabels(ticks, fmt);
  assert.deepEqual(labels, ['1k', '1.004k']);
  assert.notEqual(labels[0], labels[1]);
  // the same with the real formatter, where a label is accepted only while it is its own
  assert.deepEqual(tickLabels([12000, 12040], axisNum), ['12k', '12.04k']);
});

test('an axis that no number of decimals can write stops after six and gives its labels', () => {
  const same = tickLabels([7, 7, 7], () => '7');
  assert.deepEqual(same, ['7', '7', '7']);
  let calls = 0;
  tickLabels([1, 1], () => (calls++, 'x'));
  assert.equal(calls, 2 * 7, 'seven tries of two ticks: no decimal added, then one to six');
});

test('over every non-annual series and eight windows, each log axis and each linear axis of evenly spaced ticks is labelled with its ticks', () => {
  const index = JSON.parse(fs.readFileSync(path.join(here, '../../data/prices/index.json'), 'utf8'));
  let axes = 0;
  let repaired = 0;
  for (const m of index) {
    if (m.freq === 'A') continue;
    const f = series(m.id);
    const x = f.d ? f.d.map((d) => d * DAY) : f.v.map((_, i) => Date.UTC(Number(f.start.slice(0, 4)), Number(f.start.slice(5, 7)) - 1 + i, 1) / 1000);
    const xmax = x.at(-1);
    for (const days of [30, 100, 200, 365.25, 400, 5 * 365.25, 20 * 365.25, 1e5]) {
      let lo = Infinity;
      let hi = -Infinity;
      x.forEach((t, i) => {
        if (t >= xmax - days * DAY && f.v[i] != null) {
          lo = Math.min(lo, f.v[i]);
          hi = Math.max(hi, f.v[i]);
        }
      });
      if (!(lo > 0)) continue;
      const t = logSplits(lo / 1.08, hi * 1.08);
      if (!t.length) continue;
      axes++;
      if (!labelsOk(t, t.map((v) => axisNum(v)))) repaired++;
      assert.ok(labelsOk(t, tickLabels(t, axisNum)), `${m.id}, ${days} days: ${t.join(' ')} reads ${tickLabels(t, axisNum).join(' ')}`);
    }
  }
  assert.ok(axes > 300, `${axes} axes tried`);
  assert.ok(repaired >= 1, 'the sweep reaches at least one axis the old labels got wrong');
});

// ---- the chart and the drawer use the module (read from the source: the chart needs a browser)
const src = (rel) => fs.readFileSync(path.join(here, '..', rel), 'utf8');

test('the chart writes the ticks of every vertical axis through tickLabels, and rebuilds when the scale or a label changes', () => {
  const chart = src('src/components/charts/TimeChart.tsx');
  assert.equal((chart.match(/tickLabels\(sp, axisNum\)/g) ?? []).length, 2, 'the left axis and the right one');
  assert.ok(!/sp\.map\(axisNum\)/.test(chart), 'a bare axisNum on a tick list throws on the null ticks of a log axis');
  assert.ok(/distr: 3, log: 10/.test(chart) && /mn \/ 1\.08, mx \* 1\.08/.test(chart), 'base 10, padded by 1.08 each way');
  assert.ok(/logSplits\(mn, mx\)/.test(chart) && /space: 20/.test(chart));
  assert.ok(/const logY = !!props\.logY && !bars && !stacked;/.test(chart), 'bars and stacked areas stay linear');
  const deps = /\}, \[data, height, bars, stacked, zoom, xf, yZero, hasY2, ([^\]]*)\]\);/.exec(chart);
  assert.ok(deps, 'the dependency list of the chart effect');
  for (const d of ['logY', 'labelY', 'labelY2']) assert.ok(deps[1].split(', ').includes(d), `${d} is in the dependency list`);
  assert.ok(/labelSize: 14/.test(chart) && /labelFont: SANS/.test(chart));
});

test('the drawer asks for the log scale only where every drawn series is above zero, and writes it only then', () => {
  const d = src('src/components/PriceDrawer.tsx');
  assert.ok(/const logOk = data\.length > 0 && data\.every\(\(d, i\) => roles\[i\] === 'off' \|\| canLog\(d\.v\)\);/.test(d), 'the rule is on each series\' own values');
  assert.ok(/const logOn = log && logOk;/.test(d));
  assert.ok(/log: logOn,/.test(d), 'the address gets the flag only when it is on');
  assert.ok(/if \(req\.log != null\) setLog\(req\.log\);/.test(d));
  assert.ok(/logY=\{logOn\}/.test(d) && /axisLabels=\{axisLabels\}/.test(d));
  assert.ok(/aria-checked=\{logOn\}/.test(d) && /disabled=\{!logOk\}/.test(d) && />\s*Log scale\s*</.test(d));
  assert.ok(/Not available while a charted value is zero or negative/.test(d));
});
