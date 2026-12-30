/**
 * What share of a trade of the United States crosses each passage (on the page of its lane and in the Route finder), and what the voyages to the other ports of a lane cross (src/lib/coasts.ts):
 * `node --test web/scripts/coasts.test.mjs`. On the data, the shares are those that the page of each passage counts.
 */
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';
import { coastsLine, drawnVoyage, oneVoyage, optionLine, otherPortsLine, partnerCoastLine, passageShares, sharePercent } from '../src/lib/coasts.ts';

const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), 'utf8');
const data = (p) => JSON.parse(readFileSync(new URL(`../../data/${p}`, import.meta.url), 'utf8'));
const part = (c, w, via = [], alt = []) => ({ c, w, via, alt });
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);
// altOptions() of lib/freight.ts, which imports the data: Malacca with Singapore, Lombok with Makassar, any other passage by itself
const pairOf = { malacca: 'singapore', lombok: 'makassar' };
const options = (list) => list.filter((id) => !Object.entries(pairOf).some(([a, b]) => b === id && list.includes(a))).map((id) => (list.includes(pairOf[id]) ? [id, pairOf[id]] : [id]));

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

test('the other ports of a lane that do not cross what the voyage drawn crosses: a sentence says what the voyage to each crosses', () => {
  const words = { passage: (id) => id.toUpperCase(), options };
  const say = (lane) => otherPortsLine(lane, (id) => `port ${id}`, words);
  const opt = (load, discharge, via, viaAlt) => ({ load, discharge, via, ...(viaAlt && { viaAlt }), nm: 1, days: 1, w: null });
  const tail = ' A passage that only some of these voyages cross counts as "may cross" on its own page.';
  const coal = { d: 'GTM', flow: { v: 1 }, load: ['BO'], discharge: ['Q'], via: [], viaAlt: [['panama']], drawn: { via: ['panama'], viaAlt: [] }, opts: [opt('BO', 'S', [])] };
  assert.equal(say(coal), `To port S, the voyage has to cross no chokepoint.${tail}`);
  // the ports that cross the same passages are one sentence, one that crosses those of the voyage drawn is not said, and both ends are named where both change
  const many = { ...coal, drawn: { via: ['bosphorus', 'gibraltar'], viaAlt: [] }, opts: [opt('BO', 'S', []), opt('BO', 'T', []), opt('BO', 'U', ['bosphorus', 'gibraltar']), opt('CO', 'S', ['gibraltar'])] };
  assert.equal(say(many), `To port S or to port T, the voyage has to cross no chokepoint. From port CO to port S, the voyage has to cross: GIBRALTAR.${tail}`);
  // a trade on two coasts of the United States: its table has the shares of the coasts, and only another port of the partner is left to say
  const fuel = { ...coal, load: ['H'], coasts: [part('atlantic', 0.88, [], ['panama']), part('pacific', 0.12)], opts: [opt('LA', 'Q', []), opt('H', 'S', [])] };
  assert.equal(say(fuel), 'To port S, the voyage has to cross no chokepoint.');
  assert.equal(say({ ...fuel, d: 'USA', load: ['Q'], discharge: ['H'], opts: [opt('Q', 'LA', []), opt('S', 'H', [])] }), 'From port S, the voyage has to cross no chokepoint.');
  // nothing to say: no other port, or one that crosses the same passages
  assert.equal(say({ ...coal, opts: undefined }), null);
  assert.equal(say({ ...coal, drawn: undefined, via: ['panama'], viaAlt: [], opts: [opt('BO', 'S', ['panama'])] }), null);
  // a port whose voyage crosses more than the one drawn is said too: crude oil of the Emirates leaves Fujairah, outside the Gulf, or Das Island, inside it
  const crude = { ...coal, drawn: { via: ['malacca', 'korea-strait'], viaAlt: [] }, opts: [opt('DAS', 'Q', ['hormuz', 'malacca', 'korea-strait']), opt('BO', 'Y', ['malacca'])] };
  assert.equal(say(crude), `From port DAS, the voyage has to cross: HORMUZ, MALACCA, KOREA-STRAIT. To port Y, the voyage has to cross: MALACCA.${tail}`);
  // straits of which the voyage takes one, or which it may cross: "no chokepoint" is for a voyage that crosses none
  const fuel2 = { ...coal, drawn: { via: ['torres'], viaAlt: [['luzon']] } };
  const to = (via, viaAlt) => say({ ...fuel2, opts: [opt('BO', 'M', via, viaAlt)] }).replace(tail, '');
  assert.equal(to([], [['sunda', 'lombok', 'singapore']]), 'To port M, the voyage has to cross one of: SUNDA, LOMBOK, SINGAPORE.');
  assert.equal(to(['cape'], [['sunda', 'lombok', 'makassar'], ['taiwan', 'luzon']]), 'To port M, the voyage has to cross: CAPE; one of: SUNDA, LOMBOK with MAKASSAR; one of: TAIWAN, LUZON.');
  assert.equal(to([], [['korea-strait']]), 'To port M, the voyage has to cross no chokepoint; it may cross: KOREA-STRAIT.');
  assert.equal(to(['torres'], [['panama']]), 'To port M, the voyage has to cross: TORRES; it may cross: PANAMA.', 'the same passages, and one that the voyage drawn does not name');
  assert.equal(say({ ...fuel2, opts: [opt('BO', 'M', ['torres'], [['luzon']])] }), null, 'the same passages');
  const either = { ...coal, drawn: { via: ['lombok'], viaAlt: [['taiwan', 'luzon']] } };
  assert.equal(say({ ...either, opts: [opt('BO', 'M', ['lombok'], [['luzon', 'taiwan']])] }), null, 'the same choice, the shorter way first on each');
  assert.equal(say({ ...either, opts: [opt('BO', 'M', ['lombok'])] }).replace(tail, ''), 'To port M, the voyage has to cross: LOMBOK.', 'a port short of the two straits of which the voyage drawn takes one');
  // the pages of the passages do not count a trade by sea and overland, nor one with no tonnage in the year: the last words are not said
  assert.equal(say({ ...coal, mode: 'mixed' }), 'To port S, the voyage has to cross no chokepoint.');
  assert.equal(say({ ...coal, flow: { v: 0 } }), 'To port S, the voyage has to cross no chokepoint.');
  // the line of the Route finder has the same words
  assert.deepEqual([opt('BO', 'M', ['cape'], [['sunda', 'lombok'], ['panama']]), opt('BO', 'M', [], [['sunda', 'lombok']]), opt('BO', 'M', ['suez']), opt('BO', 'M', [])].map((o) => optionLine(o, words)),
    ['via CAPE; one of: SUNDA, LOMBOK; may cross: PANAMA', 'one of: SUNDA, LOMBOK', 'via SUEZ', 'no chokepoint']);
  assert.deepEqual([coal, { via: [], coasts: fuel.coasts }, { via: [], viaAlt: [['panama']] }].map(oneVoyage), [true, true, false]);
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

test('on the data: a lane with other ports speaks of the voyage drawn, and names every passage that the voyages to those ports cross', () => {
  const pages = data('freight/chokepoint-lanes.json').chokepoints;
  const counted = Object.fromEntries(Object.entries(pages).map(([id, rows]) => [id, new Map(rows.map(([g, o, d, mt, must]) => [`${g}:${o}-${d}`, { mt, must }]))]));
  const words = { passage: (id) => `<${id}>`, options };
  const naked = { passage: (id) => id, options };
  let n = 0;
  let open_ = 0;
  for (const f of readdirSync(new URL('../../data/freight/lanes/', import.meta.url)).filter((x) => x.endsWith('.json')))
    for (const lane of data(`freight/lanes/${f}`).lanes.filter((l) => !l.coasts)) {
      const line = otherPortsLine(lane, (id) => id, words);
      assert.equal(line !== null, !!lane.drawn, `${lane.id}: ${line}`);
      if (!lane.drawn) {
        assert.ok((lane.opts ?? []).every((o) => !('viaAlt' in o)), lane.id);
        continue;
      }
      n++;
      const open = new Set((lane.viaAlt ?? []).flat());
      const named = new Set([...lane.drawn.via, ...lane.drawn.viaAlt.flat(), ...[...line.matchAll(/<([^>]+)>/g)].map((m) => m[1])]);
      for (const id of [...lane.via, ...open]) assert.ok(named.has(id), `${lane.id}: the page does not name ${id}`);
      // the last words hold for the trades that the pages of the passages count, and only for them
      const last = line.endsWith('A passage that only some of these voyages cross counts as "may cross" on its own page.');
      for (const id of open) {
        const at = counted[id].get(lane.id);
        // the lane rounds the customs tonnage, the file of the passages the pair's, which has one decimal of a thousand tonnes: at 500 t the first can print no tonnage and the second 0.001 Mt
        if (!last && lane.flow.v === 0 && at) assert.deepEqual(at, { mt: 0.001, must: 0 }, `${lane.id}: ${id}`);
        else assert.equal(at?.must, last ? 0 : undefined, `${lane.id}: ${id}`);
      }
      if (!last) open_++;
      // the page of a passage that the voyage drawn crosses, and another port avoids, counts the trade as "may cross"
      for (const id of lane.drawn.via) assert.ok(lane.via.includes(id) || open.has(id), `${lane.id}: ${id}`);
      if (lane.altNote) assert.match(lane.altNote, /^No practical sea alternative between the main ports: /, lane.id);
    }
  assert.ok(n > 20 && open_ > 0 && open_ < n / 2, `${n} lanes, ${open_} that the pages of the passages do not count`);
  // the coal that Colombia sells to Guatemala is drawn through the canal, and can land on the Caribbean
  const lane = (g, id) => data(`freight/lanes/${g}.json`).lanes.find((l) => l.id === `${g}:${id}`);
  const say = (l) => otherPortsLine(l, (id) => id, naked).replace(' A passage that only some of these voyages cross counts as "may cross" on its own page.', '');
  const coal = lane('coal', 'COL-GTM');
  assert.deepEqual([drawnVoyage(coal).via, say(coal)], [['panama'], 'To GTSTC, the voyage has to cross no chokepoint.']);
  // crude oil of the Emirates is drawn from Fujairah, outside the Gulf, and Das Island is inside it
  const crude = lane('crude-oil', 'ARE-KOR');
  assert.ok(!drawnVoyage(crude).via.includes('hormuz') && say(crude).startsWith('From AEDAS, the voyage has to cross: hormuz, '), say(crude));
  // a ship from Singapore to Melbourne takes one of the straits of Indonesia: it is not said to cross none
  assert.equal(say(lane('refined-products', 'SGP-AUS')), 'To AUMEL, the voyage has to cross one of: sunda, lombok, singapore.');
});

test('the page of a lane and the Route finder print the block', () => {
  assert.match(src('components/views/LaneView.tsx'), /<ViaSection\s[^/]*\{\.\.\.drawnVoyage\(lane\)\}[^/]*lane=\{lane\}\s+others=\{otherPortsLine\(lane, /);
  assert.match(src('components/views/LaneView.tsx'), /\{ passage: chokepointName, options: altOptions \}\)\}/);
  // the card lists every other port with its passages: the sentence is not said again there
  assert.match(src('components/RouteFinder.tsx'), /\{\(shown\.drawn \|\| o\.via\.length > 0\) && ` · \$\{optionLine\(o, \{ passage: chokepointName, options: altOptions \}\)\}`\}/);
  assert.equal(src('components/RouteFinder.tsx').includes('otherPortsLine'), false);
  // the card of a trade that the map does not draw has the passages of every port and names the main ones: it says what "may also cross" means
  assert.match(src('components/RouteFinder.tsx'), /\{!shown && !pair\.lane && alsoVia\.some\(\(l\) => altOptions\(l\)\.length === 1\) && \(\s+<p class="rf-small">"May also cross": the trade can also use ports that this card does not name, or a route of similar length\. A passage that only some of these voyages cross is listed here, even when the voyage between the ports named has to cross it\.<\/p>/);
  assert.match(src('components/RouteFinder.tsx'), /const \{ via, viaAlt: alsoVia \} = shown \? drawnVoyage\(shown\) : /);
  assert.equal(src('map/modules/lanes.ts').match(/lane\.via|l\.via/g), null, 'the map reads the passages of the line it draws');
  assert.match(src('map/modules/chokepoints.ts'), /const \{ via, viaAlt \} = drawnVoyage\(lane\);\s+apply\(new Set\(via\), null, /);
  assert.match(src('components/RouteFinder.tsx'), /<CoastShares lane=\{shown\} source=\{false\} \/>/);
  const shared = src('components/views/shared.tsx');
  assert.match(shared, /props\.lane && <CoastShares lane=\{props\.lane\} \/>/);
  assert.match(shared, /The pages of the passages count these shares\./);
  assert.match(shared, /\{props\.others && <p class="le-note">\{props\.others\}<\/p>\}/);
  // the count at the head of the voyage is that of the passages that every option crosses, and says so where some options cross others; where the passages are those of the main port
  // only, or a table under them gives the shares of the trade, the words speak of this voyage
  assert.match(shared, /const one = !!props\.lane && oneVoyage\(props\.lane\);/);
  assert.match(shared, /crossed\{alt\.length > 0 && !one && ' on every option'\}/);
  assert.match(shared, /one \? 'No chokepoint has to be crossed on this voyage\.' : 'No chokepoint is crossed on every option\.'/);
});
