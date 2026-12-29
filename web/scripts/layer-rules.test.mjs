/**
 * Which layers the map draws (src/lib/layerRules.ts): all of them by default, and the visitor's switch over the rule of each. The module has
 * no import, so Node runs it as it is; the store and the map's modules, which need a browser, are read as text.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { LAYER_IDS, choiceOf, drawnLayers, layerRule } from '../src/lib/layerRules.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');

const NO_CHOICE = { flows: null, routes: null, chokepoints: null, infrastructure: null };
/** The page as it opens. */
const OPENING = { family: 'all', choice: NO_CHOICE };
const view = (change = {}) => ({ ...OPENING, ...change });
const on = (s) => LAYER_IDS.filter((id) => drawnLayers(s)[id]);

test('every layer is drawn by default, on the opening view and on every family tab but Freight', () => {
  assert.deepEqual(on(OPENING), ['flows', 'routes', 'chokepoints', 'infrastructure']);
  for (const family of ['energy', 'metals', 'softs']) assert.deepEqual(on(view({ family })), [...LAYER_IDS], family);
});

test('the Freight tab draws every layer but the lanes', () => {
  assert.deepEqual(on(view({ family: 'freight' })), ['routes', 'chokepoints', 'infrastructure']);
});

test('a switch that was used wins over the rule, one layer at a time, in every view', () => {
  for (const base of [OPENING, view({ family: 'metals' }), view({ family: 'freight' })]) {
    const rule = layerRule(base);
    for (const id of LAYER_IDS) {
      for (const want of [true, false]) {
        const drawn = drawnLayers({ ...base, choice: { ...NO_CHOICE, [id]: want } });
        assert.equal(drawn[id], want, id);
        for (const other of LAYER_IDS.filter((x) => x !== id)) assert.equal(drawn[other], rule[other], `${id} moved ${other}`);
      }
    }
  }
});

test('a switch put back where the rule stands is forgotten: the layer follows the rule again', () => {
  assert.equal(choiceOf(true, true), null);
  assert.equal(choiceOf(false, false), null);
  assert.equal(choiceOf(false, true), true);
  assert.equal(choiceOf(true, false), false);
});

test('the store builds the state from its own signals, and the map asks the store', () => {
  const store = src('lib/store.ts');
  assert.ok(store.includes('const layerState = (): LayerState => ({ family: family.value, choice: layerChoice.value });'));
  assert.match(store, /export const layers = computed</);
  // the switch of the routes, put off, ends "Show all routes" too, and "Show all routes" brings the routes back
  assert.match(store, /if \(id === 'routes' && !next\) allRoutes\.value = false;/);
  assert.match(store, /if \(on && layerChoice\.value\.routes === false\) layerChoice\.value = \{ \.\.\.layerChoice\.value, routes: null \};/);
  for (const [file, id] of [['lanes', 'flows'], ['routes', 'routes'], ['chokepoints', 'chokepoints'], ['infrastructure', 'infrastructure'], ['landflows', 'flows']])
    assert.match(src(`map/modules/${file}.ts`), new RegExp(`layers\\.value\\.${id}\\b`), file);
});

test('"Show all routes" is under Freight routes once a commodity is chosen: until then every route is drawn', () => {
  const switches = src('components/LayerSwitches.tsx');
  assert.match(switches, /\{l\.id === 'routes' && commodity\.value && \(\n\s*<div class="toggle-sub">\n\s*<Switch label=\{ALL_ROUTES\.label\}/);
  assert.match(src('map/modules/routes.ts'), /const chosen = commodity\.value;\s+const k = allRoutes\.value \? null : chosen;/, 'with no commodity there is nothing to filter on');
});

test('a selected lane fades the other lanes, the routes and the overland flows', () => {
  assert.match(src('map/modules/routes.ts'), /const onLane = sel\?\.kind === 'lane';/);
  assert.match(src('map/modules/routes.ts'), /dim: onLane \|\| \(!!selId && !isSel\),/);
  assert.match(src('map/modules/landflows.ts'), /dim: sel\?\.kind === 'lane',/);
  assert.match(src('map/modules/lanes.ts'), /if \(selLane\) return l\.id === selLane;/);
  assert.match(src('map/modules/lanes.ts'), /dim: !isBright\(lane\),/);
});
