/**
 * Tests of the range checks of scripts/validate-data.mjs on a copy of the data folder: the copy passes as the real
 * folder does, and a swapped coordinate pair, a share above 1, an implausible year and an unknown country code each fail.
 * The year of a figure ({v, s}: a text that says no year, null), the note of a figure of the atlas and the dates and the version of a
 * registry entry are tested the same way, each with failing and passing samples made from real files.
 *
 *     node web/scripts/validate-data.test.mjs
 *
 * Every step runs the validator on the whole data folder, some of them many times, so the steps are shared out between four processes:
 * this file starts itself again with STEPS_PART=0/4 to 3/4, each on a copy of its own. STEPS_PART=0/1 runs all the steps in one process.
 */
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const self = fileURLToPath(import.meta.url);
const here = path.dirname(self);
if (!process.env.STEPS_PART) {
  const count = 4;
  const env = { ...process.env };
  delete env.NODE_TEST_CONTEXT; // set by `node --test` for the file it starts: a part is a plain program
  const parts = await Promise.all(
    Array.from({ length: count }, (_, i) => new Promise((done) => {
      let output = '';
      const part = spawn(process.execPath, [self], { env: { ...env, STEPS_PART: `${i}/${count}` }, stdio: ['ignore', 'pipe', 'pipe'] });
      for (const s of [part.stdout, part.stderr]) s.setEncoding('utf8').on('data', (d) => (output += d));
      part.on('close', (code) => done({ code, output, steps: /^steps: (\d+) of (\d+)$/m.exec(output)?.slice(1).map(Number) }));
    })),
  );
  for (const { output } of parts) console.log(output.trimEnd());
  const failed = parts.flatMap(({ code, steps }, i) => (code === 0 && steps ? [] : [`${i}/${count}`]));
  assert.deepEqual(failed, [], 'a part failed: its output is above, and STEPS_PART=<part> runs it alone');
  // each part counts all the steps and runs its own: together they ran every step once
  const all = parts[0].steps[1];
  assert.deepEqual(parts.map(({ steps }) => steps[1]), Array(count).fill(all), 'the parts do not count the same steps');
  assert.equal(parts.reduce((n, { steps }) => n + steps[0], 0), all, 'the parts together did not run every step once');
  console.log(`validate-data: ${all} checks passed`);
  process.exit(0);
}
const [PART, OF] = process.env.STEPS_PART.split('/').map(Number);
assert.ok(PART >= 0 && PART < OF, `STEPS_PART=${process.env.STEPS_PART}: 0/4 to 3/4 expected, or 0/1`);
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'validate-data-'));
// the validator reads ../../data from its own folder: copy the scripts and the data side by side
fs.mkdirSync(path.join(tmp, 'web', 'scripts'), { recursive: true });
for (const f of fs.readdirSync(here)) if (f.endsWith('.mjs') && !f.endsWith('.test.mjs')) fs.copyFileSync(path.join(here, f), path.join(tmp, 'web', 'scripts', f));
// the check of the owners reads the matcher of the company lists
fs.mkdirSync(path.join(tmp, 'web', 'src', 'lib'), { recursive: true });
fs.copyFileSync(path.join(here, '../src/lib/companyAssets.ts'), path.join(tmp, 'web', 'src', 'lib', 'companyAssets.ts'));
fs.cpSync(path.resolve(here, '../../data'), path.join(tmp, 'data'), { recursive: true, dereference: true });
const data = path.join(tmp, 'data');
const run = () => spawnSync(process.execPath, [path.join(tmp, 'web', 'scripts', 'validate-data.mjs')], { encoding: 'utf8' });
const edit = (rel, fn) => {
  const p = path.join(data, rel);
  const before = fs.readFileSync(p, 'utf8');
  const doc = JSON.parse(before);
  fn(doc);
  fs.writeFileSync(p, JSON.stringify(doc));
  return () => fs.writeFileSync(p, before);
};
let n = 0;
let seen = 0;
const ok = (name, fn) => {
  if (seen++ % OF !== PART) return;
  fn();
  n++;
  console.log(`ok   ${name}`);
};

try {
  const base = run();
  const real = spawnSync(process.execPath, [path.join(here, 'validate-data.mjs')], { encoding: 'utf8' });
  ok('the copy of the data folder gives the same verdict as the real one', () => assert.equal(base.status, real.status, base.stderr.slice(0, 2000)));
  // the cases below need a folder that passes: the real one, as published
  assert.equal(base.status, 0, `the data folder does not pass the validator:\n${base.stderr.slice(0, 2000)}`);
  // decimals published by a price series: the test's own count, on the series files of the copy (a series with more than three has no `dp`)
  const decimalsIn = (id) => {
    const doc = JSON.parse(fs.readFileSync(path.join(data, 'prices', `${id}.json`), 'utf8'));
    const top = Math.max(...doc.v.filter((x) => x !== null).map((x) => (x.toFixed(9).replace(/0+$/, '').split('.')[1] ?? '').length));
    return top <= 3 ? top : null;
  };
  const priceIndex = JSON.parse(fs.readFileSync(path.join(data, 'prices', 'index.json'), 'utf8'));
  const monthly = priceIndex.filter((m) => m.freq === 'M');
  // set the dp of every series, in the index and in the figures that copy it (the validator holds the two to each other)
  const setDp = (dpOf) => {
    const put = (m) => (dpOf(m.id) === undefined ? delete m.dp : (m.dp = dpOf(m.id)));
    const undoIndex = edit('prices/index.json', (doc) => doc.forEach(put));
    const undoFigures = edit('prices/figures.json', (doc) => Object.values(doc).forEach(put));
    return () => {
      undoFigures();
      undoIndex();
    };
  };
  ok('a dp is the decimals of the series file: the right one, or none, passes', () => {
    let undo = setDp((id) => decimalsIn(id) ?? undefined);
    let r = run();
    undo();
    assert.equal(r.status, 0, r.stderr.split('\n').filter((l) => !l.startsWith('freight:')).join('\n').slice(0, 3000));
    undo = setDp(() => undefined);
    r = run();
    undo();
    assert.equal(r.status, 0, r.stderr.split('\n').filter((l) => !l.startsWith('freight:')).join('\n').slice(0, 3000));
  });
  ok('a dp that is not the count of the series file is refused', () => {
    // any monthly series whose file has a count (at most three decimals), not one that is named: the weekly job rewrites these files
    const pick = monthly.find((m) => decimalsIn(m.id) !== null);
    assert.ok(pick, 'no monthly series with at most three decimals to test with');
    const held = decimalsIn(pick.id);
    const wrong = held === 2 ? 1 : 2;
    const undo = edit('prices/index.json', (doc) => (doc.find((m) => m.id === pick.id).dp = wrong));
    const r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, new RegExp(`prices/${pick.id}: dp is ${wrong}, the file holds ${held} decimals`));
  });
  ok('a dp of 4, or one that is not an integer, is refused', () => {
    for (const dp of [4, 1.5, -1, '2']) {
      const undo = edit('prices/index.json', (doc) => (doc[0].dp = dp));
      const r = run();
      undo();
      assert.equal(r.status, 1, `dp ${JSON.stringify(dp)}`);
      assert.match(r.stderr, new RegExp(`prices/${priceIndex[0].id}: dp ${JSON.stringify(dp).replace(/[.]/g, '\\.')} is not an integer from 0 to 3`));
    }
  });
  ok('a series that holds more than three decimals has no dp, so that a dp on it is refused', () => {
    const id = monthly[0].id;
    const file = `prices/${id}.json`;
    const undoFile = edit(file, (doc) => (doc.v[0] = 1.23456));
    const undoIndex = edit('prices/index.json', (doc) => (doc.find((m) => m.id === id).dp = 3));
    const r = run();
    undoIndex();
    undoFile();
    assert.equal(r.status, 1);
    assert.match(r.stderr, new RegExp(`prices/${id}: dp is 3, the file holds more than 3 decimals`));
  });
  // `kind` of a price series: "unit-value" or "index", never on a real-price twin or on an index of the atlas, always on a USGS average unit value.
  // The samples are found in the copy by the rule the validator holds, with no id typed.
  const isUnitValue = (m) => m.s === 'usgs-mcs' && (m.basis ?? '').startsWith('Price, average unit value') && !m.realOf;
  const kindFailsWith = (id, change, pattern, label) => {
    const undo = edit('prices/index.json', (doc) => change(doc.find((m) => m.id === id)));
    const r = run();
    undo();
    assert.equal(r.status, 1, `expected a refusal: ${label}`);
    assert.match(r.stderr, pattern, label);
  };
  ok('the unit values carry kind in the index and in the figures, and the published data passes', () => {
    const unitValues = priceIndex.filter(isUnitValue);
    assert.ok(unitValues.length, 'no USGS average unit value in the index');
    for (const m of unitValues) assert.equal(m.kind, 'unit-value', m.id);
    // the figure of a commodity is compared with its entry key by key: both carry kind
    const figures = JSON.parse(fs.readFileSync(path.join(data, 'prices', 'figures.json'), 'utf8'));
    const shown = Object.values(figures).filter((f) => unitValues.some((m) => m.id === f.id));
    assert.ok(shown.length && shown.every((f) => f.kind === 'unit-value'));
    // a series that has a kind and is not a USGS average unit value is named by the builder: `index` on a series whose unit says it is an index with a base (the steel
    // producer price index), `unit-value` on one whose unit is a price (the EIA export price of metallurgical coal); never on a twin or an index of the atlas
    for (const m of priceIndex) {
      if (isUnitValue(m) || !('kind' in m)) continue;
      assert.ok(['index', 'unit-value'].includes(m.kind), `${m.id} has a kind that is not index or unit-value`);
      assert.equal(/^index/.test(m.unit), m.kind === 'index', `${m.id}: an index kind needs an index unit, and only an index kind has one`);
      assert.ok(!m.realOf && !m.hidden && m.k !== 'index' && m.k !== 'freight', `${m.id} has a kind it may not have`);
    }
  });
  ok('a kind that is neither unit-value nor index is refused', () => {
    const m = priceIndex.find((x) => !x.realOf && !x.hidden && x.k !== 'index' && x.k !== 'freight' && !isUnitValue(x));
    for (const kind of ['price', 'Index', null, 3]) {
      kindFailsWith(m.id, (e) => (e.kind = kind), new RegExp(`prices/${m.id}: kind ${JSON.stringify(kind).replace(/[.]/g, '\\.')} is neither`), `kind ${JSON.stringify(kind)}`);
    }
  });
  ok('a kind on a series that has none by rule is refused: a real-price twin, an index of the atlas, a freight indicator', () => {
    const twin = priceIndex.find((m) => m.realOf);
    const atlasIndex = priceIndex.find((m) => m.k === 'index' && !m.hidden);
    const freight = priceIndex.find((m) => m.k === 'freight' && !m.hidden);
    for (const m of [twin, atlasIndex, freight]) {
      assert.ok(m, 'no sample of this kind of series');
      kindFailsWith(m.id, (e) => (e.kind = 'unit-value'), new RegExp(`prices/${m.id}: a real-price twin, an atlas index or a freight indicator has no kind`), m.id);
    }
    // the series that quote the Manufactures Unit Value Index in their basis are in those families, so a rule on the words "unit value" would be wrong
    assert.ok(priceIndex.some((m) => (m.basis ?? '').includes('Unit Value') && !isUnitValue(m)), 'the sample has no series whose text says unit value and that is none');
  });
  ok('a USGS average unit value without kind is refused, and so is a figure that says another kind than its entry', () => {
    const uv = priceIndex.find(isUnitValue);
    kindFailsWith(uv.id, (e) => delete e.kind, new RegExp(`prices/${uv.id}: a USGS average unit value has kind "unit-value"`), 'kind removed');
    // the figure of a commodity is copied from its first series: a kind that differs from its entry's is refused
    const first = JSON.parse(fs.readFileSync(path.join(data, 'prices', 'figures.json'), 'utf8'));
    const fig = Object.values(first).find((f) => f.kind === 'unit-value');
    assert.ok(fig, 'no figure with a kind');
    const undo = edit('prices/figures.json', (doc) => (Object.values(doc).find((f) => f.id === fig.id).kind = 'index'));
    const r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /prices\/figures\.json: the figure of .* is not the first series of the index/);
  });
  ok('a kind of index on a quote of a commodity passes: the rule only checks the values and the families', () => {
    const m = priceIndex.find((x) => !x.realOf && !x.hidden && x.k !== 'index' && x.k !== 'freight' && !isUnitValue(x) && x.freq === 'M');
    const undo = edit('prices/index.json', (doc) => (doc.find((e) => e.id === m.id).kind = 'index'));
    const figures = JSON.parse(fs.readFileSync(path.join(data, 'prices', 'figures.json'), 'utf8'));
    const undoFigures = Object.values(figures).some((f) => f.id === m.id) ? edit('prices/figures.json', (doc) => (Object.values(doc).find((f) => f.id === m.id).kind = 'index')) : () => {};
    const r = run();
    undoFigures();
    undo();
    assert.equal(r.status, 0, r.stderr.split('\n').filter((l) => !l.startsWith('freight:')).join('\n').slice(0, 2000));
  });
  // `at` of a price series: where it is quoted, copied from the `prices` lists of the assets. The expected places are read from the geojson files of the copy by the
  // test's own loop (no id typed); the two-way rule between the index and the assets is validate-infra.mjs, which validate-data.mjs runs as well.
  const placesListed = () => {
    const dir = path.join(data, 'infrastructure');
    const out = new Map();
    for (const name of fs.readdirSync(dir).filter((f) => f.endsWith('.geojson')).sort()) {
      for (const ft of JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8')).features) {
        for (const sid of ft.properties.prices ?? []) out.set(sid, [...(out.get(sid) ?? []), { t: ft.properties.type, id: ft.properties.id, n: ft.properties.name }]);
      }
    }
    return out;
  };
  const withAt = priceIndex.filter((m) => 'at' in m);
  ok('the places of the published index are those the assets list, and the published data passes', () => {
    const listed = placesListed();
    assert.ok(withAt.length && listed.size, 'no series with a place, or no asset with a price list');
    for (const m of priceIndex) assert.deepEqual(m.at ?? null, listed.get(m.id) ?? null, `${m.id}: at differs from what the assets list`);
    // a series that no asset lists has no `at`, an absent key and not an empty list; a quote of a commodity with no asset in sight is among them
    assert.ok(priceIndex.some((m) => !listed.has(m.id) && !('at' in m) && m.freq === 'D'), 'no daily series without a place');
    // the figures of a commodity do not carry it
    for (const f of Object.values(JSON.parse(fs.readFileSync(path.join(data, 'prices', 'figures.json'), 'utf8')))) assert.ok(!('at' in f), `${f.id}: a figure carries at`);
  });
  ok('an at that is not a non-empty list of places made of texts is refused', () => {
    const m = withAt[0];
    const bad = { 'an empty list': [], 'a text': 'Cushing', 'an entry without a name': [{ t: m.at[0].t, id: m.at[0].id }], 'an id that is a number': [{ ...m.at[0], id: 3 }], 'an entry that is a text': ['Cushing'], null: null };
    for (const [label, value] of Object.entries(bad)) kindFailsWith(m.id, (e) => (e.at = value), new RegExp(`prices/${m.id}: at must be a non-empty list of places`), label);
  });
  ok('more places than assets list the series is refused, and so is a place on a real-price twin or a hidden series', () => {
    const m = withAt[0];
    kindFailsWith(m.id, (e) => (e.at = [...e.at, ...e.at]), new RegExp(`prices/${m.id}: at names ${m.at.length * 2} place\\(s\\), the assets list the series ${m.at.length} time`), 'a place twice');
    const twin = priceIndex.find((x) => x.realOf);
    assert.ok(twin, 'no real-price twin in the index');
    kindFailsWith(twin.id, (e) => (e.at = m.at), new RegExp(`prices/${twin.id}: a real-price twin or a hidden series has no place`), 'a twin');
  });
  ok('a place the assets do not list, and a series an asset lists without a place, are refused (the two ways)', () => {
    const m = withAt[0];
    const other = priceIndex.find((x) => !('at' in x) && x.freq === m.freq && !x.realOf && !x.hidden);
    // `at` removed from a series an asset lists
    kindFailsWith(m.id, (e) => delete e.at, new RegExp(`${m.at[0].id} lists the price series "${m.id}", which has no "at"`), 'at removed');
    // an `at` on a series no asset lists: refused by the count here, and by the lists in validate-infra.mjs
    kindFailsWith(other.id, (e) => (e.at = m.at), new RegExp(`prices/${other.id}: at names 1 place\\(s\\), the assets list the series 0 time`), 'a place nobody lists');
  });
  // price-tools/units.json (written by hand with pipeline/prices/units.py): the groups against the price index, k, the factors. These sit before the test
  // that removes freight/port-traffic from the copy, after which the copy no longer passes.
  const unitsFile = 'price-tools/units.json';
  const failsWith = (change, pattern) => {
    const undo = edit(unitsFile, change);
    const r = run();
    undo();
    assert.equal(r.status, 1, `expected a refusal for ${pattern}`);
    assert.match(r.stderr, pattern);
  };
  ok('the units file of the copy passes, and the copy without it passes as well', () => {
    assert.ok(fs.existsSync(path.join(data, unitsFile)), 'the units file is not in the data folder');
    const moved = path.join(data, `${unitsFile}.moved`);
    fs.renameSync(path.join(data, unitsFile), moved);
    const r = run();
    fs.renameSync(moved, path.join(data, unitsFile));
    assert.equal(r.status, 0, r.stderr.split('\n').filter((l) => !l.startsWith('freight:')).join('\n').slice(0, 3000));
  });
  ok('a group that names a series the price index does not hold is refused', () => {
    failsWith((doc) => doc.groups[0].ids.push('no-such-series'), /group metals-t: the series no-such-series is not in prices\/index.json/);
  });
  ok('a group whose unit is not the unit of its series is refused', () => {
    failsWith((doc) => (doc.groups[0].from = 'USD/kg'), /group metals-t: the series \S+ is in USD\/t, the group converts from USD\/kg/);
  });
  ok('a hidden series, or one that is in two groups, is refused', () => {
    const hidden = priceIndex.find((m) => m.hidden && m.unit === 'USD/t (2010 dollars)');
    assert.ok(hidden, 'no hidden series to test with');
    const undo = edit(unitsFile, (doc) => {
      doc.groups[0].from = hidden.unit;
      doc.groups[0].ids = [hidden.id];
    });
    const r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, new RegExp(`the series ${hidden.id} is hidden`));
    failsWith((doc) => doc.groups[1].ids.push(doc.groups[0].ids[0]), /is also in the group metals-t/);
  });
  ok('a k that is not a positive finite number is refused', () => {
    for (const k of [0, -1, '2', null]) failsWith((doc) => (doc.groups[0].alts[0].k = k), /alternative lb: k .* is not a positive finite number/);
  });
  ok('an alternative that names a factor the file does not hold, or none, is refused', () => {
    failsWith((doc) => doc.groups[0].alts[0].by.push('no_such_factor'), /alternative lb: the factor no_such_factor is not in factors/);
    failsWith((doc) => (doc.groups[0].alts[0].by = []), /alternative lb: no factor named/);
  });
  ok('an alternative id that repeats in a group is refused', () => {
    failsWith((doc) => doc.groups.find((g) => g.alts.length > 1).alts.forEach((a) => (a.id = 'x')), /an alternative without an id, or an id used twice/);
  });
  ok('a factor without a page or a day read, a format that is not 1, are refused', () => {
    failsWith((doc) => delete Object.values(doc.factors)[0].page, /factor \S+ has no page/);
    failsWith((doc) => delete Object.values(doc.factors)[0].read, /factor \S+ has no day read/);
    failsWith((doc) => (Object.values(doc.factors)[0].v = 0), /factor \S+ has no positive value/);
    failsWith((doc) => (doc.format = 2), /format 2, expected 1/);
  });
  // price-tools/fx-monthly.json (written by pipeline/prices/fx.py from the ECB's file): the source, the months, the arrays. Same place, for the same reason.
  const fxFile = 'price-tools/fx-monthly.json';
  const fxFailsWith = (change, pattern) => {
    const undo = edit(fxFile, change);
    const r = run();
    undo();
    assert.equal(r.status, 1, `expected a refusal for ${pattern}`);
    assert.match(r.stderr, pattern);
  };
  ok('the rate file of the copy passes, and the copy without it passes as well', () => {
    assert.ok(fs.existsSync(path.join(data, fxFile)), 'the rate file is not in the data folder');
    const moved = path.join(data, `${fxFile}.moved`);
    fs.renameSync(path.join(data, fxFile), moved);
    const r = run();
    fs.renameSync(moved, path.join(data, fxFile));
    assert.equal(r.status, 0, r.stderr.split('\n').filter((l) => !l.startsWith('freight:')).join('\n').slice(0, 3000));
  });
  ok('a rate file with another source, base or first month is refused', () => {
    fxFailsWith((doc) => (doc.s = 'wb-pink'), /fx-monthly.json: s is "wb-pink", expected "ecb-fx"/);
    fxFailsWith((doc) => (doc.base = 'USD'), /base is "USD", expected "EUR"/);
    fxFailsWith((doc) => (doc.start = '2000-01'), /start is "2000-01", expected "1999-01"/);
    fxFailsWith((doc) => (doc.to = '1998-12'), /to is "1998-12", not a month from start on/);
  });
  ok('an array that is not one entry for each month, or a missing currency, is refused', () => {
    fxFailsWith((doc) => doc.ccy.JPY.pop(), /JPY has \d+ entries, \d+ months from 1999-01 to \d{4}-\d{2}/);
    fxFailsWith((doc) => doc.ccy.AUD.push(1.5), /AUD has \d+ entries/);
    fxFailsWith((doc) => delete doc.ccy.BRL, /no array for BRL/);
    fxFailsWith((doc) => (doc.ccy.KRW = doc.ccy.USD.slice()), /the currency KRW is not one of the six/);
  });
  ok('a rate that is not a positive number or null, a null in USD, a null after a first rate, are refused', () => {
    for (const bad of [0, -1.2, '1.1']) fxFailsWith((doc) => (doc.ccy.INR[doc.ccy.INR.length - 1] = bad), /INR month \d+ is .*, not a positive number or null/);
    fxFailsWith((doc) => (doc.ccy.USD[5] = null), /USD has no rate in month 5 \(a null\)/);
    fxFailsWith((doc) => (doc.ccy.JPY[7] = null), /JPY has no rate in month 7, after its first rate/);
    fxFailsWith((doc) => (doc.ccy.CNY = doc.ccy.CNY.map(() => null)), /CNY has no rate at all/);
  });
  ok('an asof that is not a day in a month after the last month is refused', () => {
    fxFailsWith((doc) => (doc.asof = `${doc.to}-15`), /asof "\d{4}-\d{2}-15" is not a day in a month after to/);
    fxFailsWith((doc) => (doc.asof = '2026-13-01'), /asof "2026-13-01" is not a day in a month after to/);
  });
  const geo =fs.readdirSync(path.join(data, 'infrastructure')).find((f) => f.endsWith('.geojson'));
  const findPoint = (doc) => doc.features.find((f) => f.geometry?.type === 'Point');
  // data/commodities/pace/<page>.json (pipeline/season/pace.py): the weekly inspections of a grain by marketing year. Written by the weekly job; the samples
  // below are made from the files of the copy, whatever they hold, so they stay true when the job rewrites them.
  const paceDir = path.join(data, 'commodities', 'pace');
  const paceFiles = () => fs.readdirSync(paceDir).filter((f) => f.endsWith('.json')).sort();
  const paceFailsWith = (change, pattern, name) => {
    const undo = edit(`commodities/pace/${name ?? paceFiles()[0]}`, change);
    const r = run();
    undo();
    assert.equal(r.status, 1, `expected a refusal for ${pattern}`);
    assert.match(r.stderr, pattern);
  };
  ok('the pace files of the copy pass, and the copy without them passes as well', () => {
    assert.ok(paceFiles().length > 0, 'no pace file in the data folder');
    const moved = `${paceDir}.moved`;
    fs.renameSync(paceDir, moved);
    const r = run();
    fs.renameSync(moved, paceDir);
    assert.equal(r.status, 0, r.stderr.split('\n').filter((l) => !l.startsWith('freight:')).join('\n').slice(0, 3000));
  });
  ok('a pace file whose id is not its name, or whose source is not in the registry, is refused', () => {
    paceFailsWith((doc) => (doc.id = 'barley'), /pace\/\S+\.json: id "barley" is not the file name/);
    paceFailsWith((doc) => (doc.s = 'no-such-source'), /pace\/\S+\.json: unknown source "no-such-source"/);
    paceFailsWith((doc) => (doc.u = 'Mt'), /u is "Mt", expected "kt"/);
  });
  ok('a through or a first week that is not a Thursday is refused', () => {
    const friday = (iso) => new Date(Date.parse(`${iso}T00:00:00Z`) + 86400000).toISOString().slice(0, 10);
    paceFailsWith((doc) => (doc.through = friday(doc.through)), /through "\d{4}-\d{2}-\d{2}" is not a Thursday/);
    paceFailsWith((doc) => (doc.my[0].first = friday(doc.my[0].first)), /first "\d{4}-\d{2}-\d{2}" is not a Thursday/);
    paceFailsWith((doc) => (doc.through = '2026-02-30'), /is not a Thursday/);
  });
  ok('a year whose code, label and first week do not agree is refused, and so is a first week that is not the first Thursday of its month', () => {
    paceFailsWith((doc) => (doc.my[0].k = '9900'), /the code "9900", the label and the first week do not name the same marketing year/);
    paceFailsWith((doc) => (doc.my[0].y = '1999/00'), /do not name the same marketing year/);
    paceFailsWith((doc) => {
      const t = new Date(Date.parse(`${doc.my[0].first}T00:00:00Z`) + 7 * 86400000).toISOString().slice(0, 10);
      doc.my[0].first = t;
    }, /is not the first Thursday of its month/);
  });
  ok('a week list with a week too many or too few, a negative week or a week with two decimals is refused', () => {
    paceFailsWith((doc) => doc.my[doc.my.length - 1].w.push(0), /\d+ weeks for the \d+ Thursdays from/);
    paceFailsWith((doc) => doc.my[doc.my.length - 1].w.pop(), /\d+ weeks for the \d+ Thursdays from/);
    paceFailsWith((doc) => (doc.my[0].w[2] = -0.1), /a week that is not a non-negative number/);
    paceFailsWith((doc) => (doc.my[0].w[2] = '12.0'), /a week that is not a non-negative number/);
    paceFailsWith((doc) => (doc.my[0].w[2] = 12.34), /a week with more than one decimal/);
    paceFailsWith((doc) => (doc.my[0].w = 'x'), /w is not a list/);
  });
  ok('a year marked done when through is before its last Thursday, or not done when it is after, is refused', () => {
    paceFailsWith((doc) => (doc.my[doc.my.length - 1].done = !doc.my[doc.my.length - 1].done), /done is (true|false), but through \d{4}-\d{2}-\d{2} (is|is not) on or after the last Thursday/);
    paceFailsWith((doc) => (doc.my[0].done = !doc.my[0].done), /done is (true|false), but through/);
  });
  ok('twelve shares that do not sum to 100, one too few, or one above 100, are refused', () => {
    const name = paceFiles().find((f) => JSON.parse(fs.readFileSync(path.join(paceDir, f), 'utf8')).months);
    assert.ok(name, 'no pace file with a months block');
    paceFailsWith((doc) => (doc.months.v[0] += 0.5), /the twelve shares of months\.v sum to \d+\.\d+, not 100/, name);
    paceFailsWith((doc) => doc.months.v.pop(), /months\.v must be twelve values in \[0, 100\]/, name);
    paceFailsWith((doc) => (doc.months.v[3] = 100.5), /months\.v must be twelve values in \[0, 100\]/, name);
    paceFailsWith((doc) => (doc.months.from = doc.months.to + 1), /months\.from and months\.to are not years in order/, name);
  });
  ok('a pace file with another through than the others is refused', () => {
    const files = paceFiles();
    assert.ok(files.length > 1, 'one pace file only');
    // the last Thursday a week later, with one more (zero) week in every year that is not done, so that only the difference between the files is refused
    paceFailsWith((doc) => {
      const through = new Date(Date.parse(`${doc.through}T00:00:00Z`) + 7 * 86400000).toISOString().slice(0, 10);
      doc.through = through;
      for (const y of doc.my) if (!y.done) y.w.push(0);
    }, /through is not the same in every file/, files[0]);
  });
  ok('a point with longitude and latitude swapped is refused', () => {
    const undo = edit(`infrastructure/${geo}`, (doc) => {
      const f = findPoint(doc);
      f.geometry.coordinates = [10, 120];
    });
    const r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /coordinates \[10, 120\] are not a longitude and a latitude/);
  });
  ok('a share above 1 is refused', () => {
    const lane = fs.readdirSync(path.join(data, 'freight', 'lanes'))[0];
    const undo = edit(`freight/lanes/${lane}`, (doc) => {
      const visit = (o) => {
        if (Array.isArray(o)) return o.some(visit);
        if (!o || typeof o !== 'object') return false;
        if (typeof o.share === 'number') {
          o.share = 7;
          return true;
        }
        return Object.values(o).some(visit);
      };
      assert.ok(visit(doc), 'no share in the lane file');
    });
    const r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /share 7 is not between 0 and 1/);
  });
  ok('a figure dated in year 20240 is refused', () => {
    const undo = edit('commodities/copper.json', (doc) => {
      const visit = (o) => {
        if (Array.isArray(o)) return o.some(visit);
        if (!o || typeof o !== 'object') return false;
        if (typeof o.y === 'number' && typeof o.s === 'string') {
          o.y = 20240;
          return true;
        }
        return Object.values(o).some(visit);
      };
      assert.ok(visit(doc), 'no dated figure in copper.json');
    });
    const r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /year 20240 is not plausible/);
  });
  ok('an unknown country code is refused', () => {
    const undo = edit('commodities/copper.json', (doc) => {
      const visit = (o) => {
        if (Array.isArray(o)) return o.some(visit);
        if (!o || typeof o !== 'object') return false;
        if (typeof o.c === 'string' && /^[A-Z]{3}$/.test(o.c)) {
          o.c = 'XQZ';
          return true;
        }
        return Object.values(o).some(visit);
      };
      assert.ok(visit(doc), 'no country code in copper.json');
    });
    const r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /country code "XQZ" is not in countries\/index.json or places.json/);
  });
  // the coverage file: the walker that reads every `s` as a source id runs on it too, and its shape is checked
  const firstReason = (doc) => Object.keys(doc.reasons)[0];
  ok('the built coverage file passes, and the walker that reads every `s` as a source id does read it', () => {
    assert.equal(run().status, 0);
    const undo = edit('coverage.json', (doc) => {
      doc.reasons[firstReason(doc)].s = 'na';
    });
    const r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /coverage\.json: unknown source "na" at \$\.reasons\.[a-z-]+/);
  });
  ok('a coverage file with a reason that has no state, or a state that is not one, is refused', () => {
    const undo = edit('coverage.json', (doc) => {
      doc.reasons[firstReason(doc)].st = 'missing';
    });
    const r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /coverage\.json: reason [a-z-]+ needs a state \(na or nofree\) and a text/);
  });
  ok('a cell that names a reason that does not exist, or a state that does not match its reason, is refused', () => {
    let undo = edit('coverage.json', (doc) => {
      const cells = doc.pages.find((p) => Object.values(p.cells).some((c) => c.startsWith('na:'))).cells;
      const b = Object.keys(cells).find((k) => cells[k].startsWith('na:'));
      cells[b] = 'na:no-such-reason';
    });
    let r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /names the reason "no-such-reason", which does not exist/);
    undo = edit('coverage.json', (doc) => {
      const cells = doc.pages.find((p) => Object.values(p.cells).some((c) => c.startsWith('na:'))).cells;
      const b = Object.keys(cells).find((k) => cells[k].startsWith('na:'));
      cells[b] = cells[b].replace('na:', 'nf:');
    });
    r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /is nf: but the reason "[a-z-]+" is na/);
  });
  ok('a page of the index without a row, a row of no page and a cell that is not a state are refused', () => {
    let undo = edit('coverage.json', (doc) => {
      doc.pages.pop();
    });
    let r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /coverage\.json: page [a-z-]+ has no row/);
    undo = edit('coverage.json', (doc) => {
      doc.pages.push({ id: 'unobtainium', cells: {} });
    });
    r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /row "unobtainium" is not a page of commodities\/index\.json/);
    undo = edit('coverage.json', (doc) => {
      doc.pages[0].cells.production = 'yes';
    });
    r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /production is "yes", not p, m, na:<reason> or nf:<reason>/);
  });
  ok('what the cells say about the data is not this check\'s business: a page that lost a block still passes (the guard decides, and can be overridden)', () => {
    const undo = edit('coverage.json', (doc) => {
      const row = doc.pages.find((p) => p.cells.price === 'p');
      row.cells.price = 'm';
      doc.work[row.id] = [...(doc.work[row.id] ?? []), 'price'];
    });
    const r = run();
    undo();
    assert.equal(r.status, 0, r.stderr.slice(0, 1000));
  });
  // the yearly volumes of a weekly PortWatch file (annual.vol): the weekly job rewrites them every week
  ok('a weekly PortWatch file without annual.vol, with a list of the wrong length or with a total that is not annual.mt is refused', () => {
    const rel = 'freight/portwatch/hormuz.json';
    const cases = [
      [(d) => delete d.annual.vol, /hormuz\.json: annual\.vol missing/],
      [(d) => d.annual.vol.dry.pop(), /annual\.vol missing, or a list that is not one number for each of the \d+ years/],
      [(d) => (d.annual.vol.total[0] += 0.5), /annual\.vol\.total \(.*\) and annual\.mt \(.*\) differ in \d{4}/],
      [(d) => {
        d.annual.vol.total[0] += 40;
        d.annual.mt[0] += 40;
      }, /the four vessel types add up to/],
    ];
    for (const [mutate, expected] of cases) {
      const undo = edit(rel, (doc) => mutate(doc));
      const r = run();
      undo();
      assert.equal(r.status, 1, String(expected));
      assert.match(r.stderr, expected);
    }
    assert.equal(run().status, 0);
  });
  // the year of a figure and the note of an atlas figure: the defects of the ninth release (a year that says nothing, an estimate with no method)
  /** The first `n` objects that have a source id and a value and satisfy `pred`, found in the document `doc` (a mutation is applied to them). */
  const figuresIn = (doc, pred, n = 1) => {
    const found = [];
    const visit = (o) => {
      if (found.length >= n) return;
      if (Array.isArray(o)) return o.forEach(visit);
      if (!o || typeof o !== 'object') return;
      if (typeof o.s === 'string' && 'v' in o && pred(o)) {
        found.push(o);
        return;
      }
      Object.values(o).forEach(visit);
    };
    visit(doc);
    assert.equal(found.length, n, 'the file has fewer such figures than the case needs');
    return found;
  };
  /** One run of the validator with the first figures of `rel` that satisfy `pred` changed, one change for each: `mutate(figure, i)`. */
  const withFigures = (rel, pred, n, mutate) => {
    const undo = edit(rel, (doc) => figuresIn(doc, pred, n).forEach(mutate));
    const r = run();
    undo();
    return r;
  };
  const dated = (o) => typeof o.y === 'number';
  // a text year of the chokepoint shares that no other rule holds to a form (the rows of the EIA's table must carry a quarter)
  const textYear = (o) => typeof o.y === 'string' && !o.y.startsWith('28 days') && o.s === 'eia-chokepoints';
  ok('a figure whose year is a text that names no year (undated, n/a, empty), is null or is not a text or a number is refused', () => {
    const bad = ['undated', 'n/a', '', 'unknown', null, true, ['2024'], { y: 2024 }];
    const r = withFigures('commodities/copper.json', dated, bad.length, (f, i) => (f.y = bad[i]));
    assert.equal(r.status, 1);
    for (const y of ['undated', 'n/a', '', 'unknown']) assert.match(r.stderr, new RegExp(`commodities/copper\\.json: figure with a year that names no year: "${y}" at`), JSON.stringify(y));
    for (const what of ['null', 'boolean', 'object']) assert.match(r.stderr, new RegExp(`figure with a year that is ${what} at`), what);
    assert.equal((r.stderr.match(/commodities\/copper\.json: figure with a year/g) ?? []).length, bad.length, 'one finding for each figure');
    // a figure with no year at all is still refused, with its own message
    const none = withFigures('commodities/copper.json', dated, 1, (f) => delete f.y);
    assert.equal(none.status, 1);
    assert.match(none.stderr, /figure without year/);
  });
  ok('a figure whose year is a text that holds a year, a quarter, a half, a fiscal year or "28 days to <date>" passes', () => {
    const good = ['2024', '2024/25', '2026/27 forecast', '2Q26', '4Q25', '1H25', '2H24', 'FY25', 'FY2025', '28 days to 2026-11-22', '2005–2024'];
    const r = withFigures('freight/chokepoints.json', textYear, good.length, (f, i) => (f.y = good[i]));
    assert.equal(r.status, 0, r.stderr.slice(-600));
  });
  ok('a year of more than four digits, or of three, or a quarter or a half that does not exist, is not a year', () => {
    const bad = ['20240', '202', 'Q2', '5Q26', '3H25'];
    const r = withFigures('freight/chokepoints.json', textYear, bad.length, (f, i) => (f.y = bad[i]));
    assert.equal(r.status, 1);
    assert.equal((r.stderr.match(/chokepoints\.json: figure with a year that names no year/g) ?? []).length, bad.length);
  });
  ok('a figure of the atlas with no note (n) and no basis is refused; with a basis alone, or a note alone, it passes', () => {
    const atlas = (o) => o.s === 'atlas' && typeof o.n === 'string' && o.basis === undefined;
    let r = withFigures('freight/routes.json', atlas, 1, (f) => delete f.n);
    assert.equal(r.status, 1);
    assert.match(r.stderr, /freight\/routes\.json: figure of the atlas without a note \(n\) or a basis at/);
    r = withFigures('freight/routes.json', atlas, 1, (f) => (f.n = '   '));
    assert.equal(r.status, 1, 'a note of blanks is no note');
    r = withFigures('freight/routes.json', atlas, 2, (f, i) => {
      if (i === 0) {
        delete f.n;
        f.basis = 'concentrate, gross weight';
      } else f.basis = 'what it counts';
    });
    assert.equal(r.status, 0, r.stderr.slice(0, 300));
    // a figure of another source needs no note: the real files hold such figures and pass
    assert.equal(figuresIn(JSON.parse(fs.readFileSync(path.join(data, 'commodities/copper.json'), 'utf8')), (o) => o.s !== 'atlas' && o.n === undefined, 1).length, 1);
    assert.equal(run().status, 0);
  });
  // the registry: the dates and the version of an entry
  const registryEdit = (mutate) => {
    const undo = edit('sources.json', (reg) => mutate(reg));
    const r = run();
    undo();
    return r;
  };
  const entriesWith = (reg, key, n = 1) => {
    const e = reg.filter((x) => key in x);
    assert.ok(e.length >= n, `fewer than ${n} registry entries with ${key}`);
    return e.slice(0, n);
  };
  ok('a registry date that is not a real ISO day is refused: 15/03/2026, 2026-3-5, 2026-02-30, a month, a time, a number', () => {
    const bad = ['15/03/2026', '2026-3-5', '2026-02-30', '2026-13-01', '2026-03', '2026', '2026-03-15T10:00:00Z', '15 March 2026', 20260315, null, ''];
    // one run for the whole list: the registry gets an entry for each bad value
    const r = registryEdit((reg) => {
      const model = entriesWith(reg, 'released')[0];
      bad.forEach((b, i) => reg.push({ ...model, id: `sample-${i}`, released: b }));
    });
    assert.equal(r.status, 1);
    for (let i = 0; i < bad.length; i++) assert.match(r.stderr, new RegExp(`sources\\.json: sample-${i} has released ${JSON.stringify(bad[i]).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}, which is not an ISO day`), JSON.stringify(bad[i]));
    const p = registryEdit((reg) => (entriesWith(reg, 'pageUpdated')[0].pageUpdated = '03/03/2026'));
    assert.equal(p.status, 1);
    assert.match(p.stderr, /sources\.json: eia-chokepoints has pageUpdated "03\/03\/2026", which is not an ISO day/);
    const q = registryEdit((reg) => (entriesWith(reg, 'released')[0].released = '15/03/2026'));
    assert.equal(q.status, 1);
    assert.match(q.stderr, /sources\.json: eurostat-searoute has released "15\/03\/2026", which is not an ISO day/);
  });
  ok('a registry entry may carry a `published` day, and refuses one that is not a day', () => {
    let r = registryEdit((reg) => (reg[0].published = '2014-09-17'));
    assert.equal(r.status, 0, r.stderr.slice(0, 300));
    r = registryEdit((reg) => (reg[0].published = '17 September 2014'));
    assert.equal(r.status, 1);
    assert.match(r.stderr, /has published "17 September 2014", which is not an ISO day/);
  });
  ok('a registry entry may carry a citation, and refuses an empty one or one that is not a text', () => {
    let r = registryEdit((reg) => (reg[0].cite = 'Source: U.S. Energy Information Administration (Mar 2026)'));
    assert.equal(r.status, 0, r.stderr.slice(0, 300));
    const bad = ['', '   ', 5, null, ['Source: x']];
    r = registryEdit((reg) => bad.forEach((b, i) => reg.push({ ...reg[0], id: `sample-${i}`, cite: b })));
    assert.equal(r.status, 1);
    assert.equal((r.stderr.match(/has a cite that is not a text/g) ?? []).length, bad.length);
    assert.equal(run().status, 0, 'the real registry passes');
  });
  ok('a registry version must be a text that says something; a new version and a new day pass', () => {
    const bad = ['', '  ', 1.6, null, ['1.6.0']];
    const r = registryEdit((reg) => {
      const model = entriesWith(reg, 'version')[0];
      bad.forEach((b, i) => reg.push({ ...model, id: `sample-${i}`, version: b }));
    });
    assert.equal(r.status, 1);
    assert.equal((r.stderr.match(/has a version that is not a text/g) ?? []).length, bad.length);
    const good = registryEdit((reg) => {
      entriesWith(reg, 'version')[0].version = '2.0.0-rc.1';
      entriesWith(reg, 'released')[0].released = '2027-01-31';
    });
    assert.equal(good.status, 0, good.stderr.slice(0, 300));
  });
  // data/commodities/products/<id>.json (the table "Products by country"): a passing file, then one mutated file for each rule of checkProducts (before the cases that remove freight/port-traffic from the copy)
  const productsDir = path.join(data, 'commodities', 'products');
  const productsRel = `commodities/products/${fs.readdirSync(productsDir).filter((f) => f.endsWith('.json'))[0]}`;
  const productsFails = (change, pattern) => {
    const undo = edit(productsRel, change);
    const r = run();
    undo();
    assert.equal(r.status, 1, `expected a refusal for ${pattern}`);
    assert.match(r.stderr, pattern);
  };
  ok('a products file that adds up passes, also with a product that has no figure when the rest adds up to the total', () => {
    const undo = edit(productsRel, (doc) => {
      const v = doc.demand.rows[3].v;
      v.total = Math.round((v.total - v.lpg) * 10) / 10; // the product is dropped and the total follows: the rest still adds up
      v.lpg = null;
      doc.demand.rows.sort((a, b) => b.v.total - a.v.total);
    });
    const r = run();
    undo();
    assert.equal(r.status, 0, r.stderr.split('\n').filter((l) => !l.startsWith('freight:')).join('\n').slice(0, 3000));
  });
  ok('a row whose products do not add up to its total within 0.5% is refused, the row and the world alike (mutation: the check removed)', () => {
    productsFails((doc) => (doc.demand.rows[2].v.gasoil += doc.demand.rows[2].v.total * 0.02), /demand [A-Z]{3}: the products do not add up to the total within 0.5%/);
    productsFails((doc) => (doc.demand.world.gasoline += doc.demand.world.total * 0.02), /demand world: the products do not add up to the total within 0.5%/);
    productsFails((doc) => (doc.demand.rows[2].v.jet = null), /demand [A-Z]{3}: the products do not add up to the total within 0.5%/);
  });
  ok("a world row that is the sum of the rows is refused: the world is the source's own figure", () => {
    productsFails((doc) => {
      for (const k of doc.demand.cols) doc.demand.world[k] = Math.round(doc.demand.rows.reduce((s, r) => s + r.v[k], 0) * 10) / 10;
    }, /demand world: the total is the sum of the rows, not the source's own figure/);
    productsFails((doc) => {
      for (const k of doc.demand.cols) doc.demand.world[k] = Math.round(doc.demand.rows[0].v[k] * 10) / 10;
    }, /demand world: the total is below the sum of its rows/);
  });
  ok('rows that are not sorted by total, a country twice, a code that is not a country, a negative or non-numeric figure are refused', () => {
    productsFails((doc) => doc.demand.rows.reverse(), /rows not sorted by total, largest first/);
    productsFails((doc) => (doc.demand.rows[1].c = doc.demand.rows[0].c), /listed twice/);
    productsFails((doc) => (doc.demand.rows[0].c = 'ZZZ'), /ZZZ: not a country of the index/);
    productsFails((doc) => (doc.demand.rows[0].v.lpg = -1), /lpg is -1, a figure of at least 0 or null/);
    productsFails((doc) => (doc.demand.rows[0].v.other = 'x'), /other is x, a figure of at least 0 or null/);
    productsFails((doc) => (doc.demand.world.fueloil = -5), /demand world: fueloil is -5/);
  });
  ok('a products file with another id, an unknown source, no year, another unit or a column that is no product is refused', () => {
    productsFails((doc) => (doc.id = 'lpg'), /products\/.+\.json: id lpg/);
    productsFails((doc) => (doc.demand.s = 'nowhere'), /demand: unknown source "nowhere"/);
    productsFails((doc) => (doc.demand.y = '2025'), /demand: y 2025 is not a year/);
    productsFails((doc) => (doc.demand.u = 'Mt'), /the unit is Mt, expected kb\/d/);
    productsFails((doc) => (doc.products = doc.products.filter((p) => p.k !== 'lpg')), /cols must be products of the file and the total/); // a column with no product behind it
    productsFails((doc) => doc.products.push(doc.products[0]), /products must be a list of distinct keys/);
  });
  ok('a note on a row of the products table is accepted on a column and refused on anything else', () => {
    const undo = edit(productsRel, (doc) => (doc.demand.rows[0].n = { jet: 'a note of the test' }));
    const r = run();
    undo();
    assert.equal(r.status, 0, r.stderr.split('\n').filter((l) => !l.startsWith('freight:')).join('\n').slice(0, 3000));
    productsFails((doc) => (doc.demand.rows[0].n = { naphtha: 'a note of the test' }), /demand [A-Z]{3}: a note on naphtha, which must be a column of the table with a text/);
    productsFails((doc) => (doc.demand.rows[1].n = { jet: '' }), /demand [A-Z]{3}: a note on jet, which must be a column of the table with a text/);
  });
  ok('a world total taken from a source names a source of the registry; worldSum is true or absent', () => {
    const rel = 'commodities/steel.json';
    const fails = (change, pattern) => {
      const undo = edit(rel, change);
      const r = run();
      undo();
      assert.equal(r.status, 1, `expected a refusal for ${pattern}`);
      assert.match(r.stderr, pattern);
    };
    fails((doc) => (doc.consumption.worldSrc = 'nowhere'), /steel\.json consumption: worldSrc "nowhere" is a source of the registry/);
    fails((doc) => (doc.consumption.worldSum = 'yes'), /steel\.json consumption: worldSum is true or absent/);
    fails((doc) => ((doc.consumption.worldSum = true), delete doc.consumption.worldSrc), /steel\.json consumption: worldSum is true or absent, on a table with worldSrc/);
  });
  ok('a cargo counted twice: the year of a table is its own and that of its warning; what is counted once is below the line of a country that has the note; the sentence on a pair is a text', () => {
    const fails = (rel, change, pattern) => {
      const undo = edit(rel, change);
      const r = run();
      undo();
      assert.equal(r.status, 1, `expected a refusal for ${pattern}`);
      assert.match(r.stderr, pattern);
    };
    const twice = Object.values(JSON.parse(fs.readFileSync(path.join(data, 'freight/caveats.json'), 'utf8'))).find((e) => e.kind === 'counted-twice' && e.group === 'sulphur');
    if (!twice) return; // a customs file whose latest year was not read at UN Comtrade holds none
    fails('commodities/sulphur.json', (doc) => (doc.imports.twice -= 1), /sulphur\.json imports: twice must be the year of the table, with a caveat about that year/);
    fails('commodities/sulphur.json', (doc) => delete doc.exports.caveatYears, /sulphur\.json exports: twice must be the year of the table, with a caveat about that year/);
    const own = `countries/profiles/${twice.d}.json`;
    const line = (doc) => doc.imports.find((x) => x.k === 'sulphur' && x.once);
    const once = /imports sulphur: once must hold a tonnage or a value below that of the line, on the page of a country that has the note \(twice\)/;
    fails(own, (doc) => (line(doc).once.v = line(doc).v + 1), once);
    fails(own, (doc) => (line(doc).once = {}), once);
    fails(own, (doc) => delete doc.twice, once);
    // the note itself: with the entries of freight/caveats.json, for their year, with a row for each cargo and its four tonnages
    const missing = (doc) => {
      delete doc.twice;
      for (const side of ['exports', 'imports']) for (const x of doc[side]) delete x.once;
    };
    fails(own, missing, new RegExp(`${twice.d}\\.json: twice goes with a country that freight/caveats\\.json names for a cargo counted twice, and with no other`));
    fails(own, (doc) => ((doc.twice.notes = null), doc.twice.rows.pop(), delete doc.twice.rows[0].declared), /^(?=[^]*twice must have its text, its notes, the day it was read and the year of the entries)(?=[^]*the rows of twice are not the cargoes of freight\/caveats\.json)(?=[^]*a row has its name, its page and four tonnages)/);
    fails(own, (doc) => ((doc.twice.y -= 1), delete doc.twice.rows), /^(?=[^]*twice must have its text, its notes, the day it was read and the year of the entries)(?=[^]*the rows of twice are not the cargoes)/);
    // the series by year: the year of the table that says so is among those of its `twice`, a list of year indexes
    fails('commodities/history/sulphur.json', (doc) => (delete doc.t.imports.twice, (doc.t.exports.twice = [99])), /^(?=[^]*exports: twice must be a list of year indexes)(?=[^]*imports: the table holds a cargo twice in \d{4}, and its series does not say so)/);
    const seller = Object.keys(twice.pairs).find((c) => twice.pairs[c].said);
    fails(`countries/profiles/${seller}.json`, (doc) => (doc.exports.find((x) => x.k === 'sulphur').pair = ''), /exports sulphur: pair must be a sentence, on a line of the exports or of the imports/);
  });
  ok('the passages that a country page names without a share: an empty list, a passage that is not one of the atlas, one named twice and one that already has its share are refused', () => {
    const profiles = path.join(data, 'countries/profiles');
    const at = (doc) => ['exports', 'imports'].flatMap((s) => doc.freight?.[s] ?? []).find((x) => x.viaMay && x.via?.length);
    const name = fs.readdirSync(profiles).find((f) => at(JSON.parse(fs.readFileSync(path.join(profiles, f), 'utf8'))));
    if (!name) return; // no figure of the passage pages is capped: every passage has its two shares
    const fails = (change, pattern) => {
      const undo = edit(`countries/profiles/${name}`, change);
      const r = run();
      undo();
      assert.equal(r.status, 1, `expected a refusal for ${pattern}`);
      assert.match(r.stderr, pattern);
    };
    fails((doc) => (at(doc).viaMay = []), /freight (?:exports|imports) [\w-]+: viaMay is empty/);
    fails((doc) => (at(doc).viaMay = ['no-such-passage', at(doc).via[0].id]), new RegExp(`^(?=[^]*viaMay no-such-passage)(?=[^]*viaMay ${at(JSON.parse(fs.readFileSync(path.join(profiles, name), 'utf8'))).via[0].id})`));
    fails((doc) => at(doc).viaMay.push(at(doc).viaMay[0]), /freight (?:exports|imports) [\w-]+: viaMay [a-z-]+/);
  });
  ok('a products file of a page that has no commodity file is refused', () => {
    const stray = path.join(productsDir, 'no-such-page.json');
    fs.writeFileSync(stray, JSON.stringify({ id: 'no-such-page', grouping: 'Atlas grouping', products: [] }));
    const r = run();
    fs.rmSync(stray);
    assert.equal(r.status, 1);
    assert.match(r.stderr, /products\/no-such-page.json: no commodity file no-such-page.json/);
  });
  ok('a products file without its demand block, with under 10 rows, a row without a total, or without its series, note or world total is refused', () => {
    productsFails((doc) => delete doc.demand, /products\/refined-products.json: no demand block/);
    productsFails((doc) => (doc.demand.rows = []), /demand: 0 rows, under 10/);
    productsFails((doc) => (doc.demand.rows = doc.demand.rows.slice(0, 9)), /demand: 9 rows, under 10/);
    productsFails((doc) => (doc.demand.rows[5].v.total = null), /demand [A-Z]{3}: no total/);
    productsFails((doc) => delete doc.demand.series, /demand: series holds no list for gasoline/);
    productsFails((doc) => (doc.demand.series.jet = []), /demand: series holds no list for jet/);
    productsFails((doc) => delete doc.demand.n, /demand: no note/);
    productsFails((doc) => (doc.demand.n = ' '), /demand: no note/);
    productsFails((doc) => (doc.demand.world.total = null), /demand world: the total is not a positive number/);
  });
  // a reserves or capacity table has no floor of rows of its own in the guard when it is short, and the guard can be off: emptied, the validator refuses it.
  // None of these three tables has a series by year or folded rows, so only the two rules on the table itself can refuse the cases.
  const tableFails = (rel, change, pattern) => {
    const undo = edit(rel, change);
    const r = run();
    undo();
    assert.equal(r.status, 1, `expected a refusal for ${pattern}`);
    assert.match(r.stderr, pattern);
  };
  ok('a reserves or capacity table with no row, or without a world total above 0, is refused', () => {
    tableFails('commodities/crude-oil.json', (doc) => (doc.reserves.rows = []), /commodities\/crude-oil.json reserves: no row/);
    tableFails('commodities/crude-oil.json', (doc) => delete doc.reserves.world, /commodities\/crude-oil.json reserves: the world total is not a positive number/);
    tableFails(
      'commodities/lng.json',
      (doc) => {
        const t = doc.extra.find((x) => x.key === 'lng-liquefaction-operating-capacity').table;
        t.rows = [];
        t.world = 0;
      },
      /commodities\/lng.json lng-liquefaction-operating-capacity: no row[\s\S]*lng-liquefaction-operating-capacity: the world total is not a positive number/,
    );
  });
  // data/commodities/coal/blocks.json (the coal blocks of the two coal pages): a passing file, then one mutated file for each rule of checkCoalBlocks
  const coalRel = 'commodities/coal/blocks.json';
  const coalRun = (change) => {
    const undo = edit(coalRel, change);
    const r = run();
    undo();
    return r;
  };
  const coalFails = (change, pattern) => {
    const r = coalRun(change);
    assert.equal(r.status, 1, `expected a refusal for ${pattern}`);
    assert.match(r.stderr, pattern);
  };
  ok('the coal blocks pass as built, also with a missing kind (null), a thermal figure clamped to 0 and a rank row that explains its sum', () => {
    const r = coalRun((doc) => {
      doc.pairs.groups[1].rows[0].met = null; // a kind the source has no row for
      const row = doc.types.rows[3];
      row.thermal = 0;
      row.met = row.all + 1; // the exporter reports more metallurgical coal than all coal: the thermal figure is clamped to 0
      row.share = 1; // a share is at most 1
      doc.rank.rows[1].subbituminous = (doc.rank.rows[1].subbituminous ?? 0) + doc.rank.rows[1].all * 0.05;
      doc.rank.rows[1].n = 'the ranks add up to more than the production';
    });
    assert.equal(r.status, 0, r.stderr.split('\n').filter((l) => !l.startsWith('freight:')).join('\n').slice(0, 3000));
  });
  ok('a block with an unknown source, a year that is no year, or a year that is not the one `inputs` gives is refused', () => {
    coalFails((doc) => (doc.types.s = 'nowhere'), /coal\/blocks.json types: unknown source "nowhere"/);
    coalFails((doc) => (doc.rank.s = 'nowhere'), /coal\/blocks.json rank: unknown source "nowhere"/);
    coalFails((doc) => (doc.pairs.groups[0].s = 'nowhere'), /pairs aus: unknown source "nowhere"/);
    coalFails((doc) => (doc.grades.s = 'nowhere'), /grades: unknown source "nowhere"/);
    coalFails((doc) => (doc.types.y = '2025'), /types: y 2025 is not a year/);
    coalFails((doc) => (doc.inputs.customs = 'x'), /inputs: customs x is not a year/);
    coalFails((doc) => (doc.types.y -= 1), /types: y \d+ is not the year \d+ that inputs gives/);
    coalFails((doc) => (doc.pairs.groups[0].y -= 1), /pairs aus: y \d+ is not the year \d+ that inputs gives/);
    coalFails((doc) => (doc.ports.groups[0].y -= 1), /ports qld: y \d+ is not the year \d+ that inputs gives/);
    coalFails((doc) => (doc.id = 'thermal-coal'), /coal\/blocks.json: id thermal-coal/);
  });
  ok('by type: thermal and metallurgical coal that do not add up to the coal, a wrong share, unsorted rows, a country twice, an unknown country, a negative figure are refused', () => {
    coalFails((doc) => (doc.types.rows[2].thermal += 5), /types [A-Z]{3}: thermal and metallurgical coal do not add up to the coal of the row/);
    coalFails((doc) => (doc.types.rows[2].share = 0.9), /types [A-Z]{3}: share 0.9 is not metallurgical coal over all coal/);
    coalFails((doc) => doc.types.rows.reverse(), /types: rows not sorted, largest first/);
    coalFails((doc) => (doc.types.rows[1].c = doc.types.rows[0].c), /types [A-Z]{3}: listed twice/);
    coalFails((doc) => (doc.types.rows[0].c = 'ZZZ'), /types ZZZ: not a country of the index/);
    coalFails((doc) => (doc.types.rows[0].met = -1), /types [A-Z]{3}: met is -1, a figure of at least 0/);
    coalFails((doc) => (doc.types.world.all = null), /types world: all is null/);
  });
  ok('by pair: two groups of one source, a key "total", a row with no figure, a destination under the floor, unsorted rows, a check that counts the wrong number of markets are refused', () => {
    coalFails((doc) => (doc.pairs.groups[2].s = doc.pairs.groups[1].s), /pairs: the groups must come from distinct sources/);
    coalFails((doc) => (doc.pairs.groups[0].total = 123), /pairs: a key "total": the three groups are three sources and are not added/);
    coalFails((doc) => (doc.pairs.groups[1].rows[0].total = 1), /pairs: a key "total"/);
    coalFails((doc) => ((doc.pairs.groups[1].rows[0].met = null), (doc.pairs.groups[1].rows[0].thermal = null)), /pairs us [A-Z]{3}: no figure of either kind/);
    coalFails((doc) => doc.pairs.groups[1].rows.push({ d: 'FRA', met: 0.1, thermal: 0.2 }), /pairs us FRA: below the 0.5 Mt a destination needs to be listed/);
    coalFails((doc) => doc.pairs.groups[2].rows.reverse(), /pairs qld: rows not sorted, largest first/);
    coalFails((doc) => (doc.pairs.groups[0].check.of = 4), /pairs aus: the check counts \d+ of 4 markets, the group lists 5/);
    coalFails((doc) => (doc.pairs.groups[0].check.within = 6), /pairs aus: the check counts 6 of 5 markets/);
    coalFails((doc) => (doc.pairs.groups[1].rows[0].d = 'ZZZ'), /pairs us ZZZ: not a country of the index/);
  });
  ok('by port: a row whose kinds do not add up, the other districts not last, a negative figure, an address that is not https are refused', () => {
    coalFails((doc) => (doc.ports.groups[0].rows[0].all += 3), /ports qld Gladstone Port: thermal and metallurgical coal do not add up to the coal of the row/);
    coalFails((doc) => doc.ports.groups[1].rows.reverse(), /ports us: (rows not sorted|the row of the other districts is one, and the last)/);
    coalFails((doc) => (doc.ports.groups[0].rows[0].thermal = -2), /ports qld Gladstone Port: thermal is -2/);
    coalFails((doc) => (doc.ports.nsw.url = 'http://example.org'), /ports: nsw needs its sentence, an https address and a label/);
    coalFails((doc) => delete doc.ports.groups[1].rows.find((r) => r.other).count, /the other districts need their count/);
  });
  ok('by rank: ranks that do not add up to the production within 0.5%, a different list of ranks, a country twice are refused', () => {
    coalFails((doc) => (doc.rank.rows[2].bituminous = (doc.rank.rows[2].bituminous ?? 0) + doc.rank.rows[2].all * 0.05), /rank [A-Z]{3}: the ranks do not add up to the production within 0.5%/);
    coalFails((doc) => doc.rank.ranks.pop(), /rank: ranks \[/);
    coalFails((doc) => (doc.rank.rows[1].c = doc.rank.rows[0].c), /rank [A-Z]{3}: listed twice/);
    coalFails((doc) => doc.rank.rows.reverse(), /rank: rows not sorted, largest first/);
  });
  // the weekly port traffic folder: the cases build their own folder in the copy, from the PortWatch ids of its port assets
  const ptDir = path.join(data, 'freight', 'port-traffic');
  const ptIds = [...new Set(JSON.parse(fs.readFileSync(path.join(data, 'infrastructure', 'ports.geojson'), 'utf8')).features.map((f) => f.properties.portwatch).filter(Boolean))].sort();
  const TYPES = ['tanker', 'dry', 'container', 'other'];
  const portDoc = (id, weeks = 60) => {
    const block = (k) => Object.fromEntries(TYPES.map((t, j) => [t, Array.from({ length: weeks }, (_, i) => (k === 'calls' ? (i + j) % 7 : ((i * 3 + j) % 11)))]));
    const end = new Date(Date.UTC(2025, 0, 6) + (7 * weeks - 1) * 86_400_000).toISOString().slice(0, 10);
    return { id, name: `Port ${id}`, s: 'portwatch-port-traffic', y: end, start: '2025-01-06', step: 'week', u: 'kt', dp: 3, calls: block('calls'), exports: block('exports'), imports: block('imports') };
  };
  /** The folder: a file for each id of `have`, index.json with `none` and `pending`; `extra` is run on it afterwards. */
  const setPortTraffic = ({ have, none = [], pending = [], index = {}, extra } = {}) => {
    fs.rmSync(ptDir, { recursive: true, force: true });
    fs.mkdirSync(ptDir, { recursive: true });
    for (const id of have) fs.writeFileSync(path.join(ptDir, `${id}.json`), JSON.stringify(portDoc(id)));
    fs.writeFileSync(path.join(ptDir, 'index.json'), JSON.stringify({ checked: '2026-11-25', none, pending, ...index }));
    if (extra) extra();
  };
  const refused = (what) => {
    const r = run();
    assert.equal(r.status, 1, `${what}: the validator accepted it`);
    return r.stderr;
  };
  ok('the port traffic folder: a file for an id, an id in none and an id in pending each pass; the folder may be complete', () => {
    assert.ok(ptIds.length >= 3, 'the port assets carry fewer than three PortWatch ids');
    setPortTraffic({ have: [ptIds[0]], none: [ptIds[1]], pending: ptIds.slice(2) });
    const r = run();
    assert.equal(r.status, 0, r.stderr.slice(0, 1000));
    assert.match(r.stderr, /port traffic: \d+ of \d+ ports not read yet/);
    setPortTraffic({ have: ptIds.slice(1), none: [ptIds[0]] });
    assert.equal(run().status, 0);
    fs.writeFileSync(path.join(ptDir, 'index.json'), JSON.stringify({ checked: '2026-11-25', none: [ptIds[0]] }));
    assert.equal(run().status, 0, 'pending may be left out of a finished load');
  });
  ok('the port traffic folder: an id in neither a file, none nor pending is refused', () => {
    setPortTraffic({ have: ptIds.slice(1, -1), none: [ptIds[0]] });
    assert.match(refused('last id in neither'), new RegExp(`index-missing: ${ptIds.at(-1)} has no file and is in neither none nor pending`));
  });
  ok('the port traffic folder: an id with a file that is also in pending or in none is refused', () => {
    setPortTraffic({ have: ptIds.slice(1), pending: [ptIds[1], ptIds[0]].sort() });
    assert.match(refused('file and pending'), /index-both: port\w+ has a file and is in pending/);
    setPortTraffic({ have: ptIds.slice(1), none: [ptIds[0], ptIds[1]].sort() });
    assert.match(refused('file and none'), /index-both: port\w+ has a file and is in none/);
  });
  ok('the port traffic folder: an id that no port asset carries is refused, in a file, in none and in pending', () => {
    setPortTraffic({ have: ptIds, extra: () => fs.writeFileSync(path.join(ptDir, 'port99999.json'), JSON.stringify(portDoc('port99999'))) });
    assert.match(refused('orphan file'), /the file of port99999 is for no port asset/);
    setPortTraffic({ have: ptIds, pending: ['port99999'] });
    assert.match(refused('orphan pending'), /port99999 is in pending but no port asset carries it/);
  });
  ok('the port traffic folder: a file that breaks a rule, a file that is not the port\'s own and a leftover .tmp are refused', () => {
    setPortTraffic({ have: ptIds, extra: () => {
      const f = path.join(ptDir, `${ptIds[0]}.json`);
      const d = JSON.parse(fs.readFileSync(f, 'utf8'));
      d.exports.tanker.pop();
      fs.writeFileSync(f, JSON.stringify(d));
    } });
    assert.match(refused('unequal arrays'), new RegExp(`${ptIds[0]}.json: series: the twelve arrays are not all of the same length`));
    setPortTraffic({ have: ptIds, extra: () => {
      const f = path.join(ptDir, `${ptIds[0]}.json`);
      fs.writeFileSync(f, JSON.stringify({ ...portDoc(ptIds[0]), id: ptIds[1] }));
    } });
    assert.match(refused('another id'), new RegExp(`${ptIds[0]}.json: id:`));
    setPortTraffic({ have: ptIds, extra: () => fs.writeFileSync(path.join(ptDir, `${ptIds[0]}.json.tmp`), '{') });
    assert.match(refused('tmp'), /\.json\.tmp: not a port file or index\.json/);
  });
  ok('the port traffic folder: no index.json, or no folder while port assets carry ids, is refused', () => {
    setPortTraffic({ have: ptIds, extra: () => fs.rmSync(path.join(ptDir, 'index.json')) });
    assert.match(refused('no index'), /freight\/port-traffic\/index\.json: missing/);
    fs.rmSync(ptDir, { recursive: true, force: true });
    assert.match(refused('no folder'), /freight\/port-traffic: missing, and \d+ port assets carry a PortWatch id/);
  });
  ok('the index says history of exactly the commodities that have a history file, both ways', () => {
    const histDir = path.join(data, 'commodities', 'history');
    const withFile = fs.readdirSync(histDir).map((f) => f.slice(0, -5));
    const index = JSON.parse(fs.readFileSync(path.join(data, 'commodities', 'index.json'), 'utf8'));
    const flagged = index.filter((e) => e.has.includes('history')).map((e) => e.id);
    assert.deepEqual([...flagged].sort(), [...withFile].sort(), 'the published index and folder agree');
    // a commodity that has a file but whose entry lacks the word
    let undo = edit('commodities/index.json', (doc) => {
      const e = doc.find((x) => x.id === withFile[0]);
      e.has = e.has.filter((h) => h !== 'history');
    });
    let r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, new RegExp(`${withFile[0]}.json but its \`has\` list does not say history`));
    // an entry that says history with no file behind it
    const bare = index.find((e) => !withFile.includes(e.id));
    if (bare) {
      undo = edit('commodities/index.json', (doc) => doc.find((x) => x.id === bare.id).has.push('history'));
    } else {
      const file = path.join(histDir, `${withFile[0]}.json`);
      const before = fs.readFileSync(file);
      fs.rmSync(file);
      undo = () => fs.writeFileSync(file, before);
    }
    r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, /says it has a history but commodities\/history\/.+\.json does not exist/);
  });
  ok('reference/metals.json: a row without a year, a forecast on the wrong group, a bad release day or age, and a ratio that names no row are each refused', () => {
    const refDoc = JSON.parse(fs.readFileSync(path.join(data, 'reference', 'metals.json'), 'utf8'));
    const clean = run();
    const page = Object.keys(refDoc.cited)[0];
    const withRatio = Object.keys(refDoc.cited).find((k) => refDoc.cited[k].ratio);
    const refused = (fn, re, label) => {
      const undo = edit('reference/metals.json', fn);
      const r = run();
      undo();
      assert.equal(r.status, 1, label);
      assert.match(r.stderr, re, label);
    };
    refused((d) => (d.cited[page].rows[0].y = 'preliminary'), /holds no year/, 'a period with no year');
    refused((d) => (d.cited[page].rows[0].y = '12345'), /holds no year/, 'a number of five digits is no year');
    refused((d) => (d.cited[page].rows[0].kind = 'reported'), /kind "reported"/, 'the word reported');
    refused((d) => {
      d.cited[page].rows[0].kind = 'forecast';
      d.cited[page].rows[0].s = 'icsg';
    }, /a forecast on the source "icsg"/, 'a forecast of the copper group');
    refused((d) => (d.cited[page].rows[0].v = null), /is not a finite number/, 'no value');
    refused((d) => (d.cited[page].released = '2026-02-30'), /not an ISO day/, 'a day that does not exist');
    refused((d) => (d.cited[page].maxAgeDays = 0), /maxAgeDays 0/, 'no age');
    refused((d) => (d.cited[page].s = 'no-such-source'), /is not in the registry/, 'a source outside the registry');
    refused((d) => (d.version = 2), /version 2, expected 1/, 'another version');
    refused((d) => delete d.cited[page], /says reference but the file has no block/, 'a page that says reference with no block');
    if (withRatio) refused((d) => (d.cited[withRatio].ratio.of = ['nothing', 'else']), /does not name two rows/, 'a ratio that names no row');
    // the other way: a block on a page whose has does not say reference
    let undo = edit('commodities/index.json', (doc) => {
      const e = doc.find((x) => x.id === page);
      e.has = e.has.filter((h) => h !== 'reference');
    });
    let r = run();
    undo();
    assert.equal(r.status, 1);
    assert.match(r.stderr, new RegExp(`${page}: has a block but the has of ${page}`));
    // and a page that says reference with no file at all
    const file = path.join(data, 'reference', 'metals.json');
    const before = fs.readFileSync(file);
    fs.rmSync(file);
    r = run();
    fs.writeFileSync(file, before);
    assert.equal(r.status, 1);
    assert.match(r.stderr, /reference\/metals\.json: missing, and the has of/);
    const again = run();
    assert.equal(again.status, clean.status, `the copy gives its first verdict again once restored:\n${again.stderr.slice(0, 1500)}`);
  });
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
}
console.log(`steps: ${n} of ${seen}`);
