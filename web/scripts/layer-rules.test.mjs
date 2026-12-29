/**
 * Which layers the map draws (src/lib/layerRules.ts): a rule for each layer by what is chosen, and the visitor's switch over it. The module has
 * no import, so Node runs it as it is; the store and the map's modules, which need a browser, are read as text.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { INFRA_MINZOOM, LAYER_IDS, choiceOf, drawnLayers, layerRule } from '../src/lib/layerRules.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');

const NO_CHOICE = { flows: null, routes: null, chokepoints: null, infrastructure: null };
/** The page as it opens. */
const OPENING = { family: 'all', commodity: null, country: false, vessels: 0, zoomedIn: false, allRoutes: false, choice: NO_CHOICE };
const view = (change = {}) => ({ ...OPENING, ...change });
const on = (s) => LAYER_IDS.filter((id) => drawnLayers(s)[id]);

test('the opening view draws the lanes and the passages, and nothing else', () => {
  assert.deepEqual(on(OPENING), ['flows', 'chokepoints']);
});

test('the routes and the assets come with a commodity or a country', () => {
  assert.deepEqual(on(view({ commodity: 'iron-ore' })), [...LAYER_IDS]);
  assert.deepEqual(on(view({ country: true })), [...LAYER_IDS]);
  assert.deepEqual(on(view({ family: 'metals' })), ['flows', 'chokepoints'], 'a family alone is not a choice of either');
});

test('the assets also come from the zoom of the rule, and only they do', () => {
  assert.equal(INFRA_MINZOOM, 3);
  assert.deepEqual(on(view({ zoomedIn: true })), ['flows', 'chokepoints', 'infrastructure']);
  const controller = src('map/controller.ts');
  assert.match(controller, /mapZoomedIn\.value = map!\.getZoom\(\) >= INFRA_MINZOOM;/);
  assert.match(controller, /map\.on\('zoom', syncAssets\);\n\s*syncAssets\(\);/, 'followed at every zoom, and set once at the start');
});

test('the Freight tab draws the routes and not the lanes, a vessel class brings the routes, and so does "Show all routes"', () => {
  assert.deepEqual(on(view({ family: 'freight' })), ['routes', 'chokepoints']);
  assert.deepEqual(on(view({ vessels: 2 })), ['flows', 'routes', 'chokepoints']);
  assert.deepEqual(on(view({ allRoutes: true })), ['flows', 'routes', 'chokepoints']);
  assert.deepEqual(on(view({ family: 'freight', commodity: 'crude-oil' })), ['routes', 'chokepoints', 'infrastructure']);
});

test('a switch that was used wins over the rule, one layer at a time, in every view', () => {
  for (const base of [OPENING, view({ commodity: 'copper' }), view({ country: true }), view({ family: 'freight' }), view({ zoomedIn: true })]) {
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
  const state = store.slice(store.indexOf('const layerState = '), store.indexOf('let drawnNow'));
  for (const read of ['family: family.value', 'commodity: commodity.value', "country: selection.value?.kind === 'country'", 'vessels: vesselClasses.value.size', 'zoomedIn: mapZoomedIn.value', 'allRoutes: allRoutes.value', 'choice: layerChoice.value'])
    assert.ok(state.includes(read), read);
  assert.match(store, /export const layers = computed</);
  // the switch of the routes, put off, ends "Show all routes" too, and "Show all routes" brings the routes back
  assert.match(store, /if \(id === 'routes' && !next\) allRoutes\.value = false;/);
  assert.match(store, /if \(on && layerChoice\.value\.routes === false\) layerChoice\.value = \{ \.\.\.layerChoice\.value, routes: null \};/);
  for (const [file, id] of [['lanes', 'flows'], ['routes', 'routes'], ['chokepoints', 'chokepoints'], ['infrastructure', 'infrastructure'], ['landflows', 'flows']])
    assert.match(src(`map/modules/${file}.ts`), new RegExp(`layers\\.value\\.${id}\\b`), file);
});

test('a selected lane fades the other lanes, the routes and the overland flows', () => {
  assert.match(src('map/modules/routes.ts'), /const onLane = sel\?\.kind === 'lane';/);
  assert.match(src('map/modules/routes.ts'), /dim: onLane \|\| \(!!selId && !isSel\),/);
  assert.match(src('map/modules/landflows.ts'), /dim: sel\?\.kind === 'lane',/);
  assert.match(src('map/modules/lanes.ts'), /if \(selLane\) return l\.id === selLane;/);
  assert.match(src('map/modules/lanes.ts'), /dim: !isBright\(lane\),/);
});
