/**
 * What the document says before the script runs (scripts/site-build.mjs): the block is written from the page's own files, in the default form it is
 * inside <noscript> and never a visible element, in the other form it is an element under the app that the app's first paint removes, the
 * links are escaped, the build never fails for it, and the same inputs give the same bytes.
 *
 *     node web/scripts/site-build.test.mjs
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  INTRO_WHILE_LOADING,
  MARKER,
  TOKEN_NAMES,
  applyIntro,
  applyNotFound,
  canonicalOf,
  introBlock,
  noticeText,
  readTokens,
  siteBuild,
  siteName,
} from './site-build.mjs';
import { INTRO } from '../src/lib/intro.ts';
import { AUTHOR } from '../src/lib/links.ts';
import { contrast } from './cvd.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.resolve(here, rel), 'utf8');
const source = read('../index.html');
const css = read('../src/styles/tokens.css');
const tokens = readTokens(css, TOKEN_NAMES);
const name = siteName(source);
const notice = noticeText(source);

const count = (s, part) => s.split(part).length - 1;
/** The text of a document outside every <noscript> element. */
const outsideNoscript = (html) => html.replace(/<noscript>[\s\S]*?<\/noscript>/g, '');
const insideNoscript = (html) => [...html.matchAll(/<noscript>([\s\S]*?)<\/noscript>/g)].map((m) => m[1]).join('\n');
const bodyOf = (html) => html.slice(html.search(/<body\b/i));
const textOf = (s) => s.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();

const links = [
  { heading: 'Commodities', items: [{ name: 'Copper', href: 'commodities/copper/' }, { name: 'Iron ore', href: 'commodities/iron-ore/' }] },
  { heading: 'Passages', items: [{ name: 'Strait of Hormuz', href: 'passages/hormuz/' }] },
];

test('the source page keeps the marker, the app, the old line and the module script, in this order', () => {
  const body = bodyOf(source);
  const at = (s) => body.indexOf(s);
  assert.ok(at('<div id="app"></div>') >= 0 && at(MARKER) > at('<div id="app"></div>'), 'the marker follows the app');
  assert.ok(at('<noscript>') > at(MARKER), 'the old line follows the marker');
  assert.ok(at('<script type="module"') > at('<noscript>'), 'the module script is last');
  assert.equal(count(source, MARKER), 1);
});

test('the default form: the block is inside <noscript>, whole, and no element of it is outside', () => {
  assert.equal(INTRO_WHILE_LOADING, false, 'the default constant is the <noscript> form');
  const out = applyIntro(source, { tokens });
  assert.ok(!out.includes(MARKER), 'the marker is gone');
  const app = out.indexOf('<div id="app"></div>');
  const script = out.indexOf('<script type="module"');
  assert.ok(app >= 0 && script > app, 'the app and the module script are still there, in the same order');
  assert.ok(!/<div id="intro"/.test(outsideNoscript(out)), 'no <div id="intro"> outside <noscript>');
  assert.ok(!/<h1\b/.test(outsideNoscript(out)), 'no heading outside <noscript>');
  const inside = insideNoscript(bodyOf(out));
  assert.ok(inside.includes(`<div id="intro">`), 'the block is inside the <noscript> of the body');
  assert.ok(inside.includes(INTRO), 'the sentences of intro.ts, verbatim');
  const h1 = /<h1>([\s\S]*?)<\/h1>/.exec(inside);
  assert.ok(h1 && h1[1] === name, 'the heading is the og:site_name');
  assert.equal(count(out, notice), 1, 'the notice sentence is in the whole document once');
  assert.ok(!/<script/i.test(/<div id="intro">[\s\S]*<\/div>/.exec(inside)[0]), 'no script inside the block');
  assert.ok(!/<(img|link)\b/i.test(inside) && !/@font-face|url\(/.test(out.slice(0, out.indexOf('</head>'))), 'no image, no web font, no request');
});

test('the default form: the head makes the page readable with scripts off, with the colours read from tokens.css', () => {
  const out = applyIntro(source, { tokens });
  const head = out.slice(0, out.indexOf('</head>'));
  const style = /<noscript><style>([\s\S]*?)<\/style><\/noscript>/.exec(head);
  assert.ok(style, 'a <noscript><style> in the head');
  const s = style[1];
  assert.ok(/html body\{[^}]*overflow:auto/.test(s), 'the body scrolls (the app stylesheet hides its overflow, and this selector is the more specific)');
  assert.ok(/#app\{display:none\}/.test(s), 'the empty app takes no room');
  assert.ok(/max-width:44rem/.test(s), 'a column of at most 44 rem');
  assert.ok(/padding:32px 24px/.test(s) && /@media \(max-width:600px\)\{#intro\{padding:24px 16px/.test(s), '24 px gutters, 16 px on a phone');
  assert.ok(/font-family:system-ui/.test(s) && !/Inter|IBM Plex/.test(s), 'the system font stack');
  assert.ok(/html body\{[^}]*font-family:system-ui/.test(s), 'the body too: the app\'s own stack would make the browser fetch its web font');
  for (const n of TOKEN_NAMES) assert.ok(s.includes(tokens[n]), `the style holds the value of ${n}`);
  // the accent is its own colour since release 17 (the freight colour is the lane colour of the map): the block is judged on its ground, not against the freight
  assert.ok(contrast(tokens['--accent'], tokens['--land-0']) >= 4.5, 'the link colour reaches 4.5:1 on the ground of the intro block');
  assert.ok(contrast(tokens['--ink-0'], tokens['--land-0']) >= 4.5, 'the text colour reaches 4.5:1 on the ground of the intro block');
  assert.ok(contrast(tokens['--ink-1'], tokens['--land-0']) >= 4.5, 'the second ink reaches 4.5:1 on the ground of the intro block');
  assert.ok(/#intro h1\{[^}]*font-family:'Iowan Old Style'/.test(s), 'the title takes the system serif stack');
  assert.ok(!/Source Serif/.test(s), 'the block names no web font');
  assert.ok(!/animation/.test(s) && !/position:fixed/.test(s), 'the default form draws nothing over the app');
});

test('no colour is typed in the plugin', () => {
  const plugin = read('./site-build.mjs');
  assert.ok(!/#[0-9a-fA-F]{3,8}\b/.test(plugin), 'no hex colour in site-build.mjs');
  assert.ok(!/\b(rgb|hsl)a?\(/.test(plugin), 'no rgb() or hsl() either');
});

test('the variant that shows the block while the app starts', () => {
  const out = applyIntro(source, { tokens, whileLoading: true });
  const outside = outsideNoscript(out);
  assert.ok(/<div id="intro">/.test(outside), '#intro is outside <noscript>');
  assert.ok(out.indexOf('<div id="app"></div>') < out.indexOf('<div id="intro">') && out.indexOf('<div id="intro">') < out.indexOf('<script type="module"'), 'after the app, before the script');
  assert.ok(!insideNoscript(bodyOf(out)).includes('needs JavaScript'), 'the old <noscript> line is gone');
  assert.equal(count(out, notice), 1, 'the notice sentence once');
  const head = out.slice(0, out.indexOf('</head>'));
  assert.ok(/#intro\{position:fixed;inset:0;overflow:auto;[^}]*opacity:0;animation:intro-in 0\.01s 0\.5s forwards\}/.test(head), 'fixed, invisible, appears after half a second');
  assert.ok(/#app\{position:relative;z-index:1\}/.test(head), 'the app sits over the block');
  assert.ok(/#app:empty\{pointer-events:none\}/.test(head), 'the empty app takes no click');
  assert.ok(/<noscript><style>#intro\{opacity:1;animation:none\}<\/style><\/noscript>/.test(head), 'visible at once with scripts off');
  for (const n of TOKEN_NAMES) assert.ok(head.includes(tokens[n]), `the style holds the value of ${n}`);
  const main = read('../src/main.tsx');
  assert.ok(/requestAnimationFrame\(\(\) => requestAnimationFrame\(\(\) => document\.getElementById\('intro'\)\?\.remove\(\)\)\)/.test(main), 'main.tsx removes #intro after two frames');
  assert.ok(main.indexOf("render(<App />") < main.indexOf("getElementById('intro')"), 'after the render');
});

test('a list of links is one <nav> with a heading and the links; an empty list is none; every text is escaped', () => {
  const p = { name, intro: INTRO, notice };
  const one = introBlock({ ...p, links });
  assert.equal(count(one, '<nav aria-label="Pages">'), 1);
  assert.equal(count(one, '<h2>'), 2);
  assert.ok(one.includes('<a href="commodities/copper/">Copper</a>'));
  assert.ok(one.includes('</li> <li>'), 'a space between two links, so that a run of them can wrap');
  for (const none of [undefined, [], [{ heading: 'Empty', items: [] }]]) assert.ok(!/<nav/.test(introBlock({ ...p, links: none })), 'no <nav> without links');
  const hostile = introBlock({ ...p, links: [{ heading: 'A & B <i>', items: [{ name: `Tom & "Jerry" <b>`, href: 'x/?a=1&b="2"<' }] }] });
  assert.ok(!/<i>|<b>/.test(hostile), 'no markup comes through');
  assert.ok(hostile.includes('A &amp; B &lt;i&gt;') && hostile.includes('Tom &amp; &quot;Jerry&quot; &lt;b&gt;'));
  assert.ok(hostile.includes('href="x/?a=1&amp;b=&quot;2&quot;&lt;"'), 'the address is escaped inside its attribute');
  const full = applyIntro(source, { tokens, links });
  assert.ok(insideNoscript(bodyOf(full)).includes('<nav aria-label="Pages">'), 'in the default form the links are inside <noscript> too');
});

test('the hook never throws: a made page without the marker, an unreadable token file, a missing token', () => {
  const lines = [];
  const log = (l) => lines.push(l);
  const run = (page, opts) => {
    const plugin = siteBuild({ log, ...opts });
    plugin.configResolved({ root: path.resolve(here, '..') });
    assert.equal(plugin.transformIndexHtml.order, 'post');
    return plugin.transformIndexHtml.handler(page);
  };
  const good = run(source, {});
  assert.ok(good !== source && good.includes(INTRO) && lines.length === 0, 'on the real page the hook writes the block and prints nothing');

  const noMarker = source.replace(MARKER, '');
  assert.equal(run(noMarker, {}), noMarker);
  assert.ok(/^::warning::static intro: /.test(lines.at(-1)), 'a warning line for a missing marker');

  const tmp = fs.mkdtempSync(path.join(fs.realpathSync(process.env.TMPDIR ?? '/tmp'), 'site-build-'));
  try {
    const noInk = path.join(tmp, 'tokens.css');
    fs.writeFileSync(noInk, ':root { --land-0: #000000; }');
    const before = lines.length;
    assert.equal(run(source, { tokensFile: noInk }), source);
    assert.ok(lines.length === before + 1 && /^::warning::static intro: /.test(lines.at(-1)) && /--ink-0/.test(lines.at(-1)), 'a missing token: the page as it was, one warning that names it');
    assert.equal(run(source, { tokensFile: path.join(tmp, 'absent.css') }), source, 'an unreadable file: the page as it was');
    assert.ok(/^::warning::static intro: /.test(lines.at(-1)));
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  const noName = source.replace(/<meta property="og:site_name"[^>]*>/, '');
  assert.equal(run(noName, {}), noName, 'no og:site_name: the page as it was');
  assert.throws(() => siteName(noName), /og:site_name/);
  assert.throws(() => readTokens(css, ['--no-such-token']), /--no-such-token/);
});

test('the plugin builds only, writes the overview of the lanes (lane-overview.test.mjs) and the page for a missing address into the build folder, and reads files of the repository only', () => {
  const plugin = siteBuild({ log() {} });
  assert.equal(plugin.apply, 'build', 'the dev server shows the page as the source has it');
  const text = read('./site-build.mjs');
  assert.ok(!/appendFile|unlink|rmSync|rmdir|rename/.test(text), 'it deletes and moves nothing');
  assert.equal((text.match(/writeFileSync\(/g) ?? []).length, 2, 'it writes two files: the overview of the lanes and the page for a missing address');
  assert.ok(!/from '(?!node:|\.\.\/src\/lib\/(?:intro|laneOverview|links)\.ts)/.test(text), 'no import but node: modules, intro.ts, laneOverview.ts and links.ts');
  assert.ok(!/https?:\/\//.test(text), 'no address');
});

test('the same inputs give the same bytes', () => {
  for (const whileLoading of [false, true]) {
    const a = applyIntro(source, { tokens, links, whileLoading });
    const b = applyIntro(source, { tokens: readTokens(css, TOKEN_NAMES), links, whileLoading });
    assert.equal(a, b);
  }
});

test('the About window prints the sentences of intro.ts and does not type them', () => {
  const about = read('../src/components/AboutDialog.tsx');
  assert.ok(/import \{ INTRO \} from '\.\.\/lib\/intro';/.test(about), 'AboutDialog.tsx imports INTRO');
  assert.ok(/<h3>What the atlas is<\/h3>\s*<p>\{INTRO\}<\/p>/.test(about), 'the paragraph under "What the atlas is" prints INTRO');
  assert.ok(!/is an interactive map of the world's raw material trade/.test(about), 'the sentence is not typed in the window');
  const intro = read('../src/lib/intro.ts');
  assert.ok(!/^\s*import\b/m.test(intro), 'intro.ts has no import');
  assert.ok(INTRO.length > 0 && !/\n/.test(INTRO), 'one string with no line break');
  assert.ok(textOf(INTRO) === INTRO, 'no markup, no double space');
});

// ---------------------------------------------------------------- the page for a missing address

const notFound = read('../public/404.html');
const canonical = canonicalOf(source);

test('the public address of the site is the canonical link of the root document, read in one place', () => {
  assert.match(canonical, /^https:\/\/[^/]+\/(?:.*\/)?$/, 'an https address ending in a slash');
  assert.equal(canonicalOf('<link rel="icon" href="./a.svg"><link rel="canonical" href="https://example.invalid/x/">'), 'https://example.invalid/x/');
  assert.equal(canonicalOf('<link rel="icon" href="./a.svg">'), undefined);
  // the pages and their sitemap read it through the same function, not their own copy of the pattern
  assert.ok(/canonicalOf\(site\.html\)/.test(read('./pages.mjs')) && !/rel\\s\*=\\s\*"canonical"/.test(read('./pages.mjs')), 'pages.mjs reads the canonical address through canonicalOf');
});

test('the built page for a missing address links to the public address of the atlas and names its icon there, with scripts off; its script stays', () => {
  // the source file holds a link to the host root: the fault
  assert.match(notFound, /<a id="home" href="\/">/);
  const out = applyNotFound(notFound, source);
  assert.match(out, new RegExp(`<a id="home" href="${canonical.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}">Commodity Flows Atlas: the map</a>`), 'the link is the public address');
  assert.doesNotMatch(out, /<a id="home" href="\/">/);
  const icon = /<link rel="icon" href="([^"]*favicon\.svg)"/.exec(source)[1];
  assert.ok(out.includes(`<link id="icon" rel="icon" href="${new URL(icon, canonical).href}"`), 'the icon is at the public address too');
  // the script is the one of the source file, unchanged: with scripts on it sets the same address from the path
  const script = (h) => /<script>[\s\S]*<\/script>/.exec(h)[0];
  assert.equal(script(out), script(notFound));
  // idempotent; a root document with no canonical address leaves the file as it is; a file with no such element is not changed
  assert.equal(applyNotFound(out, source), out);
  assert.equal(applyNotFound(notFound, '<html></html>'), notFound);
  assert.equal(applyNotFound('<p>no link</p>', source), '<p>no link</p>');
  // an address with a character that needs escaping is escaped
  assert.ok(applyNotFound(notFound, '<link rel="canonical" href="https://example.invalid/a&b/"><link rel="icon" href="./f.svg">').includes('href="https://example.invalid/a&amp;b/"'));
});

test('the page for a missing address says what is true of the atlas and tells the visitor nothing to do', async () => {
  // the sentence of the twelfth release: false (the atlas has pages of its own) and an instruction
  assert.doesNotMatch(notFound, /single page|start from the map/i, 'the old sentence is gone');
  const visible = notFound
    .replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<svg[\s\S]*?<\/svg>|<!--[\s\S]*?-->/g, ' ')
    .replace(/<head>[\s\S]*?<\/head>/, ' ')
    .replace(/<[^>]+>/g, '\n');
  const lines = visible.split('\n').map((l) => l.trim()).filter(Boolean);
  // the line of the author is judged by author.test.mjs
  assert.deepEqual(lines.slice(0, 3), ['This page is not on the map', 'This address does not match any page of Commodity Flows Atlas.', 'Commodity Flows Atlas: the map'], 'the heading, one sentence of fact and the name of the link');
  assert.deepEqual(lines.slice(3), [`Built by ${AUTHOR.name}:`, 'LinkedIn', '·', 'GitHub'], 'then the author');
  // the helper that lists the imperatives comes with another item: when this tree has it, the page is read against it
  const rules = path.join(here, 'text-rules.mjs');
  if (fs.existsSync(rules)) {
    const { breaks } = await import(rules);
    for (const l of lines) assert.deepEqual(breaks(l), [], l);
  }
});

test('the plugin writes the page for a missing address into the build folder from the root document, and only when the build folder has one', async () => {
  const tmp = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), 'site-build-404-'));
  try {
    const lines = [];
    const dist = path.join(tmp, 'dist');
    fs.mkdirSync(path.join(dist, 'data'), { recursive: true });
    const page = path.join(dist, '404.html');
    fs.writeFileSync(page, notFound);
    const plugin = siteBuild({ lanesDir: path.join(tmp, 'none'), loadPages: async () => ({ buildPages: () => ({ warnings: [], files: new Map() }), readSiteData: () => ({}), formatWarning: String }), log: (l) => lines.push(l) });
    plugin.configResolved({ root: path.resolve(here, '..'), build: { outDir: dist } });
    await plugin.closeBundle();
    assert.equal(fs.readFileSync(page, 'utf8'), applyNotFound(notFound, source), 'the build folder holds the file with the public address');
    assert.ok(!lines.some((l) => /missing address/.test(l)), lines.join('\n'));
    // a build folder with no such file, and a root document that cannot be read: a warning, never an exception
    fs.rmSync(page);
    await plugin.closeBundle();
    assert.ok(!fs.existsSync(page));
    fs.writeFileSync(page, notFound);
    const broken = siteBuild({ lanesDir: path.join(tmp, 'none'), indexFile: path.join(tmp, 'no-such-index.html'), log: (l) => lines.push(l) });
    broken.configResolved({ root: tmp, build: { outDir: dist } });
    await broken.closeBundle();
    assert.equal(fs.readFileSync(page, 'utf8'), notFound, 'the file is left as it was');
    assert.ok(lines.some((l) => /^::warning::page for a missing address: /.test(l)));
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('the variant that shows the block while the app starts is behind the one constant: no environment variable switches it', () => {
  const config = read('../vite.config.ts');
  assert.match(config, /siteBuild\(\{ whileLoading: INTRO_WHILE_LOADING \}\)/, 'the build passes the constant and nothing else');
  assert.doesNotMatch(config, /process\.env/, 'the build configuration reads no environment variable');
  // no file of the repository (sources, scripts, workflows, documents) names a variable that would switch it: the words are joined here so that this file does not
  const variable = ['SITE', 'INTRO', 'SHOWN'].join('_');
  const root = path.resolve(here, '../..');
  const skip = new Set(['node_modules', '.git', 'dist', 'raw', '.venv', 'cache']);
  const hits = [];
  const walk = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      if (skip.has(e.name) || e.isSymbolicLink()) continue;
      const file = path.join(dir, e.name);
      if (e.isDirectory()) walk(file);
      else if (/\.(ts|tsx|mjs|cjs|js|md|yml|yaml|json|html|py|sh)$/.test(e.name) && fs.readFileSync(file, 'utf8').includes(variable)) hits.push(path.relative(root, file));
    }
  };
  walk(root);
  assert.deepEqual(hits, [], 'a file names the variable');
});
