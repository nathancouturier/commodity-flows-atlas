// The rules of the one light style ("Nautical") that the style sheets follow, held as tests.
//
//  1. the text rule: every ink reaches 4.5:1 on the grounds it is set on (tokens.css);
//  2. the no-literal rule: no colour literal in a style sheet but tokens.css;
//  3. the rules that follow from the style: no blur backdrop, no dark colour scheme, no inverting filter, no glow, no web face of the old
//     style, only the three type tokens, `color-mix` only where the drawers tint a family colour.
//
// Each rule is a function of text, and each has a fixture inside this file that it must refuse and one that it must accept, so that a rule
// that can never fail is not written. The rules then read the real files. Nothing is written, nothing is read but the style sheets.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { contrast } from './cvd.mjs';
import { readTokens } from './site-build.mjs';

const STYLES = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'src', 'styles');
const read = (f) => fs.readFileSync(path.join(STYLES, f), 'utf8');
const CSS_FILES = fs.readdirSync(STYLES).filter((f) => f.endsWith('.css')).sort();
const SHEETS = CSS_FILES.filter((f) => f !== 'tokens.css');
const tokensCss = read('tokens.css');

// ---------------------------------------------------------------- reading CSS as text

/** The text without its comments; every newline stays, so a line number of the result is the line of the file. */
function stripComments(css) {
  return css.replace(/\/\*[\s\S]*?\*\//g, (c) => c.replace(/[^\n]/g, ' '));
}

/** The declarations of a style sheet as { prop, value, line }, comments and strings left out of the values. */
function declarations(css) {
  const clean = stripComments(css);
  const out = [];
  const re = /([a-zA-Z-]+)\s*:\s*([^;{}]+)(?=[;}])/g;
  for (let m; (m = re.exec(clean)); ) {
    const line = clean.slice(0, m.index).split('\n').length;
    out.push({ prop: m[1].toLowerCase(), value: m[2].trim(), line });
  }
  return out;
}

/** A value without what is not a colour even when it looks like one: strings, urls, and the variables that are read (`var(--navy)`). */
function bare(value) {
  let v = value.replace(/'[^']*'|"[^"]*"/g, ' ').replace(/url\([^)]*\)/g, ' ');
  for (let i = 0; i < 6 && /var\([^()]*\)/.test(v); i++) v = v.replace(/var\([^()]*\)/g, ' ');
  return v;
}

// ---------------------------------------------------------------- rule 1: the text rule

const INKS = ['--ink-0', '--ink-1', '--ink-2', '--accent', '--energy-ink', '--metals-ink', '--softs-ink', '--freight-ink', '--chokepoint-ink', '--alert-ink', '--positive-ink'];
const TOKEN_NAMES = [...new Set([...INKS, '--ink-3', '--ink-inverse', '--navy', '--panel-solid', '--panel-raised', '--land-0', '--ocean-0'])];
const HEX6 = /^#[0-9a-f]{6}$/i;

/** The failures of the text rule over a set of tokens (name -> value): a message each, naming the token, the ground and the figure. */
function textRuleFailures(t) {
  const fails = [];
  const need = (name, ground, min = 4.5) => {
    for (const n of [name, ground]) if (!HEX6.test(t[n] ?? '')) return fails.push(`${n} is not a six-digit hex (${t[n]})`);
    const c = contrast(t[name], t[ground]);
    if (c < min) fails.push(`${name} ${t[name]} on ${ground} ${t[ground]} is ${c.toFixed(2)}:1, under ${min}`);
  };
  for (const ink of INKS) for (const g of ['--panel-solid', '--panel-raised', '--land-0']) need(ink, g);
  // --ink-3 is never set on the sea (3.67:1) or on a pale land tint: the panel and white only
  need('--ink-3', '--panel-solid');
  need('--ink-3', '--panel-raised');
  for (const ink of ['--ink-0', '--ink-1', '--ink-2']) need(ink, '--ocean-0');
  need('--ink-inverse', '--navy');
  need('--ink-inverse', '--accent');
  return fails;
}

/** A set of tokens that passes (the values of the light style, typed here as a fixture of the rule). */
const GOOD = {
  '--ink-0': '#14264a', '--ink-1': '#2b3d62', '--ink-2': '#4a5b7c', '--ink-3': '#5d6d8a', '--accent': '#0f6b7a',
  '--energy-ink': '#985a02', '--metals-ink': '#3d5cc4', '--softs-ink': '#01793e', '--freight-ink': '#017387', '--chokepoint-ink': '#c4294e',
  '--alert-ink': '#b54209', '--positive-ink': '#027943', '--ink-inverse': '#ffffff', '--navy': '#14264a',
  '--panel-solid': '#fdfbf5', '--panel-raised': '#ffffff', '--land-0': '#f6efdf', '--ocean-0': '#c9dbe6',
};

test('text rule: the fixtures (an ink that is too pale, a value that is not a hex, a missing token) are refused, the good set is accepted', () => {
  assert.deepEqual(textRuleFailures(GOOD), []);
  const pale = textRuleFailures({ ...GOOD, '--energy-ink': '#c77700' });
  assert.ok(pale.some((m) => /--energy-ink #c77700 on --panel-solid .* under 4\.5/.test(m)), pale.join('; '));
  const rgba = textRuleFailures({ ...GOOD, '--accent': 'rgba(15, 107, 122, 0.9)' });
  assert.ok(rgba.some((m) => /--accent is not a six-digit hex/.test(m)), rgba.join('; '));
  const missing = { ...GOOD };
  delete missing['--ink-2'];
  assert.ok(textRuleFailures(missing).some((m) => /--ink-2 is not a six-digit hex/.test(m)));
  // --ink-3 on the sea is below 4.5 and is not asked; a pale --ink-3 on the panel is
  assert.ok(textRuleFailures({ ...GOOD, '--ink-3': '#8a97ae' }).some((m) => /--ink-3 .* on --panel-solid/.test(m)));
  // the white on the navy and on the accent
  assert.ok(textRuleFailures({ ...GOOD, '--navy': '#8899bb' }).some((m) => /--ink-inverse #ffffff on --navy/.test(m)));
});

test('text rule: every ink reaches 4.5:1 on the panel, on white and on the land; --ink-3 on the panel and on white; --ink-0 to --ink-2 on the sea; the white on the navy and on the accent', () => {
  const t = readTokens(tokensCss, TOKEN_NAMES);
  const fails = textRuleFailures(t);
  assert.deepEqual(fails, [], fails.join('\n'));
});

/** The alpha composite of an `rgba(r, g, b, a)` over a six-digit hex ground, as a hex. */
function over(rgba, ground) {
  const m = /^rgba\(\s*(\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\s*\)$/.exec(rgba.trim());
  if (!m) throw new Error(`not an rgba value: ${rgba}`);
  const a = Number(m[4]);
  const g = [1, 3, 5].map((i) => parseInt(ground.slice(i, i + 2), 16));
  const px = [m[1], m[2], m[3]].map((v, i) => Math.round(Number(v) * a + g[i] * (1 - a)));
  return `#${px.map((x) => x.toString(16).padStart(2, '0')).join('')}`;
}

test('text rule: the composite of a wash over a ground is computed (fixtures)', () => {
  assert.equal(over('rgba(0, 0, 0, 0.5)', '#ffffff'), '#808080');
  assert.equal(over('rgba(20, 38, 74, 0)', '#fdfbf5'), '#fdfbf5');
  assert.throws(() => over('#14264a', '#fdfbf5'));
});

test('text rule: --ink-3 on a hovered row (--fill-2 over the panel) stays at 4.5:1; a row inside a quiet tile takes --ink-2', () => {
  const t = readTokens(tokensCss, ['--ink-3', '--ink-2', '--fill-1', '--fill-2', '--panel-solid']);
  const hover = over(t['--fill-2'], t['--panel-solid']);
  const r = contrast(t['--ink-3'], hover);
  assert.ok(r >= 4.5, `--ink-3 ${t['--ink-3']} on --fill-2 over --panel-solid (${hover}) is ${r.toFixed(3)}:1, under 4.5: a hovered row with secondary text must take --ink-2`);
  // the fixture of the failing direction: a wash heavy enough to push --ink-3 under the floor
  assert.ok(contrast(t['--ink-3'], over('rgba(20, 38, 74, 0.3)', t['--panel-solid'])) < 4.5, 'a heavy wash is refused');
  // the quiet tile (--fill-1) with a hover (--fill-2) on it: --ink-2, which is far above the floor
  assert.ok(contrast(t['--ink-2'], over(t['--fill-2'], over(t['--fill-1'], t['--panel-solid']))) >= 4.5, '--ink-2 on a hovered quiet tile');
});

// ---------------------------------------------------------------- rule 2: no colour literal outside tokens.css

/** The CSS named colours (the standard list of 148 names). */
const NAMED = new Set(
  `aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood cadetblue chartreuse chocolate
  coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen
  darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue
  dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew
  hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow
  lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime
  limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen
  mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid
  palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown royalblue
  saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow springgreen steelblue tan teal thistle
  tomato turquoise violet wheat white whitesmoke yellow yellowgreen`.split(/\s+/),
);
const COLOUR_PROP = /^(color|background|background-color|background-image|border(-[a-z]+)*|outline(-[a-z]+)*|fill|stroke|box-shadow|text-shadow|caret-color|accent-color|text-decoration-color|column-rule-color)$/;
const COLOUR_FN = /\b(rgb|rgba|hsl|hsla|hwb|lab|lch|oklab|oklch)\(/;

/** The colour literals of a style sheet: { line, text }. A hex, a colour function, or a CSS colour name in a colour property. */
function literals(css) {
  const out = [];
  for (const d of declarations(css)) {
    const v = bare(d.value);
    if (/#[0-9a-fA-F]{3,8}\b/.test(v)) out.push({ line: d.line, text: `${d.prop}: ${d.value}` });
    else if (COLOUR_FN.test(v)) out.push({ line: d.line, text: `${d.prop}: ${d.value}` });
    else if (COLOUR_PROP.test(d.prop) && (v.match(/[a-zA-Z]+/g) ?? []).some((w) => NAMED.has(w.toLowerCase()))) out.push({ line: d.line, text: `${d.prop}: ${d.value}` });
  }
  return out;
}

/** The allowance of literals by file, `{ 'file.css': { count, reason } }`: it starts empty and is counted in both directions. */
const ALLOWED = {};

test('no-literal rule: fixtures (a hex, a function, a name) are refused; tokens, transparent, currentColor, a comment, a string and a url are accepted', () => {
  const bad = [
    'a { color: #fff; }',
    'a { color: #14264a; }',
    'a { background: rgba(0, 0, 0, 0.5); }',
    'a { border: 1px solid hsl(200 50% 50%); }',
    'a { color: oklch(60% 0.1 200); }',
    'a { color: white; }',
    'a { border-top: 1px solid Navy; }',
    'a { box-shadow: 0 1px 2px black; }',
    'a { fill: red }',
  ];
  for (const css of bad) assert.equal(literals(css).length, 1, `refused: ${css}`);
  const good = [
    'a { color: var(--ink-0); background: transparent; border: 1px solid currentColor; }',
    'a { color: inherit; fill: currentColor; stroke: none; outline: none; }',
    '/* a { color: #fff; } */ a { color: var(--navy); }',
    "a::after { content: '#fff'; background: url(data:image/svg+xml,%23fff); }",
    'a { background: color-mix(in srgb, var(--c) 10%, transparent); }',
    'a { border-color: var(--navy, var(--ink-0)); }',
    '#intro { margin: 0; } .white { margin: 0; }',
    'a:hover { color: var(--ink-0); }',
  ];
  for (const css of good) assert.deepEqual(literals(css), [], `accepted: ${css}`);
  // the line number is the line of the file, after a comment of several lines
  assert.equal(literals('/* one\ntwo */\na {\n  color: #fff;\n}')[0].line, 4);
});

test('no-literal rule: no style sheet but tokens.css holds a colour literal (or the count of ALLOWED, in both directions)', () => {
  for (const f of Object.keys(ALLOWED)) assert.ok(SHEETS.includes(f), `ALLOWED names ${f}, which is not a style sheet of web/src/styles`);
  const problems = [];
  for (const f of SHEETS) {
    const found = literals(read(f));
    const allowed = ALLOWED[f]?.count ?? 0;
    if (ALLOWED[f]) assert.ok(ALLOWED[f].reason, `${f}: an allowance carries its reason`);
    if (found.length > allowed) problems.push(`${f} holds ${found.length} colour literal(s), ${allowed} allowed:\n${found.map((x) => `  ${f}:${x.line}  ${x.text}`).join('\n')}`);
    else if (found.length < allowed) problems.push(`${f} holds ${found.length} colour literal(s) and ${allowed} are allowed: lower the allowance`);
  }
  assert.deepEqual(problems, [], problems.join('\n'));
});

// ---------------------------------------------------------------- rule 3: what follows from the style

/** Splits on the commas that are outside parentheses. */
function splitTop(v) {
  const parts = [];
  let depth = 0;
  let cur = '';
  for (const ch of v) {
    if (ch === '(') depth++;
    if (ch === ')') depth--;
    if (ch === ',' && depth === 0) {
      parts.push(cur);
      cur = '';
    } else cur += ch;
  }
  parts.push(cur);
  return parts.map((p) => p.trim()).filter(Boolean);
}

/** True when one shadow is a glow: the offsets x and y are both 0 and the blur is above 0. (`inset` and the colour are skipped.) */
function isGlow(shadow) {
  const s = shadow.replace(/\b(rgba?|hsla?|color-mix|var)\([^()]*(\([^()]*\)[^()]*)*\)/g, ' ').replace(/\binset\b/g, ' ');
  const lengths = (s.match(/-?\d*\.?\d+(?:px|em|rem)?/g) ?? []).filter((x) => x !== '');
  const [x, y, blur] = lengths.map((l) => parseFloat(l));
  return x === 0 && y === 0 && (blur ?? 0) > 0;
}

/** The glows of the `box-shadow` declarations of a style sheet: { line, text }. */
function glows(css) {
  return declarations(css)
    .filter((d) => d.prop === 'box-shadow')
    .filter((d) => splitTop(d.value).some(isGlow))
    .map((d) => ({ line: d.line, text: d.value }));
}

test('glow rule: fixtures (R3): a ring or an offset shadow passes, a blur with zero offsets fails, in any position of the list', () => {
  const passes = ['0 0 0 2px var(--accent)', 'inset 0 0 0 4px var(--ink-inverse)', '0 10px 28px -10px rgba(30, 50, 90, 0.35)', 'var(--shadow)', 'none', 'inset 2px 0 0 var(--accent)', '0 1px 2px var(--hairline-strong)', '0 0 0 1px var(--hairline), 0 2px 4px var(--c)'];
  const fails = ['0 0 8px var(--c)', '0 0 0 1px var(--hairline), 0 0 12px var(--accent)', 'inset 0 0 6px rgba(1, 2, 3, 0.4)', '0 0 1px var(--accent)', '0px 0px 4px red'];
  for (const v of passes) assert.deepEqual(glows(`a { box-shadow: ${v}; }`), [], `passes: ${v}`);
  for (const v of fails) assert.equal(glows(`a { box-shadow: ${v}; }`).length, 1, `fails: ${v}`);
});

/** The font families that a style sheet may name: the three type tokens, the inherited one, the UI token with its inherited fallback. */
const FONT_FAMILIES = new Set(['var(--font-ui)', 'var(--font-serif)', 'var(--font-num)', 'var(--font-ui, inherit)', 'inherit']);

/** Every rule that follows from the style, over one style sheet: the list of { rule, line, text }. */
function styleViolations(css) {
  const out = [];
  const clean = stripComments(css);
  const lineOf = (i) => clean.slice(0, i).split('\n').length;
  const find = (rule, re) => {
    for (let m; (m = re.exec(clean)); ) out.push({ rule, line: lineOf(m.index), text: m[0] });
  };
  find('no backdrop-filter (panels are opaque)', /backdrop-filter/g);
  find('no dark colour scheme', /color-scheme\s*:\s*dark/g);
  find('no inverting filter (the icons are dark already)', /\binvert\(/g);
  find('no IBM Plex (the face is gone)', /IBM Plex/gi);
  for (const d of declarations(css)) {
    if (d.prop === 'box-shadow' && splitTop(d.value).some(isGlow)) out.push({ rule: 'no glow (a box-shadow with zero offsets and a blur)', line: d.line, text: d.value });
    if (d.prop === 'font-family' && !FONT_FAMILIES.has(d.value.replace(/\s+/g, ' '))) out.push({ rule: 'a font-family is one of the type tokens', line: d.line, text: d.value });
  }
  return out;
}

/** `color-mix` is allowed in drawers.css only, on `var(--c)`, three times. Returns the violations of one file, and the number of allowed uses. */
function colorMixUses(file, css) {
  const clean = stripComments(css);
  const out = [];
  let allowed = 0;
  const re = /color-mix\([^;{}]*/g;
  for (let m; (m = re.exec(clean)); ) {
    const line = clean.slice(0, m.index).split('\n').length;
    const ok = file === 'drawers.css' && /^color-mix\(in srgb, var\(--c\) \d+%, transparent\)/.test(m[0]);
    if (ok) allowed++;
    else out.push({ line, text: m[0].trim() });
  }
  return { out, allowed };
}

test('style rules: fixtures, each refused (with the rule that refuses it) and its good twin accepted', () => {
  const refused = {
    'a { backdrop-filter: blur(8px); }': 'backdrop-filter',
    'a { -webkit-backdrop-filter: blur(8px); }': 'backdrop-filter',
    ':root { color-scheme: dark; }': 'dark colour scheme',
    'img { filter: invert(.85); }': 'inverting filter',
    'a { font-family: "IBM Plex Mono", monospace; }': 'IBM Plex',
    'a { font-family: system-ui; }': 'font-family',
    'a { font-family: ui-monospace, Menlo, monospace; }': 'font-family',
    'a { box-shadow: 0 0 10px var(--c); }': 'glow',
  };
  for (const [css, rule] of Object.entries(refused)) {
    const v = styleViolations(css);
    assert.ok(v.some((x) => x.rule.includes(rule)), `refused (${rule}): ${css}: ${JSON.stringify(v)}`);
  }
  const accepted = [
    ':root { color-scheme: light; }',
    'a { font-family: var(--font-ui); } b { font-family: var(--font-serif); } c { font-family: var(--font-num); } d { font-family: inherit; } e { font-family: var(--font-ui, inherit); }',
    'a { box-shadow: 0 0 0 2px var(--accent); filter: none; }',
    '/* backdrop-filter, IBM Plex and invert(1) in a comment */ a { color: var(--ink-0); }',
  ];
  for (const css of accepted) assert.deepEqual(styleViolations(css), [], `accepted: ${css}`);
  // color-mix: three on var(--c) in drawers.css are allowed; any other use, or another file, is refused with its line
  const mix = 'a {\n  border-color: color-mix(in srgb, var(--c) 55%, transparent);\n}';
  assert.deepEqual(colorMixUses('drawers.css', mix).out, []);
  assert.equal(colorMixUses('drawers.css', mix).allowed, 1);
  assert.deepEqual(colorMixUses('views.css', mix).out.map((x) => x.line), [2]);
  assert.equal(colorMixUses('drawers.css', 'a { color: color-mix(in srgb, var(--accent) 50%, white); }').out.length, 1);
  assert.equal(colorMixUses('drawers.css', '/* color-mix(in srgb, red, blue) */ a { color: var(--ink-0); }').out.length, 0);
});

test('style rules: no style sheet blurs a backdrop, schemes dark, inverts, glows, names the old face or sets a font that is not a type token', () => {
  const problems = [];
  for (const f of CSS_FILES) for (const v of styleViolations(read(f))) problems.push(`${f}:${v.line}  ${v.rule}  (${v.text})`);
  assert.deepEqual(problems, [], problems.join('\n'));
});

test('style rules: tokens.css is light (a colour scheme of light, a shadow that is no glow) and its type tokens name the serif and the sans', () => {
  assert.match(tokensCss, /color-scheme:\s*light;/);
  const shadow = declarations(tokensCss).find((d) => d.prop === '--shadow');
  assert.ok(shadow, 'tokens.css holds --shadow');
  assert.ok(!splitTop(shadow.value).some(isGlow), '--shadow is no glow');
  const t = readTokens(tokensCss, ['--font-ui', '--font-serif', '--font-num']);
  assert.match(t['--font-ui'], /^'Inter Tight Variable'/);
  assert.match(t['--font-serif'], /^'Source Serif 4 Variable'/);
  assert.doesNotMatch(tokensCss, /IBM Plex/);
});

test('style rules: color-mix stands in drawers.css only, on var(--c), exactly three times', () => {
  const problems = [];
  let allowedUses = 0;
  for (const f of SHEETS) {
    const r = colorMixUses(f, read(f));
    allowedUses += r.allowed;
    for (const x of r.out) problems.push(`${f}:${x.line}  color-mix is allowed in drawers.css on var(--c) only (${x.text})`);
  }
  assert.deepEqual(problems, [], problems.join('\n'));
  assert.equal(allowedUses, 3, 'drawers.css holds color-mix on var(--c) exactly three times');
});
