/**
 * What the pointer reaches on the map: `node --test web/scripts/map-pointer.test.mjs`.
 * Every line set has a hit layer with its own mousemove and click handlers, and MapLibre calls the handlers of every layer under the pointer in
 * the order they were registered (the order the files arrived in). One rule makes the hover and the click the same whatever arrived first: an icon
 * or a marker under the pointer owns both, and of the lines only the one drawn on top answers. The controller is read as text from the source.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const controller = fs.readFileSync(path.join(here, '../src/map/controller.ts'), 'utf8');

/** The body of the function or handler that starts with `head`, up to the closing line that has the same indent as the line of `head`. */
function bodyOf(src, head) {
  const at = src.indexOf(head);
  assert.ok(at >= 0, `${head} is in controller.ts`);
  const lineStart = src.lastIndexOf('\n', at) + 1;
  const indent = src.slice(lineStart, at).match(/^\s*/)[0];
  const end = src.indexOf(`\n${indent}}`, at);
  assert.ok(end > at, `${head} has a closing line`);
  return src.slice(at, end);
}

const mousemove = bodyOf(controller, "m.on('mousemove', hit,");
const click = bodyOf(controller, "m.on('click', hit,");
const ensure = bodyOf(controller, 'function ensureLineSet(');
const topLine = bodyOf(controller, 'function topLineHit(');

test("the click handler of a line's hit layer yields to an icon or marker and to a line drawn above it", () => {
  assert.match(click, /markerOrIconUnder\(m, e\)/);
  assert.match(click, /topLineHit\(m, e\) !== hit/);
  const guard = click.indexOf('topLineHit(m, e) !== hit');
  const select = click.indexOf('select(');
  assert.ok(guard > 0 && select > guard, 'the guard comes before the first select');
});

test("the mousemove handler of a line's hit layer yields to the line drawn above it, and to an icon or marker", () => {
  assert.match(mousemove, /markerOrIconUnder\(m, e\) \|\| topLineHit\(m, e\) !== hit/);
  assert.ok(mousemove.indexOf('topLineHit(') < mousemove.indexOf('hovered.value ='), 'the guard comes before the tooltip is written');
});

test('the topmost line is read from the rendered features of the hit layers of every line set', () => {
  assert.match(topLine, /queryRenderedFeatures\(e\.point, \{ layers: ids \}\)\[0\]\?\.layer\.id/);
  assert.match(topLine, /lineHitLayers\.filter\(\(l\) => m\.getLayer\(l\) && !\(l === 'ls-routes-hit' && aboveAway\(\)\)\)/);
  assert.match(ensure, /lineHitLayers\.push\(hit\)/);
});

test('a line set puts the sea lanes and routes back in their order when its layers are added', () => {
  assert.match(controller, /import \{[^}]*\braiseSeaLines\b[^}]*\} from '\.\/labelRules'/);
  assert.match(ensure, /raiseSeaLines\(m\)/);
  assert.ok(ensure.indexOf('raiseSeaLines(m)') > ensure.indexOf('id: hit,'), 'after the hit layer is added, the last of the set');
});

test('the handler of the countries still yields to every interactive layer, hit layers included', () => {
  assert.match(controller, /registerInteractiveLayer\(hit\)/);
  assert.match(controller, /if \(hits\.length\) return; \/\/ handled by the layer's own click handler/);
});
