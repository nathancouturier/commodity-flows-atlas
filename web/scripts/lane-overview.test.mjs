/**
 * The overview lanes (src/lib/laneOverview.ts, scripts/site-build.mjs): the lanes the map draws in the default view, in one file written by the build.
 * Over the real lane files of data/freight/lanes: the lanes of the overview are the lanes the layer picks from the full file (same lanes, same order,
 * whole), its scale is the scale the layer finds, and the ports are the ports those lanes name; a table of made cases proves the rule; the fields the layer
 * reads are in the file; a missing group is reported; the build step writes the file into the build folder only, and nothing when anything is wrong.
 * Reads files of the repository only (no browser, no build, no network): `node web/scripts/lane-overview.test.mjs`.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { buildOverview, drawFromOverview, isPastYear, laneMt, OVERVIEW, overviewAnswer, overviewComplete, overviewIssue, overviewItems, overviewUsable, scaleMaxMt } from '../src/lib/laneOverview.ts';
import { LANE_OVERVIEW_FILE } from '../src/lib/firstViewPlan.ts';
import { load, loadFailed } from '../src/lib/data.ts';
import { checkLaneFile, OVERVIEW_FILE, overviewFileText, siteBuild, writeOverview } from './site-build.mjs';
import { dataStep } from './pages-checks.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const lanesDir = path.join(here, '../../data/freight/lanes');
const src = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');
const real = () => Object.fromEntries(OVERVIEW.map(({ group }) => [group, JSON.parse(fs.readFileSync(path.join(lanesDir, `${group}.json`), 'utf8'))]));
const clone = (o) => JSON.parse(JSON.stringify(o));

/**
 * The rule written once, in the form of the layer's own loop for the default view (map/modules/lanes.ts, the loop over `file.lanes` with no commodity,
 * country, family tab, vessel filter or past year): the main set, a figure above zero, largest first by a stable sort, the first `top`.
 */
function layerPicks(file, top) {
  let part = [];
  for (const lane of file.lanes) {
    if (lane.set === 'history') continue; // `!past && lane.set === 'history'`
    const v = lane.flow.v; // `laneValue` with no past year
    if (v == null) continue;
    if (v > 0) part.push({ lane, v });
  }
  part.sort((a, b) => b.v - a.v);
  return part.slice(0, top).map((p) => p.lane);
}

/** The scale the layer finds over a group's whole file, in Mt (the block "one scale for every year"). */
function layerScale(file) {
  let max = 0;
  for (const lane of file.lanes) max = Math.max(max, laneMt(lane.flow.v, file.unit), ...lane.hist.map((h) => laneMt(h ?? 0, file.unit)));
  return max;
}

/** A made lane file: lanes are [id, flow, hist, extra]. */
function made(lanes, { unit = 'Mt', ports = {} } = {}) {
  return {
    group: 'g',
    k: 'k',
    unit,
    y: 2024,
    s: 'src',
    years: [2023, 2024],
    seaborne: [1, 2],
    world: [1, 2],
    ports,
    lanes: lanes.map(([id, v, hist = [null, null], extra = {}]) => ({ id, flow: { v, u: unit, y: 2024, s: 'src' }, hist, load: [], discharge: [], ...extra })),
  };
}

test('the layer still picks the lanes of the default view by the loop this test restates', () => {
  const layer = src('map/modules/lanes.ts');
  for (const line of [
    "if (!past && lane.set === 'history') continue;",
    'const v = laneValue(lane, file, yr);',
    'if (v == null) {',
    'if (v > 0) part.push({ lane, file, v });',
    'part.sort((a, b) => b.v - a.v);',
    'if (top) part = part.slice(0, top);',
    'max = Math.max(max, laneMt(lane.flow.v, file.unit), ...lane.hist.map((h) => laneMt(h ?? 0, file.unit)));',
  ]) {
    assert.ok(layer.includes(line), `the layer's loop changed: ${line}`);
  }
  // and it calls the one rule of the overview where it uses the overview file
  assert.match(layer, /overviewItems\(file, top \?\? file\.lanes\.length\)/);
});

test('for each group of the overview, the lanes of the overview are the lanes the layer picks from the real file, in the same order, whole', () => {
  const files = real();
  const out = buildOverview(files);
  assert.deepEqual(out.map((e) => e.group), OVERVIEW.map((o) => o.group), 'the groups are in the order of OVERVIEW');
  for (const [i, { group, top }] of OVERVIEW.entries()) {
    const want = layerPicks(files[group], top);
    assert.ok(want.length > 0, `${group}: the layer draws no lane in the default view`);
    assert.deepEqual(out[i].lanes.map((l) => l.id), want.map((l) => l.id), `${group}: lane ids and order`);
    assert.deepEqual(out[i].lanes, want, `${group}: each lane is the file's, whole and unchanged`);
    assert.ok(out[i].lanes.length <= top, `${group}: at most ${top} lanes`);
    assert.deepEqual(overviewItems(files[group], top), want, `${group}: overviewItems`);
  }
});

test('the scale of each entry equals the scale the layer finds over the whole real file, whatever the lanes kept', () => {
  const files = real();
  const out = buildOverview(files);
  for (const [i, { group }] of OVERVIEW.entries()) {
    assert.equal(out[i].scaleMaxMt, layerScale(files[group]), `${group}: scale`);
    assert.equal(scaleMaxMt(files[group]), layerScale(files[group]), `${group}: scaleMaxMt`);
    assert.ok(out[i].scaleMaxMt > 0, `${group}: a scale above zero`);
  }
});

test('every port a kept lane names is in the entry\'s ports, and no other is, and each port is the file\'s own', () => {
  const files = real();
  for (const e of buildOverview(files)) {
    const named = new Set(e.lanes.flatMap((l) => [...l.load, ...l.discharge, ...[l.transit, l.transit2].filter(Boolean).map((t) => t.port)]));
    assert.deepEqual(new Set(Object.keys(e.ports)), new Set([...named].filter((p) => p in files[e.group].ports)), `${e.group}: ports`);
    for (const id of Object.keys(e.ports)) assert.deepEqual(e.ports[id], files[e.group].ports[id], `${e.group}: port ${id} unchanged`);
    // every port the tooltip looks up (the transit ports) is there; a load or discharge port the file does not know is not invented
    for (const l of e.lanes) for (const t of [l.transit, l.transit2].filter(Boolean)) assert.ok(t.port in e.ports, `${e.group}: ${l.id} transit ${t.port}`);
  }
});

test('the rule on made cases', () => {
  // fewer lanes than `top`: all of them, the largest first
  assert.deepEqual(overviewItems(made([['a', 1], ['b', 3], ['c', 2]]), 10).map((l) => l.id), ['b', 'c', 'a']);
  // more than `top`: the first `top`
  assert.deepEqual(overviewItems(made([['a', 1], ['b', 3], ['c', 2]]), 2).map((l) => l.id), ['b', 'c']);
  // a lane with no history and a null in the history are still lanes, and a null never moves the scale
  const f = made([['a', 5, undefined, {}], ['b', 4, [null, 9]], ['c', 3, [7, null]]]);
  assert.deepEqual(overviewItems(f, 3).map((l) => l.id), ['a', 'b', 'c']);
  assert.equal(scaleMaxMt(f), 9);
  const noHist = made([['a', 5]]);
  delete noHist.lanes[0].hist;
  assert.equal(scaleMaxMt(noHist), 5);
  assert.deepEqual(buildOverview({ ...Object.fromEntries(OVERVIEW.map((o) => [o.group, null])), 'crude-oil': { ...noHist, group: 'crude-oil' } }).map((e) => e.group), ['crude-oil']);
  // a group in kt: figures compared and scaled in Mt, the file's own figures kept
  const kt = made([['a', 700], ['b', 900, [2500, 100]]], { unit: 'kt' });
  assert.equal(scaleMaxMt(kt), 2.5);
  assert.deepEqual(overviewItems(kt, 2).map((l) => l.id), ['b', 'a']);
  assert.equal(overviewItems(kt, 2)[0].flow.v, 900);
  // two lanes of equal value: the order of the file is kept (a stable sort)
  const ties = made([['x', 2], ['y', 5], ['z', 2], ['w', 5], ['v', 2]]);
  assert.deepEqual(overviewItems(ties, 4).map((l) => l.id), ['y', 'w', 'x', 'z']);
  // a lane `set: 'history'` above the others is left out; one `main` or with no set stays
  const hist = made([['small', 1], ['big', 99, [null, null], { set: 'history' }], ['main', 2, [null, null], { set: 'main' }]]);
  assert.deepEqual(overviewItems(hist, 5).map((l) => l.id), ['main', 'small']);
  // ...but its figures still count for the scale: the layer finds the scale over every lane of the file
  assert.equal(scaleMaxMt(hist), 99);
  // the scale is the file's, not the kept lanes': a lane that is cut by `top` still sets it through its history
  const cut = made([['a', 5], ['b', 1, [50, null]]]);
  assert.deepEqual(overviewItems(cut, 1).map((l) => l.id), ['a']);
  assert.equal(buildOverview({ 'crude-oil': { ...cut, group: 'crude-oil' } })[0].scaleMaxMt, 50);
  // a flow of zero is left out, and so is a missing one
  const zero = made([['z', 0], ['n', null], ['ok', 1]]);
  assert.deepEqual(overviewItems(zero, 5).map((l) => l.id), ['ok']);
  // the lanes are the file's own objects' content, not copies that differ
  assert.deepEqual(overviewItems(f, 3)[0], f.lanes[0]);
  // ports: only those the kept lanes name; the transit ports too
  const withPorts = made(
    [['a', 5, [null, null], { load: ['p1'], discharge: ['p2'], transit: { port: 'p3', c: 'XXX', s: 's' }, transit2: { port: 'p4', c: 'YYY', s: 's' } }], ['b', 1, [null, null], { load: ['p5'], discharge: ['p6'] }]],
    { ports: { p1: { id: 'p1' }, p2: { id: 'p2' }, p3: { id: 'p3' }, p4: { id: 'p4' }, p5: { id: 'p5' }, p6: { id: 'p6' }, p7: { id: 'p7' } } },
  );
  const [entry] = buildOverview({ 'crude-oil': { ...withPorts, group: 'crude-oil', lanes: withPorts.lanes } }).map((e) => ({ ...e }));
  assert.deepEqual(Object.keys(entry.ports).sort(), ['p1', 'p2', 'p3', 'p4', 'p5', 'p6']);
  assert.deepEqual(Object.keys(buildOverview({ 'crude-oil': { ...withPorts, group: 'crude-oil', lanes: withPorts.lanes.slice(0, 1) } })[0].ports).sort(), ['p1', 'p2', 'p3', 'p4']);
});

test('the overview does not copy a field the layer does not read, and the layer reads only what the overview holds', () => {
  const layer = src('map/modules/lanes.ts');
  const read = new Set([...layer.matchAll(/\bfile\.(\w+)/g)].map((m) => m[1]));
  assert.ok(read.size >= 6, 'the extraction found the fields');
  const files = real();
  const [first] = buildOverview(files);
  const have = new Set(Object.keys(first));
  for (const field of read) assert.ok(have.has(field), `lanes.ts reads file.${field}, the overview entry has no ${field}`);
  assert.ok(have.has('group'), 'the layer keys the files by their group');
  assert.match(layer, /\.scaleMaxMt\b/);
  assert.ok(have.has('scaleMaxMt'));
  // what the layer does not read stays in the full file
  for (const gone of ['rest', 'yearNotes', 'world', 'mixed', 'est', 'estY', 'coverage']) assert.ok(!have.has(gone), `${gone} is not copied`);
  // every entry of the real build has the same keys
  for (const e of buildOverview(files)) assert.deepEqual(Object.keys(e).sort(), Object.keys(first).sort());
});

test('a group with no lane file is left out of the overview and reported', () => {
  const files = real();
  files['iron-ore'] = null;
  delete files.corn;
  const missing = [];
  const out = buildOverview(files, (g) => missing.push(g));
  assert.deepEqual(missing, ['iron-ore', 'corn']);
  assert.equal(out.length, OVERVIEW.length - 2);
  assert.ok(!out.some((e) => e.group === 'iron-ore' || e.group === 'corn'));
  // the order of the others is the order of OVERVIEW
  assert.deepEqual(out.map((e) => e.group), OVERVIEW.map((o) => o.group).filter((g) => g !== 'iron-ore' && g !== 'corn'));
});

test('freight.ts re-exports laneMt from laneOverview.ts and loads the overview file from the build folder', () => {
  const freight = src('lib/freight.ts');
  assert.ok(freight.includes("export { laneMt } from './laneOverview';"));
  assert.doesNotMatch(freight, /const laneMt\b/, 'a second laneMt would drift from the first');
  assert.match(freight, /export const loadLaneOverview = \(\) => load<[^>]*>\('freight\/lanes-overview\.json'\);/);
  assert.equal(OVERVIEW_FILE, 'data/freight/lanes-overview.json');
  assert.doesNotMatch(src('lib/laneOverview.ts'), /^import (?!type\b)/m, 'laneOverview.ts has no import but types');
});

// The tests below run the build step on the real lane files. A lane file that changed shape is a finding about the data: `dataStep` makes it a failure that
// names the group and the field, or, with PAGES_CHECKS=warn (a scheduled update), a warning line, and the test goes no further on data it cannot use.
test('the build step makes a file of ten entries from the real lane files, compact, and nothing else', () => {
  const text = dataStep('lanes overview', () => overviewFileText(lanesDir));
  if (text === undefined) return;
  const entries = JSON.parse(text);
  assert.equal(entries.length, OVERVIEW.length);
  assert.deepEqual(entries.map((e) => e.group), OVERVIEW.map((o) => o.group));
  assert.equal(text, JSON.stringify(entries), 'compact: no indentation');
  assert.deepEqual(entries, JSON.parse(JSON.stringify(buildOverview(real()))));
  // smaller than the files it replaces
  const full = OVERVIEW.reduce((n, o) => n + fs.statSync(path.join(lanesDir, `${o.group}.json`)).size, 0);
  assert.ok(text.length < full / 4, 'the overview is a small part of the ten files');
});

test('the build step writes into the build folder only, makes the folder it needs, and never into a data folder that is a link', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'lane-overview-'));
  try {
    // a build folder with data/ (Vite has copied public/ by then)
    const out = path.join(tmp, 'dist');
    fs.mkdirSync(path.join(out, 'data'), { recursive: true });
    const written = dataStep('lanes overview', () => writeOverview({ outDir: out, lanesDir }));
    if (written === undefined) return;
    assert.equal(written, path.join(out, OVERVIEW_FILE));
    assert.equal(JSON.parse(fs.readFileSync(written, 'utf8')).length, OVERVIEW.length);
    // no data folder: nothing is made
    const bare = path.join(tmp, 'bare');
    fs.mkdirSync(bare);
    assert.throws(() => writeOverview({ outDir: bare, lanesDir }), /no data\//);
    assert.deepEqual(fs.readdirSync(bare), []);
    // data/ is a link (the repository's data folder): nothing is written through it
    const target = path.join(tmp, 'tracked-data');
    fs.mkdirSync(path.join(target, 'freight'), { recursive: true });
    const linked = path.join(tmp, 'linked');
    fs.mkdirSync(linked);
    fs.symlinkSync(target, path.join(linked, 'data'));
    assert.throws(() => writeOverview({ outDir: linked, lanesDir }), /link/);
    assert.deepEqual(fs.readdirSync(path.join(target, 'freight')), []);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('the build step stops, naming the reason, when a lane file is missing, empty of lanes, or has changed shape', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'lane-overview-'));
  const copy = path.join(tmp, 'lanes');
  try {
    fs.mkdirSync(copy);
    for (const { group } of OVERVIEW) fs.copyFileSync(path.join(lanesDir, `${group}.json`), path.join(copy, `${group}.json`));
    if (dataStep('lanes overview', () => overviewFileText(copy)) === undefined) return;
    const edit = (group, fn) => {
      const f = path.join(copy, `${group}.json`);
      const keep = fs.readFileSync(f, 'utf8');
      const o = JSON.parse(keep);
      fn(o);
      fs.writeFileSync(f, JSON.stringify(o));
      return () => fs.writeFileSync(f, keep);
    };
    let undo = edit('coal', (o) => o.lanes.forEach((l) => { l.flux = l.flow; delete l.flow; }));
    assert.throws(() => overviewFileText(copy), /coal: .*flow\.v/);
    undo();
    undo = edit('lng', (o) => o.lanes.forEach((l) => delete l.hist));
    assert.throws(() => overviewFileText(copy), /lng: .*hist/);
    undo();
    undo = edit('corn', (o) => { o.lanes = o.lanes.map((l) => ({ ...l, set: 'history' })); });
    assert.throws(() => overviewFileText(copy), /corn: no lane to draw/);
    undo();
    undo = edit('wheat', (o) => { o.years = 'x'; });
    assert.throws(() => overviewFileText(copy), /wheat: years/);
    undo();
    fs.rmSync(path.join(copy, 'lpg.json'));
    assert.throws(() => overviewFileText(copy), /lpg is missing/);
    assert.throws(() => checkLaneFile('g', { ...made([['a', 1]]), group: 'other' }), /group is "other"/);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('the build step refuses an overview that the page would refuse on every load, naming the lane and the field, and the plugin then writes no overview', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'lane-overview-'));
  const copy = path.join(tmp, 'lanes');
  try {
    fs.mkdirSync(copy);
    for (const { group } of OVERVIEW) fs.copyFileSync(path.join(lanesDir, `${group}.json`), path.join(copy, `${group}.json`));
    // the committed lane files build an overview that the client's own rule accepts
    const text = dataStep('lanes overview', () => overviewFileText(copy));
    if (text === undefined) return;
    assert.equal(overviewComplete(JSON.parse(text)), true);
    assert.equal(overviewIssue(JSON.parse(text)), null);
    // each damage, to the second lane the overview draws of coal: the file is not made, and the message holds the group, the lane and the field
    const file = path.join(copy, 'coal.json');
    const keep = fs.readFileSync(file, 'utf8');
    const top = OVERVIEW.find((o) => o.group === 'coal').top;
    const drawn = overviewItems(JSON.parse(keep), top);
    assert.ok(drawn.length > 2, 'coal has lanes to draw');
    const id = drawn[1].id;
    const damage = {
      days: (l) => { delete l.days; },
      share: (l) => { delete l.share; },
      'flow\\.y': (l) => { delete l.flow.y; },
      'flow\\.s': (l) => { delete l.flow.s; },
      // a transit port the file's ports do not hold (the tooltip would print its id)
      'transit port zz': (l) => { l.transit = { port: 'zz' }; },
    };
    for (const [field, change] of Object.entries(damage)) {
      const o = JSON.parse(keep);
      change(o.lanes.find((l) => l.id === id));
      fs.writeFileSync(file, JSON.stringify(o));
      assert.throws(() => overviewFileText(copy), new RegExp(`would be refused by the page: coal: ${id}: ${field}`), field);
      // the plugin warns, as it does for any failure of the step, and writes no file: the first view then asks for the ten lane files
      const lines = [];
      const out = path.join(tmp, `dist-${field.replace(/\W/g, '')}`);
      fs.mkdirSync(path.join(out, 'data'), { recursive: true });
      const plugin = siteBuild({ lanesDir: copy, log: (l) => lines.push(l) });
      plugin.configResolved({ root: tmp, build: { outDir: out } });
      plugin.closeBundle();
      assert.match(lines[0], new RegExp(`^::warning::lanes overview: the overview made from the lane files would be refused by the page: coal: ${id}: ${field}`), field);
      assert.ok(!fs.existsSync(path.join(out, OVERVIEW_FILE)), `${field}: no overview was written`);
    }
    // a lane the overview does not draw is not read by the page: the same damage to the smallest lane of the file changes nothing
    const o = JSON.parse(keep);
    const outside = o.lanes.filter((l) => !drawn.some((d) => d.id === l.id) && l.set !== 'history').at(-1);
    assert.ok(outside, 'coal has a lane outside the overview');
    delete outside.days;
    fs.writeFileSync(file, JSON.stringify(o));
    assert.equal(overviewComplete(JSON.parse(overviewFileText(copy))), true);
    fs.writeFileSync(file, keep);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('the plugin warns and writes nothing when the step fails, and never throws', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'lane-overview-'));
  try {
    const lines = [];
    const out = path.join(tmp, 'dist');
    fs.mkdirSync(path.join(out, 'data'), { recursive: true });
    const plugin = siteBuild({ lanesDir: path.join(tmp, 'no-such-folder'), log: (l) => lines.push(l) });
    plugin.configResolved({ root: tmp, build: { outDir: out } });
    assert.doesNotThrow(() => plugin.closeBundle());
    assert.equal(lines.length, 1);
    assert.match(lines[0], /^::warning::lanes overview: the lane file of crude-oil is missing$/);
    assert.deepEqual(fs.readdirSync(path.join(out, 'data')), []);
    // a build folder with no data/ (a failed build): a warning, no exception
    const bare = siteBuild({ lanesDir, log: (l) => lines.push(l) });
    bare.configResolved({ root: tmp, build: { outDir: path.join(tmp, 'never-built') } });
    assert.doesNotThrow(() => bare.closeBundle());
    assert.match(lines.at(-1), /^::warning::lanes overview: /);
    // and with the lane files in place it writes the file
    if (dataStep('lanes overview', () => overviewFileText(lanesDir)) === undefined) return;
    const ok = siteBuild({ lanesDir, log: (l) => lines.push(l) });
    ok.configResolved({ root: tmp, build: { outDir: out } });
    ok.closeBundle();
    assert.equal(lines.length, 2);
    assert.ok(fs.existsSync(path.join(out, OVERVIEW_FILE)));
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('the real build folder is not the repository: the step never writes under data/', () => {
  const dataDir = path.join(here, '../../data');
  assert.ok(!fs.existsSync(path.join(dataDir, 'freight', 'lanes-overview.json')), 'data/freight/lanes-overview.json must not be a tracked file');
});

// The rules by which the layer uses the overview file (src/lib/laneOverview.ts; the layer calls them and holds none of its own).
const goodOverview = () => clone(buildOverview(real()));
const usable = (change = {}) => overviewUsable({ plan: OVERVIEW, fam: 'all', vesselCount: 0, selLane: null, down: false, ...change });

test('the overview is used in the default state and in no other', () => {
  assert.equal(usable(), true);
  assert.equal(usable({ vesselCount: 1 }), false, 'a vessel filter');
  assert.equal(usable({ vesselCount: 3 }), false, 'several vessel classes');
  assert.equal(usable({ selLane: 'crude-oil:SAU-CHN' }), false, 'a selected lane');
  assert.equal(usable({ down: true }), false, 'the file is known to be down');
  assert.equal(usable({ fam: 'energy' }), false, 'a family tab');
  assert.equal(usable({ fam: 'freight' }), false, 'the freight tab');
  assert.equal(usable({ plan: [] }), false, 'no plan');
  assert.equal(usable({ plan: OVERVIEW.map((o) => ({ ...o })) }), false, 'a commodity or a country plan is never the overview');
  assert.equal(usable({ plan: [{ group: 'copper-ore' }] }), false, 'a commodity plan');
});

test('an answer is the overview only when every entry the layer reads is complete, and it is used for the year shown', () => {
  const ov = goodOverview();
  assert.equal(overviewComplete(ov), true);
  assert.equal(overviewAnswer(ov, null), 'overview', 'no year');
  assert.equal(overviewAnswer(ov, ov[0].y), 'overview', 'the latest year');
  assert.equal(overviewAnswer(ov, 1900), 'overview', 'a year no group has');
  const past = ov[2].years.find((y) => y !== ov[2].y);
  assert.ok(past, 'the real file has a past year');
  assert.equal(overviewAnswer(ov, past), 'full', 'a past year of one group');
  const one = goodOverview();
  one.forEach((e, i) => (e.years = i === 4 ? [e.y - 1, e.y] : [e.y]));
  assert.equal(overviewAnswer(one, one[4].y - 1), 'full', 'a past year in one group only');
  assert.equal(isPastYear({ y: 2024, years: [2023, 2024] }, 2023), true);
  assert.equal(isPastYear({ y: 2024, years: [2023, 2024] }, 2024), false);
  assert.equal(isPastYear({ y: 2024, years: [2023, 2024] }, null), false);
  assert.equal(isPastYear({ y: 2024, years: [2023, 2024] }, 2010), false);
  const broken = (name, make, want = 'invalid') => {
    const x = goodOverview();
    const made = make(x);
    const out = made === undefined ? x : made;
    assert.equal(overviewAnswer(out, null), want, name);
    assert.equal(overviewComplete(out), false, name);
  };
  broken('an entry without lanes', (x) => void (x[3] = { group: x[3].group }));
  broken('an entry whose lanes are not a list', (x) => void (x[3].lanes = {}));
  broken('a missing group', (x) => x.filter((e) => e.group !== 'crude-oil'));
  broken('the last group missing', (x) => x.slice(0, -1));
  broken('a group twice', (x) => x.concat([x[0]]));
  broken('not an array: an object', () => ({}));
  broken('not an array: null', () => null);
  broken('not an array: text', () => 'not json {{');
  broken('an empty list', () => []);
  broken('a null entry', (x) => void (x[1] = null));
  broken('an entry with no years', (x) => void delete x[1].years);
  broken('an entry with no seaborne series', (x) => void delete x[1].seaborne);
  broken('an entry with no ports', (x) => void delete x[1].ports);
  broken('an entry with no scale', (x) => void delete x[1].scaleMaxMt);
  broken('an entry whose scale is not a number', (x) => void (x[1].scaleMaxMt = '5'));
  broken('an entry with no unit', (x) => void delete x[1].unit);
  broken('an entry with no source', (x) => void delete x[1].s);
  broken('an entry with no latest year', (x) => void delete x[1].y);
  broken('a lane without a figure', (x) => void delete x[1].lanes[0].flow);
  broken('a lane whose figure is not a number', (x) => void (x[1].lanes[0].flow.v = null));
  broken('a lane without a line', (x) => void delete x[1].lanes[0].g);
  broken('a lane without passages', (x) => void delete x[1].lanes[0].via);
  broken('a lane without vessel classes', (x) => void delete x[1].lanes[0].vclass);
  broken('a lane without an id', (x) => void delete x[1].lanes[0].id);
  // the fields of the tooltip: each is read by the layer when it draws from the overview (map/modules/lanes.ts, laneLabel)
  broken('a lane without days', (x) => void delete x[1].lanes[0].days);
  broken('a lane whose days are text', (x) => void (x[1].lanes[0].days = '9.7'));
  broken('a lane without the year of its figure', (x) => void delete x[1].lanes[0].flow.y);
  broken('a lane whose figure has no source', (x) => void delete x[1].lanes[0].flow.s);
  broken('a lane whose figure has no unit', (x) => void delete x[1].lanes[0].flow.u);
  broken('a lane without a share', (x) => void delete x[1].lanes[0].share);
  broken('a lane whose share is text', (x) => void (x[1].lanes[0].share = '0.1'));
  broken('a lane without an origin', (x) => void delete x[1].lanes[0].o);
  broken('a lane without a destination', (x) => void delete x[1].lanes[0].d);
  broken('a lane without a commodity', (x) => void delete x[1].lanes[0].k);
  broken('a lane whose passages are not names', (x) => void (x[1].lanes[0].via = [1]));
  broken('a lane whose vessel classes are not names', (x) => void (x[1].lanes[0].vclass = [null]));
  broken('a lane whose line is empty', (x) => void (x[1].lanes[0].g = []));
  broken('a lane whose line holds a point that is not a pair', (x) => void (x[1].lanes[0].g[1] = [1]));
  broken('a lane whose transit has no port', (x) => void (x[1].lanes[0].transit = { c: 'ZMB' }));
  broken('a lane whose second transit has no port', (x) => void (x[1].lanes[0].transit2 = {}));
  // a transit port that the entry's ports do not hold would be printed as its id
  broken('a transit port the entry does not hold', (x) => void (x[1].lanes[0].transit = { port: 'no-such-port', c: 'ZMB', s: 's' }));
  broken('a second transit port the entry does not hold', (x) => void (x[1].lanes[0].transit2 = { port: 'no-such-port', c: 'ZMB', s: 's' }));
  broken('a transit port with no name', (x) => {
    const [id] = Object.keys(x[1].ports);
    x[1].lanes[0].transit = { port: id, c: 'ZMB', s: 's' };
    delete x[1].ports[id].name;
  });
  // optional fields stay optional
  const lean = goodOverview();
  delete lean[0].label;
  lean[1].label = null;
  assert.equal(overviewAnswer(lean, null), 'overview', 'a label may be absent or null');
  lean[1].label = 5;
  assert.equal(overviewAnswer(lean, null), 'invalid', 'but not a number');
  // a transit port the entry holds, with its name, is complete
  const withTransit = goodOverview();
  const [portId] = Object.keys(withTransit[1].ports);
  withTransit[1].lanes[0].transit = { port: portId, c: 'ZMB', s: 's' };
  withTransit[1].lanes[0].transit2 = { port: portId, c: 'ZMB', s: 's' };
  assert.equal(overviewAnswer(withTransit, null), 'overview', 'a lane that names a port the entry holds');
});

// A complete lane and entry, made here with every key a lane of the overview file can hold, nested keys included (the real file has no transit lane today).
// Each key is removed in turn: the answer must then be refused, unless the key is in the list below, which says why the layer can do without it.
const madeEntry = (group) => ({
  group,
  k: 'k',
  label: 'A label',
  unit: 'Mt',
  y: 2024,
  s: 'src',
  years: [2023, 2024],
  seaborne: [1, 2],
  scaleMaxMt: 9,
  ports: {
    pt: { id: 'pt', name: 'Port T', c: 'ZMB', at: [1, 2] },
    pu: { id: 'pu', name: 'Port U', c: 'ZMB', at: [1, 2] },
    pl: { id: 'pl', name: 'Port L', c: 'AAA', at: [1, 2] },
  },
  lanes: [
    {
      id: `${group}:AAA-BBB`,
      k: 'k',
      p: 'g',
      o: 'AAA',
      d: 'BBB',
      set: 'main',
      mode: 'mixed',
      transit: { port: 'pt', c: 'ZMB', s: 'src', landlocked: true },
      transit2: { port: 'pu', c: 'ZMB', s: 'src', landlocked: true },
      load: ['pl'],
      discharge: ['pu'],
      portBasis: 'single',
      portRule: true,
      opts: [],
      vclass: ['capesize'],
      distanceNm: 100,
      days: 9.7,
      via: ['suez'],
      viaAlt: [['suez']],
      flow: { v: 5, u: 'Mt', y: 2024, s: 'src', n: 'a note', est: true },
      share: 0.1,
      shareDest: 0.2,
      hist: [4, 5],
      histNote: 'a note',
      histFlags: { 2023: 'est' },
      histNotes: { 2023: 'a note' },
      histVolume: ['2023'],
      histSrc: { 2023: 'src' },
      histAll: true,
      caveat: 'c',
      g: [[0, 0], [1, 1]],
      alt: { label: 'x', g: [[0, 0], [1, 1]] },
      alts: [{ label: 'x', g: [[0, 0], [1, 1]] }],
      altNote: 'x',
      status: [],
    },
  ],
});
const madeOverview = () => OVERVIEW.map(({ group }) => madeEntry(group));

/** Keys of an object, nested objects included (a list is a value, not walked), as paths: 'flow.y', 'transit.port'. */
function keyPaths(o, prefix = '') {
  return Object.entries(o).flatMap(([k, v]) => [prefix + k, ...(v && typeof v === 'object' && !Array.isArray(v) ? keyPaths(v, `${prefix}${k}.`) : [])]);
}
const cut = (o, p) => {
  const keys = p.split('.');
  const last = keys.pop();
  delete keys.reduce((x, k) => x[k], o)[last];
};

// The keys of a lane that may be absent, each with the reason: the layer treats the field as optional, or does not read it when it draws the default view.
const OPTIONAL_LANE_KEYS = {
  set: 'no set is the main set (`!past && lane.set === \'history\'`; overviewItems keeps `set !== \'history\'`)',
  mode: "no mode is sea (`lane.mode === 'mixed'`)",
  transit: 'only a landlocked end has one (`[lane.transit, lane.transit2].filter(...)`)',
  transit2: 'only a lane with both ends landlocked has one',
  'transit.c': 'the tooltip prints the name of the port, not its country',
  'transit.s': 'not read by the layer',
  'transit.landlocked': 'not read by the layer',
  'transit2.c': 'the tooltip prints the name of the port, not its country',
  'transit2.s': 'not read by the layer',
  'transit2.landlocked': 'not read by the layer',
  'flow.est': 'read with a default by atlasKind (absent: judged by the source and the note)',
  'flow.n': 'read with a default by atlasKind (`x.n ?? \'\'`)',
  p: 'not read by the layer',
  load: 'not read by the layer (the build reads them to keep the ports)',
  discharge: 'not read by the layer (the build reads them to keep the ports)',
  portBasis: 'not read by the layer',
  portRule: 'not read by the layer',
  opts: 'not read by the layer',
  distanceNm: 'not read by the layer',
  viaAlt: 'not read by the layer',
  shareDest: 'not read by the layer',
  hist: 'laneValue reads it only for a past year, and a past year takes the full lane files; the scale is the entry\'s scaleMaxMt',
  histNote: 'not read by the layer',
  histFlags: 'read only for a past year',
  histNotes: 'not read by the layer',
  histVolume: 'not read by the layer',
  'histFlags.2023': 'read only for a past year',
  'histNotes.2023': 'not read by the layer',
  histSrc: 'read only for an estimate, with a default',
  'histSrc.2023': 'read only for an estimate, with a default',
  histAll: 'read only with a past year (`!!lane.histAll && past`)',
  caveat: 'not read by the layer',
  alt: 'read only for the selected lane, which takes the full lane files',
  'alt.label': 'read only for the selected lane, which takes the full lane files',
  'alt.g': 'read only for the selected lane, which takes the full lane files',
  alts: 'read only for the selected lane, which takes the full lane files',
  altNote: 'not read by the layer',
  status: 'not read by the layer',
};
// The keys of an entry that may be absent: the label (the commodity's name is used), and the ports no kept lane names, with the fields of a port the tooltip does not read.
const OPTIONAL_ENTRY_KEYS = {
  label: "the layer uses `file.label || commodityMeta(lane.k)?.name`",
  'ports.pl': 'a load port: the tooltip names only the transit ports',
  'ports.pl.id': 'not read by the layer',
  'ports.pl.name': 'not read for a port the tooltip does not name',
  'ports.pl.c': 'not read by the layer',
  'ports.pl.at': 'not read by the layer',
  'ports.pt.id': 'not read by the layer',
  'ports.pt.c': 'not read by the layer',
  'ports.pt.at': 'not read by the layer',
  'ports.pu.id': 'not read by the layer',
  'ports.pu.c': 'not read by the layer',
  'ports.pu.at': 'not read by the layer',
};

test('every key of a made lane and entry is required by the check, except the keys listed with the reason the layer can do without them', () => {
  assert.equal(overviewComplete(madeOverview()), true, 'the made overview is complete');
  const probe = (path, where) => {
    const ov = madeOverview();
    cut(where === 'lane' ? ov[0].lanes[0] : ov[0], path);
    return overviewComplete(ov);
  };
  const lanePaths = keyPaths(madeEntry('g').lanes[0]);
  const entryPaths = keyPaths({ ...madeEntry('g'), lanes: undefined }).filter((p) => p !== 'lanes');
  assert.ok(lanePaths.length > 30 && entryPaths.length > 15, 'the made lane and entry hold the keys');
  for (const [list, paths, where] of [[OPTIONAL_LANE_KEYS, lanePaths, 'lane'], [OPTIONAL_ENTRY_KEYS, entryPaths, 'entry']]) {
    for (const key of Object.keys(list)) assert.ok(paths.includes(key), `${where} key ${key} is listed as optional but the made ${where} does not hold it`);
    for (const path of paths) {
      assert.equal(probe(path, where), path in list, path in list ? `${where}: ${path} may be absent (${list[path]})` : `${where}: ${path} is read by the layer, so the file without it is refused`);
    }
  }
});

test('the overview path ends in the full lane files when any step of it fails, and is not asked for again', async () => {
  const run = async (ask, yr = null, draw = () => {}) => {
    const calls = { drawn: 0, down: 0 };
    const full = await drawFromOverview(ask, yr, (e) => { calls.drawn++; draw(e); }, () => calls.down++);
    return { full, ...calls };
  };
  const good = goodOverview();
  assert.deepEqual(await run(async () => good), { full: false, drawn: 1, down: 0 }, 'a complete answer is drawn');
  let seen;
  await run(async () => good, null, (e) => (seen = e));
  assert.equal(seen, good, 'the entries drawn are the answer');
  assert.deepEqual(await run(async () => good, good[0].years.find((y) => y !== good[0].y)), { full: true, drawn: 0, down: 0 }, 'a past year: the full files, the file is fine');
  const fails = {
    'a request that fails': async () => { throw new TypeError('Failed to fetch'); },
    'an answer that is not JSON': async () => { throw new SyntaxError('Unexpected token'); },
    'an empty object': async () => ({}),
    'an empty list': async () => [],
    'a page of HTML read as text': async () => '<!doctype html>',
    'a list with one entry missing': async () => good.filter((e) => e.group !== 'coal'),
    'an entry without lanes': async () => good.map((e, i) => (i === 3 ? { group: e.group } : e)),
  };
  for (const [name, ask] of Object.entries(fails)) assert.deepEqual(await run(ask), { full: true, drawn: 0, down: 1 }, name);
  // a failure while drawing from a complete answer is the same: the full files, and the file is down
  const out = await run(async () => good, null, () => { throw new Error('a field the layer reads is not there'); });
  assert.deepEqual(out, { full: true, drawn: 1, down: 1 }, 'a failure while drawing');
});

test('a file whose request failed is known to have failed, and is asked for again by a layer that has no fallback', async () => {
  const realFetch = globalThis.fetch;
  const asked = [];
  globalThis.fetch = async (url) => {
    asked.push(String(url));
    if (String(url).includes('down.json')) throw new TypeError('Failed to fetch');
    if (String(url).includes('html.json')) return { ok: true, json: async () => { throw new SyntaxError('Unexpected token <'); } };
    return { ok: true, json: async () => ({ ok: 1 }) };
  };
  try {
    assert.equal(loadFailed('t/down.json'), false);
    await assert.rejects(load('t/down.json'));
    assert.equal(loadFailed('t/down.json'), true, 'a request that fails');
    await assert.rejects(load('t/html.json'));
    assert.equal(loadFailed('t/html.json'), true, 'an answer that is not JSON');
    await assert.rejects(load('t/down.json'));
    assert.equal(asked.filter((u) => u.includes('down.json')).length, 2, 'the loader still forgets a failure, so another layer can retry');
    assert.deepEqual(await load('t/ok.json'), { ok: 1 });
    assert.equal(loadFailed('t/ok.json'), false);
    assert.equal(loadFailed(LANE_OVERVIEW_FILE), false);
  } finally {
    globalThis.fetch = realFetch;
  }
});

test('the layer calls the rules and the early request names the file it forgets', () => {
  const layer = src('map/modules/lanes.ts');
  assert.match(layer, /overviewUsable\(\{ plan, fam, vesselCount: vc\.size, selLane, down: overviewDown \|\| loadFailed\(LANE_OVERVIEW_FILE\) \}\)/);
  assert.match(layer, /drawFromOverview\(\s*\(\) => loadLaneOverview\(\),\s*yr,/);
  assert.match(layer, /overviewDown = true;/);
  assert.match(layer, /\.then\(\(needFull\) => \(needFull \? loadFull\(\)/);
  assert.doesNotMatch(layer, /ov\.some|OVERVIEW\.every|Array\.isArray\(ov\)/, 'the layer holds no rule of its own about the answer');
  assert.equal(LANE_OVERVIEW_FILE, 'freight/lanes-overview.json');
  assert.ok(src('lib/freight.ts').includes(`load<LaneFile[]>('${LANE_OVERVIEW_FILE}')`), 'freight.ts asks for the file the plan names');
});
