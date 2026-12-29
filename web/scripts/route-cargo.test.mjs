/**
 * Which freight routes a commodity draws (src/lib/routeCargo.ts), on the atlas's own routes: the ones whose cargoes name it or whose customs
 * group is one of its groups, and no other.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { LANE_GROUPS } from '../src/lib/laneGroups.ts';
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
