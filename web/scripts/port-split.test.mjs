/**
 * The block "Customs districts of export" of the lane pages and the line of districts of the country page of the United States
 * (src/lib/portSplit.ts, pure): `node --test web/scripts/port-split.test.mjs`.
 *
 * Every share is recomputed here from the real file data/freight/port-split/usa-load.json (a row's value over the sum of its list), never typed. The
 * module is also loaded with one line changed, in a folder of the system's temporary files, to show that each check catches the mistake it is written for:
 *   - the shares summed over the first six rows twice (they stop summing to 1);
 *   - the rows sorted ascending (the order of the file is lost);
 *   - the rows beyond the fifth not folded into "Other" (their share vanishes);
 *   - a destination-specific group falling back to its `all` rows (a lane with no entry gets the whole country's shares);
 *   - a key with no name printed as its code;
 *   - a share cut down instead of rounded.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';
import * as real from '../src/lib/portSplit.ts';
import { unknownPortNote } from '../src/lib/provenance.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const file = JSON.parse(fs.readFileSync(path.join(here, '../../data/freight/port-split/usa-load.json'), 'utf8'));
const source = fs.readFileSync(path.join(here, '../src/lib/portSplit.ts'), 'utf8');

/** The module with one exact piece of its text replaced (the piece must be there once). */
async function mutant(from, to, tag) {
  assert.equal(source.split(from).length - 1, 1, `the piece to change is in the module once: ${from}`);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `port-split-${tag}-`));
  const target = path.join(dir, 'portSplit.ts');
  fs.writeFileSync(target, source.replace(from, to));
  try {
    return await import(pathToFileURL(target).href);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

/** The module with several exact pieces replaced. */
async function mutantAll(pairs, tag) {
  let text = source;
  for (const [from, to] of pairs) {
    assert.equal(text.split(from).length - 1, 1, `the piece to change is in the module once: ${from}`);
    text = text.replace(from, to);
  }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `port-split-${tag}-`));
  const target = path.join(dir, 'portSplit.ts');
  fs.writeFileSync(target, text);
  try {
    return await import(pathToFileURL(target).href);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

/** Every list of rows of the real file: the `all` list of each group and every `to` list, with where it is. */
const lists = [];
for (const [g, v] of Object.entries(file.groups)) {
  lists.push({ where: `${g} all`, group: g, to: null, rows: v.all });
  for (const [c, rows] of Object.entries(v.to ?? {})) lists.push({ where: `${g} to ${c}`, group: g, to: c, rows });
}

const near = (a, b, msg) => assert.ok(Math.abs(a - b) < 1e-9, `${msg}: ${a} is not ${b}`);
const total = (rows) => rows.reduce((a, r) => a + r[1], 0);
const entryOf = (l) => ({ group: l.group, scope: l.to ? 'destination' : 'all', rows: l.rows });
/** The names of the real file, and a copy of it with one key left out of the names. */
const places = file.places;

/** What `topRows` must give for a list, worked out here: the first n rows in the file's order, "Other" holding the star row and the cut rows. */
function expected(rows, n = 5) {
  const t = total(rows);
  const first = rows.filter((r) => r[0] !== '*').slice(0, n);
  const cut = rows.filter((r) => r[0] !== '*').slice(n);
  const star = rows.filter((r) => r[0] === '*');
  const other = [...cut, ...star].reduce((a, r) => a + r[1], 0) / t;
  return { first: first.map((r) => [r[0], r[1] / t]), other, hasOther: cut.length > 0 || Math.round(other * 100) > 0 };
}

/** The checks on the real file that the module must pass: run against the real module and, to show they catch a mistake, against the mutants. */
function checkRows(mod) {
  assert.ok(lists.length > 0, 'the file has lists to read');
  for (const l of lists) {
    const s = mod.shares(l.rows);
    near(s.reduce((a, x) => a + x.share, 0), 1, `${l.where}: the shares sum to 1`);
    const t = total(l.rows);
    l.rows.forEach(([k, v], i) => {
      assert.equal(s[i].key, k);
      near(s[i].share, v / t, `${l.where} ${k}: a share is the value over the sum of the list`);
    });
    const top = mod.topRows(entryOf(l), places);
    const want = expected(l.rows);
    const shown = top.filter((r) => !r.other);
    assert.deepEqual(shown.map((r) => r.key), want.first.map((r) => r[0]), `${l.where}: the rows are the first five, in the order of the file (largest first)`);
    shown.forEach((r, i) => {
      near(r.share, want.first[i][1], `${l.where} ${r.key}`);
      assert.equal(r.name, places[r.key], `${l.where} ${r.key}: the name is the file's`);
    });
    for (let i = 1; i < shown.length; i++) assert.ok(shown[i - 1].share >= shown[i].share, `${l.where}: largest first`);
    const other = top.find((r) => r.other);
    assert.equal(!!other, want.hasOther, `${l.where}: "Other" is there when rows were cut or it does not round to nothing`);
    if (other) {
      assert.equal(top[top.length - 1], other, 'Other is the last row');
      assert.equal(other.name, 'Other');
      near(other.share, want.other, `${l.where}: "Other" is the star row plus the rows beyond five`);
    }
    near(top.reduce((a, r) => a + r.share, 0), other ? 1 : 1 - want.other, `${l.where}: the printed rows and Other sum to the whole`);
  }
}

test('the shares of every list of the real file sum to 1; the rows shown are the first five in the file order and "Other" is the star row plus the cut rows', () => {
  checkRows(real);
});

test('mutation: the shares summed over the first six rows twice stop summing to 1', async () => {
  const m = await mutant('const total = rows.reduce((a, [, v]) => a + v, 0);', 'const total = rows.reduce((a, [, v]) => a + v, 0) + rows.slice(0, 6).reduce((a, [, v]) => a + v, 0);', 'twice');
  assert.throws(() => checkRows(m));
});

test('mutation: rows sorted ascending are caught', async () => {
  const m = await mutant('for (const r of shares(entry.rows)) {', 'for (const r of shares([...entry.rows].reverse())) {', 'asc');
  assert.throws(() => checkRows(m));
});

test('mutation: the rows beyond the fifth not folded into "Other" are caught', async () => {
  const m = await mutant('      rest += r.share;\n      folded = true;\n    }', '      folded = true;\n    }', 'fold');
  assert.ok(lists.some((l) => l.rows.filter((r) => r[0] !== '*').length > 5), 'the real file has a list with more than five rows, so that the check can see it');
  assert.throws(() => checkRows(m));
});

test('a key with no name is not printed and its share goes to "Other"; no code is ever printed', async () => {
  const l = lists.find((x) => x.rows.length >= 3 && x.rows[0][0] !== '*');
  const entry = entryOf(l);
  const gone = l.rows[0][0];
  const named = { ...places };
  delete named[gone];
  const top = real.topRows(entry, named);
  assert.ok(!top.some((r) => r.key === gone || r.name === gone), 'the key is not printed, as a name or as a code');
  const t = total(l.rows);
  const want = expected(l.rows);
  // the first row is dropped: the next four are shown, then the fifth row of the file is shown too only if it is within the first five (it is not: it goes to "Other")
  const first5 = l.rows.filter((r) => r[0] !== '*').slice(0, 5);
  const keep = first5.filter((r) => r[0] !== gone);
  assert.deepEqual(top.filter((r) => !r.other).map((r) => r.key), keep.map((r) => r[0]));
  const other = top.find((r) => r.other);
  assert.ok(other, 'Other holds the dropped row');
  near(other.share, want.other + l.rows[0][1] / t, 'the share of the dropped key goes to Other');
  for (const r of top) assert.ok(!/^[0-9]+$/.test(r.name), `no district code is printed: ${r.name}`);
  // the same file with no name at all prints one row: Other, all of it
  const none = real.topRows(entry, {});
  assert.deepEqual(none.map((r) => r.name), ['Other']);
  near(none[0].share, 1, 'with no name, Other is the whole');
  // mutation: the code printed in the place of the name
  const m = await mutantAll([["if (at++ < n && places[r.key]) {", "if (at++ < n) {"], ['name: places[r.key], share', 'name: places[r.key] ?? r.key, share']], 'code');
  assert.ok(m.topRows(entry, named).some((r) => r.name === gone), 'the mutant prints the code');
});

test('shares: a list with no total has none; a star row counts in the sum', () => {
  assert.deepEqual(real.shares([]), []);
  assert.deepEqual(real.shares([['a', 0], ['*', 0]]), []);
  const s = real.shares([['a', 3], ['*', 1]]);
  near(s[0].share, 0.75, 'a');
  near(s[1].share, 0.25, 'the star row');
});

test('"Other" is absent when it rounds to nothing and no row was cut; present, as "<1", when rows were cut', () => {
  const nm = { a: 'A', b: 'B', c: 'C', d: 'D', e: 'E', f: 'F' };
  const few = real.topRows({ group: 'g', scope: 'all', rows: [['a', 996], ['b', 3], ['*', 1]] }, nm);
  assert.deepEqual(few.map((r) => r.name), ['A', 'B'], 'a star row of 0.1% with no cut row is not shown');
  const cut = real.topRows({ group: 'g', scope: 'all', rows: [['a', 1000], ['b', 1], ['c', 1], ['d', 1], ['e', 1], ['f', 1], ['*', 0]] }, nm);
  assert.deepEqual(cut.map((r) => r.name), ['A', 'B', 'C', 'D', 'E', 'Other']);
  assert.equal(cut[cut.length - 1].pct, '<1', 'a row cut away that holds a sliver prints <1');
  const plain = real.topRows({ group: 'g', scope: 'all', rows: [['a', 50], ['b', 50]] }, nm);
  assert.deepEqual(plain.map((r) => r.name), ['A', 'B'], 'nothing to put in Other');
});

test('the rounding is by value: each share rounds to a whole percent by itself, a positive share that rounds to nothing is "<1"', async () => {
  // three equal shares print 33 each (the sum of the printed parts is 99: they may differ from 100 by one unit)
  const t = real.topRows({ group: 'g', scope: 'all', rows: [['a', 1], ['b', 1], ['c', 1]] }, { a: 'A', b: 'B', c: 'C' });
  assert.deepEqual(t.map((r) => r.pct), ['33', '33', '33']);
  const u = real.topRows({ group: 'g', scope: 'all', rows: [['a', 2], ['b', 1]] }, { a: 'A', b: 'B' });
  assert.deepEqual(u.map((r) => r.pct), ['67', '33']);
  assert.equal(real.sharePct(0.004), '<1');
  assert.equal(real.sharePct(0.005), '1');
  assert.equal(real.sharePct(0), '0');
  assert.equal(real.sharePct(1), '100');
  for (const l of lists) for (const r of real.topRows(entryOf(l), places)) assert.equal(r.pct, r.share > 0 && Math.round(r.share * 100) === 0 ? '<1' : String(Math.round(r.share * 100)), `${l.where} ${r.key}`);
  // the printed parts of a list differ from 100 by at most the number of rows over two
  for (const l of lists) {
    const top = real.topRows(entryOf(l), places);
    const sum = top.reduce((a, r) => a + (r.pct === '<1' ? 0 : Number(r.pct)), 0);
    assert.ok(Math.abs(sum - 100) <= top.length, `${l.where}: the printed parts sum to ${sum}`);
  }
  // mutation: a share cut down instead of rounded
  const m = await mutant('const p = Math.round(share * 100);', 'const p = Math.floor(share * 100);', 'floor');
  assert.deepEqual(m.topRows({ group: 'g', scope: 'all', rows: [['a', 2], ['b', 1]] }, { a: 'A', b: 'B' }).map((r) => r.pct), ['66', '33'], 'the mutant cuts 66.7 to 66');
  assert.notDeepEqual(m.topRows({ group: 'g', scope: 'all', rows: [['a', 2], ['b', 1]] }, { a: 'A', b: 'B' }).map((r) => r.pct), u.map((r) => r.pct));
});

/** The real file with a group made all-destinations (its `to` emptied), to read the case that no group of the file has when it is built. */
const withAllOnly = (g) => ({ ...file, groups: { ...file.groups, [g]: { ...file.groups[g], to: {} } } });

test('entryFor: a destination with no entry in a destination-specific group has none; a group with no `to` at all gives its `all` rows; an absent group gives none', async () => {
  const dest = Object.entries(file.groups).filter(([, v]) => Object.keys(v.to ?? {}).length > 0);
  assert.ok(dest.length > 0, 'the file has destination-specific groups');
  for (const [g, v] of dest) {
    for (const [c, rows] of Object.entries(v.to)) {
      const e = real.entryFor(file, g, c);
      assert.deepEqual(e, { group: g, scope: 'destination', rows }, `${g} to ${c}`);
    }
    assert.equal(real.entryFor(file, g, 'ZZZ'), null, `${g}: a destination with no entry has none, not the whole country's rows`);
    assert.equal(real.entryFor(file, g, ''), null);
    assert.equal(real.entryFor(file, g, 'constructor'), null, 'a name of Object.prototype is no destination');
  }
  const g = dest[0][0];
  const only = withAllOnly(g);
  assert.deepEqual(real.entryFor(only, g, 'CHN'), { group: g, scope: 'all', rows: file.groups[g].all }, 'a group whose source has no destination: all destinations');
  const noTo = { ...file, groups: { ...file.groups, [g]: { ...file.groups[g], to: undefined } } };
  assert.equal(real.entryFor(noTo, g, 'CHN')?.scope, 'all', 'a group with no `to` key is all-destinations too');
  assert.equal(real.entryFor(file, 'no-such-group', 'CHN'), null);
  assert.equal(real.entryFor(file, 'crude-oil', 'CHN') === null || file.groups['crude-oil'] !== undefined, true);
  assert.equal(real.entryFor(null, g, 'CHN'), null);
  assert.equal(real.entryFor(undefined, g, 'CHN'), null);
  // mutation: falling back to `all` for a destination-specific group
  const m = await mutant("return rows && rows.length > 0 ? { group, scope: 'destination', rows } : null;", "return rows && rows.length > 0 ? { group, scope: 'destination', rows } : { group, scope: 'all', rows: g.all };", 'fallback');
  assert.notEqual(m.entryFor(file, g, 'ZZZ'), null, 'the mutant gives a lane with no entry the whole country\'s rows');
  assert.throws(() => assert.equal(m.entryFor(file, g, 'ZZZ'), null));
});

test('allEntry gives the all-destinations rows of a group, or none', () => {
  for (const [g, v] of Object.entries(file.groups)) assert.deepEqual(real.allEntry(file, g), { group: g, scope: 'all', rows: v.all });
  assert.equal(real.allEntry(file, 'no-such-group'), null);
  assert.equal(real.allEntry(null, 'corn'), null);
});

test('every group of the real file: its kind is in the list, its lists are rows [key, number] largest first with at most six places and a star row last, every place key has a name', () => {
  assert.ok(Object.keys(file.groups).length > 0);
  for (const [g, v] of Object.entries(file.groups)) {
    assert.ok(['customs district', 'terminal'].includes(v.kind), `${g}: kind ${v.kind}`);
    assert.ok(typeof v.basis === 'string' && v.basis.length > 0, `${g}: a basis`);
    assert.ok(Number.isInteger(v.y), `${g}: a year`);
    assert.equal(v.s, 'atlas', `${g}: the shares are the atlas's`);
    assert.ok(Array.isArray(v.inputs) && v.inputs.length > 0, `${g}: the registry ids of the original data`);
  }
  for (const l of lists) {
    l.rows.forEach(([k, v], i) => {
      assert.equal(typeof v, 'number', l.where);
      assert.ok(v >= 0, l.where);
      if (k === '*') assert.equal(i, l.rows.length - 1, `${l.where}: the star row is last`);
      else assert.ok(typeof places[k] === 'string' && places[k].length > 0, `${l.where}: the key ${k} has a name`);
    });
  }
});

// ---------------------------------------------------------------- the words

/** The first words of a sentence that tell the visitor what to do. */
const IMPERATIVES = ['open', 'click', 'select', 'tap', 'press', 'choose', 'see', 'use', 'check', 'read', 'compare', 'note', 'look', 'find', 'go', 'show', 'hover', 'try', 'switch', 'toggle', 'view', 'download', 'copy', 'browse', 'visit', 'consult', 'refer', 'expand', 'collapse', 'scroll', 'zoom', 'filter', 'sort', 'search', 'move', 'drag'];
/** The sentences of a text: cut after a full stop (a sentence may hold semicolons). */
const sentences = (t) => t.split(/(?<=\.)\s+/).map((s) => s.trim()).filter(Boolean);

test('the words contain "district" or "terminal", never an imperative, never "public domain", "largest" or "main", and name the year and the country', () => {
  const kinds = [...new Set(Object.values(file.groups).map((v) => v.kind))];
  assert.ok(kinds.length > 0);
  const texts = [];
  for (const [g, v] of Object.entries(file.groups)) {
    for (const scope of ['destination', 'all']) {
      const line = real.unitLine({ kind: v.kind, basis: v.basis, y: v.y, group: g, name: `Name of ${g}`, country: 'Testland', scope });
      assert.ok(/district|terminal/i.test(line), `${g}: the unit line says district or terminal: ${line}`);
      assert.ok(line.includes(String(v.y)), `${g}: the unit line states its own year`);
      if (scope === 'destination' && v.basis !== 'barrels') assert.ok(line.includes('Testland'), `${g}: the unit line names the country`);
      if (scope === 'all') assert.ok(line.includes('all destinations'), `${g}: the unit line says all destinations`);
      assert.ok(line.startsWith('Share of '), `${g}: ${line}`);
      texts.push(line);
    }
    texts.push(real.title(v.kind), real.kindLabel(v.kind));
    assert.ok(/district|terminal/i.test(real.title(v.kind)), 'the title says district or terminal');
  }
  for (const basis of ['single', 'open', 'rule', 'measured', undefined]) for (const mixed of [false, true]) texts.push(real.gatewayLine(basis, ['Alpha', 'Beta'], mixed));
  // the sentences of the block for each wording that the pages print
  const sample = real.unitLine({ kind: 'customs district', basis: 'vessel shipping weight', y: 2000, group: 'soymeal', name: 'Soybean meal', country: 'Testland', scope: 'destination' });
  assert.equal(sample, 'Share of the vessel shipping weight of United States soybean meal exports to Testland, 2000. A district groups several ports.');
  assert.equal(real.unitLine({ kind: 'customs district', basis: 'barrels', y: 2000, group: 'crude-oil', name: 'Crude oil', country: 'Testland', scope: 'all' }), 'Share of United States crude oil exports to all destinations, 2000, in barrels. A district groups several ports.');
  assert.equal(real.unitLine({ kind: 'customs district', basis: 'tonnes', y: 2000, group: 'coal', name: 'Coal (all types)', country: 'Testland', scope: 'destination' }), 'Share of the tonnes of United States coal exports to Testland, 2000. A district groups several ports.');
  assert.equal(real.unitLine({ kind: 'terminal', basis: 'volume', y: 2000, group: 'lng', name: 'LNG', country: 'Testland', scope: 'destination' }), 'Share of the volume of United States LNG exports to Testland, 2000, by terminal.');
  assert.equal(real.unitLine({ kind: 'customs district', basis: 'vessel shipping weight', y: 2000, group: 'lpg', name: 'LPG', country: 'Testland', scope: 'destination' }).includes('United States LPG exports'), true, 'an acronym keeps its capitals');
  for (const t of texts) {
    for (const s of sentences(t)) {
      const first = s.split(/\s+/)[0].toLowerCase().replace(/[^a-z]/g, '');
      assert.ok(!IMPERATIVES.includes(first), `a sentence starts with an imperative: ${s}`);
    }
    assert.ok(!/public domain|largest|\bmain\b/i.test(t), `a word that is never printed: ${t}`);
  }
});

test('the sentence about the gateway: one for a lane drawn through its principal gateway, one for a lane a page names, the overland part told for a mixed lane', () => {
  const open = real.gatewayLine('open', ['Alpha'], false);
  assert.equal(open, "The split above is a statistic of the whole country's exports, not of this lane's cargo; the lane is drawn through its principal gateway, the first port listed, the atlas's choice.");
  assert.equal(real.gatewayLine('rule', ['Alpha'], false), open, 'a lane drawn by a coast rule says the same');
  const single = real.gatewayLine('single', ['Alpha'], false);
  assert.equal(single, "The lane is drawn through Alpha, the port a page names for this cargo (Atlas assumption); the shares above are a statistic of the whole country's exports.");
  assert.ok(real.gatewayLine('single', ['Alpha', 'Beta'], false).includes('Alpha and Beta'));
  assert.equal(real.gatewayLine('single', [], false), open, 'with no gateway named, the general sentence');
  assert.equal(real.gatewayLine('open', ['Alpha'], true), `${open} The weight is the sea part only; this trade also moves overland.`);
  assert.equal(real.gatewayLine('single', ['Alpha'], true), `${single} The weight is the sea part only; this trade also moves overland.`);
  assert.ok(!/No source says/.test(open + single), 'the old sentence is not among the new ones');
});

test('the sentence about the gateway says where a port of loading outside the United States is, and never calls it a port of the district', () => {
  const one = real.gatewayLine('measured', ['Alpha'], false);
  assert.equal(one, 'The lane is drawn from Alpha, a port of the first district above.');
  const two = real.gatewayLine('measured', ['Alpha', 'Beta'], false);
  assert.equal(two, 'No district has more than half of the shipments: the lane is drawn from Alpha, a port of the first district above, and its page also gives Beta, a port of the second.');
  assert.equal(real.gatewayLine('measured', ['Alpha', 'Beta'], false, [null, null]), two, 'two ports of the country itself');
  assert.equal(real.gatewayLine('measured', ['Alpha'], false, ['Testland']),
    'The lane is drawn from Alpha, in Testland, where the cargo of the first district above loads after it crosses the border by rail.');
  assert.equal(real.gatewayLine('measured', ['Alpha', 'Beta'], false, [null, 'Testland']),
    'No district has more than half of the shipments: the lane is drawn from Alpha, a port of the first district above, and its page also gives Beta, in Testland, where the cargo of the second loads after it crosses the border by rail.');
  // the real lanes: every loading port outside the United States is Roberts Bank, and the page hands its country to the sentence
  const lanes = fs.readdirSync(path.join(here, '../../data/freight/lanes')).map((f) => JSON.parse(fs.readFileSync(path.join(here, '../../data/freight/lanes', f), 'utf8')));
  const abroad = lanes.flatMap((d) => d.lanes.filter((l) => l.o === 'USA' && l.portBasis === 'measured').flatMap((l) => real.endPorts(l, 'load').filter((x) => d.ports[x.id].c !== 'USA').map((x) => ({ lane: l.id, port: d.ports[x.id].name, c: d.ports[x.id].c }))));
  assert.ok(abroad.some((x) => x.lane === 'coal:USA-KOR'), 'the coal of the United States for South Korea is one of them');
  for (const x of abroad) assert.deepEqual([x.port, x.c, x.lane.split(':')[0]], ['Roberts Bank', 'CAN', 'coal'], `${x.lane}: the words "by rail" are true of this coal only`);
  assert.match(fs.readFileSync(path.join(here, '../src/components/views/LaneView.tsx'), 'utf8'), /gatewayLine\(lane\.portBasis, portNames\(loads\.map\(\(x\) => x\.id\)\), mixed, loads\.map\(/);
});

test('the title and the label of the line follow the kind', () => {
  assert.equal(real.title('customs district'), 'Customs districts of export');
  assert.equal(real.title('terminal'), 'Terminals of loading');
  assert.equal(real.kindLabel('customs district'), 'Districts');
  assert.equal(real.kindLabel('terminal'), 'Terminals');
});

test('the line of the country page says what its shares are a share of: the words come from one function and name the basis of every group of the real file', () => {
  const bases = new Set();
  for (const [g, v] of Object.entries(file.groups)) {
    const words = real.basisPhrase(v.basis);
    bases.add(v.basis);
    assert.ok(typeof words === 'string' && words.trim().length > 0, `${g}: the phrase for the basis is not empty`);
    assert.match(words, /^share /, `${g}: it says what a share is`);
    if (v.basis === 'barrels') assert.match(words, /barrels/, `${g}: a basis in barrels says barrels`);
    if (v.basis === 'tonnes') assert.match(words, /tonnes/, `${g}: a basis in tonnes says tonnes`);
    if (v.basis === 'vessel shipping weight') assert.match(words, /weight/, `${g}: the vessel shipping weight says weight`);
    assert.ok(words.includes(v.basis) || (v.basis === 'barrels' && /barrels/.test(words)), `${g}: the phrase names the basis '${v.basis}' of the file`);
  }
  for (const basis of ['barrels', 'tonnes', 'vessel shipping weight']) assert.ok(bases.has(basis), `the real file holds a group with the basis ${basis}`);
  // a source with no destination says "all destinations" (the shares of crude oil are over all of them)
  assert.match(real.basisPhrase('barrels'), /all destinations/);
});

test('mutation: a phrase that names no basis fails the check above', async () => {
  const m = await mutant("`share of the ${basis}`", "'share'", 'basis');
  assert.equal(m.basisPhrase('tonnes'), 'share');
  assert.doesNotMatch(m.basisPhrase('tonnes'), /tonnes/);
});

test('SplitLine of the country page prints the basis from basisPhrase() as visible text and carries no title attribute', () => {
  const src = fs.readFileSync(path.join(here, '../src/components/views/CountryBlocks.tsx'), 'utf8');
  const start = src.indexOf('function SplitLine(');
  assert.ok(start > 0, 'SplitLine is in the component file');
  const body = src.slice(start, src.indexOf('\nfunction ', start + 10));
  assert.match(body, /basisPhrase\(g\.basis\)/, 'the line calls the function of portSplit.ts with the group\'s basis');
  assert.match(body, /<span class="muted">\([^<]*basisPhrase\(g\.basis\)[^<]*shares computed by the atlas\)<\/span>/, 'the basis is in the muted clause, as text');
  assert.doesNotMatch(body, /\btitle\s*=/, 'a title attribute is not reachable on a phone or by keyboard: the line sets none');
  assert.doesNotMatch(body, /unitLine\(/, 'the basis is not built in the component');
  assert.doesNotMatch(body, /['"`](?:share of the|in barrels|vessel shipping weight|tonnes)/i, 'the component types no basis itself');
  assert.match(src, /import \{[^}]*\bbasisPhrase\b[^}]*\} from '\.\.\/\.\.\/lib\/portSplit'/, 'the function is imported from portSplit.ts');
});

// ---------------------------------------------------------------- the imports: the districts where a lane into the United States lands

const inbound = JSON.parse(fs.readFileSync(path.join(here, '../../data/freight/port-split/usa-discharge.json'), 'utf8'));
const sellers = Object.entries(inbound.groups).flatMap(([group, g]) => Object.entries(g.from).map(([c, rows]) => ({ group, c, rows, port: g.port[c] })));

test('arrivalEntry: the rows of a seller of a group, none for a seller the file does not have, and the empty rows of a seller with no arrival by ship', () => {
  assert.ok(sellers.length > 100, 'the real file has the sellers of the main lanes');
  for (const { group, c, rows } of sellers) assert.deepEqual(real.arrivalEntry(inbound, group, c), { group, scope: 'destination', rows }, `${group} from ${c}`);
  const [{ group }] = sellers;
  for (const c of ['ZZZ', '', 'constructor']) assert.equal(real.arrivalEntry(inbound, group, c), null, `a seller the file does not have: ${c}`);
  assert.equal(real.arrivalEntry(inbound, 'no-such-group', 'DEU'), null);
  for (const none of [null, undefined]) assert.equal(real.arrivalEntry(none, group, 'DEU'), null);
  assert.ok(sellers.some((x) => !x.rows.length), 'the real file has a seller with no arrival by ship, so that the empty case is read');
});

/** Checks on the real file that the module must pass: also run against a mutant. */
function checkArrivalPorts(mod) {
  let two = 0;
  for (const { group, c, rows, port } of sellers) {
    const total = rows.reduce((n, r) => n + r[1], 0);
    const named = rows.filter((r) => r[0] !== '*');
    const want = !rows.length ? [] : named[0][1] / total >= 0.5 ? named.slice(0, 1) : named.slice(0, 2);
    const got = mod.arrivalPorts(inbound, mod.arrivalEntry(inbound, group, c), c);
    assert.deepEqual(got, want.map(([k]) => ({ customs: inbound.ports[port[k][0]], share: port[k][1] })), `${group} from ${c}: the customs ports of the needed districts, the largest first`);
    two += got.length === 2 ? 1 : 0;
  }
  assert.ok(two > 10, 'the real file has lanes with two districts, so that their order is read');
}
test('arrivalPorts: the customs port of the district with half of the tonnage, else those of the two largest, in the order of the rows', async () => {
  checkArrivalPorts(real);
  // the order of the keys of an object is not that of the rows: a district key that reads as a number comes first by its number
  const m = await mutant('return entry.rows.filter(([k]) => ports[k]).map(([k]) =>', 'return Object.keys(ports).map((k) =>', 'order');
  assert.throws(() => checkArrivalPorts(m), 'the ports in the order of the object would be caught');
});

test('coverage: the tonnage of the file over that of the lane, of the same year only', () => {
  const half = { group: 'g', scope: 'destination', rows: [['a', 30], ['*', 20]] };
  near(real.coverage(half, 2024, { kt: 100, y: 2024 }), 0.5, 'half');
  near(real.coverage({ ...half, rows: [] }, 2024, { kt: 100, y: 2024 }), 0, 'nothing');
  assert.equal(real.coverage(half, 2024, { kt: 100, y: 2025 }), null, 'the lane has a newer year: the two tonnages say nothing of each other');
  assert.equal(real.coverage(half, 2024, { kt: 0, y: 2024 }), null, 'a lane with no tonnage');
});

test('the sentence of an arrival: one port, two ports, none; a record of less than half of the lane; the overland part', () => {
  const at = { y: 2024, country: 'Testland', mixed: false, part: 1 };
  const one = real.arrivalLine([{ port: 'Alpha', customs: 'Alpha, AA', share: 0.9 }], at);
  const two = real.arrivalLine([{ port: 'Alpha', customs: 'Alpha, AA', share: 0.9 }, { port: 'Beta', customs: 'Beta, BB', share: 1 }], at);
  assert.equal(one, 'The lane ends at Alpha, in the customs port of Alpha, AA (90% of the first district).');
  // "more than half": two districts of 49.95% each are both printed as 50%
  assert.equal(two, 'No district has more than half of the arrivals: the lane ends at Alpha, in the customs port of Alpha, AA (90% of the first district), and its other port is Beta, in the customs port of Beta, BB (100% of the second district).');
  assert.ok(!real.arrivalLine([{ port: 'Ponce (Puerto Rico)', customs: 'Ponce, PR', share: 1 }], at).includes(') ('), 'a port whose name ends with a bracket is not followed by another');
  const none = real.arrivalLine([], { ...at, part: 0 });
  assert.equal(none, 'The United States recorded no arrival by ship of this cargo from Testland in 2024: only the seller declared the trade, and the lane ends at the port used for this cargo.');
  const some = real.arrivalLine([{ port: 'Alpha', customs: 'Alpha, AA', share: 0.9 }], { ...at, part: 0.36 });
  // not "the rest was declared by the seller": the lane adds what the two sides declared under different codes (coal of Colombia, sulphur of Saudi Arabia)
  assert.equal(some, `${one} The United States recorded 36% of the lane's tonnage, which also counts what the seller declared.`);
  assert.equal(real.arrivalLine([{ port: 'Alpha', customs: 'Alpha, AA', share: 0.9 }], { ...at, part: null }), one, 'nothing where the years differ');
  assert.equal(real.arrivalLine([{ port: 'Alpha', customs: 'Alpha, AA', share: 0.9 }], { ...at, part: real.LOW_COVERAGE }), one, 'from half of the tonnage on, nothing is said');
  assert.ok(real.arrivalLine([{ port: 'Alpha', customs: 'Alpha, AA', share: 0.9 }], { ...at, mixed: true }).endsWith('The weight is the sea part only; this trade also moves overland.'));
  for (const t of [one, two, none, some]) for (const sentence of sentences(t)) assert.ok(!IMPERATIVES.includes(sentence.split(/\s+/)[0].toLowerCase().replace(/[^a-z]/g, '')), `a sentence starts with an imperative: ${sentence}`);
});

test('the title and the unit line of an arrival name the arrival, the seller and the year', () => {
  assert.equal(real.title('customs district', 'discharge'), 'Customs districts of arrival');
  assert.equal(real.title('customs district', 'load'), real.title('customs district'), 'the side of an export is the ordinary one');
  const line = real.arrivalUnitLine({ basis: 'vessel shipping weight', y: 2000, group: 'steel', name: 'Steel', country: 'Testland' });
  assert.equal(line, 'Share of the vessel shipping weight of United States steel imports from Testland, 2000. A district groups several customs ports, and a customs port several harbours.');
});

test('subject: the capitals of an abbreviation stay, in brackets too', () => {
  assert.equal(real.subject('potassium-sulphate', 'Potassium sulphate (SOP)'), 'potassium sulphate (SOP)');
  assert.equal(real.subject('uan', 'UAN solution'), 'UAN solution');
  assert.equal(real.subject('chromium-ore', 'Chromium ore (chromite)'), 'chromium ore (chromite)');
  assert.equal(real.subject('copper-refined', 'Refined & blister copper'), 'refined & blister copper');
});

test('the source of a port of arrival is the statistic that names it; that of a loading port is its own page', () => {
  const lane = { portBasis: 'measured', d: 'USA', wSrc: { s: 'stat', y: 2024, read: '2026-12' } };
  assert.deepEqual(real.arrivalSource(lane, 'discharge'), { s: 'stat', read: '2026-12' });
  assert.equal(real.arrivalSource(lane, 'load'), null, 'the other end of the lane');
  assert.equal(real.arrivalSource({ ...lane, d: 'CHN' }, 'load'), null, 'an export: the statistic names a district, the page of the port the cargo');
  assert.equal(real.arrivalSource({ ...lane, portBasis: 'open' }, 'discharge'), null, 'a lane that is not measured');
});

test('a trade that the map does not draw: its port of the customs districts has the statistic as its source, and the sentence says which port it is', () => {
  const into = { o: 'AAA', d: 'USA', load: { unknown: true }, dis: {}, customs: { s: 'stat', y: 2024, read: '2026-12' } };
  const from = { ...into, o: 'USA', d: 'AAA', load: {}, dis: { unknown: true } };
  // the source of a port of arrival is the statistic; that of a loading port is the page of the port, as on a lane
  assert.deepEqual(real.arrivalSource(real.measuredPair(into), 'discharge'), { s: 'stat', read: '2026-12' });
  assert.equal(real.arrivalSource(real.measuredPair(into), 'load'), null);
  assert.equal(real.arrivalSource(real.measuredPair(from), 'load'), null);
  assert.equal(real.measuredPair({ ...into, customs: null }), undefined);
  const lines = [
    [into, 'The port in the United States belongs to the customs port that received the most in the customs district with the largest share of this trade (Stat, 2024).'],
    [from, 'The port in the United States is a port in the customs district with the largest share of this trade (Stat, 2024).'],
    [{ ...into, customs: null }, 'The port in the United States is the usual one for this cargo: the atlas has no customs record by district of this trade, or one too small to tell its port.'],
    [{ ...from, customs: null }, 'The port in the United States is the usual one for this cargo: of the exports, the atlas reads the customs districts only for the lanes it draws.'],
  ];
  for (const [pair, text] of lines) {
    assert.equal(real.smallTradeLine(pair, pair.customs ? 'Stat' : ''), text);
    for (const sentence of sentences(text)) assert.ok(!IMPERATIVES.includes(sentence.split(/\s+/)[0].toLowerCase().replace(/[^a-z]/g, '')), `a sentence starts with an imperative: ${sentence}`);
  }
  // nor is a general port, or one whose page names the cargo in the other direction: the sentence says which it is, as the mark beside the port does
  const rest = 'the atlas has no customs record by district of this trade, or one too small to tell its port.';
  const what = (basis) => real.smallTradeLine({ ...into, customs: null }, '', basis);
  assert.equal(what('general port of the country'), `The port in the United States is a general port of the country, where no page that the atlas has read names this cargo: ${rest}`);
  assert.equal(what('page names the cargo in the other direction'), `The port in the United States is one where a page names this cargo in the other direction: ${rest}`);
  for (const basis of [undefined, 'page names the cargo', 'page names the plant, not the cargo']) assert.equal(what(basis), `The port in the United States is the usual one for this cargo: ${rest}`);
  // the record of a port in the lane file is that of the lanes, at the ends where one of them uses it: main port or option
  const lanes = [{ load: ['A'], discharge: ['B'], opts: [{ load: 'A', discharge: 'C', w: null }] }];
  assert.deepEqual([['A', 'load'], ['A', 'discharge'], ['B', 'discharge'], ['C', 'discharge'], ['C', 'load']].map(([id, side]) => real.lanesUse(lanes, id, side)), [true, false, true, true, false]);
  assert.equal(real.lanesUse(undefined, 'A', 'load'), false);
  // a port of the United States that no page names is not "the usual one": the card says once that it is not known, and nothing here (the other end, not known in the lines above, changes nothing)
  assert.equal(real.smallTradeLine({ ...into, dis: { unknown: true }, customs: null }, ''), null);
  assert.equal(real.smallTradeLine({ ...from, load: { unknown: true }, customs: null }, ''), null);
  const finder = fs.readFileSync(path.join(here, '../src/components/RouteFinder.tsx'), 'utf8');
  assert.match(finder, /pair\.o === 'USA' \|\| pair\.d === 'USA'\s+\? smallTradeLine\(pair, pair\.customs \? shortSource\(pair\.customs\.s\) : '', usEnd \? \(pageOf\(usEnd\.id, usRole\)\?\.basis \?\? usEnd\.basis\) : undefined\)\s+: null;/);
  assert.match(finder, /\{usLine && ` \$\{usLine\}`\}/);
  // beside a port cited to the statistic, the reason that the pairs file gives for the other trades of that port ("general port of the country") is not printed
  assert.match(finder, /const counted = cited \? measuredSide\(cited\) : null;/);
  assert.match(finder, /basis=\{counted === role \? undefined : pairBasis\(id\)\}/);
  assert.equal(real.measuredSide(real.measuredPair(into)), 'discharge');
});

test('a lane whose ports nothing decides between: the sentence, the coast rule, and the year of the customs records of a lane kept for its history', () => {
  const first = 'the first of each is the principal gateway, drawn on the map';
  assert.equal(real.openPortsLine(false), `No source says how this trade splits between ports: ${first}.`);
  assert.equal(real.openPortsLine(true), `No source says how this trade splits between ports: ${first}, chosen by a coast rule of the atlas.`);
  // the atlas has the districts of one year: the page may not say that no source gives the split, and the lane is drawn for the years before
  assert.equal(real.openPortsLine(false, 2024), `The customs records by district are of 2024. For the earlier years of this lane no source says how the trade splits between ports: ${first}.`);
  assert.equal(real.openPortsLine(true, 2024).endsWith(`${first}, chosen by a coast rule of the atlas.`), true);
  const view = fs.readFileSync(path.join(here, '../src/components/views/LaneView.tsx'), 'utf8');
  assert.match(view, /const arrived = arrives \? arrivalEntry\(split, file\.group, lane\.o\) : null;/);
  assert.match(view, /openPortsLine\(!!lane\.portRule, arrived && split \? split\.groups\[file\.group\]\.y : null\)/);
  // the lanes of the files that the second form is for (into the United States, kept for their history, with districts in the file) were at their best before the year of the districts
  const arrivals = JSON.parse(fs.readFileSync(path.join(here, '../../data/freight/port-split/usa-discharge.json'), 'utf8'));
  const dir = path.join(here, '../../data/freight/lanes');
  for (const f of fs.readdirSync(dir)) {
    const doc = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
    for (const l of doc.lanes) {
      if (l.d !== 'USA' || l.set !== 'history' || l.portBasis !== 'open' || !real.arrivalEntry(arrivals, doc.group, l.o)) continue;
      const best = Math.max(...l.hist.map((v) => v ?? 0));
      assert.ok(doc.years[l.hist.indexOf(best)] < arrivals.groups[doc.group].y, l.id);
    }
  }
});

test('the pairs tables: a trade of the United States says whether its port is that of its customs districts, and the statistic that says so', async () => {
  const dir = path.join(here, '../../data/freight/pairs');
  const files = fs.readdirSync(dir).map((f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')));
  let into = 0;
  for (const f of files) {
    const [o, d, bits] = ['o', 'd', 'f'].map((c) => f.cols.indexOf(c));
    const flagged = f.rows.filter((r) => r[bits] & 64);
    for (const r of flagged) assert.ok(r[o] === 'USA' || r[d] === 'USA', `${f.group}: ${r[o]}-${r[d]}`);
    into += flagged.filter((r) => r[d] === 'USA').length;
    for (const [side, end] of [['load', o], ['discharge', d]]) assert.equal(!!f.customs?.[side], flagged.some((r) => r[end] === 'USA'), `${f.group}: the statistic of the ${side} side`);
  }
  assert.ok(into > 500, `${into} trades into the United States end at the port of their districts`);
  // the module that decodes the tables for the site, bundled as the site bundles it (its imports have no extension)
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'port-split-pairs-'));
  try {
    await build({
      stdin: { contents: "export { decodePairs } from './lib/freight.ts';", resolveDir: path.join(here, '../src'), loader: 'ts' },
      bundle: true, format: 'esm', platform: 'node', outfile: path.join(tmp, 'pairs.mjs'), logLevel: 'error', loader: { '.css': 'empty' },
      nodePaths: [path.join(here, '../node_modules')],
      define: { 'import.meta.env': '{"BASE_URL":"./","DEV":false,"MODE":"production"}' },
      banner: { js: 'globalThis.window ??= globalThis; globalThis.document ??= { documentElement: { dataset: {} }, addEventListener() {}, querySelector() { return null; } }; globalThis.location ??= { hash: "", search: "", href: "http://localhost/" }; globalThis.addEventListener ??= () => {}; globalThis.matchMedia ??= () => ({ matches: false, addEventListener() {} });' },
    });
    const { decodePairs } = await import(pathToFileURL(path.join(tmp, 'pairs.mjs')).href);
    const raw = files.find((f) => f.group === 'crude-oil');
    const crude = decodePairs(raw);
    const of = (o, d) => crude.find((x) => x.o === o && x.d === d);
    assert.deepEqual(of('ARE', 'USA').customs, raw.customs.discharge, 'an import: the statistic of the arrivals');
    assert.equal(of('SAU', 'CHN').customs, null, 'a trade without the United States');
    assert.equal(crude.filter((x) => x.customs).length, raw.rows.filter((r) => r[raw.cols.indexOf('f')] & 64).length);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('the pages take the source of a port and the share beside it from one place, and say whose share it is', () => {
  const shared = fs.readFileSync(path.join(here, '../src/components/views/shared.tsx'), 'utf8');
  assert.match(shared, /its district: <span class="num">\{pct\(w, true\)\}/, 'the share is that of the customs district of the port');
  for (const rel of ['views/LaneView.tsx', 'RouteFinder.tsx']) {
    const src = fs.readFileSync(path.join(here, '../src/components', rel), 'utf8');
    assert.match(src, /<DistrictShare w=/, `${rel}: the share is printed by DistrictShare`);
    assert.match(src, rel === 'RouteFinder.tsx' ? /<PortSource p=\{pageOf\(/ : /<PortSource p=\{endPort\(/, `${rel}: the source is the one of endPort`);
    assert.match(src, /\bendPort\(/, `${rel}: pageOf reads it from endPort`);
    assert.doesNotMatch(src, /portAs\(/, `${rel}: no other way to the record of a port`);
  }
});

test('the source line of a block with no share does not speak of shares', () => {
  const src = fs.readFileSync(path.join(here, '../src/components/views/LanePortSplit.tsx'), 'utf8');
  assert.match(src, /\$\{rows\.length \? '; shares computed by the atlas' : ''\}/);
});

test('endPorts: the measured end with its shares, the other end with the ports of the options, and a lane that is not measured as it is listed', () => {
  const lane = { portBasis: 'measured', d: 'USA', load: ['?COCTG'], discharge: ['USPHL'], w: 0.4, opts: [{ load: 'COBUN', discharge: 'USLAX', w: 0.18 }] };
  assert.deepEqual(real.endPorts(lane, 'discharge'), [{ id: 'USPHL', w: 0.4 }, { id: 'USLAX', w: 0.18 }]);
  assert.deepEqual(real.endPorts(lane, 'load'), [{ id: '?COCTG', w: null }, { id: 'COBUN', w: null }]);
  assert.deepEqual(real.endPorts({ ...lane, opts: [{ load: '?COCTG', discharge: 'USLAX', w: 0.18 }] }, 'load'), [{ id: '?COCTG', w: null }]);
  // an open lane says that its first port is the principal gateway and gives the others with their distances
  const open = { portBasis: 'open', d: 'KOR', load: ['AUFRE'], discharge: ['KRPUS'], opts: [{ load: 'AUBNE', discharge: 'KRPUS', w: null }] };
  assert.deepEqual(real.endPorts(open, 'load'), [{ id: 'AUFRE', w: null }]);
});
test('the sentence on a port that is not known is about a part of the trade where another port of the same end is known', () => {
  assert.equal(unknownPortNote(true, false), 'No page that the atlas has read names the loading port of this trade: its line starts at a point on the coast, and the distance is approximate.');
  assert.equal(unknownPortNote(true, false, true), 'No page that the atlas has read names the loading port of a part of this trade: its line starts at a point on the coast, and the distance is approximate.');
  assert.match(unknownPortNote(true, true), /names the ports of this trade: its line starts and ends/);
  assert.equal(unknownPortNote(false, false), null);
});
test('a country page says of a passage whose share it cannot give that some of the cargo may cross it', () => {
  const src = fs.readFileSync(path.join(here, '../src/components/views/CountryBlocks.tsx'), 'utf8');
  assert.match(src, /\{may\.length > 0 && \(\s+<span class="cp-pass">\s+\{via\.length > 0 && ' · '\}part of it may cross, share not given:/);
  assert.match(src, /const via = \(x\.via \?\? \[\]\)\.slice\(0, 4\);/);
  assert.match(src, /<Passages via=\{via\} may=\{x\.viaMay\?\.slice\(0, 4\)\} \/>/);
  // the note under the block says why there is no share, also on a page where every such passage stands in that part
  assert.match(src, /\|\| \[\.\.\.fr\.exports, \.\.\.fr\.imports\]\.some\(\(x\) => x\.viaMay\);/);
  assert.match(src, /a passage that part of the cargo may cross is then named without one, four at most\./);
  // the crude oil of the Emirates can load at Fujairah, outside Hormuz, or at Das Island, inside
  const are = JSON.parse(fs.readFileSync(path.join(here, '../../data/countries/profiles/ARE.json'), 'utf8')).freight.exports.find((x) => x.g === 'crude-oil');
  assert.equal(are.viaMay[0], 'hormuz');
});
test('the page of a lane kept for its history says whose year its ports are', () => {
  const view = fs.readFileSync(path.join(here, '../src/components/views/LaneView.tsx'), 'utf8');
  assert.match(view, /\{lane\.set === 'history' && \[\.\.\.loads, \.\.\.discharges\]\.some\(\(x\) => file\.ports\[x\.id\] && !file\.ports\[x\.id\]\.unknown\) && \(/, 'only where the page names a port');
  assert.match(view, /These are the ports of the trades of \{file\.y\}\. In the years of this lane the cargo may have used another port\./);
  const method = fs.readFileSync(path.join(here, '../../METHODOLOGY.md'), 'utf8').replace(/\s+/g, ' ');
  assert.ok(method.includes('The page of a lane of this kind that names a port says that its ports are those of the trades of 2024, and that the cargo may have used another one in the years of the lane'));
});
test('the country page of the United States has the districts of its imports beside those of its exports', () => {
  const file2 = JSON.parse(fs.readFileSync(path.join(here, '../../data/freight/port-split/usa-discharge.json'), 'utf8'));
  for (const g of Object.keys(file2.groups)) {
    const e = real.allEntry(file2, g);
    assert.ok(e && real.topRows(e, file2.places).length > 0, g);
    // the sellers of the lanes are a part of all the sellers
    const sum = (rows) => rows.reduce((a, [, v]) => a + v, 0);
    assert.ok(sum(e.rows) >= Object.values(file2.groups[g].from).reduce((a, rows) => a + sum(rows), 0) * 0.999, `${g}: all the sellers against those of the lanes`);
  }
  const blocks = fs.readFileSync(path.join(here, '../src/components/views/CountryBlocks.tsx'), 'utf8');
  assert.match(blocks, /side="exports" split=\{split\}/);
  assert.match(blocks, /side="imports" split=\{arrivals\}/);
  assert.match(blocks, /\{split && <SplitLine x=\{x\} split=\{split\} \/>\}/);
});
test('measuredSide and measuredPorts: the ports of the United States with the shares of their districts, at the end where they are', () => {
  const out = { portBasis: 'measured', d: 'CHN', load: ['A'], discharge: ['X'], w: 0.4, opts: [{ load: 'B', discharge: 'X', w: 0.3 }, { load: 'A', discharge: 'Y', w: null }] };
  const home = { portBasis: 'measured', d: 'USA', load: ['X'], discharge: ['A'], w: 0.4, opts: [{ load: 'X', discharge: 'B', w: 0.3 }, { load: 'Y', discharge: 'A', w: null }] };
  const both = [{ id: 'A', w: 0.4 }, { id: 'B', w: 0.3 }];
  assert.equal(real.measuredSide(out), 'load');
  assert.equal(real.measuredSide(home), 'discharge');
  assert.deepEqual([real.measuredPorts(out, 'load'), real.measuredPorts(out, 'discharge')], [both, []]);
  assert.deepEqual([real.measuredPorts(home, 'discharge'), real.measuredPorts(home, 'load')], [both, []]);
  for (const portBasis of ['open', 'single', 'rule', undefined]) {
    assert.equal(real.measuredSide({ ...home, portBasis }), null);
    assert.deepEqual(real.measuredPorts({ ...home, portBasis }, 'discharge'), []);
  }
});
