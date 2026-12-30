/**
 * What share of a trade of the United States crosses each passage (src/lib/coasts.ts), printed on the page of its lane and in the Route finder:
 * `node --test web/scripts/coasts.test.mjs`. On the data, the shares are those that the page of each passage counts.
 */
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';
import { coastsLine, passageShares, sharePercent } from '../src/lib/coasts.ts';

const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), 'utf8');
const data = (p) => JSON.parse(readFileSync(new URL(`../../data/${p}`, import.meta.url), 'utf8'));
const part = (c, w, via = [], alt = []) => ({ c, w, via, alt });
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);

test('a passage that one coast has to cross and the other does not has the share of its coast; a part whose coast is not known may cross it', () => {
  const [panama, ...rest] = passageShares({ via: ['panama'], coasts: [part('atlantic', 0.6, ['panama']), part('pacific', 0.39), part(null, 0.01, [], ['panama'])] });
  assert.deepEqual([panama.ids, rest], [['panama'], []]);
  near(panama.must, 0.6);
  near(panama.may, 0.01);
});

test('what every part crosses as the route drawn says is left out: the page names it already', () => {
  const lane = { via: ['hormuz', 'suez'], viaAlt: [['taiwan-strait', 'luzon']], coasts: [part('atlantic', 0.8, ['hormuz', 'suez'], ['taiwan-strait', 'luzon']), part('pacific', 0.2, ['hormuz'], ['taiwan-strait', 'luzon'])] };
  assert.deepEqual(passageShares(lane).map((r) => r.ids), [['suez']]);
  // the same option for a part of the trade only is said
  lane.coasts[1].alt = ['luzon'];
  assert.deepEqual(passageShares(lane).map((r) => r.ids), [['suez'], ['taiwan-strait']]);
  // what the route drawn has to cross and the trade only may is said too
  assert.deepEqual(passageShares({ via: ['panama'], coasts: [part('pacific', 1, [], ['panama'])] }).map((r) => [r.ids, r.must, r.may]), [[['panama'], 0, 1]]);
  assert.deepEqual(passageShares({ via: ['panama'] }), [], 'a lane with no coasts');
});

test('the passages with the same two shares are one row, the largest shares first', () => {
  const rows = passageShares({ via: [], viaAlt: [], coasts: [part('atlantic', 0.58, ['bab-el-mandeb', 'suez', 'gibraltar'], ['malacca', 'sunda']), part('pacific', 0.42, ['luzon'])] });
  assert.deepEqual(rows.map((r) => r.ids), [['bab-el-mandeb', 'suez', 'gibraltar'], ['luzon'], ['malacca', 'sunda']]);
});

test('the shares as they are printed', () => {
  assert.deepEqual([0.6071, 0, 0.004, 1].map(sharePercent), ['61%', '0%', '<1%', '100%']);
});

test('the sentence says on which coast the trade loads or lands, and what the file does not name', () => {
  const parts = [part('atlantic', 0.5986), part('pacific', 0.3942), part(null, 0.0072)];
  assert.equal(coastsLine(parts, 'load', 2024), 'In 2024, 60% of this trade loaded on the Atlantic and Gulf coasts, 39% on the Pacific coast and 1% in customs districts that the file does not name.');
  assert.equal(coastsLine([part('pacific', 1)], 'discharge', 2024), 'In 2024, 100% of this trade landed on the Pacific coast.');
});

test('on the data: each lane with coasts has a row to show, and its shares are those that the pages of the passages count', () => {
  // both tonnages are printed to a thousand tonnes
  const passages = data('freight/chokepoint-lanes.json').chokepoints;
  let n = 0;
  for (const f of readdirSync(new URL('../../data/freight/lanes/', import.meta.url)).filter((x) => x.endsWith('.json'))) {
    const doc = data(`freight/lanes/${f}`);
    for (const lane of doc.lanes.filter((l) => l.coasts)) {
      n++;
      const rows = passageShares(lane);
      assert.ok(rows.length > 0, `${lane.id}: nothing to show`);
      assert.ok(lane.wSrc && (lane.o === 'USA' || lane.d === 'USA'), lane.id);
      const mt = lane.flow.v / (doc.unit === 'kt' ? 1e3 : 1);
      for (const r of rows)
        for (const id of r.ids)
          for (const [sure, share] of [[1, 'via'], [0, 'alt']]) {
            const w = lane.coasts.reduce((a, p) => a + (p[share].includes(id) ? p.w : 0), 0);
            const row = (passages[id] ?? []).find((x) => x[0] === lane.p && x[1] === lane.o && x[2] === lane.d && x[4] === sure);
            assert.ok(Math.abs((row?.[3] ?? 0) - w * mt) <= 0.0002 * mt + 0.0016, `${lane.id} ${id}: ${row?.[3]} on the page of the passage, ${w * mt} on the page of the lane`);
          }
    }
  }
  assert.ok(n > 100, `${n} lanes`);
});

test('the page of a lane and the Route finder print the block', () => {
  assert.match(src('components/views/LaneView.tsx'), /<ViaSection [^>]*lane=\{lane\}/);
  assert.match(src('components/RouteFinder.tsx'), /<CoastShares lane=\{shown\} source=\{false\} \/>/);
  const shared = src('components/views/shared.tsx');
  assert.match(shared, /props\.lane && <CoastShares lane=\{props\.lane\} \/>/);
  assert.match(shared, /The pages of the passages count these shares\./);
  // the count at the head of the voyage is that of the passages that every option crosses, and says so where some options cross others
  assert.match(shared, /crossed\{alt\.length > 0 && ' on every option'\}/);
});
