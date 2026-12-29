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
import { ACT_WINDOW_MS, MAY_USE_NOTE, MOVES, OPENED_AFTER_MS, OPENED_CAP_MS, SETTLE_CAP_MS, announced, chokepointDescription, colourLoaded, describe, distinctLines, followsAct, gather, isActKey, landDrawn, lanesDrawn, lastAct, moves, noteAct, plan, render, say, settled, titleIsId, usable } from '../src/lib/announce.ts';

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
  allRoutes: false,
  chokepoints: true,
  infrastructure: true,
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
  step('a commodity chosen (the colouring follows silently, the commodity speaks first)', { ...copper, measure: 'production' }, { lanes: 142, land: 0 }, 'Copper: 142 seaborne lanes shown.');
  step('the colouring loads: nothing new', { ...copper, measure: 'production', colour: copperColour }, {}, '');
  step('another measure for the same commodity', { ...copper, measure: 'exports', colour: { ...copperColour, metric: 'exports', year: 2024, source: 'CEPII BACI bilateral trade database' } }, {}, 'Copper: countries coloured by exports, 2024, CEPII BACI bilateral trade database.');
  step('the colouring turned off by the visitor', { ...copper, measure: 'none', colour: null }, {}, 'Country colours off.');
  step('the colouring back on', { ...copper, measure: 'production', colour: copperColour }, {}, 'Copper: countries coloured by production, 2025, U.S. Geological Survey Mineral Commodity Summaries.');
  step('the year alone', { ...copper, measure: 'production', colour: copperColour, year: 2019 }, { lanes: 99 }, '');
  step('a country isolated, with a commodity', { ...copper, measure: 'production', colour: copperColour, year: 2019, ...china }, { lanes: 5, land: 0, routes: 12 }, 'China isolated: 5 seaborne lanes and 12 routes shown.');
  step('the country released', { ...copper, measure: 'production', colour: copperColour, year: 2019 }, {}, 'All countries shown.');
  step('the commodity cleared (the family stays)', { ...base, year: 2019, family: 'metals', familyLabel: 'Metals & minerals', familyCount: 23 }, { lanes: 31 }, 'All commodities: 31 seaborne lanes shown.');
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
  // one of the two counts it needs is missing: none is printed
  assert.equal(say2({ lanes: 5 }), 'China isolated.');
  // a country with no lane drawn does not get a sentence that says lanes are shown
  assert.equal(say2({ routes: 0, lanes: 0 }), 'China isolated: 0 seaborne lanes and 0 routes shown.');
  assert.equal(say2({ routes: 3 }), 'China isolated.');
  assert.equal(say2({}), 'China isolated.');
  // with a commodity the lanes are counted, and the plan waits for both
  const c = facts({ ...copper, ...china });
  assert.deepEqual(plan(facts(copper), c), { kind: 'isolated', needs: ['lanes', 'land', 'routes'] });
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
  assert.equal(say(facts(), b, { lanes: 1, land: 0 }), 'Copper: 1 seaborne lane shown.');
  assert.equal(say(facts(), b, { lanes: 0, land: 0 }), 'Copper: no seaborne lanes and no overland or pipeline flows shown.');
  assert.equal(say(facts(), b, { lanes: 2, land: 0 }), 'Copper: 2 seaborne lanes shown.');
  assert.equal(say(facts(), b, {}), 'Copper.');
  assert.equal(say(facts(), b, { lanes: null }), 'Copper.');
  assert.equal(say(b, facts({ family: 'metals', familyLabel: 'Metals & minerals' }), { lanes: 5 }), 'All commodities: 5 seaborne lanes shown.');
  // a commodity of another family: the family follows it and the commodity speaks
  assert.equal(plan(facts({ family: 'energy' }), b).kind, 'commodity');
  // a header that clears the commodity is a family
  assert.equal(plan(b, facts({ family: 'energy', familyLabel: 'Energy', familyCount: 7 })).kind, 'family');
  assert.equal(plan(b, facts()).kind, 'family');
});

test('singular and plural of every count', () => {
  const lanesOnly = (k) => say(facts(), facts(copper), { lanes: k, land: 0 });
  assert.equal(lanesOnly(1), 'Copper: 1 seaborne lane shown.');
  assert.equal(lanesOnly(3), 'Copper: 3 seaborne lanes shown.');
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
  const iso = (k, r) => say(facts(copper), facts({ ...copper, ...china }), { lanes: k, land: 0, routes: r });
  assert.equal(iso(1, 1), 'China isolated: 1 seaborne lane and 1 route shown.');
  assert.equal(iso(2, 3), 'China isolated: 2 seaborne lanes and 3 routes shown.');
  assert.equal(iso(null, null), 'China isolated.');
  assert.equal(iso(4, null), 'China isolated.', 'a count that is missing takes the others with it');
  assert.equal(iso(null, 4), 'China isolated.');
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
  assert.deepEqual(p.needs, ['lanes', 'land']);
  // the change raised the stamp of the lanes to 4; the map drew before it, at stamp 3
  const required = { lanes: 4, routes: 2, land: 4 };
  const old = { lanes: { n: 77, stamp: 3 }, routes: { n: 5, stamp: 2 }, land: { n: 9, stamp: 3 } };
  let g = gather(p, b, old, required);
  assert.equal(g.complete, false);
  assert.equal(g.counts.lanes, null, 'a count that predates the change is not used');
  assert.equal(g.counts.land, null);
  assert.equal(render(p, b, g.counts), 'Copper.', 'with none, the sentence has no count');
  // the map draws the lanes for the change: the overland flows are still awaited
  g = gather(p, b, { ...old, lanes: { n: 142, stamp: 4 } }, required);
  assert.equal(g.complete, false, 'the sentence waits for the overland flows as it waits for the lanes');
  // and then the overland flows
  g = gather(p, b, { ...old, lanes: { n: 142, stamp: 4 }, land: { n: 0, stamp: 4 } }, required);
  assert.equal(g.complete, true);
  assert.equal(render(p, b, g.counts), 'Copper: 142 seaborne lanes shown.');
  // a later change raised the stamp again: a count that carries it is for the view as it is now
  g = gather(p, b, { ...old, lanes: { n: 140, stamp: 5 }, land: { n: 2, stamp: 5 } }, required);
  assert.equal(g.complete, true);
  assert.equal(g.counts.lanes, 140);
  assert.equal(render(p, b, g.counts), 'Copper: 140 seaborne lanes and 2 overland or pipeline flows shown.');
  // a view that cannot draw overland flows (no commodity, or Physical flows off) does not wait for them
  assert.deepEqual(plan(facts(copper), facts({ family: 'metals', familyLabel: 'Metals & minerals' })).needs, ['lanes']);
  assert.deepEqual(plan(facts(), facts({ ...copper, flows: false })).needs, ['lanes']);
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
  assert.equal(render(q, c, half.counts), 'China isolated.', 'a count that arrived is not printed beside one that did not');
});

test('a page that opened waits ten seconds for its title, a sentence of counts two for its counts, on a made clock', () => {
  assert.equal(OPENED_CAP_MS, 10_000);
  assert.ok(OPENED_CAP_MS > SETTLE_CAP_MS, 'the title of a page can come later than a count');
  // what Status.tsx does with one plan: it asks `settled` at every tick and speaks when it says done; `title` is the time the title arrives (null: never)
  const run = (kind, title, { second = null } = {}) => {
    const said = [];
    const lane = (t) => facts({ page: 'lane:a', pageKind: 'lane', title: t });
    let pending = { plan: plan(facts(), lane(null)), since: 0, id: 1 };
    assert.equal(pending.plan.kind, kind);
    for (let now = 0; now <= 20_000; now += 100) {
      if (second != null && now === second) pending = { plan: plan(facts(), facts({ page: 'route:b', pageKind: 'route', title: null })), since: now, id: 2 };
      if (!pending) continue;
      const b = pending.id === 1 ? lane(title != null && now >= title ? 'Lane A' : null) : facts({ page: 'route:b', pageKind: 'route', title: 'Route B' });
      const { counts, complete } = gather(pending.plan, b, {}, {});
      const s = settled(pending.plan, pending.since, now, complete);
      if (!s.done) continue;
      const text = render(pending.plan, b, counts);
      if (text) said.push([now, text]);
      pending = null;
    }
    return said;
  };
  assert.deepEqual(run('opened', 3000), [[3000, 'Opened: Lane A.']], 'a title at three seconds is said once');
  assert.deepEqual(run('opened', 9000), [[9000, 'Opened: Lane A.']]);
  assert.deepEqual(run('opened', 11_000), [], 'a title at eleven seconds is too late: nothing is said');
  assert.deepEqual(run('opened', null), [], 'no title: nothing is said');
  // a second act before the title replaces the first: only the second page is said
  assert.deepEqual(run('opened', 3000, { second: 1000 }), [[1000, 'Opened: Route B.']]);
  // the caps are per plan: the sentence of counts stops waiting at two seconds, the page at ten
  const counted = plan(facts(), facts(capesize));
  assert.equal(settled(counted, 0, SETTLE_CAP_MS - 1, false).done, false);
  assert.equal(settled(counted, 0, SETTLE_CAP_MS, false).done, true);
  const opened = plan(facts(), facts({ page: 'lane:a', pageKind: 'lane', title: null }));
  assert.equal(settled(opened, 0, SETTLE_CAP_MS, false).done, false, 'the two-second cap does not apply to a page that waits for its title');
  assert.equal(settled(opened, 0, OPENED_CAP_MS - 1, false).done, false);
  assert.equal(settled(opened, 0, OPENED_CAP_MS, false).done, true);
  assert.equal(settled(opened, 500, 600, true).done, true, 'complete: said at once');
  assert.equal(settled(opened, 500, 600, false).wait, 500 + OPENED_CAP_MS - 600);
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
  assert.deepEqual(sorted(moves(a, { ...a, year: 2011 })), ['land', 'lanes'], 'a year moves the lanes and the overland flows, not the routes');
  assert.deepEqual(sorted(moves(a, { ...a, vessels: ['vlcc'], vesselNames: ['VLCC'] })), ['lanes', 'routes'], 'a vessel class moves the lanes and the routes, not the overland flows');
  assert.deepEqual(sorted(moves(a, { ...a, page: 'lane:x', pageKind: 'lane' })), ['land', 'lanes', 'routes'], 'any selection moves all three');
  assert.deepEqual(sorted(moves(a, { ...a, page: 'country:CHN', pageKind: 'country', isolated: 'CHN' })), ['land', 'lanes', 'routes']);
  assert.deepEqual(sorted(moves(a, { ...a, commodity: null, commodityName: null })), ['land', 'lanes', 'routes'], 'the routes drawn are those that carry the commodity');
  assert.deepEqual(sorted(moves(a, { ...a, family: 'energy' })), ['lanes'], 'a family alone moves the lanes (a header that clears the commodity also changes the commodity)');
  assert.deepEqual(sorted(moves(a, { ...a, flows: false })), ['land', 'lanes'], 'Physical flows moves the lanes and the overland flows');
  assert.deepEqual(sorted(moves(a, { ...a, routes: false })), ['routes'], 'Freight routes moves the routes');
  assert.deepEqual(sorted(moves(a, { ...a, allRoutes: true })), ['routes'], 'and so does "Show all routes"');
  // what moves nothing: the measure, the colouring, the title, the names
  assert.deepEqual(moves(a, { ...a, measure: 'exports' }), []);
  assert.deepEqual(moves(a, { ...a, colour: null }), []);
  assert.deepEqual(moves(a, { ...a, title: 'x', commodityName: 'y', familyCount: 1, vesselClassCount: 3 }), []);
  // every row of the table is a row of the facts it names, and names only the three sets
  for (const keys of Object.values(MOVES)) for (const k of keys) assert.ok(k === 'lanes' || k === 'routes' || k === 'land');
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

// ---------------------------------------------------------------------------------------------------------------------------------
// the description of the map, and the description of a chokepoint marker

/** Words that begin a sentence that tells somebody to do something. */
const IMPERATIVE_WORDS = /^(use|press|click|tap|choose|pick|drag|open|see|try|select|switch|turn|zoom|pan|hover|scroll|go|visit|read|search|find|toggle|check|move)\b/i;
/** The sentences of a paragraph. */
const sentences = (text) => text.split(/(?<=\.)\s+/).filter(Boolean);

test('describe: the name of what is shown comes first, for a commodity, a family and none', () => {
  assert.equal(describe(facts({ ...copper }), { lanes: 142, routes: 296 }).split(' ')[0], 'Copper.');
  assert.equal(describe(facts({ family: 'energy', familyLabel: 'Energy', familyCount: 7 })).split(' ')[0], 'Energy.');
  assert.equal(describe(facts()).split(' ')[0], 'All');
  assert.ok(describe(facts()).startsWith('All commodities. '));
  assert.ok(describe(facts({ family: 'freight', familyLabel: 'Freight', flows: false })).startsWith('Freight. '));
  // a commodity whose name has not loaded is named by its id, as the status line does
  assert.ok(describe(facts({ commodity: 'copper', commodityName: null })).startsWith('copper. '));
});

test('describe: a copper view in full, in the order of the facts', () => {
  const b = facts({ ...copper, measure: 'production', colour: copperColour, year: 2023 });
  assert.equal(
    describe(b, { lanes: 142, routes: 296 }),
    'Copper. Countries coloured by production, 2025, U.S. Geological Survey Mineral Commodity Summaries. Flows for 2023. Drawn: 142 seaborne lanes, 296 routes, chokepoints, infrastructure.',
  );
  // no colouring, no year: those sentences are not there
  assert.equal(describe(facts({ ...copper }), { lanes: 142, routes: 296 }), 'Copper. Drawn: 142 seaborne lanes, 296 routes, chokepoints, infrastructure.');
});

test('describe: a country isolated says so, and with no commodity the lanes are not counted as the country\'s own', () => {
  assert.equal(describe(facts({ ...copper, ...china }), { lanes: 45, routes: 82 }), 'Copper. China isolated. Drawn: 45 seaborne lanes, 82 routes, chokepoints, infrastructure.');
  assert.equal(
    describe(facts({ ...china }), { lanes: 45, routes: 82 }),
    'All commodities. China isolated. Drawn: the largest lanes of each commodity group, 82 routes, chokepoints, infrastructure.',
  );
  // no lane drawn: it says so, in numbers
  assert.equal(describe(facts({ ...china }), { lanes: 0, routes: 3 }), 'All commodities. China isolated. Drawn: 0 seaborne lanes, 3 routes, chokepoints, infrastructure.');
  // the name of the country is the name the facts give
  assert.match(describe(facts({ isolated: 'XYZ', isolatedName: null })), /^All commodities\. XYZ isolated\. /);
});

test('describe: the colouring is the one that is drawn, with its year and its source, and not one that is loading', () => {
  const on = facts({ ...copper, measure: 'production', colour: copperColour });
  const s = describe(on);
  assert.ok(s.includes(`Countries coloured by production, ${copperColour.year}, ${copperColour.source}.`));
  // the same words, year and source as the status line's sentence
  const said = say(facts({ ...copper, measure: 'exports', colour: { ...copperColour, metric: 'exports' } }), on);
  assert.equal(said, `Copper: countries coloured by production, ${copperColour.year}, ${copperColour.source}.`);
  // another measure asked for and the old colouring still in place: nothing is said of it
  assert.ok(!describe(facts({ ...copper, measure: 'exports', colour: copperColour })).includes('coloured'));
  // a colouring of another commodity
  assert.ok(!describe(facts({ ...copper, measure: 'production', colour: { ...copperColour, commodity: 'Nickel' } })).includes('coloured'));
  // the colouring off, or none loaded
  assert.ok(!describe(facts({ ...copper, measure: 'none', colour: null })).includes('coloured'));
  assert.ok(!describe(facts({ ...copper, measure: 'production', colour: null })).includes('coloured'));
});

test('describe: the year is said when the History bar has moved it, and follows it', () => {
  assert.ok(!describe(facts({ ...copper })).includes('Flows for'));
  assert.ok(describe(facts({ ...copper, year: 2023 })).includes(' Flows for 2023. '));
  assert.ok(describe(facts({ ...copper, year: 2019 })).includes(' Flows for 2019. '));
  assert.notEqual(describe(facts({ ...copper, year: 2019 })), describe(facts({ ...copper, year: 2020 })));
});

test('describe: what is drawn, for every combination of the four layers', () => {
  const names = ['flows', 'routes', 'chokepoints', 'infrastructure'];
  for (let mask = 0; mask < 16; mask++) {
    const on = Object.fromEntries(names.map((k, i) => [k, !!(mask & (1 << i))]));
    const s = describe(facts({ ...copper, ...on }), { lanes: 11, routes: 22 });
    if (!mask) {
      assert.equal(s, 'Copper. No layer is drawn.');
      continue;
    }
    const want = [on.flows ? '11 seaborne lanes' : '', on.routes ? '22 routes' : '', on.chokepoints ? 'chokepoints' : '', on.infrastructure ? 'infrastructure' : ''].filter(Boolean);
    assert.equal(s, `Copper. Drawn: ${want.join(', ')}.`, JSON.stringify(on));
  }
});

test('describe: a count that is not usable is left out with its number, a count of zero and of one are said', () => {
  const b = facts({ ...copper });
  assert.equal(describe(b, {}), 'Copper. Drawn: seaborne lanes, routes, chokepoints, infrastructure.');
  assert.equal(describe(b, { lanes: null, routes: null }), 'Copper. Drawn: seaborne lanes, routes, chokepoints, infrastructure.');
  assert.equal(describe(b, { lanes: 12 }), 'Copper. Drawn: 12 seaborne lanes, routes, chokepoints, infrastructure.');
  assert.equal(describe(b, { routes: 5 }), 'Copper. Drawn: seaborne lanes, 5 routes, chokepoints, infrastructure.');
  assert.equal(describe(b, { lanes: 1, routes: 1 }), 'Copper. Drawn: 1 seaborne lane, 1 route, chokepoints, infrastructure.');
  assert.equal(describe(b, { lanes: 0, routes: 0 }), 'Copper. Drawn: 0 seaborne lanes, 0 routes, chokepoints, infrastructure.');
  // a count of a layer that is off is not printed
  assert.equal(describe(facts({ ...copper, flows: false }), { lanes: 9, routes: 4 }), 'Copper. Drawn: 4 routes, chokepoints, infrastructure.');
});

test('describe: only a count that carries the stamp of the view is used, as the status line uses it', () => {
  const b = facts({ ...copper });
  const stamped = { lanes: { n: 142, stamp: 3 }, routes: { n: 296, stamp: 1 } };
  const stamps = (lanes, routes) => ({ lanes: usable(stamped.lanes, lanes), routes: usable(stamped.routes, routes) });
  assert.equal(describe(b, stamps(3, 1)), 'Copper. Drawn: 142 seaborne lanes, 296 routes, chokepoints, infrastructure.');
  // the lanes were drawn before the last change that could move them: no number
  assert.equal(describe(b, stamps(4, 1)), 'Copper. Drawn: seaborne lanes, 296 routes, chokepoints, infrastructure.');
  // a count that was never written
  assert.equal(describe(b, { lanes: usable(undefined, 0), routes: usable(stamped.routes, 0) }), 'Copper. Drawn: seaborne lanes, 296 routes, chokepoints, infrastructure.');
});

test('describe: no number that is not one of the facts\' own, and no sentence that begins with an imperative or says what cannot be done', () => {
  const cases = [
    [facts(), { lanes: 55, routes: 296 }],
    [facts({ ...copper, measure: 'production', colour: copperColour, year: 2023 }), { lanes: 142, routes: 296 }],
    [facts({ ...china }), { lanes: 45, routes: 82 }],
    [facts({ ...copper, ...china, year: 2010 }), { lanes: 5, routes: 12 }],
    [facts({ ...capesize, year: 2016, flows: false }), { routes: 19 }],
    [facts({ flows: false, routes: false, chokepoints: false, infrastructure: false }), {}],
    [facts({ ...copper }), {}],
  ];
  for (const [b, counts] of cases) {
    const s = describe(b, counts);
    const ok = own(b, counts);
    for (const num of numbers(s)) assert.ok(ok.has(num), `"${s}" holds ${num}, which no fact or count has`);
    for (const one of sentences(s)) {
      assert.ok(!IMPERATIVE.test(one) && !IMPERATIVE_WORDS.test(one), `"${one}" begins with an imperative`);
      assert.ok(!/\b(cannot|can't|not possible|unable)\b/i.test(one), `"${one}" says what cannot be done: that sentence is in the About window`);
      assert.ok(!/\b(arrow|keys?|press|click|tab)\b/i.test(one), `"${one}" names a key or an action`);
    }
  }
});

test('describe: a different state is a different paragraph (it is recomputed with every fact it reads)', () => {
  const seen = new Set();
  const states = [
    facts(),
    facts({ ...copper }),
    facts({ family: 'energy', familyLabel: 'Energy' }),
    facts({ ...copper, measure: 'production', colour: copperColour }),
    facts({ ...copper, year: 2001 }),
    facts({ ...copper, ...china }),
    facts({ ...copper, routes: false }),
    facts({ ...copper, chokepoints: false }),
    facts({ ...copper, infrastructure: false }),
    facts({ ...copper, flows: false }),
  ];
  for (const b of states) seen.add(describe(b, { lanes: 3, routes: 4 }));
  assert.equal(seen.size, states.length);
});

test('chokepointDescription: a passage with a counter holds the figure as the card prints it, and nothing else numeric', () => {
  const parts = { value: '3.3', unit: 'vessels/day', source: 'IMF PortWatch', year: '28 days to 2026-11-22' };
  const s = chokepointDescription(parts);
  assert.equal(s, '3.3 vessels/day \u00b7 IMF PortWatch \u00b7 28 days to 2026-11-22');
  for (const part of Object.values(parts)) assert.ok(s.includes(part));
  // every digit of the text is a digit of the parts
  assert.deepEqual(numbers(s), numbers(Object.values(parts).join(' ')));
});

test('chokepointDescription: a counter that covers part of the passage is named, the note of a lane that may use it comes first', () => {
  const parts = { value: '41.2', unit: 'vessels/day', source: 'IMF PortWatch', year: '28 days to 2026-11-22' };
  const withLabel = chokepointDescription({ ...parts, label: 'Oresund Strait' });
  assert.equal(withLabel, 'Oresund Strait. 41.2 vessels/day \u00b7 IMF PortWatch \u00b7 28 days to 2026-11-22');
  const may = chokepointDescription({ ...parts, may: true });
  assert.equal(may, `${MAY_USE_NOTE}. 41.2 vessels/day \u00b7 IMF PortWatch \u00b7 28 days to 2026-11-22`);
  const both = chokepointDescription({ ...parts, may: true, label: 'Oresund Strait' });
  assert.equal(both, `${MAY_USE_NOTE}. Oresund Strait. 41.2 vessels/day \u00b7 IMF PortWatch \u00b7 28 days to 2026-11-22`);
  assert.deepEqual(numbers(both), numbers(Object.values(parts).join(' ')), 'the notes add no number');
  assert.ok(both.indexOf(MAY_USE_NOTE) < both.indexOf('Oresund') && both.indexOf('Oresund') < both.indexOf('41.2'));
});

test('chokepointDescription: a passage with no counter has no figure, and no description unless a lane may use it', () => {
  assert.equal(chokepointDescription({}), '');
  assert.equal(chokepointDescription({ may: false }), '');
  assert.equal(chokepointDescription({ may: false, label: null, value: null, unit: null, source: null, year: null }), '');
  assert.equal(chokepointDescription({ may: true }), MAY_USE_NOTE);
  // a figure needs its unit, its source and its year: the source name that has not loaded leaves the figure out, not the raw id
  const parts = { value: '3.3', unit: 'vessels/day', source: 'IMF PortWatch', year: '28 days to 2026-11-22' };
  for (const missing of ['value', 'unit', 'source', 'year']) assert.equal(chokepointDescription({ ...parts, [missing]: undefined }), '', `without ${missing}`);
  assert.equal(chokepointDescription({ ...parts, source: '' }), '');
});

test('chokepointDescription: no sentence of it begins with an imperative', () => {
  const s = chokepointDescription({ may: true, label: 'Oresund Strait', value: '3.3', unit: 'vessels/day', source: 'IMF PortWatch', year: '28 days to 2026-11-22' });
  for (const one of s.split('. ')) assert.ok(!IMPERATIVE.test(one) && !IMPERATIVE_WORDS.test(one), one);
});

// ---------------------------------------------------------------------------------------------------------------------------------
// the overland and pipeline flows: the Legend's "Seaborne lanes" and "Overland / pipeline", said by the sentence and the description

const gas = { commodity: 'natural-gas', commodityName: 'Natural gas', family: 'energy', familyLabel: 'Energy', familyCount: 7 };

test('a commodity says its seaborne lanes and, when there are any, its overland or pipeline flows: sea only, land only, both, neither', () => {
  const sentence = (counts) => say(facts(), facts(gas), counts);
  assert.equal(sentence({ lanes: 52, land: 0 }), 'Natural gas: 52 seaborne lanes shown.', 'sea only');
  assert.equal(sentence({ lanes: 0, land: 16 }), 'Natural gas: 0 seaborne lanes and 16 overland or pipeline flows shown.', 'land only: the lanes are said to be none, the flows are said');
  assert.equal(sentence({ lanes: 121, land: 2 }), 'Natural gas: 121 seaborne lanes and 2 overland or pipeline flows shown.', 'both');
  assert.equal(sentence({ lanes: 0, land: 0 }), 'Natural gas: no seaborne lanes and no overland or pipeline flows shown.', 'neither: no line is drawn for it');
  // singular and plural of each
  assert.equal(sentence({ lanes: 1, land: 1 }), 'Natural gas: 1 seaborne lane and 1 overland or pipeline flow shown.');
  assert.equal(sentence({ lanes: 2, land: 3 }), 'Natural gas: 2 seaborne lanes and 3 overland or pipeline flows shown.');
  assert.equal(sentence({ lanes: 1, land: 0 }), 'Natural gas: 1 seaborne lane shown.');
  // a count that did not arrive is not guessed, and the one that did is not printed alone: the name only
  assert.equal(sentence({ lanes: 52 }), 'Natural gas.', 'seaborne known, overland not: the name only');
  assert.equal(sentence({ lanes: 0 }), 'Natural gas.', 'zero seaborne lanes beside an overland count that is not known is not a sentence');
  assert.equal(sentence({ land: 16 }), 'Natural gas.', 'no lane count: the name only');
  assert.equal(sentence({}), 'Natural gas.', 'neither known: the name only');
  assert.equal(sentence({ lanes: 52, land: null }), 'Natural gas.', 'null is not known; zero is a count');
  // the sentence waits for both, and a view that cannot draw overland flows waits for the lanes only
  assert.deepEqual(plan(facts(), facts(gas)).needs, ['lanes', 'land']);
  assert.deepEqual(plan(facts(), facts({ ...gas, flows: false })).needs, ['lanes']);
  assert.equal(landDrawn(facts(gas)), true);
  assert.equal(landDrawn(facts({ ...gas, flows: false })), false, 'Physical flows off');
  assert.equal(landDrawn(facts({ family: 'energy' })), false, 'no commodity: landflows.ts clears its set');
  // every number is one of the counts
  for (const counts of [{ lanes: 52, land: 0 }, { lanes: 0, land: 16 }, { lanes: 121, land: 2 }, { lanes: 0, land: 0 }]) {
    const s = sentence(counts);
    for (const num of numbers(s)) assert.ok(own(facts(gas), counts).has(num), `"${s}" holds ${num}`);
    assert.ok(!IMPERATIVE.test(s), s);
  }
});

test('a country isolated says its overland or pipeline flows with its lanes and routes, and no commodity has none to say', () => {
  const b = facts({ ...gas, ...china });
  assert.deepEqual(plan(facts(gas), b), { kind: 'isolated', needs: ['lanes', 'land', 'routes'] });
  const say2 = (counts) => render(plan(facts(gas), b), b, counts);
  assert.equal(say2({ lanes: 5, land: 3, routes: 12 }), 'China isolated: 5 seaborne lanes, 3 overland or pipeline flows and 12 routes shown.');
  assert.equal(say2({ lanes: 5, land: 0, routes: 12 }), 'China isolated: 5 seaborne lanes and 12 routes shown.');
  assert.equal(say2({ lanes: 0, land: 1, routes: 0 }), 'China isolated: 0 seaborne lanes, 1 overland or pipeline flow and 0 routes shown.');
  assert.equal(say2({ lanes: 5, land: 3 }), 'China isolated.', 'the routes are not known: none of the three counts is printed');
  assert.equal(say2({ lanes: 5, routes: 12 }), 'China isolated.', 'the overland count is not known');
  // with no commodity there are no overland flows: the sentence is the one it was
  const none = facts({ ...china });
  assert.deepEqual(plan(facts(), none).needs, ['lanes', 'routes']);
  assert.equal(render(plan(facts(), none), none, { lanes: 9, land: 4, routes: 2 }), 'China isolated: the largest lanes of each commodity group and 2 routes are shown.');
});

test('describe: the overland or pipeline flows are drawn words of the Legend, only when there are any and Physical flows is on', () => {
  const b = facts(gas);
  assert.equal(describe(b, { lanes: 0, land: 16, routes: 296 }), 'Natural gas. Drawn: 0 seaborne lanes, 16 overland or pipeline flows, 296 routes, chokepoints, infrastructure.');
  assert.equal(describe(b, { lanes: 121, land: 2, routes: 296 }), 'Natural gas. Drawn: 121 seaborne lanes, 2 overland or pipeline flows, 296 routes, chokepoints, infrastructure.');
  assert.equal(describe(b, { lanes: 121, land: 1, routes: 1 }), 'Natural gas. Drawn: 121 seaborne lanes, 1 overland or pipeline flow, 1 route, chokepoints, infrastructure.');
  assert.equal(describe(b, { lanes: 52, land: 0, routes: 296 }), 'Natural gas. Drawn: 52 seaborne lanes, 296 routes, chokepoints, infrastructure.');
  assert.equal(describe(b, { lanes: 0, land: 0, routes: 296 }), 'Natural gas. Drawn: 0 seaborne lanes, 296 routes, chokepoints, infrastructure.');
  // not counted yet: the words stand without the number, and say nothing of the flows
  assert.equal(describe(b, { lanes: null, land: null, routes: 296 }), 'Natural gas. Drawn: seaborne lanes, 296 routes, chokepoints, infrastructure.');
  // Physical flows off: nothing of either is said
  assert.equal(describe(facts({ ...gas, flows: false }), { lanes: 0, land: 16, routes: 296 }), 'Natural gas. Drawn: 296 routes, chokepoints, infrastructure.');
  // the status line and the description use the same words
  const said = say(facts(), b, { lanes: 0, land: 16 });
  assert.ok(said.includes('0 seaborne lanes and 16 overland or pipeline flows'));
  assert.ok(describe(b, { lanes: 0, land: 16 }).includes('0 seaborne lanes, 16 overland or pipeline flows'));
});

// ---------------------------------------------------------------------------------------------------------------------------------
// what counts as a choice: an act of the visitor, a window, and the app's own colouring

test('a change is announced only when it follows an act within the window, by a made clock', () => {
  const a = facts(copper);
  const b = facts({ ...copper, ...china });
  assert.equal(announced(a, b, -Infinity, 10_000)?.kind, undefined, 'no act ever');
  assert.equal(announced(a, b, 1000, 1000 + ACT_WINDOW_MS - 1)?.kind, 'isolated', 'inside the window');
  assert.equal(announced(a, b, 1000, 1000 + ACT_WINDOW_MS), null, 'at the end of the window');
  assert.equal(announced(a, b, 1000, 1000 + ACT_WINDOW_MS + 1), null, 'after it');
  assert.equal(announced(a, b, 1000, 1000)?.kind, 'isolated', 'the same instant');
  assert.equal(announced(null, b, 1000, 1000), null, 'the first facts say nothing');
  // an act that came after the change is not one of its acts: the caller reads the clock when the change is made, so the time is not before the act
  assert.equal(followsAct(-Infinity, 0), false);
  assert.equal(followsAct(0, 0), true);
  assert.ok(ACT_WINDOW_MS >= 1000 && ACT_WINDOW_MS <= 3000, 'a window that is a second or two');
  // nothing in the module reads the machine's clock
  assert.doesNotMatch(fs.readFileSync(path.resolve(here, '../src/lib/announce.ts'), 'utf8'), /performance\.now|Date\.now|new Date/);
});

test('an act noted before a change is applied makes the change speak, and with none noted it does not (a move in the history)', () => {
  const a = facts({ commodity: null });
  const b = facts({ commodity: 'copper', commodityName: 'Copper' });
  assert.equal(lastAct(), -Infinity, 'no act before the visitor does anything: the first address applied at load says nothing');
  assert.equal(announced(a, b, lastAct(), 5000), null, 'a change with no act noted is silent');
  // Back: the store notes the move, then applies the address; the line judges the change a moment later
  noteAct(5000);
  assert.equal(lastAct(), 5000);
  assert.equal(announced(a, b, lastAct(), 5000 + 3)?.kind, 'commodity', 'the move noted just before it is judged');
  assert.equal(announced(a, b, lastAct(), 5000 + ACT_WINDOW_MS), null, 'and no longer than the window');
  // a later act replaces the earlier one
  noteAct(9000);
  assert.equal(lastAct(), 9000);
  noteAct(-Infinity);
});

test('the keys that make a choice are Enter, Space, the arrows and Escape; Tab, Shift and letters do not', () => {
  for (const k of ['Enter', ' ', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Escape']) assert.equal(isActKey(k), true, k);
  for (const k of ['Tab', 'Shift', 'Control', 'Alt', 'Meta', 'a', 'z', '/', '?', 'Backspace', 'Home', 'PageDown', 'F5', 'CapsLock', '']) assert.equal(isActKey(k), false, k);
});

test('the app\'s own default colouring is never a choice: a measure that goes from none to the default when the catalogue arrives is silent', () => {
  // a link with a commodity and no measure: the name is not known until the catalogue arrives, and the app colours it then
  const before = facts({ commodity: 'crude-oil', commodityName: null, measure: 'none', familyCount: 0 });
  const after = facts({ commodity: 'crude-oil', commodityName: 'Crude oil', measure: 'production', familyCount: 7, colour: null });
  assert.equal(plan(before, after), null);
  for (const t of [0, 50, 1000, ACT_WINDOW_MS - 1]) assert.equal(announced(before, after, 0, t), null, `an act ${t} ms before it changes nothing`);
  // the same change after the catalogue is there is the visitor's choice
  const named = facts({ commodity: 'crude-oil', commodityName: 'Crude oil', measure: 'none' });
  assert.deepEqual(plan(named, after), { kind: 'colour', needs: ['colour'] });
  assert.equal(announced(named, after, 0, 10)?.kind, 'colour');
  // off, and back on from off
  assert.equal(plan(after, named).kind, 'colour-off');
  // a commodity of a link with a country page: the same
  const link = facts({ commodity: 'iron-ore', commodityName: null, measure: 'none', ...china });
  assert.equal(plan(link, { ...link, commodityName: 'Iron ore', measure: 'production' }), null);
});

test('a page whose heading is still its id has no title yet: the id is compared exactly, so a real name is never hidden', () => {
  assert.equal(titleIsId('hormuz', 'hormuz'), true);
  assert.equal(titleIsId('gen-soymeal-ecsa-baltic', 'gen-soymeal-ecsa-baltic'), true);
  assert.equal(titleIsId('Strait of Hormuz', 'hormuz'), false);
  assert.equal(titleIsId('', 'hormuz'), false, 'an empty heading is another rule\'s (no title)');
  // a name that is its id but for the case is a title: most commodities and many vessel classes are written so
  assert.equal(titleIsId('Capesize', 'capesize'), false);
  assert.equal(titleIsId('Copper', 'copper'), false);
  assert.equal(titleIsId('LNG', 'lng'), false);
  // an id in another case is not the id the page printed (the views print the id as the link gave it)
  assert.equal(titleIsId('HORMUZ', 'hormuz'), false);
  // the catalogues that no scheduled job edits: no name is its id to the letter, so no real title is taken for an id
  for (const [file, list] of [
    ['commodities/index.json', JSON.parse(fs.readFileSync(path.resolve(here, '../../data/commodities/index.json'), 'utf8'))],
    ['freight/vessel-classes.json', CLASSES.classes ?? CLASSES],
  ]) {
    assert.ok(list.length > 10, file);
    for (const row of list) assert.equal(titleIsId(row.name, row.id), false, `${file}: ${row.id} is named by its id`);
  }
});

test('at the cap a sentence prints its counts only when it knows every count it needs: zero is a count, not known yet is not', () => {
  const b = facts(gas);
  const p = plan(facts(), b);
  assert.deepEqual(p.needs, ['lanes', 'land']);
  const required = { lanes: 2, land: 2 };
  const at = (entries) => {
    const g = gather(p, b, entries, required);
    return { complete: g.complete, text: render(p, b, g.counts) };
  };
  // both known: the sentence, with both
  assert.deepEqual(at({ lanes: { n: 52, stamp: 2 }, land: { n: 3, stamp: 2 } }), { complete: true, text: 'Natural gas: 52 seaborne lanes and 3 overland or pipeline flows shown.' });
  // the overland count known to be zero: today's sentence
  assert.deepEqual(at({ lanes: { n: 52, stamp: 2 }, land: { n: 0, stamp: 2 } }), { complete: true, text: 'Natural gas: 52 seaborne lanes shown.' });
  assert.deepEqual(at({ lanes: { n: 0, stamp: 2 }, land: { n: 16, stamp: 2 } }), { complete: true, text: 'Natural gas: 0 seaborne lanes and 16 overland or pipeline flows shown.' });
  // seaborne known (here zero), overland not yet: at the cap the name alone, never "0 seaborne lanes shown"
  assert.deepEqual(at({ lanes: { n: 0, stamp: 2 } }), { complete: false, text: 'Natural gas.' });
  assert.deepEqual(at({ lanes: { n: 52, stamp: 2 }, land: { n: 9, stamp: 1 } }), { complete: false, text: 'Natural gas.' }, 'an overland count that predates the change is not known');
  // overland known, seaborne not
  assert.deepEqual(at({ land: { n: 16, stamp: 2 } }), { complete: false, text: 'Natural gas.' });
  // neither known
  assert.deepEqual(at({}), { complete: false, text: 'Natural gas.' });
  // a view that cannot draw overland flows needs only the lanes: its sentence is the one it was
  const sea = facts({ family: 'energy', familyLabel: 'Energy' });
  const q = plan(facts(gas), sea);
  assert.deepEqual(q.needs, ['lanes']);
  assert.equal(render(q, sea, gather(q, sea, { lanes: { n: 31, stamp: 1 } }, { lanes: 1 }).counts), 'All commodities: 31 seaborne lanes shown.');
  // the same rule for the Freight view and a country: none of the counts of a sentence is printed when one of them is not known
  const iso = facts({ ...gas, ...china });
  const r = plan(facts(gas), iso);
  assert.equal(render(r, iso, { lanes: 4, land: 1 }), 'China isolated.');
  assert.equal(render(r, iso, { lanes: 4, land: 1, routes: 2 }), 'China isolated: 4 seaborne lanes, 1 overland or pipeline flow and 2 routes shown.');
});
