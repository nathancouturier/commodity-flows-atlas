/**
 * The data files the first view asks for as soon as the page's own script runs (src/lib/firstViewPlan.ts, src/lib/firstView.ts),
 * by starting state: the list equals the files the layers ask for in that state, in the order of METHODOLOGY.md ("The first view"),
 * and nothing is stored in the browser to do it. Reads files of the repository only (no browser, no build, no network):
 * `node web/scripts/first-view.test.mjs`. The timing that justifies the order is measured by web/scripts/first-view.cjs, by hand.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { firstViewFiles, isDefaultStart, LANE_OVERVIEW_FILE, MAP_FILES, OTHER_STARTS_ASK } from '../src/lib/firstViewPlan.ts';
import { OVERVIEW } from '../src/lib/laneOverview.ts';
import { drawnLayers } from '../src/lib/layerRules.ts';
import { OVERVIEW_FILE, writeOverview } from './site-build.mjs';
import { dataStep } from './pages-checks.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');
const dataDir = path.join(here, '../../data');

/** The names of an array literal in a source text: `const NAME = ['a', 'b']`. */
function namesIn(text, decl) {
  const m = text.match(new RegExp(`${decl}\\s*=\\s*\\[([^\\]]*)\\]`));
  assert.ok(m, `${decl} not found`);
  return [...m[1].matchAll(/'([^']+)'/g)].map((x) => x[1]);
}

/** The asset files the layer asks for (the private FILES of its module): the plan's list is compared with it. */
const layerAssets = () => namesIn(src('map/modules/infrastructure.ts'), 'const FILES');
const planInfra = () => namesIn(src('lib/firstView.ts'), 'export const INFRA_FILES');

/** The default start, and the starts that differ from it by one key. */
const DEFAULT = { family: 'all', commodity: null, selection: false, year: null, vessels: 0, finder: false, prices: false };
const ONE_KEY = {
  'a family': { family: 'freight' },
  'a commodity': { commodity: 'copper' },
  'a selection': { selection: true },
  'a year': { year: 2016 },
  'a vessel filter': { vessels: 1 },
  'a finder question': { finder: true },
  'a price drawer': { prices: true },
};
const start = (change = {}) => ({ ...DEFAULT, ...change });

test('the default start asks for the map base, the overview lanes in one file, then one file per asset name, in that order, and no lane file', () => {
  const files = firstViewFiles(DEFAULT, planInfra());
  assert.deepEqual(files, [
    'geo/countries.topo.json',
    'geo/seas.json',
    'freight/routes.geo.json',
    'freight/lanes-overview.json',
    ...layerAssets().map((t) => `infrastructure/${t}.geojson`),
  ]);
  assert.equal(new Set(files).size, files.length, 'a path is listed twice');
  assert.equal(files.length, MAP_FILES.length + 1 + layerAssets().length);
  assert.ok(!files.some((f) => f.startsWith('freight/lanes/')), 'a lane file of a group is asked for at the start');
});

test('the default start draws every layer, which is why it asks for the files of each; a layer asks for its own files only when it draws', () => {
  const none = { flows: null, routes: null, chokepoints: null, infrastructure: null };
  assert.ok(Object.values(drawnLayers({ family: 'all', choice: none })).every(Boolean));
  // the assets: asked for inside the effect of the layer, after its test of the switch, and nowhere at load
  const infra = src('map/modules/infrastructure.ts');
  assert.ok(infra.indexOf('loadInfra().then(') > infra.indexOf('if (!on && !selInfra) {'), 'the first call is behind the switch');
  assert.equal((infra.match(/loadInfra\(\)/g) ?? []).length, 2, 'its declaration and that call');
  // the route lines: behind the switch too
  const routes = src('map/modules/routes.ts');
  assert.ok(routes.indexOf('loadRouteGeo()') > routes.indexOf('if (!on && !selId) {'));
});

test('every file of the default plan exists under data/, except the overview file, which the build writes: that one is checked against the generator\'s output', () => {
  const files = firstViewFiles(DEFAULT, planInfra());
  for (const f of files.filter((x) => x !== LANE_OVERVIEW_FILE)) assert.ok(fs.existsSync(path.join(dataDir, f)), `data/${f} is missing`);
  // the overview file is not under data/ (it is not tracked); the build makes it in the build folder, at the address the plan asks for
  assert.ok(files.includes(LANE_OVERVIEW_FILE));
  assert.ok(!fs.existsSync(path.join(dataDir, LANE_OVERVIEW_FILE)), `data/${LANE_OVERVIEW_FILE} must not be tracked`);
  assert.equal(OVERVIEW_FILE, `data/${LANE_OVERVIEW_FILE}`);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'first-view-'));
  try {
    fs.mkdirSync(path.join(tmp, 'data'));
    // a lane file that changed shape is a finding about the data (a warning in a scheduled update), not about the plan
    if (dataStep('lanes overview', () => writeOverview({ outDir: tmp, lanesDir: path.join(dataDir, 'freight/lanes') })) === undefined) return;
    const made = path.join(tmp, 'data', LANE_OVERVIEW_FILE);
    assert.ok(fs.existsSync(made), 'the generator did not write the file the plan asks for');
    const entries = JSON.parse(fs.readFileSync(made, 'utf8'));
    assert.equal(entries.length, OVERVIEW.length);
    assert.deepEqual(entries.map((e) => e.group), OVERVIEW.map((o) => o.group));
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('the overview file of the plan is the address the loader and the layer use', () => {
  assert.ok(src('lib/freight.ts').includes(`load<`) && src('lib/freight.ts').includes(`'${LANE_OVERVIEW_FILE}'`));
  assert.match(src('lib/freight.ts'), /export const loadLaneOverview = \(\) => load</);
  assert.match(src('map/modules/lanes.ts'), /loadLaneOverview\(\)/);
  // the first view asks through load(), so the layer that asks later gets the same promise: one request
  assert.match(src('lib/firstView.ts'), /load<unknown>\(path\)/);
});

test('the asset names of the plan are the names the infrastructure layer asks for', () => {
  assert.deepEqual(planInfra(), layerAssets());
  assert.ok(planInfra().length > 0);
  // the layer builds its paths from the same pattern
  assert.match(src('map/modules/infrastructure.ts'), /`infrastructure\/\$\{f\}\.geojson`/);
});

test('the map files of the plan are the paths the map, the names and the route lines ask for', () => {
  assert.ok(src('map/controller.ts').includes("'geo/countries.topo.json'"));
  assert.ok(src('map/labels.ts').includes("'geo/seas.json'"));
  assert.ok(src('lib/freight.ts').includes("'freight/routes.geo.json'"));
  assert.deepEqual([...MAP_FILES], ['geo/countries.topo.json', 'geo/seas.json', 'freight/routes.geo.json']);
});

test('the lane files the overview is made from follow the pattern of the loader, and every group of the overview has a file', () => {
  assert.match(src('lib/freight.ts'), /`freight\/lanes\/\$\{group\}\.json`/);
  const have = new Set(fs.readdirSync(path.join(dataDir, 'freight/lanes')).map((f) => f.replace(/\.json$/, '')));
  for (const { group } of OVERVIEW) assert.ok(have.has(group), `data/freight/lanes/${group}.json is missing`);
  assert.equal(new Set(OVERVIEW.map((o) => o.group)).size, OVERVIEW.length, 'a group is listed twice');
});

test('isDefaultStart is true for the default and false for each key alone', () => {
  assert.equal(isDefaultStart(DEFAULT), true);
  for (const [name, change] of Object.entries(ONE_KEY)) assert.equal(isDefaultStart(start(change)), false, name);
  assert.equal(isDefaultStart(start({ family: 'all' })), true, 'the family tab "all" is the default');
});

test('every other start asks for the map base or nothing, never a lane or an asset file', () => {
  const expected = OTHER_STARTS_ASK ? [...MAP_FILES] : [];
  for (const [name, change] of Object.entries(ONE_KEY)) {
    const files = firstViewFiles(start(change), planInfra());
    assert.deepEqual(files, expected, name);
    assert.ok(!files.some((f) => f.startsWith('freight/lanes/') || f.startsWith('infrastructure/')), name);
  }
  // several keys together are no more of a default
  const all = start({ family: 'metals', commodity: 'copper', selection: true, year: 2016, vessels: 2, finder: true, prices: true });
  assert.deepEqual(firstViewFiles(all, planInfra()), expected);
});

test('the plan asks for nothing that is not a path of a layer, whatever the lists it is given', () => {
  assert.deepEqual(firstViewFiles(DEFAULT, []), [...MAP_FILES, LANE_OVERVIEW_FILE]);
  assert.deepEqual(firstViewFiles(DEFAULT, ['t']), [...MAP_FILES, LANE_OVERVIEW_FILE, 'infrastructure/t.geojson']);
});

test('the first view stores nothing in the browser', () => {
  const stores = /localStorage|sessionStorage|indexedDB|document\.cookie/;
  for (const f of ['lib/firstView.ts', 'lib/firstViewPlan.ts', 'lib/laneOverview.ts']) assert.doesNotMatch(src(f), stores, f);
  // main.tsx stores nothing either: the guard against a reload loop asks the page's navigation entry (no-storage.test.mjs holds the rule for every file)
  assert.doesNotMatch(src('main.tsx'), stores);
});

test('the page asks for the first view once, from its own script, after the catalogues and before it renders', () => {
  const main = src('main.tsx');
  assert.equal((main.match(/prefetchFirstView\(\)/g) ?? []).length, 1);
  assert.match(main, /import \{ prefetchFirstView \} from '\.\/lib\/firstView';/);
  const at = (s) => main.indexOf(s);
  assert.ok(at('loadFreightCatalogue().catch') < at('prefetchFirstView();'));
  assert.ok(at('prefetchFirstView();') < at('render(<App />'));
  // through the app's own loader, so that a layer that asks later gets the same promise
  assert.match(src('lib/firstView.ts'), /import \{ load \} from '\.\/data';/);
  assert.doesNotMatch(src('lib/firstView.ts'), /\bfetch\(/);
});

test('freight.ts still exports the overview, and it is the constant of laneOverview.ts', () => {
  const freight = src('lib/freight.ts');
  assert.ok(freight.includes("export { OVERVIEW } from './laneOverview';"));
  assert.doesNotMatch(freight, /const OVERVIEW\b/, 'a second constant would drift from the first');
  assert.match(src('map/modules/lanes.ts'), /import \{[^}]*\bOVERVIEW\b[^}]*\} from '\.\.\/\.\.\/lib\/freight';/);
  assert.match(src('lib/laneOverview.ts'), /^(?:import type [^\n]*\n\n)?\/\*\*[\s\S]*?\*\/\nexport const OVERVIEW\b/);
  assert.doesNotMatch(src('lib/laneOverview.ts'), /^import (?!type\b)/m, 'laneOverview.ts must have no import but types');
  assert.doesNotMatch(src('lib/firstViewPlan.ts'), /^import\b/m, 'firstViewPlan.ts must have no import');
});
