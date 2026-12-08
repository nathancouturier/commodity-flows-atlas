/**
 * The coal blocks of the two coal pages: the pure module src/lib/coalBlocks.ts against the real file (data/commodities/coal/blocks.json) and against
 * small fixtures, and a scan of the sources of the block. Every expected figure and year is read from the file or from the fixture; nothing is typed.
 *
 *     node --test web/scripts/coal-blocks.test.mjs
 *
 * Mutations each test catches: a cut at nine or at eleven rows; a "Show all" button on a list of ten; a label that does not count the rows; a block of a
 * file that is empty or partial printed as an empty table; the rank block on the Metallurgical coal page; a page other than the two coal pages that asks
 * for the file; a missing kind printed as 0; a year typed in a title; a grade line, a count of markets or a Newcastle figure typed in the component; a
 * storage call, a hex colour or a control (input, select) in the new files.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { COAL_PAGES, NO_ROW, RANK_PAGES, ROW_CUT, blocksFor, cutRows, figureText, kindOrder, pairsTitle, portsTitle, rankTitle, shareText, showAllLabel, typesTitle, worldShare, yearsText } from '../src/lib/coalBlocks.ts';
import { fmt } from '../src/lib/figureText.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const file = JSON.parse(read('../../data/commodities/coal/blocks.json'));

/** The code of a file without its comments (a string that holds `//` is not cut: the scan only needs words). */
const code = (text) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:'"`\\])\/\/.*$/gm, '$1');
const SOURCES = ['../src/lib/coalBlocks.ts', '../src/components/CoalBlocks.tsx', '../src/styles/coal-blocks.css'];

test('the two coal pages ask for the file, and the Thermal coal page alone shows the rank block', () => {
  assert.deepEqual([...COAL_PAGES].sort(), ['met-coal', 'thermal-coal']);
  assert.deepEqual([...RANK_PAGES], ['thermal-coal']);
  assert.equal(ROW_CUT, 10);
});

test('a list is cut at ten rows, and "Show all (N)" counts the rows of the list', () => {
  for (const n of [9, 10, 11, 21, 26]) {
    const rows = Array.from({ length: n }, (_, i) => i);
    assert.equal(cutRows(rows, false).length, Math.min(n, 10), `${n} rows cut`);
    assert.equal(cutRows(rows, true).length, n, `${n} rows, all`);
    assert.equal(showAllLabel(n, false), n > 10 ? `Show all (${n})` : null, `${n} rows: label`);
    assert.equal(showAllLabel(n, true), n > 10 ? 'Show fewer' : null, `${n} rows: label when all are shown`);
  }
  assert.deepEqual(cutRows([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], false), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
});

test('the long groups of the file are cut and the short one is not', () => {
  const rows = Object.fromEntries(file.pairs.groups.map((g) => [g.id, g.rows.length]));
  for (const g of file.pairs.groups) assert.equal(showAllLabel(g.rows.length, false), g.rows.length > 10 ? `Show all (${rows[g.id]})` : null, g.id);
  assert.equal(showAllLabel(rows.aus, false), null, 'the Australian group has five rows: no button');
  assert.ok(rows.us > 10 && rows.qld > 10, 'the two groups with a long list');
});

test('a figure the source has no row for is a dash, never a zero; a share is a whole per cent and "<1%" under one', () => {
  assert.equal(figureText(null, fmt), NO_ROW);
  assert.equal(figureText(undefined, fmt), NO_ROW);
  assert.equal(figureText(Number.NaN, fmt), NO_ROW);
  assert.equal(figureText(0, fmt), fmt(0), 'a real zero is a figure');
  assert.notEqual(figureText(null, fmt), '0');
  assert.equal(figureText(12.3456, fmt), fmt(12.3456));
  assert.equal(shareText(0.4734), '47%');
  assert.equal(shareText(0.0043), '<1%');
  assert.equal(shareText(0), '0%');
  assert.equal(shareText(1), '100%');
  assert.equal(shareText(null), NO_ROW);
  assert.equal(shareText(undefined), NO_ROW);
  for (const r of file.types.rows) assert.match(shareText(r.share), /^(<1|\d{1,3})%$/);
});

test('the world share is the file\'s metallurgical figure over its all-coal figure', () => {
  assert.equal(worldShare(file.types), file.types.world.met / file.types.world.all);
  assert.equal(worldShare({ world: { all: 0, met: 0 } }), null);
  assert.equal(worldShare({ world: {} }), null);
});

test('the order of the two kinds follows the page', () => {
  assert.deepEqual(kindOrder('met-coal'), ['met', 'thermal']);
  assert.deepEqual(kindOrder('thermal-coal'), ['thermal', 'met']);
});

test('the titles carry the years the file gives, not years typed in the module', () => {
  assert.equal(typesTitle(file.types), `Coal exports by type, EIA ${file.types.y}`);
  assert.equal(rankTitle(file.rank), `Production by rank, EIA ${file.rank.y}`);
  const ys = [...new Set(file.pairs.groups.map((g) => g.y))].sort();
  assert.equal(pairsTitle(file.pairs.groups), `Thermal and metallurgical coal by pair, ${yearsText(ys)}`);
  assert.equal(portsTitle(file.ports.groups), `Coal exported by port, ${yearsText(file.ports.groups.map((g) => g.y))}`);
  // another year, another title: the same module on a fixture
  assert.equal(typesTitle({ y: 2031 }), 'Coal exports by type, EIA 2031');
  assert.equal(pairsTitle([{ y: 2023 }, { y: 2024 }, { y: 2024 }]), 'Thermal and metallurgical coal by pair, 2023 and 2024');
  assert.equal(pairsTitle([{ y: 2024 }, { y: 2024 }]), 'Thermal and metallurgical coal by pair, 2024');
  assert.equal(yearsText([2022, 2023, 2024]), '2022, 2023 and 2024');
});

test('the blocks a page shows, from the real file', () => {
  const t = blocksFor('thermal-coal', file);
  assert.ok(t.types && t.pairs && t.ports && t.rank, 'the Thermal coal page has the four blocks');
  assert.equal(t.pairs.length, 3);
  assert.deepEqual(t.pairs.map((g) => g.id), ['aus', 'us', 'qld']);
  assert.equal(t.rank.rows.length, 10);
  const m = blocksFor('met-coal', file);
  assert.ok(m.types && m.pairs && m.ports);
  assert.equal(m.rank, undefined, 'the Metallurgical coal page has no rank block');
  for (const id of ['crude-oil', 'lng', 'refined-products', 'copper', '']) assert.deepEqual(blocksFor(id, file), {}, `${id}: nothing`);
});

test('a file that is empty, partial or absent gives nothing, and a block with no rows is left out', () => {
  for (const f of [null, undefined, {}, { id: 'coal' }]) assert.deepEqual(blocksFor('thermal-coal', f), {});
  const only = blocksFor('thermal-coal', { id: 'coal', types: file.types });
  assert.deepEqual(Object.keys(only), ['types']);
  const noRows = { ...file, types: { ...file.types, rows: [] }, ports: { ...file.ports, groups: [] }, rank: { ...file.rank, rows: [] }, pairs: { ...file.pairs, groups: file.pairs.groups.map((g) => ({ ...g, rows: [] })) } };
  assert.deepEqual(blocksFor('thermal-coal', noRows), {});
  // one group without rows is left out, the others stay
  const partial = blocksFor('met-coal', { ...file, pairs: { ...file.pairs, groups: [{ ...file.pairs.groups[0], rows: [] }, ...file.pairs.groups.slice(1)] } });
  assert.deepEqual(partial.pairs.map((g) => g.id), ['us', 'qld']);
  // a year that is not an integer: the block is not drawn with a title that has no year
  assert.equal(blocksFor('thermal-coal', { ...file, types: { ...file.types, y: '2025' } }).types, undefined);
  assert.equal(blocksFor('thermal-coal', { ...file, rank: { ...file.rank, y: null } }).rank, undefined);
  // not an object of the shape: nothing, and no throw
  assert.deepEqual(blocksFor('thermal-coal', { id: 'coal', pairs: { groups: 'x' }, ports: { groups: null } }), {});
});

test('the sources of the block hold no storage call, no hex colour, no control', () => {
  for (const rel of SOURCES) {
    const text = code(read(rel));
    for (const w of ['localStorage', 'sessionStorage', 'indexedDB', 'document.cookie']) assert.ok(!text.includes(w), `${rel}: ${w}`);
    assert.ok(!/#[0-9a-fA-F]{3,8}\b/.test(text), `${rel}: a hex colour`);
    assert.ok(!/\brgba?\(|\bhsla?\(|color-mix|box-shadow|text-shadow|filter:/.test(text), `${rel}: a colour function or an effect`);
  }
  const tsx = code(read('../src/components/CoalBlocks.tsx'));
  assert.ok(!/<(input|select|textarea)\b|type=["']?(checkbox|radio|range)/.test(tsx), 'no control but the buttons of the page');
  const css = code(read('../src/styles/coal-blocks.css'));
  for (const m of css.matchAll(/(?:color|background|border[a-z-]*)\s*:\s*([^;}]+)/g)) assert.ok(/var\(--|transparent|inherit|none|0\b/.test(m[1]), `a colour that is not a token: ${m[0]}`);
});

test('nothing the file holds is typed in the component: no grade line, no count of markets, no Newcastle figure, no year', () => {
  for (const rel of SOURCES.slice(0, 2)) {
    const text = code(read(rel));
    assert.ok(!/kcal|f\.o\.b|Richards Bay|Quoted grades|Pink Sheet/i.test(text), `${rel}: a grade line`);
    assert.ok(!/\b(one|two|three|four|five|six)\s+of\s+the\b/i.test(text), `${rel}: a count of markets`);
    assert.ok(!/\b(19|20)\d\d\b/.test(text), `${rel}: a year`);
    assert.ok(!/Port Kembla/.test(text), `${rel}: a Newcastle figure or its sentence (the file holds it)`);
  }
  const tsx = code(read('../src/components/CoalBlocks.tsx'));
  assert.ok(!/\bNewcastle\b/.test(tsx), 'no Newcastle in the component');
  // the grades line, the check sentence and the Newcastle sentence are the file's
  assert.match(tsx, /grades\.text/);
  assert.match(tsx, /g\.check\.text/);
  assert.match(tsx, /nsw\.text/);
  assert.match(tsx, /nsw\.url/);
});

test('the component asks for the file only on a coal page, once, and sits right after the energy monthly block', () => {
  const tsx = code(read('../src/components/CoalBlocks.tsx'));
  assert.match(tsx, /COAL_PAGES\.has\(id\)\s*\?\s*loadOptional<CoalBlocksFile>\('commodities\/coal\/blocks\.json'\)/);
  assert.equal((tsx.match(/loadOptional</g) ?? []).length, 1);
  assert.equal((tsx.match(/<Section fold /g) ?? []).length, 4, 'four blocks, each folded to its title (closed on load)');
  const view = read('../src/components/views/CommodityView.tsx').split('\n');
  const i = view.findIndex((l) => l.trim() === '<EnergyMonthly id={id} />');
  assert.ok(i > 0);
  assert.equal(view[i + 1].trim(), '<CoalBlocks id={id} />', 'the element is on its own line, directly after EnergyMonthly');
  assert.equal(view.filter((l) => l.includes('<CoalBlocks')).length, 1);
});

test('the file keeps what the page prints: the three groups are three sources, and no key `total` is in the pair block', () => {
  const walk = (x, out = []) => {
    if (Array.isArray(x)) x.forEach((v) => walk(v, out));
    else if (x && typeof x === 'object') for (const [k, v] of Object.entries(x)) (out.push(k), walk(v, out));
    return out;
  };
  assert.equal(new Set(file.pairs.groups.map((g) => g.s)).size, file.pairs.groups.length);
  assert.ok(!walk(file.pairs).includes('total'));
  // the check sentence is the file's, read as a whole: its count is not recomputed or typed here
  assert.match(file.pairs.groups[0].check.text, /^For (none|all|\w+) (of the \w+ )?markets? the Department's two figures add to within 2% /);
});
