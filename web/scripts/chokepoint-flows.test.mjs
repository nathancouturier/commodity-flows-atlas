/**
 * The published flows of a chokepoint page (ChokepointView.tsx, `FlowRow`) carry their source and their year as data-src and data-y, which
 * "Copy citation" reads, so that a citation names the EIA's table with its release date and its quarters and not only the page's own source line.
 * `node web/scripts/chokepoint-flows.test.mjs`
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { yearsOf } from '../src/lib/years.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const view = read('../src/components/views/ChokepointView.tsx');
const registry = JSON.parse(read('../../data/sources.json'));
const chokepoints = JSON.parse(read('../../data/freight/chokepoints.json'));

// the row of a published flow carries what the citation reads, and the year it prints adds the release date of a source that gives one
const row = view.match(/<div class="flow-row"[^\n]*>/);
assert.ok(row, 'FlowRow is in ChokepointView.tsx');
assert.ok(/data-src=\{f\.s\}/.test(row[0]), 'the row carries its source id');
assert.ok(/data-y=\{\[sources\.value\[f\.s\]\?\.released, f\.y\]\.filter\(Boolean\)\.join\(' '\)\}/.test(row[0]), 'the row carries its quarter and the release date of its source');

// what the citation reads from a row of the EIA's table: the supplement's release date, then the quarter
const eia = registry.find((s) => s.id === 'eia-steo-security');
assert.ok(eia && /^\d{4}-\d{2}-\d{2}$/.test(eia.released));
const rows = chokepoints.flatMap((c) => (c.shares ?? []).map((s) => ({ id: c.id, ...s }))).filter((s) => s.f.s === 'eia-steo-security');
assert.ok(rows.length > 0, 'a chokepoint row cites the EIA table');
for (const r of rows) {
  assert.deepEqual(yearsOf([eia.released, r.f.y].join(' ')), [eia.released, r.f.y], `${r.id} ${r.f.y}`);
  assert.match(String(r.f.y), /^[1-4]Q\d{2}$/);
}
// a source with no release date adds nothing to the year
const other = chokepoints.flatMap((c) => c.shares ?? []).find((s) => s.f.s === 'eia-chokepoints');
assert.ok(other && !registry.find((s) => s.id === 'eia-chokepoints').released);
assert.deepEqual(yearsOf([undefined, other.f.y].filter(Boolean).join(' ')), [String(other.f.y)]);
console.log('chokepoint flows: all checks passed');
