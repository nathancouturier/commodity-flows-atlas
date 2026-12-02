/**
 * Checks the static pages of a built site. Reads files only: the build folder, and the data of the repository, from which it runs the page generator
 * (`pages.mjs`) in memory to know what the build should have written.
 *
 *     node web/scripts/validate-pages.mjs <dist folder>
 *
 * What it requires of the folder:
 *   - every address of `sitemap.xml` is a file of the folder (the address minus the site address of the root document's canonical link), and every page of the
 *     folder (every .html file but the root `index.html` and `404.html`) is in the sitemap;
 *   - each page has one canonical address, equal to its sitemap entry and to no other page's, a title, a description of 50 to 200 characters and one `<h1>`; no
 *     script but the JSON-LD block; every relative `href` and `src` resolves to a file of the folder;
 *   - the root document still holds `<div id="app"></div>`, its module script, and the links the generator puts in it; `data/freight/lanes-overview.json`, when
 *     present, is a non-empty array, and when the lane files of the repository can give one (they cannot when a lane file changed shape) it is in the folder
 *     and is what they give now;
 *   - the folder is what the generator writes now: every file it would write is there with the same bytes, no other page is there (a stale or half-written
 *     folder fails), and, for each kind of page, the entries left out for a reason other than the licence rule or an event's host (`LEFT_OUT_CODES` of
 *     `pages.mjs`: a missing field, a renamed field, an unreadable file) are at most a tenth of the kind's entries.
 *
 * `PAGES_CHECKS=warn` (a scheduled data update, set by `ci.yml`): each failure is a `::warning::static pages: ...` line and the exit code is 0. Otherwise each
 * failure is a line on stderr and the exit code is 1. The build itself never fails for a page (the plugin of `site-build.mjs` only warns): this is where a lost
 * page is caught.
 */
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildPages, LEFT_OUT_CODES, readSiteData } from './pages.mjs';
import { OVERVIEW_FILE, overviewFileText } from './site-build.mjs';
import { warnOnly } from './pages-checks.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
/** The reasons that leave an entry out on purpose; every other code of `LEFT_OUT_CODES` is a loss. */
const ON_PURPOSE = ['rule', 'host'];
/** The folders of the app itself, never searched for pages (as `check-size.mjs` does). */
const APP_DIRS = new Set(['assets', 'data', 'glyphs']);
const SHOWN = 5;

const decode = (s) => s.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const attr = (tag, name) => {
  const m = new RegExp(`\\b${name}\\s*=\\s*"([^"]*)"`, 'i').exec(tag);
  return m ? decode(m[1]) : undefined;
};
const posix = (p) => p.split(path.sep).join('/');

/** Every .html file of the folder other than the root `index.html` and `404.html`, as paths relative to it. The app's own folders are not searched. */
export function pageFiles(dist) {
  const out = [];
  const walk = (dir) => {
    for (const e of readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      const rel = posix(path.relative(dist, p));
      if (dir === dist && APP_DIRS.has(e.name)) continue;
      if (e.isDirectory()) walk(p);
      else if (e.name.endsWith('.html') && rel !== 'index.html' && rel !== '404.html') out.push(rel);
    }
  };
  if (existsSync(dist)) walk(dist);
  return out.sort();
}

/** The address of a page file: `commodity/copper/index.html` is `<site>commodity/copper/`. */
export const addressOf = (site, rel) => `${site}${rel.replace(/index\.html$/, '')}`;
/** The file an address of the sitemap names, relative to the folder, or null when the address is not under the site. */
export function fileOf(site, address) {
  if (!address.startsWith(site)) return null;
  const rel = address.slice(site.length);
  return rel === '' || rel.endsWith('/') ? `${rel}index.html` : rel;
}

/** The relative `href` and `src` values of a document (not an address with a scheme, not `//`, not a fragment alone), each without its query and its fragment. */
export function relativeLinks(html) {
  const out = [];
  for (const tag of html.match(/<(?:a|link|img|script|source|iframe)\b[^>]*>/gi) ?? []) {
    for (const name of ['href', 'src']) {
      const v = attr(tag, name);
      if (v === undefined || v === '' || v.startsWith('#') || v.startsWith('//') || /^[a-z][a-z0-9+.-]*:/i.test(v)) continue;
      out.push(v.replace(/[?#].*$/, ''));
    }
  }
  return out;
}

/** What each of the generator's kinds is read from, and the key of an entry. */
const ENTRIES = {
  commodity: (s) => (Array.isArray(s.index) ? s.index.map((e) => e.id) : []),
  passage: (s) => (Array.isArray(s.chokepoints) ? s.chokepoints.map((e) => e.id) : []),
  'vessel-class': (s) => (Array.isArray(s.vessels) ? s.vessels.map((e) => e.id) : []),
  route: (s) => (Array.isArray(s.routes) ? s.routes.map((e) => e.id) : []),
  event: (s) => (Array.isArray(s.events) ? s.events.map((e) => e.id) : []),
  country: (s) => (Array.isArray(s.countries) ? s.countries.map((e) => e.c) : []),
};

/**
 * The entries of each kind that have no page, and why: `onPurpose` (the licence rule or an event's host) and `lost` (anything else, or no warning at all).
 * `lost` is a list of `{ id, codes }`.
 */
export function leftOut(site, made) {
  const written = new Set(made.pages.map((p) => `${p.dir}/${p.id}`));
  const out = {};
  for (const [dir, ids] of Object.entries(ENTRIES)) {
    const all = ids(site);
    const rows = all.filter((id) => !written.has(`${dir}/${id}`)).map((id) => ({ id, codes: [...new Set(made.warnings.filter((w) => w.kind === dir && w.id === id).map((w) => w.code))] }));
    out[dir] = {
      entries: all.length,
      written: all.length - rows.length,
      onPurpose: rows.filter((r) => r.codes.length > 0 && r.codes.every((c) => ON_PURPOSE.includes(c))),
      lost: rows.filter((r) => r.codes.length === 0 || r.codes.some((c) => !ON_PURPOSE.includes(c))),
    };
  }
  return out;
}

/**
 * Runs every check on a build folder. Returns `{ problems, summary }`: `problems` is a list of `{ check, text, items }` (the check's short name, one sentence,
 * and the things it found, each a short string), `summary` the lines the command prints about what it looked at. Never throws for what it finds.
 *
 * Options: `repoRoot` (the repository the generator reads, default the one this file is in), `site` and `made` (the generator's input and output, to be
 * given when a caller has them already).
 */
export function validatePages(dist, { repoRoot = path.join(here, '..', '..'), site: givenSite, made: givenMade } = {}) {
  const problems = [];
  const summary = [];
  const add = (check, text, items = []) => problems.push({ check, text, items });
  const read = (rel) => readFileSync(path.join(dist, rel), 'utf8');

  if (!existsSync(dist) || !statSync(dist).isDirectory()) {
    add('folder', `${dist} is not a build folder`);
    return { problems, summary };
  }
  if (!existsSync(path.join(dist, 'index.html'))) {
    add('root', 'the build folder has no index.html');
    return { problems, summary };
  }

  // ---- the root document
  const root = read('index.html');
  const canonicalTag = (root.match(/<link\b[^>]*>/gi) ?? []).find((t) => /\brel\s*=\s*"canonical"/i.test(t));
  const site = canonicalTag ? attr(canonicalTag, 'href') : undefined;
  if (!site || !/^https:\/\/[^/]+\/(?:.*\/)?$/.test(site)) {
    add('root', 'the root document has no canonical address (an https address ending in a slash): the addresses of the pages cannot be checked');
    return { problems, summary };
  }
  if (!root.includes('<div id="app"></div>')) add('root', 'the root document no longer holds <div id="app"></div>');
  const moduleScript = (root.match(/<script\b[^>]*>/gi) ?? []).find((t) => /\btype\s*=\s*"module"/i.test(t) && attr(t, 'src'));
  if (!moduleScript) add('root', "the root document no longer holds the app's module script");

  // ---- the sitemap
  const pages = pageFiles(dist);
  let locs = [];
  if (!existsSync(path.join(dist, 'sitemap.xml'))) add('sitemap', 'the build folder has no sitemap.xml');
  else locs = [...read('sitemap.xml').matchAll(/<loc>([^<]*)<\/loc>/g)].map((m) => decode(m[1].trim()));
  if (new Set(locs).size !== locs.length) add('sitemap', 'an address is in the sitemap twice', locs.filter((l, i) => locs.indexOf(l) !== i));
  const missingFiles = [];
  for (const loc of locs) {
    const rel = fileOf(site, loc);
    if (rel === null) add('sitemap', `the sitemap lists an address outside the site: ${loc}`);
    else if (!existsSync(path.join(dist, rel))) missingFiles.push(`${loc} (${rel})`);
  }
  if (missingFiles.length) add('sitemap-file', `${missingFiles.length} address${missingFiles.length > 1 ? 'es' : ''} of the sitemap ${missingFiles.length > 1 ? 'have' : 'has'} no file in the folder`, missingFiles);
  const inMap = new Set(locs);
  const unlisted = pages.filter((rel) => !inMap.has(addressOf(site, rel)));
  if (unlisted.length) add('not-in-sitemap', `${unlisted.length} page${unlisted.length > 1 ? 's are' : ' is'} in the folder and not in the sitemap`, unlisted);

  // ---- every page
  const canonicals = new Map();
  const bad = { title: [], description: [], h1: [], canonical: [], script: [] };
  const links = [];
  const documents = [...pages.map((rel) => ({ rel, root: false })), { rel: 'index.html', root: true }];
  for (const { rel, root: isRoot } of documents) {
    const html = isRoot ? root : read(rel);
    const dir = path.posix.dirname(rel);
    if (!isRoot) {
      const title = /<title>([^<]*)<\/title>/i.exec(html)?.[1].trim();
      if (!title) bad.title.push(rel);
      const tag = (html.match(/<meta\b[^>]*>/gi) ?? []).find((t) => attr(t, 'name') === 'description');
      const d = tag ? attr(tag, 'content') : undefined;
      if (d === undefined || [...d].length < 50 || [...d].length > 200) bad.description.push(`${rel} (${d === undefined ? 'none' : `${[...d].length} characters`})`);
      const h1 = (html.match(/<h1\b/gi) ?? []).length;
      if (h1 !== 1) bad.h1.push(`${rel} (${h1})`);
      const cTag = (html.match(/<link\b[^>]*>/gi) ?? []).filter((t) => /\brel\s*=\s*"canonical"/i.test(t));
      const c = cTag.length === 1 ? attr(cTag[0], 'href') : undefined;
      if (c === undefined) bad.canonical.push(`${rel} (${cTag.length ? 'more than one' : 'none'})`);
      else {
        if (c !== addressOf(site, rel)) bad.canonical.push(`${rel} (canonical ${c}, sitemap entry ${addressOf(site, rel)})`);
        if (canonicals.has(c)) bad.canonical.push(`${rel} (the canonical address of ${canonicals.get(c)} too)`);
        else canonicals.set(c, rel);
      }
      for (const m of html.matchAll(/<script\b[^>]*>/gi)) if (!/\btype\s*=\s*"application\/ld\+json"/i.test(m[0])) bad.script.push(`${rel}`);
    }
    for (const href of relativeLinks(html)) links.push({ rel, dir, href });
  }
  if (bad.title.length) add('title', `${bad.title.length} page${bad.title.length > 1 ? 's have' : ' has'} no <title>`, bad.title);
  if (bad.description.length) add('description', `${bad.description.length} page${bad.description.length > 1 ? 's have' : ' has'} no description of 50 to 200 characters`, bad.description);
  if (bad.h1.length) add('h1', `${bad.h1.length} page${bad.h1.length > 1 ? 's do' : ' does'} not hold exactly one <h1>`, bad.h1);
  if (bad.canonical.length) add('canonical', `${bad.canonical.length} canonical address${bad.canonical.length > 1 ? 'es are' : ' is'} not unique or not equal to the sitemap entry`, bad.canonical);
  if (bad.script.length) add('script', `${bad.script.length} page${bad.script.length > 1 ? 's hold' : ' holds'} a <script> that is not the JSON-LD block`, [...new Set(bad.script)]);

  const dead = [];
  for (const { rel, dir, href } of links) {
    const target = path.posix.normalize(path.posix.join(dir, href));
    if (target.startsWith('..')) {
      dead.push(`${rel}: ${href} (outside the folder)`);
      continue;
    }
    const file = path.join(dist, target);
    const ok = href.endsWith('/') || (existsSync(file) && statSync(file).isDirectory()) ? existsSync(path.join(file, 'index.html')) : existsSync(file);
    if (!ok) dead.push(`${rel}: ${href}`);
  }
  if (dead.length) add('links', `${dead.length} relative link${dead.length > 1 ? 's do' : ' does'} not resolve to a file of the folder`, dead);
  summary.push(`${pages.length} pages in the folder, ${locs.length} addresses in the sitemap, ${links.length} relative links read`);

  // ---- the overview file
  if (existsSync(path.join(dist, OVERVIEW_FILE))) {
    try {
      const o = JSON.parse(read(OVERVIEW_FILE));
      if (!Array.isArray(o) || !o.length) add('overview', `${OVERVIEW_FILE} is not a non-empty array`);
    } catch (e) {
      add('overview', `${OVERVIEW_FILE} does not parse: ${e instanceof Error ? e.message : String(e)}`);
    }
  }

  // ---- what the generator would write now
  let data;
  let made;
  try {
    data = givenSite ?? readSiteData(repoRoot);
    made = givenMade ?? buildPages(data);
  } catch (e) {
    add('generator', `the page generator cannot run on the data of ${repoRoot}: ${e instanceof Error ? e.message : String(e)}`);
    return { problems, summary };
  }
  if (!made.files.size) {
    add('generator', 'the page generator writes nothing on the data of the repository', made.warnings.filter((w) => !ON_PURPOSE.includes(w.code)).map((w) => `${w.kind} ${w.id}: ${w.reason}`));
  } else {
    const absent = [];
    const differ = [];
    for (const [rel, text] of made.files) {
      const full = path.join(dist, rel);
      if (!existsSync(full) || statSync(full).isDirectory()) absent.push(rel);
      else if (!readFileSync(full).equals(Buffer.from(text))) differ.push(rel);
    }
    if (absent.length) add('generated-missing', `${absent.length} file${absent.length > 1 ? 's' : ''} the generator writes ${absent.length > 1 ? 'are' : 'is'} not in the folder`, absent);
    if (differ.length) add('generated-differs', `${differ.length} file${differ.length > 1 ? 's' : ''} of the folder ${differ.length > 1 ? 'differ' : 'differs'} from what the generator writes on the data of the repository (a stale folder)`, differ);
    const extra = pages.filter((rel) => !made.files.has(rel));
    if (extra.length) add('generated-extra', `${extra.length} page${extra.length > 1 ? 's' : ''} of the folder ${extra.length > 1 ? 'are' : 'is'} not one the generator writes`, extra);
    // the links of the root document
    const noLink = made.rootLinks.flatMap((g) => g.items).filter((i) => !root.includes(`href="${i.href}"`)).map((i) => i.href);
    if (noLink.length) add('root-links', `${noLink.length} link${noLink.length > 1 ? 's' : ''} of the run the generator gives the root document ${noLink.length > 1 ? 'are' : 'is'} not in it`, noLink);
  }
  // the overview file the build writes from the lane files of the repository: when they can give one it must be in the folder, as they give it now
  try {
    const text = overviewFileText(path.join(repoRoot, 'data', 'freight', 'lanes'));
    const file = path.join(dist, OVERVIEW_FILE);
    if (!existsSync(file)) add('overview', `${OVERVIEW_FILE} is not in the folder`);
    else if (!readFileSync(file).equals(Buffer.from(text))) add('overview', `${OVERVIEW_FILE} is not what the lane files give now (a stale folder)`);
  } catch (e) {
    add('overview', `the overview file cannot be made from the lane files: ${e instanceof Error ? e.message : String(e)}`);
  }
  const unreadable = data && made.warnings.filter((w) => w.code === 'unreadable' && /^(data|web)\//.test(w.id));
  if (unreadable?.length) add('unreadable', `${unreadable.length} data file${unreadable.length > 1 ? 's' : ''} the pages are made from cannot be read`, unreadable.map((w) => w.reason));
  const lines = leftOut(data, made);
  for (const [dir, k] of Object.entries(lines)) {
    summary.push(`${dir}: ${k.written} of ${k.entries} written; left out on purpose (licence rule or event host) ${k.onPurpose.length}; lost ${k.lost.length}${k.lost.length ? ` (${k.lost.map((r) => `${r.id}: ${r.codes.join('/') || 'no warning'}`).join(', ')})` : ''}`);
    // more than a tenth of a kind lost for a reason that is not the rule or the host
    if (k.lost.length * 10 > k.entries) add('loss', `${dir}: ${k.lost.length} of ${k.entries} entries have no page for a reason other than the licence rule or an event's host (more than a tenth)`, k.lost.map((r) => `${r.id}: ${r.codes.join('/') || 'no warning'}`));
  }
  return { problems, summary };
}

const firstItems = (p) => [...p.items.slice(0, SHOWN), ...(p.items.length > SHOWN ? [`and ${p.items.length - SHOWN} more`] : [])];
/** What a problem is: its sentence, then the first things it found, one to a line. */
export const describe = (p) => [`${p.text}${p.items.length ? ':' : ''}`, ...firstItems(p).map((i) => `    ${i}`)].join('\n');
/** The same on one line, as a GitHub annotation needs it. */
export const oneLine = (p) => `${p.text}${p.items.length ? `: ${firstItems(p).join('; ')}` : ''}`;

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const dist = path.resolve(process.argv[2] ?? path.join(here, '..', 'dist'));
  const { problems, summary } = validatePages(dist);
  for (const l of summary) console.log(l);
  if (!problems.length) console.log('static pages OK');
  else if (warnOnly) {
    for (const p of problems) console.log(`::warning::static pages: ${oneLine(p)}`);
    console.log(`${problems.length} problem${problems.length > 1 ? 's' : ''} with the static pages, reported as warnings (PAGES_CHECKS=warn)`);
  } else {
    console.error(`static pages: ${problems.length} problem${problems.length > 1 ? 's' : ''}\n${problems.map(describe).join('\n')}`);
    process.exit(1);
  }
}
