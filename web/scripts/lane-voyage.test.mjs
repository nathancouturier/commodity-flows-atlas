/**
 * The ship that runs a selected lane once: `node --test web/scripts/lane-voyage.test.mjs`.
 *
 * It is a drawing: it says so, and it says nothing that the lane's page does not say. The figures (src/lib/laneVoyage.ts) and the rules
 * (src/map/voyageRules.ts) are run over every lane of the atlas. When the ship leaves, what stops it and what is left of it afterwards
 * (src/map/voyageShip.ts) is run on a map of stand-ins.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { voyageFigures } from '../src/lib/laneVoyage.ts';
import { screenPath } from '../src/map/copies.ts';
import { OVERLAYS, OVERLAYS_WHEN_OPEN } from '../src/map/labelRules.ts';
import { DRAWING_WORDS, TAG_FLIP, TAG_GAP, TAG_ROOM, VOYAGE, VOYAGE_MS, clearOf, pathFits, shipAt, tagAt, voyageAt, voyageLabel, voyageText } from '../src/map/voyageRules.ts';
import { fakePage, inPage, lanesPage } from './fake-page.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');
const data = (rel) => JSON.parse(fs.readFileSync(path.join(here, '../../data', rel), 'utf8'));
const lanesDir = path.join(here, '../../data/freight/lanes');
const lanes = fs.readdirSync(lanesDir).filter((f) => f.endsWith('.json')).flatMap((f) => data(`freight/lanes/${f}`).lanes ?? []);
const classes = Object.fromEntries(data('freight/vessel-classes.json').map((c) => [c.id, c]));
/** The figures of a lane as the site makes them (`laneVoyage` in src/lib/freight.ts), from the files. */
const figuresOf = (lane) => {
  const speed = classes[lane.vclass[0]]?.speed;
  return voyageFigures(lane, speed, !speed);
};
const textOf = (lane) => voyageText({ cargo: 'Cargo', from: 'A', to: 'B', mixed: lane.mode === 'mixed', points: lane.g.length, days: lane.days, figures: figuresOf(lane) });

// ---------------------------------------------------------------- the figures

test('the page of a lane and its ship print the distance, the days and the speed from the same function', () => {
  const view = read('components/views/LaneView.tsx');
  assert.match(view, /const voyage = laneVoyage\(lane\);/);
  assert.match(view, /<Kpi label="Distance" value=\{`\$\{voyage\.nm\} nm`\}/);
  assert.match(view, /value=\{voyage\.days != null \? `\$\{voyage\.days\} d` : '—'\}/);
  assert.match(view, /ladenSub\(voyage\.kn!, classSpeed\.y\)/);
  const module = read('map/modules/lanes.ts');
  assert.match(module, /figures: laneVoyage\(lane\),/);
  // the rules and the ship hold no arithmetic on them: the text is put together from the three figures
  assert.match(read('map/voyageRules.ts'), /end: `\$\{nm\} nm, \$\{days\} \$\{days === '1' \? 'day' : 'days'\} at \$\{kn\} knots`,/);
  assert.doesNotMatch(read('map/voyageRules.ts') + read('map/voyageShip.ts'), /distanceNm|speedKn|\/ 24|\* 24/);
});

test('the text of a voyage: the largest iron ore lane from Brazil, with the figures of its page', () => {
  const lane = lanes.find((l) => l.id === 'iron-ore:BRA-CHN');
  const f = figuresOf(lane);
  assert.equal(f.nm, lane.distanceNm.toLocaleString('en-US'));
  assert.equal(f.days, String(lane.days));
  assert.equal(f.kn, String(classes[lane.vclass[0]].speed.v));
  const text = voyageText({ cargo: 'Iron ore', from: 'Brazil', to: 'China', mixed: false, points: lane.g.length, days: lane.days, figures: f });
  assert.deepEqual(text, { name: 'Iron ore, Brazil to China', days: lane.days, end: `${f.nm} nm, ${f.days} days at ${f.kn} knots` });
});

test('a lane that goes partly by land, one without a route, without days or without a speed has no ship', () => {
  const figures = { nm: '1,000', days: '4', kn: '11' };
  const whole = { cargo: 'Coal', from: 'A', to: 'B', mixed: false, points: 9, days: 4, figures };
  assert.ok(voyageText(whole));
  assert.equal(voyageText({ ...whole, mixed: true }), null);
  assert.equal(voyageText({ ...whole, points: 1 }), null);
  assert.equal(voyageText({ ...whole, points: 0 }), null);
  assert.equal(voyageText({ ...whole, days: null }), null);
  assert.equal(voyageText({ ...whole, days: 0 }), null);
  assert.equal(voyageText({ ...whole, figures: { ...figures, days: null } }), null);
  assert.equal(voyageText({ ...whole, figures: { ...figures, kn: null } }), null);
  // a class that the catalogue has no speed for (container ships): the page prints no days, and there is no ship
  assert.deepEqual(voyageFigures({ distanceNm: 1000, days: 4 }, undefined, true), { nm: '1,000', days: null, kn: null });
  assert.equal(voyageText({ ...whole, days: 1, figures: { ...figures, days: '1' } }).end, '1,000 nm, 1 day at 11 knots');
});

test('over every lane of the atlas: one that goes wholly by sea has a ship, and its text holds the words of its page', () => {
  let ships = 0;
  for (const lane of lanes) {
    const text = textOf(lane);
    const speed = classes[lane.vclass[0]]?.speed;
    assert.equal(text !== null, lane.mode !== 'mixed' && lane.g.length > 1 && lane.days > 0 && !!speed, lane.id);
    if (!text) continue;
    ships++;
    const f = figuresOf(lane);
    assert.ok(text.end.startsWith(`${f.nm} nm, ${f.days} day`) && text.end.endsWith(` at ${speed.v} knots`), `${lane.id}: ${text.end}`);
    assert.doesNotMatch(text.end + text.name, /[–—]|null|undefined|NaN/, lane.id);
  }
  assert.ok(ships > 3000, `${ships} lanes with a ship`);
  assert.ok(lanes.some((l) => l.mode === 'mixed'), 'some lanes go partly by land');
});

test('on the page: the label has the cargo, the countries and the figures of the page of its lane, once the catalogues are there', async () => {
  const s = await lanesPage();
  const select = async (id) => {
    s.store.select({ kind: 'lane', id });
    await s.settled();
  };
  await select('iron-ore:BRA-CHN');
  assert.equal(s.words(), null, 'no ship without the speed of its vessels');
  await s.catalogues();
  const lane = lanes.find((l) => l.id === 'iron-ore:BRA-CHN');
  const f = figuresOf(lane);
  assert.deepEqual(s.freight.laneVoyage(lane), f);
  assert.deepEqual(s.words(), { name: 'Iron ore, Brazil to China', days: lane.days, end: `${f.nm} nm, ${f.days} days at ${f.kn} knots` });
  await select(lanes.find((l) => l.mode === 'mixed' && l.g.length > 1).id);
  assert.equal(s.words(), null, 'a lane that goes partly by land');
  // a catalogue that has the class and no speed for it: the page prints no days
  s.freight.vesselClassList.value = s.freight.vesselClassList.value.map((v) => ({ ...v, speed: undefined, speedKn: undefined }));
  assert.deepEqual(s.freight.laneVoyage(lane), { nm: f.nm, days: null, kn: null });
});

// ---------------------------------------------------------------- the movement

test('the label names the voyage, counts the days from 1 to the last, and ends on the figures', () => {
  assert.deepEqual(VOYAGE, { name: 700, run: 3000, rest: 2000, fade: 400 });
  assert.equal(VOYAGE_MS, 6100);
  const text = { name: 'Iron ore, Brazil to China', days: 44.3, end: '11,690 nm, 44.3 days at 11 knots' };
  assert.equal(voyageLabel(text, 0), text.name);
  assert.equal(voyageLabel(text, VOYAGE.name - 1), text.name);
  const days = [];
  for (let at = VOYAGE.name; at < VOYAGE.name + VOYAGE.run; at++) {
    const m = /^Day (\d+)$/.exec(voyageLabel(text, at));
    assert.ok(m, `at ${at} ms`);
    days.push(Number(m[1]));
  }
  assert.equal(days[0], 1);
  assert.equal(days.at(-1), 44);
  days.slice(1).forEach((d, i) => assert.ok(d - days[i] === 0 || d - days[i] === 1, 'no day is left out'));
  for (const at of [VOYAGE.name + VOYAGE.run, VOYAGE_MS - 1]) assert.equal(voyageLabel(text, at), text.end);
  // a voyage of less than a day is one day at sea
  assert.equal(voyageLabel({ ...text, days: 0.4 }, 2000), 'Day 1');
});

test('the ship lies at the loading port, runs for 3 seconds, slow at both ends, and lies at the discharge port', () => {
  assert.equal(voyageAt(0).share, 0);
  assert.equal(voyageAt(VOYAGE.name).share, 0);
  assert.equal(voyageAt(VOYAGE.name + VOYAGE.run / 2).share, 0.5);
  assert.equal(voyageAt(VOYAGE.name + VOYAGE.run).share, 1);
  assert.equal(voyageAt(VOYAGE_MS).share, 1);
  const step = (at) => voyageAt(at + 100).share - voyageAt(at).share;
  assert.ok(step(VOYAGE.name) < step(2150) / 5 && step(VOYAGE.name + VOYAGE.run - 100) < step(2150) / 5);
  assert.deepEqual([0, 100, 200, VOYAGE_MS - VOYAGE.fade, VOYAGE_MS - 200, VOYAGE_MS].map((at) => voyageAt(at).opacity), [0, 0.5, 1, 1, 0.5, 0]);
});

test('the ship says in words that it is a drawing, the whole time, and no assistive technology is told of a position', () => {
  assert.equal(DRAWING_WORDS, 'Drawing, not a live position');
  const ship = read('map/voyageShip.ts');
  assert.match(ship, /<div class="voyage-tag"><b><\/b><small>\$\{DRAWING_WORDS\}<\/small><\/div>/);
  assert.match(ship, /box\.setAttribute\('aria-hidden', 'true'\);/);
  // only the first line is written again
  assert.equal([...ship.matchAll(/\.textContent = /g)].length, 1);
  assert.match(ship, /line\.textContent = words;/);
  const css = read('styles/lane-engine.css');
  assert.match(css, /\.voyage \{[^}]*pointer-events: none;[^}]*\}/);
});

// ---------------------------------------------------------------- on the line

const flat = (points) => screenPath(points, ([x, y]) => ({ x, y }));

test('the ship keeps to the line, turned along it, and turns through a corner without a jump', () => {
  const path_ = flat([[0, 0], [100, 0], [100, 100]]);
  assert.deepEqual(shipAt(path_, 0, 8), { x: 0, y: 0, turn: 0 });
  assert.deepEqual(shipAt(path_, 0.25, 8), { x: 50, y: 0, turn: 0 });
  assert.deepEqual(shipAt(path_, 0.75, 8), { x: 100, y: 50, turn: 90 });
  assert.deepEqual(shipAt(path_, 1, 8), { x: 100, y: 100, turn: 90 });
  assert.equal(Math.round(shipAt(path_, 0.5, 8).turn), 45);
  let last = 0;
  for (let i = 0; i <= 400; i++) {
    const { turn } = shipAt(path_, i / 400, 8);
    assert.ok(turn >= last && turn - last < 12, `${turn} after ${last}`);
    last = turn;
  }
});

test('no lane jumps across the map: one that crosses the Pacific goes on beyond the edge of the world', () => {
  let beyond = 0;
  for (const lane of lanes) {
    lane.g.slice(1).forEach(([lng], i) => assert.ok(Math.abs(lng - lane.g[i][0]) < 180, lane.id));
    if (lane.g.some(([lng]) => Math.abs(lng) > 180)) beyond++;
  }
  assert.ok(beyond > 100, `${beyond} lanes cross the edge`);
});

test('the label stands beside the ship, on the side where there is room, and whole in the free part of the map', () => {
  const area = { left: 300, top: 90, right: 1000, bottom: 800 };
  const tag = { w: 200, h: 44 };
  assert.deepEqual(tagAt({ x: 400, y: 400 }, tag, area), { x: 400 + TAG_GAP.ship, y: 378 });
  const flip = area.left + (area.right - area.left) * TAG_FLIP;
  assert.equal(tagAt({ x: flip, y: 400 }, tag, area).x, flip + TAG_GAP.ship);
  assert.equal(tagAt({ x: flip + 1, y: 400 }, tag, area).x, flip + 1 - TAG_GAP.ship - tag.w);
  for (let x = 290; x <= 1010; x += 10) {
    for (let y = 80; y <= 810; y += 10) {
      const at = tagAt({ x, y }, tag, area);
      assert.ok(at.x >= area.left && at.y >= area.top && at.x + tag.w <= area.right && at.y + tag.h <= area.bottom, `${x}, ${y}`);
    }
  }
  // the zoom buttons stand at the right edge: the label keeps to their left while it is at their height, and nowhere else
  const buttons = { left: 940, top: 60, right: 1010, bottom: 200 };
  for (let x = 290; x <= 1010; x += 10) {
    for (let y = 80; y <= 810; y += 10) {
      const at = tagAt({ x, y }, tag, area, buttons);
      const free = tagAt({ x, y }, tag, area);
      assert.ok(at.x + tag.w <= buttons.left - TAG_GAP.edge || at.y >= buttons.bottom, `${x}, ${y}`);
      assert.deepEqual(at, at.y < buttons.bottom ? { x: Math.min(free.x, buttons.left - TAG_GAP.edge - tag.w), y: free.y } : free);
    }
  }
  // the free part of a phone's map beside an open page: the longest text of the end keeps clear of the edges
  const phone = { left: 16, top: 64, right: 396, bottom: 350 };
  for (let x = 16; x <= 396; x += 4) {
    const at = tagAt({ x, y: 100 }, { w: 249, h: 44 }, phone);
    assert.ok(at.x >= phone.left && at.x + 249 <= phone.right, `${x}`);
  }
});

test('a lane that does not lie whole in the free part of the map has no ship', () => {
  const area = { left: 0, top: 0, right: 100, bottom: 100 };
  assert.equal(pathFits(flat([[0, 0], [100, 100]]), area, 0), true);
  assert.equal(pathFits(flat([[0, 0], [100, 112]]), area, 12), true);
  for (const out of [[50, 113], [50, -13], [113, 50], [-13, 50]]) assert.equal(pathFits(flat([[0, 0], out, [100, 100]]), area, 12), false, `${out}`);
});

test('a box that is drawn over the free part of the map leaves the part above it or the part below it', () => {
  const area = { left: 300, top: 90, right: 1000, bottom: 840 };
  assert.deepEqual(clearOf(area, { left: 100, top: 806, right: 1048, bottom: 890 }), { ...area, bottom: 806 }, 'the Legend of a wide screen');
  assert.deepEqual(clearOf(area, { left: 8, top: 62, right: 400, bottom: 95 }), { ...area, top: 95 }, 'the Legend button of a phone');
  // boxes beside it, above it and below it, and one that is not displayed
  for (const box of [{ left: 0, top: 0, right: 300, bottom: 890 }, { left: 1000, top: 60, right: 1430, bottom: 890 }, { left: 0, top: 10, right: 1430, bottom: 90 }, { left: 0, top: 840, right: 1430, bottom: 890 }, { left: 0, top: 0, right: 0, bottom: 0 }]) {
    assert.deepEqual(clearOf(area, box), area);
  }
});

// ---------------------------------------------------------------- on a map

/**
 * A map of stand-ins of 1,000 by 800 px on which one degree is 2.5 px, with the panels that `pad` stands for, the zoom buttons at `buttons` and the
 * boxes of `over` (by their selector) drawn over it, and what was drawn on it.
 */
async function atSea() {
  const page = fakePage();
  const heard = [];
  const drawn = [];
  const controls = { getBoundingClientRect: () => site.buttons };
  const piece = (rest = {}) => ({ style: { setProperty() {} }, textContent: '', offsetWidth: 160, offsetHeight: 44, ...rest });
  page.document.createElement = () => {
    const line = piece();
    const box = piece({ svg: piece(), line, tag: piece({ querySelector: () => line }), attributes: {}, setAttribute: (k, v) => (box.attributes[k] = v), remove: () => drawn.splice(drawn.indexOf(box), 1) });
    box.querySelector = (sel) => (sel === 'svg' ? box.svg : box.tag);
    return box;
  };
  const map = {
    moving: false,
    centre: 0,
    on: (type, fn) => heard.push({ type, fn }),
    off: (type, fn) => heard.splice(heard.findIndex((h) => h.type === type && h.fn === fn), 1),
    fire: (type) => heard.filter((h) => h.type === type).forEach((h) => h.fn()),
    isMoving: () => map.moving,
    getContainer: () => ({ clientWidth: 1000, clientHeight: 800, insertBefore: (box, next) => drawn.push(Object.assign(box, { next })), querySelector: (sel) => (/^\.maplibregl-c(ontrol-container|trl-top-right)$/.test(sel) ? controls : null) }),
    project: ([lng, lat]) => ({ x: 500 + (lng - map.centre) * 2.5, y: 400 - lat * 2.5 }),
    unproject: ([x, y]) => ({ lng: (x - 500) / 2.5 + map.centre, lat: (400 - y) / 2.5 }),
  };
  const site = { map, pad: { left: 50, top: 50, right: 50, bottom: 50 }, buttons: { left: 940, top: 60, right: 980, bottom: 180 }, over: {} };
  page.document.querySelectorAll = (list) => list.split(', ').flatMap((sel) => (site.over[sel] ?? []).map((box) => ({ getBoundingClientRect: () => box })));
  const { sailLane, endVoyage } = await inPage('map/voyageShip.ts', page, {
    stubs: { './controller': 'export const getMap = () => site.map; export const viewPadding = () => site.pad;' },
    extra: { site },
  });
  const text = { name: 'Coal, A to B', days: 10, end: '1,000 nm, 10 days at 11 knots' };
  const lane = [[-40, 0], [0, 10], [60, 0]];
  return { page, map, site, controls, heard, drawn, sailLane, endVoyage, text, lane, rest: () => [page.frames.size, page.timers.size, page.listeners(), heard.length, drawn.length] };
}

/** Where the ship of a drawing lies on the screen, to a hundredth of a pixel. */
const placeOf = (box) => /^translate\((-?[\d.]+)px, (-?[\d.]+)px\)/.exec(box.svg.style.transform).slice(1).map((v) => Math.round(Number(v) * 100) / 100);

test('the ship leaves when the camera has come to rest, runs once and leaves nothing on the page', async () => {
  const s = await atSea();
  s.map.moving = true;
  s.sailLane(s.lane, () => s.text);
  s.page.pass(1000);
  assert.equal(s.drawn.length, 0, 'the camera flies');
  // the page of the lane sends the camera a second time
  s.map.fire('moveend');
  s.page.pass(100);
  s.map.fire('movestart');
  s.page.pass(400);
  assert.equal(s.drawn.length, 0);
  s.map.moving = false;
  s.map.fire('moveend');
  s.page.pass(149);
  assert.equal(s.drawn.length, 0);
  s.page.pass(1);
  assert.equal(s.drawn.length, 1);
  const [box] = s.drawn;
  assert.equal(box.attributes['aria-hidden'], 'true');
  const seen = [];
  while (s.drawn.length && s.page.now() < 60000) {
    s.page.frame();
    seen.push([box.line.textContent, placeOf(box)]);
  }
  assert.equal(seen[0][0], s.text.name);
  assert.deepEqual(seen[0][1], [400, 400], 'at the loading port');
  assert.equal(seen.at(-1)[0], s.text.end);
  assert.deepEqual(seen.at(-1)[1], [650, 400], 'at the discharge port');
  assert.deepEqual(s.rest(), [0, 0, 0, 0, 0]);
  // the map moves again, a panel is resized: no second voyage
  s.map.fire('moveend');
  s.page.pass(5000);
  assert.deepEqual(s.rest(), [0, 0, 0, 0, 0]);
});

test('an act of the visitor ends the voyage, also while the ship still waits for the camera', async () => {
  for (const wait of [true, false]) {
    const s = await atSea();
    s.sailLane(s.lane, () => s.text);
    if (!wait) {
      s.page.pass(150);
      s.page.frame();
      assert.equal(s.drawn.length, 1);
    }
    s.page.window.fire('pointerdown');
    assert.deepEqual(s.rest(), [0, 0, 0, 0, 0], wait ? 'while it waits' : 'while it runs');
    s.map.fire('moveend');
    s.page.pass(1000);
    assert.equal(s.drawn.length, 0);
  }
});

test('another selection or a page that closes ends the voyage of the one before', async () => {
  const s = await atSea();
  s.sailLane(s.lane, () => s.text);
  s.endVoyage();
  assert.deepEqual(s.rest(), [0, 0, 0, 0, 0]);
  s.sailLane(s.lane, () => s.text);
  s.page.pass(150);
  s.page.frame();
  s.sailLane(s.lane, () => s.text);
  assert.equal(s.drawn.length, 0);
  s.page.pass(150);
  assert.equal(s.drawn.length, 1, 'one ship at a time');
  s.endVoyage();
  assert.deepEqual(s.rest(), [0, 0, 0, 0, 0]);
});

test('each selection of a lane has one ship, which leaves at once when the lane is left', async () => {
  const ends = (id) => {
    const { g } = lanes.find((l) => l.id === id);
    return `ship ${g[0]} to ${g.at(-1)}`;
  };
  // on the Freight tab the selected lane is the only one on the map; the file of the wheat lanes is slow to come
  const s = await lanesPage({ hash: '#f=freight', late: ['freight/lanes/wheat.json'] });
  const select = (id) => s.store.select(id && { kind: 'lane', id });
  /** What has been asked of the ship since the last time. */
  const asked = async () => {
    await s.settled();
    return s.log.splice(0).filter((a) => a.includes('ship'));
  };
  await asked();
  select('iron-ore:BRA-CHN');
  assert.deepEqual(await asked(), [ends('iron-ore:BRA-CHN')]);
  // another year, and the same lane pressed again
  s.store.year.value = 2019;
  select('iron-ore:BRA-CHN');
  assert.deepEqual(await asked(), []);
  // the page closes: no lane is left on the map, and no ship
  select(null);
  assert.deepEqual(s.log.splice(0), ['no ship', 'lines 0'], 'in the same step');
  assert.deepEqual(await asked(), []);
  select('iron-ore:BRA-CHN');
  assert.deepEqual(await asked(), [ends('iron-ore:BRA-CHN')], 'the same lane, selected again');
  // another lane, whose file has not come: the ship of the one before does not go on
  select('wheat:USA-JPN');
  assert.deepEqual(await asked(), ['no ship']);
  select('iron-ore:BRA-CHN');
  assert.deepEqual(await asked(), [ends('iron-ore:BRA-CHN')]);
  s.arrive('freight/lanes/wheat.json');
  assert.deepEqual(await asked(), [], 'the file of a lane that is no longer the selected one');
  select('wheat:USA-JPN');
  assert.deepEqual(await asked(), ['no ship', ends('wheat:USA-JPN')]);
});

test('the ship passes under the zoom buttons, over the markers, and its label keeps to their left', async () => {
  const s = await atSea();
  // the lane ends behind the buttons
  s.site.buttons = { left: 600, top: 300, right: 950, bottom: 500 };
  s.sailLane(s.lane, () => s.text);
  s.page.pass(150);
  const [box] = s.drawn;
  assert.equal(box.next, s.controls, 'the buttons come after the ship in the page');
  const level = (sheet, selector) => Number(new RegExp(`(?:^|\\n)${selector.replaceAll('.', '\\.')} \\{[^}]*z-index: (\\d+);`).exec(read(`styles/${sheet}`))[1]);
  assert.deepEqual([level('lane-engine.css', '.voyage'), level('app.css', '.maplibregl-marker')], [2, 2], 'the level of the buttons in the styles of the map library');
  while (s.drawn.length && s.page.now() < 60000) {
    s.page.frame();
    const [x] = /^translate\((-?\d+)px/.exec(box.tag.style.transform).slice(1).map(Number);
    assert.ok(x + box.tag.offsetWidth <= 600 - TAG_GAP.edge, `the label ends at ${x + box.tag.offsetWidth}`);
  }
  assert.deepEqual(placeOf(box), [650, 400], 'the ship itself goes to the port');
});

test('the label keeps clear of the Legend, whose edge the lane may pass under', async () => {
  // the lane [-40, 0], [0, 10], [60, 0] lies between 375 and 400 px from the top
  for (const [where, box, free] of [
    ['at the bottom of a wide screen', { left: 100, top: 390, right: 1000, bottom: 800 }, (y, h) => y + h <= 390],
    ['its button at the top of a phone', { left: 8, top: 0, right: 420, bottom: 385 }, (y) => y >= 385],
  ]) {
    const s = await atSea();
    s.site.over['.legend-dock > *'] = [box];
    s.sailLane(s.lane, () => s.text);
    s.page.pass(150);
    assert.equal(s.drawn.length, 1, where);
    const [{ tag }] = s.drawn;
    let frames = 0;
    while (s.drawn.length && s.page.now() < 60000) {
      s.page.frame();
      const y = Number(/^translate\(-?\d+px, (-?\d+)px\)$/.exec(tag.style.transform)[1]);
      assert.ok(free(y, tag.offsetHeight), `${where}: the label at ${y}`);
      frames++;
    }
    assert.ok(frames > 300, `${frames} frames`);
  }
  // a Legend that is open on a phone and leaves no room for the label
  assert.equal(TAG_ROOM, 44 + 2 * TAG_GAP.edge);
  for (const [bottom, ship] of [[750 - TAG_ROOM, 1], [751 - TAG_ROOM, 0]]) {
    const s = await atSea();
    s.site.over['.legend-dock > *'] = [{ left: 8, top: 60, right: 600, bottom }];
    s.sailLane(s.lane, () => s.text);
    s.page.pass(150);
    assert.equal(s.drawn.length, ship, `${750 - bottom} px are free`);
    s.endVoyage();
  }
});

test('no ship runs under the price window or the History bar, and one runs above them', async () => {
  for (const [sel, top, ship] of [['.pd.open', 300, 0], ['.tl.open', 380, 0], ['.tl.open', 640, 1]]) {
    const s = await atSea();
    s.site.over[sel] = [{ left: 0, top, right: 1000, bottom: 790 }];
    s.sailLane(s.lane, () => s.text);
    s.page.pass(150);
    assert.equal(s.drawn.length, ship, `${sel} from ${top} px down`);
    s.endVoyage();
    assert.deepEqual(s.rest(), [0, 0, 0, 0, 0]);
  }
  // the boxes that the ship asks about are in the site's list of what is drawn over the map, which labels.test.mjs compares with the components
  const asked = [...read('map/voyageShip.ts').matchAll(/ without\(.*, '([^']+)'\)/g)].flatMap((m) => m[1].split(', '));
  assert.deepEqual(asked, ['.pd.open', '.tl.open', '.legend-dock > *']);
  for (const sel of asked) assert.ok(sel.endsWith('.open') ? OVERLAYS_WHEN_OPEN.includes(sel.slice(0, -'.open'.length)) : OVERLAYS.includes(sel), sel);
});

test('a window that changes its size ends the voyage: the free part of the map is no longer the one the ship left in', async () => {
  const s = await atSea();
  s.sailLane(s.lane, () => s.text);
  s.page.pass(150);
  for (let i = 0; i < 60; i++) s.page.frame();
  assert.equal(s.drawn.length, 1);
  s.map.fire('resize');
  assert.deepEqual(s.rest(), [0, 0, 0, 0, 0]);
});

test('no ship: a lane without a text, one that a panel covers in part, a device that asks for less motion, a hidden tab', async () => {
  const cases = {
    'no text': (s) => s.sailLane(s.lane, () => null),
    'a panel over the discharge port': (s) => {
      s.site.pad = { ...s.site.pad, right: 400 };
      s.sailLane(s.lane, () => s.text);
    },
    'less motion': (s) => {
      s.page.query.matches = true;
      s.sailLane(s.lane, () => s.text);
    },
    'a hidden tab': (s) => {
      s.page.document.hidden = true;
      s.sailLane(s.lane, () => s.text);
    },
    'one point': (s) => s.sailLane([[0, 0]], () => s.text),
  };
  for (const [why, go] of Object.entries(cases)) {
    const s = await atSea();
    go(s);
    s.page.pass(5000);
    assert.deepEqual(s.rest(), [0, 0, 0, 0, 0], why);
  }
});

test('on a view of the Pacific the ship runs the copy of the lane that lies in the free part of the map', async () => {
  const s = await atSea();
  // a lane from Australia to Chile, written beyond 180 degrees, seen on a view centred on 190 degrees west
  s.map.centre = -170;
  s.sailLane([[140, 0], [190, 10], [250, 0]], () => s.text);
  s.page.pass(150);
  const [box] = s.drawn;
  s.page.frame();
  assert.deepEqual(placeOf(box), [375, 400]);
  let last = 375;
  while (s.drawn.length && s.page.now() < 60000) {
    s.page.frame();
    const [x] = placeOf(box);
    assert.ok(x >= last && x - last < 10, `${x} after ${last}`);
    last = x;
  }
  assert.equal(last, 650);
});
