// The files around the app that cannot read the tokens (the root document's first paint, the manifest, the page for a missing address,
// the favicon, the PNG icons and the share image) are held to them here, so that a hand edit cannot drift:
//
//  1. the colours of these files are those of tokens.css and of the brand mark of lib/palette.ts;
//  2. the first paint: a light colour scheme and the sea colour before the style sheet arrives;
//  3. the PNG files have the sizes that the manifest and the page declare, and a weight under their caps;
//  4. the icon script is a hand run: no test, no npm script and no workflow runs it.
//
// Every rule is a function of text (or of bytes) with a fixture inside this file that it must refuse and one that it must accept; the rules
// then read the real files. Nothing is written.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readTokens } from './site-build.mjs';
import { BRAND, UI } from '../src/lib/palette.ts';

const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const REPO = path.join(WEB, '..');
const read = (...p) => fs.readFileSync(path.join(WEB, ...p), 'utf8');

const TOKEN_NAMES = ['--ocean-0', '--land-0', '--ink-0', '--ink-1', '--accent', '--accent-soft'];
const tokens = readTokens(read('src', 'styles', 'tokens.css'), TOKEN_NAMES);

// ---------------------------------------------------------------- reading the files as text

const hex = (v) => (v ?? '').trim().toLowerCase();
/** `rgba(15, 107, 122, 0.12)` with its spaces taken out, for a comparison. */
const squash = (v) => (v ?? '').replace(/\s+/g, '').toLowerCase();

/** The body of the first rule whose selector list is exactly `selector` (spaces collapsed) in a style text. */
function rule(css, selector) {
  const norm = (x) => x.replace(/\s+/g, ' ').replace(/\s*,\s*/g, ', ').trim();
  for (const chunk of css.split('}')) {
    const i = chunk.indexOf('{');
    if (i >= 0 && norm(chunk.slice(0, i)) === norm(selector)) return chunk.slice(i + 1);
  }
  return '';
}
/** The value of a property in the body of a rule. */
function prop(body, name) {
  const m = new RegExp(`(?:^|[;\\s])${name}\\s*:\\s*([^;]+)`).exec(body);
  return m ? m[1].trim() : undefined;
}
/** The value of an attribute of the first tag that has the given text in it. */
function attrOf(html, tagPattern, attr) {
  const m = new RegExp(`<${tagPattern}[^>]*>`).exec(html);
  if (!m) return undefined;
  const a = new RegExp(`${attr}="([^"]*)"`).exec(m[0]);
  return a ? a[1] : undefined;
}
const styleOf = (html) => (/<style>([\s\S]*?)<\/style>/.exec(html) ?? [])[1] ?? '';

// ---------------------------------------------------------------- rule 1: the colours of the shell files

/**
 * The failures of the colours of the root document, the manifest, the page for a missing address and the favicon, against `t` (the tokens)
 * and `brand`/`ui` (the palette module): a message each.
 */
function colourFailures({ t, brand, ui, index, manifest, notFound, favicon }) {
  const f = [];
  const eq = (what, got, want) => {
    if (hex(got) !== hex(want)) f.push(`${what} is ${got}, the token says ${want}`);
  };
  eq('index.html theme-color', attrOf(index, 'meta name="theme-color"', 'content'), t['--ocean-0']);
  eq('manifest background_color', manifest.background_color, t['--ocean-0']);
  eq('manifest theme_color', manifest.theme_color, t['--ocean-0']);
  eq('index.html inline html background', /html\{background:([^;}]+)\}/.exec(styleOf(index))?.[1], t['--ocean-0']);

  const css = styleOf(notFound);
  eq('404.html theme-color', attrOf(notFound, 'meta name="theme-color"', 'content'), t['--land-0']);
  eq('404.html body background', prop(rule(css, 'body'), 'background'), t['--land-0']);
  eq('404.html body colour', prop(rule(css, 'body'), 'color'), t['--ink-0']);
  eq('404.html p colour', prop(rule(css, 'p'), 'color'), t['--ink-1']);
  eq('404.html link colour', prop(rule(css, 'a'), 'color'), t['--accent']);
  eq('404.html link border', (prop(rule(css, 'a'), 'border') ?? '').split(/\s+/).pop(), t['--accent']);
  const hover = prop(rule(css, 'a:hover, a:focus-visible'), 'background');
  if (squash(hover) !== squash(t['--accent-soft'])) f.push(`404.html link hover is ${hover}, the token --accent-soft says ${t['--accent-soft']}`);

  // the mark, in the order it is drawn in: the west leg, the east leg, the arc, the head, the pin. The favicon has its light edge under them
  const coloursOf = (svg) => [...svg.matchAll(/<(?:path|circle|g)\b[^>]*?\b(?:stroke|fill)="(#[0-9a-fA-F]{6})"/g)].map((m) => m[1]);
  const mark = (what, [west, east, arc, head, pin]) => {
    eq(`${what} west leg`, west, brand.leg);
    eq(`${what} east leg`, east, brand.leg);
    eq(`${what} arc`, arc, brand.arc);
    eq(`${what} head`, head, brand.leg);
    eq(`${what} pin`, pin, brand.pin);
  };
  mark('404.html logo', coloursOf(/<svg[\s\S]*?<\/svg>/.exec(notFound)?.[0] ?? ''));
  const [, inside, line] = /<g fill="([^"]+)" stroke="([^"]+)"/.exec(favicon) ?? [];
  eq('favicon edge', inside, ui.panel);
  eq('favicon edge line', line, ui.panel);
  mark('favicon', coloursOf(favicon).slice(1));
  return f;
}

/** A set of small files that agree with the fixture tokens below (typed here for the rule's two directions). */
const FT = { '--ocean-0': '#c9dbe6', '--land-0': '#f6efdf', '--ink-0': '#14264a', '--ink-1': '#2b3d62', '--accent': '#0f6b7a', '--accent-soft': 'rgba(15, 107, 122, 0.12)' };
const FB = { leg: '#14264a', arc: '#0a8fa8', pin: '#f0a53a' };
const FU = { panel: '#fdfbf5' };
const F_INDEX = '<meta name="theme-color" content="#c9dbe6" />\n<style>html{background:#c9dbe6}</style>';
const F_MANIFEST = { background_color: '#c9dbe6', theme_color: '#c9dbe6' };
const F_MARK = '<svg><path class="west" fill="#14264a"/><path class="east" fill="#14264a"/><path class="arc" fill="none" stroke="#0a8fa8"/><circle class="head" fill="#14264a"/><circle class="pin" fill="#f0a53a"/></svg>';
const F_404 = `<meta name="theme-color" content="#f6efdf" />
<style>
  body { background: #f6efdf; color: #14264a; }
  p { color: #2b3d62; }
  a { border: 1px solid #0f6b7a; color: #0f6b7a; }
  a:hover,
  a:focus-visible { background: rgba(15, 107, 122, 0.12); }
</style>
${F_MARK}`;
const F_FAVICON = F_MARK.replace('<svg>', '<svg><g fill="#fdfbf5" stroke="#fdfbf5"><path d=""/></g>');
const fixture = (over = {}) => ({ t: FT, brand: FB, ui: FU, index: F_INDEX, manifest: F_MANIFEST, notFound: F_404, favicon: F_FAVICON, ...over });

test('shell colours: fixtures (each file drifted from the token or the brand) are refused, the agreeing set is accepted', () => {
  assert.deepEqual(colourFailures(fixture()), []);
  const refused = {
    'index.html theme-color': { index: F_INDEX.replace('content="#c9dbe6"', 'content="#05080d"') },
    'index.html inline html background': { index: F_INDEX.replace('html{background:#c9dbe6}', 'html{background:#ffffff}') },
    'manifest background_color': { manifest: { ...F_MANIFEST, background_color: '#04070c' } },
    'manifest theme_color': { manifest: { ...F_MANIFEST, theme_color: '#05080d' } },
    '404.html theme-color': { notFound: F_404.replace('content="#f6efdf"', 'content="#05080d"') },
    '404.html body background': { notFound: F_404.replace('background: #f6efdf', 'background: #04070c') },
    '404.html body colour': { notFound: F_404.replace('color: #14264a', 'color: #eef3f8') },
    '404.html p colour': { notFound: F_404.replace('p { color: #2b3d62', 'p { color: #b9c4d0') },
    '404.html link colour': { notFound: F_404.replace('color: #0f6b7a', 'color: #3ee6ff') },
    '404.html link border': { notFound: F_404.replace('1px solid #0f6b7a', '1px solid #3ee6ff') },
    '404.html link hover': { notFound: F_404.replace('rgba(15, 107, 122, 0.12)', 'rgba(62, 230, 255, 0.14)') },
    '404.html logo west leg': { notFound: F_404.replace('west" fill="#14264a"', 'west" fill="#2a3a4f"') },
    '404.html logo east leg': { notFound: F_404.replace('east" fill="#14264a"', 'east" fill="#2a3a4f"') },
    '404.html logo arc': { notFound: F_404.replace('stroke="#0a8fa8"', 'stroke="#3ee6ff"') },
    '404.html logo head': { notFound: F_404.replace('head" fill="#14264a"', 'head" fill="#2a3a4f"') },
    '404.html logo pin': { notFound: F_404.replace('fill="#f0a53a"', 'fill="#c77700"') },
    'favicon edge': { favicon: F_FAVICON.replace('fill="#fdfbf5"', 'fill="#05080d"') },
    'favicon edge line': { favicon: F_FAVICON.replace('stroke="#fdfbf5"', 'stroke="#05080d"') },
    'favicon west leg': { favicon: F_FAVICON.replace('west" fill="#14264a"', 'west" fill="#2a3a4f"') },
    'favicon east leg': { favicon: F_FAVICON.replace('east" fill="#14264a"', 'east" fill="#2a3a4f"') },
    'favicon arc': { favicon: F_FAVICON.replace('stroke="#0a8fa8"', 'stroke="#3ee6ff"') },
    'favicon head': { favicon: F_FAVICON.replace('head" fill="#14264a"', 'head" fill="#2a3a4f"') },
    'favicon pin': { favicon: F_FAVICON.replace('fill="#f0a53a"', 'fill="#c77700"') },
  };
  for (const [what, over] of Object.entries(refused)) {
    const f = colourFailures(fixture(over));
    assert.ok(f.some((m) => m.startsWith(what)), `refused (${what}): ${JSON.stringify(f)}`);
  }
  // a missing file part is a failure, not a pass on nothing
  assert.ok(colourFailures(fixture({ notFound: '' })).length >= 6);
});

test('the shell files hold the colours of the tokens and of the brand mark', () => {
  const f = colourFailures({
    t: tokens,
    brand: BRAND,
    ui: UI,
    index: read('index.html'),
    manifest: JSON.parse(read('public', 'manifest.webmanifest')),
    notFound: read('public', '404.html'),
    favicon: read('public', 'favicon.svg'),
  });
  assert.deepEqual(f, [], f.join('\n'));
});

// ---------------------------------------------------------------- rule 2: the first paint

/** The failures of the first paint of a root document: a light colour scheme, one inline background, in its place in the head. */
function firstPaintFailures(index, ocean) {
  const f = [];
  if (!/<meta name="color-scheme" content="light"/.test(index)) f.push('index.html holds no <meta name="color-scheme" content="light">');
  const styles = index.match(/<style>html\{background:[^;}]+\}<\/style>/g) ?? [];
  if (styles.length !== 1) f.push(`index.html holds ${styles.length} inline <style>html{background:...}</style>, one is wanted`);
  else if (styles[0] !== `<style>html{background:${ocean}}</style>`) f.push(`the inline background is ${styles[0]}, the sea colour of the tokens is ${ocean}`);
  const at = index.indexOf(styles[0] ?? '\0');
  const title = index.indexOf('</title>');
  const icon = index.indexOf('<link rel="icon"');
  if (!(title >= 0 && at > title && icon > at)) f.push('the inline background stands after the </title> line and before the first <link rel="icon"');
  return f;
}
const F_HEAD = '<meta name="color-scheme" content="light" />\n<title>T</title>\n<style>html{background:#c9dbe6}</style>\n<link rel="icon" href="./favicon.svg" />';

test('first paint: fixtures are refused (no scheme, a dark scheme, no style, two styles, another colour, a wrong place), the good head is accepted', () => {
  assert.deepEqual(firstPaintFailures(F_HEAD, '#c9dbe6'), []);
  const refused = {
    'color-scheme': F_HEAD.replace('<meta name="color-scheme" content="light" />\n', ''),
    'color-scheme ': F_HEAD.replace('content="light"', 'content="dark"'),
    'holds 0': F_HEAD.replace('<style>html{background:#c9dbe6}</style>\n', ''),
    'holds 2': F_HEAD + '\n<style>html{background:#c9dbe6}</style>',
    'inline background is': F_HEAD.replace('#c9dbe6}', '#ffffff}'),
    'stands after': F_HEAD.replace('<style>html{background:#c9dbe6}</style>\n<link rel="icon" href="./favicon.svg" />', '<link rel="icon" href="./favicon.svg" />\n<style>html{background:#c9dbe6}</style>'),
  };
  for (const [what, html] of Object.entries(refused)) {
    const f = firstPaintFailures(html, '#c9dbe6');
    assert.ok(f.some((m) => m.includes(what.trim())), `refused (${what}): ${JSON.stringify(f)}`);
  }
});

test('the first paint: index.html is light and paints the sea before the style sheet arrives; the page for a missing address and the pages hold no dark scheme', () => {
  const f = firstPaintFailures(read('index.html'), tokens['--ocean-0']);
  assert.deepEqual(f, [], f.join('\n'));
  assert.doesNotMatch(read('public', '404.html'), /dark/i, '404.html holds no word dark');
  // the static pages' style sheet is written by scripts/pages.mjs (renderCss): it says light and no dark
  const pages = read('scripts', 'pages.mjs');
  assert.match(pages, /:root\{color-scheme:light\}/, 'the static pages declare a light colour scheme');
  assert.doesNotMatch(pages, /dark/i, 'pages.mjs holds no word dark');
});

// ---------------------------------------------------------------- rule 3: the PNG files

/** Width and height of a PNG from its header (the signature, then the IHDR chunk: width at byte 16, height at byte 20); null if it is no PNG. */
function pngSize(buf) {
  const SIG = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  if (buf.length < 24 || !buf.subarray(0, 8).equals(SIG) || buf.subarray(12, 16).toString('latin1') !== 'IHDR') return null;
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}
/** A header-only buffer that pngSize reads (a fixture: the bytes of a real file are never needed for the rule). */
function fakePng(w, h) {
  const b = Buffer.alloc(24);
  Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]).copy(b);
  b.write('IHDR', 12, 'latin1');
  b.writeUInt32BE(w, 16);
  b.writeUInt32BE(h, 20);
  return b;
}

const SMALL = { 'favicon-32.png': [32, 32], 'apple-touch-icon.png': [180, 180], 'icon-192.png': [192, 192], 'icon-512.png': [512, 512], 'icon-maskable-512.png': [512, 512] };
const SMALL_CAP = 120000;
const OG_CAP = 1000000;

/**
 * The failures of the icons: `files` maps a name to its bytes (or undefined when it does not exist); `manifest` and `index` are the
 * declarations the sizes are held to.
 */
function iconFailures({ files, manifest, index }) {
  const f = [];
  const size = (name) => (files[name] ? pngSize(files[name]) : undefined);
  for (const [name, [w, h]] of Object.entries(SMALL)) {
    const s = size(name);
    if (!files[name]) f.push(`${name} does not exist`);
    else if (!s) f.push(`${name} is no PNG file`);
    else if (s.w !== w || s.h !== h) f.push(`${name} is ${s.w}x${s.h}, ${w}x${h} is wanted`);
  }
  const og = size('og.png');
  const ow = Number(attrOf(index, 'meta property="og:image:width"', 'content'));
  const oh = Number(attrOf(index, 'meta property="og:image:height"', 'content'));
  if (ow !== 1200 || oh !== 630) f.push(`index.html declares the share image as ${ow}x${oh}, 1200x630 is wanted`);
  if (!files['og.png']) f.push('og.png does not exist');
  else if (!og) f.push('og.png is no PNG file');
  else if (og.w !== ow || og.h !== oh) f.push(`og.png is ${og.w}x${og.h}, index.html declares ${ow}x${oh}`);
  if (files['og.png'] && files['og.png'].length > OG_CAP) f.push(`og.png weighs ${files['og.png'].length} B, at most ${OG_CAP}`);
  const small = Object.keys(SMALL).reduce((n, k) => n + (files[k]?.length ?? 0), 0);
  if (small > SMALL_CAP) f.push(`the five small PNG files weigh ${small} B together, at most ${SMALL_CAP}`);
  for (const icon of manifest.icons ?? []) {
    if (!files[icon.src]) {
      f.push(`the manifest names ${icon.src}, which does not exist`);
      continue;
    }
    const m = /^(\d+)x(\d+)$/.exec(icon.sizes);
    const s = size(icon.src);
    if (m && s && (s.w !== Number(m[1]) || s.h !== Number(m[2]))) f.push(`the manifest says ${icon.src} is ${icon.sizes}, the file is ${s.w}x${s.h}`);
  }
  return f;
}

const F_FILES = () => ({
  'favicon-32.png': fakePng(32, 32), 'apple-touch-icon.png': fakePng(180, 180), 'icon-192.png': fakePng(192, 192), 'icon-512.png': fakePng(512, 512),
  'icon-maskable-512.png': fakePng(512, 512), 'og.png': fakePng(1200, 630), 'favicon.svg': Buffer.from('<svg/>'),
});
const F_IDX = '<meta property="og:image:width" content="1200" />\n<meta property="og:image:height" content="630" />';
const F_MAN = { icons: [{ src: 'icon-192.png', sizes: '192x192' }, { src: 'icon-512.png', sizes: '512x512' }, { src: 'icon-maskable-512.png', sizes: '512x512' }, { src: 'favicon.svg', sizes: 'any' }] };

test('the icons: fixtures are refused (a wrong size, a missing file, no PNG, a manifest that lies, too heavy) and the good set is accepted', () => {
  assert.deepEqual(iconFailures({ files: F_FILES(), manifest: F_MAN, index: F_IDX }), []);
  const refused = {
    'icon-192.png is 180x180': { files: { ...F_FILES(), 'icon-192.png': fakePng(180, 180) } },
    'apple-touch-icon.png does not exist': { files: { ...F_FILES(), 'apple-touch-icon.png': undefined } },
    'favicon-32.png is no PNG': { files: { ...F_FILES(), 'favicon-32.png': Buffer.from('GIF89a................') } },
    'og.png is 1000x500': { files: { ...F_FILES(), 'og.png': fakePng(1000, 500) } },
    'index.html declares the share image as 1200x600': { index: F_IDX.replace('630', '600') },
    'og.png weighs': { files: { ...F_FILES(), 'og.png': Buffer.concat([fakePng(1200, 630), Buffer.alloc(1000000)]) } },
    'the five small PNG files weigh': { files: { ...F_FILES(), 'icon-512.png': Buffer.concat([fakePng(512, 512), Buffer.alloc(120000)]) } },
    'the manifest names icon-big.png': { manifest: { icons: [{ src: 'icon-big.png', sizes: '512x512' }] } },
    'the manifest says icon-192.png is 512x512': { manifest: { icons: [{ src: 'icon-192.png', sizes: '512x512' }] } },
  };
  for (const [what, over] of Object.entries(refused)) {
    const f = iconFailures({ files: F_FILES(), manifest: F_MAN, index: F_IDX, ...over });
    assert.ok(f.some((m) => m.startsWith(what)), `refused (${what}): ${JSON.stringify(f)}`);
  }
  assert.deepEqual(pngSize(fakePng(7, 9)), { w: 7, h: 9 });
  assert.equal(pngSize(Buffer.alloc(30)), null);
});

test('the icons have the sizes that the manifest and the page declare, and weigh what the caps allow', () => {
  const files = {};
  for (const name of [...Object.keys(SMALL), 'og.png', 'favicon.svg']) {
    const p = path.join(WEB, 'public', name);
    if (fs.existsSync(p)) files[name] = fs.readFileSync(p);
  }
  const f = iconFailures({ files, manifest: JSON.parse(read('public', 'manifest.webmanifest')), index: read('index.html') });
  assert.deepEqual(f, [], f.join('\n'));
});

// ---------------------------------------------------------------- rule 4: the icon script is a hand run

/** The failures of the way the icon script is kept: it exists, no test and no script or workflow names it, and it takes its colours from the palette. */
function handRunFailures({ file, exists, scripts, workflows, source }) {
  const f = [];
  if (!exists) return ['make-icons.mjs does not exist'];
  if (/\.test\.mjs$/.test(file)) f.push('the icon script is named like a test, so npm test would run it');
  for (const [n, cmd] of Object.entries(scripts)) if (/make-icons/.test(cmd)) f.push(`the npm script "${n}" runs the icon script`);
  for (const [n, text] of Object.entries(workflows)) if (/make-icons/.test(text)) f.push(`the workflow ${n} names the icon script`);
  if (!/import\s*\{[^}]*\bBRAND\b[^}]*\}\s*from\s*'\.\.\/src\/lib\/palette\.ts'/.test(source)) f.push("the icon script does not import BRAND from '../src/lib/palette.ts'");
  return f;
}

test('the icon script is a hand run: fixtures are refused (a test name, an npm script, a workflow, a typed colour), the good setting is accepted', () => {
  const good = { file: 'make-icons.mjs', exists: true, scripts: { build: 'vite build', test: 'node --test scripts/*.test.mjs' }, workflows: { 'ci.yml': 'run: npm test' }, source: "import { BRAND, UI } from '../src/lib/palette.ts';" };
  assert.deepEqual(handRunFailures(good), []);
  const refused = {
    'does not exist': { exists: false },
    'named like a test': { file: 'make-icons.test.mjs' },
    'npm script "icons"': { scripts: { ...good.scripts, icons: 'node scripts/make-icons.mjs' } },
    'workflow deploy.yml': { workflows: { ...good.workflows, 'deploy.yml': 'run: node web/scripts/make-icons.mjs' } },
    'does not import BRAND': { source: "const BRAND = { leg: '#14264a' };" },
  };
  for (const [what, over] of Object.entries(refused)) {
    const f = handRunFailures({ ...good, ...over });
    assert.ok(f.some((m) => m.includes(what)), `refused (${what}): ${JSON.stringify(f)}`);
  }
});

test('the icon script is a hand run: it exists, no test is named like it, no npm script or workflow names it, and it imports BRAND from the palette', () => {
  const file = path.join(WEB, 'scripts', 'make-icons.mjs');
  const wfDir = path.join(REPO, '.github', 'workflows');
  const workflows = {};
  for (const n of fs.existsSync(wfDir) ? fs.readdirSync(wfDir) : []) workflows[n] = fs.readFileSync(path.join(wfDir, n), 'utf8');
  assert.ok(Object.keys(workflows).length > 0, 'the workflows are found (a rule that reads nothing proves nothing)');
  const f = handRunFailures({
    file: path.basename(file),
    exists: fs.existsSync(file),
    scripts: JSON.parse(read('package.json')).scripts,
    workflows,
    source: fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '',
  });
  assert.deepEqual(f, [], f.join('\n'));
});
