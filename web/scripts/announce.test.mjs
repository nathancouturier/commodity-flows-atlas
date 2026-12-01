/**
 * What the polite status line says (src/lib/announce.ts): `node web/scripts/announce.test.mjs`.
 *
 * The module is pure and imports nothing, so it is run as it is, on facts the test makes: a scripted sequence of choices with the
 * sentence expected at each step, counts that arrive after the facts, before them and never, the line sets each kind of change can
 * move, and the lines the map counts (a mixed lane once, the alternatives of a selected lane or route never, a route that appears
 * twice once). No sentence may hold a number that is not one of the facts' own: nothing is typed in the module. The number of vessel
 * classes of one case is the length of data/freight/vessel-classes.json, read when the test runs.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { MOVES, OPENED_AFTER_MS, SETTLE_CAP_MS, colourLoaded, distinctLines, gather, lanesDrawn, moves, plan, render, say, usable } from '../src/lib/announce.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const CLASSES = JSON.parse(fs.readFileSync(path.resolve(here, '../../data/freight/vessel-classes.json'), 'utf8'));
const CLASS_COUNT = (CLASSES.classes ?? CLASSES).length;

/** Facts of a view with nothing chosen (the page as it loads), with what a case overrides. */
const base = {
  family: 'all',
  familyLabel: 'All commodities',
  familyCount: 40,
  commodity: null,
  commodityName: null,
  measure: 'none',
  colour: null,
  vessels: [],
  vesselNames: [],
  vesselClassCount: CLASS_COUNT,
  page: '',
  pageKind: null,
  isolated: null,
  isolatedName: null,
  title: null,
  year: null,
  flows: true,
  routes: true,
};
const facts = (o = {}) => ({ ...base, ...o });

const copper = { commodity: 'copper', commodityName: 'Copper', family: 'metals', familyLabel: 'Metals & minerals', familyCount: 23 };
const copperColour = { commodity: 'Copper', metric: 'production', year: 2025, source: 'U.S. Geological Survey Mineral Commodity Summaries' };
const capesize = { family: 'freight', familyLabel: 'Freight', vessels: ['capesize', 'newcastlemax', 'vloc'], vesselNames: ['Capesize'], page: 'vessel:capesize', pageKind: 'vessel' };
const china = { isolated: 'CHN', isolatedName: 'China', page: 'country:CHN', pageKind: 'country' };

/** Every digit sequence of a text. */
const numbers = (s) => String(s).match(/\d+/g) ?? [];

/** The numbers the facts and the counts hold: the only ones a sentence may print. */
const own = (b, counts) => new Set([...numbers(JSON.stringify(b)), ...numbers(JSON.stringify(counts))]);

const IMPERATIVE = /^(use|press|click|tap|choose|pick|drag|open|see|try)\b/i;

test('the scripted sequence: what each choice says, with the counts the map drew', () => {
  const steps = [];
  let a = facts();
  const step = (label, next, counts, expected) => {
    const b = facts(next);
    steps.push({ label, a, b, counts });
    assert.equal(say(a, b, counts), expected, label);
    a = b;
  };
  step('a commodity chosen (the colouring follows silently, the commodity speaks first)', { ...copper, measure: 'production' }, { lanes: 142 }, 'Copper: 142 lanes shown.');
  step('the colouring loads: nothing new', { ...copper, measure: 'production', colour: copperColour }, {}, '');
  step('another measure for the same commodity', { ...copper, measure: 'exports', colour: { ...copperColour, metric: 'exports', year: 2024, source: 'CEPII BACI bilateral trade database' } }, {}, 'Copper: countries coloured by exports, 2024, CEPII BACI bilateral trade database.');
  step('the colouring turned off by the visitor', { ...copper, measure: 'none', colour: null }, {}, 'Country colours off.');
  step('the colouring back on', { ...copper, measure: 'production', colour: copperColour }, {}, 'Copper: countries coloured by production, 2025, U.S. Geological Survey Mineral Commodity Summaries.');
  step('the year alone', { ...copper, measure: 'production', colour: copperColour, year: 2019 }, { lanes: 99 }, '');
  step('a country isolated, with a commodity', { ...copper, measure: 'production', colour: copperColour, year: 2019, ...china }, { lanes: 5, routes: 12 }, 'China isolated: 5 lanes and 12 routes shown.');
  step('the country released', { ...copper, measure: 'production', colour: copperColour, year: 2019 }, {}, 'All countries shown.');
  step('the commodity cleared (the family stays)', { ...base, year: 2019, family: 'metals', familyLabel: 'Metals & minerals', familyCount: 23 }, { lanes: 31 }, 'All commodities: 31 lanes shown.');
  step('a family chosen', { ...base, year: 2019, family: 'energy', familyLabel: 'Energy', familyCount: 7 }, {}, 'Energy: 7 commodities.');
  step('a vessel class chosen', { ...capesize, year: 2019 }, { routes: 19 }, 'Routes by vessel class: Capesize. 19 routes shown.');
  step('the classes cleared on the Freight view', { family: 'freight', familyLabel: 'Freight', year: 2019 }, { routes: 296 }, `Freight view: ${CLASS_COUNT} vessel classes, 296 routes shown.`);
  step('a country isolated, with no commodity', { family: 'freight', familyLabel: 'Freight', year: 2019, flows: false, ...china }, { lanes: 0, routes: 41 }, 'China isolated: 41 routes shown.');
  step('the country released by closing its page', { family: 'freight', familyLabel: 'Freight', year: 2019, flows: false }, {}, 'All countries shown.');
  step('the Freight view left for All commodities', { ...base, year: 2019, flows: false }, {}, 'All commodities: 40 commodities.');
  assert.ok(steps.length > 10);
  // no sentence holds a number that is not in its facts or its counts
  for (const { a: x, b, counts } of steps) {
    const s = say(x, b, counts);
    const ok = own(b, counts);
    for (const num of numbers(s)) assert.ok(ok.has(num), `"${s}" holds ${num}, which no fact or count has`);
    assert.ok(!IMPERATIVE.test(s), `"${s}" begins with an imperative`);
  }
});

test('a country isolated with no commodity does not print the number of lanes: they are the largest of each commodity group', () => {
  const b = facts({ ...china });
  assert.deepEqual(plan(facts(), b), { kind: 'isolated', needs: ['lanes', 'routes'] });
  const say2 = (counts) => render(plan(facts(), b), b, counts);
  assert.equal(say2({ routes: 82, lanes: 999 }), 'China isolated: the largest lanes of each commodity group and 82 routes are shown.');
  assert.equal(say2({ routes: 1, lanes: 5 }), 'China isolated: the largest lanes of each commodity group and 1 route are shown.');
  assert.equal(say2({ routes: 0, lanes: 5 }), 'China isolated: the largest lanes of each commodity group and 0 routes are shown.');
  assert.equal(say2({ lanes: 5 }), 'China isolated: the largest lanes of each commodity group are shown.');
  // a country with no lane drawn does not get a sentence that says lanes are shown
  assert.equal(say2({ routes: 0, lanes: 0 }), 'China isolated: 0 lanes and 0 routes shown.');
  // the lanes did not arrive: only what is known is said
  assert.equal(say2({ routes: 3 }), 'China isolated: 3 routes shown.');
  assert.equal(say2({}), 'China isolated.');
  // with a commodity the lanes are counted, and the plan waits for both
  const c = facts({ ...copper, ...china });
  assert.deepEqual(plan(facts(copper), c), { kind: 'isolated', needs: ['lanes', 'routes'] });
  // with the lanes not drawn (Physical flows off, or the Freight view with no commodity) only the routes are counted
  const off = facts({ flows: false, ...china });
  assert.deepEqual(plan(facts({ flows: false }), off), { kind: 'isolated', needs: ['routes'] });
  assert.equal(render(plan(facts({ flows: false }), off), off, { lanes: 7, routes: 2 }), 'China isolated: 2 routes shown.');
});

test('a country page is an isolation: it speaks that sentence and no "Opened"', () => {
  const b = facts({ ...china });
  assert.equal(plan(facts(), b).kind, 'isolated');
  // from one country to another
  const d = facts({ isolated: 'IND', isolatedName: 'India', page: 'country:IND', pageKind: 'country' });
  assert.equal(say(b, d, { routes: 2, lanes: 9 }), 'India isolated: the largest lanes of each commodity group and 2 routes are shown.');
  // a page that is not a country opens: "Opened", with its title
  const lane = facts({ page: 'lane:coal:AUS-JPN', pageKind: 'lane', title: 'Coal: Australia to Japan' });
  assert.deepEqual(plan(facts(), lane), { kind: 'opened', needs: ['title'] });
  assert.equal(render(plan(facts(), lane), lane), 'Opened: Coal: Australia to Japan.');
  // the title that has not arrived is not guessed
  assert.equal(render(plan(facts(), { ...lane, title: null }), { ...lane, title: null }), '');
  // from a country to a lane the isolation is not announced as released: the page that opened is
  assert.equal(plan(b, lane).kind, 'opened');
  assert.equal(plan(b, facts()).kind, 'released');
});

test('a year change alone says nothing, and the first facts say nothing', () => {
  const a = facts({ ...copper, measure: 'production', colour: copperColour, year: 2010 });
  assert.equal(plan(a, { ...a, year: 2011 }), null);
  assert.equal(say(a, { ...a, year: 2011 }, { lanes: 3 }), '');
  assert.equal(say(null, a, { lanes: 3 }), '');
  assert.equal(plan(null, a), null);
  // the colouring clearing and loading again under a year change is not a change of colouring
  assert.equal(plan(a, { ...a, colour: null }), null);
  assert.equal(plan(a, { ...a, colour: { ...copperColour, year: 2009 } }), null);
});

test('a colouring that loads is not "off": only the measure turned to Off says so', () => {
  const on = facts({ ...copper, measure: 'production', colour: copperColour });
  const loading = { ...on, colour: null };
  assert.equal(plan(on, loading), null, 'the colouring clearing while it reloads says nothing');
  const exports = facts({ ...copper, measure: 'exports', colour: null });
  assert.deepEqual(plan(on, exports), { kind: 'colour', needs: ['colour'] });
  assert.equal(render(plan(on, exports), exports), '', 'a colouring that did not load is not described');
  assert.equal(say(on, facts({ ...copper, measure: 'none' })), 'Country colours off.');
  assert.notEqual(say(on, loading), 'Country colours off.');
  // a colouring that is still the one before the change does not satisfy the plan
  assert.equal(colourLoaded({ ...exports, colour: copperColour }), false);
  assert.equal(colourLoaded({ ...exports, colour: { ...copperColour, metric: 'exports' } }), true);
  assert.equal(colourLoaded({ ...exports, colour: { ...copperColour, metric: 'exports', commodity: 'Tin' } }), false);
});

test('the colouring sentence names the year and the source of the table it rests on, and a source that ends with a stop is not doubled', () => {
  const a = facts({ ...copper, measure: 'exports', colour: { ...copperColour, metric: 'exports' } });
  const b = facts({ ...copper, measure: 'production', colour: copperColour });
  const s = say(a, b);
  assert.match(s, new RegExp(String(copperColour.year)));
  assert.ok(s.includes(copperColour.source));
  const withStop = facts({ ...copper, measure: 'production', colour: { ...copperColour, source: 'A survey, 1st ed.' } });
  assert.equal(say(a, withStop), 'Copper: countries coloured by production, 2025, A survey, 1st ed.');
});

test('a commodity says its lanes; with no count it says its name; "All commodities" when it is cleared', () => {
  const b = facts(copper);
  assert.equal(say(facts(), b, { lanes: 1 }), 'Copper: 1 lane shown.');
  assert.equal(say(facts(), b, { lanes: 0 }), 'Copper: 0 lanes shown.');
  assert.equal(say(facts(), b, { lanes: 2 }), 'Copper: 2 lanes shown.');
  assert.equal(say(facts(), b, {}), 'Copper.');
  assert.equal(say(facts(), b, { lanes: null }), 'Copper.');
  assert.equal(say(b, facts({ family: 'metals', familyLabel: 'Metals & minerals' }), { lanes: 5 }), 'All commodities: 5 lanes shown.');
  // a commodity of another family: the family follows it and the commodity speaks
  assert.equal(plan(facts({ family: 'energy' }), b).kind, 'commodity');
  // a header that clears the commodity is a family
  assert.equal(plan(b, facts({ family: 'energy', familyLabel: 'Energy', familyCount: 7 })).kind, 'family');
  assert.equal(plan(b, facts()).kind, 'family');
});

test('singular and plural of every count', () => {
  const lanesOnly = (k) => say(facts(), facts(copper), { lanes: k });
  assert.equal(lanesOnly(1), 'Copper: 1 lane shown.');
  assert.equal(lanesOnly(3), 'Copper: 3 lanes shown.');
  const v = (k) => say(facts(), facts(capesize), { routes: k });
  assert.equal(v(1), 'Routes by vessel class: Capesize. 1 route shown.');
  assert.equal(v(2), 'Routes by vessel class: Capesize. 2 routes shown.');
  const fam = (k) => say(facts(), facts({ family: 'softs', familyLabel: 'Softs & agriculture', familyCount: k }));
  assert.equal(fam(1), 'Softs & agriculture: 1 commodity.');
  assert.equal(fam(4), 'Softs & agriculture: 4 commodities.');
  assert.equal(fam(0), 'Softs & agriculture.', 'the catalogue is not loaded: no count is guessed');
  const f = (k, r) => say(facts(capesize), facts({ family: 'freight', familyLabel: 'Freight', vesselClassCount: k }), { routes: r });
  assert.equal(f(1, 1), 'Freight view: 1 vessel class, 1 route shown.');
  assert.equal(f(2, 2), 'Freight view: 2 vessel classes, 2 routes shown.');
  assert.equal(f(0, null), 'Freight view.');
  assert.equal(f(CLASS_COUNT, null), `Freight view: ${CLASS_COUNT} vessel classes.`);
  const iso = (k, r) => say(facts(copper), facts({ ...copper, ...china }), { lanes: k, routes: r });
  assert.equal(iso(1, 1), 'China isolated: 1 lane and 1 route shown.');
  assert.equal(iso(2, 3), 'China isolated: 2 lanes and 3 routes shown.');
  assert.equal(iso(null, null), 'China isolated.');
  assert.equal(iso(4, null), 'China isolated: 4 lanes shown.');
  assert.equal(iso(null, 4), 'China isolated: 4 routes shown.');
});

test('several vessel classes are named, joined; a class list that is not loaded does not print a count of its length', () => {
  const b = facts({ ...capesize, vesselNames: ['Panamax', 'Kamsarmax'] });
  assert.equal(say(facts(), b, { routes: 6 }), 'Routes by vessel class: Panamax, Kamsarmax. 6 routes shown.');
  assert.equal(say(facts(), b, {}), 'Routes by vessel class: Panamax, Kamsarmax.');
});

test('the vessel classes cleared anywhere but the Freight view are spoken by the next rule that matches', () => {
  // picking a commodity clears the classes: the commodity speaks, not "Freight view"
  const from = facts(capesize);
  const to = facts({ ...copper });
  assert.equal(plan(from, to).kind, 'commodity');
  // a family header that clears them
  assert.equal(plan(from, facts({ family: 'energy', familyLabel: 'Energy', familyCount: 7 })).kind, 'family');
  // cleared with the family left on Freight: the Freight view
  assert.equal(plan(from, facts({ family: 'freight', familyLabel: 'Freight' })).kind, 'freight');
  // the Freight tab picked with no class: the Freight view, with the routes
  assert.deepEqual(plan(facts(), facts({ family: 'freight', familyLabel: 'Freight' })), { kind: 'freight', needs: ['routes'] });
});

test('no sentence of any kind begins with an imperative, and every sentence that holds the year of data holds its source', () => {
  const kinds = [
    [facts(), facts(capesize), { routes: 4 }],
    [facts(capesize), facts({ family: 'freight', familyLabel: 'Freight' }), { routes: 4 }],
    [facts(), facts(china), { routes: 4, lanes: 6 }],
    [facts(china), facts(), {}],
    [facts(copper), facts({ ...copper, measure: 'production', colour: copperColour }), {}],
    [facts({ ...copper, measure: 'production', colour: copperColour }), facts({ ...copper, measure: 'none' }), {}],
    [facts(), facts(copper), { lanes: 4 }],
    [facts(), facts({ family: 'energy', familyLabel: 'Energy', familyCount: 7 }), {}],
    [facts(), facts({ page: 'lane:x', pageKind: 'lane', title: 'Coal: A to B' }), {}],
  ];
  const seen = new Set();
  for (const [a, b, counts] of kinds) {
    const p = plan(a, b);
    assert.ok(p, 'every kind is reached');
    seen.add(p.kind);
    const s = render(p, b, counts);
    assert.ok(s.length > 0);
    assert.ok(!IMPERATIVE.test(s), s);
    assert.ok(s.endsWith('.'), s);
    // nothing is typed in the module: every number of the sentence is one of the facts' or the counts'
    for (const num of numbers(s)) assert.ok(own(b, counts).has(num), `"${s}" holds ${num}, which no fact or count has`);
    // a year of data in a sentence comes with the source it was read from
    if (p.kind === 'colour') assert.ok(s.includes(String(b.colour.year)) && s.includes(b.colour.source), s);
  }
  assert.deepEqual([...seen].sort(), ['colour', 'colour-off', 'commodity', 'family', 'freight', 'isolated', 'opened', 'released', 'vessels']);
});

test('counts that arrive after the facts: the sentence waits for the count of its own change and never uses an older one', () => {
  const a = facts();
  const b = facts(copper);
  const p = plan(a, b);
  assert.deepEqual(p.needs, ['lanes']);
  // the change raised the stamp of the lanes to 4; the map drew before it, at stamp 3
  const required = { lanes: 4, routes: 2 };
  const old = { lanes: { n: 77, stamp: 3 }, routes: { n: 5, stamp: 2 } };
  let g = gather(p, b, old, required);
  assert.equal(g.complete, false);
  assert.equal(g.counts.lanes, null, 'a count that predates the change is not used');
  assert.equal(render(p, b, g.counts), 'Copper.', 'with none, the sentence has no count');
  // the map draws for the change
  g = gather(p, b, { ...old, lanes: { n: 142, stamp: 4 } }, required);
  assert.equal(g.complete, true);
  assert.equal(render(p, b, g.counts), 'Copper: 142 lanes shown.');
  // a later change raised the stamp again: a count that carries it is for the view as it is now
  g = gather(p, b, { ...old, lanes: { n: 140, stamp: 5 } }, required);
  assert.equal(g.complete, true);
  assert.equal(g.counts.lanes, 140);
});

test('counts that arrive before the facts raise the stamp: they are old', () => {
  // the map drew first (stamp 0), then the change raised the stamp: the drawn count is not the change's
  assert.equal(usable({ n: 12, stamp: 0 }, 1), null);
  assert.equal(usable({ n: 12, stamp: 1 }, 1), 12);
  assert.equal(usable({ n: 12, stamp: 2 }, 1), 12);
  assert.equal(usable(undefined, 1), null);
  assert.equal(usable({ n: 0, stamp: 1 }, 1), 0, 'zero lines drawn is a count');
  // a plan made before any stamp was raised for its key (0) can use whatever is drawn
  assert.equal(usable({ n: 3, stamp: 0 }, 0), 3);
});

test('counts that never arrive: after the cap the sentence is spoken without them', () => {
  assert.equal(typeof SETTLE_CAP_MS, 'number');
  assert.ok(SETTLE_CAP_MS > 0 && SETTLE_CAP_MS <= 10_000);
  assert.equal(typeof OPENED_AFTER_MS, 'number');
  assert.ok(OPENED_AFTER_MS < SETTLE_CAP_MS);
  const b = facts(capesize);
  const p = plan(facts(), b);
  const g = gather(p, b, {}, { lanes: 1, routes: 1 });
  assert.equal(g.complete, false);
  // the caller speaks at the cap with what it has
  assert.equal(render(p, b, g.counts), 'Routes by vessel class: Capesize.');
  // both counts of an isolation: one that arrived and one that did not
  const c = facts({ ...copper, ...china });
  const q = plan(facts(copper), c);
  const half = gather(q, c, { lanes: { n: 6, stamp: 3 } }, { lanes: 3, routes: 3 });
  assert.equal(half.complete, false);
  assert.equal(render(q, c, half.counts), 'China isolated: 6 lanes shown.');
});

test('the colouring and the title are things a sentence waits for', () => {
  const on = facts({ ...copper, measure: 'production', colour: copperColour });
  const p = plan(facts({ ...copper, measure: 'exports', colour: { ...copperColour, metric: 'exports' } }), on);
  assert.deepEqual(p, { kind: 'colour', needs: ['colour'] });
  assert.equal(gather(p, on, {}, {}).complete, true);
  assert.equal(gather(p, { ...on, colour: null }, {}, {}).complete, false);
  const lane = facts({ page: 'lane:a', pageKind: 'lane', title: 'A' });
  const o = plan(facts(), lane);
  assert.equal(gather(o, lane, {}, {}).complete, true);
  assert.equal(gather(o, { ...lane, title: null }, {}, {}).complete, false);
});

test('moves: what each kind of change can move', () => {
  const a = facts({ ...copper, measure: 'production', colour: copperColour, year: 2010 });
  const sorted = (x) => [...x].sort();
  assert.deepEqual(moves(null, a), []);
  assert.deepEqual(moves(a, a), []);
  assert.deepEqual(sorted(moves(a, { ...a, year: 2011 })), ['lanes'], 'a year moves the lanes and not the routes');
  assert.deepEqual(sorted(moves(a, { ...a, vessels: ['vlcc'], vesselNames: ['VLCC'] })), ['lanes', 'routes'], 'a vessel class moves both');
  assert.deepEqual(sorted(moves(a, { ...a, page: 'lane:x', pageKind: 'lane' })), ['lanes', 'routes'], 'any selection moves both');
  assert.deepEqual(sorted(moves(a, { ...a, page: 'country:CHN', pageKind: 'country', isolated: 'CHN' })), ['lanes', 'routes']);
  assert.deepEqual(sorted(moves(a, { ...a, commodity: null, commodityName: null })), ['lanes']);
  assert.deepEqual(sorted(moves(a, { ...a, family: 'energy' })), ['lanes']);
  assert.deepEqual(sorted(moves(a, { ...a, flows: false })), ['lanes'], 'Physical flows moves the lanes');
  assert.deepEqual(sorted(moves(a, { ...a, routes: false })), ['routes'], 'Freight routes moves the routes');
  // what moves nothing: the measure, the colouring, the title, the names
  assert.deepEqual(moves(a, { ...a, measure: 'exports' }), []);
  assert.deepEqual(moves(a, { ...a, colour: null }), []);
  assert.deepEqual(moves(a, { ...a, title: 'x', commodityName: 'y', familyCount: 1, vesselClassCount: 3 }), []);
  // every row of the table is a row of the facts it names, and names only the two sets
  for (const keys of Object.values(MOVES)) for (const k of keys) assert.ok(k === 'lanes' || k === 'routes');
});

test('lanesDrawn follows lanes.ts: Physical flows on, and a commodity or a tab that is not Freight', () => {
  assert.equal(lanesDrawn(facts()), true);
  assert.equal(lanesDrawn(facts({ flows: false })), false);
  assert.equal(lanesDrawn(facts({ family: 'freight' })), false);
  assert.equal(lanesDrawn(facts({ family: 'freight', commodity: 'copper' })), true);
});

/** A feature as the layer modules make it. */
const f = (id, kind, extra = {}) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: [] }, properties: { id, kind, ...extra } });

test('distinctLines: the lines the map draws, not its features', () => {
  assert.equal(distinctLines([], 'lane'), 0);
  assert.equal(distinctLines([], 'route'), 0);
  // a mixed lane is one lane, drawn dashed
  assert.equal(distinctLines([f('coal:AUS-JPN', 'lane', { dash: true, soft: true }), f('coal:AUS-CHN', 'lane')], 'lane'), 2);
  // the alternative routings of a selected lane carry the lane's id and kind
  assert.equal(distinctLines([f('coal:AUS-JPN', 'lane'), f('coal:AUS-JPN', 'lane', { dash: true }), f('coal:AUS-JPN', 'lane', { dash: true }), f('coal:AUS-CHN', 'lane')], 'lane'), 2);
  // the `alt` features of a route are another kind, and their id ends with :alt
  assert.equal(distinctLines([f('R1', 'route'), f('R1:alt', 'alt'), f('R2', 'route')], 'route'), 2);
  assert.equal(distinctLines([f('R1:alt', 'alt')], 'route'), 0);
  assert.equal(distinctLines([f('R1:alt', 'route')], 'route'), 1, 'an id with :alt that is of the kind counts as its route');
  // a route that appears twice (two parts of one geometry) is one route
  assert.equal(distinctLines([f('R1', 'route'), f('R1', 'route'), f('R2', 'route')], 'route'), 2);
  // a set holds one kind: another kind is not counted
  assert.equal(distinctLines([f('a', 'lane'), f('b', 'route'), f('c', 'land')], 'land'), 1);
  assert.equal(distinctLines([f('a', 'lane')], 'route'), 0);
});
