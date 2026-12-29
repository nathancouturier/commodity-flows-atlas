/**
 * The room of the price chart: `node web/scripts/price-foot.test.mjs`. The options are behind one button and the notes behind an icon, so
 * that the plot is at least 240 px high on a screen of 768 px or more; what stays in view is one line that names the source.
 * The heights are read from the stylesheet and computed here; the browser's own measure is made by hand at each change of the layout.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { footLine } from '../src/lib/priceFoot.ts';
import { lateLine } from '../src/lib/priceWords.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const css = read('../src/styles/drawers.css');
const drawer = read('../src/components/PriceDrawer.tsx');

const s = (over = {}) => ({ name: 'Copper', source: 'World Bank', freq: 'monthly', start: '1960-01', end: '2026-11', late: '', ...over });

test('one series: its source, its frequency, its first and last month, and its lateness', () => {
  assert.equal(footLine([s()]), 'Source: World Bank · monthly, 1960-01 to 2026-11');
  assert.equal(footLine([s({ freq: 'daily', start: '1987-05-20', end: '2026-12-22' })]), 'Source: World Bank · daily, 1987-05 to 2026-12', 'months, for a daily series too');
  assert.equal(footLine([s({ end: '2026-07', late: lateLine(true) })]), 'Source: World Bank · monthly, 1960-01 to 2026-07 · late: no new value yet');
});

test('several series: each source once, and a late series by its name', () => {
  assert.equal(footLine([s(), s({ name: 'Nickel' })]), 'Source: World Bank');
  assert.equal(footLine([s(), s({ name: 'Brent', source: 'EIA' })]), 'Sources: World Bank; EIA');
  assert.equal(footLine([s(), s({ name: 'Brent', source: 'EIA', late: lateLine(true) })]), 'Sources: World Bank; EIA · Brent: late: no new value yet');
});

test('a currency names whose rates they are and that the atlas changed them, and no series gives no line', () => {
  assert.equal(footLine([s({ source: 'World Bank · Atlas conversion' })], 'rates: ECB, modified by the Atlas'), 'Source: World Bank · Atlas conversion · monthly, 1960-01 to 2026-11 · rates: ECB, modified by the Atlas');
  assert.equal(footLine([]), '');
});

test('under the chart the drawer prints that line and the icon of the notes, and nothing else; every note is in the window', () => {
  const foot = drawer.slice(drawer.indexOf('<div class="pd-foot">'), drawer.indexOf('<aside class="pd-side">'));
  assert.ok(foot.length > 500, 'the block is found');
  const before = foot.slice(0, foot.indexOf('<PricePop'));
  assert.match(before, /\{footLine\(/);
  for (const w of ['pd-src', 'pd-hint', 'pd-note', 'PRICE_COVERAGE_NOTE']) assert.ok(!before.includes(w), `${w} is a note`);
  const notes = foot.slice(foot.indexOf('<PricePop'), foot.indexOf('</PricePop>'));
  for (const w of ['PRICE_COVERAGE_NOTE[openedFor]', 'class="pd-src"', 'fxClosingLine(fxFile)', 'Real prices: annual averages', 'pd-kinds', 'devHint(']) assert.ok(notes.includes(w), `${w} is in the notes`);
});

test('the switches, the units and the currency are in the Options window, and the row of the drawer holds none of them', () => {
  const tools = drawer.slice(drawer.indexOf('<div class="pd-tools">'), drawer.indexOf('<div class="pd-chart"'));
  const a = tools.indexOf('<PricePop');
  const b = tools.indexOf('</PricePop>');
  assert.ok(a > 0 && b > a);
  const window = tools.slice(a, b);
  const row = tools.slice(0, a) + tools.slice(b);
  assert.equal(window.match(/role="switch"/g)?.length, drawer.match(/role="switch"/g)?.length, 'every switch of the drawer');
  assert.doesNotMatch(row, /role="switch"|PriceUnitRows|PriceCurrency/);
  assert.match(window, /<PriceUnitRows[\s\S]*<PriceCurrency/);
});

test('the plot is at least 240 px high at 1366 x 768 and at 1440 x 900, by the rules of the stylesheet and of the chart', () => {
  const clamp = /--pd-chart-h: clamp\((\d+)px, (\d+)vh, (\d+)px\);/.exec(css.slice(css.indexOf('.pd {'))).slice(1).map(Number);
  // the box of the chart is this height in both layouts of a desktop screen
  assert.match(css, /flex: 0 1 var\(--pd-chart-h\);/, 'beside its side column');
  assert.match(css, /\.pd-main \.pd-chart \{\s*flex: none;\s*height: var\(--pd-chart-h\);/, 'above it, in a narrow drawer');
  // the drawer gives the chart its box less a line, in steps of 6 px; the chart keeps the dates and a padding under the plot
  assert.match(drawer, /Math\.max\(120, Math\.round\(\(el\.clientHeight - 20\) \/ 6\) \* 6\)/);
  const chart = read('../src/components/charts/TimeChart.tsx');
  assert.match(chart, /size: 40/, 'the line of the dates');
  const plot = (h) => {
    const box = Math.max(clamp[0], Math.min((clamp[1] / 100) * h, clamp[2]));
    return Math.max(120, Math.round((box - 20) / 6) * 6) - 48;
  };
  for (const h of [768, 900, 1080, 1440]) assert.ok(plot(h) >= 240, `${h} px: ${plot(h)} px`);
  // no other rule of the styles sets the height of the chart's box on a desktop screen
  for (const f of ['price-board.css', 'tablet.css', 'app.css']) assert.doesNotMatch(read(`../src/styles/${f}`), /\.pd-chart/, f);
  assert.doesNotMatch(css, /pd-tall|pd-fx/, 'the number of series and a currency do not change it');
});
