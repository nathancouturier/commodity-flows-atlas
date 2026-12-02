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

// The page orders the periods of a passage by their end and tags the first "latest" (ChokepointView.tsx). The function that orders them is read from the
// view's own code here, so that a passage that shows a row of the EIA's table cannot stop before the last quarter the table holds: it would be tagged
// "latest" on a quarter the table has passed.
assert.ok(/\.sort\(\(a, b\) => b\.end - a\.end\)/.test(view), 'the periods are sorted latest first');
assert.ok(/\{p\.y\}\{pi === 0 \? ' · latest' : ''\}/.test(view), 'the first period is the one tagged latest');
const periodSource = view.match(/function periodEnd\(y: number \| string\): number \{[\s\S]*?\n\}\n/);
assert.ok(periodSource, 'periodEnd is in ChokepointView.tsx');
const periodEnd = new Function(`return ${periodSource[0].replace('function periodEnd(y: number | string): number', 'function (y)')}`)();
assert.equal(periodEnd('3Q26') > periodEnd('2Q26') && periodEnd('2Q26') > periodEnd('4Q25') && periodEnd('4Q25') > periodEnd('1H25') && periodEnd('1H25') > periodEnd(2024), true);
const cache = JSON.parse(read('../../pipeline/cache/eia_steo_security.json'));
const lastQuarter = cache.tables['2'].quarters.at(-1);
/** the period a page would tag "latest": the one that ends last among the figures of the passage */
const latestOf = (shares) => shares.map((s) => String(s.f.y)).reduce((best, y) => (periodEnd(y) > periodEnd(best) ? y : best));
const withTable = chokepoints.filter((c) => (c.shares ?? []).some((s) => s.f.s === 'eia-steo-security'));
assert.deepEqual(withTable.map((c) => c.id).sort(), ['bab-el-mandeb', 'cape-good-hope', 'hormuz', 'suez']);
for (const c of withTable) {
  assert.equal(latestOf(c.shares), lastQuarter, `${c.id}: the page tags ${latestOf(c.shares)} latest while the EIA's table holds ${lastQuarter}`);
  // the same rule on a passage whose last quarter is left out is broken: the test would fail
  const without = c.shares.filter((s) => s.f.y !== lastQuarter);
  assert.notEqual(latestOf(without), lastQuarter, `${c.id}: leaving ${lastQuarter} out is detected`);
}

// the pages a summary rests on are printed right under it
assert.ok(/<p class="prose"[^>]*>\{cp\.summary\}<\/p>\s*<PagesLine pages=\{cp\.summarySrc\} \/>/.test(view), 'the pages of the summary are printed under it');
const withPages = chokepoints.filter((c) => c.summarySrc);
assert.ok(withPages.length >= 10, `${withPages.length} passages print the pages of their summary`);
for (const c of withPages) assert.ok(c.summarySrc.every((p) => p.label && p.url.startsWith('https://')), c.id);
console.log('chokepoint flows: all checks passed');
