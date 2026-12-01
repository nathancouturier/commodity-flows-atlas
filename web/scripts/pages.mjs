/**
 * The static pages: one document for each commodity, passage and vessel class, written at build time from the data of the commit, with the page's own
 * description, its main figures with the publisher and the year beside each, a link into the app at the address the app writes, a canonical address,
 * and the sitemap that lists them. A page holds no script (but the JSON-LD block), no font and no image: one stylesheet, `pages.css`, whose colours are
 * read from `src/styles/tokens.css`.
 *
 * What a page says is `src/lib/pageFacts.ts` (the figures, written by the app's own functions, under the licence rule); this file reads the files, lays the
 * facts out, and writes nothing until `writePages`. `readSiteData` reads tracked files only: the page's own `index.html`, `src/styles/tokens.css`, the
 * registry, the lists of the data and the files of the three kinds. It never opens `raw/`, `pipeline/cache/`, a PortWatch file or the network.
 *
 * `buildPages(site)` returns, in memory, `{ files, warnings, rootLinks, pages }`: a page whose data lack what its kind needs is not written and not listed,
 * and a figure the rule left out is one warning for the page, never a failure. Only a defect of the generator itself (the page's own `index.html` or the
 * registry cannot be read, a template throws on every page) gives no file at all. `writePages` puts them in the build folder in one pass, the sitemap last,
 * and removes what it wrote if a write fails.
 */
import { existsSync, mkdirSync, readFileSync, renameSync, rmdirSync, statSync, unlinkSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { DOC } from '../src/lib/links.ts';
import { commodityFacts, dataLine, firstSentence, namesHeldSource, pageTitle, passageFacts, sourceReason, uniqueSlugs, vesselFacts } from '../src/lib/pageFacts.ts';
import { readTokens, siteName } from './site-build.mjs';

/**
 * Why a page or a figure is missing. `rule` and `host` are what the licence rule and the event-host rule leave out on purpose; the others are losses (a
 * file that cannot be read, a field that is not there, a page that has no description, a description out of bounds, a template that threw).
 */
export const LEFT_OUT_CODES = ['rule', 'host', 'missing-field', 'unreadable', 'no-description', 'bounds', 'template'];

/** Where each kind of page lives (`<dir>/<slug>/index.html`), the kind the app's hash names, and the heading its links go under. */
const KINDS = [
  { dir: 'commodity', hash: 'commodity', heading: 'Commodities' },
  { dir: 'passage', hash: 'chokepoint', heading: 'Passages' },
  { dir: 'vessel-class', hash: 'vessel', heading: 'Vessel classes' },
];
/** The headings of the lists of links of a page, by the kind of page they point to (the kinds that have no page yet are lists of names). */
const LINK_HEADING = { commodity: 'Commodities', chokepoint: 'Passages', vessel: 'Vessel classes', event: 'Events', route: 'Routes', country: 'Countries' };

/** The custom properties of `tokens.css` the stylesheet of the pages uses. */
export const PAGE_TOKENS = ['--ocean-0', '--ink-0', '--ink-1', '--ink-2', '--accent', '--chokepoint', '--alert', '--panel-solid', '--hairline', '--r-sm'];

// the system stack only: a page asks for no web font
const FONT = "system-ui,-apple-system,'Segoe UI',sans-serif";

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const message = (e) => (e instanceof Error ? e.message : String(e));
const attr = (tag, name) => new RegExp(`\\b${name}\\s*=\\s*"([^"]*)"`, 'i').exec(tag)?.[1];

// ---------------------------------------------------------------- reading the files

/**
 * The tracked files the pages are made from, under the repository's root. A file that cannot be read is `null` and gives one warning; nothing else is opened.
 * `html` and `css` are the page's own `web/index.html` and `web/src/styles/tokens.css`.
 */
export function readSiteData(repoRoot) {
  const warnings = [];
  const read = (rel, json, kind = 'data') => {
    try {
      const text = readFileSync(path.join(repoRoot, rel), 'utf8');
      return json ? JSON.parse(text) : text;
    } catch (e) {
      warnings.push({ kind, id: rel, code: 'unreadable', reason: `${rel} cannot be read: ${message(e)}` });
      return null;
    }
  };
  const site = {
    html: read('web/index.html'),
    css: read('web/src/styles/tokens.css'),
    sources: read('data/sources.json', true),
    index: read('data/commodities/index.json', true),
    chokepoints: read('data/freight/chokepoints.json', true),
    vessels: read('data/freight/vessel-classes.json', true),
    alerts: read('data/freight/alerts.json', true),
    // the lists the pages link to by name
    countries: read('data/countries/index.json', true),
    routes: read('data/freight/routes.json', true),
    events: read('data/freight/events.json', true),
    commodities: {},
    warnings,
  };
  for (const c of Array.isArray(site.index) ? site.index : []) site.commodities[c.id] = read(`data/commodities/${c.id}.json`, true, 'commodity');
  return site;
}

// ---------------------------------------------------------------- the site's own facts, read from its page

/** The brand, the canonical address, the icons and the colours, all read from the page's own files. Throws, naming what is missing. */
function siteContext(site) {
  if (typeof site.html !== 'string') throw new Error('web/index.html cannot be read');
  if (typeof site.css !== 'string') throw new Error('web/src/styles/tokens.css cannot be read');
  if (!Array.isArray(site.sources)) throw new Error('data/sources.json cannot be read');
  const name = siteName(site.html);
  const tags = site.html.match(/<link\b[^>]*>/gi) ?? [];
  const canonicalTag = tags.find((t) => /\brel\s*=\s*"canonical"/i.test(t));
  const canonical = canonicalTag ? attr(canonicalTag, 'href') : undefined;
  if (!canonical || !/^https:\/\/[^/]+\/(?:.*\/)?$/.test(canonical)) throw new Error('no canonical address ending in a slash in index.html');
  const icons = tags
    .filter((t) => /\brel\s*=\s*"(?:icon|apple-touch-icon)"/i.test(t))
    .map((t) => ({ rel: attr(t, 'rel'), href: attr(t, 'href'), type: attr(t, 'type'), sizes: attr(t, 'sizes') }))
    .filter((i) => i.href);
  const theme = (site.html.match(/<meta\b[^>]*>/gi) ?? []).find((t) => /\bname\s*=\s*"theme-color"/i.test(t));
  return {
    name,
    canonical,
    icons,
    themeColor: theme ? attr(theme, 'content') : undefined,
    tokens: readTokens(site.css, PAGE_TOKENS),
    registry: Object.fromEntries(site.sources.map((s) => [s.id, s])),
  };
}

// ---------------------------------------------------------------- the stylesheet and the sitemap

/** `pages.css`: one column of at most 44 rem, 24 px at the edges (16 px on a phone), the facts as tiles (two columns, one on a phone). */
export function renderCss(tokens) {
  const t = tokens;
  return [
    ':root{color-scheme:dark}',
    '*{box-sizing:border-box}',
    `html{background:${t['--ocean-0']};color:${t['--ink-0']}}`,
    `body{margin:0;min-height:100vh;font:15px/1.55 ${FONT}}`,
    'dd{margin:0}',
    `a{color:${t['--accent']};text-underline-offset:2px}`,
    `a:focus-visible{outline:2px solid ${t['--accent']};outline-offset:2px}`,
    '.site,main,footer{max-width:44rem;margin:0 auto;padding-left:24px;padding-right:24px}',
    '.site{padding-top:16px;font-size:14px}',
    `.site a{color:${t['--ink-1']};text-decoration:none}`,
    '.site a:hover{text-decoration:underline}',
    'main{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:16px}',
    'main>*{grid-column:1/-1}',
    'main>.head{grid-column:1;grid-row:1}',
    'main>.open{grid-column:2;grid-row:1;align-self:end;justify-self:end;margin-bottom:8px}',
    `.kicker{margin:28px 0 4px;font-size:11px;letter-spacing:.14em;text-transform:uppercase;font-weight:650;color:${t['--accent']}}`,
    `.k-passage .kicker{color:${t['--chokepoint']}}`,
    'h1{margin:0 0 8px;font-size:26px;line-height:1.2;font-weight:650}',
    `.lede{margin:0 0 8px;color:${t['--ink-1']}}`,
    `h2{margin:24px 0 10px;font-size:12px;letter-spacing:.08em;text-transform:uppercase;font-weight:650;color:${t['--ink-2']}}`,
    '.facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:0;padding:0;list-style:none}',
    `.fact{padding:10px 12px;background:${t['--panel-solid']};border:1px solid ${t['--hairline']};border-radius:${t['--r-sm']}}`,
    `.fact dt,.fact .l{font-size:12.5px;color:${t['--ink-1']}}`,
    '.fact .v{margin:2px 0 0;font-size:18px;font-weight:600;overflow-wrap:anywhere}',
    `.fact .s,.fact .n{margin:2px 0 0;font-size:12px;color:${t['--ink-2']}}`,
    '.prose .v{font-size:14px;font-weight:400}',
    `.alert{margin-top:24px;padding-left:12px;border-left:3px solid ${t['--alert']}}`,
    '.alert h2{margin-top:0}',
    '.links{display:flex;flex-wrap:wrap;gap:4px 18px;margin:0;padding:0;list-style:none;font-size:14px}',
    `.open{display:inline-block;padding:10px 16px;border:1px solid ${t['--accent']};border-radius:${t['--r-sm']};font-size:14px;font-weight:600;text-decoration:none}`,
    `footer{margin-top:32px;padding-top:16px;padding-bottom:40px;border-top:1px solid ${t['--hairline']};font-size:12px;color:${t['--ink-2']}}`,
    'footer p{margin:0 0 6px}',
    '@media (max-width:700px){main{display:block}.open{margin-top:24px}}',
    '@media (max-width:600px){.site,main,footer{padding-left:16px;padding-right:16px}h1{font-size:22px}.facts{grid-template-columns:minmax(0,1fr)}}',
  ].join('\n');
}

/** The sitemap: the root address and one `<loc>` per page, nothing else (the build date is not a fact of a page). */
export function renderSitemap(root, urls) {
  const loc = (u) => `  <url>\n    <loc>${esc(u)}</loc>\n  </url>`;
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${[root, ...urls].map(loc).join('\n')}\n</urlset>\n`;
}

// ---------------------------------------------------------------- one page

/** The relative address from a page (two folders deep) to a file of the site's root, from the `href` the root page gives it (`./favicon.svg`). */
const fromRoot = (href) => (/^(?:[a-z][a-z0-9+.-]*:|\/\/|\/)/i.test(href) ? href : `../../${href.replace(/^\.\//, '')}`);

/** One row of facts: `data-fact` holds the path the page read it from. */
function factRow(r, tag) {
  const label = r.label ? (tag === 'dl' ? `<dt>${esc(r.label)}</dt>` : `<p class="l">${esc(r.label)}</p>`) : '';
  const body = `${label}<${tag === 'dl' ? 'dd' : 'p'} class="v">${esc(r.value)}</${tag === 'dl' ? 'dd' : 'p'}><${tag === 'dl' ? 'dd' : 'p'} class="s">${esc(r.source)}</${tag === 'dl' ? 'dd' : 'p'}>`;
  const note = r.note ? `<${tag === 'dl' ? 'dd' : 'p'} class="n">${esc(r.note)}</${tag === 'dl' ? 'dd' : 'p'}>` : '';
  // a sentence is set as text, a figure as a figure
  const cls = r.kind === 'text' ? 'fact prose' : 'fact';
  return tag === 'dl' ? `<div class="${cls}" data-fact="${esc(r.fact)}">${body}${note}</div>` : `<li class="${cls}" data-fact="${esc(r.fact)}">${body}${note}</li>`;
}

function blockHtml(b) {
  const withLabels = b.rows.every((r) => r.label);
  const rows = b.rows.map((r) => factRow(r, withLabels ? 'dl' : 'ul')).join('');
  const list = withLabels ? `<dl class="facts">${rows}</dl>` : `<ul class="facts">${rows}</ul>`;
  const alert = b.heading === 'Active disruption';
  return `<section class="${alert ? 'alert' : 'block'}"><h2>${esc(b.heading)}</h2>${list}</section>`;
}

/**
 * The document of one page. `ctx` is the site's context (name, canonical, icons, theme colour), `page` is `{ dir, hash, slug, facts }` and `address(kind, id)`
 * gives the relative address of a page of this run, or null when there is none (the link is then a name only).
 */
export function renderPage(ctx, page, address) {
  const f = page.facts;
  const url = `${ctx.canonical}${page.dir}/${page.slug}/`;
  const title = pageTitle(f.title, ctx.name);
  const open = `../../${f.hash}`;
  const icons = ctx.icons.map((i) => `<link rel="${esc(i.rel)}" href="${esc(fromRoot(i.href))}"${i.type ? ` type="${esc(i.type)}"` : ''}${i.sizes ? ` sizes="${esc(i.sizes)}"` : ''}>`).join('\n');
  const ld = {
    '@context': 'https://schema.org',
    '@graph': [
      { '@type': 'WebPage', '@id': url, url, name: f.title, description: f.meta, inLanguage: 'en', isPartOf: { '@id': `${ctx.canonical}#website` } },
      {
        '@type': 'BreadcrumbList',
        itemListElement: [
          { '@type': 'ListItem', position: 1, name: ctx.name, item: ctx.canonical },
          { '@type': 'ListItem', position: 2, name: f.title, item: url },
        ],
      },
    ],
  };
  // the banner of a disruption that names the passage comes first
  const banner = f.blocks.filter((b) => b.heading === 'Active disruption').map(blockHtml).join('');
  const blocks = f.blocks.filter((b) => b.heading !== 'Active disruption').map(blockHtml).join('');
  const groups = [];
  for (const l of f.links) {
    let g = groups.find((x) => x.kind === l.kind);
    if (!g) groups.push((g = { kind: l.kind, items: [] }));
    const to = address(l.kind, l.id);
    g.items.push(to ? `<li><a href="${esc(to)}">${esc(l.name)}</a></li>` : `<li>${esc(l.name)}</li>`);
  }
  const links = groups.map((g) => `<section class="block"><h2>${esc(LINK_HEADING[g.kind] ?? g.kind)}</h2><ul class="links">${g.items.join('')}</ul></section>`).join('');
  const data = dataLine(f.sources, ctx.registry);
  return [
    '<!doctype html>',
    '<html lang="en">',
    '<head>',
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1">',
    ...(ctx.themeColor ? [`<meta name="theme-color" content="${esc(ctx.themeColor)}">`] : []),
    `<title>${esc(title)}</title>`,
    `<meta name="description" content="${esc(f.meta)}">`,
    `<link rel="canonical" href="${esc(url)}">`,
    icons,
    '<link rel="stylesheet" href="../../pages.css">',
    '<meta property="og:type" content="website">',
    `<meta property="og:site_name" content="${esc(ctx.name)}">`,
    `<meta property="og:title" content="${esc(title)}">`,
    `<meta property="og:description" content="${esc(f.meta)}">`,
    `<meta property="og:url" content="${esc(url)}">`,
    `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, '\\u003c')}</script>`,
    '</head>',
    `<body class="k-${page.dir}">`,
    `<header class="site"><a href="../../">${esc(ctx.name)}</a></header>`,
    '<main>',
    `<header class="head"><p class="kicker">${esc(f.kicker)}</p><h1>${esc(f.title)}</h1></header>`,
    banner,
    `<p class="lede">${esc(f.description)}</p>`,
    blocks,
    links,
    `<a class="open" href="${esc(open)}">Open on the map</a>`,
    '</main>',
    '<footer>',
    ...(data ? [`<p class="data">${esc(data)}</p>`] : []),
    `<p><a href="${esc(`${DOC}NOTICE.md`)}">Sources and licences: NOTICE.md</a> · ${esc(ctx.name)}</p>`,
    '</footer>',
    '</body>',
    '</html>',
  ]
    .filter((l) => l !== '')
    .join('\n')
    .concat('\n');
}

// ---------------------------------------------------------------- the warnings

const RULE_WHY = new Set(['link only', 'no permission', 'held back', 'derived from a source the rule leaves out', 'names a source the rule leaves out', 'note names a source the rule leaves out']);

/** The one warning of a page for the figures the facts say they left out, or null when none was. */
function leftWarning(kind, id, left) {
  if (!left.length) return null;
  const by = new Map();
  for (const l of left) {
    const k = `${l.why}${l.s ? ` (${l.s})` : ''}`;
    by.set(k, (by.get(k) ?? 0) + Math.max(1, l.n));
  }
  const loss = left.find((l) => !RULE_WHY.has(l.why) && l.why !== 'prose source not quoted');
  const code = loss ? 'missing-field' : left.some((l) => l.why !== 'prose source not quoted') ? 'rule' : 'host';
  const parts = [...by].map(([k, n]) => `${k} ${n}`);
  return { kind, id, code, reason: `figures left out: ${parts.join(', ')}` };
}

/** The line a build prints for a warning. */
export function formatWarning(w) {
  return `::warning::static pages: ${w.kind} ${w.id} left out: ${w.reason}`;
}

/** Why a vessel class has no page when its facts are null: the rule leaves out its only descriptions, or it has none, or none fits the bounds. */
function vesselCode(v, registry) {
  const candidates = [[v.size?.s ?? v.s, v.size?.n], [v.s, v.notes]]
    .map(([s, t]) => [s, t ? firstSentence(t) : null])
    .filter(([, t]) => t);
  if (!candidates.length) return { code: 'no-description', reason: 'the class has no sentence of its own to describe it' };
  if (candidates.every(([s, t]) => sourceReason(s, registry) || namesHeldSource(t))) return { code: 'rule', reason: 'the only sentences that describe it name a source the rule leaves out, or rest on one' };
  return { code: 'bounds', reason: 'no description of 50 to 200 characters can be made from its name' };
}

// ---------------------------------------------------------------- the whole site

/**
 * Every page, the stylesheet and the sitemap, in memory. `site` is what `readSiteData` returns (a test may replace a part of it).
 * `files` maps a path relative to the build folder to its text; `rootLinks` is the three runs of links the root document holds (the page's name and its
 * address relative to the root document); `pages` lists what was written; `warnings` is `{ kind, id, code, reason }`, `code` one of `LEFT_OUT_CODES`.
 */
export function buildPages(site, { render = renderPage } = {}) {
  const warnings = [...(site.warnings ?? [])];
  const none = (kind, id, code, reason) => ({ files: new Map(), warnings: [...warnings, { kind, id, code, reason }], rootLinks: [], pages: [] });
  let ctx;
  try {
    ctx = siteContext(site);
  } catch (e) {
    return none('site', 'index.html', 'unreadable', message(e));
  }
  const registry = ctx.registry;
  const list = (v) => (Array.isArray(v) ? v : []);
  const cat = {
    countries: list(site.countries).map((c) => ({ c: c.c, name: c.name })),
    commodities: list(site.index).map((c) => ({ id: c.id, name: c.name })),
    chokepoints: list(site.chokepoints),
    vessels: list(site.vessels),
    routes: list(site.routes).map((r) => ({ id: r.id, name: r.name })),
    events: list(site.events).map((e) => ({ id: e.id, title: e.title, chokepoints: e.chokepoints })),
  };
  const entries = {
    commodity: [...list(site.index)].sort((a, b) => (a.rank ?? 0) - (b.rank ?? 0)),
    passage: list(site.chokepoints),
    'vessel-class': list(site.vessels),
  };
  const facts = {
    commodity: (c) => commodityFacts(c, site.commodities?.[c.id] ?? null, registry, cat),
    passage: (c) => passageFacts(c, list(site.alerts), registry, cat),
    'vessel-class': (c) => vesselFacts(c, registry, cat),
  };
  for (const [what, v] of [['data/commodities/index.json', site.index], ['data/freight/chokepoints.json', site.chokepoints], ['data/freight/vessel-classes.json', site.vessels]])
    if (!Array.isArray(v) && !warnings.some((w) => w.id === what)) warnings.push({ kind: 'data', id: what, code: 'unreadable', reason: `${what} is not a list` });

  // first pass: the facts of every entry, so that a link knows which pages exist
  const pages = [];
  for (const k of KINDS) {
    const slugs = uniqueSlugs(entries[k.dir].map((e) => ({ id: e.id, name: e.name })));
    for (const e of entries[k.dir]) {
      try {
        const f = facts[k.dir](e);
        if (!f) {
          if (k.dir === 'vessel-class') warnings.push({ kind: k.dir, id: e.id, ...vesselCode(e, registry) });
          else if (!(k.dir === 'commodity' ? e.blurb : e.summary)) warnings.push({ kind: k.dir, id: e.id, code: 'no-description', reason: `it has no ${k.dir === 'commodity' ? 'blurb' : 'summary'}` });
          else warnings.push({ kind: k.dir, id: e.id, code: 'bounds', reason: 'no description of 50 to 200 characters can be made from its name' });
          continue;
        }
        const w = leftWarning(k.dir, e.id, f.left);
        if (w) warnings.push(w);
        if (k.dir === 'commodity' && site.commodities?.[e.id] == null && !warnings.some((x) => x.kind === 'commodity' && x.id === `data/commodities/${e.id}.json`))
          warnings.push({ kind: 'commodity', id: e.id, code: 'unreadable', reason: 'its file is missing: the page has its description and no figure' });
        pages.push({ ...k, id: e.id, slug: slugs.get(e.id), facts: f, name: f.title, path: `${k.dir}/${slugs.get(e.id)}/index.html`, url: `${ctx.canonical}${k.dir}/${slugs.get(e.id)}/` });
      } catch (err) {
        warnings.push({ kind: k.dir, id: e.id, code: 'template', reason: `the facts of the page could not be made: ${message(err)}` });
      }
    }
  }
  const address = (kind, id) => {
    const k = KINDS.find((x) => x.hash === kind);
    const p = k && pages.find((x) => x.dir === k.dir && x.id === id && x.html);
    return p ? `../../${p.dir}/${p.slug}/` : null;
  };
  // second pass: the documents; a template that throws leaves its own page out and the others stay
  for (const p of pages) {
    try {
      p.html = render(ctx, p, () => null);
    } catch (err) {
      warnings.push({ kind: p.dir, id: p.id, code: 'template', reason: `the template threw: ${message(err)}` });
      p.failed = true;
    }
  }
  for (const p of pages) {
    if (p.failed) continue;
    try {
      p.html = render(ctx, p, address);
    } catch (err) {
      warnings.push({ kind: p.dir, id: p.id, code: 'template', reason: `the template threw: ${message(err)}` });
      p.failed = true;
    }
  }
  const written = pages.filter((p) => !p.failed);
  if (pages.length > 0 && !written.length) return none('site', 'template', 'template', 'the template threw on every page: nothing is written');

  const files = new Map();
  for (const p of written) files.set(p.path, p.html);
  if (written.length) {
    files.set('pages.css', renderCss(ctx.tokens));
    files.set('sitemap.xml', renderSitemap(ctx.canonical, written.map((p) => p.url)));
  }
  const rootLinks = KINDS.map((k) => ({
    heading: k.heading,
    items: written.filter((p) => p.dir === k.dir).map((p) => ({ name: p.name, href: `./${p.dir}/${p.slug}/` })),
  })).filter((g) => g.items.length);
  return {
    files,
    warnings,
    rootLinks,
    pages: written.map(({ dir, hash, id, slug, name, path: rel, url, facts: f }) => ({ dir, kind: hash, id, slug, name, path: rel, url, facts: f })),
  };
}

// ---------------------------------------------------------------- writing

/**
 * Writes the files into the build folder in one pass, the sitemap last (it replaces the one Vite copied from `public/`, through a temporary file, so that it is
 * never half written). If a write fails, every file written and every folder made by this call is removed and the error is thrown; the sitemap of `public/` stays.
 * Returns the paths written.
 */
export function writePages(dist, files) {
  if (!existsSync(dist) || !statSync(dist).isDirectory()) throw new Error('the build folder does not exist');
  const root = path.resolve(dist);
  const ordered = [...files.entries()].sort(([a], [b]) => Number(a === 'sitemap.xml') - Number(b === 'sitemap.xml'));
  const wrote = [];
  const made = [];
  try {
    for (const [rel, text] of ordered) {
      const full = path.resolve(root, rel);
      if (path.isAbsolute(rel) || !full.startsWith(root + path.sep)) throw new Error(`${rel} is outside the build folder`);
      const missing = [];
      for (let d = path.dirname(full); !existsSync(d); d = path.dirname(d)) missing.push(d);
      mkdirSync(path.dirname(full), { recursive: true });
      made.push(...missing);
      if (rel === 'sitemap.xml') {
        const tmp = `${full}.tmp`;
        wrote.push(tmp);
        writeFileSync(tmp, text);
        renameSync(tmp, full);
        wrote.pop();
      } else {
        wrote.push(full);
        writeFileSync(full, text);
      }
    }
  } catch (e) {
    for (const f of wrote.reverse()) {
      try {
        unlinkSync(f);
      } catch {
        /* already gone */
      }
    }
    for (const d of [...made].sort((a, b) => b.length - a.length)) {
      try {
        rmdirSync(d);
      } catch {
        /* not empty or gone */
      }
    }
    throw e;
  }
  return ordered.map(([rel]) => rel);
}
