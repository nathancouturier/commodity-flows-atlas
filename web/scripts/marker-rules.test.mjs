/**
 * The HTML markers of the map (src/map/markerRules.ts): the area of a passage that answers a pointer or a finger, the marker that a pointer
 * means where two areas overlap, and which percentage labels are shown so that none overlaps another.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { LABEL_GAP, PASSAGE_BOX, labelsThatFit, nearestIndex, tapReach } from '../src/map/markerRules.ts';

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
