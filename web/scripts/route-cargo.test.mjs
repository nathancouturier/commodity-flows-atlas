/**
 * Which freight routes a commodity draws (src/lib/routeCargo.ts), on the atlas's own routes: the ones whose cargoes name it or whose customs
 * group is one of its groups, and no other; and the name of the trade that a route, a passage or a country has a share of.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { GROUP_LABEL, LANE_GROUPS, groupTitle, shareOf } from '../src/lib/laneGroups.ts';
import { routeCarries, routeGroups } from '../src/lib/routeCargo.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const data = (rel) => JSON.parse(fs.readFileSync(path.join(here, '../../data', rel), 'utf8'));
const src = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');

const routes = data('freight/routes.json').filter((r) => !r.discontinued);
const classes = new Map(data('freight/vessel-classes.json').map((v) => [v.id, v]));
const segments = (list) => new Set(list.flatMap((r) => r.vclass).map((c) => classes.get(c)?.segment));
const drawn = (k) => routes.filter((r) => routeCarries(r, k));

test('iron ore draws its own routes, the Baltic ones among them, and no tanker or gas line', () => {
  const list = drawn('iron-ore');
  const ids = list.map((r) => r.id);
  for (const id of ['C2', 'C3', 'C5', 'C17']) assert.ok(ids.includes(id), id);
  assert.deepEqual([...segments(list)], ['dry']);
  for (const r of list) assert.ok(r.cargoes.includes('iron-ore') || routeGroups(r).includes('iron-ore'), r.id);
  assert.ok(list.length < routes.length / 5, `${list.length} of ${routes.length} routes`);
});

test('crude oil draws tanker routes only, and LNG gas routes only', () => {
  assert.deepEqual([...segments(drawn('crude-oil'))], ['tanker']);
  assert.deepEqual([...segments(drawn('lng'))], ['gas']);
});

test('the two coals draw the routes of the coal customs group, which does not tell them apart', () => {
  const coal = routes.filter((r) => routeGroups(r).includes('coal')).map((r) => r.id);
  assert.ok(coal.length > 0);
  for (const k of ['thermal-coal', 'met-coal']) {
    const ids = new Set(drawn(k).map((r) => r.id));
    for (const id of coal) assert.ok(ids.has(id), `${k} leaves out ${id}`);
  }
});

test('for every commodity of the atlas a route is drawn when its cargoes or its groups say so, and only then', () => {
  for (const { id: k } of data('commodities/index.json')) {
    const own = LANE_GROUPS[k] ?? [];
    for (const r of routes) assert.equal(routeCarries(r, k), r.cargoes.includes(k) || routeGroups(r).some((g) => own.includes(g)), `${k}, ${r.id}`);
  }
});

test('a route whose corridor names no group answers by its cargoes', () => {
  assert.deepEqual(routeGroups({ cargoes: ['copper'], corridor: [] }), ['copper-ore']);
  assert.deepEqual(routeGroups({ cargoes: ['corn', 'soybeans'] }), ['corn', 'soybeans']);
  assert.deepEqual(routeGroups({ cargoes: ['phosphate'], corridor: [{ g: 'dap', o: ['MAR'], d: ['BRA'] }] }), ['dap']);
  assert.equal(routeCarries({ cargoes: ['corn'] }, 'soybeans'), false);
});

test('the map asks this rule, unless "Show all routes" is on, and a selected route is drawn whatever it carries', () => {
  const text = src('map/modules/routes.ts');
  assert.match(text, /const chosen = commodity\.value;\s+const k = allRoutes\.value \? null : chosen;/);
  const unselected = text.slice(text.indexOf('if (!isSel) {'), text.indexOf('features.push({'));
  assert.ok(unselected.includes('if (k && !routeCarries(r, k)) continue;'));
  // the legend lists the vessel segments of the routes drawn
  assert.match(text, /routeSegments\.value = new Set\(features\.map\(/);
  assert.match(src('components/Legend.tsx'), /const segments = SEGMENTS\.filter\(\(s\) => routeSegments\.value\.has\(s\)\);/);
});

// ---------------------------------------------------------------- the name of the trade that a share is a share of

test('a share is named for the customs group that was counted, else for the commodity: coal of all types for both coals, coke for coke', () => {
  assert.equal(shareOf('thermal-coal', undefined, 'Thermal coal'), 'Coal (all types)');
  assert.equal(shareOf('met-coal', undefined, 'Metallurgical coal'), 'Coal (all types)');
  assert.equal(shareOf('thermal-coal', 'coal', 'Thermal coal'), 'Coal (all types)');
  // coke stands on the page of metallurgical coal, and its customs code is its own
  assert.equal(shareOf('met-coal', 'coke', 'Metallurgical coal'), GROUP_LABEL.coke);
  assert.equal(shareOf('bauxite', 'alumina', 'Bauxite'), 'Alumina');
  assert.equal(shareOf('bauxite', undefined, 'Bauxite'), 'Bauxite');
  assert.equal(shareOf('wheat', 'wheat', 'Wheat'), 'Wheat');
  // the real routes: a corridor that counts coke is never said to have a share of coal
  const shares = data('freight/routes.json').flatMap((r) => (r.shares ?? []).map((x) => ({ id: r.id, ...x })));
  const coke = shares.filter((x) => x.g === 'coke');
  assert.ok(coke.length > 0, 'the atlas has a corridor of coke');
  for (const x of coke) assert.equal(shareOf(x.k, x.g, 'Metallurgical coal'), GROUP_LABEL.coke, x.id);
  for (const x of shares.filter((y) => ['thermal-coal', 'met-coal'].includes(y.k) && y.g !== 'coke')) assert.equal(shareOf(x.k, x.g, 'any'), 'Coal (all types)', x.id);
});

test('the customs group of coal is "Coal (all types)" wherever a group is named: customs codes do not tell the coals apart', () => {
  assert.equal(groupTitle('coal'), 'Coal (all types)');
  for (const [g, name] of Object.entries(GROUP_LABEL)) assert.equal(groupTitle(g), name, g);
  assert.equal(groupTitle('no-such-group'), undefined);
  // a page that names a group asks groupTitle() first: the page of the group's commodity is named "Thermal coal"
  for (const [rel, what] of [
    ['components/views/CountryBlocks.tsx', 'groupTitle(g) ?? commodityMeta(k)?.name ?? g'],
    ['components/views/ChokepointView.tsx', "e.p === 'coal' ? groupTitle(e.p)!"],
    ['components/views/ChokepointView.tsx', 'groupTitle(e.p ?? e.k)'],
    ['components/ui.tsx', 'groupTitle('],
  ]) assert.ok(src(rel).includes(what), `${rel}: ${what}`);
  // no component keeps a rule of its own
  for (const rel of ['components/ui.tsx', 'components/views/ChokepointView.tsx', 'components/views/CountryBlocks.tsx', 'components/views/RouteView.tsx', 'map/modules/routes.ts', 'lib/pageFacts.ts'])
    assert.doesNotMatch(src(rel), /['"`]coal \(all types\)['"`]/i, rel);
});
