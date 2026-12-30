/**
 * The commodity pages (src/lib/commodityNotes.ts, components/views/CommodityView.tsx): each note is printed once, in one place, nothing that the files say is
 * lost, the first part holds the key figures, the exporters, the importers and the lanes, and each block that loads later keeps its place.
 * `node --test web/scripts/commodity-notes.test.mjs`.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { caveatText } from '../src/lib/caveats.ts';
import { TABLE_SAYS, balanceTable, commodityNotes, companyNotes, cutNote, inTable, mergeAlike, ownNote } from '../src/lib/commodityNotes.ts';
import { allTables, furtherTitle, pageTables } from '../src/lib/commodityTables.ts';
import { LANE_GROUPS } from '../src/lib/laneGroups.ts';
import { isSentence, pieceKey, pieces } from '../src/lib/notesOnce.ts';
import { altKpi } from '../src/lib/pageFacts.ts';
import { breaks } from './text-rules.mjs';

const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), 'utf8');
const data = (p) => JSON.parse(readFileSync(new URL(`../../data/${p}`, import.meta.url), 'utf8'));
const optional = (p) => {
  try {
    return data(p);
  } catch {
    return null;
  }
};

// ---------------------------------------------------------------- a small page of its own
const WORLD = 'world = sum of all reported flows in the extract (flows below 1,000 t omitted)';
const EU = 'EU counted as one entity (intra-EU trade excluded)';
const ESTIMATED = '1% of world tonnage estimated from value where missing or inconsistent';
const IRAN = 'Iran has no row. Customs data record no crude oil exports from Iran in 2024, against 88.9 Mt in 2018';
const RUSSIA = 'Russia has not published detailed customs data since 2022';
const table = (n, more = {}) => ({ s: 'baci', y: 2024, u: 'Mt', world: 100, rows: [], n, ...more });
const run = (d, more = {}, series = {}) =>
  commodityNotes({
    figures: [], lanes: false, gaps: [], flows: [], flowsShown: 10, notes: [], discrepancies: [],
    tables: allTables(pageTables(d, 'x')).map((t) => ({ t, data: t.data, estimate: t.data.s === 'atlas', series: series[t.key] })),
    ...more,
  });
const TRADE = {
  exports: table(`CEPII BACI 2024, HS 2709; ${WORLD}; ${EU}; ${ESTIMATED} · ${IRAN}`, { caveat: IRAN }),
  imports: table(`CEPII BACI 2024, HS 2709; ${WORLD}; ${EU}; ${ESTIMATED}`),
  production: table('EIA, crude oil and lease condensate; shares of the world total of the source', { s: 'eia-intl' }),
};

test('what two tables share: one about an estimate stands under the first of them, the rest once in the Notes, with the names of the tables', () => {
  const p = run(TRADE);
  assert.equal(p.tables.exports.n, `CEPII BACI 2024, HS 2709. Here and in the table of importers (2024): ${ESTIMATED}`);
  assert.equal(p.tables.imports.n, 'CEPII BACI 2024, HS 2709');
  assert.equal(p.tables.production.n, 'EIA, crude oil and lease condensate; shares of the world total of the source');
  assert.deepEqual(p.notes, [`In the tables of exporters and importers: ${WORLD}; ${EU}`]);
});

test('the warning of a table stands under it, and the Notes do not say it again', () => {
  const p = run(TRADE, { notes: [IRAN, 'A note of the page that no table holds'] });
  assert.equal(p.tables.exports.caveat, IRAN);
  assert.deepEqual(p.notes.slice(0, 1), ['A note of the page that no table holds']);
  assert.equal(p.notes.length, 2);
});

test('a warning that two tables share stands under the first, for both', () => {
  const W = 'China publishes no figure for 2024 and the row holds its 2023 figure';
  const p = run({ production: table(`USGS 2026 · ${W}`, { s: 'usgs-mcs', caveat: W }), consumption: table(`USGS 2026, apparent use · ${W}`, { s: 'usgs-mcs', caveat: W }) });
  assert.equal(p.tables.production.caveat, `Top producers and Top consumers: ${W}`);
  assert.equal(p.tables.consumption.caveat, '');
});

test('the rule on the countries that re-export is said by the first warning, whatever it says that they do with the metal', () => {
  const warn = (head, what) => `${head}: countries that ${what} may rank high through re-exports, which the atlas does not measure.`;
  const caveats = { exports: warn('This ranks customs trade, not mine supply', 'refine, trade or vault gold'), imports: warn('Customs trade, not final demand', 'refine or vault gold') };
  const p = run({ exports: table('CEPII BACI 2024, HS 7108', { caveat: caveats.exports }), imports: table('CEPII BACI 2024, HS 7108', { caveat: caveats.imports }) });
  assert.deepEqual([p.tables.exports.caveat, p.tables.imports.caveat], [caveats.exports, 'Customs trade, not final demand.']);
  // alone, a warning is whole
  assert.equal(run({ imports: table('CEPII BACI 2024, HS 7108', { caveat: caveats.imports }) }).tables.imports.caveat, caveats.imports);
});

test('a key figure: what its table and the lanes do not say, under the name of the tile', () => {
  const figures = [
    { key: 'production', label: 'World production', note: 'EIA, crude oil and lease condensate' },
    { key: 'exports', label: 'World exports', note: `${WORLD}; 45,300 kb/d at 7.33 barrels per tonne of crude oil` },
    { key: 'seaborne', label: 'Seaborne trade', note: '108 Mt that move both by sea and overland (split not known) are not in it; 1.8% of this tonnage estimated from value; the seaborne part of the customs flows' },
  ];
  assert.deepEqual(run(TRADE, { figures, lanes: true }).figures, [
    { label: 'World production', text: 'counted as in the table of production' },
    { label: 'World exports', text: '45,300 kb/d at 7.33 barrels per tonne of crude oil' },
    { label: 'Seaborne trade', text: 'the seaborne part of the customs flows' },
  ]);
  // a page without the block of the lanes says it with the figure
  assert.match(run(TRADE, { figures, lanes: false }).figures[2].text, /^108 Mt that move both by sea and overland \(split not known\) are not in it; 1\.8% of this tonnage/);
});

test('the sentence on a cargo that the total of the latest year probably holds twice is with the lanes, and with the key figure while the lanes show a past year, whose total does not hold it', () => {
  const said = "the total holds Niger's coal exports, probably counted twice: 2 Mt (CEPII BACI); counted once, 1 Mt (UN Comtrade)";
  const figures = [
    { key: 'exports', label: 'World exports', note: `${WORLD}; ${said}` },
    { key: 'seaborne', label: 'Seaborne trade', note: '108 Mt that move both by sea and overland (split not known) are not in it' },
  ];
  assert.deepEqual(run(TRADE, { figures, lanes: true }).figures, [{ label: 'World exports', text: 'counted as in the table of exporters' }]);
  assert.deepEqual(run(TRADE, { figures, lanes: true, lanesPast: true }).figures, [{ label: 'World exports', text: said }], 'the lanes say what is not in their figure in every year');
  assert.match(run(TRADE, { figures, lanes: false }).figures[0].text, /total holds Niger's coal exports, probably counted twice/);
  // the page tells the two cases apart by the year that its lanes show
  assert.match(src('components/views/CommodityView.tsx'), /lanesPast: !!seaFile && yr != null && yr !== seaFile\.y && seaFile\.years\.includes\(yr\),/);
});

test('the key figures that the tables count alike stand on one line; one of another source points to the note under its table', () => {
  const figures = [
    { key: 'production', label: 'World production', s: 'eia-intl', note: 'EIA, crude oil and lease condensate' },
    { key: 'exports', label: 'World exports', s: 'baci', note: `${WORLD}; ${EU}` },
  ];
  assert.deepEqual(run(TRADE, { figures }).figures, [{ label: 'World production and World exports', text: 'counted as in the tables of production and exporters' }]);
  // the total of an industry body stands beside customs tables: the page does not say that the two count the same
  const other = [figures[0], { key: 'exports', label: 'World trade', s: 'industry', note: IRAN }];
  assert.deepEqual(run(TRADE, { figures: other }).figures, [
    { label: 'World production', text: 'counted as in the table of production' },
    { label: 'World trade', text: 'the note is under the table of exporters' },
  ]);
});

test('the note of the figure in brackets says that it is of that figure; a conversion names itself', () => {
  const alt = 'customs gross weight, estimated from value where it is missing or implausible';
  const figure = { key: 'exports', label: 'World exports', s: 'baci', note: WORLD };
  assert.deepEqual(run(TRADE, { figures: [{ ...figure, alt }] }).figures, [{ label: 'World exports', text: `counted as in the table of exporters · in brackets: ${alt}` }]);
  const factor = 'Atlas conversion: 7.33 barrels per tonne, the ratio of two series';
  assert.deepEqual(run(TRADE, { figures: [{ ...figure, alt: factor }] }).figures, [{ label: 'World exports', text: `counted as in the table of exporters · ${factor}` }]);
  // the page gives the two notes apart, and the one in brackets only where the tile shows that figure
  assert.match(src('components/views/CommodityView.tsx'), /note: f\.n, alt: note === f\.n \? undefined : f\.alt\?\.n \}/);
});

test('what the table of a key figure says in other words is said by the table, as long as it has those words', () => {
  const piece = "the countries it names and its 'Other countries' line add up to 2,610 Mt, on which the shares of the table are computed";
  assert.equal(inTable(piece, 'USGS world total is rounded; the country lines of the source add up to 2,610 Mt, more than the published world total'), 'add up to 2,610 Mt');
  assert.equal(inTable(piece, 'USGS world total is rounded; the country lines of the source add up to 2,600 Mt'), null);
  assert.equal(inTable('dried pulses, shelled (HS 0713), BACI, gross weight', `CEPII BACI HS92 dried pulses, shelled (HS 0713), 2024, all transport modes; ${WORLD}`), 'CEPII BACI HS92 dried pulses, shelled (HS 0713)');
  // a few words that the note of the table holds too
  assert.equal(inTable('Excludes U.S. production', 'USGS 2026, lithium; Excludes U.S. production; not given as a number'), 'Excludes U.S. production');
  assert.equal(inTable('World Steel Association: 1,848.9 Mt in 2025', 'USGS 2026, raw steel production'), null);
});

test('an amount under "What the key figures count" has a year: its own, or the one of the tile beside the name of the figure', () => {
  const label = (note, y = 2024) => run({}, { figures: [{ key: 'consumption', label: 'World consumption', y, note }] }).figures[0].label;
  assert.equal(label("EIA's own world total in tonnes is 303.66 Mt"), 'World consumption, 2024');
  assert.equal(label("EIA's own world total in tonnes is 303.66 Mt in 2023"), 'World consumption');
  assert.equal(label('cocoa beans (HS 1801), BACI, gross weight'), 'World consumption'); // no amount
  const two = run({}, { figures: [{ key: 'production', label: 'World production', y: 2025, note: 'the 12.5 Mt that no country declares are in it' }, { key: 'exports', label: 'World exports', y: 2024, note: 'the 12.5 Mt that no country declares are in it' }] });
  assert.deepEqual(two.figures.map((f) => f.label), ['World production and World exports, 2025 and 2024']);
});

test('the method of an Atlas estimate stands whole under the first table, and the second says where it is', () => {
  const price = 'divided by 2,388 USD per troy ounce, the 2024 average gold price (Pink Sheet), i.e. 76.8 million USD per tonne at 31.1034768 g per troy ounce';
  const method = `gold of the code 7108, tonnes computed by the atlas from the declared value: ${price}`;
  const p = run(
    { exports: table(`${method}; re-exports are counted, so that hubs rank high`, { s: 'atlas' }), imports: table(`${method}; the United Kingdom holds the vaults of the market`, { s: 'atlas' }) },
    { flows: [{ est: `estimated from 9,000 million USD ${price}` }] },
  );
  assert.equal(p.tables.exports.n, `${method}; re-exports are counted, so that hubs rank high`);
  assert.equal(p.tables.imports.n, 'the United Kingdom holds the vaults of the market. The rest of the note is under the table of exporters.');
  // the price stands under the table, the rule once under the list with its year: a row keeps its own figures
  assert.equal(p.flows[0].est, 'estimated from 9,000 million USD');
  assert.deepEqual(p.flowsFoot, ['Row 1: the declared value divided by the average price of 2024, given under the table of exporters']);
});

test('the rows of Main flows: what several share stands under the list with their numbers, and a gap that has its block is pointed to', () => {
  const how = 'divided by the median price of the exporter in 2024';
  const list = {
    gaps: [`${RUSSIA}, so its flows rest on what importers declare.`],
    flows: [{ caveat: RUSSIA }, { est: `estimated from 4,200 million USD; ${how}` }, { est: `estimated from 900 million USD; ${how}` }, { caveat: 'Oman may ship cargoes that come from another country' }],
  };
  const p = run(TRADE, list);
  assert.deepEqual(p.flows, [{ caveat: '', est: '' }, { caveat: '', est: 'estimated from 4,200 million USD' }, { caveat: '', est: 'estimated from 900 million USD' }, { caveat: 'Oman may ship cargoes that come from another country', est: '' }]);
  assert.deepEqual(p.flowsFoot, ['Row 1: the note is under "Gap in the customs record" above', `Rows 2 and 3: ${how}`]);
  // only the rows on screen are named
  assert.deepEqual(run(TRADE, { ...list, flowsShown: 2 }).flowsFoot, ['Row 1: the note is under "Gap in the customs record" above', `Row 2: ${how}`]);
  assert.deepEqual(run(TRADE, { ...list, flowsShown: 1 }).flowsFoot, ['Row 1: the note is under "Gap in the customs record" above']);
  // what holds for all of them needs no numbers
  assert.deepEqual(run(TRADE, { flows: [1, 2, 3].map((x) => ({ est: `estimated from ${x} million USD; ${how}` })), flowsShown: 2 }).flowsFoot, [`Each row: ${how}`]);
});

test("Chile's copper concentrate: the Notes explain the ratio, each row keeps its unit value and one line under the list says so", () => {
  const own = (v, unit) => `Atlas estimate: CEPII BACI reports ${v} Mt; tonnage = declared value divided by ${unit} USD/t`;
  const ratio = "that unit value of Peru times 1.125, the median ratio of Chile's unit value of copper concentrate to Peru's in the 2 years in which its declarations are in line (2002, 2009)";
  const flows = [{ est: `${own(2.79, '2,512')}, ${ratio}` }, {}, { est: `${own(1.22, '2,143')}, ${ratio}` }];
  const notes = ["Chile's copper concentrate: the declared value divided by Peru's unit value times 1.125, the median ratio of Chile's unit value to Peru's in the 2 years in which Chile's declarations are in line (2002, 2009)."];
  const p = run(TRADE, { flows, notes });
  assert.deepEqual(p.flows.map((f) => f.est), [own(2.79, '2,512'), '', own(1.22, '2,143')]);
  assert.deepEqual(p.flowsFoot, ['Rows 1 and 3: divided by that unit value of Peru times 1.125, a rule that the Notes explain']);
  assert.equal(p.notes[0], notes[0]);
  // with no note that explains it, or another ratio in the note, a row says it whole
  for (const other of [[], [notes[0].replace('1.125', '1.2')]]) assert.deepEqual(run(TRADE, { flows, notes: other }).flows.map((f) => f.est ?? ''), flows.map((f) => f.est ?? ''));
});

test('the LPG of the United States to Mexico: the row keeps its tonnages, and the Notes explain the estimate and the part by sea', () => {
  const { d, out, printed } = PAGES.find((x) => x.id === 'lpg');
  const i = [...d.flows].sort((a, b) => b.v - a.v).findIndex((f) => f.o === 'USA' && f.d === 'MEX');
  assert.match(out.flows[i].est, /^the figure is for all modes of transport, [\d.]+ Mt of it by sea \(the lane\) and [\d.]+ Mt read as overland; Atlas estimate: CEPII BACI reports [\d.]+ Mt for USD [\d,]+ million \([^()]+\)$/);
  assert.deepEqual(out.flowsFoot.filter((t) => /part by sea/.test(t)), [`Row ${i + 1}: the Notes explain this estimate and its part by sea`]);
  for (const words of ['United States to Mexico: ', 'United States to Mexico, mode: ', 'The other years of this pair are for all modes: ', 'in none of those years is the split by mode known'])
    assert.equal(printed.join('\n').split(words).length, 2, words);
  // with no such notes the row says it whole
  const est = d.flows.find((f) => f.o === 'USA' && f.d === 'MEX').n;
  assert.equal(run(TRADE, { flows: [{ est }] }).flows[0].est, est);
});

test('the company rows: a conversion that several rows share is said once, under them, with their names', () => {
  const at = 'converted at 0.0283168 cubic metres per cubic foot';
  const rows = [
    { name: 'A', n: `Stated as 5,402 million cubic feet per day in 2025; ${at} and 365 days.` },
    { name: 'B', n: `Total production 2,409 Bcf in 2025; ${at}. Form 10-K 2025.` },
    { name: 'C', n: `Stated as 1,456 billion cubic feet in 2025; ${at}.` },
    { name: 'D', n: `Stated as 4,644 mmcf/d in 2025; ${at} and 365 days.` },
    { name: 'E', n: 'Financial year to 30 June 2026' },
    { name: 'F', n: 'Financial year to 30 June 2026; converted at 2,204.62 lb per tonne' },
    { name: 'G' },
  ];
  const { own, foot } = companyNotes(rows);
  assert.deepEqual(own, [
    'Stated as 5,402 million cubic feet per day in 2025', 'Total production 2,409 Bcf in 2025. Form 10-K 2025.', 'Stated as 1,456 billion cubic feet in 2025', 'Stated as 4,644 mmcf/d in 2025',
    'Financial year to 30 June 2026', 'Financial year to 30 June 2026; converted at 2,204.62 lb per tonne', '',
  ]);
  assert.deepEqual(foot, [`Converted at 0.0283168 cubic metres per cubic foot and 365 days: A and D`, `Converted at 0.0283168 cubic metres per cubic foot: B and C`]);
  // the lists of the site: no conversion twice, and none lost
  let several = 0;
  for (const groups of Object.values(data('commodities/companies.json')))
    for (const list of Object.values(groups)) {
      const notes = list.map((c) => ({ name: c.name, n: c.fig?.n }));
      const out = companyNotes(notes);
      const said = [...out.own.flatMap((n) => pieces(n).map((x) => x.text)), ...out.foot.map((l) => l.slice(0, l.lastIndexOf(': ')))].map(pieceKey);
      const all = notes.flatMap((r) => pieces(r.n ?? '')).map((x) => pieceKey(x.text)).filter((k) => /^converted at /.test(k));
      for (const k of new Set(all)) assert.equal(said.filter((x) => x === k).length, 1, k);
      several += all.length - new Set(all).size;
    }
  assert.ok(several >= 8, `${several} repeats of a conversion left out`);
  const row = src('components/Companies.tsx');
  assert.match(row, /companyNotes\(list\.map\(\(c\) => \(\{ name: c\.name, n: c\.fig\?\.n \}\)\)\)/);
});

test('the marketing years of USDA are said once, by the page, under the first of its tables', () => {
  const n = 'USDA PSD, milled basis; local marketing years, which start in different months by country';
  const p = run({ production: table(n, { s: 'usda-psd' }), exports: table(n, { s: 'usda-psd' }), imports: table('CEPII BACI 2024, HS 1006') });
  assert.deepEqual([p.tables.exports.marketing, p.tables.imports.marketing, p.tables.production.marketing], [true, false, false]);
  assert.doesNotMatch(JSON.stringify(p), /local marketing years/);
  // nor under the key figures
  const figures = [{ key: 'exports', label: 'World exports', note: 'local marketing years, which start in different months by country; the file counts bags of 60 kg' }];
  assert.deepEqual(run({ exports: table(n, { s: 'usda-psd' }) }, { figures }).figures, [{ label: 'World exports', text: 'the file counts bags of 60 kg' }]);
  assert.match(src('components/views/CommodityView.tsx'), /\{said\.marketing && <div class="muted small my-cap">USDA PSD tables are in local marketing years, which start in different months by country\.<\/div>\}/);
});

test('the balance of a USDA crop is read with the tables: a rule that both hold stands under the first of them, and the source line of the balance keeps the rest', () => {
  const rule = 'The PSD file carries no label: the atlas calls the newest marketing year the forecast and the one before it the estimate';
  const own = "USDA PSD, Wheat: the world is the sum of the countries USDA lists; domestic use is the PSD attribute 'Domestic Consumption'";
  const bal = { s: 'usda-psd', years: [{ y: '2025/26', yk: 'estimate' }, { y: '2026/27', yk: 'forecast' }], rows: [], n: `${own}. ${rule}` };
  const production = table(`USDA PSD, Wheat, production, market year 2026/27, forecast. ${rule}`, { s: 'usda-psd' });
  const p = commodityNotes({
    tables: [{ t: { key: 'production', title: 'Top producers', data: production }, data: production, estimate: false }, balanceTable(bal)],
    figures: [], lanes: false, gaps: [], flows: [], flowsShown: 10, notes: [], discrepancies: [],
  });
  assert.equal(p.tables.production.n, `USDA PSD, Wheat, production, market year 2026/27, forecast. Here and in the balance: ${rule.replace(/^The/, 'the')}`);
  assert.equal(p.tables.balance.n, own);
  // with further tables of the crop
  const oil = table(`USDA PSD, Oil, production. ${rule}`, { s: 'usda-psd' });
  const more = commodityNotes({
    tables: [{ t: { key: 'production', title: 'Top producers', data: production }, data: production, estimate: false }, { t: { key: 'oil-production', title: 'Oil producers', data: oil }, data: oil, estimate: false }, balanceTable(bal)],
    figures: [], lanes: false, gaps: [], flows: [], flowsShown: 10, notes: [], discrepancies: [],
  });
  assert.match(more.tables.production.n, /\. Here and in the table of oil producers, and in the balance: the PSD file carries no label:/);
  assert.equal(more.tables['oil-production'].n, 'USDA PSD, Oil, production');
  assert.match(src('components/views/CommodityView.tsx'), /\.\.\.\(d\?\.balance \? \[balanceTable\(d\.balance\)\] : \[\]\)/);
  assert.match(src('components/views/CommodityView.tsx'), /part="balance" note=\{said\.tables\.balance\?\.n\}/);
  assert.match(src('components/CropBalance.tsx'), /\$\{note \?\? bal\.n\}/);
});

test('the notes on the series by year: one of a single table stays there, one of several is said once for them', () => {
  const union = 'the EU of 27 members is one entity in every year of the series';
  const p = run(TRADE, {}, { exports: [union], imports: [union], production: ['the Soviet Union until 1991, then the countries it became'] });
  assert.deepEqual(p.tables.production.series, ['the Soviet Union until 1991, then the countries it became']);
  assert.deepEqual([p.tables.exports.series, p.tables.imports.series], [[], []]);
  assert.equal(p.notes[p.notes.length - 1], `Series by year of exporters and importers: ${union}.`);
  // under a table that is open at first, a note would push the page down when the file of the series arrives
  const one = run(TRADE, {}, { imports: [union] });
  assert.deepEqual(one.tables.imports.series, []);
  assert.equal(one.notes[one.notes.length - 1], `Series by year of importers: ${union}.`);
});

test('notes that end alike are one note, with the end said once', () => {
  const end = 'incomplete declarations by both sides may be the cause';
  assert.deepEqual(mergeAlike([`Kazakh oil that crosses Russia may be recorded as Russian; ${end}`, 'Another note', `Azeri oil that crosses Georgia may be recorded as Turkish; ${end}`]), [
    `Kazakh oil that crosses Russia may be recorded as Russian. Azeri oil that crosses Georgia may be recorded as Turkish. In both cases: ${end}`,
    'Another note',
  ]);
});

test('a sentence that an estimate shares with two tables of a source is said once for the three, and the rest of its method stays under it', () => {
  const p = run({
    exports: table(`CEPII BACI 2024, HS 2836; ${WORLD}`), imports: table(`CEPII BACI 2024, HS 2836; ${WORLD}`),
    extra: [{ key: 'ore-exports', title: 'Ore exporters (Atlas estimate)', table: table(`the ore has no customs code of its own, so three exporters are read; ${WORLD}`, { s: 'atlas' }) }],
  });
  assert.equal(p.tables['ore-exports'].n, 'the ore has no customs code of its own, so three exporters are read');
  assert.deepEqual(p.notes, [`In the tables of exporters, ore exporters (Atlas estimate) and importers: ${WORLD}`]);
});

test('a reason that a note above gives in full, or that several discrepancies end with, is said once', () => {
  const why = 'the source gives the country no production in any year, so its exports are probably another product; this is a hypothesis';
  const rule = 'only gross errors (a unit value over 100 times off) are corrected outside the groups';
  const p = run({}, {
    notes: [`The exports of the country are left out: ${why} (energy data)`, `The tables hold 95% of the file (rule 5 of the cleaning rules: ${why}).`],
    discrepancies: [`A to B: 3 kt (possible misreport, kept as reported: ${rule}).`, `C to D: 2 kt (possible misreport, kept as reported: ${rule}).`],
  });
  assert.deepEqual(p.notes, [`The exports of the country are left out: ${why} (energy data)`, 'The tables hold 95% of the file (rule 5 of the cleaning rules).']);
  assert.deepEqual(p.discrepancies, [`A to B: 3 kt (possible misreport, kept as reported: ${rule}).`, 'C to D: 2 kt (possible misreport, kept as reported).']);
});

test('the texts that the code adds to the notes follow the rules of the site', () => {
  for (const t of [
    'Here and in the table of importers (2024): 1% of world tonnage estimated from value', 'Here and in the balance: the PSD file carries no label', 'The rest of the note is under the table of exporters.', 'The note is under the table of exporters.', 'counted as in the table of production',
    'the note is under "Gap in the customs record" above', 'USDA PSD tables are in local marketing years, which start in different months by country.', 'What the key figures count', 'Gap in the customs record',
  ])
    assert.deepEqual(breaks(t, { digits: true }), [], t);
});

// ---------------------------------------------------------------- every page of the data
/** The pages, with what the view gives to commodityNotes. */
const caveats = data('freight/caveats.json');
const PAGES = data('commodities/index.json').flatMap(({ id }) => {
  const d = optional(`commodities/${id}.json`);
  if (!d) return [];
  const hist = optional(`commodities/history/${id}.json`)?.t ?? {};
  const tables = [...allTables(pageTables(d, id)).map((t) => ({ t, data: t.data, series: hist[t.key]?.n, estimate: t.data.s === 'atlas' })), ...(d.balance ? [balanceTable(d.balance)] : [])];
  const flows = [...(d.flows ?? [])].sort((a, b) => b.v - a.v).map((f) => ({ caveat: f.caveat && caveats[f.caveat] ? caveatText(caveats[f.caveat], f.o, f.d) : undefined, est: f.est ? f.n : undefined }));
  const lanes = !!LANE_GROUPS[id]?.length;
  const input = {
    tables, lanes, flows, flowsShown: flows.length, gaps: (d.gaps ?? []).map((g) => g.text), notes: d.notes ?? [], discrepancies: d.discrepancies ?? [],
    figures: ['production', 'exports', 'reserves', 'consumption', 'seaborne'].flatMap((k) => {
      const f = d.summary?.[k];
      return f ? [{ key: k, label: k, s: f.s, y: f.y, note: f.n, alt: altKpi(f).note === f.n ? undefined : f.alt?.n }] : [];
    }),
  };
  const out = commodityNotes(input);
  const printed = [
    ...tables.flatMap(({ t }) => [out.tables[t.key].n, out.tables[t.key].caveat, ...out.tables[t.key].series]), ...out.figures.map((f) => f.text), ...input.gaps, ...out.flows.flatMap((f) => [f.caveat, f.est]), ...out.flowsFoot,
    ...out.notes, ...out.discrepancies,
    // the block of the lanes prints the first, and the sentence of its latest year on a cargo counted twice (LaneTable.tsx, `yearNote`)
    ...(LANE_GROUPS[id] ?? []).flatMap((g) => {
      const l = optional(`freight/lanes/${g}.json`);
      return [l?.breakNote, /^The total holds .+?, probably counted twice.+? \(UN Comtrade\)/.exec(l?.yearNotes?.[String(l.y)] ?? '')?.[0]];
    }),
  ].filter(Boolean);
  return [{ id, d, hist, input, out, printed }];
});

/** What the page says in its own words: the block of the lanes, the marketing years, the price of a precious metal, a rule out of its table. */
const OWN_WORDS = [
  /that move both by sea and overland \(split not known\) are not in it\.?$/, /^[\d.]+% of this tonnage /, /^local marketing years, which start in different months by country$/, /divided by [\d.,]+ USD per troy ounce/, /\ba unit it lists as operating may be damaged or idle$/,
];

test('every page: an amount under "What the key figures count" stands with a year', () => {
  const amounts = PAGES.flatMap(({ id, out }) => out.figures.filter((f) => /\d (?:Mt|kt)\b/.test(f.text)).map((f) => ({ id, text: `${f.label}: ${f.text}` })));
  assert.ok(amounts.length >= 3, `${amounts.length} entries with an amount`);
  for (const { id, text } of amounts) assert.match(text, /\b(?:19|20)\d\d\b/, `${id}: ${text}`);
});

test('every page: the sentence on a cargo that a total probably holds twice is under the lanes of that cargo alone, not under the key figures whose notes hold it too', () => {
  const SAID = /^the total holds .+?, probably counted twice/i;
  let held = 0;
  for (const { id, input, out, printed } of PAGES) {
    held += input.figures.filter((f) => pieces(f.note ?? '').some((x) => SAID.test(x.text))).length;
    for (const f of out.figures) assert.doesNotMatch(f.text, /probably counted twice|counted once, [\d.]+ Mt/i, `${id}: ${f.label}`);
    const twice = Object.values(caveats).filter((e) => e.kind === 'counted-twice' && LANE_GROUPS[id]?.includes(e.group));
    assert.deepEqual(printed.filter((x) => SAID.test(x)).sort(), twice.map((e) => e.short).sort(), id);
  }
  assert.ok(held >= 2 || !Object.values(caveats).some((e) => e.kind === 'counted-twice'), `${held} key figures hold the sentence`);
});

test('each phrase that a table says in its own words is one of a key figure of the site, and its table has the words', () => {
  const used = new Set();
  for (const { input } of PAGES)
    for (const f of input.figures) {
      const t = input.tables.find((x) => x.t.key === f.key)?.data;
      if (!t) continue;
      for (const x of pieces(f.note ?? '')) {
        const at = TABLE_SAYS.findIndex(([r]) => r.test(x.text.trim().replace(/\.$/, '')));
        if (at >= 0 && inTable(x.text, `${ownNote(t)} · ${t.caveat ?? ''}`) !== null) used.add(at);
      }
    }
  assert.deepEqual(TABLE_SAYS.filter((_, i) => !used.has(i)).map(([r]) => String(r)), []);
});

test('every page: a key figure "counted as in the table" is the world total of that table, in the same year', () => {
  let n = 0;
  for (const { id, d, input, out } of PAGES)
    for (const { label, text } of out.figures) {
      if (!text.startsWith('counted as in the table')) continue;
      // the label of a figure is its key here
      for (const k of label.split(/, | and /)) {
        const t = input.tables.find((x) => x.t.key === k).data;
        assert.equal(d.summary[k].v, t.worldPublished ?? t.world, `${id}: ${k}`);
        assert.equal(String(d.summary[k].y), `${t.y}${t.yk ? ` ${t.yk}` : ''}`, `${id}: the year of ${k}`);
        n++;
      }
    }
  assert.ok(n > 100, `${n} key figures read`);
});

/** What the row of the United States to Mexico says of its estimate, with the words of the Notes that say the same. */
const LPG_ROW = [
  [/^In (\d{4}), (\d+%) of (the pair's [\d.]+ Mt) in all modes went by sea: vessel shipping weight over .+$/, 'in $1 the Census file gives a shipping weight for the cargo that went by vessel only, |$2 of $3 ('],
  [/^the file gives no weight for the other modes and does not name them, and the rest is read as overland \(rail, road and pipeline across the border\)$/, 'the file does not name the modes of the rest, and the atlas reads it as overland (rail, road and pipeline)'],
  [/^this customs tonnage is .+ the density of the cargo and ([\d.]+) times that volume in cubic metres \((a volume in cubic metres read as tonnes, .+)\)$/, '2024 $1)|$2'],
  [/^tonnage = the quantity of propane and butanes in .+ \((\d+ kg\/m3 for propane) and (\d+ for butanes)\)$/, 'times the density of the cargo in the Census file ($1, $2)'],
];

test('every page: no sentence of the files is lost', () => {
  assert.ok(PAGES.length >= 40, `${PAGES.length} pages read`);
  for (const { id, input, printed } of PAGES) {
    const text = printed.join('\n').toLowerCase();
    const files = [
      ...input.tables.flatMap((x) => [ownNote(x.data), x.data.caveat, ...(x.series ?? [])]), ...input.figures.flatMap((f) => [f.note, f.alt]), ...input.gaps, ...input.flows.flatMap((f) => [f.caveat, f.est]), ...input.notes, ...input.discrepancies,
    ];
    // a rule after a colon, or a reason in brackets, may stand apart from its figure ("the total is 1.5% above that sum: shares are computed on the sum")
    const stands = (t) => {
      const said = pieceKey(t).toLowerCase();
      return text.includes(said) || said.split(/:\s+|[()]/).every((b) => text.includes(b.trim()));
    };
    // what a key figure says and its table says in other words: the words of the table stand on the page
    const byTable = new Set();
    for (const f of input.figures) {
      const t = input.tables.find((x) => x.t.key === f.key)?.data;
      for (const x of t ? pieces(f.note ?? '') : []) {
        const words = OWN_WORDS.some((r) => r.test(x.text.trim())) ? null : inTable(x.text, `${ownNote(t)} · ${t.caveat ?? ''}`);
        if (words === null) continue;
        assert.ok(stands(words), `${id}: "${words}" is printed nowhere`);
        byTable.add(x.text.trim());
      }
    }
    for (const n of files)
      for (const x of pieces(n ?? '')) {
        const t = x.text.trim();
        if (!isSentence(t) || byTable.has(t) || OWN_WORDS.some((r) => r.test(t))) continue;
        // the ratio in the estimates of Chile's copper concentrate stands in the Notes, in their words, and the row keeps its unit value
        const ratio = /, that unit value of Peru times ([\d.]+), the median ratio of .+ in the (\d+) years in which its declarations are in line (\(.+\))$/.exec(t);
        if (ratio) {
          assert.ok(stands(t.slice(0, ratio.index)), `${id}: "${t}" is printed nowhere`);
          const rule = `Peru's unit value times ${ratio[1]}, the median ratio of Chile's unit value to Peru's in the ${ratio[2]} years in which Chile's declarations are in line ${ratio[3]}`;
          assert.equal(text.split(rule.toLowerCase()).length, 2, `${id}: "${rule}" is printed once`);
          continue;
        }
        // how the LPG of the United States to Mexico is estimated stands in the Notes, in their words
        const lpg = LPG_ROW.flatMap(([r, words]) => (r.test(t) ? [t.replace(r, words)] : []));
        if (lpg.length) {
          for (const words of lpg[0].split('|')) assert.ok(text.includes(words.toLowerCase()), `${id}: "${words}" is printed nowhere`);
          continue;
        }
        // the rule on the countries that re-export stands in the first warning, in its words
        const head = t.replace(/: countries that .+ may rank high through re-exports\b.*$/, '');
        if (head !== t) assert.ok(stands(head) && /: countries that .+ may rank high through re-exports\b/.test(text), `${id}: "${t}" is printed nowhere`);
        else assert.ok(stands(t), `${id}: "${t}" is printed nowhere`);
      }
  }
});

test('gold, silver and platinum: each flow keeps its declared value and its gross weight, and the rule of the estimate stands once under the list', () => {
  for (const id of ['gold', 'silver', 'pgm']) {
    const { d, out } = PAGES.find((x) => x.id === id);
    out.flows.forEach((f, i) => {
      // a warning of the row's own may follow (the platinum that India records from the United Arab Emirates)
      assert.match(f.est, /^USD [\d.]+ (?:bn|million) of declared value; customs gross weight [\d,.]+ t(?:$|; [A-Z])/, `${id}, row ${i + 1}`);
      assert.doesNotMatch(f.est, /divided by|troy ounce/, `${id}, row ${i + 1}`);
    });
    assert.equal(out.flows.length, d.flows.length);
    assert.deepEqual(out.flowsFoot.filter((t) => /price/.test(t)), [`Each row: the declared value divided by the average price of ${d.flows[0].y}, given under the table of exporters`]);
    assert.match(out.tables.exports.n, /declared value divided by [\d.,]+ USD per troy ounce, the \d{4} average (?:gold|silver|platinum) price \(World Bank Pink Sheet\)/, id);
  }
});

test('every page: the rule on the countries that re-export is printed once', () => {
  const pages = PAGES.map(({ id, printed }) => [id, printed.join('\n').match(/countries that .+? may rank high/g)?.length ?? 0]).filter(([, n]) => n);
  assert.deepEqual(pages.map(([id]) => id).sort(), ['gold', 'pgm', 'refined-products', 'silver']);
  for (const [id, n] of pages) assert.equal(n, 1, id);
});

test('every page: a sentence that the notes of two tables hold is printed once', () => {
  let shared = 0;
  for (const { id, input, printed } of PAGES) {
    const by = new Map();
    for (const { data: t, estimate } of input.tables) {
      if (estimate) continue;
      for (const k of new Set(cutNote(ownNote(t)).filter((x) => isSentence(x.text)).map((x) => pieceKey(x.text)))) by.set(k, (by.get(k) ?? 0) + 1);
    }
    for (const [k, n] of by) {
      if (n < 2) continue;
      shared++;
      // the whole sentence: up to its full stop, a semicolon, a middle dot or the end of the line
      const times = printed.join('\n').toLowerCase().split(k.toLowerCase()).slice(1).filter((after) => /^(?:$|[\n.;)]| ·)/.test(after)).length;
      assert.ok(times <= 1, `${id}: "${k}" is printed ${times} times`);
    }
  }
  assert.ok(shared > 50, `${shared} shared sentences read`);
});

test('a table whose shares are of the sum of its lines: the source line gives the total that the source publishes, and the rule is said once on the page', () => {
  const ui = src('components/ui.tsx');
  assert.match(ui, /\(the source publishes \$\{fmt\(published\)\} \$\{data\.u\}\)/);
  assert.doesNotMatch(ui, /shares are of the sum/);
  let n = 0;
  for (const { id, input, printed } of PAGES) {
    const own = input.tables.filter(({ data: t }) => !t.worldSrc && t.worldPublished != null && t.worldPublished !== t.world);
    if (!own.length) continue;
    n += own.length;
    // the builder writes the two together (ranked() and Usgs.ranked() in build_commodities.py)
    for (const { t } of own) assert.match(t.data.n ?? '', /: shares are computed on the sum/, `${id}: the note of ${t.key} says that its shares are computed on the sum of its lines`);
    // (a table that the atlas converts says it in one sentence with its factor: "shares are computed on the sum, divided by 0.6318, ...")
    assert.equal(printed.join('\n').match(/shares are computed on the sum(?!, divided)/g)?.length, 1, `${id}: the rule is said once`);
  }
  assert.ok(n > 20, `${n} tables read`);
});

test('the two years of USGS: what they are and what the mark means stand under the first table, for both years', () => {
  const tsx = src('components/views/MetalFigures.tsx');
  assert.match(tsx, /note=\{notes\.indexOf\(notes\[i\]\) === i \? notes\[i\] : ''\}/);
  assert.match(tsx, /now\.startsWith\(was\) \? `\$\{a\} and \$\{b\}: \$\{now\}`/);
  const two = PAGES.flatMap(({ id, hist }) => Object.values(hist).filter((h) => h.s === 'usgs-mcs' && h.years.length === 2).map((h) => ({ id, yl: h.yl })));
  assert.ok(two.length > 20, `${two.length} tables read`);
  for (const { id, yl } of two) assert.ok(yl[0] && yl[1].startsWith(yl[0]), `${id}: the second year says what the first one says`);
});

test('a note that stands on a line of its own keeps a year beside its figures', () => {
  // the rule of RankedBars (components/ui.tsx): a long note is a line under the source line, and the table's year goes in front of figures that name none
  const ui = src('components/ui.tsx');
  assert.match(ui, /const undated = longNote && \/\\d\/\.test\(note!\) && !\/\\b\(\?:19\|20\)\\d\\d\\b\/\.test\(note!\);/);
  assert.match(ui, /text=\{undated \? `\$\{data\.y\}: \$\{note\}` : note\}/);
  let n = 0;
  for (const { id, input, out } of PAGES)
    for (const { t, data: d } of input.tables) {
      const lead = /Here and in the table[^:]*: (?=[^.]*\d+% of world tonnage)/.exec(out.tables[t.key].n);
      if (!lead) continue;
      n++;
      assert.ok(lead[0].includes(`(${d.y})`) || /\b20\d\d\b/.test(out.tables[t.key].n.slice(lead.index)), `${id}: ${out.tables[t.key].n}`);
    }
  assert.ok(n > 0, 'shared shares read');
});

test('crude oil: no sentence of six words or more is printed twice', () => {
  const { printed } = PAGES.find((p) => p.id === 'crude-oil');
  const count = new Map();
  for (const t of printed) for (const x of t.split(/(?<=[.;:])\s+/)) if (isSentence(x)) count.set(x.trim(), (count.get(x.trim()) ?? 0) + 1);
  assert.deepEqual([...count].filter(([, n]) => n > 1).map(([x]) => x), []);
});

test('every table of exporters and importers of a source has a series by year: the place of its trend lines can be kept while the file loads', () => {
  let n = 0;
  for (const { id, d, hist } of PAGES)
    for (const k of ['exports', 'imports']) {
      if (!d[k] || d[k].s === 'atlas') continue;
      n++;
      assert.ok(hist[k], `${id}: the table of ${k} has no series by year`);
    }
  assert.ok(n >= 60, `${n} tables read`);
});

// ---------------------------------------------------------------- the page
const view = src('components/views/CommodityView.tsx');
const page = view.slice(view.indexOf('export default function CommodityView'));
const at = (s) => {
  const i = page.indexOf(s);
  assert.ok(i > 0, `the page holds ${s}`);
  assert.equal(page.indexOf(s, i + 1), -1, `${s} stands once`);
  return i;
};

test('the order of a commodity page: the key figures, the exporters, the importers, the lanes or the main flows, then the folded blocks', () => {
  const order = [
    '<div class="kpis">', '<PriceFigure commodity={id} />', '<AlertBanners commodity={id} />', 'title="What the key figures count"', "{kindEl('exports', true)}", "{kindEl('imports', true)}", 'part="gaps"', '{!hasLanes && flowsEl}',
    '<LaneSummary id={id} color={color} />', '<CommodityMonthly id={id} color={color} caveats={caveats ?? null} />', "{kindEl('production')}", "{kindEl('consumption')}", "{kindEl('reserves')}", '{hasLanes && flowsEl}', '<ProductBalance id={id} />', '<MetalFigures', '<KeyInfra id={id} />',
    'title="Main companies"', '<EventList commodity={id} fold />', 'title="Notes"', '<PageGaps id={id} />',
  ].map(at);
  assert.deepEqual(order, [...order].sort((a, b) => a - b));
  // only the main tables of exporters and importers are open; the main flows are open where the atlas maps no lane
  assert.match(page, /tableEl\(main, first \? \{ limit: FIRST_ROWS, wait: true \} : \{ fold: true \}\)/);
  assert.match(page, /<Section fold=\{hasLanes\} title=\{sectionTitle\(d, 'flows', 'Main flows'\)\}/);
  assert.match(page, /<Section fold title="What the key figures count">/);
  assert.match(src('components/AgriBlocks.tsx'), /<Section fold title=\{GAP_TITLE\}/);
});

test('a tile holds its figure, its source and its year; its note is under "What the key figures count"', () => {
  assert.match(page, /<Kpi key=\{key\} label=\{[^\n]+\} f=\{f\} value=\{value\} sub=\{sub\} \/>/);
});

test('nothing is put above something on screen: the first part waits for the names, the figures, the prices and the banners, then is drawn in one go', () => {
  assert.match(page, /const ready = catalogueSettled\.value && d !== undefined && prices\.settled && !!alerts && yearRead;/);
  // the notes are read once, when the page can be drawn: on a slow phone they take time, and each file that came before would have them read again
  assert.match(page, /const said = useMemo\(\s+\(\) =>\s+ready &&\s+commodityNotes\(\{/);
  assert.match(page, /if \(d === undefined \|\| !said\)\s+return \(\s+<>\s+\{head\}\s+<div class="panel-scroll">\{catalogueSettled\.value && <Skeleton page lines=\{8\} \/>\}<\/div>/);
  // with a History year, the line above the key figures, the seaborne figure and the tables wait for the series by year
  assert.match(page, /const yearRead = yr == null \|\| \(hist !== undefined && seaFile !== undefined\);/);
  // a file that cannot be read does not hold the page: a failure settles it too
  assert.match(view, /settled: figures !== null \|\| loaded === null/);
  assert.match(src('lib/data.ts'), /finally \{\s*catalogueSettled\.value = true;/);
});

test('a block whose file loads later keeps its place: a folded one its line, the lanes about their height, a table the line of its world', () => {
  for (const f of ['EnergyMonthly', 'CoalBlocks', 'ProductBalance', 'PaceBlock', 'EventList', 'MonthlyTrade', 'views/MetalFigures', 'views/ReferenceBlocks']) assert.match(src(`components/${f}.tsx`), /<FoldWait\b/, f);
  assert.match(view, /if \(all === undefined\) return <FoldWait \/>;/);
  assert.match(view, /\{hist === undefined && \[d\.exports, d\.imports\]\.some\(\(t\) => t && !atlasKind\(t\)\) && <FoldWait /);
  assert.match(view, /co === undefined && <FoldWait \/>/);
  assert.match(view, /if \(files === undefined && groups\?\.length\)\s+return \(\s+<Section title="Seaborne lanes">\s+<div class="lanes-wait" style=\{\{ '--lane-groups': String\(groups\.length\) \}\}>/);
  const folds = src('styles/section-fold.css');
  for (const c of ['fold-wait', 'lanes-wait']) assert.match(folds, new RegExp(`\\.${c} \\{\\s*(?:min-)?height: calc\\(`), c);
  const ui = src('components/ui.tsx');
  assert.match(ui, /!hist && props\.wait && <div class="bar-world bar-wait" aria-hidden="true" \/>/);
  assert.match(ui, /export function FoldWait/);
});

test('the line of the further tables names their kind where their own titles leave it out', () => {
  assert.equal(furtherTitle(['Top consumers — motor gasoline, EIA 2025', 'Top consumers — jet fuel, EIA 2025']), 'Top consumers: motor gasoline, EIA 2025 · jet fuel, EIA 2025');
  assert.equal(furtherTitle(['Refinery / smelter output']), 'Refinery / smelter output');
  assert.equal(furtherTitle(['EU member states, exports', 'Ferro-silicon exporters']), 'EU member states, exports · Ferro-silicon exporters');
});
