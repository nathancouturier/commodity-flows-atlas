/**
 * The words of the map legend (src/lib/legendText.ts): the legend prints each of them through the module and types none of them again, so the
 * Guide can describe an entry in the legend's own words. The module has no import, so Node runs the TypeScript file as it is; the components are
 * read as text, the way the other tests of the interface read them.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { LEGEND, gapText, laneScaleTitle, mixedTitle, rampCaption } from '../src/lib/legendText.ts';
import { breaks } from './text-rules.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const stripComments = (src) => src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\{\/\*[\s\S]*?\*\/\}/g, '').replace(/(^|[^:'"`])\/\/[^\n]*/g, '$1');

const moduleSource = read('../src/lib/legendText.ts');
const legendSource = read('../src/components/Legend.tsx');
const legend = stripComments(legendSource);

const FUNCTIONS = { mixedTitle, laneScaleTitle, gapText, rampCaption };

/** The words as the legend printed them before the module existed (read from Legend.tsx of that day, character for character): a change of one of them is a change of the legend, made on purpose and here. */
const WORDS = {
  lanes: 'Seaborne lanes',
  routes: 'Freight routes',
  chokepoint: 'Chokepoint',
  seaAndOverland: 'Sea and overland',
  overland: 'Overland / pipeline',
  // added with Eurostat's split of the trade between two mainland countries of the EU: a cargo with no figure there
  seaOrLand: 'Sea or land not known',
  widthIsVolume: 'Width = volume',
  width: 'Width',
  perYear: 'a year',
  benchmark: 'Benchmark',
  other: 'Other',
  generated: 'Atlas corridor (generated)',
  fixedWidth: '(fixed width)',
  under: 'under',
  statusDamaged: 'Damaged',
  statusIdle: 'Idle / suspended',
  statusPlanned: 'Planned',
  statusConstruction: 'Under construction',
  statusClosed: 'Closed',
  dashedPipeline: 'Dashed pipeline = not operating',
  historyNote: 'History: dimmed = not open yet; no opening year = drawn at every year',
  widthRule: 'Lane width follows the square root of the annual volume',
  overlandTitle: 'Customs flows by land or pipeline, drawn between country anchor points (no route geometry)',
  seaOrLandTitle:
    "Trade between two mainland countries of the European Union in a cargo that Eurostat's port statistics do not cover: the arc joins the two countries and is not a route. The tonnage is the customs total for all modes. It is not in the seaborne totals.",
  gapTitle: 'Hidden as unreliable (the declared value does not fit the tonnage) or no customs record for that year',
  routesWidthTitle:
    "Freight routes have a fixed width: it does not show a volume. Benchmark routes are drawn thicker than the other routes, and the atlas's generated corridors (built from the customs pairs table, not market benchmarks) thinner still.",
  historyTitle:
    'History: an asset whose opening year is known is dimmed before it opens. Many assets have no opening year in the data, and those are drawn at every year.',
};

test('every key of the module is used by the legend, through its key', () => {
  const keys = Object.keys(LEGEND);
  assert.ok(keys.length > 0, 'the module holds words');
  for (const key of keys) {
    assert.ok(new RegExp(`\\bLEGEND\\.${key}\\b`).test(legend), `Legend.tsx prints LEGEND.${key}`);
  }
  for (const name of Object.keys(FUNCTIONS)) {
    assert.ok(new RegExp(`\\b${name}\\(`).test(legend), `Legend.tsx calls ${name}()`);
  }
});

test('every use in the legend names a key the module has, and every function it imports exists', () => {
  const used = [...legend.matchAll(/\bLEGEND\.(\w+)/g)].map((m) => m[1]);
  for (const key of used) assert.ok(key in LEGEND, `LEGEND.${key} exists`);
  const imported = /import \{([^}]*)\} from '..\/lib\/legendText'/.exec(legend);
  assert.ok(imported, 'Legend.tsx imports the module');
  const names = imported[1].split(',').map((s) => s.trim()).filter(Boolean).sort();
  assert.deepEqual(names, ['LEGEND', ...Object.keys(FUNCTIONS)].sort(), 'the legend imports the object and the four functions, nothing else');
});

test('no word of the module is typed again in the legend: no value of four characters or more is a literal or a piece of JSX text', () => {
  const typedText = legend.replace(/\bLEGEND\.\w+/g, '');
  for (const [key, value] of Object.entries(LEGEND)) {
    if (value.length < 4) continue;
    // as a whole word: "Width" is not found inside the name WidthSample or the class legend-width
    const typed = new RegExp(`(?<![\\w-])${value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\w-])`);
    assert.ok(!typed.test(typedText), `Legend.tsx types the text of ${key}: ${value}`);
  }
  // the pieces of what the four functions make
  const made = [
    mixedTitle(false, true), mixedTitle(true, true), mixedTitle(true, false),
    laneScaleTitle('12.5', 'Mt'), gapText(2, 2019), rampCaption('production', 'Mt', 'USGS', 2022),
  ];
  for (const text of made) {
    for (const piece of text.split(/[.:;,]\s+|\s·\s/)) {
      if (piece.length < 25) continue;
      assert.ok(!legend.includes(piece), `Legend.tsx types a piece of a sentence of the module: ${piece}`);
    }
  }
  for (const phrase of ['no figure for', 'Share of world', 'The scale is the same', 'Trade that moves', 'Lane width follows', 'a year', 'not drawn']) {
    assert.ok(!legend.includes(phrase), `Legend.tsx holds "${phrase}"`);
  }
});

test('the words are those the legend printed before the module existed: a character changed, a word added or one dropped fails here', () => {
  assert.deepEqual(Object.keys(LEGEND), Object.keys(WORDS), 'the same keys, in the same order');
  for (const [key, value] of Object.entries(WORDS)) assert.equal(LEGEND[key], value, `LEGEND.${key}`);
});

test('what stays in the legend is the legend button, which is a control and not content', () => {
  assert.ok(legend.includes("'Show the map legend'") && legend.includes("'Hide the map legend'"), "the button's own title");
  assert.ok(legend.includes('aria-label="Map legend"'), "the group's own name");
  assert.ok(!moduleSource.includes('Show the map legend') && !moduleSource.includes('Hide the map legend'), 'the module does not hold the button words');
});

test('the three titles of "Sea and overland" are what the legend printed before the module, character for character', () => {
  assert.equal(
    mixedTitle(false, true),
    'Trade that moves both by sea and overland, with no source for the split: the arc joins the two countries and is not a route. The tonnage is the customs total for all modes. It is not in the seaborne totals.',
  );
  assert.equal(
    mixedTitle(true, true),
    'Trade that moves both by sea and overland, with no source for the split: the line is the sea route where the atlas has one, otherwise an arc between the two countries that is not a route. The tonnage is the customs total for all modes. It is not in the seaborne totals.',
  );
  assert.equal(
    mixedTitle(true, false),
    'Trade that moves both by sea and overland, with no source for the split: the line is the sea route and the tonnage is the customs total for all modes. It is not in the seaborne totals.',
  );
  assert.equal(new Set([mixedTitle(false, true), mixedTitle(true, true), mixedTitle(true, false)]).size, 3, 'three different titles');
});

test('the title follows the legend\'s own rule: no lane means the arc, lanes and arcs mean the line or the arc, lanes alone the line', () => {
  // Legend.tsx draws the entry when lanes + arcs > 0, so the case with neither is not asked for; it falls on the lanes-only title as before.
  assert.ok(/mixedTitle\(mixedLanes > 0, mixedArcs > 0\)/.test(legend), 'the legend passes "lanes are drawn" and "arcs are drawn"');
  assert.ok(/mixedLanes \+ mixedArcs > 0/.test(legend), 'the entry exists only when something mixed is drawn');
  assert.match(mixedTitle(false, true), /the arc joins/);
  assert.match(mixedTitle(true, true), /sea route where the atlas has one, otherwise an arc/);
  assert.match(mixedTitle(true, false), /the line is the sea route and the tonnage/);
});

test('the width title with a scale: the rule, then the scale of the whole series, with the maximum and the unit given', () => {
  assert.equal(
    laneScaleTitle('241', 'Mt'),
    'Lane width follows the square root of the annual volume. The scale is the same for every year: the full width is 241 Mt, the largest lane of the whole series.',
  );
  assert.equal(laneScaleTitle('628.6', 'kt').startsWith(`${LEGEND.widthRule}. `), true);
  assert.match(laneScaleTitle('628.6', 'kt'), /full width is 628\.6 kt, the largest lane/);
  assert.equal(LEGEND.widthRule, 'Lane width follows the square root of the annual volume', 'the same rule is the title of the key with no scale');
});

test('the note about the lanes with no figure agrees in number', () => {
  assert.equal(gapText(1, 2005), '1 lane has no figure for 2005, not drawn');
  assert.equal(gapText(3, 2005), '3 lanes have no figure for 2005, not drawn');
  assert.equal(gapText(2, '2019'), '2 lanes have no figure for 2019, not drawn');
  assert.equal(gapText(0, 2019), '0 lanes have no figure for 2019, not drawn');
});

test('the caption under the colour ramp', () => {
  assert.equal(rampCaption('production', 'Mt', 'USGS Mineral Commodity Summaries', 2024), 'Share of world production (Mt) · USGS Mineral Commodity Summaries, 2024');
  assert.equal(rampCaption('exports', 'kb/d', 'EIA', '2023'), 'Share of world exports (kb/d) · EIA, 2023');
  assert.ok(rampCaption('a', 'b', 'c', 1).includes(' · '), 'a middle dot, spaced');
});

test('the module imports nothing, so that the Guide and this test can load it as it is', () => {
  const code = stripComments(moduleSource);
  assert.ok(!/^\s*import\b/m.test(code), 'no import statement');
  assert.ok(!/\bimport\s*\(/.test(code) && !/\brequire\s*\(/.test(code), 'no dynamic import or require');
  assert.ok(!/\bfrom\s+['"]/.test(code), 'no from clause');
});

test('the words are plain strings: no line break, no double space, no edge space, camel case keys, and a word is held once', () => {
  for (const [key, value] of Object.entries(LEGEND)) {
    assert.match(key, /^[a-z][A-Za-z0-9]*$/, `${key} is camel case`);
    assert.equal(typeof value, 'string', `${key} is a string`);
    assert.ok(value.length > 0, `${key} is not empty`);
    assert.equal(value, value.trim(), `${key} has no space at an edge`);
    assert.ok(!/[\n\r\t]|\s{2}/.test(value), `${key} has no line break or double space`);
  }
  const values = Object.values(LEGEND);
  assert.equal(new Set(values).size, values.length, 'two keys never hold the same words');
});

test('no word of the module is read as a number: a digit stays out of every word and every title', () => {
  for (const [key, value] of Object.entries(LEGEND)) assert.ok(!/\d/.test(value), `${key} holds a digit`);
  for (const text of [mixedTitle(false, true), mixedTitle(true, true), mixedTitle(true, false)]) assert.ok(!/\d/.test(text));
});

test('the words of the legend follow the interface text rules (indicative, no second person, none of the forbidden phrases)', () => {
  for (const [key, value] of Object.entries(LEGEND)) {
    assert.deepEqual(breaks(value), [], `LEGEND.${key}: ${value}`);
  }
  const made = {
    'mixedTitle(false, true)': mixedTitle(false, true),
    'mixedTitle(true, true)': mixedTitle(true, true),
    'mixedTitle(true, false)': mixedTitle(true, false),
    laneScaleTitle: laneScaleTitle('the maximum', 'Mt'),
    rampCaption: rampCaption('production', 'Mt', 'a source', 'a year'),
  };
  for (const [name, text] of Object.entries(made)) assert.deepEqual(breaks(text, { digits: true }), [], `${name}: ${text}`);
  // a count and a year are numbers the legend computes: read with the number allowed
  assert.deepEqual(breaks(gapText(1, 2019), { digits: true }), []);
  assert.deepEqual(breaks(gapText(3, 2019), { digits: true }), []);
  assert.deepEqual(breaks(laneScaleTitle('628.6', 'kt'), { digits: true }), []);
});

test('the lists the Guide walks are exported by the components that own them', () => {
  assert.match(read('../src/components/LayerSwitches.tsx'), /^export const LAYERS = \[/m, 'LAYERS is exported');
  assert.match(read('../src/components/SidePanel.tsx'), /^export const METRICS\b/m, 'METRICS is exported');
});
