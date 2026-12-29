/**
 * The palette lives in one module, `src/lib/palette.ts`, and this test keeps it there.
 *   node --test web/scripts/palette.test.mjs
 *
 * Four parts:
 *  1. the hues, the inks, the accent and the surfaces of the drawn map of `styles/tokens.css` equal the module's (CSS cannot
 *     import TypeScript), and so do the rgb triples of its tints; `--ocean-1` and `--land-1` are CSS only (the gradient behind
 *     the map canvas, which the canvas hides);
 *  2. a hue that carries a code (a family, a vessel segment, a status, a pipeline, an event kind, a chart series, the map
 *     surfaces) is typed in no source file but the module, except the entries of HUE_LITERALS_ALLOWED, each with its reason;
 *  3. every other hex colour is counted per file against OTHER_LITERALS, as measured on the day. The test fails when a
 *     count is above its allowance and when it is under it ("lower the allowance"), so the list cannot rot; a file that is
 *     not on the list has none;
 *  4. the three copies of the event colours are gone, and the old names re-export the module;
 *  5. the status rings: each of the five differs from the others in something that is not its colour or its stroke width
 *     (a dash array or a badge path), and the map and the legend both draw them with the module's functions;
 *  6. the dash patterns of the freight routes: the four are told apart from each other and from every pattern the map draws
 *     (the Atlas's rule, `dashDistinct`), a lane and a route of one colour differ in the dash, and the map, the legend and
 *     the two pages draw them from the module;
 *  7. the ship-type charts: the Container series of the port and passage charts is dashed, no other series is, and the chart
 *     draws the dash on its line and in its readout;
 *  8. the Nautical rules of the code palette: each ink reaches 4.5:1 as text, each on-navy colour 4.5:1 on the navy disc, a
 *     bead is darker than its line, the status badge ink reaches 3:1 on every status fill.
 *
 * `rgb()` and `rgba()` strings are outside this test. A package that adds a colour puts it in `lib/palette.ts`; for a
 * one-off neutral that is not a code it raises its file's allowance by exactly the literals added and says why in its report.
 * A hex literal is `#rrggbb` (with or without two more digits) anywhere, or a whole string `'#rgb'`.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ACCENT_FILL, ALT_DASH, BADGE_INK, BRAND, BRAND_ON_NAVY, C, DASH_VOCABULARY, EVENT_COLOR, FAMILY_COLOR, HUES, INK, NEUTRAL_LINE, ON_NAVY, PIPELINE_COLOR, PIPELINE_DASH, PRICE_PALETTE, PW_COLORS, PW_DASH, ROUTE_DASH, SEGMENT_COLOR, STATUS_COLOR, UI, beadOf, dashDistinct, inkOf, isDashed, onNavyOf, statusDecoration, statusRingSvg } from '../src/lib/palette.ts';
import { contrast } from './cvd.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.resolve(here, '../src');
const PALETTE_FILE = 'lib/palette.ts';

/** A hex colour of the code that is typed outside the module on purpose: file, colour, how many times, why. */
const NAMES_REASON = 'a pure module with no value import; equality with the palette is tested in labels.test.mjs';
const HUE_LITERALS_ALLOWED = [
  { file: 'map/labelRules.ts', hex: '#4a5b7c', count: 1, reason: `country names (= UI.ink2); ${NAMES_REASON}` },
  { file: 'map/labelRules.ts', hex: '#2b3d62', count: 1, reason: `asset names (= UI.ink1); ${NAMES_REASON}` },
  { file: 'map/labelRules.ts', hex: '#f6efdf', count: 1, reason: `the halo of country names (= C.land); ${NAMES_REASON}` },
  { file: 'map/labelRules.ts', hex: '#c9dbe6', count: 1, reason: `the halo of sea names (= C.ocean); ${NAMES_REASON}` },
  { file: 'map/labelRules.ts', hex: '#fdfbf5', count: 1, reason: `the halo of asset names (= UI.panel); ${NAMES_REASON}` },
  { file: 'map/labelRules.ts', hex: '#14264a', count: 1, reason: `a name on a colouring (= UI.navy); ${NAMES_REASON}` },
  { file: 'map/labelRules.ts', hex: '#ffffff', count: 1, reason: `the halo of a name on a colouring (= UI.white); ${NAMES_REASON}` },
];

/** Every other hex colour, per file, as measured on the day. Lower a number when a literal goes; never raise one without a reason. */
const OTHER_LITERALS = [
  { file: 'map/labelRules.ts', count: 1, reason: 'the colour of the sea names (`#3c6085`, 4.6:1 on the ocean); a pure module, it stays with its contrast test' },
  { file: 'map/controller.ts', count: 1, reason: '`#000` of an invisible hit layer (opacity 0): not drawn' },
  { file: 'map/modules/infrastructure.ts', count: 1, reason: '`#000` of an invisible hit layer (opacity 0): not drawn' },
];

// ---------------------------------------------------------------- reading the sources

function walk(dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...walk(p));
    else if (/\.tsx?$/.test(e.name)) out.push(p);
  }
  return out;
}
const files = walk(SRC).map((p) => ({ rel: path.relative(SRC, p).split(path.sep).join('/'), text: fs.readFileSync(p, 'utf8') }));
const byRel = Object.fromEntries(files.map((f) => [f.rel, f.text]));
const HEX = /#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?(?![0-9a-fA-F])|(?<=['"`])#[0-9a-fA-F]{3}(?=['"`])/g;
const literalsOf = (text) => (text.match(HEX) ?? []).map((h) => h.toLowerCase());

const hexOf = (v) => (typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v) ? [v.toLowerCase()] : []);
const CODE_HUES = new Set(
  [HUES, FAMILY_COLOR, SEGMENT_COLOR, STATUS_COLOR, PIPELINE_COLOR, EVENT_COLOR, PW_COLORS, PRICE_PALETTE, [NEUTRAL_LINE], C, UI, ON_NAVY, INK, BRAND, BRAND_ON_NAVY].flatMap((o) => Object.values(o).flatMap(hexOf)),
);

// ---------------------------------------------------------------- 1. the stylesheet

test('single source: the hues, the inks, the accent and the surfaces of tokens.css equal the module', () => {
  const css = fs.readFileSync(path.join(SRC, 'styles/tokens.css'), 'utf8');
  const token = (name) => {
    const m = css.match(new RegExp(`--${name}:\\s*(#[0-9a-fA-F]{6})\\s*;`));
    assert.ok(m, `--${name} is a hex value in tokens.css`);
    return m[1].toLowerCase();
  };
  // the mapping from a custom property to a colour of the module is written here once
  const MAP = {
    energy: FAMILY_COLOR.energy,
    metals: FAMILY_COLOR.metals,
    softs: FAMILY_COLOR.softs,
    freight: FAMILY_COLOR.freight,
    chokepoint: HUES.red,
    alert: HUES.orange,
    positive: HUES.mint,
    'energy-ink': INK.energy,
    'metals-ink': INK.metals,
    'softs-ink': INK.softs,
    'freight-ink': INK.freight,
    'chokepoint-ink': INK.chokepoint,
    'alert-ink': INK.alert,
    'positive-ink': INK.positive,
    accent: UI.accent,
    'ocean-0': C.ocean,
    'land-0': C.land,
    'land-hover': C.landHover,
    'land-selected': C.landSelected,
    'border-country': C.border,
    coast: C.coast,
    'panel-solid': UI.panel,
    'panel-raised': UI.white,
    navy: UI.navy,
    'ink-1': UI.ink1,
    'ink-2': UI.ink2,
  };
  for (const [name, hue] of Object.entries(MAP)) assert.equal(token(name), hue.toLowerCase(), `--${name} equals the module`);
  // `--ocean-1` and `--land-1` are CSS only: the gradient behind the map canvas, which the canvas hides
});

test('single source: the rgb triple of each tint of tokens.css is the hue (or the accent) of the same name', () => {
  const css = fs.readFileSync(path.join(SRC, 'styles/tokens.css'), 'utf8');
  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(', ');
  const hueOf = { energy: HUES.amber, metals: HUES.lavender, chokepoint: HUES.red, alert: HUES.orange, positive: HUES.mint, freight: HUES.cyan, accent: UI.accent };
  const TINTS = ['energy-soft', 'energy-line', 'metals-soft', 'metals-line', 'chokepoint-soft', 'chokepoint-line', 'chokepoint-hover', 'alert-line', 'positive-line', 'freight-line', 'accent-soft', 'accent-line', 'accent-hover'];
  for (const t of TINTS) {
    const m = css.match(new RegExp(`--${t}:\\s*rgba\\(\\s*(\\d+),\\s*(\\d+),\\s*(\\d+),\\s*[0-9.]+\\s*\\)\\s*;`));
    assert.ok(m, `--${t} is an rgba() value in tokens.css`);
    assert.equal(`${m[1]}, ${m[2]}, ${m[3]}`, rgb(hueOf[t.replace(/-(soft|line|hover)$/, '')]), `--${t} carries the rgb triple of its hue`);
  }
  assert.equal(ACCENT_FILL, `rgba(${rgb(UI.accent)}, 0.16)`, 'the halo fill of the opened asset is the accent at 16 percent');
});

test('the module has no value import', () => {
  const imports = byRel[PALETTE_FILE].match(/^import\s.*$/gm) ?? [];
  for (const i of imports) assert.match(i, /^import type\s/, `a node test runs the module as TypeScript: ${i}`);
});

// ---------------------------------------------------------------- 2 and 3. the literals

const counts = new Map(); // `${file} ${hex}` -> n, for the hues of the codes
const others = new Map(); // file -> n
for (const f of files) {
  if (f.rel === PALETTE_FILE) continue;
  for (const h of literalsOf(f.text)) {
    if (CODE_HUES.has(h.slice(0, 7))) counts.set(`${f.rel} ${h}`, (counts.get(`${f.rel} ${h}`) ?? 0) + 1);
    else others.set(f.rel, (others.get(f.rel) ?? 0) + 1);
  }
}

test('the hues of the codes are typed nowhere but in the module, except the allowed list', () => {
  for (const a of HUE_LITERALS_ALLOWED) assert.ok(a.reason.length > 10, `${a.file} ${a.hex} has a reason`);
  const allowed = new Map(HUE_LITERALS_ALLOWED.map((a) => [`${a.file} ${a.hex}`, a.count]));
  assert.equal(allowed.size, HUE_LITERALS_ALLOWED.length, 'no entry twice');
  for (const [key, n] of counts) {
    const ok = allowed.get(key) ?? 0;
    assert.ok(n <= ok, `${key}: ${n} typed, ${ok} allowed: a hue of a code is imported from lib/palette.ts, not typed again`);
  }
  for (const [key, ok] of allowed) {
    const n = counts.get(key) ?? 0;
    assert.ok(n >= ok, `${key}: ${n} typed, ${ok} allowed: lower the allowance`);
  }
});

test('every other hex colour is counted per file against its allowance, in both directions', () => {
  const allowed = new Map(OTHER_LITERALS.map((a) => [a.file, a.count]));
  assert.equal(allowed.size, OTHER_LITERALS.length, 'no file twice');
  for (const a of OTHER_LITERALS) assert.ok(a.reason.length > 10, `${a.file} has a reason`);
  for (const [file, n] of others) {
    const ok = allowed.get(file) ?? 0;
    assert.ok(n <= ok, `${file}: ${n} hex literals, ${ok} allowed: a colour that carries a code goes in lib/palette.ts; a one-off neutral raises the allowance by exactly what it adds, with its reason in the report`);
  }
  for (const [file, ok] of allowed) {
    const n = others.get(file) ?? 0;
    assert.ok(n >= ok, `${file}: ${n} hex literals, ${ok} allowed: lower the allowance`);
  }
});

// ---------------------------------------------------------------- 4. the copies are gone

test('the event colours have one copy, and the old names re-export the module', () => {
  for (const f of ['components/PriceDrawer.tsx', 'components/Timeline.tsx', 'components/views/EventView.tsx']) {
    assert.match(byRel[f], /import\s*\{[^}]*\bEVENT_COLOR\b[^}]*\}\s*from\s*'[./]*\/lib\/palette'/, `${f} imports EVENT_COLOR from the module`);
  }
  for (const f of files) {
    if (f.rel === PALETTE_FILE) continue;
    assert.doesNotMatch(f.text, /\binfrastructure:\s*['"]#[0-9a-fA-F]{3,8}['"]/, `${f.rel} declares no table of event colours`);
  }
  const REEXPORT = [
    ['lib/format.ts', /export\s*\{\s*FAMILY_COLOR\s*\}\s*from\s*'\.\/palette'/],
    ['lib/freight.ts', /export\s*\{\s*SEGMENT_COLOR\s*\}\s*from\s*'\.\/palette'/],
    ['components/charts/pwChart.ts', /export\s*\{\s*PW_COLORS(?:,\s*PW_DASH)?\s*\}\s*from\s*'\.\.\/\.\.\/lib\/palette'/],
    ['components/views/EventView.tsx', /export\s*\{\s*EVENT_COLOR\s*\}/],
    ['map/basemap.ts', /import\s*\{\s*C,\s*UI\s*\}\s*from\s*'\.\.\/lib\/palette'/],
    ['map/modules/infrastructure.ts', /import\s*\{[^}]*\bSTATUS_COLOR\b[^}]*\}\s*from\s*'\.\.\/\.\.\/lib\/palette'/],
    ['map/modules/infrastructure.ts', /export\s*\{\s*STATUS_COLOR\s*\}/],
    ['map/modules/infrastructure.ts', /PIPELINE_COLOR\.crude/],
    ['map/modules/lanes.ts', /NEUTRAL_LINE/],
    ['map/modules/landflows.ts', /NEUTRAL_LINE/],
    ['components/views/shared.tsx', /NEUTRAL_LINE/],
  ];
  for (const [f, re] of REEXPORT) assert.match(byRel[f], re, `${f} reads the module (${re})`);
});

// ---------------------------------------------------------------- 5. cues exist for statuses

const STATUSES = ['damaged', 'idle', 'construction', 'planned', 'closed'];

/** What tells one status ring from another once colours and stroke widths are taken out: the elements, their dash arrays and their paths. */
function signatureOf(svg) {
  let t = svg;
  for (const c of Object.values(STATUS_COLOR)) t = t.split(c).join('X');
  t = t.replace(/\sstroke-width="[^"]*"/g, '');
  return [...t.matchAll(/<(\w+)([^>]*)\/>/g)]
    .map(([, name, attrs]) => `${name}|${attrs.match(/stroke-dasharray="([^"]*)"/)?.[1] ?? ''}|${attrs.match(/\sd="([^"]*)"/)?.[1] ?? ''}`)
    .join(' ');
}

test('cues exist for statuses: the five rings differ in something that is not their colour or their stroke width', () => {
  const sigs = STATUSES.map((st) => [st, signatureOf(statusDecoration(st))]);
  for (const [st, sig] of sigs) assert.ok(sig.length > 0, `${st} has a drawing`);
  for (let i = 0; i < sigs.length; i++) {
    for (let j = i + 1; j < sigs.length; j++) assert.notEqual(sigs[i][1], sigs[j][1], `${sigs[i][0]} and ${sigs[j][0]} differ by colour or stroke width only`);
  }
  assert.equal(statusDecoration('ok'), '', 'an operating asset has no decoration');
  // the legend's key is the decoration alone, in a standalone image of the requested size
  for (const st of STATUSES) {
    assert.equal(
      statusRingSvg(st, { size: 20 }),
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28" width="20" height="20" aria-hidden="true">${statusDecoration(st)}</svg>`,
    );
  }
});

test('the legend and the map draw the status rings with the module', () => {
  const legend = byRel['components/Legend.tsx'];
  assert.match(legend, /import\s*\{[^}]*\bstatusRingSvg\b[^}]*\}\s*from\s*'\.\.\/lib\/palette'/, 'Legend.tsx imports statusRingSvg from the module');
  for (const st of STATUSES) assert.match(legend, new RegExp(`statusRingSvg\\(\\s*'${st}'`), `Legend.tsx draws the ${st} key with statusRingSvg`);
  assert.doesNotMatch(legend, /borderColor:\s*STATUS_COLOR/, 'Legend.tsx draws no status key as a coloured border');
  const infra = byRel['map/modules/infrastructure.ts'];
  assert.match(infra, /import\s*\{[^}]*\bstatusDecoration\b[^}]*\}\s*from\s*'\.\.\/\.\.\/lib\/palette'/, 'the map imports statusDecoration from the module');
  assert.match(infra, /\$\{statusDecoration\(st\)\}/, 'the map icon calls statusDecoration');
  assert.doesNotMatch(infra, /stroke-dasharray|<circle|function statusSvg/, 'infrastructure.ts holds no drawing of a status of its own');
  for (const f of files) assert.doesNotMatch(f.text, /status-key/, `${f.rel} has no status-key`);
  for (const css of fs.readdirSync(path.join(SRC, 'styles')).filter((n) => n.endsWith('.css'))) {
    assert.doesNotMatch(fs.readFileSync(path.join(SRC, 'styles', css), 'utf8'), /\.status-key/, `${css} has no .status-key rule`);
  }
});

// ---------------------------------------------------------------- the dash patterns of the freight routes

const SEGMENTS = Object.keys(SEGMENT_COLOR);

test('cues exist for routes: the four vessel patterns are told apart from each other and from every pattern the map draws', () => {
  assert.deepEqual(Object.keys(ROUTE_DASH).sort(), [...SEGMENTS].sort(), 'a pattern for each vessel segment');
  for (let i = 0; i < SEGMENTS.length; i++) {
    for (let j = i + 1; j < SEGMENTS.length; j++) {
      assert.ok(dashDistinct(ROUTE_DASH[SEGMENTS[i]], ROUTE_DASH[SEGMENTS[j]]), `${SEGMENTS[i]} and ${SEGMENTS[j]} are not told apart: ${JSON.stringify(ROUTE_DASH[SEGMENTS[i]])} and ${JSON.stringify(ROUTE_DASH[SEGMENTS[j]])}`);
    }
  }
  for (const s of SEGMENTS) {
    assert.ok(isDashed(ROUTE_DASH[s]), `the ${s} pattern ${JSON.stringify(ROUTE_DASH[s])} has a gap: an even list of positive numbers, no more than the module's share drawn (a solid line is not a pattern)`);
    for (const v of DASH_VOCABULARY) {
      if (v.dash === ROUTE_DASH[s]) continue; // the entry of the route itself
      assert.ok(dashDistinct(ROUTE_DASH[s], v.dash), `the ${s} route pattern ${JSON.stringify(ROUTE_DASH[s])} is not told apart from "${v.name}" ${JSON.stringify(v.dash)}`);
    }
    assert.notDeepEqual(ROUTE_DASH[s], ALT_DASH, `${s} must not draw as an alternative routing`);
  }
  for (const v of DASH_VOCABULARY) assert.ok(isDashed(v.dash), `"${v.name}" ${JSON.stringify(v.dash)} has a gap`);
  // the two patterns that exist (ALT_DASH, PIPELINE_DASH) are not asked to differ from each other: one is a sea or land route, the other a pipeline
  // the rule itself, on its three clauses and on the pair that made Container's first choice fail
  assert.ok(dashDistinct([6, 3], [6, 2, 1, 2]), 'the numbers of elements differ');
  assert.ok(dashDistinct([2, 2], [6, 3]), 'the shares differ by 0.15 or more');
  assert.equal(dashDistinct([3, 2.5], ALT_DASH), false, '[3, 2.5] cannot be told from [2, 2]');
  assert.equal(dashDistinct(ALT_DASH, ALT_DASH), false);
  assert.ok(dashDistinct([1, 1], [1.6, 1.6]) && !dashDistinct([1, 1], [1.4, 1.4]), 'a period 1.5 times the other tells two patterns apart, 1.4 times does not');
});

test('cues exist for routes: a lane and a route of one colour differ in the dash', () => {
  // the selected route is solid on purpose: it is the one highlighted line, and its alternative is ALT_DASH
  const pairs = [];
  for (const [f, lane] of Object.entries(FAMILY_COLOR)) for (const [s, route] of Object.entries(SEGMENT_COLOR)) if (lane === route) pairs.push([f, s]);
  assert.ok(pairs.length > 0, 'a lane colour is a route colour (the pair the audit names); if it no longer is, this part is not needed');
  // a lane is solid, or ALT_DASH (a mixed lane, an overland arc); a route carries its pattern
  for (const [f, s] of pairs) {
    for (const [what, laneDash] of [['solid lane', null], ['mixed lane or overland arc', ALT_DASH]]) {
      const differs = isDashed(ROUTE_DASH[s]) && dashDistinct(laneDash ?? [1, 0], ROUTE_DASH[s]);
      assert.ok(differs, `a ${f} ${what} and a ${s} route are of one colour and not told apart`);
    }
  }
  // the lanes that are dashed are drawn with ALT_DASH: the layer of dashed features
  assert.match(byRel['map/modules/lanes.ts'], /isMixed \? \{ dash: true/, 'a mixed lane is a dashed feature');
  assert.match(byRel['map/modules/landflows.ts'], /dash: true/, 'an overland arc is a dashed feature');
  assert.doesNotMatch(byRel['map/modules/lanes.ts'] + byRel['map/modules/landflows.ts'], /\bpat:/, 'no lane carries a route pattern');
});

test('the routes are drawn with the module\'s patterns, and no other pattern is typed', () => {
  const routes = byRel['map/modules/routes.ts'];
  assert.match(routes, /\bpat\b[^\n]*knownSegmentOf|knownSegmentOf[^\n]*\bpat\b/, 'routes.ts sets pat from the segment of the class');
  assert.match(routes, /\.\.\.\(pat \? \{ pat \} : \{\}\)/, 'a route without a known class carries no pat');
  const ctl = byRel['map/controller.ts'];
  assert.match(ctl, /\bpat\?: Segment;/, 'LineFeatureProps documents pat');
  assert.match(ctl, /id: `\$\{src\}-pat`/, 'a layer of patterned routes');
  const pat = ctl.slice(ctl.indexOf('id: `${src}-pat`'), ctl.indexOf('id: `${src}-alt`'));
  assert.match(pat, /'line-cap': 'butt'/, 'the patterned routes have butt caps (round caps stretch every dash by the width)');
  assert.match(pat, /ROUTE_DASH|dashOf/, 'the layer takes its patterns from ROUTE_DASH');
  assert.match(ctl, /dashOf = \['match', \['get', 'pat'\], \.\.\.Object\.entries\(ROUTE_DASH\)/, 'dashOf is built from ROUTE_DASH');
  const alt = ctl.slice(ctl.indexOf('id: `${src}-alt`'), ctl.indexOf('id: hit'));
  assert.match(alt, /'line-dasharray': ALT_DASH/, 'the alternative layer uses ALT_DASH');
  assert.match(byRel['map/modules/infrastructure.ts'], /'line-dasharray': PIPELINE_DASH/, 'the pipelines use PIPELINE_DASH');
  assert.match(ctl, /filter: key === 'routes' \? \['all', notDashed, \['!', \['has', 'pat'\]\]\] : notDashed/, 'the solid line layer leaves the patterned routes to the other layer');
  // a scan: every 'line-dasharray' of the sources names a constant of the module (or the one built from it), never an array
  for (const f of files) {
    for (const m of f.text.matchAll(/'line-dasharray':\s*([^,}\n]+)/g)) {
      assert.match(m[1].trim(), /^(ALT_DASH|PIPELINE_DASH|dashOf)$/, `${f.rel} draws a dash pattern of its own (${m[1].trim()}): put it in DASH_VOCABULARY of lib/palette.ts, with a name, so that the test can tell it from the others`);
    }
  }
});

test('the legend and the two pages draw the route swatch from the module', () => {
  const sw = byRel['components/RouteSwatch.tsx'];
  assert.match(sw, /ROUTE_DASH\[segment\]/, 'RouteSwatch takes its dashes from ROUTE_DASH');
  assert.match(sw, /stroke-width=\{px\}/, 'the dashes are the pattern times the stroke width, as the map draws them');
  assert.match(sw, /aria-hidden="true"/, 'the swatch is decoration: the words beside it name the class');
  assert.match(sw, /stroke-linecap="butt"/);
  const legend = byRel['components/Legend.tsx'];
  assert.match(legend, /<RouteSwatch segment=\{s\} \/>/, 'the legend draws each class with RouteSwatch');
  assert.doesNotMatch(legend, /legend-swatch[^\n]*background:\s*SEGMENT_COLOR/, 'no plain coloured bar for a vessel class in the legend');
  assert.match(byRel['components/views/RouteView.tsx'], /<RouteSwatch segment=\{seg\}/, 'the route page shows the swatch');
  assert.match(byRel['components/views/VesselView.tsx'], /<RouteSwatch segment=\{v\.segment\}/, 'the vessel-class page shows the swatch');
  assert.doesNotMatch(byRel['components/ui.tsx'], /RouteSwatch/, 'ui.tsx is not edited for it');
});

// ---------------------------------------------------------------- the ship-type series of the port and passage charts

test('cues exist for charts: the Container series is dashed, with a pattern of positive numbers, and no other ship type is', () => {
  assert.deepEqual(Object.keys(PW_DASH), ['container'], 'the module holds a pattern for Container only');
  const d = PW_DASH.container;
  assert.ok(Array.isArray(d) && d.length > 0 && d.every((n) => typeof n === 'number' && Number.isFinite(n) && n > 0), 'a non-empty list of positive numbers');
  assert.notEqual(PW_COLORS.container, PW_COLORS.dry, 'the two series differ in colour as well, only slightly to some eyes: the dash is the second cue');
  assert.match(byRel['components/charts/pwChart.ts'], /export \{ PW_COLORS, PW_DASH \} from '..\/..\/lib\/palette'/, 'pwChart re-exports the pattern with the colours');
  // the passage chart: one object per series; only Container carries a dash
  const passage = byRel['components/views/ChokepointView.tsx'];
  const rows = passage.split('\n').filter((l) => /^\s*\{ label: '(Tanker|Dry bulk|Container|Other)', values:/.test(l));
  assert.equal(rows.length, 4, 'the four series of the passage chart');
  for (const r of rows) {
    if (/label: 'Container'/.test(r)) assert.match(r, /dash: PW_DASH\.container\b/, 'the Container series of the passage chart has the dash');
    else assert.doesNotMatch(r, /\bdash\b/, `no dash on ${r.trim().slice(0, 30)}`);
  }
  // the port chart: one map over the ship types, the dash is added for container only
  const port = byRel['components/views/PortTrafficSection.tsx'];
  assert.match(port, /\.\.\.\(t === 'container' \? \{ dash: PW_DASH\.container \} : \{\}\)/, 'the Container series of the port chart has the dash');
  assert.equal((port.match(/\bdash\b/g) ?? []).length, 1, 'the port chart names dash once: for Container');
  for (const f of ['components/views/ChokepointView.tsx', 'components/views/PortTrafficSection.tsx']) assert.match(byRel[f], /import \{[^}]*\bPW_DASH\b[^}]*\} from '..\/charts\/pwChart'/, `${f} imports the pattern from the chart module`);
});

test('the chart draws a series\' dash on its line and in its readout, and leaves a series without one as it was', () => {
  const tc = byRel['components/charts/TimeChart.tsx'];
  assert.match(tc, /\n  dash\?: number\[\];/, 'TimeSeries documents dash');
  assert.match(tc, /\.\.\.\(s\.dash \? \{ dash: s\.dash \} : \{\}\),/, 'the uPlot series option is passed only when the series has a dash');
  assert.match(tc, /s\.dash \? \(\s*<svg class="tc-dash"[^>]*aria-hidden="true">\s*<line [^>]*stroke=\{s\.color\}[^>]*stroke-dasharray=\{s\.dash\.join\(' '\)\}/, 'the readout shows a line sample with the series\' colour and dash');
  assert.match(tc, /\) : \(\s*<i style=\{\{ background: s\.color \}\} \/>\s*\)\}/, 'the other series keep the dot');
  assert.match(fs.readFileSync(path.join(SRC, 'styles/timechart.css'), 'utf8'), /\.tc-item svg\.tc-dash \{/, 'the sample has its rule');
  // the sample shows a dash, a gap and the start of the next dash, and no more: the width of the css, of the viewBox and of the line are one number,
  // and it is narrow enough for the readout of the passage chart at 1440 px not to wrap to a third row (measured in a browser: 13 px holds, 14 px wraps)
  const css = fs.readFileSync(path.join(SRC, 'styles/timechart.css'), 'utf8');
  const width = Number(/\.tc-item svg\.tc-dash \{\s*width: (\d+)px;/.exec(css)?.[1]);
  assert.match(tc, new RegExp(`<svg class="tc-dash" viewBox="0 0 ${width} 4"`), 'the viewBox is as wide as the css');
  assert.match(tc, new RegExp(`<line x1="0" y1="2" x2="${width}" y2="2"`), 'the line is as long as the viewBox');
  const [dash, gap] = PW_DASH.container;
  assert.ok(width > dash + gap, 'the sample shows a dash, a gap and the start of the next dash');
  assert.ok(width < dash + gap + dash, 'and not the whole of the next dash');
  assert.ok(width <= 13, 'narrow enough for the readout of the passage chart to keep its two rows at 1440 px');
});

// ---------------------------------------------------------------- 8. the Nautical rules of the code palette

const mix = (a, b, w) => {
  const ch = (h, i) => parseInt(h.slice(i, i + 2), 16);
  return '#' + [1, 3, 5].map((i) => Math.round(ch(a, i) * w + ch(b, i) * (1 - w)).toString(16).padStart(2, '0')).join('');
};

test('ink: every ink reaches 4.5:1 on the panel, on white and on its own 12 percent tint', () => {
  const LINE_OF = { energy: HUES.amber, metals: HUES.lavender, softs: HUES.green, freight: HUES.cyan, chokepoint: HUES.red, alert: HUES.orange, positive: HUES.mint, violet: HUES.violet, teal: HUES.teal, grey: HUES.grey };
  assert.deepEqual(Object.keys(INK).sort(), Object.keys(LINE_OF).sort(), 'an ink for each hue');
  for (const [k, ink] of Object.entries(INK)) {
    for (const [ground, name] of [[UI.panel, 'the panel'], [UI.white, 'white'], [mix(LINE_OF[k], UI.panel, 0.12), 'its tint over the panel'], [mix(LINE_OF[k], UI.white, 0.12), 'its tint over white']]) {
      assert.ok(contrast(ink, ground) >= 4.5, `INK.${k} ${ink} on ${name} is ${contrast(ink, ground).toFixed(2)}:1, under 4.5:1`);
    }
  }
  // inkOf: every colour that a view may set as text has an ink that reaches the floor (a line colour that is not its own ink fails here when its entry is missing)
  const all = new Set([...Object.values(FAMILY_COLOR), ...Object.values(SEGMENT_COLOR), ...Object.values(EVENT_COLOR), ...Object.values(PW_COLORS), ...PRICE_PALETTE]);
  for (const line of all) {
    const ink = inkOf(line);
    for (const [ground, name] of [[UI.panel, 'the panel'], [UI.white, 'white'], [mix(line, UI.panel, 0.12), 'its tint over the panel']]) {
      assert.ok(contrast(ink, ground) >= 4.5, `inkOf(${line}) = ${ink} on ${name} is ${contrast(ink, ground).toFixed(2)}:1, under 4.5:1`);
    }
  }
  assert.equal(inkOf(HUES.amber), INK.energy);
  assert.equal(inkOf(HUES.amber.toUpperCase()), INK.energy, 'the table is keyed by lower-case hex and read in lower case');
  assert.equal(inkOf('var(--ink-2)'), 'var(--ink-2)', 'an unknown colour is returned unchanged');
  assert.ok(contrast(inkOf(NEUTRAL_LINE), UI.panel) >= 4.5, 'the neutral line is its own ink');
  assert.ok(contrast(UI.accent, UI.panel) >= 4.5 && contrast(UI.accent, UI.white) >= 4.5, 'the accent reaches 4.5:1 as text on the panel and on white');
});

test('on navy: every ON_NAVY colour reaches 4.5:1 on the navy disc, and the disc of the icon is the navy', () => {
  for (const [k, v] of Object.entries(ON_NAVY)) assert.ok(contrast(v, UI.navy) >= 4.5, `ON_NAVY.${k} ${v} on ${UI.navy} is ${contrast(v, UI.navy).toFixed(2)}:1, under 4.5:1`);
  assert.equal(onNavyOf(HUES.amber), ON_NAVY.energy);
  assert.equal(onNavyOf(HUES.cyan), ON_NAVY.freight);
  assert.equal(onNavyOf(HUES.mint), ON_NAVY.neutral, 'the mint has no on-navy variant');
  assert.equal(onNavyOf('#123456'), ON_NAVY.neutral, 'an unknown colour gives the neutral');
  assert.match(byRel['components/ui.tsx'], /fill="\$\{UI\.navy\}"/, 'the disc of infraSvg is the navy of the module');
});

test('the bead is darker than its line by 1.7:1 and 6.5:1 from the ground', () => {
  for (const c of [...Object.values(FAMILY_COLOR), ...Object.values(SEGMENT_COLOR), NEUTRAL_LINE]) {
    const b = beadOf(c);
    assert.match(b, /^#[0-9a-f]{6}$/);
    assert.ok(contrast(b, c) >= 1.7, `the bead ${b} on its line ${c} is ${contrast(b, c).toFixed(2)}:1, under 1.7:1`);
    assert.ok(contrast(b, C.ocean) >= 6.5, `the bead ${b} on the ocean is ${contrast(b, C.ocean).toFixed(2)}:1, under 6.5:1`);
  }
  assert.equal(beadOf(HUES.amber), '#51402d', 'sixty percent of the navy over the line, in sRGB');
  assert.equal(beadOf(HUES.amber), beadOf(HUES.amber), 'memoised');
});

test('the status badge ink reaches 3:1 on every status fill, and the decoration uses it', () => {
  assert.equal(BADGE_INK, '#ffffff');
  for (const [k, v] of Object.entries(STATUS_COLOR)) assert.ok(contrast(BADGE_INK, v) >= 3, `the badge ink on STATUS_COLOR.${k} ${v} is ${contrast(BADGE_INK, v).toFixed(2)}:1, under 3:1`);
  assert.match(byRel[PALETTE_FILE], /const ink = BADGE_INK;/, 'statusDecoration draws the badge in BADGE_INK, not in the ocean colour');
  // construction and planned may share a colour: the ring shape tells them apart (the test "cues exist for statuses"); nothing here asserts that they are equal
});
