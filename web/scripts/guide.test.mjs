/**
 * The Guide of the About window (src/lib/guide.ts, src/components/AboutGuide.tsx). The test builds the list of what exists from the source files and the
 * data files, and requires the Guide to describe each of them and nothing else: a control, a dropdown, a legend word or a unit with no entry fails
 * here, and so does an entry for something that is gone. A test shows that a thing has an entry, not that the sentence is still true: the sentences
 * were each tried in the browser when they were written.
 * guide.ts, legendText.ts and figureText.ts import nothing at run time, so Node runs them as they are; the components are read as text.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { GUIDE, UNIT_BASE, UNIT_SYMBOL, splitUnit } from '../src/lib/guide.ts';
import { LEGEND, gapText, laneScaleTitle, mixedTitle, rampCaption } from '../src/lib/legendText.ts';
import { FAMILY_LABEL, SEGMENT_LABEL } from '../src/lib/figureText.ts';
import { baseHead, reporterLabel } from '../src/lib/monthlyTrade.ts';
import { AVG_DAYS, AVG_MIN_QUOTES, AVG_MONTHS, movingAverage12 } from '../src/lib/priceAnalysis.ts';
import { lateLine } from '../src/lib/priceWords.ts';
import ts from 'typescript';
import { IMPERATIVE_STARTS, breaks, sentencesOf } from './text-rules.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const stripComments = (src) => src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\{\/\*[\s\S]*?\*\/\}/g, '').replace(/(^|[^:'"`])\/\/[^\n]*/g, '$1');
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

const guideSource = stripComments(read('../src/lib/guide.ts'));
const guideRaw = read('../src/lib/guide.ts');
const aboutGuide = stripComments(read('../src/components/AboutGuide.tsx'));
const aboutDialog = stripComments(read('../src/components/AboutDialog.tsx'));
const aboutHost = stripComments(read('../src/components/AboutHost.tsx'));
const topBar = stripComments(read('../src/components/TopBar.tsx'));
const searchSource = stripComments(read('../src/components/Search.tsx'));
const sidePanel = stripComments(read('../src/components/SidePanel.tsx'));
const legendSource = stripComments(read('../src/components/Legend.tsx'));
const layerSource = stripComments(read('../src/components/LayerSwitches.tsx'));
const uiSource = stripComments(read('../src/components/ui.tsx'));

const entries = GUIDE.flatMap((s) => s.entries.map((e) => ({ ...e, section: s.id })));
const coversOf = (prefix) => entries.filter((e) => e.covers?.startsWith(prefix)).map((e) => e.covers.slice(prefix.length));

// ------------------------------------------------------------------ what exists, read from the files

/** The `aria-label` of every `<button>` of a source. */
const buttonLabels = (src) => [...src.matchAll(/<button\b[^>]*?\baria-label="([^"{]+)"/g)].map((m) => m[1]);

/** The name of every `<Dropdown>` of a source: the first `name="..."` after each tag opens. */
export function dropdownNames(src) {
  const out = [];
  for (const m of src.matchAll(/<Dropdown\b/g)) {
    const name = /\bname="([^"]+)"/.exec(src.slice(m.index, m.index + 300));
    assert.ok(name, 'a Dropdown has a name');
    out.push(name[1]);
  }
  return out;
}

/** The text of a function of a source, from its name to the next top-level function. */
function fn(src, name) {
  const at = src.indexOf(`function ${name}`);
  assert.ok(at >= 0, `${name} is in the source`);
  const next = src.slice(at + 10).search(/\n(?:export )?function /);
  return src.slice(at, next < 0 ? undefined : at + 10 + next);
}

const quoted = (re, src) => [...src.matchAll(re)].map((m) => m[1] ?? m[2]);
const literalsOf = (src, key) => quoted(new RegExp(`\\b${key}:\\s*(?:'((?:[^'\\\\]|\\\\.)*)'|"((?:[^"\\\\]|\\\\.)*)")`, 'g'), src);

/** The labels and descriptions of the layer switches, the colour options and the infrastructure types, read from the sources that define them. */
const layersBlock = layerSource.slice(layerSource.indexOf('export const LAYERS'), layerSource.indexOf('as const;', layerSource.indexOf('export const LAYERS')));
const metricsBlock = sidePanel.slice(sidePanel.indexOf('export const METRICS'), sidePanel.indexOf('];', sidePanel.indexOf('export const METRICS')));
const infraBlock = uiSource.slice(uiSource.indexOf('export const INFRA_META'), uiSource.indexOf('export const INFRA_ORDER'));
const INTERFACE_WORDS = {
  'a layer switch label': literalsOf(layersBlock, 'label'),
  'a layer switch description': literalsOf(layersBlock, 'desc'),
  'a colour option': literalsOf(metricsBlock, 'label'),
  'an infrastructure type label': literalsOf(infraBlock, 'label'),
  'an infrastructure type name': literalsOf(infraBlock, 'plural'),
  'a family name': Object.values(FAMILY_LABEL),
  'a segment name': Object.values(SEGMENT_LABEL),
  'a word of the legend': Object.values(LEGEND),
};

// ------------------------------------------------------------------ the entries

test('every entry has an id, a term and a sentence, and the ids and the things they cover are not repeated', () => {
  const ids = new Set();
  const covers = new Set();
  for (const e of entries) {
    assert.ok(e.id && e.term && e.text, `entry ${e.id} has a term and a text`);
    assert.ok(!ids.has(e.id), `${e.id} is not repeated`);
    ids.add(e.id);
    assert.ok(e.covers, `${e.id} says what it covers`);
    assert.ok(!covers.has(e.covers), `${e.covers} is described once`);
    covers.add(e.covers);
    for (const s of [e.term, e.text]) {
      assert.ok(!/\n/.test(s) && !/ {2}/.test(s) && s === s.trim(), `${e.id}: one line, single spaces, no edge space`);
    }
  }
  assert.ok(new Set(GUIDE.map((s) => s.id)).size === GUIDE.length, 'the sections are not repeated');
});

test('the top-bar buttons each have an entry, and so does the name; no entry is left for a button that is gone', () => {
  const labels = [...buttonLabels(topBar), ...buttonLabels(fn(searchSource, 'SearchButton'))];
  assert.ok(labels.length >= 4, 'the buttons were found');
  assert.ok(/class="brand-link"[^>]*href="\.\/"/.test(topBar), 'the name is a link to the address of the atlas');
  const covered = coversOf('topbar:');
  assert.deepEqual([...covered].sort(), ['name', ...labels].sort(), 'the entries are the name and the buttons');
  for (const l of labels) {
    const e = entries.find((x) => x.covers === `topbar:${l}`);
    assert.equal(e.term, l, `the term of the ${l} entry is the button's own name`);
  }
});

test('each place the Guide names is a place of the interface', () => {
  const proof = {
    controls: [sidePanel, /id="controls"/],
    legend: [legendSource, /id="map-legend"/],
    map: [stripComments(read('../src/components/MapView.tsx')), /export function MapView/],
    page: [stripComments(read('../src/components/DetailPanel.tsx')), /export function DetailPanel/],
  };
  assert.deepEqual(coversOf('place:').sort(), Object.keys(proof).sort(), 'the entries are the places of the table');
  for (const [name, [src, re]] of Object.entries(proof)) assert.ok(re.test(src), `the ${name} exists`);
});

test('every dropdown of the Controls panel has an entry, and no entry is left for one that is gone', () => {
  const names = dropdownNames(sidePanel);
  assert.ok(names.length > 0, 'the dropdowns were found');
  assert.equal(new Set(names).size, names.length, 'the names are distinct');
  assert.deepEqual(coversOf('dropdown:').sort(), [...names].sort());
  for (const n of names) assert.equal(entries.find((e) => e.covers === `dropdown:${n}`).term, n, `the term of ${n} is the dropdown's name`);
});

test('the test sees a dropdown that is added, whatever the order of its attributes', () => {
  const made = `${sidePanel}\n<Dropdown stack value={1} name="A new one" open={x}>\n<Dropdown\n  name="And another">`;
  const names = dropdownNames(made);
  assert.ok(names.includes('A new one') && names.includes('And another'));
  assert.equal(names.length, dropdownNames(sidePanel).length + 2);
});

test('Search names the kinds it finds, all of them and nothing else', () => {
  const src = read('../src/lib/search.ts');
  const block = src.slice(src.indexOf('export const KINDS'), src.indexOf('];', src.indexOf('export const KINDS')));
  const labels = literalsOf(block, 'label');
  assert.ok(labels.length > 0, 'the kinds were found');
  const text = entries.find((e) => e.covers === 'topbar:Search').text;
  const list = /^Search finds (.+?)\. /.exec(text)[1].split(/, | and /).map((s) => s.toLowerCase());
  assert.deepEqual([...list].sort(), labels.map((l) => l.toLowerCase()).sort(), 'the entry lists the kinds of search.ts');
  assert.ok(!/from '\.\.\/lib\/search'|from '\.\/Search'/.test(aboutGuide), 'AboutGuide does not import the search chunk');
});

// ------------------------------------------------------------------ the derived lists

test('the lists the interface holds are printed from the constants themselves and typed nowhere in the Guide', () => {
  for (const name of ['LAYERS', 'INFRA_ORDER', 'INFRA_META', 'METRICS', 'FAMILY_LABEL', 'SEGMENT_LABEL']) {
    assert.match(aboutGuide, new RegExp(`\\b${name}\\b`), `AboutGuide.tsx prints ${name}`);
  }
  for (const [what, values] of Object.entries(INTERFACE_WORDS)) {
    assert.ok(values.length > 0, `${what}: the values were found`);
    for (const v of values) {
      const literal = new RegExp(`(['"\`])${esc(v)}\\1`);
      assert.ok(!literal.test(aboutGuide), `AboutGuide.tsx types ${what} again: ${v}`);
      assert.ok(!literal.test(guideSource), `guide.ts types ${what} again: ${v}`);
    }
  }
});

/** The keys of LEGEND the Guide does not reference, each with its reason. */
const UNREFERENCED = {
  widthIsVolume: 'the legend reads this only where a lane has no scale, which no state of the current data draws; the Guide gives the width rule through LEGEND.widthRule and the key through LEGEND.width',
};

test('every word of the legend is described through its key, bar the few that are listed with their reason', () => {
  for (const key of Object.keys(UNREFERENCED)) assert.ok(key in LEGEND, `${key} is still a key of LEGEND`);
  for (const key of Object.keys(LEGEND)) {
    const used = new RegExp(`\\bLEGEND\\.${key}\\b`).test(aboutGuide);
    if (key in UNREFERENCED) assert.ok(!used, `${key} is referenced, so it leaves the list of exceptions`);
    else assert.ok(used, `AboutGuide.tsx describes LEGEND.${key}`);
  }
  assert.match(aboutGuide, /mixedTitle\(true, true\)/, 'the Guide shows the full variant of the title of "Sea and overland"');
  for (const f of ['rampCaption']) assert.match(aboutGuide, new RegExp(`\\b${f}\\(`), `the form of the ramp's caption comes from ${f}`);
});

test('the History line of the legend is printed only with the Infrastructure layer on, and the entry says so', () => {
  const infra = legendSource.slice(legendSource.indexOf('{infraOn && ('));
  assert.ok(infra.includes('year.value != null') && infra.includes('LEGEND.historyNote'), 'the line is in the block of the Infrastructure layer, for a year of the timeline');
  assert.ok(!legendSource.slice(0, legendSource.indexOf('{infraOn && (')).includes('LEGEND.historyNote'), 'and nowhere before that block');
  const text = entries.find((e) => e.id === 'legend-history').text;
  assert.ok(text.includes('a year of the History timeline is open and the Infrastructure layer is on'), 'the entry names both conditions');
});

test('the Guide draws the legend with the legend\'s own segments, status keys, size and families', () => {
  const segments = (src) => /const SEGMENTS: Segment\[\] = (\[[^\]]*\])/.exec(src)?.[1].replace(/\s+/g, '');
  assert.ok(segments(legendSource), 'Legend.tsx has its segments');
  assert.equal(segments(aboutGuide), segments(legendSource), 'the same segments');
  const px = (src) => /const STATUS_KEY_PX = (\d+);/.exec(src)?.[1];
  assert.ok(px(legendSource), 'Legend.tsx has the size of its status keys');
  assert.equal(px(aboutGuide), px(legendSource), 'drawn at the same size');
  assert.match(aboutGuide, /statusRingSvg\(k\.st, \{ size: STATUS_KEY_PX \}\)/, 'the rings are made by the function the legend calls');
  const order = (src, re) => [...src.matchAll(re)].map((m) => m[1]);
  assert.deepEqual(
    order(aboutGuide, /st: '(\w+)', label: LEGEND\.status/g),
    order(legendSource, /statusRingSvg\('(\w+)', \{ size: STATUS_KEY_PX \}\)/g),
    'the same five statuses in the same order',
  );
  const families = /const FAMILIES: Family\[\] = (\[[^\]]*\])/.exec(sidePanel)?.[1];
  assert.ok(families, 'the panel has its families');
  const own = Object.keys(FAMILY_LABEL).filter((f) => f !== 'freight');
  assert.deepEqual(JSON.parse(families.replace(/'/g, '"')), own, 'the three families of the panel are the labels of FAMILY_LABEL but Freight');
  assert.match(aboutGuide, /Object\.keys\(FAMILY_LABEL\)[^;]*filter\(\(f\) => f !== 'freight'\)/, 'the Guide takes them from FAMILY_LABEL');
});

test('the legend entries of GUIDE are the ones AboutGuide places, and the rest of the Guide is printed from the list', () => {
  for (const e of entries.filter((x) => x.section === 'legend')) {
    assert.match(aboutGuide, new RegExp(`entry\\('${e.id}'\\)`), `AboutGuide.tsx places ${e.id}`);
  }
  assert.match(aboutGuide, /GUIDE\.map\(/, 'the other sections are printed from GUIDE');
  assert.match(aboutGuide, /props\.section\.entries\.map\(/, 'entry by entry');
  assert.match(aboutGuide, /<UnitList label="Bases" units=\{UNIT_BASE\}/);
  assert.match(aboutGuide, /<UnitList label="Symbols and words" units=\{UNIT_SYMBOL\}/);
});

test('the Guide has no heading above the third level, no table, no button, no link, no tab stop, no storage and no request', () => {
  assert.ok(!/<h[12]\b|<table\b|<button\b|<a\b|<details\b|<summary\b|tabIndex|onClick|onKeyDown|href=/.test(aboutGuide), 'only sections, lists and words');
  assert.ok(!/localStorage|sessionStorage|indexedDB|document\.cookie|fetch\(|load[A-Za-z]*\(|import\(/.test(aboutGuide), 'it keeps nothing and asks for nothing');
  assert.ok(!/localStorage|sessionStorage|indexedDB|document\.cookie/.test(guideSource));
  assert.match(aboutGuide, /<h3>\{props\.section\.title\}<\/h3>/, 'a heading of the third level for each section');
});

// ------------------------------------------------------------------ the units

const dataDir = path.join(here, '..', '..', 'data', 'commodities');
const indexUnits = () => [...new Set(JSON.parse(fs.readFileSync(path.join(dataDir, 'index.json'), 'utf8')).map((c) => c.unit).filter(Boolean))];
/**
 * The units of the tables of the commodity files, read from the files: the `u` of every table (an object with a string `u` and a list of `rows`, at any depth, so
 * "Mt alumina" of the bauxite consumption table is read as well as the `extra` tables and `reserves`) and the `u` of every quantity of the flows of the choke points
 * (mb/d, bcf/d). A share in per cent is not a unit of a quantity and is left out. A unit that stands only in a table, such as Mtpa, is a unit the Guide must explain too.
 */
const tableUnits = () => {
  const out = new Set();
  const walk = (o) => {
    if (!o || typeof o !== 'object') return;
    if (typeof o.u === 'string' && Array.isArray(o.rows)) out.add(o.u);
    for (const v of Object.values(o)) walk(v);
  };
  for (const f of fs.readdirSync(dataDir)) {
    if (!f.endsWith('.json') || f === 'index.json') continue;
    walk(JSON.parse(fs.readFileSync(path.join(dataDir, f), 'utf8')));
  }
  return [...out, ...chokepointUnits()];
};
const chokepointUnits = () => {
  const out = new Set();
  const walk = (o) => {
    if (!o || typeof o !== 'object') return;
    if (o.f && typeof o.f.u === 'string' && o.f.u !== '%') out.add(o.f.u);
    for (const v of Object.values(o)) walk(v);
  };
  walk(JSON.parse(fs.readFileSync(path.join(here, '..', '..', 'data', 'freight', 'chokepoints.json'), 'utf8')));
  return [...out];
};
const profileUnits = () => {
  const out = new Set();
  for (const f of fs.readdirSync(dataDir)) {
    if (!f.endsWith('.json') || f === 'index.json') continue;
    const summary = JSON.parse(fs.readFileSync(path.join(dataDir, f), 'utf8')).summary ?? {};
    for (const tile of Object.values(summary)) if (tile && typeof tile.u === 'string') out.add(tile.u);
  }
  return [...out];
};

/** What the tables lack to read a unit: an empty list means the Guide explains it. */
export function unitProblems(unit) {
  const parts = splitUnit(unit);
  if (!parts) return [`${unit}: not a base, optionally followed by one symbol`];
  const out = [];
  if (!(parts.base in UNIT_BASE)) out.push(`${unit}: the base ${parts.base} is not in UNIT_BASE`);
  if (parts.symbol !== null && !(parts.symbol in UNIT_SYMBOL)) out.push(`${unit}: the symbol ${parts.symbol} is not in UNIT_SYMBOL`);
  return out;
}

test('every unit of the commodity menu, of the tiles and of the tables of the commodity pages is a base and a symbol of the tables', (t) => {
  const menu = indexUnits();
  const tiles = profileUnits();
  const tables = tableUnits();
  assert.ok(menu.length > 0 && tiles.length > 0 && tables.length > 0, 'the units were read from the files');
  assert.ok(tables.includes('Mtpa'), 'the four LNG capacity tables are read');
  for (const u of ['Mt alumina', 'mb/d', 'bcf/d']) assert.ok(tables.includes(u), `${u} is read from the files`);
  const problems = [...menu, ...tiles, ...tables].flatMap(unitProblems);
  assert.deepEqual(problems, [], 'every unit is explained; add its base or symbol to web/src/lib/guide.ts');
  const used = new Set([...menu, ...tiles, ...tables].flatMap((u) => [splitUnit(u).base, splitUnit(u).symbol]));
  const unused = [...Object.keys(UNIT_BASE), ...Object.keys(UNIT_SYMBOL)].filter((k) => !used.has(k));
  t.diagnostic(`checked ${menu.length} units of the menu, ${tiles.length} units of the tiles and ${tables.length} units of the tables of the pages; ${unused.length} entries of the tables are used by none of them${unused.length ? `: ${unused.join(', ')}` : ''}`);
  console.log(`units: ${menu.length} of the menu, ${tiles.length} of the tiles, ${tables.length} of the tables; table entries no unit uses: ${unused.join(', ') || 'none'}`);
});

test('the unit splitter reads the forms of the atlas, and the check sees a unit the tables lack', () => {
  assert.deepEqual(splitUnit('tU'), { base: 't', symbol: 'U' });
  assert.deepEqual(splitUnit('Mt'), { base: 'Mt', symbol: null });
  assert.deepEqual(splitUnit('kb/d'), { base: 'kb/d', symbol: null });
  assert.deepEqual(splitUnit('kt Cu'), { base: 'kt', symbol: 'Cu' });
  assert.deepEqual(splitUnit('mb/d'), { base: 'mb/d', symbol: null });
  assert.deepEqual(splitUnit('bcf/d'), { base: 'bcf/d', symbol: null });
  assert.deepEqual(splitUnit('Mt alumina'), { base: 'Mt', symbol: 'alumina' });
  for (const b of Object.keys(UNIT_BASE)) assert.deepEqual(splitUnit(b), { base: b, symbol: null }, `${b}, a base of the table, is read as a unit`);
  assert.deepEqual(splitUnit('Mt Cr2O3'), { base: 'Mt', symbol: 'Cr2O3' });
  for (const odd of ['', 'kt  Cu', 'kt Cu Ni', 'Gt', 'tonnes', ' Mt', 'Mt ', 'tUU', 'kT']) assert.equal(splitUnit(odd), null, `"${odd}" is not a unit of the tables`);
  assert.deepEqual(unitProblems('kt Cu'), []);
  assert.equal(unitProblems('kt Zz').length, 1, 'a symbol the table lacks is a problem');
  assert.equal(unitProblems('Gt').length, 1, 'a base the table lacks is a problem');
  assert.equal(unitProblems('Mt K2O Cu').length, 1, 'two symbols are not a unit');
});

test('a unit written without a space is named, with the words that say so, by the entry that explains how a unit is read', () => {
  const glued = [...new Set([...indexUnits(), ...profileUnits()].filter((u) => splitUnit(u)?.symbol && !u.includes(' ')))];
  assert.deepEqual(glued, ['tU'], 'the units of the files that are a base and a symbol with no space between them');
  const reading = textOf('units-reading');
  for (const u of glued) {
    const { base, symbol } = splitUnit(u);
    assert.ok(reading.includes(`“${u}”`), `the entry quotes ${u}`);
    assert.ok(reading.includes('with no space'), 'and says that it is written with no space');
    assert.ok(reading.includes(UNIT_SYMBOL[symbol]) && base in UNIT_BASE, `and says what it counts: ${UNIT_SYMBOL[symbol]}`);
  }
});

test('the tables hold the words of the units, in one line each, and say nothing of which figure a unit belongs to', () => {
  for (const [k, v] of [...Object.entries(UNIT_BASE), ...Object.entries(UNIT_SYMBOL)]) {
    assert.ok(k && v && v === v.trim() && !/\n/.test(v), `${k} has its words`);
    assert.deepEqual(breaks(v), [], `${k}: ${v}`);
    assert.ok(!/contained/i.test(v), 'the tables do not say what the figure measures');
  }
  assert.ok(!/contained|gross weight|production unit/i.test(entries.map((e) => e.text).join(' ')), 'the entries do not say which figure a unit chip belongs to');
});

// ------------------------------------------------------------------ the words

/** The words the JSX of a function prints: expressions and tags taken out, white space folded. */
const words = (jsx) => jsx.replace(/\{[^{}]*\}/g, ' ').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

/**
 * Two controls of the price explorer and two cells of the monthly blocks carry a number in their label. The Guide names a control by its label, so the label is not a figure the entry types:
 * the helper reads the text with those labels set aside (the labels are asserted to be the controls' own, below).
 */
const PRICE_LABELS = ['Index to 100', '12-month average'];
const MONTHLY_LABELS = ['Last 12 months', '24 months'];
const CONTROL_LABELS = [...PRICE_LABELS, ...MONTHLY_LABELS];
/**
 * The definition of the 12-month average, which carries its two counts: a monthly series over the twelve months ending at each date, a daily one over the 365 days ending
 * there. The test below holds the words to the constants and to the function the line is drawn with, so that the counts cannot go stale.
 */
const AVERAGE_WORDS = 'the twelve months ending at each date (for a daily series, over the 365 days ending there)';
/**
 * The rule of the list of the bloc on a commodity page, which carries its two figures. The test at the end of the monthly tests holds the words to BLOC_PARTNERS and
 * BLOC_MIN_KT of the builder. The phrase holds the label "Last 12 months", so it is set aside before the labels are.
 */
const BLOC_WORDS = 'at most twelve origins, the largest of the Last 12 months among those whose imports reach 1 kt over the months of the file';
const plain = (text) => [BLOC_WORDS, ...CONTROL_LABELS, AVERAGE_WORDS].reduce((t, l) => t.split(l).join('X'), text);

// ------------------------------------------------------------------ the sentences of the price explorer's own files

/** The verbs that start the name of a control, and may start no sentence: the list of the shared rules does not hold them. */
const NAME_VERBS = ['Add', 'Back', 'Clear', 'Close', 'Remove', 'Search', 'Sort', 'Rebase', 'Skip', 'Pick', 'Choose', 'Click', 'Hover', 'Touch', 'Drag', 'Use', 'Try', 'Show', 'Open', 'Look'];
/**
 * More verbs an interface plausibly uses to give an instruction, which neither list above holds. The rule knows the verbs of its lists and no
 * others: a text that starts with a verb that is in none of them passes, so a verb that turns up in a sentence is added here. Not every verb can be
 * on the list: one that is also the name of a control or a plain noun in a true statement would flag the explorer's own words ("Change" is
 * the label of a tile of the explorer and is not on it).
 */
const MORE_VERBS = ['Wait', 'Move', 'Navigate', 'Retry', 'Refresh', 'Expand', 'Collapse', 'Apply', 'Enable', 'Disable', 'Keep', 'Let',
  'Reload', 'Review', 'Reset', 'Save', 'Share', 'Compare', 'Cancel', 'Export', 'Adjust', 'Bookmark', 'Ensure', 'Remember', 'Set', 'Resize'];
const VERBS = new Set([...NAME_VERBS, ...MORE_VERBS, ...IMPERATIVE_STARTS]);
const capital = (w) => (w ? w[0].toUpperCase() + w.slice(1) : w);
const firstWord = (s) => capital(/^[A-Za-z]+/.exec(s)?.[0]);

/**
 * The texts a component can print: its string literals, its template strings (an expression inside a template is read as X) and the text between
 * JSX tags, found with the TypeScript parser that the project type checks with, so that an apostrophe inside a sentence, a template inside a
 * template or a `>` of an expression does not put the scan out of step (a scan by regular expression lost the title of the price board's rows
 * that way). A string that only names something for the code is left out: an import path, the key of a property that holds no space (a key that
 * reads as words is printed when the object is listed, so it is read), a key of the keyboard compared with `e.key` by `===`, `!==`, `==` or `!=`
 * or named in a `case` (an expression such as `'Choose ' + e.key` is a sentence). A text is kept when it starts with a capital word (followed by a
 * space, a comma, a colon, a semicolon, a full stop, a question or exclamation mark, or the end), or with a sign before its first word
 * ("· click a marker to open the event"), or when it is in lower case, has at least two words and its first word, capitalised, is a verb of the
 * lists: a class name, an id or a unit in lower case is not a sentence, and none of the explorer's class lists or ids starts with such a verb.
 * A text of two words or more that starts in lower case with another word is kept too when the rule finds something further in it: it is the end
 * of a sentence that a value or a tag cuts off from its start ("{n} series max. Remove one of the series shown to add another." is read as
 * "series max. Remove one ...", and the thirteenth release printed that sentence), or a piece of one that holds a second person.
 * The text of an element that holds at least one text and one tag is also read as one text: the pieces alone would hide a verb that sits in a tag
 * of its own ("{n} series at most; <b>remove</b> one" is three pieces, none of which starts a statement with a verb, and one text "X series at
 * most; remove one"). A value is read as X there too. The words of an inline tag (b, i, em, strong, code, span, a, sub, sup) are read in their
 * place. Any other child (a block, a component, a tag that closes itself, a tag outside that list) is a break, as a middle dot is, with its own
 * words between two breaks: "{n} series at most; <small>remove</small> one" is read as "X series at most; · remove · one", and its pieces are
 * still read one by one. Not seen: a verb that is a value of its own ("{'remove'}" is read as X) or that is written with a character entity.
 * A control's own label is a name, not a sentence: the allowance names the exact names of buttons and fields, and every other text is read by the
 * rules of the Guide.
 */
const INLINE_TAGS = new Set(['b', 'i', 'em', 'strong', 'code', 'span', 'a', 'sub', 'sup']);
function printedLiterals(src, file = 'component.tsx') {
  const sf = ts.createSourceFile(file, src, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  const out = new Set();
  const add = (text) => {
    const s = text.replace(/\s+/g, ' ').trim();
    const starts = /^[A-Z][A-Za-z]*([ ,:;.?!]|$)/.test(s) || /^[^\w\s]+\s*[A-Za-z]+ /.test(s) || (/^[a-z]+ \S/.test(s) && VERBS.has(firstWord(s)));
    const cutOff = /\S \S/.test(s) && (statementsOf(s).some((p) => VERBS.has(firstWord(p))) || breaks(s, { digits: true }).length > 0);
    if (starts || cutOff) out.add(s);
  };
  // the words of an element as one text: a value is X, an inline tag gives its own words in their place, and any other child (a block, a
  // component, a tag that closes itself, a tag outside the list) is a break, with its own words between two breaks when it has some
  const flat = (e) => e.children.map((c) => (ts.isJsxText(c) ? c.text : ts.isJsxExpression(c) ? ' X '
    : ts.isJsxElement(c) ? (INLINE_TAGS.has(c.openingElement.tagName.getText(sf)) ? flat(c) : ` · ${flat(c)} · `) : ' · ')).join('');
  const namesAKey = (n) => {
    const p = n.parent;
    if (ts.isCaseClause(p)) return true;
    return ts.isBinaryExpression(p) && ['===', '!==', '==', '!='].includes(p.operatorToken.getText(sf)) && /\.key$/.test((p.left === n ? p.right : p.left).getText(sf));
  };
  const walk = (n) => {
    if (ts.isImportDeclaration(n) || ts.isExportDeclaration(n)) return;
    if (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) {
      if (!namesAKey(n) && !(ts.isPropertyAssignment(n.parent) && n.parent.name === n && !/\s/.test(n.text))) add(n.text);
    } else if (ts.isTemplateExpression(n)) add(n.head.text + n.templateSpans.map((s) => `X${s.literal.text}`).join(''));
    else if (ts.isJsxText(n)) add(n.text);
    else if (ts.isJsxElement(n)) {
      if (n.children.some((c) => ts.isJsxText(c) && c.text.trim()) && n.children.some((c) => ts.isJsxElement(c) || ts.isJsxSelfClosingElement(c))) add(flat(n));
    }
    ts.forEachChild(n, walk);
  };
  walk(sf);
  return [...out];
}
/**
 * The parts of a text that each start a statement: its sentences (also one that starts in lower case after a full stop, a question mark or an
 * exclamation mark: "Shown now. click to remove"), and inside one what follows a middle dot ("Shown now · click to remove"), a
 * colon or a semicolon ("... months the source estimates: hover them."), a dash or a slash with a space on each side ("Zoomed - drag to move",
 * "Three series / remove one"), a comma ("The chart is empty, add a series"), a closing bracket or an ellipsis ("Shown (three at most) remove
 * one"), or one of the words "and", "then", "so", "but", "or", "now" ("Three series shown then remove one"), which is not the first word of the
 * part it opens; a sign before the first word of a part is not its first word either ("so “remove one”" is read as "remove one").
 * What the split does not see, and the rule therefore lets pass: an instruction in the middle of a statement, after a plain word ("three series
 * shown remove one first"), after an opening bracket, after a hyphen with no space before the verb, and one worded as a possibility ("one can
 * remove a series").
 * The price of the split is a false alarm: a noun spelled like a verb of the lists at the start of a part ("Share of the total", "Review of the
 * month", "... the range, close to the end") or after an abbreviation ("approx. set by the source") is read as an instruction. None of the
 * explorer's texts has one. The day a true text is refused, it is reworded so that the part starts with another word; if it cannot be, that exact
 * text joins the allowance of instructionsIn with its reason, as the names of the controls do. The split is not loosened for it.
 */
const JOINING_WORDS = 'and|then|so|but|or|now';
const statementsOf = (text) => sentencesOf(text)
  .flatMap((s) => s.split(new RegExp(` · |[:;,] | [-–—] | / |(?<=[.?!)…])\\s+|\\s(?=(?:${JOINING_WORDS}) )`)))
  .map((s) => s.replace(/^[^A-Za-z]+/, '').replace(new RegExp(`^(?:${JOINING_WORDS}) `, 'i'), '').replace(/^[^A-Za-z]+/, '').trim())
  .filter(Boolean);
/**
 * The names of controls, each allowed for its exact text: the label of a button or of a field says what the control does. The name of the sort button
 * of the price board ('Ascending order', 'Descending order') says the order of the list: it is read by the scan like any other text and is not in this set.
 */
const CONTROL_NAMES = new Set(['Go', 'Clear', 'Add series', 'Back to chart', 'Sort by', 'Close price explorer', 'Close the price board', 'Remove X', 'Search price series']);
/**
 * The lines under the explorer's chart: the line of the chart in its two forms (a touch screen, a mouse), and the end of the line above it,
 * which lists the kinds of events drawn on the chart. The owner decided that the lines under the charts stay as they are, under the charts
 * of the passage pages and of the price drawer (PROGRESS.md, "Decisions of the owner", "Lines under the charts"): the rule against a
 * sentence that tells the visitor what to do does not cover these three, and only these three. All three are as the thirteenth release
 * shows them.
 */
const EVENTS_LINE = '· click a marker to open the event';
const CHART_LINES = new Set(['Touch the chart to read values · the range buttons zoom', 'Drag to zoom · double-click resets · Esc closes', EVENTS_LINE]);

/**
 * The one rule of the explorer's texts, used by the test of the four files and by the test of the scan: the texts of a source that tell the
 * visitor what to do, each with its reason. A text breaks the rule when `breaks` of the shared rules finds something in it (a sentence that starts
 * with a verb of the shared list, a second person, a forbidden phrase), or when a statement of it starts with a verb of NAME_VERBS, MORE_VERBS or
 * the shared list; the statements are the sentences and the parts after a middle dot, a colon, a semicolon, a dash, a slash, a comma, a closing
 * bracket, an ellipsis or a joining word (see statementsOf, which also says what the split does not see).
 * `allowed` is the set of texts that pass unread: the names of controls, and in the price drawer the lines under its chart.
 */
/** The reasons for which the rule refuses one text: what `breaks` finds in it, then each statement of it that starts with a verb of the lists. */
const reasonsIn = (t) => [...breaks(t, { digits: true }), ...statementsOf(t).filter((s) => VERBS.has(firstWord(s))).map((s) => `a statement starting with the verb ${firstWord(s)}: ${s}`)];
function instructionsIn(src, file, allowed = new Set()) {
  const found = [];
  for (const t of printedLiterals(src, file)) {
    if (allowed.has(t)) continue;
    for (const reason of reasonsIn(t)) found.push({ text: t, reason });
  }
  return found;
}

test('no sentence that the price explorer prints, in a label, a title, a message or a line of text, tells the visitor what to do', () => {
  const files = ['PriceDrawer.tsx', 'PriceBoard.tsx', 'PricePop.tsx', 'PriceUnits.tsx', 'SeasonalFold.tsx'];
  // these are the components of the explorer: a component added to it is named Price... or Seasonal... and joins the list (PriceFigure.tsx is the
  // key figure of a commodity page, outside the explorer)
  const inFolder = fs.readdirSync(new URL('../src/components/', import.meta.url)).filter((n) => /^(Price|Seasonal).*\.tsx$/.test(n) && n !== 'PriceFigure.tsx');
  assert.deepEqual([...files].sort(), inFolder.sort(), 'every component of the explorer is read');
  let seen = 0;
  for (const f of files) {
    const src = read(`../src/components/${f}`);
    seen += printedLiterals(src, f).length;
    const allowed = new Set([...CONTROL_NAMES, ...(f === 'PriceDrawer.tsx' ? CHART_LINES : [])]);
    assert.deepEqual(instructionsIn(src, f, allowed), [], `${f} prints a text that tells the visitor what to do`);
  }
  assert.ok(seen > 150, `${seen} literals read`);
  // the names that the allowance holds are printed as the names of controls
  const drawer = read('../src/components/PriceDrawer.tsx');
  for (const n of ['Add series', 'Close price explorer', 'Remove ${d.meta.name}', 'Search price series']) assert.ok(drawer.includes(n), `${n} is a name in PriceDrawer.tsx`);
  assert.ok(read('../src/components/PriceBoard.tsx').includes('Back to chart'));
  // the lines under the chart are printed once, in their two elements in the notes, and nowhere else in these files
  for (const line of CHART_LINES) {
    assert.equal(drawer.split(line).length - 1, 1, `"${line}" is in PriceDrawer.tsx once, whatever the quotes or the tags around it`);
    assert.equal(drawer.split(line === EVENTS_LINE ? `<span>${line}</span>` : `'${line}'`).length - 1, 1, `"${line}" is printed in its element under the chart`);
    for (const f of files.slice(1)) assert.ok(!read(`../src/components/${f}`).includes(line), `${f} does not print "${line}"`);
  }
  assert.match(drawer, /<div class="pd-hint">\{TOUCH \? 'Touch the chart to read values · the range buttons zoom' : 'Drag to zoom · double-click resets · Esc closes'\}<\/div>/, 'the last line of the notes, in the words of the thirteenth release');
  assert.match(drawer, /<div class="pd-hint pd-kinds">\s*<span>Events:<\/span>[\s\S]{0,400}?<span>· click a marker to open the event<\/span>\s*<\/div>/, 'the line of the kinds of events, in the notes');
  // the sentences the explorer used to print, and the rule that finds them
  for (const old of ['Use "Add series" to chart another commodity.', 'Not a date. Try 2008, Q3 2008, Mar 2008 or 14 Mar 2008', 'Hover the chart, or type a year, a quarter, a month or a day to read the exact value.', 'Pick a price series to begin.', 'Click to remove from the chart', 'Show statistics for this series']) {
    assert.ok(breaks(old, { digits: true }).length > 0, `the rule sees: ${old}`);
  }
  for (const f of files) for (const old of ['Use "Add series"', 'Try 2008', 'Hover the chart, or type', 'series max: remove one', 'series max. Remove one', 'Click to remove', 'estimates: hover them', 'the row under the chart names']) assert.ok(!read(`../src/components/${f}`).includes(old), `${f} no longer prints "${old}"`);
});

/**
 * The monthly blocks print texts that are not the price explorer's, in two files: the component and the module that writes its words. They follow the same rule, and the names
 * of their controls are allowed for their exact text. 'read by hand on X' and 'read by hand' are what a source line says of how the figures of a reporter were read (a participle
 * that states a fact; the source line of a reading by hand says when a person read it): they start a part with a word of the lists and tell the visitor nothing to do.
 */
const MONTHLY_NAMES = new Set(['Show fewer', 'Show all (X)']);
const MONTHLY_FACTS = new Set(['read by hand on X', 'read by hand']);
const MONTHLY_FILES = ['components/MonthlyTrade.tsx', 'lib/monthlyTrade.ts'];

test('no sentence that the monthly blocks print, in a label, a title, a message or a line of text, tells the visitor what to do', () => {
  let seen = 0;
  for (const f of MONTHLY_FILES) {
    const src = read(`../src/${f}`);
    seen += printedLiterals(src, f).length;
    assert.deepEqual(instructionsIn(src, f, new Set([...CONTROL_NAMES, ...MONTHLY_NAMES, ...MONTHLY_FACTS])), [], `${f} prints a text that tells the visitor what to do`);
  }
  assert.ok(seen > 60, `${seen} literals read`);
  // the names the allowance holds are printed as the names of controls, and the facts as the module writes them
  const component = read('../src/components/MonthlyTrade.tsx');
  for (const n of ['Show fewer', 'Show all (${rows.length})']) assert.ok(component.includes(n), `${n} is a name in MonthlyTrade.tsx`);
  assert.ok(read('../src/lib/monthlyTrade.ts').includes('`read by hand on ${d}` : \'read by hand\''), 'the facts are the words of readByHand');
  // the scan sees a sentence added to the block, as it sees one added to the explorer
  const blocks = (extra) => instructionsIn(`${component}\nconst more = <div class="mt-note">${extra}</div>;`, 'MonthlyTrade.tsx', new Set([...CONTROL_NAMES, ...MONTHLY_NAMES, ...MONTHLY_FACTS]));
  assert.deepEqual([...new Set(blocks('Click a country to open its page.').map((f) => f.text))], ['Click a country to open its page.']);
  assert.deepEqual(blocks('A country name opens its page.'), []);
  // the allowance is the exact text
  assert.ok(instructionsIn(component.replace('Show fewer', 'Show fewer rows'), 'MonthlyTrade.tsx', new Set([...CONTROL_NAMES, ...MONTHLY_NAMES, ...MONTHLY_FACTS])).some((f) => f.text === 'Show fewer rows'));
});

test('the scan of the explorer\'s texts sees a template string, the second sentence of a text, what follows a sign or a dash, a lower-case text and a verb of every list', () => {
  const flagged = (src, allowed) => [...new Set(instructionsIn(src, 'sample.tsx', allowed).map((f) => f.text))];
  const once = (src, text) => assert.deepEqual(flagged(src), [text], src);
  const none = (src) => assert.deepEqual(flagged(src), [], src);
  // the title of the price board's rows as it was: a template string after another one on the same line, which a scan by regular expression lost
  const row = 'const a = <th class={`pb-num ${c.cls}`}><button title={`Open ${m.name} on the chart · ${sourceLabel(m.s)}`}>{m.name}</button></th>;';
  assert.deepEqual(flagged(row), ['Open X on the chart · X']);
  assert.deepEqual(flagged(row.replace('`Open ', '`Opens ')), []);
  // a string literal and a text between tags
  once("const m = { title: 'Pick a series' };", 'Pick a series');
  // a template string with nothing to fill in
  once('const m = `Pick a series`;', 'Pick a series');
  once('const a = <p>Pick a series</p>;', 'Pick a series');
  // an instruction that is not the first sentence of its text, with a verb that only the list of control names holds
  once("const m = 'The chart holds no series. Add one from the list.';", 'The chart holds no series. Add one from the list.');
  none("const m = 'The chart holds no series: one is added from the list.';");
  // the reason names the verb
  assert.match(instructionsIn("const m = 'The chart holds no series. Add one from the list.';", 'sample.tsx')[0].reason, /verb Add/);
  // an instruction after a middle dot, in lower case: one with a verb of the list of control names, one with a verb that only the shared list holds
  once('const a = <div>Shown now · click to remove</div>;', 'Shown now · click to remove');
  once('const a = <div>Shown now · remove it</div>;', 'Shown now · remove it');
  once('const a = <div>Shown now · scroll to read</div>;', 'Shown now · scroll to read');
  // an instruction after a colon or a semicolon inside a sentence, and the statement that took its place
  once('const a = <div>Amber bands mark months the source estimates: hover them.</div>;', 'Amber bands mark months the source estimates: hover them.');
  once('const a = <div>Grey bands mark the years; hover one to read it.</div>;', 'Grey bands mark the years; hover one to read it.');
  none('const a = <div>Amber bands mark months the source estimates; a label at the top of the chart names the one at the point being read.</div>;');
  // an instruction after a dash with a space on each side: a hyphen, an en dash, an em dash
  once("const m = 'Zoomed - drag to move';", 'Zoomed - drag to move');
  once("const m = 'Zoomed – drag to move';", 'Zoomed – drag to move');
  once("const m = 'Zoomed — drag to move';", 'Zoomed — drag to move');
  none("const m = 'Zoomed in, 12-month average';");
  // a second person is a break of the shared rules, whatever its place in the text
  once("const m = 'The chart lets you zoom';", 'The chart lets you zoom');
  // an instruction after a comma
  once("const m = 'The chart is empty, add a series';", 'The chart is empty, add a series');
  // a capital first word followed by a comma, a colon, a full stop or the end
  once("const m = 'Click, then drag';", 'Click, then drag');
  once("const m = 'Click: then drag';", 'Click: then drag');
  once("const m = 'Click.';", 'Click.');
  once("const m = 'Click';", 'Click');
  once("const m = 'Ascending: switch to descending';", 'Ascending: switch to descending');
  none("const m = 'Direction: ascending';");
  // a lower-case text of at least two words that starts with a verb is read; a class list, an id, a lone word and a text that starts with another word are not
  once('const a = <span>click a marker to open it</span>;', 'click a marker to open it');
  none("const a = <span class=\"pd-hint pd-kinds\">a marker opens its event</span>; const b = 'open'; const c = 'pb-open x'; const d = 'opening a marker';");
  // the end of a sentence that a value or a tag cuts off from its start is a text of its own, in lower case, whose first word is no verb: it is read when a later
  // statement of it starts with a verb of the lists or when the shared rules find something in it (the first is a message of the thirteenth release)
  once('const a = <div>{n} series max. Remove one of the series shown to add another.</div>;', 'series max. Remove one of the series shown to add another.');
  once('const a = <div>{n} series: remove one.</div>;', 'series: remove one.');
  once("const m = n + ' series max. Remove one';", 'series max. Remove one');
  // a text with an inline tag in it is read twice: as the whole text of its element, and piece by piece
  assert.deepEqual(flagged('const a = <p>The limit is <b>three</b> series. Remove one first.</p>;'), ['The limit is three series. Remove one first.', 'series. Remove one first.']);
  // a verb in a tag of its own is no piece that starts a statement: the text of the element is what shows it
  once('const a = <div>{n} series at most; <b>remove</b> one of the series shown.</div>;', 'X series at most; remove one of the series shown.');
  once('const a = <div>{n} series at most, <b>remove</b> one</div>;', 'X series at most, remove one');
  once('const a = <p>The chart is full: <a href="#list"><b>pick</b></a> another from the list</p>;', 'The chart is full: pick another from the list');
  none('const a = <p>The limit is <b>three</b> series; another is added once one is <i>removed</i>.</p>;');
  // a block, a component, a tag that closes itself or a tag outside the inline list is a break inside the text of its element: a verb alone
  // in one of them, or between two of them, starts a part; the pieces of the element are still read one by one
  assert.deepEqual(flagged('const a = <div>Full.<p>remove one first</p></div>;'), ['Full. · remove one first ·', 'remove one first']);
  once('const a = <div>Three series<Chip />remove</div>;', 'Three series · remove');
  once('const a = <div>{n} series at most; <div>remove</div> one first.</div>;', 'X series at most; · remove · one first.');
  once('const a = <div>{n} series at most; <Chip />remove<Chip /> one first.</div>;', 'X series at most; · remove · one first.');
  assert.deepEqual(flagged('const a = <div>{n} series at most, <b>remove<br /></b> one first.</div>;'), ['X series at most, remove · one first.', 'remove ·']);
  once('const a = <div>{n} series at most; <small>remove</small> one first.</div>;', 'X series at most; · remove · one first.');
  once('const a = <div>{n} series at most; <em>remove</em><u>one</u> first.</div>;', 'X series at most; remove · one · first.');
  none('const a = <div>Three series<Chip />shown</div>;');
  none('const a = <div>{n} series at most; <small>another</small> is added once one is <div>removed</div>.</div>;');
  // a verb that is a value of its own is read as X: not seen (the comment of the scan says so)
  none("const a = <div>{n} series at most; {'remove'} one first.</div>;");
  once('const a = <div>{n} of your series</div>;', 'of your series');
  none('const a = <div>{n} series at most; another is added once one is removed.</div>;');
  // an instruction after a closing bracket, an ellipsis, a slash or a joining word, in lower case or after a capital
  once("const m = 'Shown (three at most) remove one';", 'Shown (three at most) remove one');
  once("const m = 'The chart holds three series (the limit) Remove one to add another';", 'The chart holds three series (the limit) Remove one to add another');
  once("const m = 'Full… remove one first';", 'Full… remove one first');
  once("const m = 'Three series / remove one first';", 'Three series / remove one first');
  once("const m = 'Three series shown then remove one first';", 'Three series shown then remove one first');
  once("const m = 'Three series at most, and remove one first.';", 'Three series at most, and remove one first.');
  once("const m = 'Full. Then remove one first.';", 'Full. Then remove one first.');
  once("const m = 'Full, so “remove one first”';", 'Full, so “remove one first”');
  none("const m = 'A year, a quarter, a month or a day';");
  none("const m = 'Monthly and annual series (the IMF) shown in dollars / tonne';");
  // what the split does not see passes: an instruction after a plain word, after an opening bracket, worded as a possibility
  none("const m = 'Three series shown remove one first';");
  none("const m = 'Full (remove one first)';");
  none("const m = 'Three series; one can remove a series first.';");
  // the second person in its other forms
  once("const m = 'Three series, yours to choose';", 'Three series, yours to choose');
  // a statement that starts in lower case after a full stop is read as one
  once("const m = 'Shown now. click to remove';", 'Shown now. click to remove');
  none("const m = 'Shown now. a click removes the series';");
  // a text that starts with a sign and not with a capital letter is read too: the one such line of the explorer passes by its allowance, not unseen
  once('const a = <span>· click a marker to open the event</span>;', '· click a marker to open the event');
  none('const a = <span class="pd-hint pd-kinds">· a marker opens its event</span>;');
  // an apostrophe in a text between tags does not hide the string that follows it
  once("const a = <p>The World Bank's sheet<b title={'Pick a series'}>x</b></p>;", 'Pick a series');
  // a verb that neither the control names nor the shared list hold is read through the third list, and a verb that no list holds passes
  once("const m = 'Wait for the chart to load';", 'Wait for the chart to load');
  once("const m = 'Reload the page';", 'Reload the page');
  once("const m = cond ? 'The file is missing' : 'review the address';", 'review the address');
  once("const m = 'switch to descending';", 'switch to descending');
  none("const m = 'Await the chart';");
  // what only names something for the code is not a text: a key of the keyboard compared with ===, !==, == or !=, a case label, the key of a property that holds no space, an import
  none("import x from 'Open this/file';\nexport { y } from 'Open this/file';\nconst o = { Open: 1, 'Pick': 2 };\nif (e.key === 'Enter') go();\nif (e.key !== 'Enter' || 'Escape' == e.key || e.key != 'Press') go();\nswitch (e.key) { case 'Enter': break; }");
  none("const o = { 'Open': 1, 'Pick': 2 };");
  // what is printed by an expression, or by a key that reads as words, is a text
  once("const m = 'Choose a ' + e.key;", 'Choose a');
  once("const o = { 'Pick a series': 1 };", 'Pick a series');
  // the allowance: a text passes unread only when it is named
  const line = 'const a = <span>· click a marker to open the event</span>;';
  assert.deepEqual(flagged(line, new Set(['· click a marker to open the event'])), []);
  assert.deepEqual(flagged(line, new Set()), ['· click a marker to open the event']);
  // the allowance is the exact text: a longer text that holds an allowed one, or the same words in another case, is read
  assert.deepEqual(flagged('const a = <span>· click a marker to open the event now</span>;', new Set(['· click a marker to open the event'])), ['· click a marker to open the event now']);
  assert.deepEqual(flagged("const m = 'Clear the field';", new Set(['Clear'])), ['Clear the field']);
  assert.deepEqual(flagged("const m = 'Add Series';", new Set(['Add series'])), ['Add Series']);
  assert.deepEqual(flagged(line), ['· click a marker to open the event']);
});

test('the names and units of the price series and the sentences of the table of units, which the explorer prints from the data files, tell the visitor nothing to do', () => {
  // The four files of the explorer print texts that are not in them: the name and the unit of each series and the name of the place where its price
  // is quoted (data/prices/index.json), and the unit and the sentence of each alternative of the table of units (data/price-tools/units.json). The
  // pipeline's own code writes them (a name and a unit are typed in the builder or made from a typed one, a place is a port or a storage site of
  // the atlas, a sentence is written by units.py), so a scheduled update cannot change their words, and the rule of the explorer's texts reads
  // them here.
  // Not read, here or anywhere: the note of a series, the description of what its price is and the texts of its changes of basis. They are the
  // sources' own words (the World Bank's description of a price and the "Updated on ..." line of its workbook, the notes that the EIA prints, in
  // quotation marks) with the builders' words around them, and an update brings new ones: a test that judged the wording of a source would turn
  // an update red for a word of the source ("export price delivered at the US Gulf port" starts a part with "export", and the EIA's own note
  // starts "Note that").
  assert.ok(reasonsIn('Wheat, click to open').length > 0 && reasonsIn('1 bu = 60 lb; see the handbook').length > 0 && reasonsIn('Port of your choice').length > 0, 'the rule reads a text given as data');
  const index = JSON.parse(read('../../data/prices/index.json'));
  assert.ok(index.length > 150, `${index.length} series`);
  let seen = 0;
  for (const m of index) {
    for (const [what, t] of [['name', m.name], ['unit', m.unit], ...(m.at ?? []).map((a) => ['place', a.n])]) {
      assert.equal(typeof t, 'string', `${m.id}: ${what}`);
      assert.deepEqual(reasonsIn(t), [], `${m.id}: the ${what} "${t}"`);
      seen += 1;
    }
  }
  const units = JSON.parse(read('../../data/price-tools/units.json'));
  for (const g of units.groups) {
    for (const a of g.alts) {
      for (const [what, t] of [['unit', a.u], ['sentence', a.text]]) {
        assert.deepEqual(reasonsIn(t), [], `${g.id}/${a.id}: the ${what} "${t}"`);
        seen += 1;
      }
    }
  }
  assert.ok(seen > 350, `${seen} texts read`);
  // the fields that are left unread are the ones named above, and no other field of a series is a sentence: a new one fails here until it is
  // either read or named
  const READ = ['name', 'unit', 'at'];
  const NOT_READ = ['note', 'basis', 'breaks'];
  const NO_SENTENCE = ['id', 'k', 'freq', 's', 'start', 'end', 'dp', 'stats', 'real', 'hidden', 'realOf', 'est', 'fam', 'annual', 'kind', 'closed', 'monthly', 'read'];
  const fields = new Set(index.flatMap((m) => Object.keys(m)));
  assert.deepEqual([...fields].filter((k) => ![...READ, ...NOT_READ, ...NO_SENTENCE].includes(k)), [], 'every field of a series is read, named as not read, or holds no sentence');
  for (const m of index) for (const k of NO_SENTENCE) assert.ok(typeof m[k] !== 'string' || !/\s/.test(m[k]), `${m.id}.${k} is one word, not a text: ${m[k]}`);
});

test('the 12-month average is described as the line is drawn: twelve calendar months for a monthly series, 365 days for a daily one', () => {
  assert.equal(AVG_MONTHS, 12);
  assert.equal(AVG_DAYS, 365);
  assert.ok(entries.find((e) => e.id === 'prices:switches').text.includes(`draws, as a dashed line for each series, the mean of its values over ${AVERAGE_WORDS}`));
  // the first average of a monthly series is the twelfth month; a daily one is the mean of the quotes of the 365 days ending at the date, once there are enough: the line is of the window the words say
  const month = (i) => Date.UTC(2020, i, 1) / 1000;
  const m = movingAverage12(Array.from({ length: 13 }, (_, i) => month(i)), Array.from({ length: 13 }, (_, i) => i + 1), 'M');
  assert.deepEqual(m.slice(0, 11), Array(11).fill(null));
  assert.equal(m[11], 6.5, 'the twelve months ending at December');
  assert.equal(m[12], 7.5, 'and at the next month, a window that moves');
  const day = (i) => Date.UTC(2020, 0, 1) / 1000 + i * 86400;
  const x = Array.from({ length: 400 }, (_, i) => day(i));
  const d = movingAverage12(x, x.map((_, i) => i), 'D');
  assert.equal(d[AVG_MIN_QUOTES - 2], null, 'too few quotes in the year behind it');
  assert.equal(d[AVG_MIN_QUOTES - 1], Array.from({ length: AVG_MIN_QUOTES }, (_, k) => k).reduce((a, b) => a + b, 0) / AVG_MIN_QUOTES, 'the days of the year so far');
  assert.equal(d[399], Array.from({ length: 365 }, (_, k) => 399 - k).reduce((a, b) => a + b, 0) / 365, 'the 365 days ending there');
});

test('no sentence of the Guide tells the visitor what to do, and none holds a number, a second person or a phrase about terms', () => {
  for (const e of entries) {
    assert.deepEqual(breaks(e.term), [], `${e.id}: term`);
    assert.deepEqual(breaks(plain(e.text)), [], `${e.id}: ${e.text}`);
    assert.ok(!/\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b/i.test(plain(e.text)), `${e.id}: a count typed as a word goes stale with the list it counts`);
  }
  const printed = words(fn(aboutGuide, 'LegendSection'));
  assert.ok(printed.length > 200, 'the sentences of the legend section were read');
  assert.deepEqual(breaks(printed), [], 'the sentences AboutGuide.tsx types');
  // the helper sees what it is for
  assert.ok(breaks('Click a type to hide it.').length > 0);
  assert.ok(breaks('There are 6 dropdowns.').length > 0);
  assert.deepEqual(breaks('A unit such as K2O or Cr2O3 is a symbol.'), []);
});

/**
 * The verbs that begin the name of a control ("Close details", "Add series", "Play animation", "Pause animation", "Reset view", "Copy link", "Report an
 * error", "Skip to controls", the titles "Show the map legend" and "Hide the map legend", "Open this lane"). A sentence that begins with such a name
 * reads as an instruction to the visitor, whatever the name stands for: the Guide names the control after its kind ("The Close details button").
 */
const VERB_NAMES = ['Close', 'Add', 'Play', 'Pause', 'Show', 'Hide', 'Reset', 'Copy', 'Report', 'Open', 'Skip'];

/** The sentences of a text that begin with the bare name of a control whose first word is a verb of the list, and not with "The ". */
export function bareVerbNames(text) {
  return sentencesOf(text).filter((s) => !s.startsWith('The ') && VERB_NAMES.includes(/^[A-Za-z]+/.exec(s)?.[0]));
}

test('no sentence of the Guide begins with the bare name of a control that starts with a verb', () => {
  const parts = entries.flatMap((e) => [[e.id, e.text], ...(e.steps ?? []).map((s, i) => [`${e.id} step ${i + 1}`, s])]);
  for (const [id, s] of parts) assert.deepEqual(bareVerbNames(s), [], `${id}: begin the sentence with the control's kind ("The Close details button"), not its name`);
  // the list holds only verbs that begin the name of a control of the sources
  const dir = path.join(here, '..', 'src');
  const all = fs
    .readdirSync(dir, { recursive: true })
    .map(String)
    .filter((f) => /\.tsx?$/.test(f) && f !== path.join('lib', 'guide.ts') && fs.statSync(path.join(dir, f)).isFile())
    .map((f) => stripComments(fs.readFileSync(path.join(dir, f), 'utf8')))
    .join('\n');
  for (const v of VERB_NAMES) assert.match(all, new RegExp(`(?:['"\`>]|\\n)\\s*${v} [A-Za-z]`), `a control of the sources has a name that begins with ${v}`);
  // the check sees what it is for
  assert.equal(bareVerbNames('Close details, or a click on empty sea, closes the page.').length, 1);
  assert.equal(bareVerbNames('Add series opens a picker.').length, 1);
  assert.equal(bareVerbNames('The Add series button opens a picker. Play animation steps through the years.').length, 1, 'the second sentence of a text');
  assert.equal(bareVerbNames('The Close details button closes the page.').length, 0);
  assert.equal(bareVerbNames('A click closes the page, and Pause animation stops it.').length, 0, 'a name inside a sentence is read as a name');
});

test('the words of the legend follow the same rules', () => {
  for (const [key, v] of Object.entries(LEGEND)) assert.deepEqual(breaks(v), [], `LEGEND.${key}`);
  for (const [a, b] of [[false, false], [true, false], [true, true]]) assert.deepEqual(breaks(mixedTitle(a, b)), [], `mixedTitle(${a}, ${b})`);
  assert.deepEqual(breaks(laneScaleTitle('MAX', 'unit')), []);
  assert.deepEqual(breaks(rampCaption('measure', 'unit', 'source', 'year')), []);
  assert.deepEqual(breaks(gapText(3, 'a year'), { digits: true }), []);
  assert.deepEqual(breaks(gapText(1, 'a year'), { digits: true }), []);
});

// ------------------------------------------------------------------ the shape

test('guide.ts and legendText.ts import nothing; AboutGuide imports the modules and the constants it prints', () => {
  for (const src of [guideSource, stripComments(read('../src/lib/legendText.ts'))]) {
    assert.ok(!/^\s*import\b|\bfrom\s+['"]|\brequire\(|\bimport\(/m.test(src), 'a pure module');
  }
  const imp = (name, from) => assert.match(aboutGuide, new RegExp(`import[^;]*\\b${name}\\b[^;]*from '${esc(from)}'`), `${name} comes from ${from}`);
  imp('GUIDE', '../lib/guide');
  imp('UNIT_BASE', '../lib/guide');
  imp('UNIT_SYMBOL', '../lib/guide');
  imp('LEGEND', '../lib/legendText');
  imp('LAYERS', './LayerSwitches');
  imp('METRICS', './SidePanel');
  imp('INFRA_META', './ui');
  imp('INFRA_ORDER', './ui');
  imp('FAMILY_LABEL', '../lib/format');
  imp('SEGMENT_LABEL', '../lib/freight');
  imp('statusRingSvg', '../lib/palette');
  assert.match(layerSource, /export const LAYERS\b/);
  assert.match(sidePanel, /export const METRICS\b/);
});

test('the Guide is a tab of the About window, second, reached from the About button, the About tab and the arrow keys', () => {
  assert.match(aboutHost, /export type AboutTab = 'about' \| 'guide' \| /, "'guide' follows 'about' in the type");
  const tabs = /const TABS: [^=]*= \[([\s\S]*?)\];/.exec(aboutDialog)[1];
  const ids = [...tabs.matchAll(/id: '(\w+)'/g)].map((m) => m[1]);
  assert.deepEqual(ids.slice(0, 3), ['about', 'guide', 'sources'], 'the Guide is the second tab');
  assert.match(tabs, /\{ id: 'guide', label: 'Guide' \}/);
  assert.match(aboutDialog, /tab === 'guide' \? \(\s*<AboutGuide \/>/, 'the tab switch shows it');
  assert.match(aboutDialog, /import \{ AboutGuide \} from '\.\/AboutGuide';/);
  assert.match(aboutDialog, /e\.key === 'ArrowRight' \? \(i \+ 1\) % TABS\.length/, 'the arrow keys walk the whole list');
  // the About button says where it leads; its name is unchanged
  assert.match(topBar, /aria-label="About" title="About, guide, sources and data freshness"/);
  // the About tab links to the Guide, in the paragraph that says where the freight is
  const tab = fn(aboutDialog, 'AboutTabView');
  const paragraph = tab.slice(tab.indexOf('Freight is in'), tab.indexOf('<h3>Who it is for</h3>'));
  assert.match(paragraph, /Every control and every symbol of the legend is described in the\{' '\}\s*<button class="about-link" onClick=\{\(\) => goToTab\('guide'\)\}>\s*Guide\s*<\/button>\s*\./);
});

test('a unit the commodity guide names is the place where a new commodity learns of the tables', () => {
  const doc = fs.readFileSync(path.join(here, '..', '..', 'docs', 'ADDING_A_COMMODITY.md'), 'utf8');
  assert.match(doc, /guide\.test\.mjs/, 'the checklist names the test');
  assert.match(doc, /web\/src\/lib\/guide\.ts/, 'and the file the unit goes in');
  assert.ok(guideRaw.includes('UNIT_BASE'));
});

// ------------------------------------------------------------------ the map, the pages, Prices and History, the phone and the tablet

const textOf = (id) => entries.find((e) => e.id === id)?.text ?? assert.fail(`the entry ${id} exists`);
const detailActions = stripComments(read('../src/components/DetailActions.tsx'));
const detailPanel = stripComments(read('../src/components/DetailPanel.tsx'));
const timeline = stripComments(read('../src/components/Timeline.tsx'));
const timeChart = stripComments(read('../src/components/charts/TimeChart.tsx'));
const priceDrawer = stripComments(read('../src/components/PriceDrawer.tsx'));
const resetControl = stripComments(read('../src/map/resetControl.ts'));
const storeSource = stripComments(read('../src/lib/store.ts'));

/** The `aria-label` of a source that is a plain string (a label built at run time has braces and is left out). */
const staticLabels = (src) => [...src.matchAll(/\baria-label="([^"{]+)"/g)].map((m) => m[1]);
const names = (text, labels, what) => {
  assert.ok(labels.length > 0, `${what}: the labels were read from the source`);
  for (const l of labels) assert.ok(text.includes(l), `${what} names "${l}"`);
};

/** What each of the four sections holds: the ids of its entries, each the thing the entry covers. */
const SECTIONS = {
  map: ['map:pan', 'map:zoom', 'map:reset', 'map:scale', 'map:rotation', 'map:country', 'map:click', 'map:hover'],
  pages: ['page:actions', 'page:link', 'page:source', 'page:folds', 'page:monthly-lane', 'page:monthly-table', 'page:monthly-country'],
  'prices-history': ['prices:drawer', 'prices:stats', 'prices:switches', 'prices:units', 'prices:currency', 'prices:board', 'prices:csv', 'prices:basis', 'prices:late', 'history:controls', 'history:year'],
  devices: ['phone:sheets', 'phone:charts', 'tablet:columns'],
};

test('the Guide has sections for the map, the pages, Prices and History, and the phone and tablet, with the entries listed', () => {
  const ids = GUIDE.map((s) => s.id);
  let at = ids.indexOf('units');
  for (const id of Object.keys(SECTIONS)) {
    assert.ok(ids.indexOf(id) > at, `the section ${id} follows the one before it`);
    at = ids.indexOf(id);
  }
  for (const [id, list] of Object.entries(SECTIONS)) {
    const section = GUIDE.find((s) => s.id === id);
    assert.deepEqual(section.entries.map((e) => e.id), list, `the entries of ${id}`);
    for (const e of section.entries) assert.equal(e.covers, e.id, `${e.id} covers what its id says`);
  }
});

test('the labels of the controls an entry names are the labels the controls carry', () => {
  // the header of a page: the two copy buttons, the report link and the close button
  const actions = [...staticLabels(detailActions).filter((l) => l !== 'Page actions'), ...[...detailActions.matchAll(/<ReportLink\b[^>]*?\blabel="([^"]+)"/g)].map((m) => m[1])];
  assert.ok(actions.length >= 3, 'the copy buttons and the report link were found');
  const close = /class="close-btn"[\s\S]{0,160}?aria-label="([^"]+)"/.exec(detailPanel)?.[1];
  assert.ok(close, 'the close button of a page was found');
  names(textOf('page:actions'), [...actions, close], 'the entry on the header of a page');
  names(textOf('map:country'), [close], 'the entry on a country');
  // the timeline: the labels of its controls but the bar's own and its close button
  const own = ['History timeline', 'Close history timeline'];
  const tl = staticLabels(timeline);
  for (const l of own) assert.ok(tl.includes(l), `${l} is still a label of the timeline`);
  const play = /aria-label=\{playing \? '([^']+)' : '([^']+)'\}/.exec(timeline);
  assert.ok(play, 'the play button has its two labels');
  names(textOf('history:controls'), [...tl.filter((l) => !own.includes(l) && l !== 'Year'), play[1], play[2]], 'the entry on the timeline');
  assert.ok(tl.includes('Year'));
  names(textOf('history:year'), ['Year'], 'the entry on the year');
  // the map's own button
  const reset = /setAttribute\('aria-label', '([^']+)'\)/.exec(resetControl)?.[1];
  assert.ok(reset && new RegExp(`b\\.title = '${esc(reset)}'`).test(resetControl), 'the reset button has one name for its label and its title');
  names(textOf('map:reset'), [reset], 'the entry on the reset button');
  names(textOf('map:scale'), [reset], 'the entry on the scale bar');
  // the price explorer: the button that adds a series and the field of a date
  assert.ok(/'Add series'/.test(priceDrawer) && /<span>Date<\/span>/.test(priceDrawer), 'the price explorer still has its add button and its date field');
  names(textOf('prices:drawer'), ['Add series', 'Date'], 'the entry on the price explorer');
});

test('the three heights of a sheet are the words of the handle, on the Controls sheet and on the page', () => {
  const words = (src, name) => {
    const m = new RegExp(`aria-label=\\{\`${name}, now \\$\\{snap === 'peek' \\? '([^']+)' : snap === 'half' \\? '([^']+)' : '([^']+)'\\}\`\\}`).exec(src);
    assert.ok(m, `the handle "${name}" gives its height in words`);
    return m.slice(1);
  };
  const controls = words(sidePanel, 'Resize panel');
  assert.deepEqual(words(detailPanel, 'Resize details'), controls, 'the page and the Controls say the same three words');
  names(textOf('phone:sheets'), controls, 'the entry on the sheets');
});

test('the address holds what the entry says it holds, and not the layer switches or the About window', () => {
  const hash = fn(storeSource, 'currentHash');
  for (const key of ['f', 'c', 'm', 'v', 'y', 'sel', 'rf']) assert.match(hash, new RegExp(`p\\.set\\('${key}'`), `the address carries ${key}`);
  assert.ok(!/layer|about/i.test(hash), 'the address names no layer switch and no window');
  // the price explorer's part is written by priceHash.ts: every parameter it sets is named by the entry, in the words of the thing it holds
  assert.match(hash, /writePriceParams\(p, priceSeries\.value, priceView\.value\)/, 'the store writes the explorer\'s part with the module that holds it');
  const written = [...fn(stripComments(read('../src/lib/priceHash.ts')), 'writePriceParams').matchAll(/p\.set\('([a-z]+)'/g)].map((m) => m[1]);
  const WORDS = {
    p: 'the series charted',
    pr: 'the period in view',
    pd: 'the date looked up',
    pf: ['Index to 100', 'Real prices', 'Log scale', '12-month average'],
    pu: 'the unit chosen for a series',
    pc: 'the currency',
  };
  assert.deepEqual([...written].sort(), Object.keys(WORDS).sort(), 'a parameter that the explorer writes has its words here, then in the entry on the address');
  const link = textOf('page:link');
  for (const k of written) for (const w of [WORDS[k]].flat()) assert.ok(link.includes(w), `the entry on the address names ${k}: ${w}`);
  assert.ok(!/Events/.test(link), 'the Events switch is not in the address');
  const flags = fn(stripComments(read('../src/lib/priceHash.ts')), 'writePriceParams');
  assert.match(flags, /v\?\.index \? 'i'[\s\S]*v\?\.real \? 'r'[\s\S]*v\?\.log \? 'l'[\s\S]*v\?\.avg \? 'a'/, 'the four flags are the four switches the entry names, in that order');
  // the width of a lane keeps one scale for every year, and the hover text of the width key says so
  assert.match(laneScaleTitle('MAX', 'unit'), /same for every year/);
  assert.match(legendSource, /title=\{laneScaleTitle\(/, 'the width key carries that text');
});

test('the touch sentences rest on the handlers they describe', () => {
  assert.match(timeChart, /addEventListener\('touchstart'/, 'a touch on a chart moves its cursor');
  assert.match(timeChart, /addEventListener\('touchmove'/);
  assert.match(read('../src/lib/tablet.ts'), /export function startTabletFold/, 'a page folds the Controls on a tablet');
});

test('no entry of these sections repeats a hint of the interface', () => {
  const hints = [...timeChart.matchAll(/'((?:Touch the chart|Drag to zoom)[^']*)'/g), ...priceDrawer.matchAll(/>\s*((?:Drag to zoom|Touch the chart)[^<{]*)</g)].map((m) => m[1].trim().toLowerCase());
  assert.ok(hints.length > 0, 'the hints were found');
  for (const e of Object.values(SECTIONS).flat().map((id) => entries.find((x) => x.id === id))) {
    for (const h of hints) assert.ok(!e.text.toLowerCase().includes(h), `${e.id} does not repeat "${h}"`);
  }
});

test('the entry on rotation says one thing of the Reset view button at every size, and the camera of every layout turns the bearing to north', () => {
  const t = textOf('map:rotation');
  assert.ok(t.includes('The Reset view button removes a rotation but leaves a tilt.'));
  assert.ok(!/tablet|desktop|phone/.test(t.slice(t.indexOf('Reset view'))), 'no layout is named after the button: it is true at every size');
  // the plain fit of the other layouts resets the bearing by itself; the tablet's own flight must say so
  const c = stripComments(read('../src/map/controller.ts'));
  const tablet = c.slice(c.indexOf('function fitTabletWorld('), c.indexOf('function fitWorld('));
  assert.match(tablet, /\bbearing: 0\b/);
});

test('the entry on the status line says what the line says, after which acts, that it is not drawn and that it is silent at load, each held to the source', () => {
  const status = stripComments(read('../src/components/Status.tsx'));
  const announce = stripComments(read('../src/lib/announce.ts'));
  const e = entries.find((x) => x.id === 'key:status');
  assert.ok(e && e.section === 'keyboard', 'the keyboard section has the entry');
  // the keys it lists are the keys the status line listens to
  const acts = [...(/const ACT_KEYS = new Set\(\[([^\]]*)\]\)/.exec(announce)?.[1] ?? '').matchAll(/'([^']*)'/g)].map((m) => (m[1] === ' ' ? 'Space' : m[1]));
  assert.ok(acts.length >= 5, 'the set of keys was read');
  assert.deepEqual([...e.keys].sort(), [...acts].sort(), 'the entry lists the keys of ACT_KEYS and no other');
  // what it says: every kind of sentence of announce.ts has its words in the entry, and a new kind fails here
  const kinds = /export type Kind = ([^;]+);/.exec(announce)?.[1].match(/'[a-z-]+'/g)?.map((k) => k.slice(1, -1));
  const words = {
    vessels: 'vessel classes',
    freight: 'Freight view',
    isolated: 'isolated',
    released: 'released',
    colour: 'colouring',
    'colour-off': 'colouring',
    commodity: 'commodity',
    family: 'family',
    opened: 'a page that a click opened',
  };
  assert.deepEqual([...kinds].sort(), Object.keys(words).sort(), 'a new kind of sentence needs its words in the entry, then in this table');
  for (const k of kinds) assert.ok(e.text.includes(words[k]), `the entry names what the "${k}" sentence says: ${words[k]}`);
  // after which acts: the listeners of Status.tsx are the click, the press and the keys, the store notes the history, and the entry names each
  for (const [type, said] of [['click', 'after a click'], ['pointerdown', 'a press on the screen'], ['keydown', 'after Enter, Space, an arrow key or Escape']]) {
    assert.ok(status.includes(`window.addEventListener('${type}'`), `Status.tsx listens to ${type}`);
    assert.ok(e.text.includes(said), `the entry names the act: ${said}`);
  }
  // a move in the history is noted by the store before it applies the address, and the entry says the line speaks after it
  const store = read('../src/lib/store.ts');
  assert.match(store, /noteAct\(performance\.now\(\)\);\n\s+const st = parseHash\(location\.hash\);/);
  assert.ok(e.text.includes('after a move back or forward through the browser’s history'), 'the entry names the act: a move in the history');
  // not drawn: a polite status region that is visually hidden
  assert.match(status, /class="sr-only" role="status" aria-live="polite"/);
  assert.ok(e.text.includes('not drawn on the screen'));
  // silent at load: a change speaks only when an act came before it, and no act has come before the first facts
  assert.match(announce, /let lastActAt = -Infinity;/);
  assert.match(announce, /return followsAct\(lastAct, now\) \? plan\(a, b\) : null;/);
  assert.ok(e.text.includes('nothing when the page loads'));
  // and no sentence for the year, a hover or the closing of a page (a country's release of its isolation is the one close that speaks); a page opened with Enter or Space is left to its heading
  assert.ok(!kinds.includes('year') && !kinds.includes('hover') && !kinds.includes('closed'));
  assert.match(status, /p\.kind === 'opened' && pageByKey/);
  assert.ok(e.text.includes('nothing for the year, a hover, the closing of a page other than a country’s, a choice made in the price explorer, or a page opened with Enter or Space'));
  // a choice made in the price explorer (a series, a unit, a currency, a switch) changes none of the signals the line reads
  for (const src of [status, announce]) assert.doesNotMatch(src, /priceDrawer|priceSeries|priceView/, 'the status line reads no signal of the price explorer');
  assert.ok(!/nothing for[^.]*browser’s history/.test(e.text), 'a move through the history is not among the silences');
  assert.ok(e.text.includes('a page opened with Enter or Space'));
});

// ------------------------------------------------------------------ the price explorer

const priceUnitsSource = stripComments(read('../src/components/PriceUnits.tsx'));
const priceBoardSource = stripComments(read('../src/components/PriceBoard.tsx'));
const priceAnalysisSource = stripComments(read('../src/lib/priceAnalysis.ts'));
const csvActionSource = stripComments(read('../src/components/CsvAction.tsx'));
const priceHashSource = stripComments(read('../src/lib/priceHash.ts'));
const priceText = Object.fromEntries(entries.filter((e) => e.id.startsWith('prices:')).map((e) => [e.id, e.text]));
const allPriceText = Object.values(priceText).join(' ');

test('the price explorer has an entry for each of its parts, and each entry covers itself', () => {
  const ids = entries.filter((e) => e.id.startsWith('prices:')).map((e) => e.id);
  assert.deepEqual(ids, ['prices:drawer', 'prices:stats', 'prices:switches', 'prices:units', 'prices:currency', 'prices:board', 'prices:csv', 'prices:basis', 'prices:late']);
  for (const e of entries.filter((x) => x.id.startsWith('prices:'))) assert.equal(e.covers, e.id);
});

test('every switch of the price explorer is named by the entry on the switches, in the order of the drawer, and the labels with a number are the controls\' own', () => {
  const labels = [...priceDrawer.matchAll(/<span class="switch" aria-hidden="true" \/>\s*([^<{]+?)\s*</g)].map((m) => m[1]);
  assert.ok(labels.length >= 4, 'the switches were read');
  assert.match(priceDrawer, /<span class="switch" aria-hidden="true" \/>\s*\{AVG_LABEL\}/, 'the last switch is the average, labelled by AVG_LABEL');
  assert.match(priceAnalysisSource, /export const AVG_MONTHS = 12;/);
  assert.match(priceAnalysisSource, /export const AVG_LABEL = `\$\{AVG_MONTHS\}-month average`;/);
  const all = [...labels, '12-month average'];
  for (const l of all) assert.ok(priceText['prices:switches'].includes(l), `the entry names the switch "${l}"`);
  for (const l of PRICE_LABELS) assert.ok(all.includes(l), `${l} is a label of the drawer`);
});

test('every button, field and block of the price explorer that has a name is named by an entry', () => {
  const tools = priceDrawer.slice(priceDrawer.indexOf('<div class="pd-tools">'), priceDrawer.indexOf('<div class="pd-chart"'));
  const buttons = [...tools.matchAll(/>\s*(Price board|Go)\s*<\/button>/g)].map((m) => m[1]);
  assert.deepEqual(buttons, ['Price board', 'Go']);
  for (const w of ['Add series', 'Price board', 'CSV', 'Options', 'Date', 'Go', 'Full height', 'notes on the chart', 'Close price explorer', 'Seasonal pattern', 'Volatility', 'Quoted at', 'What the price measures']) assert.ok(allPriceText.includes(w), `an entry names "${w}"`);
  for (const w of ['last value', 'change', 'low', 'high']) assert.ok(priceText['prices:stats'].includes(w), `the entry on the statistics names the tile "${w}"`);
  assert.match(priceDrawer, /aria-label="Close price explorer"/);
  assert.match(priceDrawer, /aria-label="Full height"/);
  assert.match(priceDrawer, /name="Options"\s*\n\s*label="Options"/);
  assert.match(priceDrawer, /name="Notes on the chart"\s*\n\s*icon/, 'the icon carries the name of its window');
  assert.match(priceDrawer, /Quoted at\{' '\}/);
  assert.match(priceDrawer, /<span>\{`What the \$\{word\} measures`\}<\/span>/);
  assert.match(priceDrawer, /const word = data\.some\(\(d\) => d\.meta\.kind\) \? 'series' : 'price';/);
  assert.match(priceAnalysisSource, /export const VOL_LABEL = 'Volatility';/);
  assert.match(priceAnalysisSource, /export const SEASON_LABEL = 'Seasonal pattern';/);
  assert.match(priceDrawer, /<Tile label="Last"/);
  assert.match(priceDrawer, /label="Change"/);
  assert.match(priceDrawer, /label="Low"/);
  assert.match(priceDrawer, /label="High"/);
  assert.match(priceDrawer, /<span>Readout<\/span>|'Readout'/, 'the readout has its name');
  assert.match(priceDrawer, / · R'|' · R'/, 'the chip of a series on the right axis carries an R');
  assert.ok(priceText['prices:drawer'].includes('R'), 'and the entry says so');
});

test('the Options window: its sections and its "as published" are the words of the entries; a sentence takes the place of the sections as the entry says', () => {
  assert.match(priceUnitsSource, /<div class="pdu-h">Unit<\/div>/);
  assert.match(priceUnitsSource, /<div class="pdu-h">Currency<\/div>/);
  assert.match(priceUnitsSource, /\{r\.from\}, as published/);
  assert.match(priceUnitsSource, /USD, as published/);
  for (const w of ['Unit section', 'Currency section', 'as published', 'As published', 'Options window']) assert.ok((priceText['prices:units'] + priceText['prices:currency']).includes(w), `the entries name "${w}"`);
  assert.match(priceDrawer, /const unitsNone = realOn\s*\? 'Real prices are in constant 2010 dollars; units and currencies apply to nominal series'\s*: unitsOffered \|\| ccyAny\s*\? null/, 'a sentence while Real prices is on, and once nothing has another unit or currency');
  assert.match(priceDrawer, /\{unitsNone \? \(\s*<div class="pdu-note">\{unitsNone\}<\/div>\s*\) : \(/, 'in the place of the two sections');
  assert.ok(priceText['prices:units'].includes('A sentence takes the place of the Unit and Currency sections while Real prices is on, and when no charted series has another unit or a currency to offer'));
  // the three kinds of a factor, and the sentence that an assumption carries
  const kinds = /KIND_WORD: Record<FactorKind, string> = \{([^}]*)\}/.exec(stripComments(read('../src/lib/priceUnits.ts')))?.[1] ?? '';
  assert.match(kinds, /definition: 'definition'/);
  assert.match(kinds, /convention: 'convention'/);
  assert.match(kinds, /assumption: ''/);
  assert.ok(/a definition or a convention, or for an assumption the sentence that says so/.test(priceText['prices:units']));
});

test('the currencies the Guide names are the six of the module, and the entry on the currency says what the module does and does not convert', () => {
  const codes = /CURRENCIES = \[([^\]]*)\] as const/.exec(priceHashSource)?.[1].match(/'([A-Z]{3})'/g)?.map((c) => c.slice(1, -1)) ?? [];
  assert.ok(codes.length >= 5, 'the codes were read');
  for (const c of codes) assert.ok(priceText['prices:currency'].includes(c), `the entry names ${c}`);
  const named = priceText['prices:currency'].match(/\b[A-Z]{3}\b/g).filter((c) => c !== 'USD');
  assert.deepEqual(named.sort(), [...codes].sort(), 'and no other code');
  const units = stripComments(read('../src/lib/priceUnits.ts'));
  assert.match(priceUnitsSource, /Monthly prices in USD are converted; daily and annual series stay in USD\./);
  assert.match(priceUnitsSource, /Not converted: /);
  assert.match(units, /Exchange rates: \$\{FX_CREDIT\}[^`]*modified by the Atlas/);
  assert.match(units, /European Central Bank, euro foreign exchange reference rates/);
});

test('the Price board: its buttons, its field and its columns are the entry\'s words', () => {
  for (const w of ['Back to chart', 'Close the price board', 'Sort by']) {
    assert.ok(priceText['prices:board'].includes(w), `the entry names "${w}"`);
    assert.ok(priceBoardSource.includes(w), `the board carries "${w}"`);
  }
  assert.match(priceBoardSource, /!m\.hidden && !m\.closed && m\.stats && m\.freq !== 'A'/, 'annual series and stopped series are left out');
  assert.match(priceBoardSource, /1 week[\s\S]*1 month[\s\S]*3 months[\s\S]*Year to date[\s\S]*1 year[\s\S]*52 weeks/, 'the columns are the ones the entry lists, in its order');
  assert.ok(/over a week for a daily series, a month, a quarter, the year to date and a year/.test(priceText['prices:board']));
  assert.match(priceBoardSource, /not listed here: they open from the search/, 'the line under the table says where the left-out series open');
});

test('the CSV button, the line of the notes when no file is offered, and the word late, are the words of the entries', () => {
  assert.match(csvActionSource, /No download: terms of/);
  // no file to offer: the button of the row is greyed and the notes hold the line
  assert.match(csvActionSource, /if \(props\.greyed\)\s*return \(\s*<button class=\{props\.class \?\? 'act-btn'\} title=\{line\} disabled>\s*CSV/);
  assert.match(priceDrawer, /sources=\{fileSources\}\s*\n\s*greyed/);
  assert.match(priceDrawer, /\{noFile && \(\s*<div class="pd-hint">\s*<CsvAction sources=\{fileSources\}/);
  assert.ok(priceText['prices:csv'].includes('the button is greyed, and a line of the notes that begins No download names the source'));
  assert.match(priceDrawer, /`CSV · \$\{fileOf\.offered\.length\} of \$\{data\.length\}`/);
  assert.ok(priceText['prices:csv'].includes('No download') && priceText['prices:csv'].includes('CSV with the number offered and the number charted'));
  // the words are the module's, and the drawer calls it with the series' lateness and the day it was fetched, when it has one
  assert.match(priceDrawer, /const stateOf = \(m: PriceMeta\): string => lateLine\(isLate\(publishedMeta\(m\)\), m\.read && fmtDate\(m\.read\)\)/);
  assert.match(priceDrawer, /late: stateOf\(d\.meta\)/, 'the line under the chart');
  assert.match(priceDrawer, /\{stateOf\(d\.meta\)\}\s*<\/span>/, 'the line of each series in the notes');
  assert.equal(lateLine(true), ' · late: no new value yet');
  assert.ok(lateLine(true, 'D').includes('not fetched again since D'));
  assert.ok(priceText['prices:late'].includes('when they were fetched and, once late, that they have not been fetched again since that day'));
  assert.match(priceBoardSource, /late \? ' · late'/);
  assert.match(stripComments(read('../src/components/PriceFigure.tsx')), /late \? ' · late'/);
  assert.ok(priceText['prices:late'].includes('late: no new value yet'));
});

test('a unit of the price explorer is a currency, a slash and a quantity the Guide explains, or an index or a deviation that carries none', async () => {
  const { PRICE_PER, splitPriceUnit } = await import('../src/lib/guide.ts');
  const index = JSON.parse(read('../../data/prices/index.json'));
  const table = JSON.parse(read('../../data/price-tools/units.json'));
  const units = new Set([...index.map((m) => m.unit), ...table.groups.flatMap((g) => [g.from, ...g.alts.map((a) => a.u)])]);
  assert.ok(units.size > 15, 'the units were read from the files');
  const lacks = [];
  const used = new Set();
  for (const u of units) {
    const p = splitPriceUnit(u);
    if (p) {
      used.add(p.per);
      if (!(p.per in PRICE_PER)) lacks.push(`${u}: "${p.per}" is not in PRICE_PER`);
    } else if (!/^(index \(|% deviation|standard deviations)/.test(u)) lacks.push(`${u}: neither a price unit nor an index or a deviation`);
  }
  assert.deepEqual(lacks, [], 'every unit of the price series and of the units table is read by the Guide; add its quantity to PRICE_PER in web/src/lib/guide.ts');
  assert.deepEqual(Object.keys(PRICE_PER).filter((k) => !used.has(k)), [], 'and the table holds no quantity that no unit uses');
  for (const [k, v] of Object.entries(PRICE_PER)) assert.deepEqual(breaks(v), [], `${k}: ${v}`);
  assert.deepEqual(splitPriceUnit('USD/bbl'), { money: 'USD', per: 'bbl' });
  assert.deepEqual(splitPriceUnit('US cents/lb'), { money: 'US cents', per: 'lb' });
  assert.deepEqual(splitPriceUnit('USD/t (2010 dollars)'), { money: 'USD', per: 't' });
  assert.equal(splitPriceUnit('index (1982 = 100)'), null);
  assert.ok(aboutGuide.includes('<UnitList label="Prices per" units={PRICE_PER} />'), 'AboutGuide prints the table');
  const e = textOf('units-prices');
  assert.ok(e.includes('“USD/bbl” is US dollars per barrel') && e.includes('“US cents/lb” is US cents per pound'));
  assert.equal(PRICE_PER.bbl, 'barrel');
  assert.equal(PRICE_PER.lb, 'pound');
});

// ------------------------------------------------------------------ the monthly blocks

/**
 * What the file of the monthly blocks operates and prints, read with the parser: the buttons by their class, the group of chips by its name, the folds and the
 * blocks by their titles, the labels of the cells of a strip and the headers of the columns of the table. A label built from a value keeps the words around the value
 * (", same source" after the base year, " as declared" after it). Each of them must be named by an entry; a button of a kind the table below does not know fails.
 */
export function monthlyControls(src, file = 'MonthlyTrade.tsx') {
  const sf = ts.createSourceFile(file, src, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  const piecesOf = (n) => {
    const out = [];
    const w = (m) => {
      // the attributes of an element inside the label (a class, a title) are not words of the label
      if (ts.isJsxAttribute(m)) return;
      // the words that only a screen reader gets (the month a header goes to) are not a column
      if (ts.isJsxElement(m) && /class="sr-only"/.test(m.openingElement.getText(sf))) return;
      // the header of the base-year column is written by baseHead: its words around the year, for a figure as declared and for an estimate
      if (ts.isCallExpression(m) && m.expression.getText(sf) === 'baseHead') out.push(baseHead('', false), baseHead('', true));
      else if (ts.isStringLiteral(m) || ts.isNoSubstitutionTemplateLiteral(m)) out.push(m.text);
      else if (ts.isTemplateExpression(m)) out.push(m.head.text, ...m.templateSpans.map((t) => t.literal.text));
      else if (ts.isJsxText(m)) out.push(m.text);
      ts.forEachChild(m, w);
    };
    w(n);
    // the words around a value: no comma, no space, no empty piece, and no code of a flow ('M', 'X') that a condition compares
    return out.map((t) => t.replace(/^[\s,]+|[\s,]+$/g, '')).filter((t) => /[A-Za-z]/.test(t) && t.length > 1);
  };
  const found = { buttons: [], groups: [], sections: [], cells: [], headers: [] };
  const attrsOf = (open) => Object.fromEntries(open.attributes.properties.filter(ts.isJsxAttribute).map((a) => [a.name.getText(sf), a.initializer ? piecesOf(a.initializer) : []]));
  const visit = (n) => {
    if (ts.isJsxElement(n) || ts.isJsxSelfClosingElement(n)) {
      const open = ts.isJsxElement(n) ? n.openingElement : n;
      const tag = open.tagName.getText(sf);
      const attrs = attrsOf(open);
      const inner = ts.isJsxElement(n) ? n.children.flatMap(piecesOf) : [];
      if (tag === 'button') found.buttons.push({ cls: attrs.class?.[0], attrs: Object.keys(attrs), pieces: inner });
      if (attrs.role?.[0] === 'group') found.groups.push({ label: attrs['aria-label']?.[0], chips: ts.isJsxElement(n) ? n.getText(sf).includes('class="chip"') : false });
      if (attrs.role?.[0] === 'columnheader') found.headers.push(...inner);
      if (tag === 'Section') found.sections.push({ title: attrs.title?.[0], fold: 'fold' in attrs, open: 'open' in attrs });
      if (tag === 'Cell') found.cells.push(...(attrs.label ?? []));
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
  return found;
}

/** The kinds of button of the monthly blocks: what the Guide says of each, by entry. */
const MONTHLY_BUTTONS = { 'mt-name': 'page:monthly-country', 'mt-pb': 'page:monthly-country', chip: 'page:monthly-table', 'act-btn': 'page:monthly-table' };

/** What the entries of the Guide fail to name of the monthly blocks: an empty list when each control, title, label and header is named, in its entry. */
export function monthlyUnnamed(src, texts = { lane: textOf('page:monthly-lane'), table: textOf('page:monthly-table'), country: textOf('page:monthly-country') }, file = 'MonthlyTrade.tsx') {
  const f = monthlyControls(src, file);
  const out = [];
  const need = (what, where, words) => {
    for (const w of [].concat(words)) if (!texts[where].includes(w)) out.push(`${what} "${w}" is not named by the entry ${where}`);
  };
  for (const b of f.buttons) {
    if (!(b.cls in MONTHLY_BUTTONS)) out.push(`a button of the class ${b.cls} has no entry`);
  }
  // the buttons that print their own words: the one that shows every row, in both states, and the state it keeps
  const all = f.buttons.filter((b) => b.cls === 'act-btn');
  if (!all.length) out.push('the button that shows every row is gone');
  for (const b of all) {
    if (!b.attrs.includes('aria-expanded')) out.push('the button that shows every row does not say its state');
    for (const w of b.pieces.map((t) => t.replace(/\s*\($/, ''))) need('the button', 'table', w);
  }
  // the chips: a group with a name, and chips that say whether they are chosen
  const chips = f.groups.filter((g) => g.chips);
  if (chips.length !== 1 || !chips[0].label) out.push('the chips have no group with a name');
  else need('the group of chips', 'table', chips[0].label);
  for (const b of f.buttons.filter((x) => x.cls === 'chip')) if (!b.attrs.includes('aria-pressed')) out.push('a chip does not say whether it is chosen');
  // the blocks and the fold
  const fold = f.sections.filter((s) => s.fold);
  if (fold.length !== 1) out.push('the table is not one fold');
  for (const s of fold) {
    if (s.open) out.push('the fold is open on opening');
    need('the fold', 'table', s.title);
  }
  for (const s of f.sections.filter((x) => !x.fold)) need('the block', 'lane', s.title);
  if (!f.sections.length) out.push('no block was found');
  // the cells of the strip and the headers of the table
  if (!f.cells.length) out.push('no cell was found');
  for (const c of f.cells) need('the cell', 'lane', c);
  if (!f.headers.length) out.push('no column header was found');
  for (const h of f.headers) need('the column', 'table', h);
  return out;
}

test('every button, chip group, fold, block, cell and column of the monthly blocks is named by an entry of the Guide, in the words the component prints', () => {
  const src = read('../src/components/MonthlyTrade.tsx');
  const f = monthlyControls(src);
  assert.deepEqual(monthlyUnnamed(src), []);
  // what was read: four kinds of button, one group of chips, one fold, one other block, three cells, the columns of the table
  assert.deepEqual([...new Set(f.buttons.map((b) => b.cls))].sort(), Object.keys(MONTHLY_BUTTONS).sort());
  assert.deepEqual(f.groups.filter((g) => g.chips).map((g) => g.label), ['Reporter']);
  assert.deepEqual(f.sections.map((s) => s.title).sort(), ['Latest months', 'Latest months, as declared']);
  assert.deepEqual([...new Set(f.cells)].sort(), ['Change', 'Last 12 months', 'same source']);
  assert.deepEqual([...new Set(f.headers)].sort(), ['24 months', 'Change', 'Destination', 'Last 12 months', 'Origin', 'as declared', 'same source']);
  assert.deepEqual([...new Set(f.buttons.find((b) => b.cls === 'act-btn').pieces.map((t) => t.replace(/\s*\($/, '')))].sort(), ['Show all', 'Show fewer']);
  // the words with a number in them are the labels the Guide set aside
  for (const l of MONTHLY_LABELS) assert.ok(f.cells.includes(l) || f.headers.includes(l), `${l} is a label of the blocks`);
  // the names of the buttons that open a page, and the chips' words, are the ones the entry says
  assert.match(src, /select\(\{ kind: 'country', id: rep\.r \}\)/, 'the name of a reporter opens the page of the country');
  assert.match(src, /select\(\{ kind: 'country', id: r\.p \}\)/, 'the name of a partner opens the page of the country');
  const country = textOf('page:monthly-country');
  assert.ok(country.includes('the name of the reporting country') && country.includes('the name of each partner') && country.includes('opens the page of that country'));
  assert.ok(country.includes('replaces the page open before it') && country.includes('the browser’s Back button returns to the page the name was in'));
  assert.deepEqual([reporterLabel({ name: 'N', r: 'R', f: 'M' }), reporterLabel({ name: 'N', r: 'R', f: 'X' })], ['N, imports', 'N, exports'], 'the chips name the reporter and its flow');
  assert.ok(textOf('page:monthly-table').includes('imports or exports') && textOf('page:monthly-table').includes('the chip pressed'));
  assert.ok(textOf('page:monthly-table').includes('is closed on opening'));
});

test('the check of the monthly blocks fails when a control has no entry: a button renamed, a group without its name, a new button, a column, a cell, a fold opened on load', () => {
  const src = read('../src/components/MonthlyTrade.tsx');
  const flagged = (made, what) => assert.ok(monthlyUnnamed(made).length > 0, what);
  flagged(src.replace("'Show fewer'", "'Fewer rows'"), 'the label of the button that shows every row, renamed');
  flagged(src.replace('`Show all (${rows.length})`', '`Display all (${rows.length})`'), 'the other state of that button, renamed');
  flagged(src.replace('role="group" aria-label="Reporter"', 'role="group"'), 'the group of chips with no name');
  flagged(src.replace('aria-label="Reporter"', 'aria-label="Who declares"'), 'the group of chips under another name');
  flagged(src.replace('<button class="chip" key={`${x.r}${x.f}`} aria-pressed={k === at}', '<button class="chip" key={`${x.r}${x.f}`}'), 'a chip that does not say whether it is chosen');
  flagged(src.replace('<button class="act-btn" onClick={() => setAll(!all)} aria-expanded={all}>', '<button class="act-btn" onClick={() => setAll(!all)}>'), 'the button that shows every row without its state');
  flagged(src.replace('title="Latest months, as declared"', 'title="Recent months, as declared"'), 'the fold, renamed');
  flagged(src.replace('<Section fold latest', '<Section fold open latest'), 'the fold open on load');
  flagged(src.replace('<Section title="Latest months" latest>', '<Section title="Recent months" latest>'), 'the block of a lane, renamed');
  flagged(src.replace('label="Change"', 'label="Movement"'), 'a cell, renamed');
  flagged(src.replace('<span role="columnheader" aria-hidden="true">24 months</span>', '<span role="columnheader" aria-hidden="true">Two years</span>'), 'a column, renamed');
  flagged(`${src}\nconst x = <button class="mt-extra" onClick={go}>More</button>;`, 'a button of a kind the table does not know');
  // and it passes for the file as it is, with the entry texts replaced by a made text only where a word is the component's own
  assert.deepEqual(monthlyUnnamed(src), []);
});

test('the Guide says where the line of the months with no quantity and the marks of the table stand, as the component places them', () => {
  const src = read('../src/components/MonthlyTrade.tsx');
  const body = (name) => src.slice(src.indexOf(`function ${name}(`), src.indexOf('\n}\n', src.indexOf(`function ${name}(`)));
  const one = body('MonthlyOne');
  const two = body('ReadingRow');
  // one reporter: the line is under the chart and before the strip; two reporters: the line follows the strip of each reporter
  assert.ok(one.indexOf('<TimeChart') < one.indexOf('mt-gaps') && one.indexOf('mt-gaps') < one.indexOf('<Sums'), 'under the chart, before the strip');
  assert.ok(two.indexOf('<Sums') < two.indexOf('mt-gaps'), 'under the strip of each reporter');
  const lane = textOf('page:monthly-lane');
  assert.match(lane, /named by a line under the chart on a lane declared from one side, and on a lane declared from both sides by a line under the strip of each, which carries the reporter’s name/);
  // the dagger is beside the partner's name, the double dagger beside the base-year figure
  const table = textOf('page:monthly-table');
  assert.match(table, /A dagger beside a partner’s name marks a partner whose net weights UN Comtrade estimated in part/);
  assert.match(table, /A double dagger beside the base-year figure marks a partner whose base-year figure lies outside the usual range around the CEPII BACI figure of the pair/);
  const row = src.slice(src.indexOf('<div class="mt-row" role="row"'));
  assert.ok(row.indexOf('mt-pn') < row.indexOf('>†<') && row.indexOf('>†<') < row.indexOf('mt-c-base') && row.indexOf('mt-c-base') < row.indexOf('>‡<'), 'the dagger in the name cell, the double dagger in the base-year cell');
});

test('the entry of the commodity table says the rule of the list of the bloc with the constants of the builder, the line on the goods of foreign origin, and the sentence of a failed load', () => {
  const builder = read('../../pipeline/freight/build_lanes_monthly.py');
  const partners = Number(/^BLOC_PARTNERS = (\d+)/m.exec(builder)?.[1]);
  const least = Number(/^BLOC_MIN_KT = (\d+(?:\.\d+)?)/m.exec(builder)?.[1]);
  const WORDS = { 12: 'twelve' };
  assert.ok(WORDS[partners], `BLOC_PARTNERS is ${partners}: the words of the entry say it`);
  assert.equal(BLOC_WORDS, `at most ${WORDS[partners]} origins, the largest of the Last 12 months among those whose imports reach ${least} kt over the months of the file`);
  const table = textOf('page:monthly-table');
  const lane = textOf('page:monthly-lane');
  // (a) the rule of the list, in the table's entry once, and for the bloc's table
  assert.equal(table.split(BLOC_WORDS).length - 1, 1);
  assert.ok(table.includes(`The table of the bloc lists ${BLOC_WORDS}.`));
  assert.equal(lane.includes(BLOC_WORDS), false);
  // the table of the bloc is the one that lists origins by the rule: the builder ranks them by the last twelve months among those that reach the least total
  const code = builder.replace(/\s+/g, '');
  assert.ok(code.includes('listed=[pforpinblocifsum(bloc[p].values())>=floor]'), 'the origins listed are those that reach the least total');
  assert.ok(code.includes('ranked=sorted(listed,key=lambdap:(-sum(hfori,hinbloc[p].items()iflo<=i<=last),p))[:BLOC_PARTNERS]'), 'ranked over the twelve months, the first BLOC_PARTNERS kept');
  // (b) the line on the goods of foreign origin: the lane entry's words, with the table for the figures, and the component prints the line under the table
  const foreign = (where) => `Where the reporter’s exports count goods of foreign origin shipped out again, which the Census Bureau records apart, a line under the ${where} says that they are not counted and gives the year’s totals of those goods and of the domestic exports, to all destinations.`;
  assert.ok(lane.includes(foreign('figures')));
  assert.ok(table.includes(foreign('table')));
  const src = read('../src/components/MonthlyTrade.tsx');
  const group = src.slice(src.indexOf('function GroupMonthly('), src.indexOf('\n}\n', src.indexOf('function GroupMonthly(')));
  assert.ok(group.indexOf('<PartnerTable') < group.indexOf('<Foreign '), 'the line stands under the table');
  // (c) the sentence of a failed load: the component's own sentence is printed once a listed group failed, and the groups that loaded are still printed
  assert.ok(table.includes('When the latest months of a group cannot be loaded, the block says so and the other groups are still printed.'));
  assert.match(src, /const NOT_LOADED = 'The latest months could not be loaded\.';/);
  assert.match(src, /failed: r\.some\(\(x\) => !x\)/);
  assert.match(src, /const files = got\?\.files \?\? \[\];/);
});
