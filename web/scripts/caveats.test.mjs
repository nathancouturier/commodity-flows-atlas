/**
 * The caveats of data/freight/caveats.json on the site (src/lib/caveats.ts): which one applies to a pair, by the rule with which the builders tag the lanes and the pairs, what it
 * says under one seller, and what the pages say of a cargo that its importer declares twice (kind "counted-twice", check K15 of pipeline/trade/checks.py): the tables of the
 * commodity, the profile of the importer and of its sellers, the lanes. The figures of its texts are those the pages print.
 * `node --test web/scripts/caveats.test.mjs`.
 */
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';
import { beyondWarning, caveatFor, caveatText } from '../src/lib/caveats.ts';
import { allTables, pageTables } from '../src/lib/commodityTables.ts';
import { fmt } from '../src/lib/figureText.ts';
import { LANE_GROUPS } from '../src/lib/laneGroups.ts';
import { pieces } from '../src/lib/notesOnce.ts';

const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), 'utf8');
const data = (p) => JSON.parse(readFileSync(new URL(`../../data/${p}`, import.meta.url), 'utf8'));

// ---------------------------------------------------------------- the rule, on a made file
const MADE = {
  origin: { kind: 'unrecorded', text: 'origin', group: 'sulphur', o: 'AAA', d: null },
  cargo: { kind: 'counted-twice', text: 'cargo', group: 'sulphur', o: null, d: 'MMM', y: 2024, pairs: { AAA: { n: 'from A', v: 2, once: 1 }, BBB: { n: 'from B' } } },
  pair: { kind: 'unrecorded', text: 'pair', group: 'sulphur', o: 'BBB', d: 'MMM' },
};
const idFor = (file, ...pair) => caveatFor(file, ...pair)?.id ?? null;

test('an entry for the pair wins over one for the cargo of its importer, which wins over one for the origin, in any order of the file', () => {
  for (const file of [MADE, Object.fromEntries(Object.entries(MADE).reverse())]) {
    assert.equal(idFor(file, 'sulphur', 'BBB', 'MMM'), 'pair');
    assert.equal(idFor(file, 'sulphur', 'AAA', 'MMM'), 'cargo');
    assert.equal(idFor(file, 'sulphur', 'AAA', 'CCC'), 'origin', 'another buyer of the same seller');
    assert.equal(idFor(file, 'sulphur', 'CCC', 'MMM'), null, 'a seller that the entry does not name');
    assert.equal(idFor(file, 'ammonia', 'AAA', 'MMM'), null, 'another cargo');
    assert.equal(idFor(file, 'sulphur', 'MMM', 'AAA'), null, 'the other way round');
  }
  assert.equal(caveatFor(null, 'sulphur', 'AAA', 'MMM'), null);
});

test('under one seller an entry about a cargo says its sentence on that pair, any other entry its text', () => {
  assert.equal(caveatText(MADE.cargo, 'AAA'), 'from A');
  assert.equal(caveatText(MADE.cargo, 'CCC'), 'cargo');
  assert.equal(caveatText(MADE.origin, 'AAA'), 'origin');
  assert.equal(caveatText(MADE.pair, 'BBB'), 'pair');
});

test('a note that opens with the warning printed above it says only the rest', () => {
  assert.equal(beyondWarning('Counted twice. In 2024, 2.0 times 2023', 'Counted twice'), 'In 2024, 2.0 times 2023');
  assert.equal(beyondWarning('Counted twice', 'Counted twice'), undefined);
  assert.equal(beyondWarning('Another note', 'Counted twice'), 'Another note');
  assert.equal(beyondWarning('Another note', undefined), 'Another note');
  assert.equal(beyondWarning(undefined, 'Counted twice'), undefined);
  // the answer of the Route finder reads both
  assert.match(src('components/RouteFinder.tsx'), /const warning = cav && caveatText\(cav, pair\.o\);\s+const more = beyondWarning\(note, warning\);/);
});

// ---------------------------------------------------------------- the files of the atlas
const caveats = data('freight/caveats.json');
const groups = readdirSync(new URL('../../data/freight/pairs/', import.meta.url)).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5));

test('the site finds the caveat that the builders tagged, on every lane and on every pair, and none where they tagged none', () => {
  let pairs = 0;
  let lanes = 0;
  for (const g of groups) {
    const doc = data(`freight/pairs/${g}.json`);
    const ix = Object.fromEntries(doc.cols.map((c, i) => [c, i]));
    for (const r of doc.rows) {
      pairs++;
      assert.equal(!!caveatFor(caveats, g, r[ix.o], r[ix.d]), !!(r[ix.f] & 2), `${g} ${r[ix.o]}-${r[ix.d]}`);
    }
    for (const l of data(`freight/lanes/${g}.json`).lanes) {
      lanes++;
      if (l.flow.v > 0) assert.equal(idFor(caveats, g, l.o, l.d), l.caveat ?? null, l.id);
    }
  }
  assert.ok(pairs > 10000 && lanes > 1000, `${pairs} pairs and ${lanes} lanes read`);
});

// ---------------------------------------------------------------- a cargo counted twice, on the pages
const TWICE = Object.entries(caveats).filter(([, e]) => e.kind === 'counted-twice');
const HELD = /UN Comtrade|Office des Changes|OCP S\.A\./;
const names = Object.fromEntries(data('countries/index.json').map((c) => [c.c, c.name.replace(/^The /, 'the ')]));
const profile = (c) => data(`countries/profiles/${c}.json`);
/** The page of a group with its two customs tables: a page whose main group it is, or the extra tables of another ("ammonia-imports" of the nitrogen page). */
function pageOf(group) {
  for (const { id } of data('commodities/index.json')) {
    if (!LANE_GROUPS[id]?.includes(group)) continue;
    const tables = Object.fromEntries(allTables(pageTables(data(`commodities/${id}.json`), id)).map((t) => [t.key, t.data]));
    const [x, m] = tables[`${group}-imports`] ? [`${group}-exports`, `${group}-imports`] : ['exports', 'imports'];
    return { id, exports: tables[x], imports: tables[m], keys: [x, m], flows: data(`commodities/${id}.json`).flows ?? [] };
  }
  return null;
}

test("Morocco's imports of sulphur and of ammonia are the two cargoes that the atlas shows as counted twice in 2024", () => {
  // the reading of UN Comtrade is about one year: a customs file of another latest year has no such entry until it is read again (docs/UPDATING.md)
  if (data('freight/lanes/sulphur.json').y !== 2024) return;
  assert.deepEqual(TWICE.map(([id, e]) => [id, e.group, e.o, e.d, e.y, e.check]).sort(), [
    ['double-ammonia-mar', 'ammonia', null, 'MAR', 2024, 'K15'],
    ['double-sulphur-mar', 'sulphur', null, 'MAR', 2024, 'K15'],
  ]);
});

for (const [id, e] of TWICE) {
  const page = pageOf(e.group);
  const [first, ...rest] = pieces(e.text).map((p) => p.text);

  test(`${id}: the text says in its first sentence that the tonnage is probably counted twice, with the figures that the page prints, then gives the sellers' and their source`, () => {
    const h = data(`commodities/history/${page.id}.json`).t[page.keys[1]];
    const mine = (y) => h.c[e.d][h.years.indexOf(y)];
    assert.match(first, new RegExp(`^${names[e.d]}'s? \\S+ imports of ${e.y} are probably counted twice: `));
    const row = page.imports.rows.find((r) => r.c === e.d);
    assert.equal(mine(e.y), row.v, 'the history of the table ends with its row');
    assert.ok(first.includes(`: ${fmt(row.v)} ${page.imports.u} here, against ${fmt(mine(e.y - 1))} ${page.imports.u} in ${e.y - 1} (CEPII BACI)`), `${first} | ${fmt(row.v)} | ${fmt(mine(e.y - 1))}`);
    assert.doesNotMatch(first, HELD, 'the first sentence is whole without the sources that a file or a static page leaves out');
    assert.match(rest.join('. '), /the sellers declare [\d.]+ Mt and .+ [\d.]+ Mt: .+ [\d.]+ against [\d.]+ Mt.*\(source: UN Comtrade, read on \d{1,2} [A-Z][a-z]+ \d{4}\)/);
  });

  test(`${id}: the table of importers carries the text, that of exporters its own, each for the year ${e.y}`, () => {
    assert.equal(page.imports.caveat, e.text);
    assert.equal(page.exports.caveat, e.exporters);
    for (const t of [page.imports, page.exports]) {
      assert.equal(t.y, e.y);
      assert.deepEqual(t.caveatYears, [e.y], 'the other years of the table do not have the warning');
      assert.equal(t.caveatShort, undefined, 'a short form would put the warning on the line of every country (caveat_concerns in build_profiles.py)');
    }
    assert.doesNotMatch(pieces(e.exporters)[0].text, HELD);
  });

  test(`${id}: each seller counted twice says so on its row of the table and on the lanes, and a seller whose figure is its own declaration does not`, () => {
    const lanes = data(`freight/lanes/${e.group}.json`).lanes.filter((l) => l.d === e.d);
    let marked = 0;
    for (const [o, p] of Object.entries(e.pairs)) {
      const row = page.exports.rows.find((r) => r.c === o);
      const lane = lanes.find((l) => l.o === o);
      const again = p.v !== undefined;
      if (row) assert.equal((row.n ?? '').includes(p.n), again, `${o}: row`);
      if (lane) {
        assert.equal(lane.caveat, id, lane.id);
        assert.equal((lane.flow.n ?? '').includes(p.n), again, `${lane.id}: note`);
        assert.equal(lane.histFlags?.[e.y] === 'check', again, `${lane.id}: the mark on the bar of ${e.y}`);
        if (again) assert.match(lane.histNotes[e.y], /^Probably counted twice: [\d.]+ Mt counted once \(/, lane.id);
      }
      if (!again) continue;
      marked++;
      assert.ok(p.v >= 1.5 * p.once, `${o}: ${p.v} against ${p.once}`);
      const flow = page.flows.find((f) => f.o === o && f.d === e.d && f.caveat === id);
      if (flow) assert.ok(flow.n.includes(pieces(p.n)[0].text), `${o}: the flow of the page`);
    }
    assert.ok(marked >= 3, `${marked} sellers counted twice`);
  });

  test(`${id}: the profile of the importer prints the text under its line, and the profile of a seller the sentence on the pair`, () => {
    const line = profile(e.d).imports.find((x) => x.s === 'baci' && x.y === e.y && x.warn === e.text);
    assert.ok(line, `${e.d} has the text under a line of its imports`);
    assert.equal(fmt(line.v), fmt(page.imports.rows.find((r) => r.c === e.d).v));
    let sellers = 0;
    for (const [o, p] of Object.entries(e.pairs)) {
      const lines = (profile(o).exports ?? []).filter((x) => x.s === 'baci' && x.y === e.y && [x.n, x.warn].some((t) => t?.includes(e.text) || t?.includes(e.exporters)));
      assert.deepEqual(lines.map((x) => x.k), [], `${o}: the text on the importer is not on the line of a seller`);
      if (p.v !== undefined && (profile(o).exports ?? []).some((x) => x.n?.includes(p.n))) sellers++;
    }
    assert.ok(sellers >= 3, `${sellers} sellers have the sentence under their line`);
  });
}
