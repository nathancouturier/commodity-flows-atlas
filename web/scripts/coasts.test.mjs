/**
 * What share of a trade of the United States crosses each passage (src/lib/coasts.ts), printed on the page of its lane and in the Route finder:
 * `node --test web/scripts/coasts.test.mjs`. On the data, the shares are those that the page of each passage counts.
 */
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';
import { coastsLine, drawnVoyage, partnerCoastLine, passageShares, sharePercent } from '../src/lib/coasts.ts';

const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), 'utf8');
const data = (p) => JSON.parse(readFileSync(new URL(`../../data/${p}`, import.meta.url), 'utf8'));
const part = (c, w, via = [], alt = []) => ({ c, w, via, alt });
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);

test('a passage that one coast has to cross has the share of that coast, and so has one that a coast may cross', () => {
  const [panama, ...rest] = passageShares({ via: ['panama'], coasts: [part('atlantic', 0.6, ['panama']), part('pacific', 0.4)] });
  assert.deepEqual([panama.ids, rest], [['panama'], []]);
  near(panama.must, 0.6);
  near(panama.may, 0);
  const [open] = passageShares({ via: [], coasts: [part('atlantic', 0.9), part('pacific', 0.1, [], ['panama'])] });
  near(open.must, 0);
  near(open.may, 0.1);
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

test('the voyage is the one between the two ports that the page names, and the table has the shares of the trade', () => {
  assert.deepEqual(drawnVoyage({ via: ['suez'] }), { via: ['suez'], viaAlt: [] });
  assert.deepEqual(drawnVoyage({ via: ['suez'], viaAlt: [['malacca', 'sunda']] }), { via: ['suez'], viaAlt: [['malacca', 'sunda']] });
  // Yokohama to New Orleans crosses Panama and Yokohama to Kalama does not: the lane has the canal among its options, the voyage named has to cross it
  const steel = { via: [], viaAlt: [['panama']], drawn: { via: ['panama'], viaAlt: [] }, coasts: [part('atlantic', 0.64, ['panama']), part('pacific', 0.36)] };
  assert.deepEqual(drawnVoyage(steel), { via: ['panama'], viaAlt: [] });
  assert.deepEqual(passageShares(steel).map((r) => [r.ids, sharePercent(r.must), sharePercent(r.may)]), [[['panama'], '64%', '0%']]);
  // a passage that the voyage named may cross, and the whole trade too, is in the voyage already
  const grain = { via: [], viaAlt: [['luzon', 'taiwan-strait'], ['panama']], drawn: { via: ['panama'], viaAlt: [['luzon', 'taiwan-strait']] }, coasts: [part('atlantic', 0.5, ['panama'], ['luzon', 'taiwan-strait']), part('pacific', 0.5, [], ['luzon', 'taiwan-strait'])] };
  assert.deepEqual(passageShares(grain).map((r) => r.ids), [['panama']]);
});

test('a part that only may cross because the partner has ports on that ocean too: one sentence says so', () => {
  const parts = [part('atlantic', 0.75), { ...part('pacific', 0.25, [], ['panama']), partnerCoast: true }];
  assert.equal(partnerCoastLine(parts, 'discharge', 'Honduras'), 'Honduras also has ports on the Pacific side, and no page read says on which side this part loads: it counts as "may cross".');
  assert.equal(partnerCoastLine(parts, 'load', 'Colombia'), 'Colombia also has ports on the Pacific side, and no page read says on which side this part lands: it counts as "may cross".');
  assert.equal(partnerCoastLine([part('pacific', 0.9), { ...part('atlantic', 0.1, [], ['panama']), partnerCoast: true }], 'discharge', 'Mexico'), 'Mexico also has ports on the Atlantic side, and no page read says on which side this part loads: it counts as "may cross".');
  assert.equal(partnerCoastLine([part('atlantic', 0.75), part('pacific', 0.25, [], ['panama'])], 'discharge', 'Peru'), null);
});

test('the passages with the same two shares are one row, the largest shares first', () => {
  const rows = passageShares({ via: [], viaAlt: [], coasts: [part('atlantic', 0.58, ['bab-el-mandeb', 'suez', 'gibraltar'], ['malacca', 'sunda']), part('pacific', 0.42, ['luzon'])] });
  assert.deepEqual(rows.map((r) => r.ids), [['bab-el-mandeb', 'suez', 'gibraltar'], ['luzon'], ['malacca', 'sunda']]);
});

test('the shares as they are printed', () => {
  assert.deepEqual([0.6071, 0, 0.004, 0.996, 1].map(sharePercent), ['61%', '0%', '<1%', '>99%', '100%']);
});

test('the sentence says on which side the trade loads or lands, and what the Atlantic side holds', () => {
  assert.equal(coastsLine([part('atlantic', 0.6014), part('pacific', 0.3986)], 'load', 2024), 'In 2024, 60% of this trade loaded on the Atlantic side (Gulf, Great Lakes and Caribbean included) and 40% on the Pacific side.');
  assert.equal(coastsLine([part('pacific', 0.995), part('atlantic', 0.005)], 'discharge', 2024), 'In 2024, >99% of this trade landed on the Pacific side and 1% on the Atlantic side (Gulf, Great Lakes and Caribbean included).');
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

test('on the data: the voyage and the table under it never contradict each other', () => {
  let drawn = 0;
  for (const f of readdirSync(new URL('../../data/freight/lanes/', import.meta.url)).filter((x) => x.endsWith('.json')))
    for (const lane of data(`freight/lanes/${f}`).lanes.filter((l) => l.coasts)) {
      if (lane.drawn) drawn++;
      const { via, viaAlt } = drawnVoyage(lane);
      const share = (key, id) => lane.coasts.reduce((a, p) => a + (p[key].includes(id) ? p.w : 0), 0);
      // "has to cross" of the voyage: a part of the trade crosses it, or may. "One of", "May also cross": a part of the trade may, never "may cross 0%"
      for (const id of via) assert.ok(share('via', id) + share('alt', id) > 0, `${lane.id}: ${id} is on the voyage and on no part of the trade`);
      for (const id of viaAlt.flat()) assert.ok(share('alt', id) > 0, `${lane.id}: ${id} may be crossed by the voyage, and the table says that no part of the trade may`);
      // what the whole trade has to cross is on the voyage
      for (const id of new Set(lane.coasts.flatMap((p) => p.via))) if (share('via', id) > 0.999) assert.ok(via.includes(id), `${lane.id}: ${id}`);
    }
  assert.ok(drawn > 20, `${drawn} lanes whose ports do not cross the same passages`);
});

test('the page of a lane and the Route finder print the block', () => {
  assert.match(src('components/views/LaneView.tsx'), /<ViaSection [^>]*\{\.\.\.drawnVoyage\(lane\)\}[^>]*lane=\{lane\}/);
  assert.match(src('components/RouteFinder.tsx'), /const \{ via, viaAlt: alsoVia \} = shown \? drawnVoyage\(shown\) : /);
  assert.equal(src('map/modules/lanes.ts').match(/lane\.via|l\.via/g), null, 'the map reads the passages of the line it draws');
  assert.match(src('map/modules/chokepoints.ts'), /const \{ via, viaAlt \} = drawnVoyage\(lane\);\s+apply\(new Set\(via\), null, /);
  assert.match(src('components/RouteFinder.tsx'), /<CoastShares lane=\{shown\} source=\{false\} \/>/);
  const shared = src('components/views/shared.tsx');
  assert.match(shared, /props\.lane && <CoastShares lane=\{props\.lane\} \/>/);
  assert.match(shared, /The pages of the passages count these shares\./);
  // the count at the head of the voyage is that of the passages that every option crosses, and says so where some options cross others; where the passages are those of the main port
  // only, the page lists options that do not cross them, and the words speak of this voyage
  assert.match(shared, /const one = !!props\.lane\?\.drawn;/);
  assert.match(shared, /crossed\{alt\.length > 0 && !one && ' on every option'\}/);
  assert.match(shared, /one \? 'No chokepoint has to be crossed on this voyage\.' : 'No chokepoint is crossed on every option\.'/);
});
