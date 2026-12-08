/**
 * Output against capacity (`capacityUse` of src/lib/capacityUse.ts, the fold of the aluminium page): the ratio of the page's production table to its
 * year-end capacity table, country by country, for two USGS tables of the same year. Every figure is read from `data/commodities/aluminium.json`;
 * none is typed here. Each test names the change that it catches. `node --test web/scripts/capacity-use.test.mjs`
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { capacityUse } from '../src/lib/capacityUse.ts';

const page = JSON.parse(readFileSync(new URL('../../data/commodities/aluminium.json', import.meta.url), 'utf8'));
const production = page.production;
const capacity = page.extra.find((e) => e.key === 'capacity').table;
const clone = (x) => JSON.parse(JSON.stringify(x));
const byCountry = (t) => new Map(t.rows.map((r) => [r.c, r.v]));

test('the two tables of the page are of one year and one unit, and have countries in common', () => {
  assert.equal(String(production.y), String(capacity.y));
  assert.equal(production.u, capacity.u);
  const out = byCountry(production);
  assert.ok(capacity.rows.some((r) => out.has(r.c)));
});

test('each row is output over capacity, from the two tables of the page (mutation: the two columns swapped)', () => {
  const use = capacityUse(production, capacity);
  assert.ok(use);
  const out = byCountry(production);
  const cap = byCountry(capacity);
  assert.ok(use.rows.length > 0);
  for (const r of use.rows) {
    assert.equal(r.cap, cap.get(r.c), `${r.c}: capacity is the capacity table's figure`);
    assert.equal(r.out, out.get(r.c), `${r.c}: output is the production table's figure`);
    assert.equal(r.ratio, out.get(r.c) / cap.get(r.c), `${r.c}: ratio is output / capacity`);
    assert.ok(Number.isFinite(r.ratio));
  }
});

test('the rows are the countries of both tables and no other (mutation: a country of one table only becomes a row)', () => {
  const use = capacityUse(production, capacity);
  const out = byCountry(production);
  const want = capacity.rows.filter((r) => out.has(r.c)).map((r) => r.c).sort();
  assert.deepEqual(use.rows.map((r) => r.c).sort(), want);
  // a country that only the capacity table lists, and one that only the production table lists, are not rows
  const p = clone(production);
  const c = clone(capacity);
  const gone = c.rows[c.rows.length - 1].c;
  p.rows = p.rows.filter((r) => r.c !== gone);
  p.rows.push({ c: 'ZZZ', v: 5 });
  const u2 = capacityUse(p, c);
  assert.ok(!u2.rows.some((r) => r.c === gone), 'listed in the capacity table only');
  assert.ok(!u2.rows.some((r) => r.c === 'ZZZ'), 'listed in the production table only');
  assert.equal(u2.rows.length, want.length - 1);
});

test('the rows are sorted by capacity, largest first (mutation: the order of the capacity table kept)', () => {
  const use = capacityUse(production, capacity);
  for (let i = 1; i < use.rows.length; i++) assert.ok(use.rows[i - 1].cap >= use.rows[i].cap);
  assert.equal(use.rows[0].cap, Math.max(...capacity.rows.map((r) => r.v)));
  // the table's own order (output, or the order of the file) does not matter: the capacity table turned upside down gives the same rows
  const c = clone(capacity);
  c.rows.reverse();
  assert.deepEqual(capacityUse(production, c).rows.map((r) => r.cap), use.rows.map((r) => r.cap));
});

test('the table is null when the two tables are of different years (mutation: the year ignored)', () => {
  const p = clone(production);
  p.y = Number(p.y) - 1;
  assert.equal(capacityUse(p, capacity), null);
  const c = clone(capacity);
  c.y = Number(c.y) + 1;
  assert.equal(capacityUse(production, c), null);
  // the same year written as a number in one table and a text in the other is the same year
  const t = clone(capacity);
  t.y = String(t.y);
  assert.ok(capacityUse(production, t));
  assert.equal(capacityUse(production, t).y, t.y);
});

test('the table is null when the two tables are in different units, or one of them is missing', () => {
  const c = clone(capacity);
  c.u = 'Mt';
  assert.equal(capacityUse(production, c), null);
  assert.equal(capacityUse(undefined, capacity), null);
  assert.equal(capacityUse(production, undefined), null);
  assert.equal(capacityUse(null, null), null);
});

test('the world line is the two world totals and their ratio (mutation: the world ratio taken from the rows)', () => {
  const use = capacityUse(production, capacity);
  assert.equal(use.world.cap, capacity.world);
  assert.equal(use.world.out, production.world);
  assert.equal(use.world.ratio, production.world / capacity.world);
  // the world line is not the sum of the rows: the tables' lines "Other countries" are in it
  const sum = (k) => use.rows.reduce((s, r) => s + r[k], 0);
  assert.notEqual(use.world.cap, sum('cap'));
  // a table without a world total gives no world line, so no table
  const p = clone(production);
  delete p.world;
  assert.equal(capacityUse(p, capacity), null);
});

test('nothing is rounded in the module (the component prints whole percents)', () => {
  const use = capacityUse(production, capacity);
  assert.ok(use.rows.some((r) => !Number.isInteger(r.ratio * 100)));
});

test('the world row of the fold does not claim to be the sum of the rows shown (mutation: the label "World (sum of lines)" put back)', () => {
  const use = capacityUse(production, capacity);
  const shown = (k) => use.rows.reduce((a, r) => a + r[k], 0);
  // the data say why: both world totals hold the lines "Other countries", which the fold does not show
  assert.ok(capacity.other > 0 && production.other > 0);
  assert.notEqual(use.world.cap, shown('cap'));
  assert.notEqual(use.world.out, shown('out'));
  const src = readFileSync(new URL('../src/components/views/MetalFigures.tsx', import.meta.url), 'utf8');
  const fold = src.slice(src.indexOf('function CapacityUse'), src.indexOf('// ------------------------------------------------------------------ customs value and unit value'));
  assert.ok(fold.includes('mf-other'), 'the world row of the fold was not found');
  assert.ok(!/sum of lines/i.test(fold), 'the world row of the fold says "sum of lines" but holds the lines not shown');
});

test('a long name of the capacity rows wraps rather than being cut (mutation: the rule `.mf-cap .mf-name` removed)', () => {
  const css = readFileSync(new URL('../src/styles/metal-figures.css', import.meta.url), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
  const rule = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].find((m) => m[1].trim().split(/\s*,\s*/).includes('.mf-cap .mf-name'));
  assert.ok(rule, 'no rule has the selector `.mf-cap .mf-name`: "World, with other countries" would be cut with an ellipsis in the side panel');
  const body = rule[2];
  assert.match(body, /white-space:\s*normal\s*;/);
  assert.match(body, /overflow:\s*visible\s*;/);
  assert.match(body, /text-overflow:\s*clip\s*;/);
});
