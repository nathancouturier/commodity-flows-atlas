/**
 * The lanes drawn from port to port: `node --test web/scripts/lane-drawing.test.mjs`.
 *
 * The rules (src/map/laneDrawRules.ts) are run as they are: when the lanes are drawn, in what order and how fast, that the lines have the look
 * of the map's own, and the shape of the lines over every lane of the atlas. What the drawing does to the map (src/map/laneDrawing.ts) is run
 * on a map of stand-ins: the map's own lines are out of sight while it runs, they show in the step in which it leaves, and it always leaves.
 * What only a browser shows (the pixels) is not run in this file.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { LANES_MS, LANE_LOOK, LANE_MS, LANE_STEP_MS, MESH, MESH_STRIDE, PACE_GLSL, ROUTES_IN_MS, laneMesh, laneShare, laneStep, lanesGrow, lanesMs, mercator, ribbon, routesShare, routesWait } from '../src/map/laneDrawRules.ts';
import { paceInOut } from '../src/lib/playRules.ts';
import { fakePage, inPage, lanesPage, target } from './fake-page.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = path.join(here, '../src');
const read = (rel) => fs.readFileSync(path.join(src, rel), 'utf8');
const sourceFiles = (dir) =>
  fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? sourceFiles(path.join(dir, e.name)) : [path.join(dir, e.name)]));
const lanesDir = path.join(here, '../../data/freight/lanes');
const files = fs.readdirSync(lanesDir).filter((f) => f.endsWith('.json')).map((f) => JSON.parse(fs.readFileSync(path.join(lanesDir, f), 'utf8'))).filter((f) => f.lanes);
const near = (a, b, why, by = 1e-9) => assert.ok(Math.abs(a - b) <= by, `${why ?? ''}: ${a}, expected ${b}`);

// ---------------------------------------------------------------- when, in what order, how fast

test('a lane takes 900 ms, the next one starts 18 ms later, and a set never takes more than 2 seconds', () => {
  assert.deepEqual([LANE_MS, LANE_STEP_MS, LANES_MS], [900, 18, 2000]);
  assert.equal(lanesMs(0), 900);
  assert.equal(lanesMs(1), 900);
  assert.equal(lanesMs(55), 900 + 54 * 18);
  for (const n of [1, 2, 55, 62, 63, 100, 308, 2000]) {
    assert.ok(lanesMs(n) <= LANES_MS + 1e-9, `${n} lanes: ${lanesMs(n)} ms`);
    assert.equal(laneShare(n - 1, n, lanesMs(n) + 1e-6), 1, `${n} lanes: the last one is whole at the end`);
    assert.ok(laneShare(n - 1, n, lanesMs(n) - 60) < 1);
  }
  assert.equal(laneStep(62), 18);
  assert.ok(laneStep(63) < 18);
});

test('lane 0 leaves first, every lane after it, and each goes from its loading port to its discharge port', () => {
  for (const n of [2, 55, 308]) {
    for (let at = 0; at <= 2000; at += 50) {
      for (let i = 1; i < n; i++) assert.ok(laneShare(i, n, at) <= laneShare(i - 1, n, at), `lane ${i} of ${n} at ${at} ms`);
    }
  }
  assert.equal(laneShare(0, 55, 0), 0);
  near(laneShare(0, 55, 450), 0.5, 'half of the way at half of the time');
  assert.equal(laneShare(0, 55, 900), 1);
  assert.equal(laneShare(54, 55, 54 * 18), 0);
  assert.equal(laneShare(7, 55, Infinity), 1);
  // the list that is drawn is sorted by volume, the largest first (as it is for the width and the order of the lines on the map)
  assert.match(read('map/modules/lanes.ts'), /for \(const \{ lane, file, v \} of items\.sort\(\(a, b\) => laneMt\(b\.v, b\.file\.unit\) - laneMt\(a\.v, a\.file\.unit\)\)\) \{/);
});

test('the graphics card works out the end of a line with the same pace', () => {
  const pace = new Function('x', `return ${PACE_GLSL}`);
  for (let i = 0; i <= 1000; i++) near(pace(i / 1000), paceInOut(i / 1000), `at ${i / 1000}`);
});

test('the lanes are drawn when they first come on the map and when another commodity is chosen, and by nothing else', () => {
  const grow = (before, commodity, page = null) => lanesGrow({ before, commodity, page });
  assert.equal(grow(undefined, null), true, 'the opening view');
  assert.equal(grow(undefined, 'iron-ore', 'commodity'), true, 'an address with a commodity');
  assert.equal(grow(null, 'iron-ore'), true, 'a commodity chosen on the opening view');
  assert.equal(grow(null, 'iron-ore', 'commodity'), true, 'and its page');
  assert.equal(grow('iron-ore', 'wheat', 'commodity'), true, 'another commodity');
  // a year, a vessel class, a number of lanes, the zoom, a page that closes: the commodity is the one of before
  assert.equal(grow('iron-ore', 'iron-ore', 'commodity'), false);
  assert.equal(grow('iron-ore', 'iron-ore'), false);
  assert.equal(grow(null, null), false);
  // the commodity is left for the opening view
  assert.equal(grow('iron-ore', null), false);
  // a page that keeps some lanes and fades or drops the rest
  for (const page of ['country', 'chokepoint', 'lane', 'route', 'infra', 'vessel', 'event', 'board']) {
    assert.equal(grow(undefined, null, page), false, page);
    assert.equal(grow(null, 'iron-ore', page), false, page);
  }
});

test('the routes of a commodity wait for its lane files only where its lanes are about to be drawn', () => {
  const wait = (commodity, page = null, flows = true) => routesWait({ commodity, flows, page });
  assert.deepEqual([wait('iron-ore'), wait('iron-ore', 'commodity')], [true, true]);
  // the opening view, the flows switched off, and every other page: the routes come as soon as their own files are there
  assert.deepEqual([wait(null), wait(null, 'commodity'), wait('iron-ore', null, false)], [false, false, false]);
  for (const page of ['country', 'chokepoint', 'lane', 'route', 'infra', 'vessel', 'event', 'board']) {
    assert.deepEqual([wait('iron-ore', page), lanesGrow({ before: null, commodity: 'iron-ore', page })], [false, false], page);
  }
  const routes = read('map/modules/routes.ts');
  assert.ok(routes.includes("const lanesFirst = routesWait({ commodity: k, flows: layers.value.flows, page: sel?.kind ?? null }) ? (LANE_GROUPS[k!] ?? []) : [];"));
  assert.ok(routes.includes('Promise.all([loadRoutes(), loadRouteGeo(), ...lanesFirst.map((g) => loadLaneFile(g).catch(() => null))])'), 'a lane file that does not come holds nothing back');
});

test('on the page: a year, a class of vessel, a tab, a page or its closing puts other lanes on the map without drawing them', async () => {
  const s = await lanesPage();
  const { store } = s;
  /** What the module of the lanes puts on the map after an act: "drawn" from port to port, or "lines" that stand at once. */
  const after = async (act) => {
    act();
    await s.settled();
    const how = [...new Set(s.log.splice(0).filter((a) => !a.includes('ship')).map((a) => a.split(' ')[0]))];
    assert.equal(how.length, 1, `${how}`);
    return how[0];
  };
  await s.settled();
  const opening = s.log.splice(0);
  assert.match(opening.join(), /^drawn \d+$/, 'the opening map');
  assert.equal(await after(() => (store.year.value = 2019)), 'lines');
  assert.equal(await after(() => (store.year.value = null)), 'lines');
  assert.equal(await after(() => (store.commodity.value = 'iron-ore')), 'drawn', 'a commodity');
  assert.equal(await after(() => store.select({ kind: 'lane', id: 'iron-ore:BRA-CHN' })), 'lines');
  assert.equal(await after(() => store.select(null)), 'lines');
  assert.equal(await after(() => store.toggleLayer('flows', false)), 'lines');
  assert.equal(await after(() => store.toggleLayer('flows', true)), 'lines');
  assert.equal(await after(() => (store.commodity.value = 'wheat')), 'drawn', 'another commodity');
  assert.equal(await after(() => (store.vesselClasses.value = new Set(['panamax']))), 'lines');
  assert.equal(await after(() => (store.vesselClasses.value = new Set())), 'lines');
  assert.equal(await after(() => (store.commodity.value = null)), 'lines');
  assert.equal(await after(() => store.setFamily('energy')), 'lines');
  // the first lanes of a visit that starts on the Freight tab come with the tab that is chosen after it
  const freight = await lanesPage({ hash: '#f=freight' });
  await freight.settled();
  assert.deepEqual(freight.log.splice(0), ['lines 0']);
  freight.store.setFamily('all');
  await freight.settled();
  assert.deepEqual(freight.log, opening);
});

test('the dots keep to the part of a lane that is drawn', async () => {
  const page = fakePage();
  const dots = [];
  const ctx = { arc: (x) => dots.push(x), clearRect() {}, setTransform() {}, beginPath() {}, fill() {} };
  page.document.createElement = () => ({ style: {}, setAttribute() {}, getContext: () => ctx });
  // a map of stand-ins of 1,000 by 600 px on which one degree is 10 px
  const map = {
    getContainer: () => ({ clientWidth: 1000, clientHeight: 600, appendChild() {} }),
    on() {},
    getZoom: () => 2,
    project: ([lng, lat]) => ({ x: 500 + lng * 10, y: 300 - lat * 10 }),
    unproject: ([x, y]) => ({ lng: (x - 500) / 10, lat: (300 - y) / 10 }),
  };
  const { FlowOverlay } = await inPage('map/flowOverlay.ts', page);
  const overlay = new FlowOverlay(map);
  // from 100 px to 900 px
  const lane = { id: 'a', coords: [[-40, 0], [40, 0]], color: '#3157d5', weight: 1 };
  /** The dot that is furthest along the lane in sixty frames, which are more than a dot takes to the place of the next one. */
  const furthest = (reach) => {
    overlay.setPaths('lanes', [{ ...lane, reach }]);
    dots.length = 0;
    for (let i = 0; i < 60; i++) page.frame();
    return Math.max(0, ...dots);
  };
  assert.equal(furthest(() => 0), 0, 'no dot on a lane that has not begun');
  const half = furthest(() => 0.5);
  assert.ok(half <= 500 && half > 470, `half of the lane: ${half}`);
  for (const whole of [furthest(() => 1), furthest(undefined)]) assert.ok(whole > 870, `the whole lane: ${whole}`);
  // each line has its own share
  assert.match(read('map/controller.ts'), /reach: reach && \(\(\) => reach\(i\)\),/);
});

test('only the seaborne lanes are drawn from port to port', () => {
  const calls = sourceFiles(src)
    .filter((f) => /\.tsx?$/.test(f) && !f.endsWith('controller.ts'))
    .flatMap((f) => [...fs.readFileSync(f, 'utf8').matchAll(/\bsetLineSet\('(\w+)', [^;]*;/g)].map((m) => ({ key: m[1], call: m[0] })));
  assert.ok(calls.length >= 5, `${calls.length} calls`);
  assert.deepEqual([...new Set(calls.map((c) => c.key))].sort(), ['land', 'lanes', 'routes']);
  const grown = calls.filter((c) => /lanesGrow\(/.test(c.call));
  assert.equal(grown.length, 1);
  assert.equal(grown[0].key, 'lanes');
  for (const c of calls) if (c !== grown[0]) assert.match(c.call, /^setLineSet\('\w+', (\[\]|[\w.]+)\);$/, c.call);
  assert.match(read('map/controller.ts'), /export function setLineSet\(key: string, features: [^)]*, grow = false\) \{/);
});

// ---------------------------------------------------------------- the look and the shape

test('the lines are drawn with the widths, the opacity and the blur of the map\'s own line layers', () => {
  const controller = read('map/controller.ts');
  const widths = (after) => {
    const m = new RegExp(`'line-width': \\['\\*', \\['interpolate', \\['linear'\\], \\['get', 'w'\\], 0, ([\\d.]+), 1, ([\\d.]+)\\], ${after}`).exec(controller);
    assert.ok(m, after);
    return [Number(m[1]), Number(m[2])];
  };
  assert.deepEqual([...LANE_LOOK.casing.width], widths('hlK\\]'));
  assert.deepEqual([...LANE_LOOK.line.width], widths('hoverK\\]'));
  assert.deepEqual([...LANE_LOOK.dashed.width], widths(`\\['case', isSoft, ${LANE_LOOK.dashed.soft}, 1\\]\\]`));
  assert.match(controller, new RegExp(`const casingOp: ExpressionSpecification = \\['case', isDim, 0, isHl, 1, isHover, 0\\.75, ${LANE_LOOK.casing.opacity}\\];`));
  assert.match(controller, new RegExp(`'line-blur': ${LANE_LOOK.casing.blur},`));
  // a lane at rest is opaque, and the three kinds of lines of a set go out of sight together
  assert.equal([...controller.matchAll(/'line-opacity': .*\['\*', shown, /g)].length, 3);
  // the layer that draws the freight routes takes its paint from the lines
  assert.match(controller, /paint: \{ \.\.\.linePaint, 'line-dasharray': dashOf \},/);
  assert.match(controller, /const shown: ExpressionSpecification = \['-', 1, \['number', \['feature-state', 'away'\], 0\]\];/);
  // the edge is white and the dashes are the ones of the layer
  const drawing = read('map/laneDrawing.ts');
  assert.match(drawing, /pass\(0, mesh\.solid, \{ \.\.\.casing, color: rgb\(UI\.white\) \}\);\s+pass\(0, mesh\.solid, line\);/);
  assert.match(drawing, /dash: \[ALT_DASH\[0\] \* longer, \(ALT_DASH\[0\] \+ ALT_DASH\[1\]\) \* longer\]/);
  assert.match(controller, /'line-dasharray': ALT_DASH,/);
});

test('a straight line is a ribbon of four points, longer by half its width at the ends that are round', () => {
  const flat = ribbon([[0, 0], [1, 0]], false);
  assert.equal(flat.length, 1);
  // to the east: the left side is the north (y grows to the south)
  assert.deepEqual(flat.edge.map((p) => [p.x, p.y, p.ex, p.ey, p.along, p.side, p.cap]), [
    [0, 0, 0, -1, 0, 1, 0], [0, 0, 0, 1, 0, -1, 0],
    [1, 0, 0, -1, 1, 1, 0], [1, 0, 0, 1, 1, -1, 0],
  ].map((r) => r.map((v) => v + 0)));
  const round = ribbon([[0, 0], [1, 0]], true);
  assert.deepEqual(round.edge.map((p) => [p.ex, p.ey, p.cap]), [[-1, -1, -1], [-1, 1, -1], [1, -1, 1], [1, 1, 1]]);
  // the same point twice is one point, and a line without length is none
  assert.deepEqual(ribbon([[0, 0], [0, 0], [1, 0], [1, 0]], false), flat);
  assert.deepEqual(ribbon([[2, 2], [2, 2]], true), { edge: [], length: 0 });
});

test('a corner is round on its outer side, at half a width from the line, and never leaves a gap', () => {
  for (const deg of [-170, -119, -90, -40, 40, 90, 119, 170]) {
    const a = (deg * Math.PI) / 180;
    const { edge, length } = ribbon([[0, 0], [1, 0], [1 + Math.cos(a), Math.sin(a)]], false);
    near(length, 2, `${deg}: the length`);
    const corner = edge.slice(2, -2);
    // y grows to the south: a turn to the right (deg above 0) has its outer side on the left
    const outer = corner.filter((p) => p.side === (deg > 0 ? 1 : -1)).map((p) => [p.ex, p.ey]);
    const inner = corner.filter((p) => p.side === (deg > 0 ? -1 : 1)).map((p) => [p.ex, p.ey]);
    for (const [x, y] of outer) near(Math.hypot(x, y), 1, `${deg}: the outer side`);
    // it starts where the first stretch ends and ends where the second one starts, in steps of about 20 degrees
    const before = edge.slice(0, 2).find((p) => p.side === (deg > 0 ? 1 : -1));
    const after = edge.slice(-2).find((p) => p.side === (deg > 0 ? 1 : -1));
    near(Math.hypot(outer[0][0] - before.ex, outer[0][1] - before.ey), 0, `${deg}: from the first stretch`);
    near(Math.hypot(outer.at(-1)[0] - after.ex, outer.at(-1)[1] - after.ey), 0, `${deg}: to the second one`);
    outer.slice(1).forEach(([x, y], i) => assert.ok(Math.hypot(x - outer[i][0], y - outer[i][1]) < 2 * Math.sin((15.1 * Math.PI) / 180), `${deg}: a step`));
    // the inner side is one point on the line that halves the corner, until the corner is so sharp that it would lie far away
    for (const [x, y] of inner) near(Math.hypot(x, y), Math.abs(deg) < 120 ? 1 / Math.cos(a / 2) : 1, `${deg}: the inner side`);
  }
  // a gentle corner is one point on each side
  assert.equal(ribbon([[0, 0], [1, 0], [2, 0.1]], false).edge.length, 6);
});

test('every lane of the atlas becomes a ribbon: whole, in the order of the list, and small enough to be sent at once', () => {
  let most = 0;
  for (const file of files) {
    const lanes = file.lanes.filter((l) => l.set !== 'history');
    const { data, solid, dashed, west, east } = laneMesh(lanes.map((l) => ({ coords: l.g, color: '#3d5cc4', w: 0.5, dash: l.mode === 'mixed' })));
    assert.equal(data.length, (solid + dashed) * MESH_STRIDE, file.group);
    assert.ok(data.every(Number.isFinite), file.group);
    most = Math.max(most, data.byteLength);
    const lngs = lanes.flatMap((l) => l.g.map((c) => c[0]));
    assert.deepEqual([west, east], [Math.min(...lngs), Math.max(...lngs)]);
    // each lane keeps its start, whichever part it is in, and its length is the length of its last point
    const at = (i, name) => {
      let offset = 0;
      for (const [n, size] of MESH) {
        if (n === name) return [...data.slice(i * MESH_STRIDE + offset, i * MESH_STRIDE + offset + size)];
        offset += size;
      }
      return [];
    };
    const starts = new Map();
    for (let i = 0; i < solid + dashed; i++) {
      const [, start, length] = at(i, 'a_lane');
      const [along] = at(i, 'a_line');
      assert.ok(along <= length * (1 + 1e-6));
      starts.set(start, Math.max(starts.get(start) ?? 0, along / length));
    }
    assert.equal(starts.size, lanes.length, `${file.group}: one start for each lane`);
    for (const [, reached] of starts) near(reached, 1, file.group, 1e-6);
  }
  assert.ok(most < 2_000_000, `${most} bytes at most`);
});

test('the places are those of the map: the web Mercator plane, one wide', () => {
  assert.deepEqual(mercator([0, 0]).map((v) => Math.round(v * 1e12) / 1e12), [0.5, 0.5]);
  assert.equal(mercator([-180, 0])[0], 0);
  assert.equal(mercator([190, 0])[0], 370 / 360, 'a place beyond the edge of the world goes on');
  near(mercator([0, 85.0511287798])[1], 0, 'the top of the map', 1e-9);
  near(mercator([0, -85.0511287798])[1], 1, 'its bottom', 1e-9);
});

// ---------------------------------------------------------------- on a map

/** A map of stand-ins: the order of its layers, the lines that are out of sight, and what it is asked for. */
function fakeMap() {
  const heard = [];
  const map = {
    order: ['sea', 'ls-lanes-casing', 'ls-lanes-line', 'ls-lanes-alt', 'names'],
    /** the lanes that are out of sight, and how much of each freight route is */
    away: new Set(),
    routes: new Map(),
    /** whether the land is drawn, and whether the lines are cut */
    land: true,
    loaded: true,
    repaints: 0,
    fails: false,
    heard,
    stage: target(),
    getCanvasContainer: () => map.stage,
    addLayer(layer, before) {
      if (map.fails) throw new Error('no program');
      map.order.splice(map.order.indexOf(before), 0, layer.id);
    },
    removeLayer: (id) => (map.order = map.order.filter((l) => l !== id)),
    moveLayer(id, before) {
      map.removeLayer(id);
      map.order.splice(map.order.indexOf(before), 0, id);
    },
    getLayersOrder: () => [...map.order],
    getLayer: (id) => (map.order.includes(id) ? { id } : undefined),
    setFeatureState({ source, id }, { away }) {
      if (source === 'ls-routes') return map.routes.set(id, away);
      assert.equal(source, 'ls-lanes');
      assert.ok(away === 0 || away === 1, 'a lane is there or it is not');
      return away ? map.away.add(id) : map.away.delete(id);
    },
    isSourceLoaded: (source) => (source === 'countries' ? map.land : map.loaded),
    triggerRepaint: () => map.repaints++,
    on: (type, fn) => heard.push({ type, fn }),
    off: (type, fn) => heard.splice(heard.findIndex((h) => h.type === type && h.fn === fn), 1),
    render: () => heard.filter((h) => h.type === 'render').forEach((h) => h.fn()),
  };
  return map;
}
const DRAW = 'ls-lanes-draw';
const lines = (n, id = 'x', label = '') =>
  Array.from({ length: n }, (_, i) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: [[0, 0], [10 + i, 5], [30, i]] }, properties: { id: `${id}${i}`, kind: 'lane', color: '#3d5cc4', w: 0.5, dash: i === 1, label } }));
const ids = (n) => Array.from({ length: n }, (_, i) => i + 1);
async function drawingOn() {
  const page = fakePage();
  const map = fakeMap();
  const { growLines, comeAfter, lanesDrawing } = await inPage('map/laneDrawing.ts', page);
  /** Frames of 16 ms until this time after the first one. */
  const until = (ms, from = 0) => {
    for (let t = from; t < ms; t += 16) page.frame();
  };
  return { page, map, until, lanesDrawing, grow: (set, before, on = true) => growLines(map, 'ls-lanes', set, before, on), routes: (n) => comeAfter(map, 'ls-routes', n) };
}
/** The map is as it would be without a drawing. */
function asBefore(page, map) {
  assert.deepEqual(map.order, ['sea', 'ls-lanes-casing', 'ls-lanes-line', 'ls-lanes-alt', 'names']);
  assert.deepEqual([...map.away], []);
  assert.deepEqual([map.heard.length, map.stage.heard.length, page.frames.size, page.timers.size, page.listeners()], [0, 0, 0, 0, 0]);
}

test('while the lanes are drawn the map\'s own lines are out of sight, and they show in the step in which the drawing leaves', async () => {
  const { page, map, until, grow } = await drawingOn();
  const reach = grow(lines(3), 0);
  assert.equal(map.order.indexOf(DRAW), map.order.indexOf('ls-lanes-casing') - 1, 'in the place of the lanes in the order of the layers');
  assert.deepEqual([...map.away], ids(3));
  assert.equal(reach(0), 0);
  page.frame();
  until(450);
  assert.ok(reach(0) > 0.45 && reach(0) < 0.65 && reach(1) < reach(0) && reach(2) < reach(1));
  until(lanesMs(3) + 40, 450);
  asBefore(page, map);
  assert.deepEqual(ids(3).map((i) => reach(i - 1)), [1, 1, 1], 'the dots have the whole lane');
});

test('on a map that opens the lanes wait for the land they leave from, and stand whole when it does not come', async () => {
  const { page, map, until, grow } = await drawingOn();
  map.land = false;
  const reach = grow(lines(3), 0);
  until(900);
  assert.deepEqual([reach(0), map.repaints], [0, 0], 'nothing is drawn over an empty sea');
  map.land = true;
  page.frame();
  until(450);
  assert.ok(reach(0) > 0.45 && reach(0) < 0.65);
  until(lanesMs(3) + 40, 450);
  asBefore(page, map);
  const late = await drawingOn();
  late.map.land = false;
  const whole = late.grow(lines(3), 0);
  late.until(2100);
  assert.equal(whole(2), 1);
  asBefore(late.page, late.map);
});

test('lines that are still on their way when the drawing is over are waited for, four seconds at most', async () => {
  for (const arrive of [true, false]) {
    const { page, map, until, grow } = await drawingOn();
    const reach = grow(lines(3), 0);
    map.loaded = false;
    until(lanesMs(3) + 60);
    assert.ok(map.order.includes(DRAW), 'the drawing stands in for them');
    assert.equal(reach(2), 1, 'whole');
    assert.deepEqual([...map.away], ids(3));
    assert.equal(page.frames.size, 0, 'and nothing moves any more');
    map.render();
    assert.ok(map.order.includes(DRAW));
    if (arrive) {
      map.loaded = true;
      map.render();
    } else page.pass(4000);
    asBefore(page, map);
  }
});

test('the same lanes put again leave the drawing as it is, and other ones end it', async () => {
  const { page, map, until, grow } = await drawingOn();
  const reach = grow(lines(3), 0);
  page.frame();
  until(300);
  // the names of the sources have come: the labels alone change
  assert.equal(grow(lines(3, 'x', 'with its source'), 3, false), reach);
  assert.ok(map.order.includes(DRAW) && reach(0) > 0 && reach(0) < 1);
  // another year: other lines, not drawn
  assert.equal(grow(lines(2, 'y'), 3, false), undefined);
  asBefore(page, map);
});

test('a commodity chosen while the lanes of another one are drawn starts its own drawing, and no line of either shows meanwhile', async () => {
  const { page, map, until, grow } = await drawingOn();
  grow(lines(5), 0);
  page.frame();
  until(300);
  const reach = grow(lines(3, 'y'), 5);
  assert.equal(map.order.filter((l) => l === DRAW).length, 1);
  assert.deepEqual([...map.away].sort(), ids(5), 'the five lines of before are still on the map until the new ones are cut');
  assert.equal(reach(0), 0);
  page.frame();
  until(lanesMs(3) + 40);
  asBefore(page, map);
});

test('an act of the visitor ends the drawing at once', async () => {
  const { page, map, until, grow } = await drawingOn();
  grow(lines(3), 0);
  page.frame();
  until(100);
  page.window.fire('wheel');
  asBefore(page, map);
});

// ---------------------------------------------------------------- the freight routes, which lie over the lanes

/** How much of each of the first `n` routes is out of sight, when it is the same for all of them. */
const routesAway = (map, n) => {
  const all = ids(n).map((id) => map.routes.get(id) ?? 0);
  assert.equal(new Set(all).size, 1, 'the same for every route');
  return all[0];
};

test('the freight routes come in within 0.4 seconds, by steps that only go up', () => {
  assert.equal(ROUTES_IN_MS, 400);
  assert.deepEqual([routesShare(0), routesShare(200), routesShare(400), routesShare(9999)], [0, 0.5, 1, 1]);
  const steps = new Set(Array.from({ length: 401 }, (_, at) => routesShare(at)));
  assert.equal(steps.size, 9);
  for (let at = 1; at <= 400; at++) assert.ok(routesShare(at) >= routesShare(at - 1));
  // the set that waits is the one of the freight routes, and no other
  assert.match(read('map/controller.ts'), /const reach = key === 'routes' \? comeAfter\(m, `ls-\$\{key\}`, features\.length\) : growLines\(/);
});

test('the freight routes are out of sight while the lanes are drawn, then come in, and their dots come back with them', async () => {
  const { page, map, until, grow, routes, lanesDrawing } = await drawingOn();
  const dots = routes(4);
  assert.deepEqual([routesAway(map, 4), dots(), lanesDrawing()], [0, 1, false], 'without a drawing they stand');
  // a commodity is chosen: lanes were on the map before
  grow(lines(3), 3);
  assert.deepEqual([routesAway(map, 4), dots(), lanesDrawing()], [1, 0, true]);
  page.frame();
  until(lanesMs(3) - 40);
  assert.equal(routesAway(map, 4), 1, 'until the last lane is drawn');
  until(lanesMs(3) + 20, lanesMs(3) - 40);
  assert.deepEqual([map.order.includes(DRAW), lanesDrawing()], [false, true], 'the passages come after the routes');
  const seen = [];
  for (let t = 0; t < 480; t += 16) {
    page.frame();
    seen.push(routesAway(map, 4));
    assert.equal(dots(), seen.at(-1) === 0 ? 1 : 0);
    assert.equal(lanesDrawing(), seen.at(-1) > 0);
  }
  assert.ok(seen.some((v) => v > 0 && v < 1) && seen.every((v, i) => i === 0 || v <= seen[i - 1]), seen.join(' '));
  assert.equal(seen.at(-1), 0);
  asBefore(page, map);
});

test('freight routes that arrive while the lanes are drawn wait too, and each one of them is there at the end', async () => {
  const { page, map, until, grow, routes } = await drawingOn();
  grow(lines(3), 3);
  page.frame();
  until(200);
  routes(6);
  assert.equal(routesAway(map, 6), 1);
  // another set meanwhile, a smaller one and then a larger one
  routes(2);
  routes(9);
  assert.equal(routesAway(map, 9), 1);
  routes(1);
  until(lanesMs(3) + 40, 200);
  until(480);
  assert.equal(routesAway(map, 9), 0);
  asBefore(page, map);
});

test('under the opening the freight routes wait for the first lanes, and routes that the visitor saw before the first lanes stay', async () => {
  const { page, map, until, grow, routes, lanesDrawing } = await drawingOn();
  page.cover = {};
  routes(4);
  grow(lines(3), 0);
  until(1500);
  assert.deepEqual([routesAway(map, 4), [...map.away], lanesDrawing()], [1, ids(3), true], 'nothing moves under the cover');
  page.cover = null;
  page.frame();
  until(lanesMs(3) + 40);
  until(480);
  assert.equal(routesAway(map, 4), 0);
  asBefore(page, map);

  const slow = await drawingOn();
  slow.routes(4);
  slow.grow(lines(3), 0);
  assert.equal(routesAway(slow.map, 4), 0, 'they are not taken away');
  for (let t = 0; t < lanesMs(3) + 560; t += 16) {
    slow.page.frame();
    assert.equal(routesAway(slow.map, 4), 0, `nor when the lanes are drawn: ${t} ms`);
  }
  asBefore(slow.page, slow.map);
});

test('lanes that come back after a page without lanes are not the first ones: the freight routes wait for them', async () => {
  const { page, map, until, grow, routes } = await drawingOn();
  routes(4);
  grow(lines(3), 0);
  page.frame();
  until(lanesMs(3) + 600);
  grow([], 3, false); // the Freight tab, or a commodity without lanes
  routes(2);
  grow(lines(5, 'y'), 0);
  assert.equal(routesAway(map, 2), 1);
  page.frame();
  until(lanesMs(5) + 40);
  until(480);
  assert.equal(routesAway(map, 4), 0);
  asBefore(page, map);
});

test('freight routes switched on while the first lanes are drawn wait too, and the passages wait for a drawing that stands in', async () => {
  const { page, map, until, grow, routes, lanesDrawing } = await drawingOn();
  routes(0);
  grow(lines(3), 0);
  page.frame();
  until(200);
  routes(4);
  assert.equal(routesAway(map, 4), 1);
  map.loaded = false;
  until(lanesMs(3) + 60, 200);
  assert.deepEqual([routesAway(map, 4), lanesDrawing()], [1, true], 'the lanes of the map are still on their way');
  map.loaded = true;
  map.render();
  until(480);
  assert.deepEqual([routesAway(map, 4), lanesDrawing()], [0, false]);
  asBefore(page, map);
});

test('a set of freight routes put while they come in, a larger one or a smaller one, leaves no route half seen', async () => {
  const { page, map, until, grow, routes } = await drawingOn();
  routes(4);
  grow(lines(3), 3);
  page.frame();
  until(lanesMs(3) + 200);
  const half = routesAway(map, 4);
  assert.ok(half > 0 && half < 1);
  routes(9);
  assert.equal(routesAway(map, 9), half);
  routes(2);
  until(480);
  assert.equal(routesAway(map, 9), 0);
  asBefore(page, map);
});

test('an act of the visitor puts the freight routes on the map at once, whether the lanes are being drawn or the routes are coming in', async () => {
  for (const when of [300, lanesMs(3) + 150]) {
    const { page, map, until, grow, routes } = await drawingOn();
    routes(4);
    grow(lines(3), 3);
    page.frame();
    until(when);
    assert.ok(routesAway(map, 4) > 0, `${when} ms`);
    page.window.fire('pointerdown');
    assert.equal(routesAway(map, 4), 0, `${when} ms`);
    asBefore(page, map);
  }
});

test('lanes that waited too long for their place stand whole, and the freight routes with them', async () => {
  const { page, map, until, grow, routes } = await drawingOn();
  map.land = false;
  routes(4);
  grow(lines(3), 3);
  until(1900);
  assert.equal(routesAway(map, 4), 1);
  until(2100, 1900);
  assert.equal(routesAway(map, 4), 0);
  asBefore(page, map);
});

test('another commodity chosen meanwhile keeps the freight routes away until its own lanes are drawn', async () => {
  for (const when of [300, lanesMs(3) + 150]) {
    const { page, map, until, grow, routes } = await drawingOn();
    routes(4);
    grow(lines(3), 3);
    page.frame();
    until(when);
    grow(lines(5, 'y'), 3);
    assert.equal(routesAway(map, 4), 1, `${when} ms`);
    page.frame();
    until(lanesMs(5) - 40);
    assert.equal(routesAway(map, 4), 1, `${when} ms`);
    until(600);
    assert.equal(routesAway(map, 4), 0, `${when} ms`);
    asBefore(page, map);
  }
});

test('a graphics context that is lost ends the drawing before the map library lets go of its layers', async () => {
  for (const loaded of [true, false]) {
    const { page, map, until, grow, routes } = await drawingOn();
    routes(4);
    grow(lines(3), 3);
    page.frame();
    until(300);
    map.loaded = loaded;
    assert.equal(map.stage.heard.length, 1);
    assert.equal(map.stage.heard[0].options.capture, true, 'heard on the way to the canvas');
    map.stage.fire('webglcontextlost');
    assert.equal(routesAway(map, 4), 0);
    asBefore(page, map);
  }
});

test('the drawing keeps its place when the layers of the map are put in another order', async () => {
  const { page, map, grow } = await drawingOn();
  grow(lines(3), 0);
  page.frame();
  map.order = ['sea', DRAW, 'icons', 'ls-lanes-casing', 'ls-lanes-line', 'names'];
  page.frame();
  assert.deepEqual(map.order, ['sea', 'icons', DRAW, 'ls-lanes-casing', 'ls-lanes-line', 'names']);
});

test('without lines, without a movement or without a program the map\'s own lines stand from the first moment', async (t) => {
  t.mock.method(console, 'warn', () => {});
  for (const change of [(p) => (p.query.matches = true), (p) => (p.document.hidden = true), (_p, m) => (m.fails = true)]) {
    const { page, map, grow, routes, lanesDrawing } = await drawingOn();
    change(page, map);
    routes(4);
    assert.equal(grow(lines(3), 2), undefined);
    assert.deepEqual([routesAway(map, 4), routes(5)(), lanesDrawing()], [0, 1, false], 'and so do the freight routes');
    asBefore(page, map);
  }
  // a second drawing that finds no program, in the place of the first one
  const second = await drawingOn();
  second.routes(4);
  second.grow(lines(3), 3);
  second.map.fails = true;
  assert.equal(second.grow(lines(2, 'y'), 3), undefined);
  assert.equal(routesAway(second.map, 4), 0);
  asBefore(second.page, second.map);

  const { page, map, grow } = await drawingOn();
  assert.equal(grow([], 0), undefined);
  assert.equal(grow(lines(3), 0, false), undefined);
  asBefore(page, map);
});
