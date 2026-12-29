/**
 * The units of the price drawer (src/lib/priceUnits.ts, the digits of src/lib/priceFormat.ts): `node web/scripts/price-units.test.mjs`.
 * Reads data/price-tools/units.json, the price index and the series files. A conversion is the published value times a factor of the file;
 * every figure expected here is recomputed from those files by a loop of this test's own: no price and no factor is typed.
 * Source tests keep the factors out of web/src, the table out of the first page load, and the CSV on the published values.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { altsOf, convLabel, convertUnit, kindWord, SIG_ASSUMED, SIG_FIXED } from '../src/lib/priceUnits.ts';
import { fmtSeriesValue } from '../src/lib/priceFormat.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const json = (rel) => JSON.parse(read(rel));
const units = json('../../data/price-tools/units.json');
const index = json('../../data/prices/index.json');
const byId = new Map(index.map((m) => [m.id, m]));
const series = (id) => json(`../../data/prices/${id}.json`);

/** the decimals of a number: the digits after the point once it is rounded to nine places */
const decimals = (v) => (v.toFixed(9).replace(/0+$/, '').split('.')[1] ?? '').length;
/** the decimals a file publishes (the largest of its values), or null above three: what the builder writes as `dp` */
function published(values) {
  const top = Math.max(...values.filter((v) => v != null).map(decimals));
  return top <= 3 ? top : null;
}
const lastOf = (values) => values.filter((v) => v != null).at(-1);
/** significant digits of a printed number: the digits from the first non-zero one, without the zeros that only place a whole number */
function significant(text) {
  const [int, frac = ''] = text.replace(/[,−-]/g, '').split('.');
  const all = (int + frac).replace(/^0+/, '');
  return frac ? all.length : all.replace(/0+$/, '').length;
}
/** a series as the drawer holds it after loading: its meta (with the `dp` its file gives), the days, the values */
function loaded(id) {
  const doc = series(id);
  const dp = published(doc.v);
  const meta = { ...byId.get(id) };
  delete meta.dp;
  if (dp != null) meta.dp = dp;
  return { meta, x: doc.v.map((_, i) => i), v: doc.v };
}
const groups = units.groups;
const everyAlt = groups.flatMap((g) => g.alts.map((alt) => ({ g, alt })));

test('the table has groups, and every group has series that exist, are listed and carry the published unit', () => {
  assert.ok(groups.length > 0);
  for (const g of groups) {
    assert.ok(g.ids.length > 0 && g.alts.length > 0, g.id);
    for (const id of g.ids) {
      assert.ok(byId.has(id), `${id} is in the price index`);
      assert.ok(!byId.get(id).hidden, `${id} is not hidden`);
      assert.equal(byId.get(id).unit, g.from, `${id} is published in ${g.from}`);
    }
  }
});

test('for every alternative of every group a value times k, divided by k, is the value: on the last value of each series of the group', () => {
  for (const { g, alt } of everyAlt) {
    assert.ok(alt.k > 0 && Number.isFinite(alt.k), `${g.id}/${alt.id}`);
    for (const id of g.ids) {
      const s = loaded(id);
      const before = JSON.stringify(s.v);
      const c = convertUnit(s, alt);
      const v = lastOf(s.v);
      const cv = lastOf(c.v);
      assert.ok(Math.abs(cv / alt.k - v) <= 1e-12 * Math.abs(v), `${id} -> ${alt.u}: ${cv} / ${alt.k} is ${v}`);
      assert.ok(Math.abs(cv - v * alt.k) <= 1e-12 * Math.abs(v * alt.k), `${id} -> ${alt.u}: times k`);
      // the same shape, a new object: the unit of the alternative, the id and the days as they were, a gap still a gap, the input untouched
      assert.equal(c.meta.unit, alt.u);
      assert.equal(c.meta.id, s.meta.id);
      assert.equal(c.x, s.x);
      assert.equal(c.v.length, s.v.length);
      assert.ok(c.v.every((x, i) => (s.v[i] == null ? x === null : typeof x === 'number')), `${id}: a gap stays a gap`);
      assert.equal(JSON.stringify(s.v), before, 'the published values are not changed');
      assert.notEqual(c, s);
      assert.notEqual(c.v, s.v);
      assert.equal(s.meta.conv, undefined, 'the published series carries no conversion');
    }
  }
});

test('what a converted series carries: where it comes from, the sentence of the file, and the digits it may show', () => {
  for (const { g, alt } of everyAlt) {
    const s = loaded(g.ids[0]);
    const c = convertUnit(s, alt);
    const estimate = alt.kind === 'assumption';
    assert.deepEqual(Object.keys(c.meta.conv).sort(), ['alt', 'estimate', 'from', 'kind', 'sig', 'step', 'text']);
    assert.equal(c.meta.conv.from, g.from);
    assert.equal(c.meta.conv.alt, alt.id);
    assert.equal(c.meta.conv.kind, alt.kind);
    assert.equal(c.meta.conv.text, alt.text);
    assert.equal(c.meta.conv.estimate, estimate);
    assert.equal(c.meta.conv.sig, estimate ? SIG_ASSUMED : SIG_FIXED);
    // the step is the last decimal the source publishes, scaled; none where the series has no `dp`
    const want = s.meta.dp == null ? 0 : 10 ** -s.meta.dp * alt.k;
    assert.ok(Math.abs(c.meta.conv.step - want) <= 1e-12 * want, `${g.id}/${alt.id}`);
  }
  assert.equal(SIG_FIXED, 4, 'four significant digits for a definition or a convention');
  assert.equal(SIG_ASSUMED, 2, 'two for an assumption');
});

test('a series with no alternative is in no group, and has none; a spread has none; the groups share no series', () => {
  const inGroup = new Set(groups.flatMap((g) => g.ids));
  assert.equal(inGroup.size, groups.flatMap((g) => g.ids).length, 'a series is in one group only');
  for (const m of index) {
    assert.equal(altsOf(units, m.id).length > 0, inGroup.has(m.id), m.id);
  }
  assert.deepEqual(altsOf(units, 'spread:brent-wti-m'), []);
  assert.deepEqual(altsOf(units, 'no-such-series'), []);
  assert.deepEqual(altsOf(null, 'copper-m'), [], 'no table, no alternative');
  // the series the table says nothing about are the ones that had no sound factor: some are listed, and none is converted
  assert.ok(index.some((m) => !inGroup.has(m.id) && !m.hidden), 'some series stay as published');
});

test('the figure printed has at most four significant digits (two for an assumption) and no decimal finer than the source scaled: the first series of each group', () => {
  for (const { g, alt } of everyAlt) {
    const s = loaded(g.ids[0]);
    const c = convertUnit(s, alt);
    const sig = alt.kind === 'assumption' ? 2 : 4;
    for (const v of [lastOf(c.v), Math.min(...c.v.filter((x) => x != null)), Math.max(...c.v.filter((x) => x != null))]) {
      const out = fmtSeriesValue(c.meta, v);
      assert.ok(significant(out) <= sig, `${g.id}/${alt.id}: ${out} has more than ${sig} significant digits`);
      if (s.meta.dp != null) {
        const finest = Math.max(0, Math.ceil(-Math.log10(10 ** -s.meta.dp * alt.k) - 1e-9));
        const got = (out.split('.')[1] ?? '').length;
        assert.ok(got <= finest, `${g.id}/${alt.id}: ${out} has more decimals than ${finest}`);
      }
    }
  }
});

// The two examples below are chosen by property from the table and the index (the first monthly series, in the table's order, whose decimals and
// factor have the property): the weekly and monthly jobs rewrite the values and the decimals of the series, so no series is named and no decimal count
// is typed. What is asserted is that the page prints what the file and the factor give.
/** the decimals that the source's step allows once scaled, and those that four significant digits allow, for the last value of a converted series */
function allowed(s, alt) {
  const v = lastOf(s.v) * alt.k;
  const byStep = Math.max(0, Math.ceil(-Math.log10(10 ** -s.meta.dp * alt.k) - 1e-9));
  const bySig = Math.max(0, 3 - Math.floor(Math.log10(Number(v.toPrecision(4)))));
  return { v, byStep, bySig };
}
function example(want) {
  for (const g of groups) {
    for (const id of g.ids) {
      const m = byId.get(id);
      if (m.freq !== 'M') continue;
      const s = loaded(id);
      if (s.meta.dp == null || lastOf(s.v) == null || !(lastOf(s.v) > 0)) continue;
      for (const alt of g.alts) {
        if (alt.kind === 'assumption') continue;
        const a = allowed(s, alt);
        if (want(s, alt, a)) return { id, s, alt, a };
      }
    }
  }
  return null;
}

test('a converted monthly series whose digits decide: the last published value times the factor, to four significant digits, is what is printed', (t) => {
  const e = example((s, alt, a) => s.meta.dp === 0 && alt.k < 1 && a.bySig <= a.byStep);
  if (!e) return t.skip('no monthly series of whole numbers has a unit that four digits settle');
  const { s, alt, a } = e;
  const c = convertUnit(s, alt);
  const fourDigits = Number(a.v.toPrecision(4));
  assert.equal(fmtSeriesValue(c.meta, lastOf(c.v)), fourDigits.toFixed(a.bySig).replace(/\B(?=(\d{3})+(?!\d))/g, ','));
});

test('a converted monthly series whose source step decides: fewer decimals than the published series has, not the four digits the figure could show', (t) => {
  const e = example((s, alt, a) => s.meta.dp >= 1 && alt.k > 1 && Math.min(a.byStep, a.bySig) < s.meta.dp);
  if (!e) return t.skip('no monthly series of decimals has a unit whose scaled step is coarser than its own');
  const { s, alt, a } = e;
  const c = convertUnit(s, alt);
  const want = Math.min(a.byStep, a.bySig);
  assert.ok(want < s.meta.dp, 'fewer decimals than the published series has, for the scaled figure is coarser');
  assert.equal((fmtSeriesValue(c.meta, lastOf(c.v)).split('.')[1] ?? '').length, want);
});

test('a figure that sits on a half is rounded once, at the decimals printed', () => {
  // 19.4504 to one decimal is 19.5 (to four digits first, 19.45, and then to one decimal, it would be 19.4): the test builds its own series
  const m = { freq: 'M', dp: 2, conv: { sig: 4, step: 0.4536 } };
  assert.equal(fmtSeriesValue(m, 19.4504), '19.5');
  assert.equal(fmtSeriesValue(m, 19.4496), '19.4');
  // a value that four digits cut to a round number keeps four digits
  assert.equal(fmtSeriesValue({ freq: 'M', conv: { sig: 4, step: 0 } }, 9.99996), '10.00');
  assert.equal(fmtSeriesValue({ freq: 'M', conv: { sig: 2, step: 0 } }, 916.4), '920');
  assert.equal(fmtSeriesValue({ freq: 'M', conv: { sig: 4, step: 0 } }, -12951.3), '−12,950');
  assert.equal(fmtSeriesValue({ freq: 'M', conv: { sig: 4, step: 0 } }, null), '—');
  assert.equal(fmtSeriesValue({ freq: 'A', conv: { sig: 4, step: 0 } }, 0), '0.000', 'zero keeps the digits it is given');
});

test('an annual series that is converted follows the digits of its conversion; one that is not follows its own decimals', () => {
  const g = groups.find((x) => x.ids.some((id) => byId.get(id).freq === 'A'));
  assert.ok(g, 'a group holds an annual series');
  const id = g.ids.find((x) => byId.get(x).freq === 'A');
  const s = loaded(id);
  const c = convertUnit(s, g.alts[0]);
  const out = fmtSeriesValue(c.meta, lastOf(c.v));
  assert.ok(significant(out) <= (g.alts[0].kind === 'assumption' ? 2 : 4), out);
  const own = fmtSeriesValue(s.meta, lastOf(s.v));
  assert.equal((own.split('.')[1] ?? '').length, decimals(lastOf(s.v)), 'as published, the decimals of the value itself');
});

test('the sentence under a chosen unit names the source of its factor, and the word of its kind is printed once', () => {
  for (const { g, alt } of everyAlt) {
    if (alt.kind === 'assumption') continue;
    assert.match(alt.text, /\((NIST SP 811|EIA|Wikipedia|USDA ERS Handbook 697)[;)]/, `${g.id}/${alt.id}: the sentence names its source: ${alt.text}`);
    const printed = `${alt.text}${kindWord(alt) ? ` · ${kindWord(alt)}` : ''}`;
    assert.ok(printed.split(alt.kind).length - 1 <= 1, `${g.id}/${alt.id}: "${alt.kind}" is printed twice: ${printed}`);
  }
  // the one convention of the table says so in its own sentence, and the window adds nothing to it
  const bushel = everyAlt.find(({ alt }) => alt.kind === 'convention');
  assert.ok(bushel, 'the table has a convention');
  assert.equal(kindWord(bushel.alt), '');
  assert.equal(kindWord({ kind: 'definition', text: '1 lb = 0.5 kg (NIST SP 811)' }), 'definition');
  assert.equal(kindWord({ kind: 'assumption', text: '7.33 barrels per tonne' }), '');
  assert.match(read('../src/components/PriceUnits.tsx'), /const word = sel \? kindWord\(sel\) : '';/);
  // the megawatt hour says what it does not settle
  const mwh = everyAlt.find(({ alt }) => alt.id === 'mwh');
  assert.ok(mwh, 'the table has the megawatt hour');
  assert.match(mwh.alt.text, /no conversion between gross and net heating value/);
  assert.equal(mwh.alt.kind, 'definition');
});

test('the assumptions say so: an alternative of the kind assumption carries "Atlas conversion, assumption" in its sentence and in its label', () => {
  const estimates = everyAlt.filter(({ alt }) => alt.kind === 'assumption');
  assert.ok(estimates.length > 0, 'the table has a conversion that rests on an assumption');
  for (const { alt } of estimates) {
    assert.match(alt.text, /Atlas conversion, assumption: /);
    assert.equal(convLabel({ estimate: true }), 'Atlas conversion, assumption');
  }
  for (const { alt } of everyAlt.filter(({ alt }) => alt.kind !== 'assumption')) {
    assert.doesNotMatch(alt.text, /assumption/i, alt.text);
    assert.equal(convLabel({ estimate: false }), 'Atlas conversion');
  }
});

test('no digit of a factor is written in web/src: the numbers come from the table', () => {
  const written = new Set();
  const add = (n) => {
    const t = String(n);
    if (t.length >= 4 && (t.includes('.') || t.length >= 7)) written.add(t);
  };
  for (const f of Object.values(units.factors)) add(f.v);
  for (const { alt } of everyAlt) add(alt.k);
  assert.ok(written.size > 5, 'the table has factors with digits to look for');
  const files = [];
  const walk = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) walk(p);
      else if (/\.tsx?$/.test(e.name)) files.push(p);
    }
  };
  walk(path.join(here, '../src'));
  for (const f of files) {
    const src = fs.readFileSync(f, 'utf8');
    for (const t of written) assert.ok(!src.includes(t), `${path.relative(path.join(here, '..'), f)} writes ${t}`);
  }
});

test('the files of the units hold no browser storage, no colour and, for the pure module, no import', () => {
  for (const rel of ['../src/lib/priceUnits.ts', '../src/components/PriceUnits.tsx', '../src/components/PricePop.tsx']) {
    const src = read(rel);
    assert.doesNotMatch(src, /localStorage|sessionStorage|indexedDB/, rel);
    assert.doesNotMatch(src, /#[0-9a-fA-F]{3,8}\b/, `${rel} holds a colour: the series colour comes in as a prop, the rest are CSS variables`);
  }
  assert.doesNotMatch(read('../src/lib/priceUnits.ts'), /^\s*import\s/m, 'a test loads the module as it is');
  const css = read('../src/styles/drawers.css');
  const from = css.indexOf('the two windows of the explorer, Options and the notes');
  const to = css.indexOf('phones: a window is as wide as');
  assert.ok(from > 0 && to > from, 'the rules of the windows are in drawers.css');
  assert.doesNotMatch(css.slice(from, to), /#[0-9a-fA-F]{3,8}\b|\brgba?\(/, 'the rules of the windows use the CSS variables only (the fill tokens replace the white wash)');
});

test('the drawer reads the table late, and the CSV reads the series as published', () => {
  const drawer = read('../src/components/PriceDrawer.tsx');
  // the table is read by the drawer when it opens or an address names a unit, nowhere else
  const readers = [];
  const walk = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) walk(p);
      else if (/\.tsx?$/.test(e.name) && fs.readFileSync(p, 'utf8').includes("load<UnitsFile>('price-tools")) readers.push(path.basename(p));
    }
  };
  walk(path.join(here, '../src'));
  assert.deepEqual(readers, ['PriceDrawer.tsx']);
  assert.match(drawer, /load<UnitsFile>\('price-tools\/units\.json'\)/);
  assert.doesNotMatch(read('../index.html'), /price-tools/, 'not part of the first page');
  assert.match(drawer, /if \(!wantUnits \|\| unitsFile\) return;/, 'only when wanted');
  assert.match(drawer, /if \(!open\) return;\s*setWantUnits\(true\);\s*setWantFx\(true\);/, 'the tables of units and of rates are read when the explorer opens');
  assert.match(drawer, /if \(Object\.keys\(req\.units\)\.length\) setWantUnits\(true\)/);
  // the file of the CSV is made of `loaded`, never of `data`
  assert.match(drawer, /offeredPrices\(loaded\)/);
  assert.doesNotMatch(drawer, /offeredPrices\(data/);
  assert.match(drawer, /downloadPrices\(fileOf\.offered,/);
  assert.equal((drawer.match(/values as published, not indexed and not converted/g) ?? []).length, 2, 'the title of the CSV button says so, with and without a series left out');
  // the loader stays on the published ids; the converted list is the one every other reader uses
  assert.match(drawer, /Promise\.all\(loadIds\.map\(loadSeries\)\)/);
  assert.match(drawer, /const staged = useMemo\(\(\) => \{/, 'the list after the unit step');
  assert.match(drawer, /const data = useMemo\(\(\) => \(kept\.length === priced\.length/, 'the list after the currency step is the one every reader but the CSV uses');
  assert.match(drawer, /convertUnit\(d, alt\)/);
  assert.doesNotMatch(drawer, /setData\(/, 'the state holds the series as published');
  assert.match(drawer, /priceView\.value = \{[^}]*units: unitsOn,/s, 'the address carries the units that are applied');
  assert.match(drawer, /const unitsOn = useMemo\(\(\) => \{\s*const out: Record<string, string> = \{\};\s*if \(realOn \|\| !unitsFile\) return out;/, 'none while Real prices is on');
});

test('the words of a converted figure: the chip, the source line, the readout and the statistics say so, and no sentence tells the visitor what to do', () => {
  const drawer = read('../src/components/PriceDrawer.tsx');
  assert.match(drawer, /convTitle\(d\.meta\.conv\)/, 'the chip');
  assert.match(drawer, /convLine\(d\.meta\.unit, d\.meta\.conv\)/, 'the source line');
  assert.match(drawer, /sourceLabel\(m\.s\) \+ \(m\.conv \? ` · \$\{convLabel\(m\.conv\)\}\$\{rates \? `: \$\{rates\}` : ''\}` : ''\)/, 'one source text for the readout, the lookup and the statistics');
  assert.equal((drawer.match(/sourceOf\(/g) ?? []).length, 8, 'the line under the chart, the head of the statistics, the statistics of several series, the blank row, the latest value, the row of an average, the row of a day and the row of a month (the last three name the rate of their month)');
  const comp = read('../src/components/PriceUnits.tsx');
  const title = drawer.slice(drawer.indexOf('const unitsNone'), drawer.indexOf('const meta = priceIndex.value'));
  for (const s of ["'Real prices are in constant 2010 dollars; units and currencies apply to nominal series'", "'The unit table could not be loaded'", "'No charted series has another unit or another currency'"]) assert.ok(title.includes(s), s);
  for (const t of [...title.matchAll(/'([^']{12,})'/g)].map((m) => m[1]).concat([...comp.matchAll(/>\s*([A-Z][^<>{}]{8,})\s*</g)].map((m) => m[1]))) {
    assert.doesNotMatch(t, /^(Click|Choose|Pick|Select|Press|Use|Try|Tap|Hover|Drag|See|Open|Close)\b/, t);
  }
  // the window both sections are in: a dialog with a name, opened by a button that is not a toggle
  const pop = read('../src/components/PricePop.tsx');
  assert.match(pop, /aria-haspopup="dialog"/);
  assert.match(pop, /aria-expanded=\{open\}/);
  assert.match(pop, /role="dialog"\s*\n\s*aria-label=\{props\.name\}/);
  assert.match(pop, /data-active=/);
  assert.doesNotMatch(pop, /aria-pressed/, 'the button that opens a window is not a toggle');
  assert.match(pop, /e\.key !== 'Escape'/);
  assert.match(drawer, /<PriceUnitRows rows=\{unitRows\}[^>]*\/>\s*<PriceCurrency/, 'the unit, then the currency');
});
