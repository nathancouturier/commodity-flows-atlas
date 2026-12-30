/**
 * The caveats of data/freight/caveats.json on the site (src/lib/caveats.ts): which one applies to a pair, by the rule with which the builders tag the lanes and the pairs, what it
 * says of one pair, and what the pages say of a cargo that a country probably declares twice, among its imports or its exports (kind "counted-twice", check K15 of
 * pipeline/trade/checks.py): the tables of the commodity, the profile of the country and of its partners, the lanes. The figures of its texts are those the pages print.
 * `node --test web/scripts/caveats.test.mjs`.
 */
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';
import { beyondWarning, caveatFor, caveatPair, caveatText, closedText, onceText, onceTile, pairLabel, pairSaid } from '../src/lib/caveats.ts';
import { allTables, pageTables } from '../src/lib/commodityTables.ts';
import { fmt } from '../src/lib/figureText.ts';
import { LANE_GROUPS } from '../src/lib/laneGroups.ts';

const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), 'utf8');
const data = (p) => JSON.parse(readFileSync(new URL(`../../data/${p}`, import.meta.url), 'utf8'));

// ---------------------------------------------------------------- the rule, on a made file
const MADE = {
  origin: { kind: 'unrecorded', text: 'origin', group: 'sulphur', o: 'AAA', d: null },
  cargo: { kind: 'counted-twice', text: 'cargo', group: 'sulphur', o: null, d: 'MMM', y: 2024, pairs: { AAA: { n: 'from A', v: 2, once: 1, said: 'counted twice' }, BBB: { n: 'from B', usd: 2, usdOnce: 1, usdSaid: 'counted twice' } } },
  pair: { kind: 'unrecorded', text: 'pair', group: 'sulphur', o: 'BBB', d: 'MMM' },
  exports: { kind: 'counted-twice', text: 'exports', group: 'dap', o: 'MMM', d: null, y: 2024, pairs: { AAA: { n: 'to A', v: 2, once: 1, said: 'counted more than once' }, BBB: { n: 'to B' }, CCC: { n: 'to C', v: 1.3, once: 1, said: 'too high' } } },
  seller: { kind: 'unrecorded', text: 'seller', group: 'dap', o: 'MMM', d: null },
};
const idFor = (file, ...pair) => caveatFor(file, ...pair)?.id ?? null;

test('an entry for the pair wins over one for the cargo of a country that names the partner, which wins over one for the origin, in any order of the file', () => {
  for (const file of [MADE, Object.fromEntries(Object.entries(MADE).reverse())]) {
    assert.equal(idFor(file, 'sulphur', 'BBB', 'MMM'), 'pair');
    assert.equal(idFor(file, 'sulphur', 'AAA', 'MMM'), 'cargo');
    assert.equal(idFor(file, 'sulphur', 'AAA', 'CCC'), 'origin', 'another buyer of the same seller');
    assert.equal(idFor(file, 'sulphur', 'CCC', 'MMM'), null, 'a seller that the entry does not name');
    assert.equal(idFor(file, 'ammonia', 'AAA', 'MMM'), null, 'another cargo');
    assert.equal(idFor(file, 'sulphur', 'MMM', 'AAA'), null, 'the other way round');
    assert.equal(idFor(file, 'dap', 'MMM', 'AAA'), 'exports', 'the cargo of an exporter names its buyers');
    assert.equal(idFor(file, 'dap', 'MMM', 'DDD'), 'seller', 'a buyer that it does not name');
    assert.equal(idFor(file, 'dap', 'AAA', 'MMM'), null, 'the other way round');
  }
  assert.equal(caveatFor(null, 'sulphur', 'AAA', 'MMM'), null);
});

test('of one pair, an entry about a cargo says its sentence on that pair, any other entry its text', () => {
  assert.equal(caveatText(MADE.cargo, 'AAA', 'MMM'), 'from A');
  assert.equal(caveatText(MADE.exports, 'MMM', 'BBB'), 'to B');
  assert.equal(caveatText(MADE.cargo, 'CCC', 'MMM'), 'cargo');
  assert.equal(caveatText(MADE.origin, 'AAA', 'CCC'), 'origin');
  assert.equal(caveatText(MADE.pair, 'BBB', 'MMM'), 'pair');
  assert.equal(caveatPair(MADE.exports, 'MMM', 'AAA').once, 1);
  assert.equal(caveatPair(MADE.pair, 'BBB', 'MMM'), undefined);
  assert.equal(caveatPair(null, 'BBB', 'MMM'), undefined);
});

test('the words on a pair are those of its entry, or its tonnage is the declaration of the partner; a pair without such an entry has none', () => {
  // the value of the second pair is too high and its tonnage is not: the words are about the tonnage, the figure beside them
  assert.deepEqual([['AAA', 'MMM'], ['BBB', 'MMM'], ['CCC', 'MMM']].map((p) => pairSaid(MADE.cargo, ...p)), ['counted twice', undefined, undefined]);
  assert.deepEqual(['AAA', 'BBB', 'CCC'].map((d) => pairSaid(MADE.exports, 'MMM', d)), ['counted more than once', undefined, 'too high']);
  assert.deepEqual(['AAA', 'BBB', 'CCC', 'DDD'].map((d) => pairLabel(MADE.exports, 'MMM', d)), ['probably counted more than once: 1 Mt counted once', "matches the buyer's own declaration", 'probably too high: 1 Mt counted once', undefined]);
  assert.equal(pairLabel(MADE.cargo, 'AAA', 'MMM'), 'probably counted twice: 1 Mt counted once');
  assert.equal(pairLabel(MADE.cargo, 'BBB', 'MMM'), "matches the seller's own declaration");
  assert.equal(pairLabel(MADE.origin, 'AAA', 'CCC'), undefined);
  assert.equal(pairLabel(null, 'AAA', 'CCC'), undefined);
});

test('a line of a country says what its cargo is once counted once: the tonnage and the value, the value alone, or a part', () => {
  assert.equal(onceText({ v: 8.29, usd: 0.916 }), 'probably counted twice: 8.29 Mt, 0.92 bn USD counted once');
  assert.equal(onceText({ v: 3.764, usd: 1.97, part: true }), 'probably counted twice in part: 3.76 Mt, 1.97 bn USD counted once');
  assert.equal(onceText({ usd: 0.441 }), 'value probably counted twice: 0.44 bn USD counted once');
  assert.equal(onceText(undefined), null);
  // the tile of the largest export prints the value alone, in the same words as the line
  assert.equal(onceTile({ v: 3.937, usd: 2.07 }), 'Probably counted twice: 2.07 bn USD counted once');
  assert.equal(onceTile({ v: 3.764, usd: 1.97, part: true }), 'Probably counted twice in part: 1.97 bn USD counted once');
  assert.equal(onceTile({ v: 1.2 }), undefined);
  assert.equal(onceTile(undefined), undefined);
  assert.match(src('components/views/CountryView.tsx'), /note=\{missNote \?\? topExp\.warn \?\? onceTile\(topExp\.once\)\}/);
});

test('a note that opens with the warning printed above it says only the rest', () => {
  assert.equal(beyondWarning('Counted twice. In 2024, 2.0 times 2023', 'Counted twice'), 'In 2024, 2.0 times 2023');
  assert.equal(beyondWarning('Counted twice', 'Counted twice'), undefined);
  assert.equal(beyondWarning('Another note', 'Counted twice'), 'Another note');
  assert.equal(beyondWarning('Another note', undefined), 'Another note');
  assert.equal(beyondWarning(undefined, 'Counted twice'), undefined);
  // the answer of the Route finder reads both
  assert.match(src('components/RouteFinder.tsx'), /const warning = cav && caveatText\(cav, pair\.o, pair\.d\);\s+const more = beyondWarning\(note, warning\);/);
});

test('a warning that a page prints by itself ends with a full stop, whichever text it is', () => {
  assert.equal(closedText('The 2 Mt are probably counted twice'), 'The 2 Mt are probably counted twice.');
  assert.equal(closedText('A text of the registry.'), 'A text of the registry.');
  assert.equal(closedText(undefined), undefined);
  // the box of a lane and the answer of the Route finder print it so; the lane's note is still compared with the sentence as the data have it
  assert.match(src('components/views/LaneView.tsx'), /<p>\{closedText\(warning\)\}<\/p>/);
  assert.match(src('components/views/LaneView.tsx'), /beyondWarning\(lane\.flow\.n, warning\)/);
  assert.match(src('components/RouteFinder.tsx'), /<span>\{closedText\(warning\)\}<\/span>/);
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
/** A tonnage as the texts of the builders print it (`smt` in pipeline/trade/caveats.py), in the digits of the page beside them. */
const mt = (v) => `${fmt(v)} Mt`;
/** The sentences of a text, without the full stop that ends all but the last ("OCP S.A., the phosphate company" has none). */
const sentences = (t) => t.split(/\. (?=[A-Z])/);
const names = Object.fromEntries(data('countries/index.json').map((c) => [c.c, c.name.replace(/^The /, 'the ')]));
const profile = (c) => data(`countries/profiles/${c}.json`);
const has = (t, what) => (t ?? '').includes(what);
/** The words of a cargo before "exports" or "imports", and in the note of a country page. */
const NOUN = {
  sulphur: 'sulphur', ammonia: 'ammonia', dap: 'DAP', 'monoammonium-phosphate': 'MAP', superphosphates: 'superphosphate', 'phosphoric-acid': 'phosphoric acid', 'npk-two-nutrient': 'two-nutrient compound fertiliser', sugar: 'sugar',
};
/** The side of the country and that of its partners, for an entry on its exports or on its imports. */
const sidesOf = (e) => (e.o ? { iso: e.o, side: 'exports', other: 'imports', who: 'buyers', pair: (p) => [e.o, p] } : { iso: e.d, side: 'imports', other: 'exports', who: 'sellers', pair: (p) => [p, e.d] });
/** The page of a cargo, with the table that has the text of the entry (`mine`) and the one that has the text on the other side (`theirs`). */
function pageOf(e) {
  const id = data('commodities/index.json').map((c) => c.id).find((k) => LANE_GROUPS[k]?.includes(e.group));
  const file = data(`commodities/${id}.json`);
  const tables = allTables(pageTables(file, id));
  return { id, file, tables, mine: tables.filter((t) => t.data.caveat === e.text), theirs: tables.filter((t) => t.data.caveat === e.partners) };
}

test('the atlas shows eight cargoes of Morocco as counted twice in 2024, six that it exports and two that it imports', () => {
  // the reading of UN Comtrade is about one year: a customs file of another latest year has no such entry until it is read again (docs/UPDATING.md)
  if (data('freight/lanes/sulphur.json').y !== 2024) return;
  assert.deepEqual(TWICE.map(([id, e]) => [id, e.group, e.o, e.d, e.y, e.check]).sort(), [
    ['double-ammonia-mar', 'ammonia', null, 'MAR', 2024, 'K15'],
    ['double-dap-mar', 'dap', 'MAR', null, 2024, 'K15'],
    ['double-monoammonium-phosphate-mar', 'monoammonium-phosphate', 'MAR', null, 2024, 'K15'],
    ['double-npk-two-nutrient-mar', 'npk-two-nutrient', 'MAR', null, 2024, 'K15'],
    ['double-phosphoric-acid-mar', 'phosphoric-acid', 'MAR', null, 2024, 'K15'],
    ['double-sugar-mar', 'sugar', 'MAR', null, 2024, 'K15'],
    ['double-sulphur-mar', 'sulphur', null, 'MAR', 2024, 'K15'],
    ['double-superphosphates-mar', 'superphosphates', 'MAR', null, 2024, 'K15'],
  ]);
});

/** The sentence on a pair for the row of the partner (`row_text` in pipeline/trade/caveats.py): the opening of the pair's own, the value where it is too high, and both counted once; '' where neither is too high. */
function rowText(e, c) {
  const p = e.pairs[c];
  if (p.said === undefined && p.usdSaid === undefined) return '';
  const value = p.usdSaid && `their value, ${fmt(p.usd)} bn USD`;
  const too = !value ? '' : p.said === p.usdSaid ? `, and so is ${value}` : `, ${p.said ? 'and' : 'but'} ${value}, is probably ${p.usdSaid}`;
  const both = (t, usd) => [p.said && t ? mt(t) : null, p.usdSaid && usd ? `${fmt(usd)} bn USD` : null].filter(Boolean).join(' and ');
  // where the value alone is too high the entry holds no tonnage of the pair, its own or the partner's: the values stand alone
  const theirs = both(p.theirs, p.usdTheirs);
  const once = both(p.once, p.usdOnce);
  const own = (c) => `${names[c]}'${names[c].endsWith('s') ? '' : 's'}`; // without "the": `bare`
  return `${p.n.split(' (CEPII BACI). ')[0]}${too} (CEPII BACI). Counted once, ${p.said ? 'they are' : 'it is'} ${once} in ${own(e.o ?? e.d)} declaration to UN Comtrade${theirs ? `${/ and /.test(once) ? ',' : ''} and ${theirs} in ${own(c)}` : ''}`;
}
/** The sentence on the value of a pair alone (`value_text` in pipeline/trade/caveats.py), for the line of a partner whose tonnage is another source's (sugar: USDA); '' where the value is not too high. */
function valueText(e, c) {
  const p = e.pairs[c];
  if (!p.usdSaid) return '';
  const own = (x) => `${names[x]}'${names[x].endsWith('s') ? '' : 's'}`;
  return `Its value holds ${fmt(p.usd)} bn USD ${e.o ? 'from' : 'to'} ${names[e.o ?? e.d]} in ${e.y}, probably ${p.usdSaid} (CEPII BACI); counted once, ${fmt(p.usdOnce)} bn USD in ${own(e.o ?? e.d)} declaration to UN Comtrade${p.usdTheirs ? ` and ${fmt(p.usdTheirs)} in ${own(c)}` : ''}`;
}
/** The cargoes whose tonnage on a country page is not the customs file's: their lines there are concerned by the value alone. */
const VALUE_ALONE = ['sugar'];
/** The sentence on a pair for the line of the partner's page. */
const lineText = (e, c) => (VALUE_ALONE.includes(e.group) ? valueText(e, c) : rowText(e, c));
/** The sentence that opens with these words in the notes of a row, where it may follow another note after a semicolon, or stand before one; '' where there is none. */
function rowSaid(note, opening) {
  const at = (note ?? '').toLowerCase().indexOf(opening.toLowerCase());
  if (at < 0) return '';
  assert.ok(at === 0 ? note.startsWith('The ') : note.slice(0, at).endsWith('; ') && note[at] === 't', note);
  return bare(`T${note.slice(at + 1).split('; ')[0]}`);
}
/** A text without the article of a country's name ("the United States", "the Netherlands"): the index of countries has none. */
const bare = (t) => t.replace(/\bthe (?=[A-Z])/g, '');

for (const [id, e] of TWICE) {
  const page = pageOf(e);
  const { iso, side, other, who, pair } = sidesOf(e);
  const [first, partners] = sentences(e.text);
  const how = e.sum.v < 1.5 * e.sum.once ? ' in part' : '';

  test(`${id}: the first sentence says that the tonnage is probably counted twice, for how many ${who}, and gives it counted once; the second has the figures of the ${who}, with their source`, () => {
    assert.equal(!!e.sum.part, !!how, 'the file holds the whole cargo twice, or a part of it');
    // the partners of the country in the atlas's file, counted there: on how many of them the tonnage is too high
    const doc = data(`freight/pairs/${e.group}.json`);
    const at = doc.cols.indexOf(e.o ? 'o' : 'd');
    const all = doc.rows.filter((r) => r[at] === iso).length + (doc.rest ?? []).filter((r) => r[e.o ? 0 : 1] === iso).length;
    const high = Object.values(e.pairs).filter((p) => p.said).length;
    const whom = high === all ? '' : `${how && ','} for ${high} of its ${all} ${who} here`;
    const said = new RegExp(`^${names[iso]}'s? ${NOUN[e.group]} ${side} of ${e.y} are probably counted twice${how}${whom}: ([\\d.]+ Mt)${whom ? '' : ' here'}(?:, against [\\d.]+ Mt in ${e.y - 1})? \\(CEPII BACI\\); counted once, ([\\d.]+ Mt) in its declaration to UN Comtrade(?:, which holds ([\\d.]+ Mt))?$`).exec(first);
    assert.ok(said, first);
    assert.deepEqual([...said].slice(1), [mt(e.sum.v), mt(e.sum.once), e.o ? mt(e.sum.declared) : undefined], 'the figures that the page prints');
    assert.doesNotMatch(first.split('; ')[0], HELD, 'what comes before the semicolon is whole without the sources that a file or a static page leaves out');
    // the part of the partners' tonnage that UN Comtrade worked out from their values is said from a tenth on
    assert.ok(e.sum.est === undefined || (e.sum.est >= 0.1 && e.sum.est < 1), `${e.sum.est}`);
    const est = e.sum.est === undefined ? '' : ` (${Math.round(100 * e.sum.est)}% of it weights estimated by UN Comtrade)`;
    assert.ok(partners.startsWith(`On the ${e.sum.n} pairs that both sides declare, the ${who} declare ${mt(e.sum.theirs)}${est} and ${names[iso]} ${mt(e.sum.own)}`), partners);
    assert.match(partners, /\(source: UN Comtrade, read on \d{1,2} [A-Z][a-z]+ \d{4}\)$/);
    // why it is said: on these pairs the partners declare well under what the country does
    assert.ok(e.sum.own > 1.6 * e.sum.theirs, `${e.sum.own} against ${e.sum.theirs}`);
    for (const x of sentences(e.text)) if (/\d Mt/.test(x) && x !== first) assert.match(x, HELD, 'a figure of another source stands in a sentence that names it');
  });

  if (e.group === 'sugar')
    test(`${id}: the tables of the page are USDA's and carry nothing; the total of the lanes does`, () => {
      assert.deepEqual([page.mine.length, page.theirs.length], [0, 0]);
      for (const t of page.tables.filter((x) => ['exports', 'imports'].includes(x.key))) assert.equal(t.data.s, 'usda-psd');
      assert.ok(has(data(`freight/lanes/${e.group}.json`).yearNotes?.[e.y], e.short));
    });
  else
    test(`${id}: the table of ${side} carries the text, that of ${other} its own, each for the year ${e.y}`, () => {
      assert.deepEqual([page.mine.length, page.theirs.length], [1, 1]);
      const [mine, theirs] = [page.mine[0], page.theirs[0]];
      assert.ok(mine.key.endsWith(side) && theirs.key.endsWith(other), `${mine.key} ${theirs.key}`);
      const row = mine.data.rows.find((r) => r.c === iso);
      assert.equal(row.v, e.sum.v, 'the warning stands under the figure that it is about');
      const h = data(`commodities/history/${page.id}.json`).t[mine.key];
      const before = h.c[iso][h.years.indexOf(e.y - 1)];
      const said = /against ([\d.]+) Mt in /.exec(first)?.[1];
      assert.equal(said, row.v >= 1.5 * before ? fmt(before) : undefined, `${e.y - 1}: ${before}`);
      for (const t of [mine.data, theirs.data]) {
        assert.equal(t.y, e.y);
        assert.equal(t.s, 'baci');
        assert.deepEqual(t.caveatYears, [e.y], 'the other years of the table do not have the warning');
        assert.equal(t.twice, e.y, 'the year that the largest changes and the concentration say something of');
        assert.equal(t.caveatShort, undefined, 'a short form would put the warning on the line of every country (caveat_concerns in build_profiles.py)');
      }
      assert.doesNotMatch(sentences(e.partners)[0], HELD);
      assert.ok(has(data(`freight/lanes/${e.group}.json`).yearNotes?.[e.y], e.short), 'the total of the lanes');
    });

  test(`${id}: each partner whose figure is too high says so on its row of the table and on the lanes, and one whose figure is its own declaration does not`, () => {
    const lanes = data(`freight/lanes/${e.group}.json`).lanes;
    const doc = data(`freight/pairs/${e.group}.json`);
    const [io, ix, ik] = ['o', 'd', 'kt'].map((k) => doc.cols.indexOf(k));
    let marked = 0;
    for (const [c, p] of Object.entries(e.pairs)) {
      const [o, d] = pair(c);
      const row = page.theirs[0]?.data.rows.find((r) => r.c === c);
      const lane = lanes.find((l) => l.o === o && l.d === d);
      const again = p.v !== undefined;
      const opening = p.n.split(' (CEPII BACI). ')[0];
      // the tonnage of the sentence is that of the pair on the site, in its digits; the file of the lanes keeps three decimals, and one of them (114.751 thousand tonnes) prints 0.12 for 0.11
      const printed = fmt(doc.rows.find((r) => r[io] === o && r[ix] === d)[ik] / 1e3);
      assert.equal(opening.split(' ')[1], printed, `${c}: the tonnage of the sentence`);
      if (row) assert.equal(rowSaid(row.n, opening), bare(rowText(e, c)), `${c}: row`);
      if (lane) {
        assert.equal(lane.caveat, id, lane.id);
        assert.equal(has(lane.flow.n, p.n), again, `${lane.id}: note`);
        assert.equal(lane.histFlags?.[e.y] === 'check', again, `${lane.id}: the mark on the bar of ${e.y}`);
        // two clauses: a file keeps the first, which names no source of the second
        if (again) assert.ok(lane.histNotes[e.y].startsWith(`Probably ${p.said}; counted once, ${mt(p.once)} (`), `${lane.id}: ${lane.histNotes[e.y]}`);
        if (fmt(lane.flow.v) !== printed) assert.equal(lane.flow.v, Number((doc.rows.find((r) => r[io] === o && r[ix] === d)[ik] / 1e3).toFixed(3)), `${lane.id}: the tile of the lane has another figure`);
      }
      // the tonnage and the value are judged apart. Twice: at least one and a half times the larger of the two single counts; too high: from 1.1 times
      for (const [said, v, once, theirs] of [[p.said, p.v, p.once, p.theirs], [p.usdSaid, p.usd, p.usdOnce, p.usdTheirs]]) {
        if (!said) continue;
        const times = v / Math.max(once, theirs ?? 0);
        assert.ok(said === 'too high' ? times >= 1.095 && times < 1.505 : times >= 1.495, `${c}: ${said} at ${times} times`);
      }
      if (!again) {
        assert.match(opening, /own declaration$/, c);
        continue;
      }
      marked++;
      assert.match(opening, new RegExp(`^The ${fmt(p.v)} Mt (?:to|from) ${names[iso]} in ${e.y} are probably ${p.said}$`), c);
      const flow = (page.file.flows ?? []).find((f) => f.o === o && f.d === d && f.caveat === id);
      if (flow) assert.ok(has(flow.n, opening), `${c}: the flow of the page`);
    }
    assert.ok(marked >= 3, `${marked} partners`);
  });

  test(`${id}: the profile of the country has the cargo in its one note and what is counted once on its line, and the profile of a partner a short sentence`, () => {
    const p = profile(iso);
    const row = p.twice.rows.find((r) => r.g === e.group && r.side === side);
    assert.deepEqual([row.declared, row.once, row.theirs, row.own, row.k], [e.sum.declared, e.sum.once, e.sum.theirs, e.sum.own, page.id]);
    const alone = VALUE_ALONE.includes(e.group);
    const at = p[side].filter((x) => x.k === page.id && x.once && (alone ? x.once.usd === e.sum.usdOnce : x.once.v === e.sum.once));
    assert.equal(at.length, 1, `${at.length} lines of ${side}`);
    // a value that is within 5% of the single count is not said to be too high (superphosphates), as in the note at the top of the page
    const dear = e.sum.usd > 1.05 * e.sum.usdOnce;
    assert.deepEqual(at[0].once, { ...(alone ? {} : { v: e.sum.once }), ...(dear ? { usd: e.sum.usdOnce } : {}), ...(how ? { part: true } : {}) });
    assert.equal(at[0].s, alone ? 'usda-psd' : 'baci', "the tonnage of the line is the customs file's, or only its value is");
    // the texts of the commodity pages are on no line of a country
    for (const c of [iso, ...Object.keys(e.pairs)])
      for (const x of [...(profile(c).exports ?? []), ...(profile(c).imports ?? [])]) for (const t of [x.n, x.warn]) assert.ok(!has(t, e.text) && !has(t, e.partners), `${c}: ${x.k}`);
    // the sentence on the pair stands on the line of the partner in a field of its own: it is about one year, and the line can be shown in another
    let told = 0;
    for (const c of Object.keys(e.pairs)) {
      const lines = profile(c)[other] ?? [];
      for (const l of lines) assert.doesNotMatch(l.n ?? '', / (?:to|from) Morocco in \d{4} are probably/i, `${c}: ${l.k}`);
      const at = lines.filter((l) => l.k === page.id && l.pair && bare(l.pair) === bare(lineText(e, c)) && (l.s === 'baci') === !alone).length;
      assert.ok(at <= 1, `${c}: ${at} lines with one sentence`);
      told += at;
    }
    assert.ok(told >= 3, `${told} partners have the sentence under their line`);
  });
}

test('the sentence on a pair stands on the page of that partner alone, on the side of the cargo', () => {
  const known = new Set(TWICE.flatMap(([, e]) => Object.keys(e.pairs).map((c) => `${c} ${sidesOf(e).other} ${bare(lineText(e, c))}`)));
  let read = 0;
  for (const c of readdirSync(new URL('../../data/countries/profiles/', import.meta.url)).map((f) => f.slice(0, -5))) {
    const p = profile(c);
    for (const side of ['exports', 'imports'])
      for (const l of p[side] ?? []) {
        if (l.pair === undefined) continue;
        read++;
        assert.ok(known.has(`${c} ${side} ${bare(l.pair)}`), `${c}: ${l.pair}`);
      }
  }
  assert.ok(!TWICE.length || read > 90, `${read} lines`);
});

test('the page of a country has one note for all its cargoes counted twice: the text names each once and holds no figure of another source', () => {
  for (const iso of new Set(TWICE.map(([, e]) => e.o ?? e.d))) {
    const t = profile(iso).twice;
    const mine = TWICE.filter(([, e]) => (e.o ?? e.d) === iso);
    assert.equal(t.rows.length, mine.length);
    assert.deepEqual([t.y, t.read], [mine[0][1].y, mine[0][1].sum.read]);
    assert.doesNotMatch(t.text, HELD);
    assert.doesNotMatch(t.text, /\d Mt/, 'its lines and its table have the figures');
    // once in the list, and once more where only a part of what is said of the others holds: the value of superphosphates, the tonnage of sugar
    for (const r of t.rows) assert.equal(t.text.toLowerCase().split(new RegExp(`\\b${r.label.toLowerCase()}\\b`)).length, ['superphosphates', ...VALUE_ALONE].includes(r.g) ? 3 : 2, `${r.label}: ${t.text}`);
    assert.match(t.text, /Counted once, the shares of their customers and suppliers would differ too\./);
    assert.match(t.text, /For sugar the value alone is concerned: its tonnage, share and rank here come from another source\.$/);
    // each of its sentences stands once on the page: none of them is on a line, and no two are alike
    const all = [t.text, ...t.notes].flatMap(sentences);
    assert.equal(new Set(all).size, all.length);
    for (const x of [...profile(iso).exports, ...profile(iso).imports]) for (const s of all) assert.ok(!has(x.n, s) && !has(x.warn, s), `${x.k}: ${s}`);
    // the notes give what the two Moroccan publications count, each named
    assert.match(t.notes.join(' '), /The Office des Changes, Morocco's exchange office, counts them once in 2024: /);
    assert.match(t.notes.join(' '), /OCP S\.A\., the phosphate company, in 2024: sold /);
    // the line above the two lists of all goods, whose totals hold other goods in the same way: it is of the year of those totals, and its first sentence names no such source
    assert.equal(profile(iso).basket.y, t.y);
    assert.doesNotMatch(sentences(t.goods)[0], HELD);
    assert.match(t.goods, /^The two totals below, .+ probably too high: .+\. Counted once, .+ declaration to UN Comtrade\.$/);
  }
  // no country without such a cargo has the note or a line with a single count
  const some = readdirSync(new URL('../../data/countries/profiles/', import.meta.url)).map((f) => f.slice(0, -5));
  const about = new Set(TWICE.map(([, e]) => e.o ?? e.d));
  for (const c of some) {
    const p = profile(c);
    assert.equal(!!p.twice, about.has(c), c);
    assert.equal([...(p.exports ?? []), ...(p.imports ?? [])].some((x) => x.once), about.has(c), c);
  }
});

test('the note stands above the lists of a country, once, and its table holds one source, which is named under it', () => {
  const view = src('components/views/CountryView.tsx');
  assert.equal(view.split('<TwiceNote ').length, 2);
  assert.ok(view.indexOf('<TwiceNote ') < view.indexOf('<PartnerTables key') && view.indexOf('<TwiceNote ') < view.indexOf('<Section title="Exports"'));
  const block = src('components/views/CountryBlocks.tsx');
  const at = block.slice(block.indexOf('export function TwiceNote'), block.indexOf('export function EuLink'));
  assert.match(at, /<p>\{t\.text\}<\/p>\s*<button class="fold-title" aria-expanded=\{open\}/, 'the text is on screen, the figures under it are folded');
  assert.match(at, /\[r\.declared, r\.once, r\.theirs, r\.own\]\.map/);
  assert.match(at, /<SourceLine s="comtrade-mirror" y=\{t\.y\} n=\{`read on \$\{fmtDate\(t\.read\)\}`\} \/>/);
  assert.ok(data('sources.json').some((s) => s.id === 'comtrade-mirror'));
  // the tonnage and the value of another year of the History timeline have no single count, and the line of a partner no sentence on the pair; in the latest year that sentence
  // comes first, because a long note is cut after three lines
  assert.match(view, /x\.past \? null : onceText\(e\.once\)/);
  assert.match(view, /joinRowNotes\(\[x\.note, x\.past \? null : e\.pair, e\.n, e\.warn\]\)/);
  // the lists of suppliers and customers have a few words on such a pair, and the sentence of any other caveat
  assert.match(view, /const twice = pairLabel\(cav, r\.o, r\.d\);/);
  assert.match(view, /\{cav && !twice && <RowNote text=\{caveatText\(cav, r\.o, r\.d\)\} \/>\}/);
});
