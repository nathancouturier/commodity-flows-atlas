/**
 * A row of a ranked table whose figure is a sum that leaves something out (`floor` in the data) is printed with "≥" before the figure, and a screen
 * reader hears "at least". The words come from src/lib/floorMark.ts, which the bars of components/ui.tsx call; the rows are the real capacity tables
 * of the LNG page.
 *
 *     node --test web/scripts/ranked-floor.test.mjs
 *
 * Mutations caught: the sign or the words changed, a mark on a row with a note and no `floor`, no flagged row in the served file, a flagged row whose
 * note does not start with "at least:", the bars no longer calling `floorMark` before the figure.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { floorMark } from '../src/lib/floorMark.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const lng = JSON.parse(fs.readFileSync(path.join(here, '../../data/commodities/lng.json'), 'utf8'));
const rows = lng.extra.filter((e) => /^lng-.*-capacity$/.test(e.key)).flatMap((e) => e.table.rows);

test('a floor row is marked for the eye and for a screen reader, another row is not', () => {
  assert.deepEqual(floorMark({ floor: true }), { sign: '≥', words: 'at least' });
  assert.equal(floorMark({}), null);
  assert.equal(floorMark({ floor: false }), null);
  assert.equal(floorMark({ n: 'at least: 1 operating unit has no capacity figure in the workbook' }), null);
});

test('every flagged row of the LNG capacity tables has a note that starts with "at least:", and some row is flagged', () => {
  const flagged = rows.filter((r) => r.floor !== undefined);
  assert.ok(flagged.length > 0);
  for (const r of flagged) {
    assert.equal(r.floor, true, r.c);
    assert.match(r.n, /^at least:/, r.c);
    assert.ok(floorMark(r), r.c);
  }
});

test('a row with a note and no flag gets no mark', () => {
  const other = rows.filter((r) => r.n && !r.floor);
  assert.ok(other.length > 0);
  for (const r of other) assert.equal(floorMark(r), null, r.c);
});

test('the bars print the mark in the value cell, before the figure', () => {
  const ui = fs.readFileSync(path.join(here, '../src/components/ui.tsx'), 'utf8');
  assert.match(ui, /const floor = floorMark\(r\);/);
  assert.match(ui, /<span class="bar-value">\s*\{floor && \(\s*<>\s*<span aria-hidden="true">\{floor\.sign\} <\/span>\s*<span class="sr-only">\{floor\.words\} <\/span>\s*<\/>\s*\)\}\s*\{val\(r\.v, r\.est\)\}/);
});
