/**
 * The first part of a passage page (src/lib/passageCargo.ts, components/PassageCargo.tsx, components/views/ChokepointView.tsx): the countries of the cargo
 * that the atlas routes through the passage, with what has to cross kept apart from what may, the largest lanes, and the notes of the page said once.
 * `node --test web/scripts/passage-cargo.test.mjs`.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { countrySums, estimateFacts, estimateNote, flowNotes, hasToCross, mainLanes, mostlyMay, twiceSums, typeTexts, wholeOf } from '../src/lib/passageCargo.ts';

const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), 'utf8');
const data = (p) => JSON.parse(readFileSync(new URL(`../../data/${p}`, import.meta.url), 'utf8'));

// ---------------------------------------------------------------- countries and lanes
const ROWS = [
  ['crude-oil', 'SAU', 'CHN', 70, 1],
  ['crude-oil', 'SAU', 'USA', 12, 0],
  ['crude-oil', 'IRQ', 'CHN', 60, 1],
  ['lng', 'QAT', 'JPN', 15, 1],
  ['lng', 'QAT', 'CHN', 5, 1],
  ['crude-oil', 'ARE', 'JPN', 40, 0],
];

test('the sums by country keep what has to cross apart from what may: "at least" is the first, "up to" adds the second', () => {
  assert.deepEqual(countrySums(ROWS, 'from'), [
    { c: 'SAU', lo: 70, hi: 82 },
    { c: 'IRQ', lo: 60, hi: 60 },
    { c: 'QAT', lo: 20, hi: 20 },
    { c: 'ARE', lo: 0, hi: 40 },
  ]);
  assert.deepEqual(countrySums(ROWS, 'to'), [
    { c: 'CHN', lo: 135, hi: 135 },
    { c: 'JPN', lo: 15, hi: 55 },
    { c: 'USA', lo: 0, hi: 12 },
  ]);
});

test('a row without a fifth element is a mapped lane: it crosses', () => {
  assert.equal(hasToCross(['coal', 'AUS', 'CHN', 3]), true);
  assert.equal(hasToCross(['coal', 'AUS', 'CHN', 3, 1]), true);
  assert.equal(hasToCross(['coal', 'AUS', 'CHN', 3, 0]), false);
});

test('a row that is a part of its pair says of what tonnage, in the largest lanes, in the list of a commodity and in the CSV', () => {
  assert.equal(wholeOf(['crude-oil', 'COL', 'USA', 1.68, 0, 9.96]), 9.96);
  assert.equal(wholeOf(['crude-oil', 'COL', 'USA', 9.96, 1]), null);
  // of the data: Colombia's crude for the west coast is a part of the lane, and so is every row of a pair that has two
  const rows = data('freight/chokepoint-lanes/panama.json').chokepoints.panama;
  const col = rows.find((r) => r[0] === 'crude-oil' && r[1] === 'COL' && r[2] === 'USA');
  const lane = data('freight/lanes/crude-oil.json').lanes.find((l) => l.id === 'crude-oil:COL-USA');
  assert.ok(Math.abs(wholeOf(col) - lane.flow.v) < 0.01 && col[3] < wholeOf(col) / 2, JSON.stringify(col));
  const seen = new Map();
  for (const r of rows) seen.set(r.slice(0, 3).join(), [...(seen.get(r.slice(0, 3).join()) ?? []), r]);
  for (const [k, two] of seen) if (two.length > 1) assert.ok(two.every((r) => wholeOf(r) > r[3]), k);
  assert.match(src('components/PassageCargo.tsx'), /part of \{mt3\(whole\)\} Mt/);
  const view = src('components/views/ChokepointView.tsx');
  assert.match(view, /part of \{tonnes\(wholeOf\(r\)!, small\(g\)\)\}/);
  assert.match(view, /'volume_mt', 'pair_volume_mt', 'share_of_commodity_seaborne_pct'/);
  assert.match(view, /m\?\.y \?\? doc\.y, v, wholeOf\(r\) \?\? v,/);
});

test('where under a tenth of the cargo has to cross, what may cross ranks the countries and leads the lanes', () => {
  const strait = [['iron-ore', 'BRA', 'CHN', 100, 0], ['iron-ore', 'AUS', 'CHN', 300, 0], ['coal', 'IDN', 'PHL', 5, 1], ['coal', 'BRA', 'PHL', 2, 1]];
  assert.equal(mostlyMay(strait), true);
  assert.equal(mostlyMay(ROWS), false);
  assert.deepEqual(countrySums(strait, 'from').map((x) => x.c), ['AUS', 'BRA', 'IDN']);
  assert.deepEqual(mainLanes(strait, 7, 3).map((x) => x.sure), [false, true]);
  // the countries are ranked by what has to cross in every other passage
  assert.deepEqual(mainLanes(ROWS, 7, 3).map((x) => x.sure), [true, false]);
});

test('the main lanes are the largest pairs of each part, never mixed, and a part with none is left out', () => {
  const [must, may] = mainLanes(ROWS, 2, 1);
  assert.deepEqual(must.rows.map((r) => r[3]), [70, 60]);
  assert.deepEqual(may.rows.map((r) => r[3]), [40]);
  assert.equal(mainLanes(ROWS.filter((r) => r[4]), 7, 3).length, 1);
  assert.deepEqual(mainLanes([], 7, 3), []);
});

test('the sums by country say when a cargo that crosses the passage is probably counted twice, once for the passage, with the countries whose cargo it is', () => {
  assert.equal(twiceSums([], 2024), null);
  assert.equal(twiceSums(['Morocco'], 2024), 'The sums of Morocco and of some of its partners hold cargo of 2024 that is probably counted twice: see the Atlas estimates below, by commodity.');
  assert.equal(twiceSums(['Morocco', 'Chad', 'Peru'], 2024), 'The sums of Morocco, Chad and Peru and of some of their partners hold cargo of 2024 that is probably counted twice: see the Atlas estimates below, by commodity.');
  // above the list of the exporters, from the countries that the estimates of the passage name (`once.of`)
  const view = src('components/views/ChokepointView.tsx');
  assert.match(view, /const twice = twiceSums\(\[\.\.\.new Set\(\(cp\.estimates \?\? \[\]\)\.flatMap\(\(e\) => e\.once\?\.of \?\? \[\]\)\)\]\.map\(countryName\), cargoYear\);/);
  assert.equal(view.split('{twice && <div class="table-caveat">{twice}</div>}').length, 2);
  const cps = data('freight/chokepoints.json');
  const held = cps.filter((c) => c.estimates?.some((e) => e.once?.of));
  if (!Object.values(data('freight/caveats.json')).some((e) => e.kind === 'counted-twice')) return assert.equal(held.length, 0);
  assert.ok(held.length >= 6 && held.length < cps.length, `${held.length} passages`);
  assert.ok(!held.some((c) => c.id === 'panama'), 'no such cargo crosses Panama');
});

test('every passage of the data: the sums by exporter and by importer are the sum of the rows, and no ceiling is under its floor', () => {
  const ids = data('freight/chokepoints.json').map((c) => c.id);
  let n = 0;
  for (const id of ids) {
    let doc;
    try {
      doc = data(`freight/chokepoint-lanes/${id}.json`);
    } catch {
      continue;
    }
    const rows = doc.chokepoints[id] ?? [];
    if (!rows.length) continue;
    n++;
    const total = (sure) => rows.filter((r) => !sure || hasToCross(r)).reduce((a, r) => a + r[3], 0);
    for (const end of ['from', 'to']) {
      const list = countrySums(rows, end);
      const sum = (k) => list.reduce((a, r) => a + r[k], 0);
      assert.ok(Math.abs(sum('lo') - total(true)) < 0.02, `${id} ${end}: at least`);
      assert.ok(Math.abs(sum('hi') - total(false)) < 0.02, `${id} ${end}: up to`);
      for (const r of list) assert.ok(r.hi >= r.lo, `${id} ${end} ${r.c}`);
    }
  }
  assert.ok(n >= 15, `${n} passages with rows read`);
});

// ---------------------------------------------------------------- the notes of the estimates
const DEFINITION =
  'every recorded seaborne pair whose assumed route has to cross this passage. Pairs that can use a parallel passage of similar length or a port on another coast, mixed sea-and-land pairs and trades that customs data do not record are not in it (CEPII BACI 2024, Atlas routing)';
const OIL =
  `at least 509 Mt of 1,874 Mt of seaborne crude oil: ${DEFINITION}. 0.873 Mt of seaborne crude oil could not be routed (no gateway, no sourced transit port, or one port at both ends). ` +
  'Exports that customs data do not record for 2024, or record only in part, are missing: Iran and Russia (see the caveat of each origin; before the gap, the routes to their main buyers cross this passage or may cross it)';
const MIXED = '1.42 Mt of steel that moves both by sea and overland (split not known) may cross it by sea and is not counted';
const OIL_UP =
  'up to 751 Mt: adds the pairs that may cross it or a parallel passage of similar length, or may load or discharge on another coast (largest: the United Arab Emirates 184 Mt, Saudi Arabia 57.5 Mt)';
const CAP =
  "up to 104 Mt may cross it: capped at IMF PortWatch's estimate of the cargo of all tanker ships through the passage in 2024 (104 Mt, IMF PortWatch, data adapted) less the 'at least' tonnage of the atlas's other tanker groups (0.163 Mt), which this cargo cannot exceed; without the cap, 215 Mt: adds the pairs that may cross it or a parallel passage of similar length, or may load or discharge on another coast (largest: the United States 67.5 Mt)";

test('the note of an estimate keeps its figures and leaves out what the page says once', () => {
  assert.equal(
    estimateNote(OIL, OIL_UP),
    'at least 509 Mt of 1,874 Mt of seaborne crude oil. 0.873 Mt of seaborne crude oil could not be routed; up to 751 Mt (largest origins of what may cross: the United Arab Emirates 184 Mt, Saudi Arabia 57.5 Mt)',
  );
  assert.equal(
    estimateNote('no cargo has to cross it: no recorded seaborne pair of the 5.04 Mt of seaborne spodumene has an assumed route that has to cross this passage (CEPII BACI 2024, Atlas routing)', CAP),
    'none of the 5.04 Mt of seaborne spodumene has to cross it; up to 104 Mt may cross it, capped: 104 Mt less 0.163 Mt; without the cap, 215 Mt (largest origins of what may cross: the United States 67.5 Mt)',
  );
  assert.equal(
    estimateNote(`at least 60 Mt of 287 Mt of seaborne steel: ${DEFINITION}. 2.85 Mt of seaborne steel could not be routed (no gateway, no sourced transit port, or one port at both ends). ${MIXED}`),
    'at least 60 Mt of 287 Mt of seaborne steel. 2.85 Mt of seaborne steel could not be routed. 1.42 Mt moves both by sea and overland',
  );
  assert.equal(estimateNote(undefined, undefined), '');
});

test('a note in other words than the builder\'s stays whole', () => {
  const n = 'at least 4 Mt of 9 Mt of seaborne ore, by another rule (a source of 2024)';
  assert.equal(estimateNote(n), n);
  assert.deepEqual(estimateFacts([{ name: 'ore', n }]), { missing: null, notRouted: null, mixed: null, cap: null });
});

test('what the notes share is said once, with the commodities it concerns', () => {
  const f = estimateFacts([{ name: 'crude oil', n: OIL, hi: OIL_UP }, { name: 'LPG', n: OIL.replace('Iran and Russia', 'Iran').replaceAll('crude oil', 'LPG') }, { name: 'refined products', n: '', hi: CAP }]);
  assert.equal(
    f.missing,
    'Exports that customs data do not record for 2024, or record only in part, are missing: Iran (crude oil and LPG), Russia (crude oil). Before the gap, the routes to their main buyers cross this passage or may cross it.',
  );
  assert.equal(f.notRouted, 'A cargo that could not be routed has no gateway, no sourced transit port, or one port at both ends.');
  assert.equal(f.mixed, null);
  assert.equal(estimateFacts([{ name: 'steel', n: `at least 60 Mt of 287 Mt of seaborne steel. ${MIXED}` }]).mixed, 'A cargo that moves both by sea and overland (split not known) may cross the passage by sea: it is not counted.');
  assert.match(f.cap, /^Capped at PortWatch volume: .+ in 2024 \(data adapted\), less, where a second tonnage stands beside it, the 'at least' tonnage of the atlas's other groups of that type\.$/);
});

test('every estimate of the data follows the words these rules read: the definition of "at least" and the reasons are out of each note', () => {
  let n = 0;
  let mixed = 0;
  for (const c of data('freight/chokepoints.json')) {
    const facts = estimateFacts((c.estimates ?? []).map((e) => ({ name: e.k, n: e.f.n, hi: e.hi?.n })));
    let here = 0;
    for (const e of c.estimates ?? []) {
      n++;
      const t = estimateNote(e.f.n, e.hi?.n);
      assert.doesNotMatch(t, /every recorded seaborne pair|see the caveat of each origin|which this cargo cannot exceed|adds the pairs that may cross it|no sourced transit port|split not known|has an assumed route/, `${c.id} ${e.p ?? e.k}: ${t}`);
      // the amount of the cargo whose split by mode is not known stays on its row
      const amount = /([\d.,]+ (?:Mt|kt)) of [^.]+? that moves both by sea and overland/.exec(e.f.n ?? '')?.[1];
      if (!amount) continue;
      here++;
      assert.ok(t.includes(`${amount} moves both by sea and overland`), `${c.id} ${e.p ?? e.k}: ${t}`);
    }
    assert.equal(!!facts.mixed, here > 0, `${c.id}: the rule is said when a row needs it`);
    mixed += here;
  }
  assert.ok(n > 100, `${n} estimates read`);
  assert.ok(mixed > 100, `${mixed} rows with a cargo that moves both by sea and overland`);
});

test('the notes on the ship types: the clause that every line ends with is said once, and a reason leaves out what stands above it', () => {
  const route = 'the atlas routes cargo on the normal itinerary, so this is the tonnage of the normal route, not the 2024 traffic';
  const t = typeTexts([
    { line: `Dry bulk: 312 Mt, above IMF PortWatch's 184 Mt; ${route}.`, n: `IMF PortWatch's volume is an estimate made from ship movements (184 Mt in 2024). ${route[0].toUpperCase()}${route.slice(1)}. The figures are not capped here for these groups` },
    { line: `Tanker: 351 Mt, above IMF PortWatch's 226 Mt; ${route}.`, n: `IMF PortWatch's volume is an estimate made from ship movements (226 Mt in 2024). ${route[0].toUpperCase()}${route.slice(1)}. The figures are not capped here for these groups` },
  ]);
  assert.deepEqual(t.lines, ["Dry bulk: 312 Mt, above IMF PortWatch's 184 Mt.", "Tanker: 351 Mt, above IMF PortWatch's 226 Mt."]);
  assert.equal(t.common, `In both cases ${route}.`);
  assert.deepEqual(t.reasons, [
    "IMF PortWatch's volume is an estimate made from ship movements (184 Mt in 2024). The figures are not capped here for these groups",
    "IMF PortWatch's volume is an estimate made from ship movements (226 Mt in 2024)",
  ]);
  // one ship type: its line stays whole
  assert.deepEqual(typeTexts([{ line: 'Tanker: 828 Mt; the ports or routes the atlas assumes may overstate the passage.', n: 'x' }]), {
    lines: ['Tanker: 828 Mt; the ports or routes the atlas assumes may overstate the passage.'], common: null, reasons: ['x'],
  });
});

test("what PortWatch's volume is stands with the first ship type, and a reason does not draw the conclusion of its line again: every passage", () => {
  let types = 0;
  let above = 0;
  for (const c of data('freight/chokepoints.json')) {
    const notes = Object.values(c.typeNotes ?? {});
    if (!notes.length) continue;
    const t = typeTexts(notes);
    const all = [...t.lines, t.common ?? '', ...t.reasons].join(' ');
    assert.equal(all.split('is an estimate made from ship movements').length, 2, c.id);
    assert.ok(all.split('overstate the passage').length <= 2, c.id);
    notes.forEach((x, i) => {
      types += 1;
      // each type keeps the figures of its volume: the year and the best year
      const figures = /ship movements \(([^)]+)\)/.exec(x.n)[1];
      assert.ok(t.reasons[i].includes(figures), `${c.id}: ${figures}`);
      if (i) assert.equal(t.reasons[i].indexOf(`PortWatch's volume: ${figures}`), 0, c.id);
      if (/probably overstate the passage/.test(x.line)) {
        above += 1;
        assert.match(t.lines[i], /; the ports, routes or ship types the atlas assumes probably overstate the passage\.$/, c.id);
        assert.match(t.reasons[i], /not all the cargo these ships carry; no alert of the atlas explains a tonnage above it(?:\. |$)/, c.id);
      }
    });
  }
  assert.ok(types >= 5 && above >= 1, 'the data hold both cases');
});

test('the notes of the published flows: under the tile of the latest figure, not again in the list, and one document for the numbered tables', () => {
  const what = 'crude oil and condensate and petroleum products, both directions';
  const f = flowNotes([what, 'LNG in billion cubic feet a day, both directions'], [`${what}; Short-Term Energy Outlook, Table 3`, 'LNG in billion cubic feet a day, both directions; Short-Term Energy Outlook, Table 5', `${what}; Short-Term Energy Outlook, Table 3`]);
  assert.deepEqual(f, { tiles: [what, 'LNG in billion cubic feet a day, both directions'], rows: ['Table 3', 'Table 5', 'Table 3'], tables: 'Short-Term Energy Outlook' });
});

// ---------------------------------------------------------------- the page
const view = src('components/views/ChokepointView.tsx');
const page = view.slice(view.indexOf('export default function ChokepointView'), view.indexOf('/** The heading of a loaded passage. */'));
const at = (s) => {
  const i = page.indexOf(s);
  assert.ok(i > 0, `the page holds ${s}`);
  assert.equal(page.indexOf(s, i + 1), -1, `${s} stands once`);
  return i;
};

test('the order of a passage page: the key figures, the exporters, the importers, the lanes, then the folded blocks', () => {
  const order = ['<AlertBanners chokepoints={[cp.id]} />', '<div class="kpis">', '<CargoCountries title="Top exporters"', '<CargoCountries title="Top importers"', '<MainLanes doc=', '<Section title="Ships seen on AIS each week" fold={fold}',
    '<Section title="Published flows" fold={fold}>', '<Section title="Official notices" fold={fold}>', '<Estimates cp={cp}', '<LaneTable doc={lanes}', '<Section title="Physical limits" fold={fold}>', '<Section title="Alternatives" fold={fold}>',
    '<Section title="Related events" fold={fold}>'].map(at);
  assert.deepEqual(order, [...order].sort((a, b) => a - b));
  // a passage without cargo has a short page: its blocks stay open, and what the passage is stands under the key figures instead of in a block of its own
  assert.match(page, /const fold = hasCargo \|\| !!cp\.estimates\?\.length;/);
  assert.match(page, /\{!fold && <div class="section"><Summary cp=\{cp\} \/><\/div>\}/);
  assert.match(page, /\{fold && <Section title="About this passage" fold><Summary cp=\{cp\} \/><\/Section>\}/);
});

test('nothing is put above something on screen: the first part of a passage is drawn in one go, and what arrives later keeps its place', () => {
  // the notices are in a block folded under the lanes, which pushes down nothing on screen; on a short page their block is open, so that page waits for them
  assert.match(page, /if \(!catalogueSettled\.value \|\| !alerts \|\| \(cp\.seriesFrom && pw === undefined\) \|\| \(!cp\.estimates\?\.length && notices === undefined\)\)/);
  assert.match(page, /\{events === undefined && !!cp\.events\?\.length && <FoldWait \/>\}/);
  assert.match(page, /\{lanes === undefined && hasCargo && <FoldWait \/>\}\n\s+\{lanes && laneRows && laneRows\.length > 0 && <LaneTable /);
  // the tables of countries and the lanes hold empty rows of the same number while the rows of the passage load
  const cargo = src('components/PassageCargo.tsx');
  assert.match(cargo, /Array\.from\(\{ length: TOP_COUNTRIES \}/);
  assert.match(cargo, /\[TOP_LANES, TOP_OTHER\]\.map\(\(n\) => \(/);
  assert.match(cargo, /Array\.from\(\{ length: n \}, /);
});

test('the definition of the estimate stands once on the page, with its year, in the words the estimates use', () => {
  assert.match(page, /`Atlas estimate, \$\{cargoYear\}, every commodity of the atlas together\.`,\s*fromPairs \? ESTIMATE_DEFINITION :/);
  // the block of the estimates prints it only when the first part did not
  assert.match(view, /\{!said && <div class="muted small"[^>]*>\{ESTIMATE_DEFINITION\}<\/div>\}/);
  assert.match(page, /<Estimates cp=\{cp\} said=\{hasCargo && fromPairs\}/);
  assert.equal(view.match(/\{?ESTIMATE_DEFINITION\b/g).length, 3, 'imported, in the first part, and in the block when the first part has none');
});

test('a tonnage of the first part never stands without its two sources and its year, and the two figures are read aloud with their words', () => {
  const cargo = src('components/PassageCargo.tsx');
  assert.match(cargo, /const cargoSources = \(y: number \| string\) => <SourcesLine items=\{\[\{ s: 'atlas', y \}, \{ s: 'baci', y \}\]\} \/>;/);
  assert.equal(cargo.match(/\{cargoSources\(y\)\}/g).length, 2, 'under the countries and under the lanes');
  assert.match(cargo, /<span class="sr-only"> at least <\/span>/);
  assert.match(cargo, /<span class="sr-only"> up to <\/span>/);
  // the unit of a lane stands in the line above its rows: each row says it to a screen reader
  assert.match(cargo, /<span class="lt-fig">\s*\{mt3\(v\)\}\s*<span class="sr-only"> Mt<\/span>\s*<\/span>/);
});
