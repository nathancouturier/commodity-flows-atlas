/**
 * The HTML markers of the map (src/map/markerRules.ts): the area of a passage that answers a pointer or a finger, the marker that a pointer
 * means where two areas overlap, which percentage labels are shown so that none overlaps another, and which passages pulse: the ones under
 * alert, twice, once.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { SIGHT_WAIT_MS } from '../src/lib/playRules.ts';
import { LANES_MS } from '../src/map/laneDrawRules.ts';
import { LABEL_GAP, PASSAGE_BOX, PULSE, PULSE_WAIT_MS, labelsThatFit, nearestIndex, passagesUnderAlert, pulseMs, tapReach } from '../src/map/markerRules.ts';
import { passagesPage } from './fake-page.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');
/** The body of the first rule of a style sheet whose selector is exactly this one. */
const rule = (css, selector) => {
  const at = css.search(new RegExp(`(^|\\n)\\s*${selector.replace(/[.*+?^${}()|[\]\\:]/g, '\\$&')} \\{`));
  assert.ok(at >= 0, `${selector} not found`);
  return css.slice(css.indexOf('{', at) + 1, css.indexOf('}', at));
};
const px = (body, name) => Number(new RegExp(`(?:^|[\\s;])${name}: (-?[\\d.]+)px;`).exec(body)?.[1]);

test('a passage answers on 24 px, and its ring keeps the size it had', () => {
  assert.equal(PASSAGE_BOX, 24);
  const app = src('styles/app.css');
  const box = rule(app, '.cp');
  assert.equal(px(box, 'width'), PASSAGE_BOX);
  assert.equal(px(box, 'height'), PASSAGE_BOX);
  assert.equal(PASSAGE_BOX - 2 * px(rule(app, '.cp-ring'), 'inset'), 10);
  assert.equal(PASSAGE_BOX - 2 * px(rule(app, '.cp.cp-minor .cp-ring'), 'inset'), 6);
});

test('on a touch screen the area never gets smaller than the box, and grows to 32 px where there is room', () => {
  assert.equal(tapReach(Infinity), 4);
  assert.equal(tapReach(40), 4);
  assert.equal(tapReach(28), 2);
  assert.equal(tapReach(24), 0);
  assert.equal(tapReach(10), 0, 'Malacca and Singapore at the world view');
  assert.match(src('styles/drawers.css'), /inset: calc\(var\(--cp-tap, 4px\) \* -1\);/);
  assert.match(src('map/modules/chokepoints.ts'), /setProperty\('--cp-tap', `\$\{tapReach\(nn\)\}px`\)/);
});

test('where two areas overlap the pointer means the nearer centre', () => {
  const malacca = { x: 100, y: 100 };
  const singapore = { x: 108, y: 106 };
  assert.equal(nearestIndex([malacca, singapore], 95, 98), 0);
  assert.equal(nearestIndex([malacca, singapore], 112, 108), 1);
  assert.equal(nearestIndex([malacca, singapore], 104, 103), 0, 'as near to both: the first');
  assert.equal(nearestIndex([], 0, 0), -1);
  const module = src('map/modules/chokepoints.ts');
  assert.match(module, /const to = ev instanceof MouseEvent && ev\.detail > 0 \? meant\(entry, ev\) : entry;/, 'a click of the keyboard stays with its own marker');
  assert.match(module, /setHot\(meant\(entry, ev\)\);/);
});

test('percentage labels: the larger share is kept, one that would touch it is left out, one that is clear stays', () => {
  const at = (x, y) => ({ x, y, w: 40, h: 20 });
  assert.deepEqual(labelsThatFit([at(100, 100), at(120, 105), at(200, 100)]), [true, false, true]);
  // the gap: 40 px apart the boxes touch, with the gap they are apart
  assert.deepEqual(labelsThatFit([at(100, 100), at(140, 100)]), [true, false]);
  assert.deepEqual(labelsThatFit([at(100, 100), at(140 + LABEL_GAP, 100)]), [true, true]);
  assert.deepEqual(labelsThatFit([at(100, 100), at(100, 120 + LABEL_GAP)]), [true, true]);
  // a label left out covers nothing: the next one is tested against the kept ones only
  assert.deepEqual(labelsThatFit([at(100, 100), at(130, 100), at(160, 100)]), [true, false, true]);
  assert.deepEqual(labelsThatFit([]), []);
});

test('percentage labels: whatever the places, no two shown overlap and every one left out touches a larger share', () => {
  // a fixed sequence, so that a failure can be run again
  let seed = 7;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const overlap = (a, b) => Math.abs(a.x - b.x) < (a.w + b.w) / 2 + LABEL_GAP && Math.abs(a.y - b.y) < (a.h + b.h) / 2 + LABEL_GAP;
  for (let run = 0; run < 200; run++) {
    const boxes = Array.from({ length: 16 }, () => ({ x: rand() * 400, y: rand() * 300, w: 36 + rand() * 12, h: 20 }));
    const shown = labelsThatFit(boxes);
    assert.equal(shown[0], true, 'the largest share is always shown');
    boxes.forEach((b, i) => {
      const larger = boxes.filter((x, j) => j < i && shown[j]);
      assert.equal(shown[i], !larger.some((x) => overlap(x, b)));
    });
  }
});

test('the map hides the labels that do not fit, largest share first, when they are made, while it zooms and when it stops', () => {
  const text = src('map/modules/choropleth.ts');
  assert.match(text, /\.sort\(\(a, b\) => b\.share - a\.share\)\n\s*\.slice\(0, LABEL_MAX\)/);
  assert.equal((text.match(/fitLabels\(m\);/g) ?? []).length, 3);
  assert.match(text, /classList\.toggle\('share-hidden', !on\)/);
  assert.match(rule(src('styles/app.css'), '.share-hidden'), /visibility: hidden;/);
});

// ---------------------------------------------------------------- the passages under alert

const data = (rel) => JSON.parse(fs.readFileSync(path.join(here, '../../data', rel), 'utf8'));

test('the passages under alert are the ones that the alerts of the site name, and no list of them is written in the code', () => {
  assert.deepEqual([...passagesUnderAlert([{ chokepoints: ['a', 'b'] }, { chokepoints: [] }, { chokepoints: ['b', 'c'] }])], ['a', 'b', 'c']);
  assert.equal(passagesUnderAlert([]).size, 0);
  const under = passagesUnderAlert(data('freight/alerts.json'));
  const catalogue = data('freight/chokepoints.json').map((c) => c.id);
  // the weekly update rewrites the file (a banner goes when traffic recovers): it may name none
  assert.ok(under.size < catalogue.length, `${under.size} of ${catalogue.length}`);
  for (const id of under) assert.ok(catalogue.includes(id), id);
  // the file is the one that the banner of a passage's page reads, by the same field
  const module = src('map/modules/chokepoints.ts');
  assert.match(module, /load<Alert\[\]>\('freight\/alerts\.json'\)/);
  assert.match(src('components/ui.tsx'), /load<Alert\[\]>\('freight\/alerts\.json'\)/);
  for (const id of catalogue) assert.doesNotMatch(module, new RegExp(`['"\`]${id}['"\`]`), id);
});

test('a passage under alert pulses twice, 1.5 seconds each, 90 ms after the one before it, and the styles say the same', () => {
  assert.deepEqual(PULSE, { ms: 1500, rings: 2, step: 90 });
  assert.deepEqual([0, 1, 4].map(pulseMs), [3000, 3000, 3270]);
  const app = src('styles/app.css');
  assert.match(rule(app, '.cp-alert .cp-ring::after'), new RegExp(`animation: cp-alert ${PULSE.ms}ms ease-out var\\(--cp-wait, 0ms\\) ${PULSE.rings};`));
  assert.match(rule(app, '.cp-alert .cp-ring::after'), /pointer-events: none;/);
  assert.match(app, /@keyframes cp-alert \{\s*0% \{\s*transform: scale\(0\.7\);\s*opacity: 0\.95;\s*\}\s*100% \{\s*transform: scale\(4\.5\);\s*opacity: 0;\s*\}\s*\}/);
  assert.match(src('map/modules/chokepoints.ts'), /setProperty\('--cp-wait', `\$\{i \* PULSE\.step\}ms`\)/);
  // the ring is drawn from the middle of the marker, at both of its sizes
  const sizes = [...app.matchAll(/\.cp-alert \.cp-ring::after \{([^}]*)\}/g)].map((m) => m[1]).filter((b) => /width/.test(b));
  assert.equal(sizes.length, 2);
  for (const b of sizes) {
    assert.equal(px(b, 'width'), px(b, 'height'));
    assert.match(b, new RegExp(`margin: -${px(b, 'width') / 2}px 0 0 -${px(b, 'width') / 2}px;`));
  }
});

test('no marker moves by itself: no ring without an alert, none that goes on for ever, none where less motion is asked for', () => {
  const css = fs.readdirSync(path.join(here, '../src/styles')).filter((f) => f.endsWith('.css')).map((f) => src(`styles/${f}`)).join('\n').replace(/\/\*[\s\S]*?\*\//g, '');
  const moving = [...css.matchAll(/([^{}]*\.cp[\w-]*[^{}]*)\{([^{}]*animation:[^{}]*)\}/g)].map((m) => [m[1].trim(), /animation: ([^;]*);/.exec(m[2])[1]]);
  assert.deepEqual(moving.map(([sel]) => sel), ['.cp-alert .cp-ring::after', '.cp-alert .cp-ring::after']);
  assert.ok(moving.every(([, a]) => !/infinite/.test(a)));
  assert.match(css, /@media \(prefers-reduced-motion: reduce\) \{\s*\.cp-alert \.cp-ring::after \{\s*animation: none;\s*\}\s*\}/);
  // the class is given in one place, once in the life of the page, and taken away when the movement ends
  const module = src('map/modules/chokepoints.ts');
  assert.equal([...module.matchAll(/'cp-alert'/g)].length, 1);
  assert.match(module, /if \(pulsed \|\| !onOpeningMap\(\) \|\| !visible\(\)\.length\) return;\s+pulsed = true;\s+if \(!canPlay\(\)\) return;/);
  assert.match(module, /playOnce\(\{\s+ms: pulseMs\(under\.length\),[^{}]+draw: \(\) => ring\(true\),\s+end: \(\) => ring\(false\),\s+\}\);/);
});

/** Alerts of the test's own: three passages of the catalogue, not in the order of their places. */
const ALERTS = [{ chokepoints: ['hormuz'] }, { chokepoints: ['suez', 'bab-el-mandeb'] }];
const PULSING = { suez: '0ms', 'bab-el-mandeb': '90ms', hormuz: '180ms' };

test('on the page: the passages that the alerts name pulse one after the other from west to east, once, and no other one does', async () => {
  const s = await passagesPage({ alerts: ALERTS });
  const heard = s.page.listeners();
  await s.catalogues();
  assert.equal(s.markers.length, data('freight/chokepoints.json').length);
  s.page.frame();
  assert.deepEqual(s.pulsing(), PULSING);
  // up to the last ring of the last one, and then nothing is left of it
  const start = s.page.now();
  for (let i = 0; i < 400 && Object.keys(s.pulsing()).length; i++) s.page.frame();
  const ms = s.page.now() - start - pulseMs(3);
  assert.ok(ms >= 0 && ms < 50, `${ms} ms more than three passages take`);
  assert.deepEqual([s.page.frames.size, s.page.timers.size, s.page.listeners()], [0, 0, heard]);
  // a page that opens and closes, a commodity, the layer switched off and on: not again
  for (const act of [
    () => s.store.select({ kind: 'country', id: 'AUS' }),
    () => s.store.select(null),
    () => (s.store.commodity.value = 'iron-ore'),
    () => s.store.toggleLayer('chokepoints', false),
    () => s.store.toggleLayer('chokepoints', true),
  ]) {
    act();
    await s.settled();
    s.page.frame();
    assert.deepEqual(s.pulsing(), {});
  }
});

test('on the page: the passages stand before the land does, and no ring opens over an empty sea', async () => {
  const s = await passagesPage({ alerts: ALERTS, land: false });
  await s.catalogues();
  for (let i = 0; i < 60; i++) s.page.frame();
  assert.deepEqual(s.pulsing(), {});
  s.map.land = true;
  s.page.frame();
  assert.deepEqual(s.pulsing(), PULSING);
});

test('on the page: the passages wait while lanes are drawn, also when these began later, and give up after six seconds', async () => {
  // the lanes wait two seconds at most to be seen and are drawn in two, and they may be asked for after the passages
  assert.equal(PULSE_WAIT_MS, 6000);
  assert.ok(PULSE_WAIT_MS >= SIGHT_WAIT_MS + LANES_MS + 1000);
  const s = await passagesPage({ alerts: ALERTS, land: false });
  await s.catalogues();
  s.page.frame();
  s.map.drawing = true;
  s.map.land = true;
  for (let i = 0; i < 230; i++) s.page.frame();
  assert.deepEqual(s.pulsing(), {}, 'one movement after the other');
  // on a slow device the drawing ends early, and the lines of the routes may still be on their way
  s.map.drawing = false;
  s.map.routes = false;
  s.page.frame();
  assert.deepEqual(s.pulsing(), {}, 'the routes too');
  s.map.routes = true;
  s.page.frame();
  assert.deepEqual(s.pulsing(), PULSING);

  const never = await passagesPage({ alerts: ALERTS });
  never.map.drawing = true;
  const heard = never.page.listeners();
  await never.catalogues();
  for (let i = 0; i < 400; i++) never.page.frame();
  never.map.drawing = false;
  never.page.frame();
  assert.deepEqual(never.pulsing(), {});
  assert.deepEqual([never.page.frames.size, never.page.timers.size, never.page.listeners()], [0, 0, heard]);
});

test('on the page: a visit that starts on another page has the pulse when that page closes; a hidden tab, less motion or no alert has none', async () => {
  const s = await passagesPage({ alerts: ALERTS, hash: '#sel=country:AUS' });
  await s.catalogues();
  s.page.frame();
  assert.deepEqual(s.pulsing(), {});
  s.store.select(null);
  await s.settled();
  s.page.frame();
  assert.deepEqual(s.pulsing(), PULSING);
  for (const [why, options] of [['hidden', { hidden: true }], ['less motion', { reduced: true }], ['no alert', { alerts: [] }]]) {
    const none = await passagesPage({ alerts: ALERTS, ...options });
    const heard = none.page.listeners();
    await none.catalogues();
    none.page.frame();
    assert.deepEqual(none.pulsing(), {}, why);
    // nor later, when the tab is shown or the setting is changed
    none.page.document.hidden = false;
    none.page.query.matches = false;
    none.page.document.fire('visibilitychange');
    none.store.select({ kind: 'country', id: 'AUS' });
    none.store.select(null);
    await none.settled();
    none.page.frame();
    assert.deepEqual(none.pulsing(), {}, why);
    assert.deepEqual([none.page.frames.size, none.page.timers.size, none.page.listeners()], [0, 0, heard], why);
  }
});
