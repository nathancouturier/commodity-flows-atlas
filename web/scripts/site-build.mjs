/**
 * What the page's own document says before the script runs, written at build time.
 *
 * `web/index.html` holds an empty `<div id="app">`, a marker line `<!--static-intro-->` and a one-line `<noscript>`. The build replaces the marker with a
 * block that holds the site name, the sentences of `src/lib/intro.ts` (the ones the About window prints), the notice that the `<noscript>` line says, and,
 * when a page passes them, runs of links to the pages of the site. The words are read from the source files, so nothing is typed twice, and no colour is
 * written here: the four the block needs are read from `src/styles/tokens.css`.
 *
 * Two forms, chosen by one constant:
 *  - default (`INTRO_WHILE_LOADING` false): the block sits inside `<noscript>` in the body, with a `<noscript><style>` in the head, so a visitor or crawler
 *    who runs no scripts reads it, and a visitor who runs them does not see it. One exception: when the application does not start, the script of the
 *    opening (`scripts/opening.mjs`) takes the block out of the `<noscript>` and puts it into the page;
 *  - `INTRO_WHILE_LOADING` true: the block is an ordinary `<div id="intro">` under the app, invisible for the first half second, visible until the
 *    app has painted. It is the owner's to accept (a sentence on the first screen) and is off.
 *
 * The same plugin writes the overview lanes: once Vite has copied `public/` into the build folder, `data/freight/lanes-overview.json` is made there from
 * the ten lane files of the commit that is built (the lanes the layer draws in the default view, `src/lib/laneOverview.ts`). The file is never under the
 * repository's `data/`, and when anything is wrong the step writes nothing and the app loads the full lane files.
 *
 * The same plugin makes the static pages (`scripts/pages.mjs`): it computes them once when the build starts, hands the runs of links to the root document
 * (`rootLinks`), and writes them into the build folder after the overview file. Each step is in its own `try`.
 *
 * The functions are pure and importable by a node test; `siteBuild()` is the Vite plugin. The plugin never fails the build for the intro, the overview
 * file or the pages: on any exception it prints a `::warning::` line and leaves the build as it was. It reads `src/styles/tokens.css`, the ten lane files of
 * `data/freight/lanes/` and the tracked files the pages are made from (no `raw/`, no `pipeline/cache/`, no network); it writes
 * `<build folder>/data/freight/lanes-overview.json` and, through `pages.mjs`, the pages, `pages.css` and `sitemap.xml` of the build folder.
 */
import { existsSync, lstatSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { INTRO } from '../src/lib/intro.ts';
import { AUTHOR } from '../src/lib/links.ts';
import { buildOverview, OVERVIEW, overviewIssue } from '../src/lib/laneOverview.ts';

/** The variant that shows the block while the app starts. Off: the owner has not accepted a sentence on the first screen. */
export const INTRO_WHILE_LOADING = false;

export const MARKER = '<!--static-intro-->';

/** The custom properties of `tokens.css` the block uses: page background, the two inks, the link colour (the one `a` takes in the app). */
export const TOKEN_NAMES = ['--land-0', '--ink-0', '--ink-1', '--accent'];

// the system stacks only: the block asks for no web font
const FONT = "system-ui,-apple-system,'Segoe UI',sans-serif";
const SERIF = "'Iowan Old Style','Palatino Linotype',Georgia,serif";

const ENTITIES = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'" };
const decode = (s) => s.replace(/&(?:amp|lt|gt|quot|#39);/g, (m) => ENTITIES[m]);
/** Text node: the apostrophe is safe there, so the sentences stay as they are written. */
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const escAttr = (s) => esc(s).replace(/'/g, '&#39;');

/** The brand: `content` of `<meta property="og:site_name">` (not `<title>`, which says more). */
export function siteName(html) {
  for (const tag of html.match(/<meta\b[^>]*>/gi) ?? []) {
    if (!/\bproperty\s*=\s*"og:site_name"/i.test(tag)) continue;
    const m = /\bcontent\s*=\s*"([^"]*)"/i.exec(tag);
    if (m && m[1].trim()) return decode(m[1].trim());
  }
  throw new Error('no og:site_name in the page');
}

/** The value of an attribute of a tag, or undefined. */
const attrOf = (tag, name) => new RegExp(`\\b${name}\\s*=\\s*"([^"]*)"`, 'i').exec(tag)?.[1];

/**
 * The public address of the site: the `href` of `<link rel="canonical">` in the root document. The canonical addresses of the pages, their sitemap and the page for a
 * missing address read it here and nowhere else. Undefined when the document has none.
 */
export function canonicalOf(html) {
  const tag = (html.match(/<link\b[^>]*>/gi) ?? []).find((t) => /\brel\s*=\s*"canonical"/i.test(t));
  return tag ? attrOf(tag, 'href') : undefined;
}

/**
 * The page for a missing address with the public address of the atlas written into its link and its icon. GitHub Pages serves that file for an unknown address at any depth,
 * so a relative link cannot work and a link to `/` leaves a project site; with scripts on the file's own script sets the same address from the page's path. The icon is the
 * root document's first `rel="icon"`, resolved against the public address. A file that holds neither element, or a root document with no canonical address, is returned as it is.
 */
export function applyNotFound(html, rootHtml) {
  const canonical = canonicalOf(rootHtml);
  if (!canonical) return html;
  const icon = (rootHtml.match(/<link\b[^>]*>/gi) ?? []).find((t) => /\brel\s*=\s*"icon"/i.test(t));
  const href = icon ? attrOf(icon, 'href') : undefined;
  let out = html.replace(/(<a\b[^>]*\bid="home"[^>]*\bhref=")[^"]*(")/, (_, a, b) => `${a}${escAttr(canonical)}${b}`);
  if (href) out = out.replace(/(<link\b[^>]*\bid="icon"[^>]*\bhref=")[^"]*(")/, (_, a, b) => `${a}${escAttr(new URL(href, canonical).href)}${b}`);
  return out;
}

const BODY_NOSCRIPT = /[ \t]*<noscript>([\s\S]*?)<\/noscript>[ \t]*\r?\n?/i;

/** The sentence the body's `<noscript>` line holds today. */
export function noticeText(html) {
  const body = html.slice(Math.max(0, html.search(/<body\b/i)));
  const m = BODY_NOSCRIPT.exec(body);
  const text = m ? decode(m[1].replace(/<[^>]*>/g, '').trim()) : '';
  if (!text) throw new Error('no <noscript> sentence in the body');
  return text;
}

/** The value of each custom property of a stylesheet; a `var(--other)` is followed to its value. Throws when one is missing. */
export function readTokens(css, names) {
  const raw = (name) => {
    const m = new RegExp(`(?:^|[;{\\s])${name.replace(/[-]/g, '\\-')}\\s*:\\s*([^;}]+)`).exec(css);
    return m ? m[1].trim() : null;
  };
  const out = {};
  for (const name of names) {
    let v = raw(name);
    for (let i = 0; v !== null && i < 5; i++) {
      const ref = /^var\(\s*(--[\w-]+)\s*\)$/.exec(v);
      if (!ref) break;
      v = raw(ref[1]);
    }
    if (!v || /^var\(/.test(v)) throw new Error(`token ${name} not found in the stylesheet`);
    out[name] = v;
  }
  return out;
}

/** The line that names the author with the two addresses (lib/links.ts): the root page read without scripts and every static page end on it. */
export function builtBy() {
  const links = AUTHOR.links.map((l) => `<a href="${escAttr(l.href)}">${esc(l.name)}</a>`).join(' · ');
  return `<p class="by">Built by ${esc(AUTHOR.name)}: ${links}</p>`;
}

/** The block: name, sentences, notice, the author and, from a non-empty list of `{ heading, items: [{ name, href }] }`, the runs of links. */
export function introBlock({ name, intro, notice, links }) {
  const groups = (Array.isArray(links) ? links : []).filter((g) => g && Array.isArray(g.items) && g.items.length);
  const nav = groups.length
    ? `<nav aria-label="Pages">${groups
        .map((g) => `<h2>${esc(g.heading)}</h2><ul>${g.items.map((i) => `<li><a href="${escAttr(i.href)}">${esc(i.name)}</a></li>`).join(' ')}</ul>`)
        .join('')}</nav>`
    : '';
  return `<div id="intro"><h1>${esc(name)}</h1><p>${esc(intro)}</p><p>${esc(notice)}</p>${builtBy()}${nav}</div>`;
}

/** The rules both forms share: a column of at most 44 rem, 24 px gutters (16 px on a phone), the links inline and wrapping. */
export function introStyle(tokens) {
  const [, ink0, ink1, accent] = TOKEN_NAMES.map((n) => tokens[n]);
  return [
    `#intro{box-sizing:border-box;padding:32px 24px 48px;color:${ink0};font-family:${FONT};font-size:15px;line-height:1.5}`,
    '#intro>*{max-width:44rem;margin-left:auto;margin-right:auto}',
    `#intro h1{margin-top:0;margin-bottom:12px;font-family:${SERIF};font-size:26px;line-height:1.2;font-weight:600}`,
    '#intro p{margin-top:0;margin-bottom:12px}',
    `#intro>p:nth-of-type(2){color:${ink1}}`,
    `#intro h2{margin:20px auto 6px;font-size:14px;font-weight:600;color:${ink1}}`,
    '#intro ul{margin-top:0;margin-bottom:0;padding:0;list-style:none;font-size:14px}',
    '#intro li{display:inline-block;margin-right:14px}',
    `#intro a{color:${accent};text-decoration:underline;text-underline-offset:2px}`,
    '@media (max-width:600px){#intro{padding:24px 16px 40px}#intro h1{font-size:22px}}',
  ].join('');
}

/** What goes in the head: the style of the form. */
export function introHead({ tokens, whileLoading }) {
  const bg = tokens['--land-0'];
  const ink0 = tokens['--ink-0'];
  if (whileLoading) {
    return (
      `<style>#intro{position:fixed;inset:0;overflow:auto;background:${bg};opacity:0;animation:intro-in 0.01s 0.5s forwards}` +
      '@keyframes intro-in{to{opacity:1}}#app{position:relative;z-index:1}#app:empty{pointer-events:none}' +
      `${introStyle(tokens)}</style>` +
      '<noscript><style>#intro{opacity:1;animation:none}</style></noscript>'
    );
  }
  return (
    `<noscript><style>html body{overflow:auto;height:auto;min-height:100%;background:${bg};color:${ink0};font-family:${FONT}}#app{display:none}` +
    `${introStyle(tokens)}</style></noscript>`
  );
}

/** The page with the marker replaced. Throws when the marker is missing or a part cannot be read. */
export function applyIntro(html, { whileLoading = false, tokens, intro = INTRO, name, notice, links } = {}) {
  if (!tokens) throw new Error('no tokens');
  if (!html.includes(MARKER)) throw new Error(`the page has no ${MARKER} marker`);
  if (!/<\/head>/i.test(html) || html.search(/<body\b/i) < 0) throw new Error('the page has no head or no body');
  const block = introBlock({ name: name ?? siteName(html), intro, notice: notice ?? noticeText(html), links });
  const head = introHead({ tokens, whileLoading });
  // the old `<noscript>` line of the body goes: its sentence is inside the block
  const at = html.search(/<body\b/i);
  const page = html.slice(0, at) + html.slice(at).replace(BODY_NOSCRIPT, '');
  return page.replace(MARKER, () => (whileLoading ? block : `<noscript>${block}</noscript>`)).replace(/<\/head>/i, () => `${head}</head>`);
}

/** Where the overview file goes, relative to the build folder: the address `loadLaneOverview` (src/lib/freight.ts) asks for, under `data/`. */
export const OVERVIEW_FILE = 'data/freight/lanes-overview.json';

const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

/**
 * The fields of a lane file that the overview is made from, checked one by one, so that a file that changed shape stops the step (and the app loads the
 * full files) instead of giving a file that draws something else. Throws with the group and the field.
 */
export function checkLaneFile(group, f) {
  const bad = (what) => {
    throw new Error(`${group}: ${what}`);
  };
  if (!isObj(f)) bad('not an object');
  if (f.group !== group) bad(`group is ${JSON.stringify(f.group)}`);
  for (const k of ['k', 'unit', 's']) if (typeof f[k] !== 'string' || !f[k]) bad(`${k} is not a string`);
  if (typeof f.y !== 'number') bad('y is not a number');
  for (const k of ['years', 'seaborne', 'lanes']) if (!Array.isArray(f[k])) bad(`${k} is not a list`);
  if (!isObj(f.ports)) bad('ports is not an object');
  f.lanes.forEach((l, i) => {
    if (!isObj(l) || typeof l.id !== 'string') bad(`lane ${i} has no id`);
    if (!isObj(l.flow) || typeof l.flow.v !== 'number') bad(`${l.id}: flow.v is not a number`);
    if (!Array.isArray(l.hist)) bad(`${l.id}: hist is not a list`);
  });
}

/**
 * The text of the overview file, made from the lane files under `lanesDir`. Throws, naming the reason, when a file of a group of the overview is missing
 * or unreadable, has changed shape, or when a group has no lane to draw (the layer would then draw less than it does from the full file), or when what was made fails the
 * completeness rule the page applies to the file (`overviewComplete`), naming the group, the lane and the field.
 */
export function overviewFileText(lanesDir) {
  const files = {};
  for (const { group } of OVERVIEW) {
    const file = path.join(lanesDir, `${group}.json`);
    if (!existsSync(file)) throw new Error(`the lane file of ${group} is missing`);
    files[group] = JSON.parse(readFileSync(file, 'utf8'));
    checkLaneFile(group, files[group]);
  }
  const missing = [];
  const entries = buildOverview(files, (g) => missing.push(g));
  if (missing.length) throw new Error(`no lane file for ${missing.join(', ')}`);
  for (const e of entries) if (!e.lanes.length) throw new Error(`${e.group}: no lane to draw`);
  // the page's own rule, run on what has just been made: a file the page would refuse on every load (and then ask for the ten lane files, without a word) is not written
  const issue = overviewIssue(entries);
  if (issue) throw new Error(`the overview made from the lane files would be refused by the page: ${issue}`);
  return JSON.stringify(entries);
}

/**
 * Writes a file of the build (`file`: relative to the build folder, under `data/`) into the build folder, which must already hold `data/` (Vite has copied
 * `public/`). `public/data` is a link to the repository's `data/`: the folder is checked to be inside the build folder before anything is written, so that
 * the file can never land in the tracked data. Returns the path written. Throws on any failure and writes nothing then.
 */
export function writeInBuild(outDir, file, text) {
  const dir = path.join(outDir, path.dirname(file));
  if (!existsSync(path.join(outDir, 'data'))) throw new Error('the build folder has no data/ folder');
  if (lstatSync(path.join(outDir, 'data')).isSymbolicLink()) throw new Error('data/ of the build folder is a link: not written');
  mkdirSync(dir, { recursive: true });
  const real = realpathSync(dir);
  const root = realpathSync(outDir);
  if (real !== root && !real.startsWith(root + path.sep)) throw new Error(`the folder of ${path.basename(file)} is outside the build folder`);
  const out = path.join(dir, path.basename(file));
  writeFileSync(out, text);
  return out;
}

/** Writes the overview file into the build folder (`writeInBuild`). */
export const writeOverview = ({ outDir, lanesDir }) => writeInBuild(outDir, OVERVIEW_FILE, overviewFileText(lanesDir));

/** The Vite plugin. It never fails the build: any exception becomes a `::warning::` line and the page, the overview file or the pages are left as they were. */
export function siteBuild({ whileLoading = INTRO_WHILE_LOADING, links, tokensFile, lanesDir, repoRoot, indexFile, loadPages = () => import('./pages.mjs'), log = console.log } = {}) {
  let root = process.cwd();
  let outDir = path.join(root, 'dist');
  // the static pages, made once when the build starts (null when they could not be made)
  let pages = null;
  return {
    name: 'site-build',
    apply: 'build',
    configResolved(config) {
      root = config.root;
      outDir = path.resolve(config.root, config.build?.outDir ?? 'dist');
    },
    async buildStart() {
      pages = null;
      try {
        const m = await loadPages();
        const made = m.buildPages(m.readSiteData(repoRoot ?? path.join(root, '..')));
        for (const w of made.warnings) log(m.formatWarning(w));
        pages = made;
      } catch (e) {
        log(`::warning::static pages: ${e instanceof Error ? e.message : String(e)}`);
      }
    },
    // after Vite has copied `public/` (so `<build folder>/data` exists) and written the bundle
    async closeBundle() {
      try {
        writeOverview({ outDir, lanesDir: lanesDir ?? path.join(root, '..', 'data', 'freight', 'lanes') });
      } catch (e) {
        log(`::warning::lanes overview: ${e instanceof Error ? e.message : String(e)}`);
      }
      try {
        if (pages?.files.size) (await loadPages()).writePages(outDir, pages.files);
      } catch (e) {
        log(`::warning::static pages: nothing written: ${e instanceof Error ? e.message : String(e)}`);
      }
      try {
        const file = path.join(outDir, '404.html');
        if (existsSync(file)) {
          const html = readFileSync(file, 'utf8');
          const out = applyNotFound(html, readFileSync(indexFile ?? path.join(root, 'index.html'), 'utf8'));
          if (out !== html) writeFileSync(file, out);
        }
      } catch (e) {
        log(`::warning::page for a missing address: ${e instanceof Error ? e.message : String(e)}`);
      }
    },
    transformIndexHtml: {
      order: 'post',
      handler(html) {
        try {
          const css = readFileSync(tokensFile ?? path.join(root, 'src', 'styles', 'tokens.css'), 'utf8');
          return applyIntro(html, { whileLoading, tokens: readTokens(css, TOKEN_NAMES), links: links ?? pages?.rootLinks });
        } catch (e) {
          log(`::warning::static intro: ${e instanceof Error ? e.message : String(e)}`);
          return html;
        }
      },
    },
  };
}
