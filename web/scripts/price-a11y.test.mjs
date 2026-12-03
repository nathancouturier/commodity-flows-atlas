/**
 * What a screen reader gets from the price explorer: the name of its chart (src/lib/chartText.ts, `priceChartName`) and the statement it makes when a
 * series file cannot be loaded (src/components/PriceDrawer.tsx): `node --test web/scripts/price-a11y.test.mjs`.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { priceChartName } from '../src/lib/chartText.ts';
import { breaks } from './text-rules.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const drawer = fs.readFileSync(path.join(here, '../src/components/PriceDrawer.tsx'), 'utf8');
const units = fs.readFileSync(path.join(here, '../src/components/PriceUnits.tsx'), 'utf8');

const base = { real: false, log: false, average: false };

test('the name says the series with the unit and currency as shown, and nothing else when nothing changes the reading', () => {
  assert.equal(priceChartName({ ...base, series: [{ name: 'Copper', unit: 'USD/t', role: 'own' }] }), 'Price chart: Copper, USD/t.');
  assert.equal(
    priceChartName({ ...base, series: [{ name: 'Copper', unit: 'EUR/lb', role: 'own' }, { name: 'Brent crude', unit: 'USD/bbl', role: 'own' }], period: 'Jan 2006 to Oct 2026' }),
    'Price chart: Copper, EUR/lb; Brent crude, USD/bbl. Jan 2006 to Oct 2026.',
  );
});

test('indexed, real, log scale and the average are each said once, and only when they are on', () => {
  const s = [{ name: 'Copper', unit: 'USD/t', role: 'index' }, { name: 'Gold', unit: 'USD/oz', role: 'index' }];
  const n = priceChartName({ ...base, series: s, log: true, average: true });
  assert.match(n, /Copper, USD\/t, indexed; Gold, USD\/oz, indexed\./);
  assert.equal(n.match(/Lines indexed to 100 at the start of the period in view\./g)?.length, 1);
  assert.match(n, /Logarithmic scale\./);
  assert.match(n, /Dashed lines: the 12-month average of each series\./);
  assert.doesNotMatch(n, /Real prices/);
  assert.match(priceChartName({ ...base, real: true, series: [{ name: 'Copper', unit: 'USD/t', role: 'own' }] }), /Real prices, annual, in constant 2010 US dollars\./);
  const plain = priceChartName({ ...base, series: [{ name: 'Copper', unit: 'USD/t', role: 'own' }] });
  for (const w of ['indexed', 'Logarithmic', 'Real prices', 'Dashed']) assert.ok(!plain.includes(w), `${w} is not said when it is off`);
});

test('a series that no axis can hold is named as not drawn, and a name has no sentence that tells the visitor what to do', () => {
  const n = priceChartName({ ...base, series: [{ name: 'Copper', unit: 'USD/t', role: 'index' }, { name: 'Spread', unit: 'USD/t', role: 'off' }] });
  assert.match(n, /Spread, not drawn/);
  assert.deepEqual(breaks(n, { digits: true }), [], n);
});

test('the chart is given the name by the drawer, from the series as shown and the flags in force', () => {
  assert.match(drawer, /ariaLabel=\{priceChartName\(\{/);
  assert.match(drawer, /series: data\.map\(\(d, i\) => \(\{ name: d\.meta\.name, unit: d\.meta\.unit, role: roles\[i\] as 'own' \| 'index' \| 'off' \}\)\),\n\s+real: realOn,\n\s+log: logOn,\n\s+average: avgOn && avgList\.length > 0,/);
  assert.doesNotMatch(drawer, /ariaLabel=\{`Price chart:/, 'no name typed in the drawer any more');
});

test('a series that cannot be loaded is a statement of the application, in a status region that is in the page before it fails, and it prints no file path', () => {
  // the region first, empty; the text goes into it
  assert.match(drawer, /<div role="status" class=\{error \? 'pd-msg' : undefined\}>\n\s+\{error \? 'The price series could not be loaded\.' : null\}\n\s+<\/div>\n\s+\{error \? null : merged \? \(/);
  assert.doesNotMatch(drawer, /Could not load the price series/);
  assert.doesNotMatch(drawer, /could not be loaded\.'[^\n]*\{error\}/, 'the error is not interpolated into the text');
  assert.match(drawer, /setError\(String\(e\.message \?\? e\) \|\| 'failed'\)/, 'an empty message still counts as a failure');
  assert.deepEqual(breaks('The price series could not be loaded.'), []);
  // the same words as the other statements of the explorer
  assert.match(units, /The unit table could not be loaded/);
});
