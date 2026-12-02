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
import { canLog, logSplits, tickLabels } from '../src/lib/logAxis.ts';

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
  assert.ok(/labelSize: 14/.test(chart) && /labelFont: MONO/.test(chart));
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
