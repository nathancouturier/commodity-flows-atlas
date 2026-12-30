/**
 * The static pages the build writes (scripts/pages.mjs), over the real data of the repository: how many pages each kind gets (computed from the data and the
 * rule, never typed), what every page holds, the sitemap, the runs of links of the root document, what happens when a file is missing or a template throws,
 * and the order the plugin writes in. Reads files of the repository only (no browser, no build, no network): `node web/scripts/static-pages.test.mjs`.
 *
 * What depends on the data (a page that lost its description, a template that threw on real data) goes through `dataCheck`: with `PAGES_CHECKS=warn` (a
 * scheduled update) it is a `::warning::` line. What depends on the code alone (a rule on a made input) is an `assert` and always fails.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { BUDGET } from './check-size.mjs';
import { buildPages, formatWarning, LEFT_OUT_CODES, PAGE_TOKENS, PREVIEW_TAGS, readSiteData, renderCss, renderList, renderPage, renderSitemap, writePages } from './pages.mjs';
import { applyIntro, builtBy, noticeText, readTokens, siteBuild, siteName, TOKEN_NAMES } from './site-build.mjs';
import { CLAUSE_TAKEN, clausesOf, dataLine, HELD_BACK, hashFor, namesHeldSource, NOT_REPRINTED, pageTitle, printable, reprint, routeTitle, withoutPointer } from '../src/lib/pageFacts.ts';
import { checkedText, fmtEventDate } from '../src/lib/eventText.ts';
import { licenceShort } from '../src/lib/licence.ts';
import { fig as figText, pct } from '../src/lib/figureText.ts';
import { dataCheck } from './pages-checks.mjs';
import { pngSize } from './validate-pages.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '../..');
const pub = path.join(here, '../public');
const read = (rel) => fs.readFileSync(path.join(root, rel), 'utf8');
const J = (rel) => JSON.parse(read(rel));

const site = readSiteData(root);
const built = buildPages(site);
const registry = Object.fromEntries(site.sources.map((s) => [s.id, s]));
const NAME = siteName(site.html);
const CANONICAL = /<link rel="canonical" href="([^"]+)"/.exec(site.html)[1];
const KIND_DIR = { commodity: 'commodity', chokepoint: 'passage', vessel: 'vessel-class', route: 'route', event: 'event', country: 'country' };

/** The reason the generator gave for leaving an entry out, for the message of a check that needed its page. */
const whyNot = (kind, id) => built.warnings.find((w) => w.kind === kind && w.id === id)?.reason ?? 'no warning says why';
const hostOf = (u) => {
  try {
    return new URL(u).hostname;
  } catch {
    return '';
  }
};
const pageOf = (kind, id) => built.pages.find((p) => p.dir === kind && p.id === id);
const escHtml = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
/** An event whose page is written, whose words are Wikipedia's, and which names a passage and a country that have pages: chosen from the data, so that a re-check of one event (or the loss of one) changes the sample and no assertion. */
const SAMPLE = site.events.find((e) => hostOf(e.src) === 'en.wikipedia.org' && pageOf('event', e.id) && e.impact && e.checked && (e.countries ?? []).some((c) => pageOf('country', c)) && (e.chokepoints ?? []).some((c) => pageOf('passage', c)));
/** The text of the credit row and of the dates of an event page, from the event and the page's own formatting functions. */
const datesOf = (e) => `${fmtEventDate(e.date)}${e.end ? ` → ${fmtEventDate(e.end)}` : ''}`;
const textOf = (html) => html.replace(/<script[\s\S]*?<\/script>/g, ' ').replace(/<style[\s\S]*?<\/style>/g, ' ').replace(/<[^>]*>/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/\s+/g, ' ').trim();
const decode = (s) => s.replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const attrs = (html, tag, name) => [...html.matchAll(new RegExp(`<${tag}\\b[^>]*>`, 'gi'))].map((m) => new RegExp(`\\b${name}\\s*=\\s*"([^"]*)"`, 'i').exec(m[0])?.[1]).filter((v) => v !== undefined).map(decode);
const pageHtml = (p) => built.files.get(p.path);
// the held-back ids as the rule's own constant says them (page-facts.test.mjs checks the constant against the registry, id by id)
const stillHeld = (id) => HELD_BACK.includes(id);
const FORBIDDEN_LD = ['license', 'isBasedOn', 'creator', 'publisher', 'dateModified', 'datePublished'];

console.log(`pages written: ${built.pages.length} (${Object.values(KIND_DIR).map((d) => `${d} ${built.pages.filter((p) => p.dir === d).length}`).join(', ')}) and ${built.lists.length} lists; warnings printed by a build: ${built.warnings.length}`);

// ---------------------------------------------------------------- how many pages

test('the pages written are the entries of the data that have a description the rule lets through: counted from the data, the left-out ones listed', () => {
  const written = (dir) => built.pages.filter((p) => p.dir === dir).map((p) => p.id);
  const entries = { commodity: site.index, passage: site.chokepoints, 'vessel-class': site.vessels, route: site.routes, event: site.events, country: site.countries.map((c) => ({ ...c, id: c.c })) };
  for (const [dir, list] of Object.entries(entries)) {
    const lost = list.filter((e) => !written(dir).includes(e.id));
    const why = lost.map((e) => `${e.id} (${built.warnings.filter((w) => w.kind === dir && w.id === e.id).map((w) => w.code).join('/') || 'no warning'})`);
    console.log(`${dir}: ${written(dir).length} of ${list.length} written${lost.length ? `; left out: ${why.join(', ')}` : ''}`);
    // an entry that is not written has a warning that says why, and the page of an entry that has a description is lost only on purpose (the rule) or to a loss the warning names
    for (const e of lost) assert.ok(built.warnings.some((w) => w.kind === dir && w.id === e.id && LEFT_OUT_CODES.includes(w.code)), `${dir} ${e.id} is not written and no warning says why`);
    const lostNoReason = lost.filter((e) => !built.warnings.some((w) => w.kind === dir && w.id === e.id && ['rule', 'host', 'no-description', 'bounds'].includes(w.code)));
    dataCheck(lostNoReason.length === 0, `static pages: ${dir} pages lost for a reason that is not the rule or the description: ${lostNoReason.map((e) => e.id).join(', ')}`);
    assert.equal(new Set(written(dir)).size, written(dir).length, `${dir}: an id twice`);
  }
  assert.ok(built.pages.length > 0);
});

test('a passage whose summary names a held-back source and that has nothing else of its own is not written: no file, no sitemap entry, no link anywhere, one warning of the rule', () => {
  const sitemap = built.files.get('sitemap.xml');
  // the real data: the passages left out are those whose summary names a source the rule leaves out and that hold no banner, flow or limits; counted from the data
  const held = site.chokepoints.filter((c) => namesHeldSource(c.summary ?? ''));
  const noFigure = (c) => !(site.alerts ?? []).some((a) => a.chokepoints.includes(c.id)) && !(c.shares ?? []).length && !c.limits;
  for (const c of site.chokepoints) {
    const out = held.includes(c) && noFigure(c);
    const written = built.pages.some((p) => p.dir === 'passage' && p.id === c.id);
    if (out) {
      assert.ok(!written, `${c.id} is written`);
      assert.ok(built.warnings.some((w) => w.kind === 'passage' && w.id === c.id && w.code === 'rule'), `${c.id}: no warning of the rule`);
      assert.ok(![...built.files.keys()].some((f) => f.startsWith(`passage/${c.id}/`)));
      assert.ok(!sitemap.includes(`/passage/${c.id}/`));
      assert.ok(!built.rootLinks.flatMap((g) => g.items).some((i) => i.href === `./passage/${c.id}/`));
      assert.ok(![...built.files.entries()].some(([f, h]) => f.endsWith('.html') && h.includes(`/passage/${c.id}/`)), `${c.id}: a page links to it`);
    }
  }
  console.log(`passages written: ${built.pages.filter((p) => p.dir === 'passage').length} of ${site.chokepoints.length}; left out by the rule: ${held.filter(noFigure).map((c) => c.id).join(', ')}`);
  // made: the Bosporus with the sentence of the others and nothing of its own is left out; the routes and events that name it keep its name without a link
  const portwatch = 'One of the 28 passages counted by IMF PortWatch.';
  const chokepoints = site.chokepoints.map((c) => (c.id === 'bosphorus' ? { ...c, summary: portwatch, shares: [], limits: undefined, limitsSrc: undefined, estimates: [] } : c));
  const r = buildPages({ ...site, chokepoints, alerts: (site.alerts ?? []).filter((a) => !a.chokepoints.includes('bosphorus')) });
  assert.ok(!r.pages.some((p) => p.dir === 'passage' && p.id === 'bosphorus'));
  assert.equal(r.pages.filter((p) => p.dir === 'passage').length, built.pages.filter((p) => p.dir === 'passage').length - 1);
  assert.ok(r.warnings.some((w) => w.kind === 'passage' && w.id === 'bosphorus' && w.code === 'rule' && /links alone do not make a page/.test(w.reason)));
  assert.ok(!r.files.get('sitemap.xml').includes('/passage/bosphorus/'));
  assert.ok(!r.rootLinks.flatMap((g) => g.items).some((i) => i.href === './passage/bosphorus/'));
  assert.ok(![...r.files.entries()].some(([f, h]) => f.endsWith('.html') && h.includes('/passage/bosphorus/')), 'no page links to the passage left out');
  assert.ok(!/IMF PortWatch|PortWatch/.test([...r.files.entries()].filter(([f]) => f.startsWith('passage/')).map(([, h]) => h).join('')), 'no passage page names PortWatch');
  // the same passage with a banner of its own has a page again, without the sentence
  const bannered = buildPages({ ...site, chokepoints, alerts: [...(site.alerts ?? []), { id: 'tst-bosphorus', title: 'Closed', since: '2026-03-01', severity: 'high', text: 'The strait is closed.', src: 'https://en.wikipedia.org/wiki/Bosphorus', chokepoints: ['bosphorus'] }] });
  const page = bannered.pages.find((p) => p.dir === 'passage' && p.id === 'bosphorus');
  if (page) assert.ok(!/PortWatch/.test(bannered.files.get(page.path)) && page.facts.description === '');
  else assert.ok(!(site.sources ?? []).some((x) => x.id === 'wikipedia'), 'the page is written when its banner can be quoted');
});

test('every warning has a kind, an id, a code of the fixed list and a reason, and prints as a ::warning:: line; a build of the real data has no template or unreadable-file warning', () => {
  for (const w of built.warnings) {
    assert.ok(w.kind && w.id && w.reason, JSON.stringify(w));
    assert.ok(LEFT_OUT_CODES.includes(w.code), `${w.code} is not in LEFT_OUT_CODES`);
    assert.match(formatWarning(w), /^::warning::static pages: \S+ \S+ left out: .+/);
  }
  assert.deepEqual([...LEFT_OUT_CODES], ['rule', 'host', 'missing-field', 'unreadable', 'no-description', 'bounds', 'template']);
  const bad = built.warnings.filter((w) => ['template', 'unreadable'].includes(w.code));
  dataCheck(bad.length === 0, `static pages: ${bad.map((w) => `${w.kind} ${w.id}: ${w.reason}`).join('; ')}`);
});

// ---------------------------------------------------------------- what every page holds

test('every page has one h1, a title, a description of 50 to 200 characters, a canonical address equal to its sitemap entry, and one JSON-LD block of WebPage and BreadcrumbList only', () => {
  const sitemapLocs = [...built.files.get('sitemap.xml').matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => decode(m[1]));
  for (const p of built.pages) {
    const html = pageHtml(p);
    const where = `${p.dir}/${p.slug}`;
    assert.equal((html.match(/<h1[ >]/g) ?? []).length, 1, `${where}: one h1`);
    assert.equal(textOf(/<h1[^>]*>([\s\S]*?)<\/h1>/.exec(html)[1]), p.name, where);
    assert.equal(decode(/<title>([^<]*)<\/title>/.exec(html)[1]), pageTitle(p.name, NAME), `${where}: title`);
    const desc = decode(/<meta name="description" content="([^"]*)"/.exec(html)[1]);
    assert.ok(desc.length >= 50 && desc.length <= 200, `${where}: description of ${desc.length} characters`);
    assert.equal(desc, p.facts.meta, `${where}: the meta description is the one pageFacts makes`);
    const canonical = decode(/<link rel="canonical" href="([^"]*)"/.exec(html)[1]);
    assert.equal(canonical, `${CANONICAL}${p.dir}/${p.slug}/`, `${where}: canonical is the address under the site's`);
    assert.ok(sitemapLocs.includes(canonical), `${where}: canonical is in the sitemap`);
    for (const [prop, v] of [['og:title', pageTitle(p.name, NAME)], ['og:description', p.facts.meta], ['og:url', canonical], ['og:site_name', NAME], ['og:type', 'website']]) {
      const m = new RegExp(`<meta property="${prop}" content="([^"]*)"`).exec(html);
      assert.ok(m && decode(m[1]) === v, `${where}: ${prop}`);
    }
    assert.match(html, /<html lang="en">/);
    // the one JSON-LD block: two types, none of the keys that claim a licence, an author or a date
    const blocks = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)];
    assert.equal(blocks.length, 1, `${where}: one JSON-LD block`);
    const ld = JSON.parse(blocks[0][1]);
    const types = [];
    const keys = [];
    (function walk(v) {
      if (Array.isArray(v)) return v.forEach(walk);
      if (v && typeof v === 'object')
        for (const [k, x] of Object.entries(v)) {
          keys.push(k);
          if (k === '@type') types.push(x);
          walk(x);
        }
    })(ld);
    assert.deepEqual([...types].sort(), ['BreadcrumbList', 'ListItem', 'ListItem', 'WebPage'], `${where}: types`);
    for (const k of FORBIDDEN_LD) assert.ok(!keys.includes(k), `${where}: JSON-LD has ${k}`);
    assert.equal(ld['@graph'].find((n) => n['@type'] === 'WebPage').url, canonical);
  }
});

test('every page and every list gives a shared link the preview of the atlas: the picture with its absolute address, type, size and words, and the card, each tag once and as index.html has it', () => {
  const tag = (html, by, key) => [...html.matchAll(/<meta\b[^>]*>/g)].map((m) => m[0]).filter((t) => t.includes(`${by}="${key}"`)).map((t) => decode(/content="([^"]*)"/.exec(t)[1]));
  const want = PREVIEW_TAGS.map(([by, key]) => [by, key, tag(site.html, by, key)]);
  assert.deepEqual(PREVIEW_TAGS.map(([, key]) => key), ['og:image', 'og:image:type', 'og:image:width', 'og:image:height', 'og:image:alt', 'twitter:card', 'twitter:image', 'twitter:image:alt']);
  for (const [, key, values] of want) assert.ok(values.length === 1 && values[0].trim(), `index.html has ${key} once`);
  // what the tags say is the picture that the build publishes
  const of = Object.fromEntries(want.map(([, key, values]) => [key, values[0]]));
  const size = pngSize(fs.readFileSync(path.join(pub, 'og.png')));
  assert.equal(of['og:image'], `${CANONICAL}og.png`);
  assert.deepEqual([of['og:image:type'], of['og:image:width'], of['og:image:height']], ['image/png', String(size.w), String(size.h)]);
  assert.deepEqual(size, { w: 1200, h: 630 });
  assert.equal(of['twitter:card'], 'summary_large_image');
  assert.equal(of['twitter:image'], of['og:image']);
  let checked = 0;
  for (const [file, html] of built.files) {
    if (!file.endsWith('.html')) continue;
    const head = html.slice(0, html.indexOf('</head>'));
    for (const [by, key, values] of want) assert.deepEqual(tag(head, by, key), values, `${file}: ${key}`);
    checked++;
  }
  assert.equal(checked, built.pages.length + built.lists.length, 'every document of the run was read');
  console.log(`preview of a shared link: ${checked} pages read (${built.pages.length} pages and ${built.lists.length} lists)`);
  // an index.html that lost a tag: the pages are written without it (the validator refuses them), and words with an ampersand are not escaped twice
  const less = buildPages({ ...site, html: site.html.replace(/<meta property="og:image" [^>]*>/, '').replace(/(<meta property="og:image:alt" content=")[^"]*/, '$1Sea lanes &amp; ports') });
  assert.equal(less.files.size, built.files.size);
  const one = less.files.get('commodity/copper/index.html') ?? [...less.files.values()][0];
  assert.deepEqual(tag(one, 'property', 'og:image'), []);
  assert.match(one, /<meta property="og:image:alt" content="Sea lanes &amp; ports">/);
});

test('a page holds no script but its JSON-LD, no event attribute, no font, no image and no outside stylesheet', () => {
  for (const p of built.pages) {
    const html = pageHtml(p);
    const where = `${p.dir}/${p.slug}`;
    const scripts = html.match(/<script\b[^>]*>/g) ?? [];
    assert.deepEqual(scripts, ['<script type="application/ld+json">'], `${where}: scripts`);
    assert.ok(!/\son[a-z]+\s*=/i.test(html.replace(/<script[\s\S]*?<\/script>/g, '')), `${where}: an event attribute`);
    assert.ok(!/<img\b|<picture\b|<video\b|<iframe\b|<object\b|<embed\b|<style\b|@font-face|<link[^>]*rel="(?:preload|prefetch|preconnect|modulepreload)"/i.test(html), `${where}: an image, a font or a preload`);
    const sheets = attrs(html, 'link', 'href').filter((_, i) => /rel="stylesheet"/.test([...html.matchAll(/<link\b[^>]*>/g)][i][0]));
    assert.deepEqual(sheets, ['../../pages.css'], `${where}: one stylesheet`);
  }
});

test('the link "Open on the map" is the one link into the app, at the hash the app writes for the page', () => {
  for (const p of built.pages) {
    const html = pageHtml(p);
    const where = `${p.dir}/${p.slug}`;
    const open = [...html.matchAll(/<a\b[^>]*>([\s\S]*?)<\/a>/g)].filter((m) => textOf(m[1]) === 'Open on the map');
    assert.equal(open.length, 1, `${where}: one link`);
    const href = decode(/href="([^"]*)"/.exec(open[0][0])[1]);
    assert.equal(href, `../../${hashFor(p.kind, p.id)}`, where);
    assert.equal(p.facts.hash, hashFor(p.kind, p.id), where);
    assert.equal(KIND_DIR[p.kind], p.dir);
    // nothing else on the page goes to the app with a hash, but the page of the same thing: the link and the closing lines of the lists that go on there
    const intoApp = attrs(html, 'a', 'href').filter((h) => h.startsWith('../../#'));
    const goesOn = p.facts.blocks.flatMap((b) => b.rows).filter((r) => r.inApp).length;
    assert.deepEqual(intoApp, Array(1 + goesOn).fill(href), `${where}: links into the app`);
  }
});

test('every relative link and every icon of a page resolves to a file of the run, of web/public, or the root document', () => {
  const exists = (rel) => rel === '' || built.files.has(rel) || fs.existsSync(path.join(pub, rel)) || (rel === 'index.html' && fs.existsSync(path.join(here, '../index.html')));
  let checked = 0;
  for (const p of built.pages) {
    const html = pageHtml(p);
    for (const [tag, name] of [['a', 'href'], ['link', 'href']]) {
      for (const h of attrs(html, tag, name)) {
        if (/^(?:[a-z][a-z0-9+.-]*:|#)/i.test(h)) continue;
        const clean = h.split('#')[0];
        let rel = path.posix.normalize(path.posix.join(`${p.dir}/${p.slug}`, clean));
        if (rel === '.' || rel === './') rel = '';
        else if (clean.endsWith('/')) rel = `${rel.replace(/\/$/, '')}/index.html`;
        assert.ok(exists(rel), `${p.dir}/${p.slug}: ${h} does not resolve to a file (${rel})`);
        checked++;
      }
    }
  }
  assert.ok(checked > 300, 'links were checked');
});

/** The value a `data-fact` path points to, read from the data: false when there is none. */
function factExists(fact) {
  const [kind, id, ...tail] = fact.split(':');
  const rest = tail.join(':');
  if (kind === 'alert') return J('data/freight/alerts.json').some((a) => a.id === id);
  if (kind === 'commodity') {
    const d = site.commodities[id];
    if (!d) return false;
    let m = /^summary\.(\w+)$/.exec(rest);
    if (m) return !!d.summary?.[m[1]];
    m = /^(.+)\.(?:rows\.(\d+)|caveat)$/.exec(rest);
    if (!m) return false;
    const table = m[1] === 'refinery' ? d.refinery : (d[m[1]] ?? d.extra?.find((x) => x.key === m[1])?.table);
    // `caveat` is the warning of a table about one country, printed under the rows when none of them is the country's
    return m[2] === undefined ? !!table?.caveat : !!table?.rows?.[Number(m[2])];
  }
  if (kind === 'chokepoint') {
    const cp = site.chokepoints.find((c) => c.id === id);
    if (!cp) return false;
    if (rest === 'limits') return !!cp.limits;
    // the credit of a summary adapted from a Wikipedia article: there is one when a page the summary rests on is one
    if (rest === 'credit') return !!cp.summarySrc?.some((x) => /^wikipedia/.test(x.s) || hostOf(x.url) === 'en.wikipedia.org');
    const m = /^shares\.(\d+)\.f$/.exec(rest);
    return !!(m && cp.shares?.[Number(m[1])]?.f);
  }
  if (kind === 'route') {
    const r = site.routes.find((c) => c.id === id);
    if (!r) return false;
    if (rest === 'from' || rest === 'to') return !!r[rest]?.region;
    if (rest === 'notes' || rest === 'cargoNote') return !!r[rest];
    if (rest === 'shareCommodity' || rest === 'shareClass') return !!r[rest];
    const m = /^shares\.(\d+)\.f$/.exec(rest) ?? /^history\.(\d+)$/.exec(rest);
    return !!(m && (rest.startsWith('history') ? r.history?.[Number(m[1])] : r.shares?.[Number(m[1])]?.f));
  }
  if (kind === 'event') {
    const e = site.events.find((c) => c.id === id);
    if (!e) return false;
    if (rest === 'summary' || rest === 'impact') return !!e[rest];
    if (rest === 'checked') return !!e.checked;
    // the credit is there when the main page, one of the other pages or the words name Wikipedia
    return rest === 'credit' && (hostOf(e.src) === 'en.wikipedia.org' || (e.also ?? []).some((x) => hostOf(x.url) === 'en.wikipedia.org') || /\bWikipedia\b/.test(`${e.title} ${e.summary} ${e.impact ?? ''}`));
  }
  if (kind === 'country') {
    // the note on the cargoes that customs data probably count twice
    if (rest === 'twice') return !!site.profiles[id]?.twice?.text;
    const m = /^(exports|imports|production)\.(\d+|more)$/.exec(rest);
    // `more` is the closing line of a list that goes on past the five lines the page prints
    if (m && m[2] === 'more') return (site.profiles[id]?.[m[1]]?.length ?? 0) > 5;
    return !!(m && site.profiles[id]?.[m[1]]?.[Number(m[2])]);
  }
  const v = site.vessels.find((c) => c.id === id);
  if (!v) return false;
  if (['size', 'size.typical'].includes(rest)) return !!v.size;
  if (rest === 'speed') return !!v.speed;
  if (rest === 'fleet') return !!v.fleet;
  if (rest === 'notes') return !!v.notes;
  let m = /^constraints\.(\d+)$/.exec(rest);
  if (m) return !!v.constraints?.[Number(m[1])];
  m = /^canals\.(suez|panama)$/.exec(rest);
  return !!(m && v.canals?.[m[1]]);
}

test('every figure carries a data-fact path that exists in the data, and its closing line names every source of the page', () => {
  let n = 0;
  for (const p of built.pages) {
    const html = pageHtml(p);
    const where = `${p.dir}/${p.slug}`;
    const paths = attrs(html, 'div', 'data-fact').concat(attrs(html, 'li', 'data-fact'));
    const rows = p.facts.blocks.flatMap((b) => b.rows);
    assert.deepEqual(paths.sort(), rows.map((r) => r.fact).sort(), `${where}: the data-fact paths are the rows of the facts`);
    for (const f of paths) {
      assert.ok(factExists(f), `${where}: ${f} is not in the data`);
      n++;
    }
    // the closing line
    const line = decode(/<p class="data">([\s\S]*?)<\/p>/.exec(html)?.[1] ?? '');
    const ids = [...new Set(rows.flatMap((r) => r.refs.map((x) => x.s)))];
    for (const id of ids) assert.ok(p.facts.sources.includes(id), `${where}: ${id} is a source of a row and not of the page`);
    // no figure of a source the licence rule leaves out is on a page, and no figure is on it without a year
    for (const r of rows) {
      for (const ref of r.refs) {
        assert.equal(printable(registry[ref.s]), true, `${where}: ${r.fact} rests on ${ref.s}, which the rule leaves out`);
        // the held-back ids are checked here without the constant that holds them, so that emptying it is seen (the US ids leave when the registry quotes a page read and its date: page-facts.test.mjs)
        assert.ok(!stillHeld(ref.s), `${where}: ${r.fact} rests on ${ref.s}, which is held back`);
        assert.ok(!/^baltic/.test(ref.s), `${where}: a Baltic source`);
      }
      if (['tile', 'row', 'fig'].includes(r.kind)) assert.ok(r.refs.every((x) => x.y != null && x.y !== ''), `${where}: ${r.fact} has no year`);
    }
    if (!p.facts.sources.length) assert.equal(line, '', `${where}: a page with no source has no Data line`);
    for (const id of p.facts.sources) assert.ok(line.includes(registry[id].cite ?? registry[id].publisher), `${where}: the closing line does not name ${id} (${registry[id].cite ?? registry[id].publisher})`);
    assert.equal(line, dataLine(p.facts.sources, registry), where);
    assert.match(html, /<a href="[^"]*NOTICE\.md">Sources and licences: NOTICE\.md<\/a>/, where);
  }
  assert.ok(n > 100, 'figures were checked');
});

test('every page and every list names the author once, in its footer, with the two addresses', () => {
  const line = builtBy();
  for (const p of [...built.pages, ...built.lists]) {
    const html = pageHtml(p);
    assert.equal(html.split(line).length, 2, `${p.path}: the line of the author, once`);
    assert.ok(html.indexOf(line) > html.indexOf('<footer>') && html.indexOf(line) < html.indexOf('</footer>'), `${p.path}: in the footer`);
  }
});

test('every page that prints a figure or a sourced text ends with one line of credits; a passage names every publisher of the pages its summary rests on, with the licence short name', () => {
  const line = (p) => decode(/<p class="data">([\s\S]*?)<\/p>/.exec(pageHtml(p))?.[1] ?? '');
  let figures = 0;
  let summaries = 0;
  for (const p of built.pages) {
    const f = p.facts;
    const rows = f.blocks.flatMap((b) => b.rows);
    // a figure (a tile, a row, a published figure, a size band), a text that carries a source, or a summary that rests on pages
    const prints = rows.some((r) => ['tile', 'row', 'fig', 'range'].includes(r.kind) || r.refs.length > 0) || !!f.descriptionSource;
    if (prints) {
      figures++;
      assert.ok(line(p).length > 0, `${p.dir}/${p.slug}: prints a figure or a sourced text and has no closing line`);
    }
    if (p.dir !== 'passage' || !f.description) continue;
    // the summary of a passage: the pages it rests on are the data's own (`summarySrc`), none is the passage's own source
    const cp = site.chokepoints.find((c) => c.id === p.id);
    summaries++;
    assert.ok(cp.summarySrc?.length, `${p.id}: a summary is printed with no page it rests on`);
    for (const x of cp.summarySrc) {
      assert.ok(f.sources.includes(x.s), `${p.id}: ${x.s} is a page of the summary and not a source of the page`);
      // a source that has a citation is named by it (its publisher's own form), any other by its publisher and the licence short name
      const credit = registry[x.s].cite ?? `${registry[x.s].publisher} (${licenceShort(registry[x.s].licence)})`;
      assert.ok(line(p).includes(credit), `${p.id}: the closing line does not carry "${credit}"`);
      assert.ok(f.descriptionSource.includes(x.label), `${p.id}: the line under the summary does not name ${x.label}`);
    }
    // a Wikipedia article among the pages: the credit of adapted text, as an event page has it
    const wiki = cp.summarySrc.some((x) => /^wikipedia/.test(x.s) || hostOf(x.url) === 'en.wikipedia.org');
    assert.equal(rows.some((r) => r.fact === `chokepoint:${p.id}:credit` && /^Text adapted from Wikipedia/.test(r.value)), wiki, `${p.id}: the credit of text adapted from Wikipedia`);
    assert.ok(!(cp.s !== 'atlas' && f.sources.includes(cp.s) && !cp.summarySrc.some((x) => x.s === cp.s) && !rows.some((r) => r.refs.some((x) => x.s === cp.s))), `${p.id}: the passage's own source is credited and nothing of it is printed`);
  }
  dataCheck(summaries > 0, 'static pages: no passage page prints a summary');
  assert.ok(figures > 100, 'pages that print a figure were checked');
});

test('the closing line of a page whose figures come from two sources names both, with the licence short name each carries in the registry', () => {
  const two = built.pages.filter((p) => new Set(p.facts.sources).size >= 2);
  assert.ok(two.length > 0, 'a real page rests on two sources');
  for (const p of two.slice(0, 20)) {
    const line = decode(/<p class="data">([\s\S]*?)<\/p>/.exec(pageHtml(p))[1]);
    for (const id of p.facts.sources) assert.ok(line.includes(registry[id].cite ?? registry[id].publisher), `${p.dir}/${p.slug}: ${id}`);
  }
  // a made page, two made sources
  const reg = { a: { id: 'a', publisher: 'Alpha Agency', licence: 'CC BY 4.0' }, b: { id: 'b', publisher: 'Beta Board', licence: 'Etalab Open Licence 2.0' } };
  const ctx = madeCtx(reg);
  const html = renderPage(ctx, madePage({ sources: ['a', 'b'] }), () => null);
  const line = decode(/<p class="data">([\s\S]*?)<\/p>/.exec(html)[1]);
  assert.ok(line.includes('Alpha Agency') && line.includes('Beta Board'), line);
});

test('no figure is typed in the template: what a page says outside the words of its facts holds no digit', () => {
  for (const p of built.pages) {
    const f = p.facts;
    const body = /<body[\s\S]*<\/body>/.exec(pageHtml(p))[0];
    let text = ` ${textOf(body)} `;
    // the words of a row that link into the app are a link of their own in the document: the words before and after them are known texts
    const valueParts = (r) => (r.inApp && r.value.includes(r.inApp) ? [r.value.slice(0, r.value.indexOf(r.inApp)), r.inApp, r.value.slice(r.value.indexOf(r.inApp) + r.inApp.length)].map((x) => x.trim()) : [r.value]);
    const known = [f.title, f.kicker, f.description, f.descriptionSource ?? '', ...f.blocks.flatMap((b) => [b.heading, ...b.rows.flatMap((r) => [r.label, ...valueParts(r), r.source, r.note ?? ''])]), ...f.links.map((l) => l.name), ...f.links.flatMap((l) => (l.group ? [l.group] : [])), ...(f.sourceLinks ?? []).map((l) => l.label), dataLine(f.sources, registry), NAME];
    // the page's own text has its spaces folded (a figure keeps no break inside it), the facts' have not
    for (const s of known.filter(Boolean).map((k) => k.replace(/\s+/g, ' ')).sort((a, b) => b.length - a.length)) text = text.split(s).join(' ');
    assert.ok(!/\d/.test(text), `${p.dir}/${p.slug}: text that is neither in the facts nor a fixed word holds a digit: "${text.replace(/\s+/g, ' ').trim().slice(0, 120)}"`);
  }
});

// ---------------------------------------------------------------- the fixed words

function madeCtx(reg = {}) {
  return { name: 'Made Site', canonical: 'https://example.invalid/site/', icons: [{ rel: 'icon', href: './favicon.svg', type: 'image/svg+xml' }], themeColor: undefined, preview: [], tokens: readTokens(site.css, PAGE_TOKENS), registry: reg };
}
function madePage(over = {}) {
  const facts = {
    title: 'Alpha', kicker: 'Kind · Part', description: 'Beta gamma.', meta: 'Alpha: a made page with words only, to read what the template says by itself.',
    blocks: [{ heading: 'Parts', rows: [{ label: 'One', value: 'Two', source: 'Three · Four', note: 'Five', fact: 'x:y:z', kind: 'tile', refs: [{ s: 'a', y: 1 }] }] }],
    links: [{ kind: 'commodity', id: 'c', name: 'Gamma' }, { kind: 'event', id: 'e', name: 'Delta' }],
    hash: '#sel=thing:alpha', sources: ['a'], left: [], ...over,
  };
  return { dir: 'commodity', hash: 'commodity', id: 'alpha', slug: 'alpha', facts, name: 'Alpha' };
}

test('the template tells the visitor nothing to do: its fixed text holds none of click, tap, press, choose, select, use the; nor "public domain", "open licence" or "free to reuse"', () => {
  const reg = { a: { id: 'a', publisher: 'Alpha Agency', licence: 'CC BY 4.0' } };
  const html = renderPage(madeCtx(reg), madePage(), (k) => (k === 'commodity' ? '../../commodity/c/' : null));
  const text = textOf(/<body[\s\S]*<\/body>/.exec(html)[0]).replace(/Alpha|Beta gamma|Kind · Part|Parts|One|Two|Three · Four|Five|Gamma|Delta|Made Site/g, ' ');
  assert.ok(text.length > 0);
  for (const w of ['click', 'tap', 'press', 'choose', 'select', 'use the', 'public domain', 'open licence', 'free to reuse', 'download', 'visit']) assert.ok(!new RegExp(`\\b${w}\\b`, 'i').test(`${text} ${renderCss(madeCtx().tokens)}`), `the fixed text holds "${w}"`);
  assert.match(text, /Open on the map/);
  assert.match(text, /Sources and licences: NOTICE\.md/);
  // the same words in the source of the template (its strings, not the data's)
  const src = fs.readFileSync(path.join(here, 'pages.mjs'), 'utf8').replace(/\/\*\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  for (const w of ['click', 'tap ', 'press', 'choose', 'select', 'use the', 'public domain', 'open licence', 'free to reuse']) assert.ok(!new RegExp(`['"\`][^'"\`\\n]*\\b${w.trim()}\\b`, 'i').test(src.replace(/\.select\b/g, '')), `pages.mjs has "${w}" in a string`);
});

test('the stylesheet reads its colours from tokens.css, holds no typed colour, no import and no outside address, and stays small', () => {
  const css = built.files.get('pages.css');
  const tokens = readTokens(site.css, PAGE_TOKENS);
  for (const name of ['--land-0', '--ink-0', '--ink-1', '--accent']) assert.ok(css.includes(tokens[name]), `${name} is in the stylesheet`);
  assert.ok(css.includes(tokens['--chokepoint-ink']) && css.includes(tokens['--alert-ink']), 'the passage kicker and the alert rule take the ink variants');
  assert.ok(css.includes('color-scheme:light') && !css.includes('dark'), 'the pages are light');
  assert.ok(/h1\{[^}]*font-family:'Iowan Old Style'/.test(css), 'the titles take the system serif stack');
  assert.ok(!/Source Serif|Inter|Plex/.test(css), 'no web-font name in the sheet');
  assert.ok(css.length > 1000 && css.length < 4000, `pages.css is ${css.length} bytes`);
  assert.ok(!/@import|url\(|https?:/.test(css));
  const src = fs.readFileSync(path.join(here, 'pages.mjs'), 'utf8');
  assert.ok(!/#[0-9a-f]{3,8}\b|\brgba?\(/i.test(src), 'no colour is typed in pages.mjs');
  for (const t of PAGE_TOKENS) assert.ok(tokens[t], t);
  // the page is one column of at most 44 rem with 24 px edges, 16 px on a phone, tiles in two columns then one
  assert.match(css, /max-width:44rem/);
  assert.match(css, /padding-left:24px/);
  assert.match(css, /@media \(max-width:600px\)\{[^}]*padding-left:16px/);
  assert.match(css, /grid-template-columns:repeat\(2,minmax\(0,1fr\)\)/);
  assert.match(css, /@media \(max-width:600px\)\{[^@]*grid-template-columns:minmax\(0,1fr\)/);
});

// ---------------------------------------------------------------- the sitemap

test('the sitemap has the root address and one entry per page, no duplicate, nothing else', () => {
  const xml = built.files.get('sitemap.xml');
  const locs = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => decode(m[1]));
  assert.equal(locs[0], CANONICAL, 'the root first');
  assert.deepEqual(locs.slice(1).sort(), [...built.lists.map((l) => `${CANONICAL}${l.dir}/`), ...built.pages.map((p) => `${CANONICAL}${p.dir}/${p.slug}/`)].sort());
  assert.equal(new Set(locs).size, locs.length, 'no duplicate');
  assert.ok(!/<lastmod|<changefreq|<priority/.test(xml), 'nothing but the addresses');
  assert.match(xml, /^<\?xml version="1\.0" encoding="UTF-8"\?>\n<urlset xmlns="http:\/\/www\.sitemaps\.org\/schemas\/sitemap\/0\.9">/);
  assert.equal(renderSitemap('https://x/', ['https://x/a/&b/']).includes('&amp;'), true, 'an address is escaped');
  // the page's own address is the canonical of the page, and every page file is in the sitemap
  for (const p of [...built.pages, ...built.lists]) assert.ok(locs.includes(p.url));
  assert.ok(![...built.files.keys()].some((f) => /robots/.test(f)) && !fs.existsSync(path.join(pub, 'robots.txt')), 'no robots file is written or published');
  // the fallback the build replaces is still the root address only
  const fallback = fs.readFileSync(path.join(pub, 'sitemap.xml'), 'utf8');
  assert.deepEqual([...fallback.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]), [CANONICAL]);
});

// ---------------------------------------------------------------- the root document

test('the root document after applyIntro with the links: the app and the module script are there, one link for each page, the notice once', () => {
  const tmp = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), 'static-pages-'));
  try {
    const copy = path.join(tmp, 'index.html');
    fs.copyFileSync(path.join(here, '../index.html'), copy);
    const html = fs.readFileSync(copy, 'utf8');
    const tokens = readTokens(site.css, TOKEN_NAMES);
    const out = applyIntro(html, { tokens, links: built.rootLinks });
    assert.ok(out.includes('<div id="app"></div>'), 'the app element');
    assert.ok(out.includes('<script type="module"'), 'the module script');
    assert.equal(out.split(noticeText(html)).length - 1, 1, 'the notice once');
    const nav = /<nav aria-label="Pages">[\s\S]*?<\/nav>/.exec(out)[0];
    assert.equal((nav.match(/<h2>/g) ?? []).length, built.rootLinks.length, 'one heading for each run of links');
    const links = [...nav.matchAll(/<a href="([^"]*)">([^<]*)<\/a>/g)].map((m) => ({ href: decode(m[1]), name: decode(m[2]) }));
    // the three lists, not the pages of the routes, events and countries: those are reached through them
    assert.deepEqual(links.filter((l) => /^\.\/(?:routes|countries|events)\/$/.test(l.href)).map((l) => l.name), ['Routes', 'Countries', 'Events']);
    assert.ok(!links.some((l) => /^\.\/(?:route|event|country)\//.test(l.href)), 'the root document links the lists, not the hundreds of pages');
    for (const [list, dir] of [[site.index, 'commodity'], [site.chokepoints, 'passage'], [site.vessels, 'vessel-class']]) {
      const pages = built.pages.filter((p) => p.dir === dir);
      const mine = links.filter((l) => l.href.startsWith(`./${dir}/`));
      assert.equal(mine.length, pages.length, `${dir}: one link per page`);
      assert.ok(list.length >= pages.length);
      for (const p of pages) assert.ok(mine.some((l) => l.href === `./${dir}/${p.slug}/` && l.name === p.name), `${dir} ${p.id}`);
    }
    // the commodities come in the order of the dropdown (rank), and every link goes to a file of the run
    const ranks = [...site.index].sort((a, b) => a.rank - b.rank).map((c) => c.name).filter((n) => built.pages.some((p) => p.dir === 'commodity' && p.name === n));
    assert.deepEqual(links.filter((l) => l.href.startsWith('./commodity/')).map((l) => l.name), ranks);
    for (const l of links) assert.ok(built.files.has(`${l.href.replace(/^\.\//, '')}index.html`), l.href);
    // inside <noscript>: a visitor with scripts never sees it
    assert.ok(/<noscript><div id="intro">[\s\S]*<nav aria-label="Pages">/.test(out));
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

// ---------------------------------------------------------------- size and sameness

test('no page is above the budget of the largest page, the pages and the stylesheet are under the total budget, and the same data give the same bytes', () => {
  let total = 0;
  let largest = { n: '', size: 0 };
  for (const [f, text] of built.files) {
    const size = Buffer.byteLength(text);
    if (f.endsWith('.html')) {
      assert.ok(size <= BUDGET.pageFile, `${f}: ${size} bytes, over the budget of ${BUDGET.pageFile}`);
      if (size > largest.size) largest = { n: f, size };
    }
    if (f.endsWith('.html') || f === 'pages.css') total += size;
  }
  assert.ok(total <= BUDGET.pages, `the pages measure ${total} bytes, over ${BUDGET.pages}`);
  console.log(`pages: ${Math.round(total / 1000)} kB in all, the largest ${largest.n} (${(largest.size / 1000).toFixed(1)} kB)`);
  const again = buildPages(readSiteData(root));
  assert.deepEqual([...again.files.keys()], [...built.files.keys()]);
  for (const [k, v] of built.files) assert.equal(again.files.get(k), v, k);
  assert.deepEqual(again.warnings, built.warnings);
  assert.deepEqual(again.rootLinks, built.rootLinks);
});

// ---------------------------------------------------------------- when the data fail

test('the generator reads the page, the registry and the files of the data, and nothing else: no raw/, no cache, no PortWatch file, no network', () => {
  const src = fs.readFileSync(path.join(here, 'pages.mjs'), 'utf8');
  const paths = [...src.matchAll(/read\((?:'([^']+)'|`([^`]+)`)/g)].map((m) => m[1] ?? m[2]);
  assert.ok(paths.length >= 10, 'the reads were found');
  for (const p of paths) {
    assert.ok(/^(?:web\/|data\/)/.test(p), `${p}: a tracked file of web/ or data/`);
    assert.ok(!/raw|cache|portwatch|pipeline/i.test(p), p);
  }
  assert.ok(!/\bfetch\(|node:https?|node:net|XMLHttpRequest|child_process|process\.env/.test(src), 'no network, no process');
  assert.ok(!/from '(?!node:|\.\.\/src\/lib\/(?:links|pageFacts)\.ts|\.\/site-build\.mjs)/.test(src), 'no import but node: modules, links.ts, pageFacts.ts and site-build.mjs');
  // and on a root that holds none of them it reads nothing and says so
  const tmp = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), 'static-pages-empty-'));
  try {
    const empty = readSiteData(tmp);
    assert.ok(empty.html === null && empty.sources === null && empty.warnings.length >= 9 && empty.warnings.every((w) => w.code === 'unreadable'));
    const r = buildPages(empty);
    assert.equal(r.files.size, 0);
    assert.ok(r.warnings.length > 0 && r.rootLinks.length === 0);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('a data file that is missing: the pages that can be made are written, and each loss is a warning', () => {
  // no chokepoints: no passage page, the others stay
  let r = buildPages({ ...site, chokepoints: null, warnings: [{ kind: 'data', id: 'data/freight/chokepoints.json', code: 'unreadable', reason: 'cannot be read' }] });
  assert.ok(r.pages.every((p) => p.dir !== 'passage') && r.pages.some((p) => p.dir === 'commodity') && r.pages.some((p) => p.dir === 'vessel-class'));
  assert.ok(r.warnings.some((w) => w.code === 'unreadable' && /chokepoints/.test(w.id)));
  assert.ok(!r.rootLinks.some((g) => g.heading === 'Passages'));
  // a commodity file missing: the page keeps its name and description and has no figure
  r = buildPages({ ...site, commodities: { ...site.commodities, copper: null } });
  const copper = r.pages.find((p) => p.id === 'copper');
  assert.ok(copper, 'the page is written');
  assert.equal(copper.facts.blocks.length, 0, 'with no figure');
  assert.ok(r.warnings.some((w) => w.kind === 'commodity' && w.id === 'copper' && w.code === 'unreadable'));
  // no alerts file: the passages are written without a banner
  r = buildPages({ ...site, alerts: null });
  assert.ok(r.pages.some((p) => p.dir === 'passage'));
  assert.ok(!/class="alert"/.test(r.files.get(r.pages.find((p) => p.id === 'hormuz').path)));
  // no registry: nothing can be vouched for, nothing is written
  r = buildPages({ ...site, sources: null });
  assert.equal(r.files.size, 0);
  assert.ok(r.warnings.some((w) => w.code === 'unreadable' && /sources/.test(w.reason)));
});

test('an index.html that cannot be read, or has no canonical address or no site name, writes nothing and gives one warning', () => {
  for (const html of [null, site.html.replace(/<link rel="canonical"[^>]*>/, ''), site.html.replace(/<meta property="og:site_name"[^>]*>/, ''), site.html.replace('https://nathancouturier.github.io/commodity-flows-atlas/"', 'http://x')]) {
    const r = buildPages({ ...site, html });
    assert.equal(r.files.size, 0);
    assert.equal(r.pages.length, 0);
    assert.deepEqual(r.rootLinks, []);
    assert.equal(r.warnings.filter((w) => w.kind === 'site').length, 1);
  }
});

test('a template that throws on one page leaves the others, no link points to the page that is missing, and one that throws on every page writes nothing', () => {
  const real = renderPage;
  const r = buildPages(site, { render: (ctx, p, address) => (p.id === 'copper' ? (() => { throw new Error('made failure'); })() : real(ctx, p, address)) });
  assert.ok(!r.pages.some((p) => p.id === 'copper'), 'copper is not written');
  assert.ok(r.pages.length === built.pages.length - 1, 'every other page is');
  assert.ok(r.warnings.some((w) => w.kind === 'commodity' && w.id === 'copper' && w.code === 'template' && /made failure/.test(w.reason)));
  assert.ok(!r.files.has('commodity/copper/index.html'));
  assert.ok(![...r.files.entries()].some(([f, h]) => f.endsWith('.html') && h.includes('../../commodity/copper/')), 'no page links to it');
  assert.ok(!r.files.get('sitemap.xml').includes('/commodity/copper/'));
  assert.ok(!r.rootLinks.flatMap((g) => g.items).some((i) => i.href === './commodity/copper/'));
  const none = buildPages(site, { render: () => { throw new Error('every page'); } });
  assert.equal(none.files.size, 0);
  assert.equal(none.warnings.filter((w) => w.code === 'template' && w.kind === 'site').length, 1);
});

// ---------------------------------------------------------------- writing

test('writePages writes the sitemap last, through a temporary file, and removes what it wrote when a write fails; a path outside the build folder is refused', () => {
  const tmp = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), 'static-pages-write-'));
  try {
    const dist = path.join(tmp, 'dist');
    fs.mkdirSync(dist);
    fs.writeFileSync(path.join(dist, 'sitemap.xml'), 'FALLBACK');
    fs.writeFileSync(path.join(dist, 'index.html'), 'ROOT');
    // a good run
    const wrote = writePages(dist, built.files);
    assert.equal(wrote.at(-1), 'sitemap.xml', 'the sitemap is last');
    assert.equal(fs.readFileSync(path.join(dist, 'sitemap.xml'), 'utf8'), built.files.get('sitemap.xml'), 'it replaces the fallback');
    assert.ok(!fs.readdirSync(dist).some((f) => f.endsWith('.tmp')), 'no temporary file is left');
    assert.equal(fs.readFileSync(path.join(dist, 'index.html'), 'utf8'), 'ROOT', 'the root document is not touched');
    for (const p of built.pages) assert.equal(fs.readFileSync(path.join(dist, p.path), 'utf8'), pageHtml(p));
    assert.deepEqual(fs.readdirSync(dist).sort(), ['commodity', 'countries', 'country', 'event', 'events', 'index.html', 'pages.css', 'passage', 'route', 'routes', 'sitemap.xml', 'vessel-class']);
    // a write that fails in the middle: a file stands where a folder is needed; nothing of the run is left and the fallback sitemap is kept
    const dist2 = path.join(tmp, 'dist2');
    fs.mkdirSync(path.join(dist2, 'vessel-class'), { recursive: true });
    fs.writeFileSync(path.join(dist2, 'sitemap.xml'), 'FALLBACK');
    fs.writeFileSync(path.join(dist2, 'vessel-class', 'capesize'), 'a file where a folder goes');
    const before = fs.readdirSync(dist2).sort();
    assert.throws(() => writePages(dist2, built.files));
    assert.deepEqual(fs.readdirSync(dist2).sort(), before, 'the folders and files of the run are removed');
    assert.equal(fs.readFileSync(path.join(dist2, 'sitemap.xml'), 'utf8'), 'FALLBACK', 'the sitemap was not replaced');
    assert.deepEqual(fs.readdirSync(path.join(dist2, 'vessel-class')), ['capesize']);
    // a path that leaves the build folder, an absolute path, a folder that does not exist
    assert.throws(() => writePages(dist2, new Map([['../outside.html', 'x']])), /outside the build folder/);
    assert.throws(() => writePages(dist2, new Map([['/etc/outside.html', 'x']])), /outside the build folder/);
    assert.ok(!fs.existsSync(path.join(tmp, 'outside.html')));
    assert.throws(() => writePages(path.join(tmp, 'nothing'), new Map([['a/index.html', 'x']])), /does not exist/);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

// ---------------------------------------------------------------- routes, events and the two lists

test('the list pages hold exactly the pages that exist: every link resolves, each has a title, a description of 50 to 200 characters, a canonical address equal to its sitemap entry and a link back to the root', () => {
  assert.deepEqual(built.lists.map((l) => l.dir), ['routes', 'countries', 'events']);
  const sitemapLocs = [...built.files.get('sitemap.xml').matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => decode(m[1]));
  for (const l of built.lists) {
    const html = built.files.get(l.path);
    const of = { routes: 'route', countries: 'country', events: 'event' }[l.dir];
    const mine = built.pages.filter((p) => p.dir === of);
    assert.ok(mine.length > 0);
    assert.equal(l.path, `${l.dir}/index.html`);
    assert.equal((html.match(/<h1[ >]/g) ?? []).length, 1, `${l.dir}: one h1`);
    assert.equal(textOf(/<h1[^>]*>([\s\S]*?)<\/h1>/.exec(html)[1]), l.facts.title);
    assert.equal(decode(/<title>([^<]*)<\/title>/.exec(html)[1]), pageTitle(l.facts.title, NAME));
    const desc = decode(/<meta name="description" content="([^"]*)"/.exec(html)[1]);
    assert.ok(desc.length >= 50 && desc.length <= 200, `${l.dir}: description of ${desc.length} characters`);
    assert.equal(desc, l.facts.meta);
    const canonical = decode(/<link rel="canonical" href="([^"]*)"/.exec(html)[1]);
    assert.equal(canonical, `${CANONICAL}${l.dir}/`);
    assert.ok(sitemapLocs.includes(canonical), `${l.dir}: in the sitemap`);
    for (const [prop, v] of [['og:title', pageTitle(l.facts.title, NAME)], ['og:description', l.facts.meta], ['og:url', canonical], ['og:site_name', NAME]]) {
      const m = new RegExp(`<meta property="${prop}" content="([^"]*)"`).exec(html);
      assert.ok(m && decode(m[1]) === v, `${l.dir}: ${prop}`);
    }
    // the same two types and no key that claims a licence, an author or a date
    const blocks = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)];
    assert.equal(blocks.length, 1);
    assert.doesNotMatch(blocks[0][1], new RegExp(FORBIDDEN_LD.map((k) => `"${k}"`).join('|')));
    assert.deepEqual((html.match(/<script\b[^>]*>/g) ?? []), ['<script type="application/ld+json">']);
    assert.ok(!/<img\b|<style\b|@font-face|\son[a-z]+\s*=/i.test(html.replace(/<script[\s\S]*?<\/script>/g, '')));
    assert.deepEqual(attrs(html, 'link', 'href').filter((_, i) => /rel="stylesheet"/.test([...html.matchAll(/<link\b[^>]*>/g)][i][0])), ['../pages.css']);
    // the way back to the root: the site name, and the icons resolve from one folder deep
    assert.match(html, /<header class="site"><a href="\.\.\/">/);
    assert.ok(!attrs(html, 'a', 'href').some((h) => h.startsWith('../#')), 'a list is not a page of the app: no link into it');
    // the links are exactly the pages of the kind, each to a file of the run, named as the page is
    const anchors = [...html.matchAll(/<li><a href="([^"]*)">([^<]*)<\/a>/g)].map((m) => ({ href: decode(m[1]), name: decode(m[2]) }));
    assert.equal(anchors.length, mine.length, `${l.dir}: one link for each page`);
    assert.deepEqual(anchors.map((a) => a.href).sort(), mine.map((p) => `../${p.dir}/${p.slug}/`).sort());
    for (const a of anchors) {
      assert.ok(built.files.has(`${a.href.replace(/^\.\.\//, '')}index.html`), `${l.dir}: ${a.href} does not resolve`);
      assert.equal(a.name, mine.find((p) => a.href === `../${p.dir}/${p.slug}/`).name);
    }
    for (const h of attrs(html, 'link', 'href')) if (!/^(?:[a-z][a-z0-9+.-]*:|#)/i.test(h)) assert.ok(built.files.has(path.posix.normalize(path.posix.join(l.dir, h))) || fs.existsSync(path.join(pub, path.posix.normalize(path.posix.join(l.dir, h)))), `${l.dir}: ${h}`);
    // a digit is in the page only where the facts put it (a date of an event)
    let text = ` ${textOf(/<body[\s\S]*<\/body>/.exec(html)[0])} `;
    for (const k of [l.facts.title, l.facts.kicker, l.facts.description, NAME, ...l.facts.groups.flatMap((g) => [g.heading, ...g.items.flatMap((i) => [i.name, i.note ?? ''])])].filter(Boolean).sort((a, b) => b.length - a.length)) text = text.split(k.replace(/\s+/g, ' ')).join(' ');
    assert.ok(!/\d/.test(text), `${l.dir}: text outside the facts holds a digit: ${text.replace(/\s+/g, ' ').trim().slice(0, 100)}`);
  }
  // routes by class, events newest first
  const routesHtml = built.files.get('routes/index.html');
  assert.deepEqual([...routesHtml.matchAll(/<h2>([^<]*)<\/h2>/g)].map((m) => decode(m[1])), built.lists[0].facts.groups.map((g) => g.heading));
  const events = [...built.files.get('events/index.html').matchAll(/<li><a href="[^"]*">[^<]*<\/a><span class="n">([^<]*)<\/span><\/li>/g)].map((m) => decode(m[1]));
  assert.equal(events.length, built.pages.filter((p) => p.dir === 'event').length);
  assert.ok(events.every((n) => /^(Conflict|Canal|Weather|Policy|Accident|Market|Infrastructure) · /.test(n)));
});

test('the pages of a kind have addresses of a-z, 0-9 and hyphens, no two share one, and no list is the address of a page', () => {
  const seen = new Set();
  for (const p of built.pages) {
    assert.match(p.slug, /^[a-z0-9]+(-[a-z0-9]+)*$/, `${p.dir}/${p.slug}`);
    assert.ok(!seen.has(`${p.dir}/${p.slug}`), `${p.dir}/${p.slug} twice`);
    seen.add(`${p.dir}/${p.slug}`);
  }
  for (const l of built.lists) assert.ok(![...seen].some((x) => x.split('/')[0] === l.dir), `${l.dir} is a kind of page`);
});

test('a route page and an event page link the pages that exist and name the others; an event page says where its words come from', () => {
  // a benchmark route with a vessel class, a cargo and a passage that have pages, chosen from the data
  const bench = site.routes.find((r) => r.benchmark && pageOf('route', r.id) && pageOf('vessel-class', r.vclass) && r.cargoes.some((k) => pageOf('commodity', k)) && r.via.some((c) => pageOf('passage', c)));
  assert.ok(bench, 'a benchmark route links a class, a cargo and a passage that have pages');
  const rp = pageOf('route', bench.id);
  const rhtml = pageHtml(rp);
  const vclass = site.vessels.find((v) => v.id === bench.vclass);
  const cargo = site.index.find((c) => c.id === bench.cargoes.find((k) => pageOf('commodity', k)));
  const passage = site.chokepoints.find((c) => c.id === bench.via.find((k) => pageOf('passage', k)));
  assert.match(rhtml, new RegExp(`<h1>${escHtml(routeTitle(bench)).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}</h1>`));
  assert.ok(rhtml.includes(`<h2>Vessel class</h2><ul class="links"><li><a href="../../vessel-class/${pageOf('vessel-class', vclass.id).slug}/">${escHtml(vclass.name)}</a></li>`));
  assert.ok(rhtml.includes(`<a href="../../commodity/${pageOf('commodity', cargo.id).slug}/">`) && /<h2>Cargoes<\/h2>/.test(rhtml));
  assert.ok(/<h2>Passages crossed<\/h2>/.test(rhtml) && rhtml.includes(`href="../../passage/${pageOf('passage', passage.id).slug}/"`));
  assert.ok(rhtml.includes(`<a class="open" href="../../${escHtml(hashFor('route', bench.id))}">Open on the map</a>`));
  assert.match(rhtml, /<dt>From<\/dt><dd class="v">/, 'the places are a list of labels and words, with no source line of their own');
  assert.doesNotMatch(rhtml, /<dd class="s"><\/dd>/, 'no empty source line');
  // the ports are joined as the application joins them
  const fromRow = rp.facts.blocks.flatMap((b) => b.rows).find((r) => r.fact === `route:${bench.id}:from`);
  assert.equal(fromRow.value, bench.from.ports.length ? `${bench.from.region} · ${bench.from.ports.join(', ')}` : bench.from.region);
  assert.ok(rhtml.includes(`<dd class="v">${escHtml(fromRow.value)}</dd>`));
  // the closing line of a route that rests on the Baltic Exchange names the atlas and CEPII, the sources of its shares and its volume, and not the Baltic Exchange
  const line = decode(/<p class="data">([\s\S]*?)<\/p>/.exec(rhtml)[1]);
  assert.match(line, /Commodity Flows Atlas/);
  assert.doesNotMatch(line, /Baltic/);
  // a passage page links the events that have a page, a vessel class the routes that have one
  const withEvent = built.pages.find((p) => p.dir === 'passage' && p.facts.links.some((l) => l.kind === 'event' && pageOf('event', l.id)));
  assert.ok(withEvent, 'a passage of the data has an event with a page');
  assert.match(pageHtml(withEvent), /<a href="\.\.\/\.\.\/event\/[a-z0-9-]+\/">/, 'an event of the passage is a link');
  const classPage = pageOf('vessel-class', vclass.id);
  assert.ok(pageHtml(classPage).includes(`<a href="../../route/${rp.slug}/">${escHtml(routeTitle(bench))}</a>`) || !vclass.routes.includes(bench.id), 'the class page links the route');
  // an event: the date line, the three blocks, the source line with the links, the countries as names, the passages as links; every text is read back from the event's own fields
  if (!dataCheck(Boolean(SAMPLE), 'static pages: no event of a Wikipedia source whose page is written names a passage and a country that have pages')) return;
  const ev = pageOf('event', SAMPLE.id);
  const evHtml = pageHtml(ev);
  assert.ok(evHtml.includes(`<p class="lede">${escHtml(datesOf(SAMPLE))}</p>`));
  assert.match(evHtml, /<h2>What happened<\/h2>/);
  assert.match(evHtml, /<h2>Impact<\/h2>/);
  assert.ok(evHtml.includes(`<li class="fact prose" data-fact="event:${SAMPLE.id}:credit"><p class="v">Text adapted from Wikipedia (${escHtml(licenceShort(registry.wikipedia.licence))})</p></li>`));
  assert.ok(evHtml.includes(`<li class="fact prose" data-fact="event:${SAMPLE.id}:checked"><p class="v">${escHtml(checkedText(SAMPLE.checked, fmtEventDate))}</p></li>`));
  assert.ok(evHtml.includes(`<p class="srcl">Source: <a href="${escHtml(SAMPLE.src)}" rel="noopener noreferrer">${escHtml(hostOf(SAMPLE.src))} ↗</a>`));
  const linkItems = (html, heading) => [...(new RegExp(`<h2>${heading}</h2><ul class="links">([\\s\\S]*?)</ul>`).exec(html)?.[1] ?? '').matchAll(/<li>(?:<a href="([^"]*)">)?([^<]*)/g)].map((m) => [m[1], decode(m[2])]);
  assert.deepEqual(linkItems(evHtml, 'Passages'), (SAMPLE.chokepoints ?? []).map((c) => [pageOf('passage', c) ? `../../passage/${pageOf('passage', c).slug}/` : undefined, site.chokepoints.find((x) => x.id === c)?.name ?? c]), 'a passage that has a page is a link');
  assert.deepEqual(linkItems(evHtml, 'Countries'), (SAMPLE.countries ?? []).map((c) => [pageOf('country', c) ? `../../country/${pageOf('country', c).slug}/` : undefined, site.countries.find((x) => x.c === c)?.name ?? c]), 'a country that has a page is a link');
  // a country with no page (no profile of its own) is named, not linked
  const noPage = site.countries.find((c) => !built.pages.some((p) => p.dir === 'country' && p.id === c.c));
  assert.ok(noPage, 'a country of the index has no page');
  const named = buildPages({ ...site, events: site.events.map((e) => (e.id === SAMPLE.id ? { ...e, countries: [noPage.c] } : e)) });
  assert.match(named.files.get(`event/${ev.slug}/index.html`), new RegExp(`<h2>Countries</h2><ul class="links"><li>${noPage.name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}</li></ul>`));
  assert.doesNotMatch(evHtml, /more than \d+ days/, 'the page says the same at any date');
  // an event whose words cite no Wikipedia page has no adaptation line; one that cites one has it, and its closing line names the licence
  const cites = (e) => hostOf(e.src) === 'en.wikipedia.org' || (e.also ?? []).some((x) => hostOf(x.url) === 'en.wikipedia.org') || /\bWikipedia\b/.test(`${e.title} ${e.summary} ${e.impact ?? ''}`);
  for (const p of built.pages.filter((x) => x.dir === 'event')) {
    const e = site.events.find((x) => x.id === p.id);
    assert.equal(/Text adapted from Wikipedia/.test(pageHtml(p)), cites(e), `event/${p.slug}: the credit follows the pages and the words`);
    assert.equal(p.facts.sources.includes('wikipedia'), cites(e), `event/${p.slug}: so does the closing line`);
  }
  const eia = built.pages.find((p) => p.dir === 'event' && hostOf(site.events.find((x) => x.id === p.id).src) === 'www.eia.gov' && !cites(site.events.find((x) => x.id === p.id)));
  if (eia) assert.doesNotMatch(pageHtml(eia), /Text adapted/);
  // a page that has links to its source and no block that holds its words still prints the source, escaped; one with no link prints none
  const made = renderPage(madeCtx({}), madePage({ sourceLinks: [{ label: 'example.org', url: 'https://example.org/a?b=1&c=2' }] }), () => null);
  assert.match(made, /<section class="block"><h2>Source<\/h2><p class="srcl">Source: <a href="https:\/\/example\.org\/a\?b=1&amp;c=2" rel="noopener noreferrer">example\.org ↗<\/a><\/p><\/section>/);
  assert.doesNotMatch(renderPage(madeCtx({}), madePage(), () => null), /class="srcl"/);
  // a place or a sentence has no source line of its own, a figure has one
  assert.doesNotMatch(renderPage(madeCtx({}), madePage({ blocks: [{ heading: 'Route', rows: [{ label: 'From', value: 'Alphaland', source: '', fact: 'x:y:from', kind: 'text', refs: [] }] }] }), () => null), /class="s"/);
  // the closing line of a list that goes on links the words that name the application to the page of the same thing there; the rest of the sentence is text
  const goes = renderPage(madeCtx({}), madePage({ blocks: [{ heading: 'Parts', rows: [{ label: '', value: 'The list goes on in the application: it holds 9 lines there.', source: '', fact: 'x:y:more', kind: 'text', inApp: 'the application', refs: [] }] }] }), () => null);
  assert.ok(goes.includes('<p class="v">The list goes on in <a href="../../#sel=thing:alpha">the application</a>: it holds 9 lines there.</p>'));
});

test('the pages of routes and events are made once for every kind of failure: an event of a host the atlas does not quote is left out with its host named, a list that throws leaves the pages, and no list is made without pages', () => {
  const other = { id: 'made-event', date: '2026-01-02', title: 'A made event of another host', kind: 'policy', summary: 'A made summary of the event, in one sentence.', src: 'https://www.example-agency.invalid/page', checked: '2026-11-23' };
  let r = buildPages({ ...site, events: [...site.events, other] });
  assert.ok(!r.pages.some((p) => p.id === 'made-event'));
  const w = r.warnings.find((x) => x.kind === 'event' && x.id === 'made-event');
  assert.equal(w.code, 'host');
  assert.match(w.reason, /www\.example-agency\.invalid/);
  assert.match(formatWarning(w), /^::warning::static pages: event made-event left out: its source is on www\.example-agency\.invalid/);
  assert.ok(!r.files.get('events/index.html').includes('made-event') && !r.files.get('events/index.html').includes('A made event'));
  // an event of a quoted host whose summary names a source the rule leaves out
  r = buildPages({ ...site, events: [{ ...other, src: 'https://en.wikipedia.org/wiki/X', summary: 'The Baltic Exchange index fell.' }] });
  assert.equal(r.warnings.find((x) => x.id === 'made-event').code, 'rule');
  assert.ok(!r.lists.some((l) => l.dir === 'events'), 'no event page: no list of events');
  assert.ok(!r.rootLinks.some((g) => g.items.some((i) => i.name === 'Events')));
  // routes: one that cannot be written has a code and a reason, and the others stay
  r = buildPages({ ...site, routes: [{ ...site.routes[0], from: { region: '', ports: [] } }, ...site.routes.slice(1)] });
  assert.equal(r.warnings.find((x) => x.kind === 'route' && x.id === site.routes[0].id).code, 'no-description');
  assert.equal(r.pages.filter((p) => p.dir === 'route').length, built.pages.filter((p) => p.dir === 'route').length - 1);
  assert.ok(!r.files.get('routes/index.html').includes(`>${site.routes[0].name}<`));
  // a list that throws: a warning, the pages and the other list stay, the root document loses its link
  r = buildPages(site, { renderIndex: (ctx, page, lf, address) => { if (page.dir === 'routes') throw new Error('made failure'); return renderList(ctx, page, lf, address); } });
  assert.ok(r.warnings.some((x) => x.kind === 'list' && x.id === 'routes' && x.code === 'template' && /made failure/.test(x.reason)));
  assert.ok(!r.files.has('routes/index.html') && r.files.has('events/index.html'));
  assert.deepEqual(r.rootLinks.find((g) => g.heading === 'Lists').items.map((i) => i.name), ['Countries', 'Events']);
  assert.ok(!r.files.get('sitemap.xml').includes('/routes/<'), 'the sitemap lists the lists that were made');
  assert.ok(![...r.files.get('sitemap.xml').matchAll(/<loc>([^<]+)<\/loc>/g)].some((m) => m[1] === `${CANONICAL}routes/`));
  assert.equal(r.pages.length, built.pages.length);
  // no data file of routes or events: the other pages stay, there is no list of them
  r = buildPages({ ...site, routes: null, events: null, warnings: [{ kind: 'data', id: 'data/freight/routes.json', code: 'unreadable', reason: 'cannot be read' }] });
  assert.ok(r.pages.every((p) => !['route', 'event'].includes(p.dir)) && r.pages.some((p) => p.dir === 'commodity'));
  assert.deepEqual(r.lists.map((l) => l.dir), ['countries'], 'only the list of the countries is left');
  assert.deepEqual(r.rootLinks.find((g) => g.heading === 'Lists').items.map((i) => i.name), ['Countries']);
  // a page with a link to a page that is missing from the run names it instead
  const linked = site.routes.find((r) => pageOf('route', r.id) && site.vessels.some((v) => v.id === r.vclass && v.routes.includes(r.id) && pageOf('vessel-class', v.id)));
  const lostPage = pageOf('route', linked.id);
  const lostClass = pageOf('vessel-class', linked.vclass);
  const lost = buildPages(site, { render: (ctx, p, address) => { if (p.id === linked.id && p.dir === 'route') throw new Error('made failure'); return renderPage(ctx, p, address); } });
  assert.ok(!lost.pages.some((p) => p.id === linked.id && p.dir === 'route'));
  assert.ok(!lost.files.get(`vessel-class/${lostClass.slug}/index.html`).includes(`route/${lostPage.slug}/`), 'the class page does not link a page that is not there');
  assert.ok(lost.files.get(`vessel-class/${lostClass.slug}/index.html`).includes(escHtml(routeTitle(linked))), 'it still names the route');
  assert.ok(!lost.files.get('routes/index.html').includes(`route/${lostPage.slug}/`));
});

// ---------------------------------------------------------------- countries

test('a country page prints the lines of its profile as the profile gives them, read back from the document, and nothing of the companies, operators, assets, balance, basket or freight', () => {
  const pages = built.pages.filter((p) => p.dir === 'country');
  assert.ok(pages.length > 0);
  const HEADINGS = ['Exports', 'Imports', 'Production, share of world'];
  const bytes = pages.map((p) => Buffer.byteLength(pageHtml(p)));
  console.log(`country pages: ${pages.length}, ${Math.round(bytes.reduce((a, b) => a + b, 0) / 1000)} kB in all, the largest ${(Math.max(...bytes) / 1000).toFixed(1)} kB`);
  let n = 0;
  let namesOnly = 0;
  for (const p of pages) {
    const html = pageHtml(p);
    const where = `country/${p.slug}`;
    const profile = site.profiles[p.id];
    assert.ok(profile && !profile.none, `${where}: the page of a profile that has data`);
    const entry = site.countries.find((c) => c.c === p.id);
    assert.equal(p.name, entry.name);
    assert.match(html, new RegExp(`<p class="kicker">Country · ${entry.region.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}</p>`), `${where}: the kicker`);
    // the blocks: the view's own headings, in its order, none that says anything of size
    const headings = [...html.matchAll(/<h2>([^<]*)<\/h2>/g)].map((m) => decode(m[1]));
    // before the lists, the note on the cargoes that customs data probably count twice, for a country that has one
    const noted = profile.twice ? ['Figures probably counted twice'] : [];
    assert.deepEqual(headings.splice(0, noted.length), noted, where);
    assert.deepEqual(headings, HEADINGS.filter((h) => headings.includes(h)), `${where}: exports, imports, production, nothing else`);
    assert.ok(headings.length > 0);
    // the rows, read back from the HTML: a block of labelled lines is a list of definitions, one whose closing line has no label a list of items
    const cell = (inner, cls) => new RegExp(`<(?:dd|p) class="${cls}">([\\s\\S]*?)</(?:dd|p)>`).exec(inner)?.[1] ?? '';
    const plain = (t) => decode(t.replace(/<[^>]*>/g, '')).replace(/\s+/g, ' ').trim();
    const rows = [...html.matchAll(/<(div|li) class="fact(?: prose)?" data-fact="([^"]+)">([\s\S]*?)<\/\1>/g)].map((m) => ({
      fact: decode(m[2]),
      label: textOf(/<dt>([\s\S]*?)<\/dt>/.exec(m[3])?.[1] ?? cell(m[3], 'l')),
      value: plain(cell(m[3], 'v')),
      source: textOf(cell(m[3], 's')),
      note: textOf(cell(m[3], 'n')),
      linked: /<(?:dt|p class="l")><a href="([^"]*)">/.exec(m[3])?.[1],
      appLink: /<a href="([^"]*)">the application<\/a>/.exec(m[3])?.[1],
    }));
    assert.deepEqual(rows.map((r) => r.fact), p.facts.blocks.flatMap((b) => b.rows.map((r) => r.fact)), `${where}: the rows of the facts, in order`);
    const byList = { exports: [], imports: [], production: [] };
    if (profile.twice) {
      const r = rows.shift();
      assert.equal(r.fact, `country:${p.id}:twice`);
      assert.equal(r.value, `${profile.twice.text} The declarations that this rests on are in the application.`);
      assert.deepEqual([r.label, r.source, r.appLink], ['', `${registry.baci.publisher} · ${profile.twice.y}`, `../../${hashFor('country', p.id)}`]);
    }
    for (const r of rows) {
      const m = /^country:([A-Z]{3}):(exports|imports|production)\.(\d+|more)$/.exec(r.fact);
      assert.ok(m && m[1] === p.id, r.fact);
      byList[m[2]].push(m[3]);
      if (m[3] === 'more') {
        // the list goes on in the application: the count is the number of lines the profile holds, the link is the page of the country there
        assert.equal(r.value, `The list goes on in the application: it holds ${profile[m[2]].length} lines there.`, r.fact);
        assert.equal(r.appLink, `../../${hashFor('country', p.id)}`, `${r.fact}: the link into the application`);
        assert.ok(profile[m[2]].length > 5, r.fact);
        continue;
      }
      const e = profile[m[2]][Number(m[3])];
      // a line the rule leaves out keeps its place by its name: the statement stands where the value stands and nothing of the figure is there
      if (r.value === NOT_REPRINTED) {
        assert.equal(r.source, '', `${r.fact}: no publisher or year`);
        assert.equal(r.note, '', `${r.fact}: no share`);
        assert.ok(!printable(registry[e.s]) || stillHeld(e.s) || e.s === 'atlas' || e.y == null || e.y === '' || !Number.isFinite(e.v), `${r.fact}: a line that passes the rule is printed with its figure`);
        namesOnly++;
      } else {
        assert.equal(r.value, figText({ v: e.v, u: e.u, y: e.y, s: e.s, ...(e.est ? { est: true } : {}) }), `${r.fact}: value and unit`);
        assert.equal(r.source, `${registry[e.s].publisher} · ${e.y}`, `${r.fact}: publisher and year`);
        assert.ok(r.note.startsWith(`${pct(e.share, e.v > 0)} of world`), `${r.fact}: share`);
        // under the line the application prints the sentence on a pair that is probably counted twice, the line's own note (an estimate's is the method) and the warning of its table: the
        // page prints the same words, clause by clause, without the clauses that name a source the rule leaves out and, when it took one out, with the one sentence that says so
        const texts = [e.pair, e.est ? undefined : e.n, e.warn].filter(Boolean).map(withoutPointer);
        const taken = reprint(texts).taken > 0;
        assert.equal(r.note.endsWith(CLAUSE_TAKEN), taken, `${r.fact}: the sentence that says a clause was taken out`);
        assert.equal(r.note.split(CLAUSE_TAKEN).length - 1, taken ? 1 : 0, `${r.fact}: the sentence is there once`);
        for (const t of texts)
          for (const c of clausesOf(t)) {
            const said = c.text.replace(/\.$/, '');
            if (namesHeldSource(c.text)) assert.ok(!r.note.includes(said), `${r.fact}: the clause "${said.slice(0, 40)}" names a source the rule leaves out and is on the page`);
            else if (!/^[A-Za-z]+ flag: [A-Z]$/.test(c.text)) assert.ok(r.note.includes(said), `${r.fact}: the words "${said.slice(0, 40)}" under the line`);
          }
        assert.equal(printable(registry[e.s]), true);
        assert.ok(!stillHeld(e.s) && !/^baltic|^portwatch|^wna$/.test(e.s), `${r.fact}: ${e.s}`);
        n++;
      }
      // the name of a commodity is a link to its page when the page is in the run
      const to = site.index.some((c) => c.id === e.k) ? built.pages.find((x) => x.dir === 'commodity' && x.id === e.k) : null;
      assert.equal(r.linked, to ? `../../commodity/${to.slug}/` : undefined, `${r.fact}: the link to the commodity`);
    }
    // the first five lines of each list, in the profile's order, none skipped
    for (const [list, got] of Object.entries(byList)) assert.deepEqual(got.filter((x) => x !== 'more').map(Number), (profile[list] ?? []).slice(0, 5).map((_, i) => i).slice(0, got.filter((x) => x !== 'more').length), `${where} ${list}: the first lines of the profile in its order`);
    // what the page leaves to the app: the first line of each of these blocks of the profile is not on it
    const body = textOf(/<body[\s\S]*<\/body>/.exec(html)[0]);
    const mentions = (t, text = body) => !!t && new RegExp(`(?<![\\w])${t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\w])`, 'i').test(text);
    // a heading of the basket can be the name of a commodity, or a word of a line's note: it is looked for outside the lines, which the paths of their facts already bound to the three lists
    const outside = textOf(/<body[\s\S]*<\/body>/.exec(html.replace(/<(div|li) class="fact(?: prose)?"[\s\S]*?<\/\1>/g, ' '))[0]);
    const strings = {
      company: profile.companies?.[0]?.name,
      operator: profile.operators?.[0]?.name,
      asset: profile.infra?.[0],
      'asset of an operator': profile.operators?.[0]?.assets?.[0],
      balance: profile.balance?.[0]?.net?.n,
      freight: profile.freight?.note,
      gap: profile.gaps?.[0]?.text,
    };
    assert.ok(!mentions(profile.basket?.exports?.rows?.[0]?.label, outside), `${where}: the page holds the basket outside its lines`);
    // the application prints a line's own note and the warning of its table under the line, and the page does the same: a gap text that is one of them is printed there, and nowhere else
    const underLines = ['exports', 'imports', 'production'].flatMap((list) => (profile[list] ?? []).slice(0, 5)).flatMap((e) => [e.n, e.warn]).filter(Boolean);
    for (const [what, t] of Object.entries(strings)) assert.ok(!mentions(t) || (what === 'gap' && underLines.some((x) => x.includes(t))), `${where}: the page holds the ${what} "${String(t).slice(0, 50)}"`);
    assert.ok(!/\b(?:largest|biggest|top|main)\b/i.test(body), `${where}: a word that ranks by size`);
    assert.ok(!/companies|operators|infrastructure|balance|basket|freight/i.test(headings.join(' ')), where);
  }
  assert.ok(n > 100 && namesOnly > 50, `lines were checked: ${n} printed, ${namesOnly} by their name`);
});

test('the countries of the index that have no page are those whose profile has no line the rule lets through, each with a warning that says why; the list and the sitemap hold the pages that exist', () => {
  const written = new Set(built.pages.filter((p) => p.dir === 'country').map((p) => p.id));
  const left = site.countries.filter((c) => !written.has(c.c));
  console.log(`country: ${written.size} of ${site.countries.length} written; left out: ${left.map((c) => `${c.c} (${built.warnings.find((w) => w.kind === 'country' && w.id === c.c)?.code})`).join(', ')}`);
  for (const c of left) {
    const w = built.warnings.filter((x) => x.kind === 'country' && x.id === c.c && x.code !== 'unreadable');
    assert.equal(w.length, 1, `${c.c}: one warning`);
    assert.match(formatWarning(w[0]), new RegExp(`^::warning::static pages: country ${c.c} left out: .+`));
    const profile = site.profiles[c.c];
    assert.ok(!profile || profile.none || !['exports', 'imports', 'production'].some((l) => (profile[l] ?? []).some((e) => !stillHeld(e.s) && printable(registry[e.s]) && e.y != null)) || w[0].code !== 'no-description', `${c.c}`);
  }
  // none: the profile says so; EU27 is a file of profiles with no entry in the index and has no page
  for (const c of site.countries) if (site.profiles[c.c]?.none) assert.ok(!written.has(c.c), c.c);
  assert.ok(![...written].includes('EU27'));
  assert.ok(!built.files.has('country/eu27/index.html') && !built.files.has('country/european-union/index.html'));
  // the list holds exactly the pages, grouped by the region of the index
  const html = built.files.get('countries/index.html');
  for (const c of site.countries) {
    const p = built.pages.find((x) => x.dir === 'country' && x.id === c.c);
    assert.equal(html.includes(`<a href="../country/${p?.slug}/">`), !!p, c.c);
  }
  const regions = [...html.matchAll(/<h2>([^<]*)<\/h2>/g)].map((m) => decode(m[1]));
  assert.deepEqual(regions, [...new Set(site.countries.filter((c) => written.has(c.c)).map((c) => c.region))].sort((a, b) => (a.toLowerCase().replace(/[^a-z0-9]+/g, '-') < b.toLowerCase().replace(/[^a-z0-9]+/g, '-') ? -1 : 1)));
});

test('a profile that cannot be read leaves its country out with one warning, the other countries stay, and the page of an event that names it keeps its name without a link', () => {
  // the country is chosen from the data: one that has a page and that an event with a page names
  const victim = built.pages.find((p) => p.dir === 'country' && site.events.some((e) => pageOf('event', e.id) && (e.countries ?? []).includes(p.id)));
  assert.ok(victim, 'a country with a page is named by an event with a page');
  const code = victim.id;
  const name = site.countries.find((c) => c.c === code).name;
  const r = buildPages({ ...site, profiles: { ...site.profiles, [code]: null }, warnings: [{ kind: 'data', id: `data/countries/profiles/${code}.json`, code: 'unreadable', reason: 'cannot be read' }] });
  assert.ok(!r.pages.some((p) => p.dir === 'country' && p.id === code));
  assert.equal(r.pages.filter((p) => p.dir === 'country').length, built.pages.filter((p) => p.dir === 'country').length - 1);
  assert.equal(r.warnings.find((w) => w.kind === 'country' && w.id === code).code, 'unreadable');
  assert.ok(!r.files.get('countries/index.html').includes(`/${victim.slug}/`));
  assert.ok(!r.files.get('sitemap.xml').includes(`/country/${victim.slug}/`));
  const ev = built.pages.find((p) => p.dir === 'event' && (site.events.find((e) => e.id === p.id).countries ?? []).includes(code));
  const evPage = r.files.get(ev.path);
  assert.ok(!evPage.includes(`country/${victim.slug}/`));
  assert.ok(evPage.includes(`<li>${escHtml(name)}</li>`));
  // no list of countries at all, no index of them: no list, no link in the root document
  const none = buildPages({ ...site, countries: null, profiles: {}, warnings: [{ kind: 'data', id: 'data/countries/index.json', code: 'unreadable', reason: 'cannot be read' }] });
  assert.ok(none.pages.every((p) => p.dir !== 'country') && !none.lists.some((l) => l.dir === 'countries'));
  assert.ok(!none.rootLinks.some((g) => g.items.some((i) => i.name === 'Countries')));
  // a template that throws for one country leaves the others and its link is gone
  const other = built.pages.find((p) => p.dir === 'country' && p.id !== code);
  const real = renderPage;
  const bad = buildPages(site, { render: (ctx, p, address) => (p.dir === 'country' && p.id === other.id ? (() => { throw new Error('made failure'); })() : real(ctx, p, address)) });
  assert.ok(!bad.pages.some((p) => p.dir === 'country' && p.id === other.id));
  assert.ok(bad.warnings.some((w) => w.kind === 'country' && w.id === other.id && w.code === 'template'));
  assert.ok(!bad.files.get('countries/index.html').includes(`/${other.slug}/`));
});

// ---------------------------------------------------------------- the plugin

test('the plugin makes the pages once when the build starts, hands the links to the root document, and writes them after the overview file; a throw anywhere leaves the build as it was', async () => {
  const tmp = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), 'static-pages-plugin-'));
  try {
    const lines = [];
    const log = (l) => lines.push(l);
    const web = path.resolve(here, '..');
    const dist = path.join(tmp, 'dist');
    fs.mkdirSync(path.join(dist, 'data'), { recursive: true });
    fs.writeFileSync(path.join(dist, 'sitemap.xml'), 'FALLBACK');
    // what the build folder holds when the pages are written: the overview file must be there already
    const seen = [];
    const real = await import('./pages.mjs');
    const loadPages = async () => ({ ...real, writePages: (d, f) => { seen.push(fs.existsSync(path.join(d, 'data/freight/lanes-overview.json'))); return real.writePages(d, f); } });
    const plugin = siteBuild({ log, loadPages });
    plugin.configResolved({ root: web, build: { outDir: dist } });
    await plugin.buildStart();
    assert.ok(lines.every((l) => /^::warning::static pages: \S+ \S+ left out: /.test(l)), lines.find((l) => !/^::warning::static pages: \S+ \S+ left out: /.test(l)));
    assert.equal(lines.length, built.warnings.length, 'one line for each warning');
    const html = plugin.transformIndexHtml.handler(site.html);
    assert.ok(html.includes('<nav aria-label="Pages">') && html.includes('./commodity/copper/'), 'the root document holds the links');
    await plugin.closeBundle();
    // a lane file that changed shape leaves no overview file: a finding about the data, whose cause the plugin printed
    const overviewWarning = lines.find((l) => l.startsWith('::warning::lanes overview: '));
    if (dataCheck(!overviewWarning, overviewWarning?.replace(/^::warning::/, '') ?? '')) assert.deepEqual(seen, [true], 'the overview file is written before the pages');
    assert.ok(fs.existsSync(path.join(dist, 'commodity/copper/index.html')) && fs.existsSync(path.join(dist, 'pages.css')));
    assert.equal(fs.readFileSync(path.join(dist, 'sitemap.xml'), 'utf8'), built.files.get('sitemap.xml'));

    // a module that throws: the hook returns, the root document has no list, nothing is written
    for (const [name, loader] of [
      ['buildPages throws', async () => ({ readSiteData: () => ({}), buildPages: () => { throw new Error('made failure'); }, formatWarning, writePages })],
      ['the module cannot be loaded', async () => { throw new Error('cannot load'); }],
    ]) {
      const l2 = [];
      const d2 = path.join(tmp, `dist-${name.length}`);
      fs.mkdirSync(path.join(d2, 'data'), { recursive: true });
      const p2 = siteBuild({ log: (x) => l2.push(x), loadPages: loader });
      p2.configResolved({ root: web, build: { outDir: d2 } });
      await p2.buildStart();
      assert.ok(l2.some((x) => /^::warning::static pages: /.test(x)), name);
      const out = p2.transformIndexHtml.handler(site.html);
      assert.ok(out.includes('id="intro"') && !out.includes('<nav aria-label="Pages">'), `${name}: the intro without links`);
      await p2.closeBundle();
      assert.ok(!fs.existsSync(path.join(d2, 'commodity')), `${name}: nothing half-written`);
    }
    // a write that throws: a warning, no exception, nothing left
    const l3 = [];
    const d3 = path.join(tmp, 'dist3');
    fs.mkdirSync(path.join(d3, 'data'), { recursive: true });
    fs.writeFileSync(path.join(d3, 'sitemap.xml'), 'FALLBACK');
    const p3 = siteBuild({ log: (x) => l3.push(x), loadPages: async () => ({ ...real, writePages: () => { throw new Error('disk full'); } }) });
    p3.configResolved({ root: web, build: { outDir: d3 } });
    await p3.buildStart();
    await p3.closeBundle();
    assert.ok(l3.some((x) => /^::warning::static pages: nothing written: disk full/.test(x)));
    assert.equal(fs.readFileSync(path.join(d3, 'sitemap.xml'), 'utf8'), 'FALLBACK');
    // the plugin itself only builds
    assert.equal(plugin.apply, 'build');
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('the value of a figure on a page is what the app writes for it: fig() of the figure, and for a key figure the text of altKpi', () => {
  const p = built.pages.find((x) => x.id === 'crude-oil');
  const html = pageHtml(p);
  let n = 0;
  for (const r of p.facts.blocks.flatMap((b) => b.rows)) {
    if (!r.fig) continue;
    if (r.kind !== 'tile') assert.equal(r.value, figText(r.fig), r.fact);
    assert.ok(html.includes(`>${r.value.replace(/&/g, '&amp;')}<`), `${r.fact}: the value is on the page`);
    n++;
  }
  assert.ok(n > 3, 'figures were checked');
});
