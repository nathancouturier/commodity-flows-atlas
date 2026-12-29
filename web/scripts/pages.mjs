/**
 * The static pages: one document for each commodity, passage, vessel class, route, event and country, and the three lists of routes, countries and events, written at build time from the data of the commit, with the page's own
 * description, its main figures with the publisher and the year beside each, a link into the app at the address the app writes, a canonical address,
 * and the sitemap that lists them. A page holds no script (but the JSON-LD block), no font and no image: one stylesheet, `pages.css`, whose colours are
 * read from `src/styles/tokens.css`. Its head names the picture that a shared link shows, the site's own, as the page's `index.html` states it.
 *
 * What a page says is `src/lib/pageFacts.ts` (the figures, written by the app's own functions, under the licence rule); this file reads the files, lays the
 * facts out, and writes nothing until `writePages`. `readSiteData` reads tracked files only: the page's own `index.html`, `src/styles/tokens.css`, the
 * registry, the lists of the data and the files of the six kinds (a country's profile, one file each). It never opens `raw/`, `pipeline/cache/`, a PortWatch file or the network.
 *
 * `buildPages(site)` returns, in memory, `{ files, warnings, rootLinks, pages }`: a page whose data lack what its kind needs is not written and not listed,
 * and a figure the rule left out is one warning for the page, never a failure. Only a defect of the generator itself (the page's own `index.html` or the
 * registry cannot be read, a template throws on every page) gives no file at all. `writePages` puts them in the build folder in one pass, the sitemap last,
 * and removes what it wrote if a write fails.
 */
import { existsSync, mkdirSync, readFileSync, renameSync, rmdirSync, statSync, unlinkSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { DOC } from '../src/lib/links.ts';
import { commodityFacts, countriesList, countryFacts, countryWhy, dataLine, eventFacts, eventsList, EVENT_PROSE_HOSTS, firstSentence, namesHeldSource, pageTitle, passageFacts, passageWhy, proseCredit, routeFacts, routesList, routeTitle, sourceReason, uniqueSlugs, vesselFacts } from '../src/lib/pageFacts.ts';
import { builtBy, canonicalOf, readTokens, siteName } from './site-build.mjs';

/**
 * Why a page or a figure is missing. `rule` and `host` are what the licence rule and the event-host rule leave out on purpose; the others are losses (a
 * file that cannot be read, a field that is not there, a page that has no description, a description out of bounds, a template that threw).
 */
export const LEFT_OUT_CODES = ['rule', 'host', 'missing-field', 'unreadable', 'no-description', 'bounds', 'template'];

/**
 * Where each kind of page lives (`<dir>/<slug>/index.html`), the kind the app's hash names, and the heading its links go under in the root document. A kind with
 * `root: false` has too many pages for the root document: it is reached through its list (`routes/`, `countries/`, `events/`).
 */
const KINDS = [
  { dir: 'commodity', hash: 'commodity', heading: 'Commodities' },
  { dir: 'passage', hash: 'chokepoint', heading: 'Passages' },
  { dir: 'vessel-class', hash: 'vessel', heading: 'Vessel classes' },
  { dir: 'route', hash: 'route', heading: 'Routes', root: false },
  { dir: 'event', hash: 'event', heading: 'Events', root: false },
  { dir: 'country', hash: 'country', heading: 'Countries', root: false },
];
/** The three list pages (`<dir>/index.html`) and the heading of the group of the root document that holds their links. */
const LISTS = [
  { dir: 'routes', of: 'route', title: 'Routes' },
  { dir: 'countries', of: 'country', title: 'Countries' },
  { dir: 'events', of: 'event', title: 'Events' },
];
const LISTS_HEADING = 'Lists';
/** The headings of the lists of links of a page, by the kind of page they point to (the kinds that have no page yet are lists of names). */
const LINK_HEADING = { commodity: 'Commodities', chokepoint: 'Passages', vessel: 'Vessel classes', event: 'Events', route: 'Routes', country: 'Countries' };

/** The custom properties of `tokens.css` the stylesheet of the pages uses. */
export const PAGE_TOKENS = ['--land-0', '--ink-0', '--ink-1', '--ink-2', '--accent', '--chokepoint-ink', '--alert-ink', '--panel-solid', '--hairline', '--r-sm'];

// system stacks only (a sans for the text, a serif for the titles): a page asks for no web font
const FONT = "system-ui,-apple-system,'Segoe UI',sans-serif";
const SERIF = "'Iowan Old Style','Palatino Linotype',Georgia,serif";

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const message = (e) => (e instanceof Error ? e.message : String(e));
const attr = (tag, name) => new RegExp(`\\b${name}\\s*=\\s*"([^"]*)"`, 'i').exec(tag)?.[1];

/** The tags of the preview a shared link shows, each with the attribute that names it: the picture, its type, size and words, and the kind of card. */
export const PREVIEW_TAGS = [
  ['property', 'og:image'],
  ['property', 'og:image:type'],
  ['property', 'og:image:width'],
  ['property', 'og:image:height'],
  ['property', 'og:image:alt'],
  ['name', 'twitter:card'],
  ['name', 'twitter:image'],
  ['name', 'twitter:image:alt'],
];
/**
 * The preview of the site, as `<meta>` lines for the head of a page: read from the page's own `index.html`, so that a page and the app show one picture, and written
 * back as it stands there (the value of a quoted attribute is already escaped). A tag that `index.html` lost is not written: the validator refuses the pages then.
 */
function previewLines(html) {
  const metas = html.match(/<meta\b[^>]*>/gi) ?? [];
  return PREVIEW_TAGS.flatMap(([by, key]) => {
    const value = attr(metas.find((t) => attr(t, by) === key) ?? '', 'content');
    return value ? [`<meta ${by}="${key}" content="${value}">`] : [];
  });
}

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
    // a country's profile, one file for each entry of the index; no other file of data/countries/ is read
    profiles: {},
    warnings,
  };
  for (const c of Array.isArray(site.index) ? site.index : []) site.commodities[c.id] = read(`data/commodities/${c.id}.json`, true, 'commodity');
  for (const c of Array.isArray(site.countries) ? site.countries : []) site.profiles[c.c] = read(`data/countries/profiles/${c.c}.json`, true);
  return site;
}

// ---------------------------------------------------------------- the site's own facts, read from its page

/** The brand, the canonical address, the icons, the preview and the colours, all read from the page's own files. Throws, naming what is missing. */
function siteContext(site) {
  if (typeof site.html !== 'string') throw new Error('web/index.html cannot be read');
  if (typeof site.css !== 'string') throw new Error('web/src/styles/tokens.css cannot be read');
  if (!Array.isArray(site.sources)) throw new Error('data/sources.json cannot be read');
  const name = siteName(site.html);
  const tags = site.html.match(/<link\b[^>]*>/gi) ?? [];
  const canonical = canonicalOf(site.html);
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
    preview: previewLines(site.html),
    tokens: readTokens(site.css, PAGE_TOKENS),
    registry: Object.fromEntries(site.sources.map((s) => [s.id, s])),
  };
}

// ---------------------------------------------------------------- the stylesheet and the sitemap

/** `pages.css`: one column of at most 44 rem, 24 px at the edges (16 px on a phone), the facts as tiles (two columns, one on a phone). */
export function renderCss(tokens) {
  const t = tokens;
  return [
    ':root{color-scheme:light}',
    '*{box-sizing:border-box}',
    `html{background:${t['--land-0']};color:${t['--ink-0']}}`,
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
    `.k-passage .kicker{color:${t['--chokepoint-ink']}}`,
    `h1{margin:0 0 8px;font-family:${SERIF};font-size:26px;line-height:1.2;font-weight:600}`,
    `.lede{margin:0 0 8px;color:${t['--ink-1']}}`,
    `h2{margin:24px 0 10px;font-family:${SERIF};font-size:12px;letter-spacing:.08em;text-transform:uppercase;font-weight:700;color:${t['--ink-2']}}`,
    '.facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:0;padding:0;list-style:none}',
    `.fact{padding:10px 12px;background:${t['--panel-solid']};border:1px solid ${t['--hairline']};border-radius:${t['--r-sm']}}`,
    `.fact dt,.fact .l{font-size:12.5px;color:${t['--ink-1']}}`,
    '.fact .v{margin:2px 0 0;font-size:18px;font-weight:600;overflow-wrap:anywhere}',
    `.fact .s,.fact .n{margin:2px 0 0;font-size:12px;color:${t['--ink-2']}}`,
    '.prose .v{font-size:14px;font-weight:400}',
    '.facts.one{grid-template-columns:minmax(0,1fr)}',
    `.srcl{margin:8px 0 0;font-size:13px;color:${t['--ink-2']}}`,
    '.index{margin:0;padding:0;list-style:none;font-size:14px}',
    '.index li{margin:0 0 6px}',
    `.index .n{margin-left:8px;font-size:12px;color:${t['--ink-2']}}`,
    `.alert{margin-top:24px;padding-left:12px;border-left:3px solid ${t['--alert-ink']}}`,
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

/** The relative address from a page (`up` is `../../` for a page two folders deep, `../` for a list) to a file of the site's root, from the `href` the root page gives it (`./favicon.svg`). */
const fromRoot = (href, up = '../../') => (/^(?:[a-z][a-z0-9+.-]*:|\/\/|\/)/i.test(href) ? href : `${up}${href.replace(/^\.\//, '')}`);

/** One row of facts: `data-fact` holds the path the page read it from. */
function factRow(r, tag, address, open) {
  // a label is a link to the page it names when that page is in the run
  const to = r.to && address ? address(r.to.kind, r.to.id) : null;
  const name = to ? `<a href="${esc(to)}">${esc(r.label)}</a>` : esc(r.label);
  const label = r.label ? (tag === 'dl' ? `<dt>${name}</dt>` : `<p class="l">${name}</p>`) : '';
  // the places of a route and the sentences of an event carry no source line of their own: the page's closing line and its source links say where they come from
  // the words of a line that name the application are a link to the page of the same thing there (the address of the page's "Open on the map" link)
  const value = r.inApp && open && r.value.includes(r.inApp) ? esc(r.value).replace(esc(r.inApp), `<a href="${esc(open)}">${esc(r.inApp)}</a>`) : esc(r.value);
  const body = `${label}<${tag === 'dl' ? 'dd' : 'p'} class="v">${value}</${tag === 'dl' ? 'dd' : 'p'}>${r.source ? `<${tag === 'dl' ? 'dd' : 'p'} class="s">${esc(r.source)}</${tag === 'dl' ? 'dd' : 'p'}>` : ''}`;
  const note = r.note ? `<${tag === 'dl' ? 'dd' : 'p'} class="n">${esc(r.note)}</${tag === 'dl' ? 'dd' : 'p'}>` : '';
  // a sentence is set as text, a figure as a figure
  const cls = r.kind === 'text' ? 'fact prose' : 'fact';
  return tag === 'dl' ? `<div class="${cls}" data-fact="${esc(r.fact)}">${body}${note}</div>` : `<li class="${cls}" data-fact="${esc(r.fact)}">${body}${note}</li>`;
}

/** Where an event's words come from: its source and the other pages it points to, as the app prints them. */
const sourceParagraph = (links) => `<p class="srcl">Source: ${links.map((l) => `<a href="${esc(l.url)}" rel="noopener noreferrer">${esc(l.label)} ↗</a>`).join(' · ')}</p>`;

function blockHtml(b, sourceLinks = [], address = null, open = '') {
  const withLabels = b.rows.every((r) => r.label);
  const rows = b.rows.map((r) => factRow(r, withLabels ? 'dl' : 'ul', address, open)).join('');
  // sentences with no label run the width of the page; a tile of them in half of it would be a narrow strip
  const one = b.rows.every((r) => r.kind === 'text' && !r.label) ? ' one' : '';
  const list = withLabels ? `<dl class="facts${one}">${rows}</dl>` : `<ul class="facts${one}">${rows}</ul>`;
  const alert = b.heading === 'Active disruption';
  const from = b.heading === 'Source' && sourceLinks.length ? sourceParagraph(sourceLinks) : '';
  return `<section class="${alert ? 'alert' : 'block'}"><h2>${esc(b.heading)}</h2>${list}${from}</section>`;
}

/** The JSON-LD block of a page: a web page and its breadcrumb, nothing that claims a licence, an author or a date. */
function jsonLd(ctx, { url, name }) {
  const ld = {
    '@context': 'https://schema.org',
    '@graph': [
      { '@type': 'WebPage', '@id': url, url, name: name.title, description: name.meta, inLanguage: 'en', isPartOf: { '@id': `${ctx.canonical}#website` } },
      {
        '@type': 'BreadcrumbList',
        itemListElement: [
          { '@type': 'ListItem', position: 1, name: ctx.name, item: ctx.canonical },
          { '@type': 'ListItem', position: 2, name: name.title, item: url },
        ],
      },
    ],
  };
  return `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, '\\u003c')}</script>`;
}

/** The head of a page or a list (`up` is the way back to the site's root: `../../` or `../`). */
function headLines(ctx, { up, url, title, name, meta }) {
  const icons = ctx.icons.map((i) => `<link rel="${esc(i.rel)}" href="${esc(fromRoot(i.href, up))}"${i.type ? ` type="${esc(i.type)}"` : ''}${i.sizes ? ` sizes="${esc(i.sizes)}"` : ''}>`).join('\n');
  return [
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1">',
    ...(ctx.themeColor ? [`<meta name="theme-color" content="${esc(ctx.themeColor)}">`] : []),
    `<title>${esc(title)}</title>`,
    `<meta name="description" content="${esc(meta)}">`,
    `<link rel="canonical" href="${esc(url)}">`,
    icons,
    `<link rel="stylesheet" href="${up}pages.css">`,
    '<meta property="og:type" content="website">',
    `<meta property="og:site_name" content="${esc(ctx.name)}">`,
    `<meta property="og:title" content="${esc(title)}">`,
    `<meta property="og:description" content="${esc(meta)}">`,
    `<meta property="og:url" content="${esc(url)}">`,
    ...ctx.preview,
    jsonLd(ctx, { url, name: { title: name, meta } }),
  ];
}

/** The footer of a page or a list: the closing line of credits, when there is one, the link to the notice and the author with the two addresses. */
function footerLines(ctx, data) {
  return [
    '<footer>',
    ...(data ? [`<p class="data">${esc(data)}</p>`] : []),
    `<p><a href="${esc(`${DOC}NOTICE.md`)}">Sources and licences: NOTICE.md</a> · ${esc(ctx.name)}</p>`,
    builtBy(),
    '</footer>',
  ];
}

const finish = (lines) => lines.filter((l) => l !== '').join('\n').concat('\n');

/**
 * The document of one page. `ctx` is the site's context (name, canonical, icons, theme colour), `page` is `{ dir, hash, slug, facts }` and `address(kind, id)`
 * gives the relative address of a page of this run, or null when there is none (the link is then a name only).
 */
export function renderPage(ctx, page, address) {
  const f = page.facts;
  const url = `${ctx.canonical}${page.dir}/${page.slug}/`;
  const title = pageTitle(f.title, ctx.name);
  const open = `../../${f.hash}`;
  // the banner of a disruption that names the passage comes first
  const sourceLinks = f.sourceLinks ?? [];
  const banner = f.blocks.filter((b) => b.heading === 'Active disruption').map((b) => blockHtml(b)).join('');
  const blocks = f.blocks.filter((b) => b.heading !== 'Active disruption').map((b) => blockHtml(b, sourceLinks, address, open)).join('');
  // links to the words' source when the page has no block that holds them
  const orphan = sourceLinks.length && !f.blocks.some((b) => b.heading === 'Source') ? `<section class="block"><h2>Source</h2>${sourceParagraph(sourceLinks)}</section>` : '';
  const groups = [];
  for (const l of f.links) {
    const key = l.group ?? l.kind;
    let g = groups.find((x) => x.key === key);
    if (!g) groups.push((g = { key, heading: l.group ?? LINK_HEADING[l.kind] ?? l.kind, items: [] }));
    const to = address(l.kind, l.id);
    g.items.push(to ? `<li><a href="${esc(to)}">${esc(l.name)}</a></li>` : `<li>${esc(l.name)}</li>`);
  }
  const links = groups.map((g) => `<section class="block"><h2>${esc(g.heading)}</h2><ul class="links">${g.items.join('')}</ul></section>`).join('');
  return finish([
    '<!doctype html>',
    '<html lang="en">',
    '<head>',
    ...headLines(ctx, { up: '../../', url, title, name: f.title, meta: f.meta }),
    '</head>',
    `<body class="k-${page.dir}">`,
    `<header class="site"><a href="../../">${esc(ctx.name)}</a></header>`,
    '<main>',
    `<header class="head"><p class="kicker">${esc(f.kicker)}</p><h1>${esc(f.title)}</h1></header>`,
    banner,
    f.description ? `<p class="lede">${esc(f.description)}</p>` : '',
    // the pages the description rests on, as the app prints them under it
    f.descriptionSource ? `<p class="srcl">${esc(f.descriptionSource)}</p>` : '',
    blocks,
    orphan,
    links,
    `<a class="open" href="${esc(open)}">Open on the map</a>`,
    '</main>',
    ...footerLines(ctx, dataLine(f.sources, ctx.registry)),
    '</body>',
    '</html>',
  ]);
}

/**
 * The document of a list page (`routes/index.html`, `events/index.html`): its description, then its groups of links to the pages of the run. `list` is the
 * list's facts, `page` is `{ dir, url }` and `address(kind, id)` gives the relative address of a page from the list, or null when the page is not in the run.
 */
export function renderList(ctx, page, list, address) {
  const title = pageTitle(list.title, ctx.name);
  const groups = list.groups
    .map((g) => {
      const items = g.items
        .map((i) => {
          const to = address(i.kind, i.id);
          return `<li>${to ? `<a href="${esc(to)}">${esc(i.name)}</a>` : esc(i.name)}${i.note ? `<span class="n">${esc(i.note)}</span>` : ''}</li>`;
        })
        .join('');
      return `<section class="block">${g.heading ? `<h2>${esc(g.heading)}</h2>` : ''}<ul class="index">${items}</ul></section>`;
    })
    .join('');
  return finish([
    '<!doctype html>',
    '<html lang="en">',
    '<head>',
    ...headLines(ctx, { up: '../', url: page.url, title, name: list.title, meta: list.meta }),
    '</head>',
    `<body class="k-${page.dir}">`,
    `<header class="site"><a href="../">${esc(ctx.name)}</a></header>`,
    '<main>',
    `<header class="head"><p class="kicker">${esc(list.kicker)}</p><h1>${esc(list.title)}</h1></header>`,
    `<p class="lede">${esc(list.description)}</p>`,
    groups,
    '</main>',
    ...footerLines(ctx, ''),
    '</body>',
    '</html>',
  ]);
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

/** Why a route has no page when its facts are null: it lacks what a page needs to say where it goes, or no description of 50 to 200 characters fits its name. */
function routeCode(r) {
  if (!r.name || !r.vclass || !r.from?.region || !r.to?.region) return { code: 'no-description', reason: 'the route has no name, no vessel class or no region at one of its ends' };
  return { code: 'bounds', reason: 'no description of 50 to 200 characters can be made from its name' };
}

/** The host of an address, or '' when it is not one. */
function hostOf(u) {
  try {
    return new URL(u).hostname;
  } catch {
    return '';
  }
}

/**
 * Why an event has no page when its facts are null: its source is on a host the atlas does not quote (the host is named: the listing of what the rule leaves out
 * reads it), it has no summary, its title or summary names a source the rule leaves out, or no description fits its title.
 */
function eventCode(e, registry) {
  const host = hostOf(e.src);
  if (!e.summary) return { code: 'no-description', reason: 'the event has no summary' };
  if (!proseCredit(e.src, registry)) {
    if (EVENT_PROSE_HOSTS[host]) return { code: 'rule', reason: `its source on ${host} does not pass the licence rule` };
    return { code: 'host', reason: `its source is on ${host || 'an address that is not one'}, a host whose terms are in no registry entry` };
  }
  if (namesHeldSource(e.title) || namesHeldSource(e.summary)) return { code: 'rule', reason: 'its title or its summary names a source the rule leaves out' };
  return { code: 'bounds', reason: 'no description of 50 to 200 characters can be made from its title' };
}

// ---------------------------------------------------------------- the whole site

/**
 * Every page, the stylesheet and the sitemap, in memory. `site` is what `readSiteData` returns (a test may replace a part of it).
 * `files` maps a path relative to the build folder to its text; `rootLinks` is the runs of links the root document holds (the page's name and its
 * address relative to the root document: the commodities, the passages, the vessel classes and the three lists); `pages` lists what was written and `lists`
 * the list pages; `warnings` is `{ kind, id, code, reason }`, `code` one of `LEFT_OUT_CODES`.
 */
export function buildPages(site, { render = renderPage, renderIndex = renderList } = {}) {
  const warnings = [...(site.warnings ?? [])];
  const none = (kind, id, code, reason) => ({ files: new Map(), warnings: [...warnings, { kind, id, code, reason }], rootLinks: [], pages: [], lists: [] });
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
    routes: list(site.routes).map((r) => ({ id: r.id, name: r.name, benchmark: !!r.benchmark })),
    events: list(site.events).map((e) => ({ id: e.id, title: e.title, chokepoints: e.chokepoints })),
  };
  const entries = {
    commodity: [...list(site.index)].sort((a, b) => (a.rank ?? 0) - (b.rank ?? 0)),
    passage: list(site.chokepoints),
    'vessel-class': list(site.vessels),
    route: list(site.routes),
    event: list(site.events),
    // an entry of the countries' index has its ISO code as `c`: the pages of a kind are found by `id`
    country: list(site.countries).map((c) => ({ ...c, id: c.c })),
  };
  const facts = {
    commodity: (c) => commodityFacts(c, site.commodities?.[c.id] ?? null, registry, cat),
    passage: (c) => passageFacts(c, list(site.alerts), registry, cat),
    'vessel-class': (c) => vesselFacts(c, registry, cat),
    route: (c) => routeFacts(c, { sources: registry, cat }),
    event: (c) => eventFacts(c, { sources: registry, cat }),
    country: (c) => countryFacts(c, site.profiles?.[c.id], { sources: registry, cat, commodities: site.commodities }),
  };
  for (const [what, v] of [['data/commodities/index.json', site.index], ['data/freight/chokepoints.json', site.chokepoints], ['data/freight/vessel-classes.json', site.vessels], ['data/freight/routes.json', site.routes], ['data/freight/events.json', site.events], ['data/countries/index.json', site.countries]])
    if (!Array.isArray(v) && !warnings.some((w) => w.id === what)) warnings.push({ kind: 'data', id: what, code: 'unreadable', reason: `${what} is not a list` });

  // first pass: the facts of every entry, so that a link knows which pages exist
  const pages = [];
  for (const k of KINDS) {
    // a country's address is its name, the ISO code when two names collapse; any other kind's is its id
    const slugs = uniqueSlugs(entries[k.dir].map((e) => ({ id: e.id, name: e.name ?? e.title })), k.dir === 'country' ? { first: 'name' } : {});
    for (const e of entries[k.dir]) {
      try {
        const f = facts[k.dir](e);
        if (!f) {
          if (k.dir === 'vessel-class') warnings.push({ kind: k.dir, id: e.id, ...vesselCode(e, registry) });
          else if (k.dir === 'route') warnings.push({ kind: k.dir, id: e.id, ...routeCode(e) });
          else if (k.dir === 'event') warnings.push({ kind: k.dir, id: e.id, ...eventCode(e, registry) });
          else if (k.dir === 'country') warnings.push({ kind: k.dir, id: e.id, ...countryWhy(e, site.profiles?.[e.id], { sources: registry, cat, commodities: site.commodities }) });
          else if (k.dir === 'passage') warnings.push({ kind: k.dir, id: e.id, ...passageWhy(e, list(site.alerts), registry, cat) });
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
    const p = k && pages.find((x) => x.dir === k.dir && x.id === id && x.html && !x.failed);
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

  // the lists, over the pages that exist: a page that was left out is not in them
  const routeById = new Map(list(site.routes).map((r) => [r.id, r]));
  const eventById = new Map(list(site.events).map((e) => [e.id, e]));
  const countryById = new Map(list(site.countries).map((c) => [c.c, c]));
  const ofList = {
    route: (mine) => routesList(mine.map((p) => ({ id: p.id, name: p.name, vclass: routeById.get(p.id).vclass })), cat.vessels),
    event: (mine) => eventsList(mine.map((p) => ({ id: p.id, name: p.name, kind: eventById.get(p.id).kind, date: eventById.get(p.id).date }))),
    country: (mine) => countriesList(mine.map((p) => ({ id: p.id, name: p.name, region: countryById.get(p.id).region ?? '' }))),
  };
  const fromList = (kind, id) => {
    const p = written.find((x) => x.hash === kind && x.id === id);
    return p ? `../${p.dir}/${p.slug}/` : null;
  };
  const lists = [];
  for (const L of LISTS) {
    try {
      const lf = written.length ? ofList[L.of](written.filter((p) => p.dir === L.of)) : null;
      if (!lf) continue;
      const page = { dir: L.dir, name: L.title, path: `${L.dir}/index.html`, url: `${ctx.canonical}${L.dir}/` };
      lists.push({ ...page, facts: lf, html: renderIndex(ctx, page, lf, fromList) });
    } catch (err) {
      warnings.push({ kind: 'list', id: L.dir, code: 'template', reason: `the list could not be made: ${message(err)}` });
    }
  }

  const files = new Map();
  for (const p of [...written, ...lists]) files.set(p.path, p.html);
  if (written.length) {
    files.set('pages.css', renderCss(ctx.tokens));
    files.set('sitemap.xml', renderSitemap(ctx.canonical, [...lists, ...written].map((p) => p.url)));
  }
  const rootLinks = [
    ...KINDS.filter((k) => k.root !== false).map((k) => ({
      heading: k.heading,
      items: written.filter((p) => p.dir === k.dir).map((p) => ({ name: p.name, href: `./${p.dir}/${p.slug}/` })),
    })),
    { heading: LISTS_HEADING, items: lists.map((l) => ({ name: l.name, href: `./${l.dir}/` })) },
  ].filter((g) => g.items.length);
  return {
    files,
    warnings,
    rootLinks,
    pages: written.map(({ dir, hash, id, slug, name, path: rel, url, facts: f }) => ({ dir, kind: hash, id, slug, name, path: rel, url, facts: f })),
    lists: lists.map(({ dir, name, path: rel, url, facts: f }) => ({ dir, name, path: rel, url, facts: f })),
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
