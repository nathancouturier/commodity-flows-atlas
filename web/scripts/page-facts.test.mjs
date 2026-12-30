/**
 * What a static page may say (src/lib/pageFacts.ts, src/lib/figureText.ts): the licence rule, the description, the addresses, the closing line of credits and the facts of a
 * commodity, a passage, a vessel class and a country, over the real data of the repository; the figure functions that the app and the pages share; and the guards that keep the rest of
 * pageFacts.ts out of the app. Reads files of the repository only (no browser, no build, no network): `node web/scripts/page-facts.test.mjs`. The facts of a route and of an event, the
 * two lists and the words of an event that the app shares with the pages are tested in the second half of the file.
 *
 * What depends on the data (a page that lost its description, a description out of bounds, a figure that the rule left out where a page expected it) goes through
 * `dataCheck`: with `PAGES_CHECKS=warn` (a scheduled update) it is a `::warning::` line. What depends on the code alone (a rule on a made input) is an `assert` and always fails.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { atlasKind, fig, fmt, fmtEst, fmtFlow, pct, pctText, sig2, FAMILY_LABEL, SEGMENT_LABEL, SHARE_LABEL } from '../src/lib/figureText.ts';
import { checkedText, EVENT_KIND_LABEL, fmtEventDate } from '../src/lib/eventText.ts';
import { routeChipLabels } from '../src/lib/cargoChips.ts';
import { GROUP_LABEL, LANE_GROUPS } from '../src/lib/laneGroups.ts';
import { licenceAllows, licenceShort } from '../src/lib/licence.ts';
import { isLinkOnly, LINK_ONLY_MARK } from '../src/lib/linkOnly.ts';
import { pageTables } from '../src/lib/commodityTables.ts';
import {
  altKpi, SOURCE_SHORT_NAME, CLAUSE_TAKEN, clausesOf, commodityFacts, countriesList, countryFacts, countryWhy, dataLine, eventFacts, eventsList, EVENT_PROSE_HOSTS, exportsLabel, factSource, firstSentence, HELD_BACK, hashFor, metaDescription, namesHeldSource, NOT_REPRINTED, pageTitle, passageFacts, passageWhy, printable,
  printableReason, proseCredit, sourceReason, reprint, routeFacts, withoutPointer, routesList, routeTitle, shareAlike, slug, TWICE_IN_APP, uniqueSlugs, vesselFacts,
} from '../src/lib/pageFacts.ts';
import { dataCheck, warnOnly } from './pages-checks.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '../..');
const J = (p) => JSON.parse(fs.readFileSync(path.join(root, 'data', p), 'utf8'));
const text = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');
const clone = (o) => JSON.parse(JSON.stringify(o));

const registryList = J('sources.json');
const registry = Object.fromEntries(registryList.map((s) => [s.id, s]));
const index = J('commodities/index.json');
const commodityFile = (id) => J(`commodities/${id}.json`);
const chokepoints = J('freight/chokepoints.json');
const vessels = J('freight/vessel-classes.json');
const routes = J('freight/routes.json');
const events = J('freight/events.json');
const alerts = J('freight/alerts.json');
const countries = J('countries/index.json');
const cat = { countries, commodities: index, chokepoints, vessels, routes, events };

const commodityPages = index.map((c) => ({ c, f: commodityFacts(c, commodityFile(c.id), registry, cat) }));
const passagePages = chokepoints.map((c) => ({ c, f: passageFacts(c, alerts, registry, cat) }));
const vesselPages = vessels.map((c) => ({ c, f: vesselFacts(c, registry, cat) }));
const KINDS = { commodity: commodityPages, passage: passagePages, vessel: vesselPages };

const US_IDS = ['usgs-mcs', 'usgs-myb', 'usda-psd'];
const MONTHS = 'January|February|March|April|May|June|July|August|September|October|November|December';
/** The registry says when a page was read: "read 25 November 2026" or "read on 25 November 2026" (the USGS entries use the second). */
const READ_DATE = new RegExp(`\\bread (?:on )?\\d{1,2} (?:${MONTHS}) \\d{4}\\b`, 'i');
/**
 * The rule of each US id, said by what its registry text must hold to be printed on a page a search engine copies: the page of the publisher's own terms with its address, the date
 * it was read and the publisher's sentence quoted. An id is held back exactly while its text does not hold them.
 */
const US_RULES = {
  'usgs-mcs': (t) => READ_DATE.test(t) && t.includes('https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits') && t.includes('USGS-authored or produced data and information are considered to be in the U.S. Public Domain.'),
  'usgs-myb': (t) => US_RULES['usgs-mcs'](t),
  'usda-psd': (t) => READ_DATE.test(t) && /https:\/\/\S*usda\.gov\S*/.test(t) && /"[^"]{30,}"/.test(t),
};

// ---------------------------------------------------------------- the licence rule

test('printable is the registry entry, not link-only, with a permission in its licence text, and not held back: on every entry of the real registry', () => {
  for (const s of registryList) {
    const expected = licenceAllows(s.licence) && !isLinkOnly(s) && !HELD_BACK.includes(s.id);
    assert.equal(printable(s), expected, s.id);
  }
  assert.equal(printable(undefined), false);
  assert.equal(printable(null), false);
});

test('printable on made entries: link-only, terms to be confirmed, a permission with a quoted sentence, a held-back id', () => {
  const e = (o) => ({ id: 'x', name: 'x', publisher: 'X', url: '', licence: 'CC BY 4.0', update: '', ...o });
  assert.equal(printable(e({})), true);
  assert.equal(printable(e({ licence: 'Public domain (US Government publications are in the public domain; "Source: X", read 3 March 2026)' })), true);
  assert.equal(printable(e({ use: `a publisher the atlas only links to: ${LINK_ONLY_MARK}` })), false, 'link only');
  assert.equal(printable(e({ licence: 'CC BY 4.0 (terms to be confirmed)' })), false, 'a permission named and not confirmed');
  assert.equal(printable(e({ licence: 'Terms not read' })), false);
  assert.equal(printable(e({ licence: '' })), false);
  for (const id of HELD_BACK) assert.equal(printable(e({ id, licence: 'Public domain (US Government)' })), false, `${id} is held back whatever its text says`);
});

test('printableReason names why a figure may not be printed, and is null for one that may', () => {
  const reg = {
    ok: { id: 'ok', licence: 'CC BY 4.0', publisher: 'Ok' },
    linked: { id: 'linked', licence: 'CC BY 4.0', use: LINK_ONLY_MARK },
    maybe: { id: 'maybe', licence: 'CC BY 4.0 (terms to be confirmed)' },
    held: { id: HELD_BACK[0], licence: 'Public domain (US Government)' },
  };
  assert.equal(printableReason({ s: 'ok', y: 2024, v: 1 }, reg), null);
  assert.equal(printableReason({ s: 'ok', y: '2Q26', v: 0 }, reg), null, 'a quarter is a year, a zero is a value');
  assert.equal(printableReason({ s: 'nope', y: 2024, v: 1 }, reg), 'unknown source');
  assert.equal(printableReason({ s: 'linked', y: 2024, v: 1 }, reg), 'link only');
  assert.equal(printableReason({ s: 'maybe', y: 2024, v: 1 }, reg), 'no permission');
  assert.equal(printableReason({ s: 'held', y: 2024, v: 1 }, reg), 'held back');
  assert.equal(printableReason({ s: 'ok', v: 1 }, reg), 'no year');
  assert.equal(printableReason({ s: 'ok', y: '', v: 1 }, reg), 'no year');
  assert.equal(printableReason({ s: 'ok', y: 2024 }, reg), 'no value');
  assert.equal(printableReason({ s: 'ok', y: 2024, v: NaN }, reg), 'no value');
  assert.equal(printableReason({ s: 'ok', y: 2024, v: Infinity }, reg), 'no value');
});

test('every held-back id is in the registry; each US id is held back exactly while its registry text lacks the page it read, its address, its sentence and the date; the PortWatch ids only need to exist', () => {
  for (const id of HELD_BACK) assert.ok(registry[id], `${id} is in HELD_BACK and not in data/sources.json`);
  assert.equal(new Set(HELD_BACK).size, HELD_BACK.length, 'no id twice');
  // the expression: both ways of writing the date the registry uses
  for (const t of ['(read on 25 November 2026)', 'read 25 November 2026', 'Read on 3 December 2026:']) assert.match(t, READ_DATE, t);
  for (const t of ['read in November 2026', 'was read on the page', 'Public domain (US Government)', 'reader 25 November 2026']) assert.doesNotMatch(t, READ_DATE, t);
  for (const id of US_IDS) {
    const leaves = US_RULES[id](registry[id].licence);
    assert.equal(HELD_BACK.includes(id), !leaves, leaves ? `the registry now quotes the page of ${id}, its address and the date it was read: remove ${id} from HELD_BACK in src/lib/pageFacts.ts` : `${id} is not in HELD_BACK and its registry text lacks the page it read, its sentence or the date`);
  }
  // the registry texts of the two USGS entries, and the state of the USDA's
  for (const id of ['usgs-mcs', 'usgs-myb']) assert.ok(US_RULES[id](registry[id].licence) && printable(registry[id]), id);
  assert.ok(!US_RULES['usda-psd'](registry['usda-psd'].licence), 'usda-psd still has no sentence read');
  for (const id of ['portwatch', 'portwatch-ports', 'portwatch-port-traffic']) assert.ok(HELD_BACK.includes(id), id);
  // nothing else is held back by an edit of this list alone
  assert.deepEqual([...HELD_BACK].sort(), [...US_IDS.filter((id) => !US_RULES[id](registry[id].licence)), 'portwatch', 'portwatch-ports', 'portwatch-port-traffic'].sort());
});

test('the hosts whose prose may be quoted name registry entries that pass the rule; any other host is not quoted', () => {
  for (const [host, id] of Object.entries(EVENT_PROSE_HOSTS)) {
    assert.ok(registry[id], `${host} points to ${id}, which is not in the registry`);
    assert.equal(printable(registry[id]), true, `${id} (${host})`);
  }
  assert.deepEqual(Object.keys(EVENT_PROSE_HOSTS).sort(), ['en.wikipedia.org', 'www.eia.gov']);
  assert.equal(proseCredit('https://en.wikipedia.org/wiki/Red_Sea_crisis', registry)?.s, 'wikipedia');
  assert.equal(proseCredit('https://www.eia.gov/todayinenergy/detail.php?id=1', registry)?.s, 'eia-todayinenergy');
  assert.equal(proseCredit('https://www.whitehouse.gov/briefing-room/x', registry), null);
  assert.equal(proseCredit('https://en.wikipedia.org.example.com/wiki/x', registry), null, 'the host is the whole host');
  assert.equal(proseCredit('not an address', registry), null);
  assert.equal(proseCredit(undefined, registry), null);
  assert.match(proseCredit('https://en.wikipedia.org/wiki/x', registry).credit, /CC BY-SA 4\.0/, 'the licence short name stands beside Wikipedia text');
  assert.doesNotMatch(proseCredit('https://www.eia.gov/x', registry).credit, /CC BY/);
});

test('the pattern that keeps a sentence naming a held source off a page matches the registry names of those sources', () => {
  for (const id of ['baltic', 'baltic-circulars', 'wilhelmsen-lpg-sizes', 'portwatch', 'portwatch-ports', 'portwatch-port-traffic']) {
    const s = registry[id];
    assert.ok(namesHeldSource(s.name) || namesHeldSource(s.publisher), `${id}: neither "${s.name}" nor "${s.publisher}" is matched`);
  }
  assert.equal(namesHeldSource('Baltic standard vessel moved from 180,000 to 182,000 dwt'), true);
  assert.equal(namesHeldSource('The Atlas puts the class first on the lanes of rice'), false);
});

// ---------------------------------------------------------------- the pages, over the real data

/** The figure a fact path points to, read from the data: the path is the one the page records. */
function resolve(fact) {
  const [kind, id, ...tail] = fact.split(':');
  const rest = tail.join(':');
  if (kind === 'alert') return { text: alerts.find((a) => a.id === id).text };
  if (kind === 'commodity') {
    const d = commodityFile(id);
    const m = /^summary\.(\w+)$/.exec(rest);
    if (m) return { fig: d.summary[m[1]] };
    const r = /^(.+)\.(?:rows\.(\d+)|caveat)$/.exec(rest);
    const table = r[1] === 'refinery' ? d.refinery : (d[r[1]] ?? d.extra.find((x) => x.key === r[1]).table);
    // the warning of a table about a country that is not among the rows printed: its clauses that name no source the rule leaves out
    if (r[2] === undefined) return { text: reprint(withoutPointer(table.caveat)).text };
    return { row: table.rows[Number(r[2])], table };
  }
  if (kind === 'chokepoint') {
    const cp = chokepoints.find((c) => c.id === id);
    if (rest === 'limits') return { text: cp.limits };
    if (rest === 'credit') return { text: '' };
    const m = /^shares\.(\d+)\.f$/.exec(rest);
    return { fig: cp.shares[Number(m[1])].f };
  }
  const v = vessels.find((c) => c.id === id);
  if (rest === 'size') return { range: v.size };
  if (rest === 'size.typical') return { range: v.size };
  if (rest === 'speed') return { fig: v.speed };
  if (rest === 'fleet') return { fig: v.fleet };
  if (rest === 'notes') return { text: v.notes };
  let m = /^constraints\.(\d+)$/.exec(rest);
  if (m) return { text: v.constraints[Number(m[1])] };
  m = /^canals\.(suez|panama)$/.exec(rest);
  return { text: v.canals[m[1]] };
}

const allPages = Object.entries(KINDS).flatMap(([kind, list]) => list.filter((p) => p.f).map((p) => ({ kind, id: p.c.id, f: p.f })));
const allRows = allPages.flatMap((p) => p.f.blocks.flatMap((b) => b.rows.map((r) => ({ ...p, block: b.heading, r }))));

test('the pages that would be written are the entries of the data less those the rule leaves without a description: counted from the data, not typed', () => {
  const lost = { commodity: [], passage: [], vessel: [] };
  for (const { c, f } of commodityPages) if (!f && c.blurb && c.name.length <= 80) lost.commodity.push(c.id);
  // a passage whose summary names a source the rule leaves out, and that has no banner, no published flow and no limits, has no page by the rule: links alone do not make one
  const nothingOfItsOwn = (c) => namesHeldSource(c.summary ?? '') && !alerts.some((a) => a.chokepoints.includes(c.id)) && !(c.shares ?? []).length && !c.limits;
  for (const { c, f } of passagePages) if (!f && c.summary && c.name.length <= 80 && !nothingOfItsOwn(c)) lost.passage.push(c.id);
  for (const { c, f } of vesselPages) {
    if (f) continue;
    // a class with no page: neither the first sentence of its band's words nor of its notes can be printed (their source fails the rule or they name a source it leaves out)
    const printableSentence = (s, t) => !!t && !printableReason({ s, y: 1, v: 1 }, registry) && !!firstSentence(t) && !namesHeldSource(firstSentence(t));
    if (printableSentence(c.size.s ?? c.s, c.size.n) || printableSentence(c.s, c.notes)) lost.vessel.push(c.id);
  }
  console.log(`pages written: commodities ${commodityPages.filter((p) => p.f).length} of ${index.length}, passages ${passagePages.filter((p) => p.f).length} of ${chokepoints.length}, vessel classes ${vesselPages.filter((p) => p.f).length} of ${vessels.length}`);
  const noPage = vesselPages.filter((p) => !p.f).map((p) => p.c.id);
  if (noPage.length) console.log(`vessel classes with no page (no description of their own that the rule lets through): ${noPage.join(', ')}`);
  for (const [k, ids] of Object.entries(lost)) dataCheck(ids.length === 0, `static pages: ${k} pages lost although the data have a description: ${ids.join(', ')}`);
  // the kind of page and the names of its blocks are what the data say
  // a passage whose summary is not printed has no lede: its page is made of its figures
  for (const { kind, f } of allPages) assert.ok(f.title && f.kicker && (f.description || (kind === 'passage' && f.blocks.length)) && f.meta && f.hash.startsWith('#'));
});

test('every printed row has a source in the registry that passes the rule and a year; none is from a held-back source; no Baltic source is on any page', () => {
  for (const { kind, id, block, r } of allRows) {
    const where = `${kind} ${id} / ${block} / ${r.fact}`;
    assert.ok(r.refs.length > 0, `${where}: no source`);
    for (const ref of r.refs) {
      assert.ok(registry[ref.s], `${where}: ${ref.s} is not in the registry`);
      assert.equal(printable(registry[ref.s]), true, `${where}: ${ref.s} fails the rule`);
      assert.ok(!HELD_BACK.includes(ref.s), `${where}: ${ref.s} is held back`);
      assert.ok(!/^baltic/.test(ref.s), `${where}: a Baltic source`);
      if (['tile', 'row', 'fig', 'range'].includes(r.kind)) assert.ok(ref.y != null && ref.y !== '', `${where}: no year`);
    }
  }
  for (const { kind, id, f } of allPages) {
    for (const s of f.sources) {
      assert.ok(registry[s], `${kind} ${id}: ${s}`);
      assert.equal(printable(registry[s]), true, `${kind} ${id}: ${s}`);
      assert.ok(!/^baltic/.test(s) && !HELD_BACK.includes(s), `${kind} ${id}: ${s}`);
    }
  }
  assert.ok(allRows.length > 0);
});

test('the value of a figure is what fig() writes for the figure found by the path of the row, and the source line is factSource()', () => {
  let n = 0;
  for (const { kind, id, r } of allRows) {
    if (!['tile', 'row', 'fig'].includes(r.kind)) continue;
    n++;
    const where = `${kind} ${id} ${r.fact}`;
    const at = resolve(r.fact);
    const f = r.fig;
    assert.ok(f, `${where}: no figure`);
    if (at.fig) {
      // a key figure or a published flow: the very figure of the file
      assert.deepEqual({ v: f.v, u: f.u, y: f.y, s: f.s }, { v: at.fig.v, u: at.fig.u, y: at.fig.y, s: at.fig.s }, where);
    } else {
      // a row of a table: the row's value in the table's unit and year, from the row's own source or the table's
      assert.deepEqual({ v: f.v, u: f.u, y: f.y, s: f.s }, { v: at.row.v, u: at.table.u, y: at.table.y, s: at.row.s ?? at.table.s }, where);
    }
    // a bracketed conversion whose note names a source the rule leaves out is not printed with the figure
    const unbracketed = r.kind === 'tile' && at.fig.alt && namesHeldSource(at.fig.alt.n);
    if (r.kind === 'tile') assert.equal(r.value, altKpi(unbracketed ? { ...at.fig, alt: undefined } : at.fig).value ?? fig(at.fig), where);
    else assert.equal(r.value, fig(f), where);
    // the assumed speed of a class says "Atlas assumption" where factSource would name the registry's publisher
    // a row the atlas estimated from the table's source carries the table's line, as the app's table does
    const line = r.kind === 'tile' ? (altKpi(at.fig).sub ?? factSource(at.fig, registry)) : r.fact.endsWith(':speed') ? `Atlas assumption · ${f.y}` : at.table ? factSource({ ...f, s: at.table.s }, registry) : factSource(f, registry);
    assert.equal(r.source, line, where);
  }
  assert.ok(n > 100, 'figures were checked');
});

test('a prose row, a size band and a description are the words of the data, not retyped', () => {
  for (const { kind, id, r } of allRows) {
    if (r.kind !== 'text' && r.kind !== 'range') continue;
    const at = resolve(r.fact);
    if (r.fact.endsWith(':credit')) {
      // the credit of a text adapted from Wikipedia: fixed words and the licence short name the registry gives
      assert.match(r.value, /^Text adapted from Wikipedia(?: \(CC BY-SA [\d.]+\))?$/, r.fact);
      continue;
    }
    if (r.kind === 'text') {
      const t = at.text;
      assert.ok(r.value === t || t.startsWith(r.value), `${kind} ${id} ${r.fact}: "${r.value}" is not in "${t}"`);
    } else {
      assert.ok(at.range.max > 0);
      assert.ok(r.value.includes(fmt(at.range.max)) || r.value.includes(fmt(at.range.typical)), `${id} ${r.fact}`);
    }
  }
  for (const { c, f } of commodityPages) if (f) assert.equal(f.description, c.blurb);
  for (const { c, f } of passagePages) if (f) assert.equal(f.description, c.summary);
});

test('a figure or a block the rule leaves out is counted: the figures printed and left out are those of the data', () => {
  for (const { c, f } of commodityPages) {
    const d = commodityFile(c.id);
    const tiles = ['production', 'exports', 'reserves', 'consumption', 'seaborne'].filter((k) => d.summary?.[k]).length;
    const t = pageTables(d, c.id);
    // a ranking of a source the rule leaves out counts as left out, and the main table of its kind is on the page in its place
    const five = (x) => Math.min(5, x?.data.rows.length ?? 0);
    const rows = ['production', 'exports', 'imports'].reduce((a, k) => {
      const [first, ...others] = t.kinds[k];
      return a + five(first) + (first && sourceReason(first.data.s, registry) ? five(others.find((x) => x.key === k)) : 0);
    }, 0);
    const printed = f.blocks.reduce((a, b) => a + b.rows.filter((r) => !r.fact.endsWith('.caveat')).length, 0);
    const left = f.left.reduce((a, l) => a + l.n, 0);
    assert.equal(printed + left, tiles + rows, c.id);
  }
  for (const { c, f } of passagePages) {
    if (!f) continue;
    const flows = (c.shares ?? []).length;
    const printed = f.blocks.filter((b) => b.heading === 'Published flows').reduce((a, b) => a + b.rows.length, 0);
    const left = f.left.filter((l) => l.what.includes(':shares.')).reduce((a, l) => a + l.n, 0);
    assert.equal(printed + left, flows, c.id);
  }
});

test('LNG: the rule leaves out GIIGNL\'s ranking of the exporters, and the customs table stands in its place under its own title', () => {
  const meta = index.find((c) => c.id === 'lng');
  const file = commodityFile('lng');
  const headings = (f) => f.blocks.map((b) => b.heading);
  assert.equal(sourceReason('giignl-2026', registry), 'no permission');
  const { f } = commodityPages.find((x) => x.c.id === 'lng');
  assert.equal(f.left.filter((l) => l.what.startsWith('commodity:lng:giignl-exports.rows.') && l.why === 'no permission' && l.s === 'giignl-2026').length, 5);
  assert.ok(!f.sources.includes('giignl-2026'));
  assert.deepEqual(headings(f).filter((h) => /xporters/.test(h)), ['Exporters (customs data)'], 'the page never calls the customs order the top exporters');
  const rows = f.blocks.find((b) => b.heading === 'Exporters (customs data)').rows;
  assert.deepEqual(rows.map((r) => [r.fact, r.source]), [0, 1, 2, 3, 4].map((i) => [`commodity:lng:exports.rows.${i}`, `CEPII · ${file.exports.y}`]));
  // a registry text that states a permission prints the ranking, and the customs table goes back behind it, as in the app
  const open = { ...registry, 'giignl-2026': { ...registry['giignl-2026'], licence: 'CC BY 4.0' } };
  const g = commodityFacts(meta, file, open, cat);
  assert.deepEqual(headings(g).filter((h) => /xporters/.test(h)), ['Top exporters, GIIGNL 2025']);
  // a page whose first table is the main one never prints a further table in its place
  const held = { ...registry, baci: { ...registry.baci, licence: 'No licence stated' } };
  const copper = commodityFacts(index.find((c) => c.id === 'copper'), commodityFile('copper'), held, cat);
  assert.ok(!headings(copper).some((h) => /xporters/.test(h)));
});

test('the figures the rule leaves out of the pages, by source and kind of page (printed as a table)', () => {
  const by = {};
  const printed = { commodity: 0, passage: 0, vessel: 0 };
  for (const [kind, list] of Object.entries(KINDS))
    for (const { f } of list) {
      if (!f) continue;
      printed[kind] += f.blocks.reduce((a, b) => a + b.rows.length, 0);
      for (const l of f.left) {
        const key = `${l.s ?? '(no source)'} | ${l.why}`;
        by[key] ??= { commodity: 0, passage: 0, vessel: 0 };
        by[key][kind] += l.n;
      }
    }
  const lines = Object.entries(by).sort((a, b) => b[1].commodity + b[1].passage + b[1].vessel - (a[1].commodity + a[1].passage + a[1].vessel));
  console.log('left out of the pages (figures or blocks), by source | reason: commodity, passage, vessel class');
  for (const [k, v] of lines) console.log(`  ${k.padEnd(52)} ${String(v.commodity).padStart(4)} ${String(v.passage).padStart(4)} ${String(v.vessel).padStart(4)}`);
  const sum = (k) => Object.values(by).reduce((a, v) => a + v[k], 0);
  console.log(`printed rows: commodity ${printed.commodity}, passage ${printed.passage}, vessel class ${printed.vessel}; left out: commodity ${sum('commodity')}, passage ${sum('passage')}, vessel class ${sum('vessel')}`);
  assert.ok(Object.keys(by).length > 0);
  // the figures left out of the commodity pages by the held-back ids, per id (what the three US ids cost the pages)
  for (const id of HELD_BACK) {
    const n = Object.entries(by).filter(([k]) => k.startsWith(`${id} |`)).reduce((a, [, v]) => a + v.commodity + v.passage + v.vessel, 0);
    console.log(`  held back ${id}: ${n} figures or blocks left out`);
  }
});

test('the closing line names the publisher and the licence of every source of the page, in the order of first use; a citation that is a sentence of its own comes after the list', () => {
  const isSentence = (c) => !!c && (c.endsWith('.') || c.startsWith('Source:'));
  let withSentence = 0;
  for (const { kind, id, f } of allPages) {
    const line = dataLine(f.sources, registry);
    const parts = f.sources.map((s) => ({ s, cite: registry[s].cite?.trim(), part: registry[s].cite?.trim() || `${registry[s].publisher} (${licenceShort(registry[s].licence)})` }));
    const items = parts.filter((x) => !isSentence(x.cite));
    const sentences = parts.filter((x) => isSentence(x.cite));
    if (items.length) assert.ok(line.startsWith('Data: '), line);
    else assert.ok(!line.includes('Data:'), `${kind} ${id}: a line of sentences only has no label: "${line}"`);
    // the list: the items in the order of first use, then each sentence in the order of first use, once, with one full stop at its end
    let at = 0;
    for (const x of items) {
      const i = line.indexOf(x.part, at);
      assert.ok(i >= 0, `${kind} ${id}: ${x.part} is not in "${line}" after position ${at}`);
      at = i;
    }
    for (const x of sentences) {
      withSentence++;
      const t = x.cite.endsWith('.') ? x.cite : `${x.cite}.`;
      const i = line.indexOf(t, at);
      assert.ok(i >= 0, `${kind} ${id}: ${t} is not in "${line}" after position ${at}`);
      assert.ok(i === 0 || line[i - 1] === ' ', `${kind} ${id}: the sentence does not start a sentence of the line`);
      assert.equal(line.split(t).length, 2, `${kind} ${id}: the sentence is printed once`);
      at = i;
    }
    assert.ok(!/[.;]\s*;|\.\./.test(line.replace(/\.\.\./g, '')) && !line.includes('.;'), `${kind} ${id}: a stray full stop or semicolon in "${line}"`);
    // a page with no figure and no quoted sentence names no source: its closing line is empty
    if (!f.sources.length) assert.equal(f.blocks.length, 0, `${kind} ${id}: rows without a source`);
    assert.equal(line === '', f.sources.length === 0, `${kind} ${id}: the closing line is "${line}" for ${f.sources.length} sources`);
  }
  dataCheck(withSentence > 0, 'static pages: no page credits a source by a citation that is a sentence of its own');
  // CEPII's entry carries its citation (the producer, the dataset, the version, the date of last update and the licence); without one the line names the publisher and the licence
  assert.equal(dataLine(['atlas', 'baci', 'atlas'], registry), `Data: ${registry.atlas.publisher} (CC BY 4.0); ${registry.baci.cite ?? `${registry.baci.publisher} (Etalab Open Licence 2.0)`}`);
  assert.equal(dataLine(['atlas', 'baci'], { ...registry, baci: { ...registry.baci, cite: undefined } }), `Data: ${registry.atlas.publisher} (CC BY 4.0); ${registry.baci.publisher} (Etalab Open Licence 2.0)`);
  assert.equal(dataLine(['eia-ng', 'eia-todayinenergy'], registry), `Data: ${registry['eia-ng'].publisher} (Public domain)`, 'one publisher with one licence is named once');
  assert.equal(dataLine(['nope'], registry), 'Data: nope');
  assert.equal(dataLine([], registry), '');
});

test('the closing line: the list of publishers and citations that are no sentence, then each citation that is a sentence of its own, word for word, ending with one full stop; sentences alone have no label', () => {
  const FAO = 'FAO. 2025. FAOSTAT: Crops and livestock products. Accessed on 22 November 2026. https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0.';
  const EIA = 'Source: U.S. Energy Information Administration (Mar 2026)';
  const BACI = 'CEPII, BACI, version 202601, last update 30 January 2026 (Etalab Open Licence 2.0)';
  const reg = {
    fao: { id: 'fao', publisher: 'Food and Agriculture Organization of the United Nations', licence: 'CC BY 4.0, as the FAO states', cite: FAO },
    eia: { id: 'eia', publisher: 'U.S. Energy Information Administration', licence: 'Public domain, as the EIA states', cite: EIA },
    eia2: { id: 'eia2', publisher: 'U.S. Energy Information Administration', licence: 'Public domain, as the EIA states', cite: `${EIA}.` },
    eiacoal: { id: 'eiacoal', publisher: 'U.S. Energy Information Administration', licence: 'Public domain', cite: 'Source: U.S. Energy Information Administration (Oct 2026)' },
    baci: { id: 'baci', publisher: 'CEPII', licence: 'Etalab Open Licence 2.0', cite: BACI },
    usgs: { id: 'usgs', publisher: 'U.S. Geological Survey', licence: 'Public domain (US Government)' },
    wiki: { id: 'wiki', publisher: 'Wikipedia contributors', licence: 'CC BY-SA 4.0 (Wikipedia)' },
  };
  // a list only: as before
  assert.equal(dataLine(['usgs', 'wiki'], reg), 'Data: U.S. Geological Survey (Public domain); Wikipedia contributors (CC BY-SA 4.0)');
  assert.equal(dataLine(['baci', 'usgs'], reg), `Data: ${BACI}; U.S. Geological Survey (Public domain)`, 'CEPII\'s citation neither ends with a full stop nor begins with "Source:": an item of the list');
  // the list, then one sentence
  assert.equal(dataLine(['wiki', 'eia', 'usgs'], reg), 'Data: Wikipedia contributors (CC BY-SA 4.0); U.S. Geological Survey (Public domain). Source: U.S. Energy Information Administration (Mar 2026).');
  assert.equal(dataLine(['baci', 'usgs', 'fao'], reg), `Data: ${BACI}; U.S. Geological Survey (Public domain). ${FAO}`);
  // the list, then two sentences, in the order of first use
  assert.equal(dataLine(['eia', 'usgs', 'fao'], reg), `Data: U.S. Geological Survey (Public domain). ${EIA}. ${FAO}`);
  assert.equal(dataLine(['fao', 'usgs', 'eia'], reg), `Data: U.S. Geological Survey (Public domain). ${FAO} ${EIA}.`);
  // sentences only: no label
  assert.equal(dataLine(['eia'], reg), `${EIA}.`);
  assert.equal(dataLine(['fao', 'eia'], reg), `${FAO} ${EIA}.`);
  // a citation without a full stop that begins with "Source:" gets one; one that has it gets no second; the same citation twice is printed once, and with and without its stop it is the same one
  assert.equal(dataLine(['eia2'], reg), `${EIA}.`);
  assert.equal(dataLine(['eia', 'usgs', 'eia'], reg), `Data: U.S. Geological Survey (Public domain). ${EIA}.`);
  assert.equal(dataLine(['fao', 'fao', 'usgs'], reg), `Data: U.S. Geological Survey (Public domain). ${FAO}`);
  assert.equal(dataLine(['eia', 'eia2'], reg), `${EIA}.`, 'the same sentence with and without its stop is printed once');
  // two sentences of the same publisher are two sentences; a list item that two entries give is printed once
  assert.equal(dataLine(['eia', 'eiacoal'], reg), `${EIA}. Source: U.S. Energy Information Administration (Oct 2026).`);
  assert.equal(dataLine(['usgs', 'usgs'], reg), 'Data: U.S. Geological Survey (Public domain)');
  // an empty citation is no citation; no source, no line
  assert.equal(dataLine(['usgs'], { usgs: { ...reg.usgs, cite: '  ' } }), 'Data: U.S. Geological Survey (Public domain)');
  assert.equal(dataLine([], reg), '');
});

test('a source whose registry entry carries a citation is credited by it in the closing line, in place of its publisher and its licence; any other is credited as before', () => {
  const FAO = 'FAO. 2026. FAOSTAT: Crops and livestock products. Accessed on 05 March 2027. https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0.';
  const EIA = 'Source: U.S. Energy Information Administration (Mar 2026)';
  const reg = {
    faostat: { id: 'faostat', publisher: 'Food and Agriculture Organization of the United Nations', licence: 'CC BY 4.0, as the FAO states', cite: FAO },
    eia: { id: 'eia', publisher: 'U.S. Energy Information Administration', licence: 'Public domain, as the EIA states', cite: EIA },
    baci: { id: 'baci', publisher: 'CEPII', licence: 'Etalab Open Licence 2.0' },
    blank: { id: 'blank', publisher: 'Blank Agency', licence: 'CC BY 4.0', cite: '   ' },
  };
  assert.equal(dataLine(['faostat'], reg), FAO, 'a citation that is a sentence is printed as it is, with no label');
  assert.equal(dataLine(['eia', 'baci', 'faostat'], reg), `Data: CEPII (Etalab Open Licence 2.0). ${EIA}. ${FAO}`, 'a page of three sources: the publisher of the one that has no citation in the list, then the citations that are sentences, in the order of first use');
  assert.equal(dataLine(['eia', 'eia'], reg), `${EIA}.`, 'the same citation is printed once');
  assert.equal(dataLine(['blank'], reg), 'Data: Blank Agency (CC BY 4.0)', 'an empty citation is no citation');
  assert.ok(!dataLine(['faostat'], reg).includes('Food and Agriculture') && !dataLine(['faostat'], reg).includes('CC BY'), 'the publisher and the licence are in place of by the citation');
  // the registry of the repository: a source without a citation is named as before, one with a citation by it, on every page of the data
  let withCite = 0;
  for (const { f } of allPages) {
    if (!f.sources.length) continue;
    const line = dataLine(f.sources, registry);
    for (const id of f.sources) {
      const c = registry[id].cite;
      if (c) {
        withCite++;
        assert.ok(line.includes(c), `${id}: the citation is not in "${line}"`);
        // (another source of the same publisher and licence that has no citation names them itself)
        const named = f.sources.some((o) => o !== id && !registry[o].cite && registry[o].publisher === registry[id].publisher && licenceShort(registry[o].licence) === licenceShort(registry[id].licence));
        assert.equal(line.includes(`${registry[id].publisher} (${licenceShort(registry[id].licence)})`), named, `${id}: the publisher and the licence stand in place of the citation`);
      } else assert.ok(line.includes(`${registry[id].publisher} (${licenceShort(registry[id].licence)})`), `${id}: no citation, and the publisher is not named with its licence`);
    }
  }
  dataCheck(withCite > 0, 'static pages: no page credits a source that has a citation');
  // a citation is printed only where its format has the facts it needs: the FAO's (the year of last update, the day accessed), CEPII's (the version and the date of last update), the EIA's (a date the EIA gives)
  for (const id of ['faostat', 'faostat-rfb']) assert.ok(!('cite' in registry[id]) || /^FAO\. \d{4}\. FAOSTAT: .+ Accessed on \d{2} [A-Z][a-z]+ \d{4}\. https:\/\/\S+ Licence: CC-BY-4\.0\.$/.test(registry[id].cite), id);
  assert.ok(!('cite' in registry.baci) || /^CEPII, BACI, version \d{6}, last update \d{1,2} [A-Z][a-z]+ \d{4} \(Etalab Open Licence 2\.0\)$/.test(registry.baci.cite), 'CEPII');
  // the day the atlas read the international data file is not a date the EIA gives: no citation
  assert.ok(!('cite' in registry['eia-intl']), 'the EIA\'s international data file has no date of the EIA\'s recorded');
  // a registry text that asks for a citation it does not print says so, and one that prints it does not
  for (const id of ['faostat', 'faostat-rfb', 'baci']) assert.equal(/is not yet printed on the pages/.test(registry[id].licence), !registry[id].cite, id);
  assert.match(registry.faostat.licence, /must follow a format/);
});

test('the licence short name stands beside text adapted from a share-alike source, read from the registry; a registry whose text changes changes the line', () => {
  // real data: every row that rests on a share-alike source says so
  let seen = 0;
  for (const { kind, id, r } of allRows) {
    for (const ref of r.refs) {
      const sa = shareAlike(ref.s, registry);
      if (!sa) continue;
      seen++;
      assert.ok(`${r.source} ${r.value}`.includes(sa), `${kind} ${id} ${r.fact}: "${r.source}" does not carry ${sa}`);
    }
  }
  assert.ok(seen > 0, 'a row rests on Wikipedia');
  assert.equal(shareAlike('baci', registry), '');
  // a made registry: the text of the Wikipedia entries changes, the page says the new licence
  const cap = vessels.find((v) => v.id === 'capesize');
  const re = (lic) => {
    const r = clone(registry);
    for (const id of ['wikipedia', 'wikipedia-vessel-classes']) r[id].licence = lic;
    return r;
  };
  const rows = (reg) => vesselFacts(cap, reg, cat)?.blocks.flatMap((b) => b.rows) ?? [];
  assert.ok(rows(registry).some((r) => r.source.includes('(CC BY-SA 4.0)')));
  const v3 = rows(re('CC BY-SA 3.0 (adapted)'));
  assert.ok(v3.some((r) => r.source.includes('(CC BY-SA 3.0)')), 'the new text is read');
  assert.ok(!v3.some((r) => r.source.includes('CC BY-SA 4.0')), 'the old one is gone');
  // the weekly update rewrites data/freight/alerts.json (a banner goes when traffic recovers): the passage and its banner are made here, not read from the file
  const madeCp = { id: 'tst', name: 'Test Strait', kind: 'strait', at: [0, 0], s: 'baci', summary: 'A made strait that the tests describe in plain words.', summarySrc: [{ s: 'baci', url: 'https://x', label: 'CEPII, Test Strait', published: '2026-01-02' }] };
  const madeAlert = { id: 'tst-2026', title: 'Test Strait closed', since: '2026-03-01', severity: 'high', text: 'Transits have stopped since the closure of the strait.', src: 'https://en.wikipedia.org/wiki/Strait_of_Hormuz', chokepoints: ['tst'] };
  const alertPage = (reg) => passageFacts(madeCp, [madeAlert], reg, cat);
  assert.match(alertPage(registry).blocks.find((b) => b.heading === 'Active disruption').rows[0].source, /CC BY-SA 4\.0/);
  assert.match(alertPage(re('CC BY-SA 3.0 (adapted)')).blocks.find((b) => b.heading === 'Active disruption').rows[0].source, /CC BY-SA 3\.0/);
  // a text that no longer states a permission takes the Wikipedia prose and figures off the page
  const none = re('CC BY-SA 4.0 (terms to be confirmed)');
  assert.ok(!rows(none).some((r) => r.refs.some((x) => x.s.startsWith('wikipedia'))));
  assert.ok(!alertPage(none).blocks.some((b) => b.heading === 'Active disruption'));
});

test('a sentence that names a source the rule leaves out stays off a page whatever label stands under it', () => {
  const cap = vessels.find((v) => v.id === 'capesize');
  // the notes of this class quote the Baltic Exchange's standard vessel under a Wikipedia label
  assert.match(cap.notes, /Baltic/);
  const page = vesselFacts(cap, registry, cat);
  assert.ok(!page.blocks.some((b) => b.rows.some((r) => /Baltic|Wilhelmsen|PortWatch/i.test(r.value))));
  assert.ok(!/Baltic/.test(page.description));
  assert.ok(page.left.some((l) => l.what === 'vessel:capesize:notes'));
  // and nothing on any page names a source the registry does not let through, by its publisher's name
  const names = registryList.filter((s) => !printable(s) && s.publisher.length < 60).map((s) => s.publisher.replace(/^The /, ''));
  const hits = [];
  for (const { kind, id, f, r } of allRows) for (const n of names) if (r.kind === 'text' && r.value.toLowerCase().includes(n.toLowerCase())) hits.push(`${kind} ${id} ${r.fact}: ${n}`);
  for (const { kind, id, f } of allPages) for (const n of names) if (f.description.toLowerCase().includes(n.toLowerCase())) hits.push(`${kind} ${id} description: ${n}`);
  dataCheck(hits.length === 0, `static pages: prose that names a source the rule leaves out: ${hits.join('; ')}`);
});

// ---------------------------------------------------------------- the rule on made pages

const madeReg = () => ({
  baci: { id: 'baci', publisher: 'CEPII', licence: 'Etalab Open Licence 2.0' },
  atlas: { id: 'atlas', publisher: 'Commodity Flows Atlas', licence: 'CC BY 4.0 (attribution: Commodity Flows Atlas)' },
  wna: { id: 'wna', publisher: 'World Nuclear Association', licence: 'Copyright World Nuclear Association; figures cited with attribution (terms to be confirmed)' },
  'usda-psd': { id: 'usda-psd', publisher: 'USDA Foreign Agricultural Service', licence: 'Public domain (US Government)' },
  linked: { id: 'linked', publisher: 'Linked only', licence: 'CC BY 4.0', use: `a publisher: ${LINK_ONLY_MARK}` },
  wikipedia: { id: 'wikipedia', publisher: 'Wikimedia Foundation', licence: 'CC BY-SA 4.0 (adapted)' },
});
const madeMeta = { id: 'xite', name: 'Xite', family: 'metals', blurb: 'A made commodity of the tests, described in one sentence.', unit: 'Mt', has: [], rank: 1 };
const rowsOf = (n) => Array.from({ length: n }, (_, i) => ({ c: 'AAA', v: 100 - i }));

test('a commodity page on a made file: the tiles and rows that pass are printed, each other one is left out with its reason, a table is cut at five rows', () => {
  const file = {
    id: 'xite',
    summary: {
      production: { v: 1.5, u: 'Mt', y: 2024, s: 'baci' },
      exports: { v: 2, u: 'Mt', s: 'baci' },
      reserves: { v: 3, u: 'Mt', y: 2024, s: 'wna' },
      consumption: { v: 4, u: 'Mt', y: 2024, s: 'usda-psd' },
      seaborne: { v: 5, u: 'Mt', y: 2024, s: 'linked' },
    },
    production: { y: 2024, s: 'baci', u: 'Mt', world: 1000, rows: rowsOf(7) },
    exports: { y: 2023, s: 'ghost', u: 'Mt', rows: rowsOf(2) },
  };
  const f = commodityFacts(madeMeta, file, madeReg(), {});
  const key = f.blocks.find((b) => b.heading === 'Key figures');
  assert.deepEqual(key.rows.map((r) => [r.label, r.value, r.source]), [['World production', '1.5 Mt', 'CEPII · 2024']]);
  const prod = f.blocks.find((b) => b.heading === 'Top producers');
  assert.equal(prod.rows.length, 5, 'the five largest rows');
  assert.deepEqual(prod.rows.map((r) => r.value), ['100 Mt', '99 Mt', '98 Mt', '97 Mt', '96 Mt']);
  assert.ok(!f.blocks.some((b) => /exporters/.test(b.heading)), 'a table of a source the registry does not know is not printed');
  const why = Object.fromEntries(f.left.map((l) => [l.what, l.why]));
  assert.equal(why['commodity:xite:summary.exports'], 'no year');
  assert.equal(why['commodity:xite:summary.reserves'], 'no permission');
  assert.equal(why['commodity:xite:summary.consumption'], 'held back');
  assert.equal(why['commodity:xite:summary.seaborne'], 'link only');
  assert.equal(why['commodity:xite:exports.rows.1'], 'unknown source');
  assert.deepEqual(f.sources, ['baci']);
  assert.equal(dataLine(f.sources, madeReg()), 'Data: CEPII (Etalab Open Licence 2.0)');
  assert.equal(f.hash, '#c=xite&sel=commodity:xite');
  assert.equal(f.kicker, 'Commodity · Metals & minerals');
  // a page keeps its description and its link when it loses every figure; with no data file it has only those
  const bare = commodityFacts(madeMeta, null, madeReg(), {});
  assert.deepEqual(bare.blocks, []);
  assert.equal(bare.description, madeMeta.blurb);
  // no description, or a name too long for one: no page
  assert.equal(commodityFacts({ ...madeMeta, blurb: '' }, file, madeReg(), {}), null);
  assert.equal(commodityFacts({ ...madeMeta, name: 'N'.repeat(81) }, file, madeReg(), {}), null);
  // an estimate is printed to two significant digits and says so; a figure of the atlas that its note says it took from a source the rule leaves out is left out
  const est = commodityFacts(madeMeta, { id: 'xite', summary: { production: { v: 11.056, u: 'Mt', y: 2024, s: 'atlas', n: 'Atlas estimate: from customs data' }, exports: { v: 7, u: 'Mt', y: 2024, s: 'atlas', n: 'Atlas conversion: USDA world total, converted' } } }, madeReg(), {});
  assert.deepEqual(est.blocks[0].rows.map((r) => [r.value, r.source]), [['11 Mt', 'Atlas estimate · 2024']]);
  assert.equal(est.left.find((l) => l.what.endsWith('summary.exports')).why, 'derived from a source the rule leaves out');
  // the note of a figure that names a source the rule leaves out is not printed; the figure is
  const noted = commodityFacts(madeMeta, { id: 'xite', summary: { production: { v: 1, u: 'Mt', y: 2024, s: 'baci', n: 'Customs data; ICCO gives 2 Mt' } } }, madeReg(), {});
  assert.equal(noted.blocks[0].rows[0].note, `Customs data. ${CLAUSE_TAKEN}`);
  assert.ok(noted.left.some((l) => l.what.endsWith(':note') && l.n === 0));
});

test('the warning of a table that is about one country stands on the row of that country, or under the rows when none of them is its; a warning on the whole table is not printed', () => {
  const countries = [{ c: 'GIN', name: 'Guinea' }, { c: 'GNB', name: 'Guinea-Bissau' }, { c: 'NER', name: 'Niger' }, { c: 'NGA', name: 'Nigeria' }, { c: 'USA', name: 'United States' }];
  const rows = [{ c: 'NGA', v: 9 }, { c: 'GNB', v: 5 }, { c: 'USA', v: 4, est: true }];
  const facts = (t) => commodityFacts(madeMeta, { id: 'xite', imports: { y: 2024, s: 'baci', u: 'Mt', rows, ...t } }, madeReg(), { countries });
  const lines = (t) => facts(t).blocks.find((b) => b.heading === 'Top importers')?.rows.map((r) => [r.label, r.value, r.note]);
  const plain = [['Nigeria', '9 Mt', undefined], ['Guinea-Bissau', '5 Mt', undefined], ['United States', '4 Mt', 'Atlas estimate']];
  assert.deepEqual(lines({}), plain, 'no warning');
  // on its row, without the clause that names a source the rule leaves out; after the method of a row that the atlas estimated
  const text = (who) => `${who} xite imports of 2024 are probably counted twice (CEPII BACI). In UN Comtrade they are 2 Mt. The atlas keeps the figure (see the notes of the page).`;
  const said = (who) => `${who} xite imports of 2024 are probably counted twice (CEPII BACI). The atlas keeps the figure. ${CLAUSE_TAKEN}`;
  assert.deepEqual(lines({ caveat: text("Nigeria's") }), [['Nigeria', '9 Mt', said("Nigeria's")], plain[1], plain[2]]);
  assert.deepEqual(lines({ caveat: text("Guinea-Bissau's") }), [plain[0], ['Guinea-Bissau', '5 Mt', said("Guinea-Bissau's")], plain[2]], 'the longest name');
  assert.deepEqual(lines({ caveat: text("The United States'") }), [plain[0], plain[1], ['United States', '4 Mt', `Atlas estimate · ${said("The United States'")}`]]);
  // under the rows when none is the country's: a line without a value of its own, and what was taken out is recorded
  const under = facts({ caveat: text("Niger's") });
  const last = under.blocks.find((b) => b.heading === 'Top importers').rows.at(-1);
  assert.deepEqual([last.label, last.value, last.source, last.kind, last.fact], ['', said("Niger's"), 'CEPII · 2024', 'text', 'commodity:xite:imports.caveat']);
  assert.ok(under.left.some((l) => l.what === 'commodity:xite:imports.caveat' && l.n === 0));
  assert.deepEqual(under.sources, ['baci']);
  // a warning on the whole table, one with a short form, and one on a table of which no row is printed: nothing
  assert.deepEqual(lines({ caveat: 'Customs data count goods as declared.' }), plain);
  assert.deepEqual(lines({ caveat: text("Nigeria's"), caveatShort: 'Some origins are recorded badly.' }), plain);
  assert.equal(lines({ caveat: text("Niger's"), s: 'wna' }), undefined);
});

test('the static pages of a commodity and of the country say that a cargo is probably counted twice, for every such entry of the registry that they print', () => {
  const entries = Object.values(J('freight/caveats.json')).filter((e) => e.kind === 'counted-twice');
  for (const e of entries) {
    const first = clausesOf(e.text)[0].text;
    assert.equal(namesHeldSource(first), false, `${e.group}: the first sentence is whole without the sources that a page leaves out`);
    assert.equal(namesHeldSource(clausesOf(e.partners)[0].text), false, e.group);
    assert.equal(namesHeldSource(clausesOf(e.short)[0].text), false, e.group);
  }
  // the page of the country: the text of its one note, then a few words on each such line among the first five of a list
  for (const iso of new Set(entries.map((e) => e.o ?? e.d))) {
    const p = profiles[iso];
    const f = countryPages.find((x) => x.c.c === iso).f;
    assert.equal(f.blocks[0].heading, 'Figures probably counted twice');
    assert.deepEqual(f.blocks[0].rows.map((r) => [r.label, r.value, r.source, r.fact, r.kind, r.inApp, r.refs]), [
      ['', `${p.twice.text} ${TWICE_IN_APP}`, factSource({ s: 'baci', y: p.twice.y }, registry), `country:${iso}:twice`, 'text', 'the application', [{ s: 'baci', y: p.twice.y }]],
    ]);
    assert.equal(namesHeldSource(p.twice.text), false);
    assert.ok(f.left.some((l) => l.what === `country:${iso}:twice.rows` && l.s === 'comtrade-mirror' && l.n === 4 * p.twice.rows.length), 'what is left out is counted');
    let said = 0;
    for (const list of ['exports', 'imports'])
      for (const [i, x] of p[list].slice(0, 5).entries()) {
        const row = f.blocks.flatMap((b) => b.rows).find((r) => r.fact === `country:${iso}:${list}.${i}`);
        if (row.fig && x.once) said++;
        if (row.fig) assert.equal((/ · probably counted twice( in part)?(?= · |$|\.)/.exec(row.note) ?? [])[0], x.once ? ` · probably counted twice${x.once.part ? ' in part' : ''}` : undefined, `${row.fact}: ${row.note}`);
      }
    assert.ok(said >= 4, `${said} lines`);
  }
  if (!entries.some((e) => e.group === 'sulphur')) return;
  const e = entries.find((x) => x.group === 'sulphur');
  const page = commodityPages.find((p) => p.c.id === 'sulphur').f;
  const rows = page.blocks.flatMap((b) => b.rows);
  const importer = rows.find((r) => /^commodity:sulphur:imports\.rows\.\d+$/.test(r.fact) && r.note);
  assert.equal(importer.fact, `commodity:sulphur:imports.rows.${commodityFile('sulphur').imports.rows.findIndex((r) => r.c === e.d)}`);
  assert.ok(importer.note.startsWith(clausesOf(e.text)[0].text) && importer.note.endsWith(CLAUSE_TAKEN), importer.note);
  const sellers = rows.find((r) => r.fact === 'commodity:sulphur:exports.caveat');
  assert.ok(sellers.value.startsWith(clausesOf(e.partners)[0].text), sellers.value);
  // no line of the two pages names the publications that give no permission
  for (const r of rows) assert.equal(namesHeldSource(`${r.value} ${r.note ?? ''}`.replaceAll(CLAUSE_TAKEN, '')), false, r.fact);
  // the exports and the seaborne trade both hold the cargo: the page says it under the first of the two
  const holds = rows.filter((r) => /the total holds .+?, probably counted twice/i.test(`${r.value} ${r.note ?? ''}`));
  assert.deepEqual(holds.map((r) => r.fact), ['commodity:sulphur:summary.exports']);
  assert.ok(commodityFile('sulphur').summary.seaborne.n.includes(clausesOf(e.short)[0].text.slice(1)), 'the premise: the note of the second holds it too');
  // the sentence on a pair, which the application prints under the line of the partner, is on the partner's page, without what is counted once at UN Comtrade; none stands twice
  let pairs = 0;
  for (const { c, f } of countryPages)
    for (const list of ['exports', 'imports'])
      for (const [i, x] of (profiles[c.c][list] ?? []).slice(0, 5).entries()) {
        const row = f.blocks.flatMap((b) => b.rows).find((r) => r.fact === `country:${c.c}:${list}.${i}`);
        if (!x.pair || !row?.fig) continue;
        pairs++;
        const said = clausesOf(x.pair)[0].text;
        assert.equal(row.note.split(said).length, 2, `${row.fact}: ${row.note}`);
        assert.doesNotMatch(row.note, /[Cc]ounted once, (?:they are|it is)/, row.fact);
        assert.ok(row.note.includes(CLAUSE_TAKEN), `${row.fact}: the reader is told that a sentence is left out`);
        assert.ok(f.left.some((l) => l.what === `${row.fact}:pair`), `${row.fact}: what is left out is recorded`);
        // before the longer texts of the line, as in the application
        const other = clausesOf(x.n ?? x.warn ?? '')[0]?.text;
        if (other && !x.est && !namesHeldSource(other)) assert.ok(row.note.indexOf(said) < row.note.indexOf(other), `${row.fact}: ${row.note}`);
      }
  assert.ok(pairs >= 3, `${pairs} lines of partners read, of the five that a page prints of a list`);
});

test('a key figure that holds a cargo counted twice says so once on a page: another figure that holds the same cargo leaves the sentence out, and keeps the one on another cargo', () => {
  const said = (what, the = 'the') => `${the} total holds Niger's ${what}, probably counted twice: 2 Mt (CEPII BACI); counted once, 1 Mt (UN Comtrade)`;
  const figure = (v, n) => ({ v, u: 'Mt', y: 2024, s: 'baci', n });
  const rows = (exports, seaborne) => commodityFacts(madeMeta, { id: 'xite', summary: { exports: figure(5, exports), seaborne: figure(4, seaborne) } }, madeReg(), {}).blocks[0].rows.map((r) => r.note);
  const first = `the total holds Niger's xite exports, probably counted twice: 2 Mt (CEPII BACI). ${CLAUSE_TAKEN}`;
  assert.deepEqual(rows(`All modes; ${said('xite exports')}`, `By sea; ${said('xite exports')}`), [`All modes; ${first}`, 'By sea']);
  // a note that says nothing else begins with a capital (add_sentence in build_commodities.py)
  const alone = said('xite exports', 'The');
  assert.deepEqual(rows(alone, alone), [`T${first.slice(1)}`, undefined], 'a note that says nothing else');
  assert.deepEqual(rows(alone, `By sea; ${said('xite exports')}`), [`T${first.slice(1)}`, 'By sea'], 'a capital and a small letter are the same sentence');
  assert.deepEqual(rows(alone, `By sea; ${said('ore exports')}`), [`T${first.slice(1)}`, `By sea; ${first.replace('xite', 'ore')}`], 'another cargo');
  assert.deepEqual(rows(undefined, `By sea; ${said('xite exports')}`), [undefined, `By sea; ${first}`], 'the first figure that holds it');
});

test('a passage page on made data: an alert is quoted only from a host the atlas quotes, flows only from a source that passes, limits only when every page passes', () => {
  const reg = { ...madeReg(), 'sca-rules': { id: 'sca-rules', publisher: 'EIA', licence: 'No licence stated (terms to be confirmed)' } };
  const cp = {
    id: 'tst', name: 'Test Strait', kind: 'strait', at: [0, 0], s: 'baci', summary: 'A made strait that the tests describe in plain words.',
    shares: [{ k: 'xite', f: { v: 5, u: 'mb/d', y: '2Q26', s: 'baci' } }, { k: 'xite', f: { v: 6, u: 'mb/d', y: '2Q26', s: 'wna' } }, { k: 'petroleum-liquids', f: { v: 7, u: '%', y: 2024, s: 'baci' } }],
    limits: 'Wikipedia: the strait is narrow.', limitsSrc: [{ s: 'wikipedia', url: 'https://x', label: 'Wikipedia, Test Strait', read: '2026-11' }],
    events: ['e1'],
  };
  const alert = (src, over = {}) => ({ id: 'a1', title: 'Closed', since: '2026-02-28', text: 'The strait is closed.', chokepoints: ['tst'], src, ...over });
  const catalog = { commodities: [{ id: 'xite', name: 'Xite' }], events: [{ id: 'e1', title: 'An event' }, { id: 'e2', title: 'Another', chokepoints: ['tst'] }, { id: 'e3', title: 'Not linked' }] };
  const f = passageFacts(cp, [alert('https://en.wikipedia.org/wiki/X'), alert('https://www.whitehouse.gov/x', { id: 'a2' })], reg, catalog);
  const rows = Object.fromEntries(f.blocks.map((b) => [b.heading, b.rows]));
  assert.equal(rows['Active disruption'].length, 1, 'the whitehouse.gov text is not quoted');
  assert.equal(rows['Active disruption'][0].source, 'Wikimedia Foundation · CC BY-SA 4.0');
  assert.equal(rows['Active disruption'][0].note, 'Since February 2026');
  assert.deepEqual(rows['Published flows'].map((r) => [r.label, r.value, r.source]), [['Xite', '5 mb/d', 'CEPII · 2Q26'], ['All oil (crude + products)', '7%', 'CEPII · 2024']]);
  assert.match(rows['Physical limits'][0].source, /^Wikipedia, Test Strait · read November 2026 \(CC BY-SA 4\.0\)$/);
  assert.deepEqual(f.links.map((l) => `${l.kind}:${l.id}`), ['event:e1', 'event:e2', 'commodity:xite']);
  assert.equal(f.hash, '#sel=chokepoint:tst');
  assert.equal(f.kicker, 'Chokepoint · strait');
  // one page that fails takes the whole block of limits off the page
  const f2 = passageFacts({ ...cp, limitsSrc: [...cp.limitsSrc, { s: 'sca-rules', url: 'https://y', label: 'EIA', published: '2014-09-17' }] }, [], reg, catalog);
  assert.ok(!f2.blocks.some((b) => b.heading === 'Physical limits'));
  assert.deepEqual(f2.left.find((l) => l.what.endsWith(':limits')).why, 'no permission');
  // limits with no page at all are not printed either
  assert.equal(passageFacts({ ...cp, limitsSrc: [] }, [], reg, catalog).left.find((l) => l.what.endsWith(':limits')).why, 'no page');
  // a sentence that names a source the rule leaves out
  assert.ok(!passageFacts({ ...cp, limits: 'The Baltic Exchange gives 3 m.' }, [], reg, catalog).blocks.some((b) => b.heading === 'Physical limits'));
  // no summary, no page
  assert.equal(passageFacts({ ...cp, summary: '' }, [], reg, catalog), null);
});

test('a vessel class page on made data: the band, the typical size and the canal limits are printed only when their source and pages pass; with no description of its own there is no page', () => {
  const reg = { ...madeReg(), baltic: { id: 'baltic', publisher: 'The Baltic Exchange', licence: "The site's terms restrict copying and sharing." } };
  const v = {
    id: 'tstmax', name: 'Testmax', segment: 'dry', s: 'wikipedia',
    size: { min: 10000, max: 20000, typical: 15000, typicalS: 'baltic', typicalY: 2026, u: 'dwt', s: 'wikipedia', read: '2026-11', n: 'Wikipedia (read in November 2026) puts the class at 10,000 to 20,000 dwt. A second sentence follows.' },
    std: { s: 'baltic', n: 'standard', y: 2026 }, cargoes: [], constraints: ['A made limit.'], constraintsSrc: [{ s: 'wikipedia', url: 'https://x', label: 'Wikipedia, Testmax', read: '2026-11' }],
    canals: { suez: 'Transits laden', panama: 'Does not transit' }, canalsSrc: { suez: [{ s: 'atlas', url: 'https://z', label: 'Atlas rules', y: 2026 }] },
    routes: ['r1', 'r2'], notes: 'The first note sentence. The second one.', speed: { v: 12, u: 'kn', y: 2026, s: 'atlas', n: 'An assumption.' },
  };
  const catalog = { routes: [{ id: 'r1', name: 'Route one' }] };
  const f = vesselFacts(v, reg, catalog);
  assert.equal(f.description, 'Wikipedia (read in November 2026) puts the class at 10,000 to 20,000 dwt.');
  const rows = Object.fromEntries(f.blocks.map((b) => [b.heading, b.rows]));
  assert.deepEqual(rows.Size.map((r) => [r.label, r.value, r.source]), [['Size range', '10,000–20,000 dwt', 'Wikipedia · read 2026 (CC BY-SA 4.0)'], ['Assumed laden service speed', '12 kn', 'Atlas assumption · 2026']]);
  assert.deepEqual(rows.Canals.map((r) => r.label), ['Suez'], 'the canal with no page is not printed');
  assert.deepEqual(rows.Notes.map((r) => r.value), ['The first note sentence.']);
  assert.deepEqual(f.links.map((l) => l.id), ['r1']);
  const left = Object.fromEntries(f.left.map((l) => [l.what, l.why]));
  assert.equal(left['vessel:tstmax:size.typical'], 'no permission', 'the Baltic Exchange typical size');
  assert.equal(left['vessel:tstmax:std'], 'no permission', 'the Baltic Exchange standard vessel');
  assert.equal(left['vessel:tstmax:canals.panama'], 'no page');
  assert.equal(f.hash, '#f=freight&sel=vessel:tstmax');
  assert.equal(f.kicker, 'Vessel class · Dry bulk');
  assert.equal(f.meta, 'Testmax: Vessel class, Dry bulk; size band, constraints and routes.');
  // a size band whose source fails and notes whose source fails: no description of its own, no page
  assert.equal(vesselFacts({ ...v, size: { ...v.size, s: 'wna' }, s: 'wna' }, reg, catalog), null);
  // a band whose text names the Baltic Exchange is not a description
  assert.equal(vesselFacts({ ...v, size: { ...v.size, n: 'The Baltic Exchange puts the class at 10,000 dwt.' }, notes: undefined }, reg, catalog), null);
  // with no year at all (no `y`, no `read`) the band is left out of the page
  const noYear = vesselFacts({ ...v, size: { ...v.size, read: undefined } }, reg, catalog);
  assert.equal(noYear.left.find((l) => l.what === 'vessel:tstmax:size').why, 'no year');
});

test('the names the pattern keeps off a page cover every registry entry that fails the rule or is held back, by its publisher or its name', () => {
  // an entry owned by a publisher whose name stands for printable sources too (the EIA, the Census Bureau: its yearly export file is printable), or a list of publishers, cannot be named by a pattern
  const unnamed = registryList
    .filter((s) => !printable(s) && s.publisher.length < 80 && !/^EIA|U\.S\. Energy Information/.test(s.publisher) && !/^(Each company|Foreign, Commonwealth|U\.S\. Department of the Treasury|U\.S\. Securities|Autoridad|GMK|Eurostat|U\.S\. Census Bureau|US National|UN Trade|USDA Agricultural)/.test(s.publisher))
    .filter((s) => !namesHeldSource(s.publisher) && !namesHeldSource(s.name) && !namesHeldSource(s.id.replace(/-/g, ' ')))
    .map((s) => s.id);
  dataCheck(unnamed.length === 0, `static pages: registry entries that the pattern of namesHeldSource does not name: ${unnamed.join(', ')}`);
  assert.equal(namesHeldSource('Atlas conversion: USDA PSD 2026, wheat'), true);
  assert.equal(namesHeldSource('Atlas conversion: USGS MCS 2026, potash'), false, 'the USGS is no longer held back');
  assert.equal(namesHeldSource('ICCO: 4,362 kt for the 2023/24 crop year'), true);
  assert.equal(namesHeldSource('CEPII BACI HS92, EIA International Energy Data, FAOSTAT'), false);
});

test('the IMF\'s commodity price series is held back by the licence rule, and its name stays off a page; the ECB\'s rates state a permission and are printable', () => {
  // imf-pcps: its registry text quotes the IMF's permission for statistical data and ends "No download of them is offered (terms to be confirmed)": a text that says its terms are
  // to be confirmed is no permission (licence.ts), so the entry fails the rule, with no entry in HELD_BACK
  const pcps = registry['imf-pcps'];
  assert.ok(pcps, 'the entry is in the registry');
  assert.match(pcps.licence, /terms to be confirmed/);
  assert.equal(licenceAllows(pcps.licence), false);
  assert.equal(printable(pcps), false);
  assert.equal(sourceReason('imf-pcps', registry), 'no permission');
  assert.ok(!HELD_BACK.includes('imf-pcps'), 'it is held back by the rule, not by a list');
  // ecb-fx: "may make free use of the information obtained directly from it", the ECB cited and a modification stated
  const ecb = registry['ecb-fx'];
  assert.match(ecb.licence, /may make free use of the information obtained directly from it/);
  assert.equal(printable(ecb), true);
  assert.equal(sourceReason('ecb-fx', registry), null);
  // what the pattern keeps off a page: the entry's name, the publisher's and the sentence that names a price of the IMF
  for (const t of [pcps.name, pcps.publisher, 'The page has two prices: the IMF\'s monthly LME spot price (since 2010), and the USGS annual average price', 'IMF PCPS uranium']) assert.equal(namesHeldSource(t), true, t);
  assert.equal(namesHeldSource('Euro foreign exchange reference rates (ECB)'), false, 'the ECB is not held back');
  assert.equal(namesHeldSource('Imfeld is a town'), false, 'a word that holds the letters is not the name');
});

test('a bracketed second value is printed with the note of its conversion; when that note names a source the rule leaves out the value is not printed and the omission is recorded', () => {
  const alt = (n) => ({ v: 502, u: 'bcm', s: 'atlas', y: 2024, n });
  const file = (n, over = {}) => ({ id: 'xite', summary: { seaborne: { v: 369.15, u: 'Mt', y: 2024, s: 'baci', n: 'seaborne subset of BACI flows', alt: alt(n), ...over } } });
  const tile = (f) => f.blocks[0].rows[0];
  // a note that can be printed: the value in brackets and the app's note (the figure's own, then the conversion's)
  const ok = commodityFacts(madeMeta, file('Atlas conversion: 1 Mt of LNG = 1.36 bcm of gas (the factor of the atlas)'), madeReg(), {});
  assert.equal(tile(ok).value, '369.2 Mt (502 bcm)');
  assert.equal(tile(ok).note, 'seaborne subset of BACI flows · Atlas conversion: 1 Mt of LNG = 1.36 bcm of gas (the factor of the atlas)');
  assert.equal(ok.left.length, 0);
  // a note that names Natural Resources Canada: the figure alone, with its own note, and the omission of the bracket
  const held = commodityFacts(madeMeta, file('Atlas conversion: 1 Mt of LNG = 1.36 bcm of gas (Natural Resources Canada, 2025)'), madeReg(), {});
  assert.equal(tile(held).value, '369.2 Mt');
  assert.equal(tile(held).note, 'seaborne subset of BACI flows');
  assert.ok(!JSON.stringify(held.blocks.flatMap((b) => b.rows.map(({ label, value, source, note }) => [label, value, source, note]))).match(/bcm|Natural Resources/));
  const gone = held.left.find((l) => l.what === 'commodity:xite:summary.seaborne.alt');
  assert.equal(gone?.why, 'derived from a source the rule leaves out');
  assert.equal(gone.n, 0, 'the bracket is part of a figure that is printed, not a figure of its own');
  // the figure's own note names a held source and the conversion's does not: the conversion keeps its note beside the bracket
  const own = commodityFacts(madeMeta, file('Atlas conversion: 1 Mt of LNG = 1.36 bcm of gas', { n: 'ICCO gives 2 Mt' }), madeReg(), {});
  assert.equal(tile(own).value, '369.2 Mt (502 bcm)');
  assert.equal(tile(own).note, `Atlas conversion: 1 Mt of LNG = 1.36 bcm of gas. ${CLAUSE_TAKEN}`);
  assert.ok(own.left.some((l) => l.what.endsWith('summary.seaborne:note')));
  // the same on the real pages: no bracket on any page whose conversion note could not be printed, and every bracket stands beside its note
  for (const { c, f } of commodityPages) {
    const d = commodityFile(c.id);
    for (const r of f.blocks.flatMap((b) => b.rows).filter((x) => x.kind === 'tile')) {
      const g = d.summary[r.fact.split('.').pop()];
      if (!g?.alt) continue;
      const bracket = r.value.includes('(');
      assert.equal(bracket, String(g.alt.y) === String(g.y) && !namesHeldSource(g.alt.n), `${c.id} ${r.fact}`);
      if (bracket) assert.ok(r.note?.includes(g.alt.n), `${c.id} ${r.fact}: a bracketed value without the note that explains it`);
    }
  }
});

test('a row the atlas estimated carries its method: the row\'s own note, else the table\'s, with the table\'s source line and through the guard on held-back sources', () => {
  const method = 'Atlas estimate: fine-metal equivalent of the declared value divided by a price; values rounded.';
  const file = (table, rows) => ({ id: 'xite', exports: { y: 2024, s: 'atlas', u: 't', n: table, rows } });
  const rowsOfTable = (f) => f.blocks.find((b) => b.heading === 'Top exporters').rows;
  // a table of the atlas's own, its note gives the method: every row carries it
  const f1 = commodityFacts(madeMeta, file(method, rowsOf(3)), madeReg(), {});
  assert.deepEqual(rowsOfTable(f1).map((r) => [r.note, r.source]), Array(3).fill([method, 'Commodity Flows Atlas · 2024']));
  // the caveat of the table is a line of its own in the app: it is not part of the method
  const f2 = commodityFacts(madeMeta, { id: 'xite', exports: { y: 2024, s: 'atlas', u: 't', n: `${method} · A made caveat.`, caveat: 'A made caveat.', rows: rowsOf(1) } }, madeReg(), {});
  assert.equal(rowsOfTable(f2)[0].note, method);
  // a row of a table of another source that the atlas estimated: its own note, and the line of the table, as in the app; both sources are credited
  const own = 'Atlas estimate: 99% of this tonnage is estimated from the declared value.';
  const f3 = commodityFacts(madeMeta, { id: 'xite', exports: { y: 2024, s: 'baci', u: 'Mt', n: 'CEPII BACI HS92, 2024', rows: [{ c: 'AAA', v: 12.3, s: 'atlas', est: true, n: own }, { c: 'BBB', v: 5 }] } }, madeReg(), {});
  const rows3 = rowsOfTable(f3);
  assert.deepEqual([rows3[0].value, rows3[0].source, rows3[0].note], ['12 Mt', 'CEPII · 2024', own]);
  assert.deepEqual([rows3[1].value, rows3[1].source, rows3[1].note], ['5 Mt', 'CEPII · 2024', undefined]);
  assert.deepEqual(f3.sources, ['atlas', 'baci']);
  // a row with an estimate and no method anywhere keeps the mark
  const f4 = commodityFacts(madeMeta, { id: 'xite', exports: { y: 2024, s: 'baci', u: 'Mt', rows: [{ c: 'AAA', v: 12.3, s: 'atlas', est: true }] } }, madeReg(), {});
  assert.equal(rowsOfTable(f4)[0].note, 'Atlas estimate');
  // a conversion says how, too
  const f5 = commodityFacts(madeMeta, file('Atlas conversion: tonnes of potassium chloride from tonnes of K2O, by a factor of the atlas', rowsOf(1)), madeReg(), {});
  assert.match(rowsOfTable(f5)[0].note, /^Atlas conversion: tonnes of potassium chloride/);
  // a method that names a source the rule leaves out is not printed with the row; the mark and the omission are
  const f6 = commodityFacts(madeMeta, { id: 'xite', exports: { y: 2024, s: 'baci', u: 'Mt', n: 'CEPII BACI', rows: [{ c: 'AAA', v: 12.3, s: 'atlas', est: true, n: 'Atlas estimate: from the Baltic Exchange rates.' }] } }, madeReg(), {});
  assert.equal(rowsOfTable(f6)[0].note, CLAUSE_TAKEN, 'the method names a source the rule leaves out: its only clause goes, the page says so');
  // the table's source fails the rule: the row is not printed
  const reg = { ...madeReg(), wna: { id: 'wna', publisher: 'WNA', licence: 'No licence stated (terms to be confirmed)' } };
  const f7 = commodityFacts(madeMeta, { id: 'xite', exports: { y: 2024, s: 'wna', u: 'Mt', rows: [{ c: 'AAA', v: 12.3, s: 'atlas', est: true, n: own }] } }, reg, {});
  assert.ok(!f7.blocks.some((b) => b.heading === 'Top exporters'));
  // on the real pages: every row printed as an estimate or a conversion carries a method, and the count of rows with a method is the count of rows printed
  let estimated = 0;
  for (const { c, f } of commodityPages) {
    const d = commodityFile(c.id);
    const t = pageTables(d, c.id);
    for (const r of f.blocks.flatMap((b) => b.rows).filter((x) => x.kind === 'row')) {
      const m = /^commodity:[^:]+:(.+)\.rows\.(\d+)$/.exec(r.fact);
      const table = [...t.kinds.exports, ...t.kinds.imports, ...t.kinds.production].find((x) => x.key === m[1]);
      const row = table.data.rows[Number(m[2])];
      if (!(row.est || row.conv || atlasKind(table.data))) continue;
      estimated++;
      assert.match(r.note, /^Atlas (estimate|conversion)/, `${c.id} ${r.fact}`);
      if (atlasKind(table.data) || row.est || row.conv) assert.ok(r.note.length > 'Atlas estimate'.length, `${c.id} ${r.fact}: no method`);
    }
  }
  assert.ok(estimated > 0, 'the data hold rows of the atlas that a page prints');
  // a pointer to the app's Notes section is not printed on a page that has none
  const pointer = 'Atlas estimate: 99% of this tonnage is estimated from the declared value (customs declared 4.81 Mt; declared value divided by a reference unit value, see the notes of the page)';
  const f8 = commodityFacts(madeMeta, { id: 'xite', exports: { y: 2024, s: 'baci', u: 'Mt', n: 'CEPII BACI', rows: [{ c: 'AAA', v: 12.3, s: 'atlas', est: true, n: pointer }] } }, madeReg(), {});
  assert.equal(rowsOfTable(f8)[0].note, pointer.replace(', see the notes of the page', ''));
  for (const { f } of commodityPages) for (const r of f.blocks.flatMap((b) => b.rows)) assert.ok(!/notes of the page/.test(r.note ?? ''), `${r.fact}: ${r.note}`);
  console.log(`rows of the atlas's own on the pages: ${estimated}, each with its method`);
});

test('a passage page: the summary goes through the guard on held-back sources; a page of links alone is not written and says why; the words of the description follow what the page holds', () => {
  const cp = { id: 'tst', name: 'Test Strait', kind: 'strait', at: [0, 0], s: 'portwatch', summary: 'One of the 28 passages counted by IMF PortWatch.', shares: [], events: ['e1'] };
  const catalog = { commodities: [{ id: 'xite', name: 'Xite' }], events: [{ id: 'e1', title: 'An event' }], chokepoints: [] };
  const reg = madeReg();
  // a summary that names PortWatch and prints its count is not printed; with nothing else of its own the page is not written
  assert.equal(passageFacts(cp, [], reg, catalog), null);
  assert.deepEqual(passageWhy(cp, [], reg, catalog)?.code, 'rule');
  // a summary that names no source is printed, and a page of a sentence and links says what it holds, with no "sources and years"
  const plain = passageFacts({ ...cp, summary: 'A made strait that the tests describe in plain words.', summarySrc: [{ s: 'baci', url: 'https://x', label: 'CEPII, Test Strait', published: '2026-01-02' }] }, [], reg, catalog);
  assert.equal(plain.description, 'A made strait that the tests describe in plain words.');
  assert.ok(!/sources and years/.test(plain.meta), plain.meta);
  assert.equal(passageWhy({ ...cp, summary: 'A made strait that the tests describe in plain words.', summarySrc: [{ s: 'baci', url: 'https://x', label: 'CEPII, Test Strait', published: '2026-01-02' }] }, [], reg, catalog), null);
  // the summary of a passage that has figures is not printed when it names PortWatch; the figures are, and the page's description says what it holds
  const withFlows = passageFacts({ ...cp, shares: [{ k: 'xite', f: { v: 5, u: 'mb/d', y: '2Q26', s: 'baci' } }] }, [], reg, catalog);
  assert.equal(withFlows.description, '');
  assert.ok(withFlows.left.some((l) => l.what === 'chokepoint:tst:summary' && l.why === 'names a source the rule leaves out'));
  assert.equal(withFlows.meta, 'Test Strait: Strait chokepoint; published flows with sources and years.');
  assert.ok(!withFlows.sources.includes('portwatch'));
  // a banner of an alert is a figure of its own too
  const banner = { id: 'a1', title: 'Closed', since: '2026-02-28', text: 'The strait is closed.', chokepoints: ['tst'], src: 'https://en.wikipedia.org/wiki/X' };
  const withBanner = passageFacts(cp, [banner], reg, catalog);
  assert.equal(withBanner.description, '');
  assert.equal(withBanner.meta, 'Test Strait: Strait chokepoint; active disruption with sources and years.');
  // and with the banner quoted from a host the atlas does not quote, the page is of links alone and is not written
  assert.equal(passageFacts(cp, [{ ...banner, src: 'https://www.whitehouse.gov/x' }], reg, catalog), null);
  // the real data: no page names a held-back source in its words or prints a count of its passages, and every passage left out is listed with the rule's reason
  for (const { c, f } of passagePages) {
    if (!f) {
      const why = passageWhy(c, alerts, registry, cat);
      assert.ok(!c.summary || why?.code === 'rule' || why?.code === 'bounds', c.id);
      continue;
    }
    assert.ok(!namesHeldSource(f.description) && !namesHeldSource(f.meta) && !/\b28\b/.test(f.description), `${c.id}: ${f.description}`);
  }
  // no description says "sources and years" for a page with no figure row
  for (const { kind, id, f } of allPages) {
    const figures = f.blocks.some((b) => b.rows.some((r) => r.refs.some((x) => x.y != null && x.y !== '')));
    if (!figures) assert.ok(!/sources and years/.test(f.meta), `${kind} ${id} has no figure and says "sources and years": ${f.meta}`);
  }
});

test('the summary of a passage is printed with the pages it rests on, credited to them and not to the passage\'s own source, and only when every page passes the rule', () => {
  const reg = { ...madeReg(), 'wikipedia-vessel-classes': { id: 'wikipedia-vessel-classes', publisher: 'Wikipedia contributors', licence: 'CC BY-SA 4.0 (Wikipedia)' }, 'eia-made': { id: 'eia-made', publisher: 'Made Energy Agency', licence: 'Public domain, as the agency states: "free to reuse"' }, 'no-terms': { id: 'no-terms', publisher: 'No Terms', licence: 'No licence stated (terms to be confirmed)' } };
  const wiki = { s: 'wikipedia-vessel-classes', url: 'https://en.wikipedia.org/wiki/Cape_Horn', label: 'Wikipedia, Cape Horn', read: '2026-11' };
  const eia = { s: 'eia-made', url: 'https://www.eia.gov/x', label: 'Made Agency, Chokepoints', updated: '2026-03-03' };
  // the passage's own source is held back (as the cape's is), its summary rests on two pages
  const cp = { id: 'tst', name: 'Test Strait', kind: 'strait', at: [0, 0], s: 'portwatch', summary: 'A made cape at the southern end of a made continent, described in plain words.', summarySrc: [wiki, eia], events: [] };
  const f = passageFacts(cp, [], reg, {});
  assert.equal(f.description, cp.summary);
  assert.equal(f.descriptionSource, 'Sources: Wikipedia, Cape Horn · read November 2026 (CC BY-SA 4.0) · Made Agency, Chokepoints · updated 3 March 2026');
  assert.deepEqual(f.sources, ['wikipedia-vessel-classes', 'eia-made'], 'the pages are the sources, the held-back source of the passage is not');
  assert.equal(dataLine(f.sources, reg), 'Data: Wikipedia contributors (CC BY-SA 4.0); Made Energy Agency (Public domain)');
  const credit = f.blocks.find((b) => b.heading === 'Source').rows[0];
  assert.equal(credit.value, 'Text adapted from Wikipedia (CC BY-SA 4.0)');
  assert.deepEqual(credit.refs, [{ s: 'wikipedia-vessel-classes' }]);
  assert.equal(passageWhy(cp, [], reg, {}), null);
  // one page: "Source:"; no Wikipedia page: no credit row; the passage's own source, when it passes, is not named for words it did not give
  const one = passageFacts({ ...cp, s: 'baci', summarySrc: [eia] }, [], reg, {});
  assert.equal(one.descriptionSource, 'Source: Made Agency, Chokepoints · updated 3 March 2026');
  assert.ok(!one.blocks.some((b) => b.heading === 'Source'));
  assert.deepEqual(one.sources, ['eia-made'], 'the summary is not credited to the passage\'s own source');
  // an address on Wikipedia under another registry id is Wikipedia too
  const other = passageFacts({ ...cp, summarySrc: [{ ...eia, url: 'https://en.wikipedia.org/wiki/X' }] }, [], reg, {});
  assert.equal(other.blocks.find((b) => b.heading === 'Source').rows[0].value, 'Text adapted from Wikipedia');
  // one page that fails the rule takes the whole summary off the page, with the reason
  const bad = passageFacts({ ...cp, summarySrc: [wiki, { ...eia, s: 'no-terms' }], shares: [{ k: 'xite', f: { v: 5, u: 'mb/d', y: '2Q26', s: 'baci' } }] }, [], reg, {});
  assert.equal(bad.description, '');
  assert.equal(bad.descriptionSource, undefined);
  assert.ok(!bad.blocks.some((b) => b.heading === 'Source'));
  assert.deepEqual(bad.left.find((l) => l.what === 'chokepoint:tst:summary'), { what: 'chokepoint:tst:summary', why: 'no permission', s: 'no-terms', n: 0, kind: 'passage' });
  assert.equal(passageFacts({ ...cp, summarySrc: [wiki, { ...eia, s: 'portwatch' }] }, [], reg, {}), null, 'a page of a held-back source: the summary goes and nothing else is left');
  assert.equal(passageWhy({ ...cp, summarySrc: [wiki, { ...eia, s: 'portwatch' }] }, [], reg, {}).code, 'rule');
  // a summary with no page it rests on is not printed either; a summary that names a source the rule leaves out keeps its own reason
  assert.equal(passageFacts({ ...cp, summarySrc: undefined }, [], reg, {}), null);
  assert.equal(passageFacts({ ...cp, summarySrc: [] }, [], reg, {}), null);
  const named = passageFacts({ ...cp, summary: 'One of the 28 passages counted by IMF PortWatch.', shares: [{ k: 'xite', f: { v: 5, u: 'mb/d', y: '2Q26', s: 'baci' } }] }, [], reg, {});
  assert.equal(named.left.find((l) => l.what === 'chokepoint:tst:summary').why, 'names a source the rule leaves out');
  assert.ok(!named.sources.includes('wikipedia-vessel-classes'), 'a summary that is not printed credits none of its pages');
  // the real data: every written passage page that prints a summary names the publisher of every page it rests on, with the licence short name (static-pages.test.mjs reads the closing line of the built page)
  let seen = 0;
  for (const { c, f: page } of passagePages) {
    if (!page?.description) continue;
    seen++;
    for (const x of c.summarySrc) {
      assert.ok(page.sources.includes(x.s), `${c.id}: ${x.s}`);
      assert.ok(dataLine(page.sources, registry).includes(registry[x.s].cite ?? `${registry[x.s].publisher} (${licenceShort(registry[x.s].licence)})`), `${c.id}: ${x.s}`);
    }
    assert.ok(!/portwatch/.test(page.sources.join()), `${c.id}: a held-back source is credited`);
  }
  dataCheck(seen > 0, 'static pages: no passage page prints a summary');
});

test('the description of a page that prints no figure says what it holds: a summary and its links', () => {
  const m = (kind, p) => metaDescription(kind, p);
  assert.equal(m('passage', { name: 'Test Strait', label: 'Strait chokepoint', text: null, blocks: [], figures: false, related: true }), 'Test Strait: Strait chokepoint; summary and related events and commodities.');
  // no link and a short name: the words that are true are too few for a description, and there is none
  assert.equal(m('passage', { name: 'Test Strait', label: 'Strait chokepoint', text: 'Has 3 digits in 2026.', figures: false, related: false }), null);
  assert.equal(m('commodity', { name: 'Xite', label: 'Energy', text: null, figures: false, related: true }), 'Xite: Energy commodity; summary and related passages and vessel classes.');
  assert.equal(m('vessel', { name: 'Testmax', label: 'Dry bulk', text: null, figures: false, related: true }), 'Testmax: Vessel class, Dry bulk; summary and routes.');
  // with a figure the words are the ones they were
  assert.equal(m('passage', { name: 'Test Strait', label: 'Strait chokepoint', text: null, blocks: ['published flows', 'physical limits'], figures: true }), 'Test Strait: Strait chokepoint; published flows and physical limits with sources and years.');
  // the bounds hold for every name of 12 to 80 characters when the page links to related pages
  for (const kind of ['commodity', 'passage', 'vessel'])
    for (const label of kind === 'commodity' ? Object.values(FAMILY_LABEL) : kind === 'passage' ? ['Strait chokepoint', 'Cape chokepoint', 'Passage chokepoint'] : Object.values(SEGMENT_LABEL))
      for (let n = 12; n <= 80; n++) {
        const t = m(kind, { name: 'N'.repeat(n), label, text: null, blocks: [], figures: false, related: true });
        assert.ok(t && t.length >= 50 && t.length <= 200 && /\.$/.test(t), `${kind} ${label} ${n}: ${t}`);
      }
});

test('a vessel class page whose printed words name Wikipedia credits it with its licence; the quotation carries no month the data do not give', () => {
  const reg = { ...madeReg(), 'wikipedia-vessel-classes': { id: 'wikipedia-vessel-classes', publisher: 'Wikipedia contributors', licence: 'CC BY-SA 4.0 (Wikipedia)' } };
  const base = {
    id: 'tstmax', name: 'Testmax', segment: 'tanker', s: 'baci', cargoes: [], constraints: [], canals: { suez: 'Transits laden', panama: 'Transits laden' }, canalsSrc: { suez: [{ s: 'atlas', url: 'https://z', label: 'Atlas rules', y: 2026 }], panama: [{ s: 'atlas', url: 'https://z', label: 'Atlas rules', y: 2026 }] },
    routes: [], speed: { v: 12, u: 'kn', y: 2026, s: 'atlas', n: 'An assumption.' },
    size: { min: 10000, max: 20000, typical: 15000, typicalS: 'atlas', typicalY: 2026, u: 'dwt', s: 'atlas', y: 2026, n: 'An Atlas convention: the class takes the band of another (10,000 to 20,000 dwt, Wikipedia, Aframax). The scale of the article (Wikipedia, Oil tanker) puts it at 10,000 to 19,999 dwt.' },
  };
  const f = vesselFacts(base, reg, {});
  const all = (x) => [x.description, ...x.blocks.flatMap((b) => b.rows.flatMap((r) => [r.value, r.source, r.note ?? ''])), dataLine(x.sources, reg)].join(' ');
  assert.match(f.description, /Wikipedia, Aframax/);
  assert.deepEqual(f.sources, ['atlas', 'wikipedia-vessel-classes']);
  assert.equal(dataLine(f.sources, reg), 'Data: Commodity Flows Atlas (CC BY 4.0); Wikipedia contributors (CC BY-SA 4.0)');
  assert.doesNotMatch(all(f).replace(/\(Wikipedia, [A-Za-z ]+\)/g, ''), /read (?:in )?(?:November )?20\d\d.*Wikipedia|Wikipedia.*read/, 'no month of reading is invented');
  // the sentence that names it is not printed (it names a source the rule leaves out): nothing to credit
  const none = vesselFacts({ ...base, size: { ...base.size, n: 'An Atlas convention: 10,000 to 20,000 dwt. The scale of the article (Wikipedia, Oil tanker) and the Baltic Exchange put it elsewhere.' } }, { ...reg, baltic: { id: 'baltic', publisher: 'The Baltic Exchange', licence: "The site's terms restrict copying and sharing." } }, {});
  assert.deepEqual(none.sources, ['atlas']);
  // a page already credited to a share-alike source of Wikipedia does not take a second
  const credited = vesselFacts({ ...base, s: 'wikipedia', size: { ...base.size, s: 'wikipedia', y: undefined, read: '2026-11' } }, reg, {});
  assert.deepEqual(credited.sources.filter((x) => /^wikipedia/.test(x)), ['wikipedia']);
  // the registry no longer lets the article through: no credit is claimed for it (and no sentence of it is quoted as the page's source)
  assert.deepEqual(vesselFacts(base, { ...reg, 'wikipedia-vessel-classes': { ...reg['wikipedia-vessel-classes'], licence: 'CC BY-SA 4.0 (terms to be confirmed)' } }, {}).sources, ['atlas']);
  // the real pages: every one whose printed words name Wikipedia names it in its closing line, with the licence's short name
  let n = 0;
  for (const { c, f: page } of vesselPages) {
    if (!page || !/\bWikipedia\b/.test(all(page).replace(dataLine(page.sources, registry), ''))) continue;
    n++;
    assert.ok(page.sources.some((x) => shareAlike(x, registry)), `${c.id}: names Wikipedia and does not credit it`);
    assert.match(dataLine(page.sources, registry), /Wikipedia|Wikimedia/, c.id);
    assert.match(dataLine(page.sources, registry), /CC BY-SA 4\.0/, c.id);
  }
  dataCheck(n > 0, 'static pages: no vessel page names Wikipedia');
});

test('the range row of a vessel class page says which bound of the band is the atlas\'s, so that the page under it is not credited with that bound', () => {
  const withOwn = vessels.filter((v) => v.size.own);
  for (const v of withOwn) assert.ok(['lower', 'upper'].includes(v.size.own), v.id);
  let n = 0;
  for (const { c, f } of vesselPages) {
    const row = f?.blocks.flatMap((b) => b.rows).find((r) => r.fact === `vessel:${c.id}:size`);
    if (!row) continue;
    const end = c.size.own;
    if (end) {
      n++;
      assert.ok(row.source.endsWith(` · ${end} end: Atlas convention`), `${c.id}: ${row.source}`);
    } else assert.doesNotMatch(row.source, / end: Atlas convention/, c.id);
    // a band the atlas set as a whole carries the label and no page
    assert.equal(row.source.startsWith('Atlas convention'), c.size.s === 'atlas', `${c.id}: ${row.source}`);
  }
  for (const id of ['capesize', 'lng']) {
    const c = vessels.find((v) => v.id === id);
    assert.equal(c.size.own, 'lower', id);
    const row = vesselPages.find((p) => p.c.id === id).f.blocks.flatMap((b) => b.rows).find((r) => r.fact === `vessel:${id}:size`);
    assert.equal(row.source, `Wikipedia · read ${c.size.read.slice(0, 4)} (CC BY-SA 4.0) · lower end: Atlas convention`, id);
  }
  assert.equal(vessels.find((v) => v.id === 'newcastlemax').size.s, 'atlas');
  dataCheck(n >= 2, `static pages: ${n} vessel pages with a bound of the atlas's own`);
});

test('the tile "Size range" of the vessel panel says which end is the atlas\'s, as the static page does', () => {
  const view = text('components/views/VesselView.tsx');
  assert.match(view, /const rangeSub = [^\n]*\$\{z\.own \? ` · \$\{z\.own\} end: Atlas convention` : ''\}`;/);
  assert.match(view, /<Kpi label="Size range"[^\n]*sub=\{rangeSub\}/);
});

test('the "Size band" fold of the panel credits the article of the typical size under a band the atlas set as a whole: its note restates that article', () => {
  const view = text('components/views/VesselView.tsx');
  const fold = view.match(/<Section key=\{`\$\{v\.id\}-band`\} fold title="Size band">[\s\S]*?<\/Section>/)?.[0] ?? '';
  assert.match(fold, /\{z\.s === 'atlas' && z\.typicalS === 'wikipedia' && <PageLine s=\{z\.typicalS\} url=\{z\.typicalUrl\} y=\{z\.typicalY\} read=\{z\.typicalRead\} \/>\}/);
  // the line prints the licence of an article beside its name
  assert.match(view, /`Wikipedia, \$\{[^\n]*\} \(CC BY-SA 4\.0\)`/);
  // the class that meets the condition, with the article its note opens on
  assert.deepEqual(vessels.filter((v) => v.size.s === 'atlas' && v.size.typicalS === 'wikipedia').map((v) => v.id), ['newcastlemax']);
  const z = vessels.find((v) => v.id === 'newcastlemax').size;
  assert.match(z.n, /^Wikipedia \(Bulk carrier,/);
  assert.equal(z.typicalUrl, 'https://en.wikipedia.org/wiki/Bulk_carrier');
  assert.match(z.typicalRead, /^\d{4}-(0[1-9]|1[0-2])$/);
});

test('a vessel class page prints the note of its size band under the range from its second sentence on when the first is the lede, sentence by sentence through the guard on held-back sources', () => {
  const reg = { ...madeReg(), baltic: { id: 'baltic', publisher: 'The Baltic Exchange', licence: "The site's terms restrict copying and sharing." } };
  const note = 'Wikipedia (read in November 2026) puts the class at 80,000 dwt and over. The Atlas starts it at 85,000 dwt, where its next band ends. The typical size is that of the Baltic Exchange\'s reference ship.';
  const v = { id: 'tstmax', name: 'Testmax', segment: 'dry', s: 'wikipedia', size: { min: 85000, max: 200000, typical: 182000, typicalS: 'baltic', typicalY: 2026, u: 'dwt', s: 'wikipedia', read: '2026-11', n: note }, cargoes: [], constraints: [], canals: { suez: 'x', panama: 'y' }, routes: [], notes: 'A note.', speed: { v: 12, u: 'kn', y: 2026, s: 'atlas' } };
  const rangeOf = (g) => g.blocks.find((b) => b.heading === 'Size').rows.find((r) => r.kind === 'range' && r.label === 'Size range');
  // three sentences: the first is the lede and is not said again, the last names a source the rule leaves out
  let f = vesselFacts(v, reg, {});
  assert.equal(f.description, 'Wikipedia (read in November 2026) puts the class at 80,000 dwt and over.');
  assert.equal(rangeOf(f).note, 'The Atlas starts it at 85,000 dwt, where its next band ends.');
  assert.ok(f.left.some((l) => l.what === 'vessel:tstmax:size:note' && l.why === 'note names a source the rule leaves out'));
  // a sentence that names a held-back source in the middle is dropped, the rest stands
  const middle = 'Wikipedia (read in November 2026) puts the class at 80,000 dwt and over. The Baltic Exchange counts its own reference ship. The Atlas ends it at 200,000 dwt.';
  f = vesselFacts({ ...v, size: { ...v.size, n: middle } }, reg, {});
  assert.equal(rangeOf(f).note, 'The Atlas ends it at 200,000 dwt.');
  assert.ok(f.left.some((l) => l.what === 'vessel:tstmax:size:note'));
  // a note of one sentence is the lede: the range row has no note and nothing is recorded as left out
  f = vesselFacts({ ...v, size: { ...v.size, n: 'Wikipedia (read in November 2026) puts the class at 85,000 dwt and over.' } }, reg, {});
  assert.equal(f.description, 'Wikipedia (read in November 2026) puts the class at 85,000 dwt and over.');
  assert.equal(rangeOf(f).note, undefined);
  assert.ok(!f.left.some((l) => l.what === 'vessel:tstmax:size:note'));
  // a first sentence that names a held-back source is not the lede: the description is the notes' and the whole band note (less that sentence) stands under the range
  f = vesselFacts({ ...v, size: { ...v.size, n: 'The Baltic Exchange puts the class at 85,000 dwt. The Atlas ends it at 200,000 dwt.' } }, reg, {});
  assert.equal(f.description, 'A note.');
  assert.equal(rangeOf(f).note, 'The Atlas ends it at 200,000 dwt.');
  // a band that is left out takes its note with it
  assert.ok(!vesselFacts({ ...v, size: { ...v.size, read: undefined } }, reg, {}).blocks.some((b) => b.rows.some((r) => r.note?.includes('Atlas starts'))));
  // the real pages: the note under every range row is the sentences of the data's size note that name no held-back source, from the second on when the first is the page's lede
  for (const { c, f: g } of vesselPages) {
    if (!g) continue;
    const row = g.blocks.flatMap((b) => b.rows).find((r) => r.fact === `vessel:${c.id}:size`);
    if (!row) continue;
    const kept = [];
    let first = true;
    for (let rest = (c.size.n ?? '').trim(); rest; ) {
      const t = firstSentence(rest) ?? rest;
      if (!namesHeldSource(t) && !(first && g.description === t)) kept.push(t);
      first = false;
      rest = rest.slice(t.length).trim();
    }
    assert.equal(row.note ?? '', kept.join(' '), c.id);
    assert.ok(!namesHeldSource(row.note ?? ''), c.id);
    if (row.note) assert.ok(!row.note.includes(g.description), `${c.id}: the lede is not said again under the range`);
  }
});

// ---------------------------------------------------------------- the description

test('every page has a description of 50 to 200 characters that ends in a full sentence and holds no digit beyond its name', () => {
  const bad = [];
  for (const { kind, id, f } of allPages) {
    const name = f.title;
    const rest = f.meta.slice(name.length);
    if (!(f.meta.length >= 50 && f.meta.length <= 200)) bad.push(`${kind} ${id}: ${f.meta.length} characters`);
    assert.ok(f.meta.startsWith(name), `${kind} ${id}: ${f.meta}`);
    assert.match(f.meta, /[.!?]$/, `${kind} ${id} ends in the middle of a sentence: ${f.meta}`);
    assert.doesNotMatch(rest, /\d/, `${kind} ${id} prints a number in its description: ${f.meta}`);
    assert.doesNotMatch(f.meta, /…|\.\.\./, `${kind} ${id}: cut`);
  }
  dataCheck(bad.length === 0, `static pages: a description out of bounds: ${bad.join('; ')}`);
});

test('metaDescription on made inputs: the candidates in order, a short blurb takes the family label, a long text falls to the labels, the last candidate holds for any name up to 80 characters', () => {
  const m = (kind, p) => metaDescription(kind, p);
  // commodity: "<name>: <blurb>", then "<name>, <family label>: <blurb>", then the labels
  assert.equal(m('commodity', { name: 'Copper', label: 'Metals & minerals', text: 'Copper concentrate, blister and refined cathode; Chile and Peru supply.' }), 'Copper: Copper concentrate, blister and refined cathode; Chile and Peru supply.');
  assert.equal(m('commodity', { name: 'Tin', label: 'Metals & minerals', text: 'A solder metal used in electronics.' }), 'Tin, Metals & minerals: A solder metal used in electronics.');
  const long = `${'A long sentence about the commodity '.repeat(8)}ends here.`;
  assert.equal(m('commodity', { name: 'Tin', label: 'Metals & minerals', text: long, blocks: ['world production', 'exports', 'imports'] }), 'Tin: Metals & minerals commodity; world production, exports and imports with sources and years.');
  assert.equal(m('commodity', { name: 'Tin', label: 'Energy', text: null }), 'Tin: Energy commodity; key figures with sources and years.');
  // a sentence with a digit is not used
  assert.equal(m('commodity', { name: 'Tin', label: 'Energy', text: 'Supplies 40 countries across the world and more.' }), 'Tin: Energy commodity; key figures with sources and years.');
  // passage: "<name>: <kind label>. <first sentence>", then the labels; only the first sentence, never a cut one
  const p = (text) => m('passage', { name: 'Dover Strait', label: 'Strait chokepoint', text, blocks: ['published flows'] });
  assert.equal(p('Busiest strait in the world by transits. It links the North Sea to the Channel.'), 'Dover Strait: Strait chokepoint. Busiest strait in the world by transits.');
  assert.equal(p('Busiest strait in the world since 2019. It links the North Sea to the Channel.'), 'Dover Strait: Strait chokepoint; published flows with sources and years.', 'the first sentence has a digit: the second is not used in its place');
  assert.equal(p('A text with no full stop at all'), 'Dover Strait: Strait chokepoint; published flows with sources and years.');
  assert.equal(p(`${'word '.repeat(60)}end.`), 'Dover Strait: Strait chokepoint; published flows with sources and years.', 'longer than 200 characters');
  // vessel class: the labels only
  assert.equal(m('vessel', { name: 'Capesize', label: 'Dry bulk', text: 'Something with words.', blocks: ['size band', 'constraints', 'routes'] }), 'Capesize: Vessel class, Dry bulk; size band, constraints and routes.');
  // the bounds hold for every name up to 80 characters, for every label and every set of blocks; a longer name gives null
  const blocksets = [undefined, ['world production'], ['world production', 'exports', 'imports', 'reserves', 'consumption'], ['published flows', 'physical limits', 'related events and commodities'], ['size band', 'routes']];
  const labels = { commodity: Object.values(FAMILY_LABEL), passage: ['Strait chokepoint', 'Canal chokepoint', 'Passage chokepoint', 'Channel chokepoint', 'Cape chokepoint'], vessel: Object.values(SEGMENT_LABEL) };
  for (const kind of ['commodity', 'passage', 'vessel'])
    for (const label of labels[kind])
      for (const blocks of blocksets)
        for (let n = 1; n <= 80; n++) {
          const name = 'N'.repeat(n);
          const s = m(kind, { name, label, text: null, blocks });
          assert.ok(s && s.length >= 50 && s.length <= 200, `${kind} ${label} ${n} ${JSON.stringify(blocks)}: ${s?.length}`);
          assert.match(s, /\.$/);
        }
  for (const kind of ['commodity', 'passage', 'vessel']) assert.equal(m(kind, { name: 'N'.repeat(81), label: 'Energy', text: 'A short fine sentence of text.' }), null, `${kind}: 81 characters`);
  assert.equal(m('commodity', { name: '', label: 'Energy' }), null);
});

test('firstSentence stops at the first full stop that ends a sentence, not at an abbreviation or an initial', () => {
  assert.equal(firstSentence('The U.S. exports crude. Others follow.'), 'The U.S. exports crude.');
  assert.equal(firstSentence('Ships, e.g. tankers, pass. More follow.'), 'Ships, e.g. tankers, pass.');
  assert.equal(firstSentence('Is it open? Yes.'), 'Is it open?');
  assert.equal(firstSentence('One sentence only.'), 'One sentence only.');
  assert.equal(firstSentence('No end here'), null);
  assert.equal(firstSentence('Carries 3.5 Mt a day. Then more.'), 'Carries 3.5 Mt a day.', 'a decimal point is not a sentence end');
  assert.equal(firstSentence('  Padded text. Next.  '), 'Padded text.');
  assert.equal(pageTitle('Copper', 'Commodity Flows Atlas'), 'Copper · Commodity Flows Atlas');
});

// ---------------------------------------------------------------- addresses

test('slug: lower case, every run outside a-z0-9 one hyphen, none at either end, accents folded', () => {
  assert.equal(slug('C10_14'), 'c10-14');
  assert.equal(slug('  Strait of Hormuz  '), 'strait-of-hormuz');
  assert.equal(slug('Côte d\'Ivoire'), 'cote-d-ivoire');
  assert.equal(slug('São Tomé & Príncipe'), 'sao-tome-principe');
  assert.equal(slug('---a--b---'), 'a-b');
  assert.equal(slug('Åland'), 'aland');
  assert.equal(slug(''), '');
  assert.equal(slug('日本'), '');
});

test('uniqueSlugs: the id\'s own slug, the name\'s when two collapse, the code as the last fallback, a number if nothing is left; same input, same output', () => {
  const m = (items, o) => Object.fromEntries(uniqueSlugs(items, o));
  assert.deepEqual(m([{ id: 'C10_14', name: 'A' }, { id: 'C3', name: 'B' }]), { C10_14: 'c10-14', C3: 'c3' });
  assert.deepEqual(m([{ id: 'C10_14', name: 'One' }, { id: 'C10-14', name: 'Two' }]), { C10_14: 'one', 'C10-14': 'two' }, 'the names take over when the ids collapse');
  assert.deepEqual(m([{ id: 'a_b', name: 'Same', code: 'X1' }, { id: 'a-b', name: 'Same', code: 'X2' }]), { a_b: 'x1', 'a-b': 'x2' }, 'then the code');
  // the ids, the names and (no code) everything collapses: a number keeps the pages apart, in the order of the items
  assert.deepEqual(m([{ id: 'a_b', name: 'Same' }, { id: 'a-b', name: 'Same' }]), { a_b: 'same', 'a-b': 'same-2' });
  assert.deepEqual(m([{ id: 'BRA', name: 'Brazil' }, { id: 'ZZZ', name: 'Brazil!' }], { first: 'name' }), { BRA: 'bra', ZZZ: 'zzz' }, 'two names that collapse go to the id');
  assert.deepEqual(m([{ id: 'BRA', name: 'Brazil' }], { first: 'name' }), { BRA: 'brazil' });
  const items = [{ id: 'x_y', name: 'N' }, { id: 'x-y', name: 'N' }, { id: 'x y', name: 'N' }];
  assert.deepEqual([...uniqueSlugs(items)], [...uniqueSlugs(items)]);
});

test('every page of the data has an address segment of a-z, 0-9 and hyphens, and no two pages of a kind share one', () => {
  const check = (label, items, o) => {
    const m = uniqueSlugs(items, o);
    assert.equal(m.size, items.length, `${label}: an id twice`);
    const seen = new Set();
    for (const [id, s] of m) {
      assert.match(s, /^[a-z0-9]+(-[a-z0-9]+)*$/, `${label} ${id}: "${s}"`);
      assert.ok(!seen.has(s), `${label}: ${s} is the address of two pages`);
      seen.add(s);
    }
  };
  check('commodity', index.map((c) => ({ id: c.id, name: c.name })));
  check('chokepoint', chokepoints.map((c) => ({ id: c.id, name: c.name })));
  check('vessel', vessels.map((c) => ({ id: c.id, name: c.name })));
  check('route', routes.map((c) => ({ id: c.id, name: c.name })));
  check('event', events.map((c) => ({ id: c.id, name: c.title })));
  check('country', countries.map((c) => ({ id: c.c, name: c.name, code: c.c })), { first: 'name' });
});

test('every hash is one the app writes: its kind is one the store reads, its id is in the data, a route and a vessel class carry the freight tab', () => {
  const store = text('lib/store.ts');
  const kinds = /const HASH_KINDS: readonly string\[\] = \[([^\]]*)\]/.exec(store)[1].match(/'([^']+)'/g).map((q) => q.slice(1, -1));
  const families = /const HASH_FAMILIES: readonly string\[\] = \[([^\]]*)\]/.exec(store)[1].match(/'([^']+)'/g).map((q) => q.slice(1, -1));
  assert.ok(kinds.includes('commodity') && kinds.includes('chokepoint') && kinds.includes('vessel') && kinds.includes('route') && kinds.includes('event') && kinds.includes('country'));
  assert.ok(families.includes('freight'));
  // the keys the app writes
  for (const k of ['f', 'c', 'sel']) assert.match(store, new RegExp(`p\\.set\\('${k}'`), `the store writes ${k}=`);
  const ids = {
    commodity: new Set(index.map((c) => c.id)), chokepoint: new Set(chokepoints.map((c) => c.id)), vessel: new Set(vessels.map((c) => c.id)),
    route: new Set(routes.map((c) => c.id)), event: new Set(events.map((c) => c.id)), country: new Set(countries.map((c) => c.c)),
  };
  const parse = (h) => new URLSearchParams(h.replace(/^#/, ''));
  const one = (kind, id) => {
    const p = parse(hashFor(kind, id));
    const sel = p.get('sel');
    const i = sel.indexOf(':');
    assert.equal(sel.slice(0, i), kind);
    assert.ok(kinds.includes(sel.slice(0, i)), `${kind} is not a kind the store reads`);
    assert.equal(sel.slice(i + 1), id);
    assert.ok(ids[kind].has(id), `${kind} ${id} is not in the data`);
    if (kind === 'route' || kind === 'vessel') assert.equal(p.get('f'), 'freight', `${kind}: f=freight`);
    else assert.equal(p.get('f'), null);
    if (kind === 'commodity') assert.equal(p.get('c'), id);
    else assert.equal(p.get('c'), null);
    return p;
  };
  for (const c of index) one('commodity', c.id);
  for (const c of chokepoints) one('chokepoint', c.id);
  for (const c of vessels) one('vessel', c.id);
  for (const c of routes) one('route', c.id);
  for (const c of events) one('event', c.id);
  for (const c of countries) one('country', c.c);
  for (const { kind, id, f } of allPages) {
    const k = kind === 'passage' ? 'chokepoint' : kind;
    assert.equal(f.hash, hashFor(k, id), `${kind} ${id}`);
  }
  assert.equal(hashFor('commodity', 'copper'), '#c=copper&sel=commodity:copper');
  assert.equal(hashFor('vessel', 'capesize'), '#f=freight&sel=vessel:capesize');
  assert.equal(hashFor('route', 'C3'), '#f=freight&sel=route:C3');
  assert.equal(hashFor('chokepoint', 'hormuz'), '#sel=chokepoint:hormuz');
  assert.equal(hashFor('event', 'x'), '#sel=event:x');
  assert.equal(hashFor('country', 'BRA'), '#sel=country:BRA');
});

test('the links of a page name pages of the data', () => {
  const known = { commodity: new Set(index.map((c) => c.id)), chokepoint: new Set(chokepoints.map((c) => c.id)), vessel: new Set(vessels.map((c) => c.id)), route: new Set(routes.map((c) => c.id)), event: new Set(events.map((c) => c.id)) };
  for (const { kind, id, f } of allPages)
    for (const l of f.links) {
      assert.ok(known[l.kind]?.has(l.id), `${kind} ${id}: link to ${l.kind} ${l.id}`);
      assert.ok(l.name, `${kind} ${id}: link ${l.id} has no name`);
    }
  // a passage links the events it names, a vessel class the routes it serves: two files that a job can leave out of step (an event removed from events.json while chokepoints.json
  // still lists it), so a dangling reference is a warning in the soft mode and a failure otherwise
  const dangling = [];
  for (const { c, f } of passagePages) if (f) for (const e of c.events ?? []) if (!f.links.some((l) => l.kind === 'event' && l.id === e)) dangling.push(`${c.id}: ${e}`);
  for (const { c, f } of vesselPages) if (f) for (const r of c.routes) if (!f.links.some((l) => l.kind === 'route' && l.id === r)) dangling.push(`${c.id}: ${r}`);
  dataCheck(dangling.length === 0, `static pages: a page names a page of the data that is not there: ${dangling.join('; ')}`);
});

// ---------------------------------------------------------------- the source line and the figure functions, shared with the app

test('the key figure of the app prints its source line through factSource and holds no second publisher-and-year template', () => {
  const ui = text('components/ui.tsx');
  assert.match(ui, /import \{ SOURCE_SHORT_NAME, factSource \} from '\.\.\/lib\/pageFacts'/);
  assert.match(ui, /props\.sub \?\? factSource\(f!, sources\.value\)/);
  assert.doesNotMatch(ui, /\.publisher \?\? [\w!.]+\.s\}\s*·/, 'the template `publisher · year` is written once, in pageFacts.ts');
  assert.doesNotMatch(ui, /`\$\{sources\.value\[[^`]*publisher[^`]*\}\s*·\s*\$\{/);
  // what the old template gave, on made cases
  const old = (f, sources) => `${sources[f.s]?.publisher ?? f.s} · ${f.y}`;
  const reg = { baci: { publisher: 'CEPII' }, nopub: {}, eia: { publisher: 'U.S. Energy Information Administration' } };
  for (const f of [{ s: 'baci', y: 2024 }, { s: 'eia', y: '2Q26' }, { s: 'nopub', y: 2020 }, { s: 'unknown-id', y: '2024/25' }, { s: 'baci', y: 'read 2026' }]) assert.equal(factSource(f, reg), old(f, reg));
  assert.equal(factSource({ s: 'baci', y: 2024 }, reg), 'CEPII · 2024');
  // the real registry: every figure of every page
  for (const { r } of allRows) if (r.fig && r.kind !== 'tile' && !r.fact.endsWith(':speed')) assert.equal(r.source, old({ ...r.fig, s: resolve(r.fact).table?.s ?? r.fig.s }, registry));
});

test('the key figure "World reserves" prints the short name that the reserves tables print, and the long publisher text is the title of the line', () => {
  const ui = text('components/ui.tsx');
  // one entry per id, in one map that the tables' `shortSource` reads (spread into SHORT_SOURCE) and the tile's `factSource` reads
  assert.match(ui, /\.\.\.SOURCE_SHORT_NAME,/);
  assert.doesNotMatch(ui, /'wikipedia-reserves-(oil|gas)':/, 'the two names are typed once, in pageFacts.ts');
  assert.deepEqual(Object.keys(SOURCE_SHORT_NAME).sort(), ['wikipedia-reserves-gas', 'wikipedia-reserves-oil']);
  assert.match(ui, /title=\{!props\.sub && f && SOURCE_SHORT_NAME\[f\.s\] \? sources\.value\[f\.s\]\?\.publisher : undefined\}/);
  for (const [page, id] of [['crude-oil', 'wikipedia-reserves-oil'], ['natural-gas', 'wikipedia-reserves-gas']]) {
    const f = commodityFile(page).summary.reserves;
    assert.equal(f.s, id);
    const line = factSource(f, registry);
    assert.equal(line, `${SOURCE_SHORT_NAME[id]} \u00b7 ${f.y}`);
    assert.ok(line.length < 40, `${page}: the line of the tile is one short line, not the registry's ${registry[id].publisher.length} characters`);
    assert.ok(registry[id].publisher.length > 40 && !line.includes(registry[id].publisher), 'the long text stays out of the line');
  }
  // every other source is as before
  assert.equal(factSource({ s: 'baci', y: 2024 }, { baci: { publisher: 'CEPII' } }), 'CEPII \u00b7 2024');
});

test('a key-figure tile takes the whole row when it is asked to and while its note is open, so that an opened note is not a tall narrow column', () => {
  assert.match(text('components/ui.tsx'), /class=\{`kpi\$\{props\.span \|\| open \? ' kpi-span' : ''\}`\}/);
});

test('a key-figure tile whose note is opened is brought into view (a tile of the right column moves to the next row when it takes the whole width), and the panel itself is left at its top', () => {
  const ui = text('components/ui.tsx');
  // the call scrolls the panel too where its list reaches below it, so the panel is put back after the call, not before
  assert.match(ui, /useLayoutEffect\(\(\) => \{\s*const tile = tileRef\.current;\s*if \(!open \|\| !tile\) return;\s*tile\.scrollIntoView\(\{ block: 'nearest' \}\);\s*(?:\/\/[^\n]*\s*)?const panel = tile\.closest\('\.detail-panel'\);\s*if \(panel\) panel\.scrollTop = 0;\s*\}, \[open\]\);/);
  assert.match(ui, /<div ref=\{tileRef\} class=\{`kpi\$/);
});

test('the commodity page of the app and the pages share altKpi and exportsLabel: the view imports them and no longer defines them', () => {
  const view = text('components/views/CommodityView.tsx');
  assert.match(view, /import \{ altKpi, exportsLabel \} from '\.\.\/\.\.\/lib\/pageFacts'/);
  assert.doesNotMatch(view, /function altKpi|function exportsLabel/);
  const f = { v: 3140, u: 'Mt', y: 2024, s: 'atlas', n: 'Atlas conversion: 7.33', alt: { v: 45300, u: 'kb/d', s: 'atlas', y: 2024, n: 'factor' } };
  assert.equal(altKpi(f).value, '3,140\u00a0Mt (45,300\u00a0kb/d)');
  assert.equal(altKpi(f).sub, 'Atlas conversion · 2024');
  assert.equal(altKpi(f).note, 'Atlas conversion: 7.33 · factor');
  assert.equal(altKpi({ v: 11.056, u: 'Mt', y: 2024, s: 'atlas', n: 'Atlas estimate: x' }).value, '11 Mt');
  assert.deepEqual(altKpi({ v: 5, u: 'Mt', y: 2024, s: 'baci', n: 'n' }), { value: undefined, sub: undefined, note: 'n' });
  assert.equal(exportsLabel({ v: 1, u: 'Mt', y: 1, s: 'x', n: 'copper ores and concentrates, gross weight' }), 'World exports (concentrate, gross wt)');
  assert.equal(exportsLabel({ v: 1, u: 'Mt', y: 1, s: 'x', n: 'bauxite ore' }), 'World exports (ore)');
  assert.equal(exportsLabel({ v: 1, u: 'Mt', y: 1, s: 'x' }, { n: 'gross weight' }), 'World exports (gross wt)');
  assert.equal(exportsLabel({ v: 1, u: 'Mt', y: 1, s: 'x', n: 'refined' }), 'World exports');
});

test('pageFacts.ts reaches the app only through factSource, altKpi and exportsLabel, and imports nothing that a node test cannot load', () => {
  const src = path.join(here, '../src');
  const files = [];
  (function walk(d) {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      if (e.isDirectory()) walk(path.join(d, e.name));
      else if (/\.(ts|tsx)$/.test(e.name)) files.push(path.join(d, e.name));
    }
  })(src);
  const importers = {};
  for (const f of files) {
    const t = fs.readFileSync(f, 'utf8');
    for (const m of t.matchAll(/import\s+(?:type\s+)?\{([^}]*)\}\s+from\s+'[^']*pageFacts(?:\.ts)?'/g)) importers[path.relative(src, f)] = m[1].split(',').map((x) => x.trim()).filter(Boolean).sort();
  }
  assert.deepEqual(importers, { 'components/ui.tsx': ['SOURCE_SHORT_NAME', 'factSource'], 'components/views/CommodityView.tsx': ['altKpi', 'exportsLabel'] });
  // its own imports: the pure modules and types
  const own = text('lib/pageFacts.ts');
  const froms = [...own.matchAll(/^import\s+(type\s+)?[^;]*?from\s+'([^']+)';/gms)].map((m) => [!!m[1], m[2]]);
  const allowed = new Set(['../types', './figureText.ts', './licence.ts', './linkOnly.ts', './commodityTables.ts', './provenance.ts', './cargoChips.ts', './eventText.ts', './laneGroups.ts']);
  for (const [isType, from] of froms) assert.ok(allowed.has(from), `pageFacts.ts imports ${from}`);
  assert.ok(froms.filter(([t]) => t).every(([, f]) => f === '../types'));
  for (const [, from] of froms) {
    if (from === '../types') continue;
    const body = text(`lib/${from.replace(/^\.\//, '')}`);
    for (const m of body.matchAll(/^import\s+(type\s+)?[^;]*?from\s+'([^']+)';/gms)) assert.ok(m[1], `${from} imports ${m[2]} as a value: a node test could not load it`);
  }
  // the top level holds literals and declarations only (no call), so that what the app does not use is dropped from its bundle
  const top = own.split('\n').filter((l) => /^(const|let|var)\s/.test(l));
  for (const l of top) assert.doesNotMatch(l, /=\s*(new\s|[A-Za-z_$][\w$.]*\()/, `a top-level call or construction: ${l}`);
});

test('figureText.ts is loaded as it is, format.ts and freight.ts re-export what they used to define, and the figures read as before', () => {
  const format = text('lib/format.ts');
  const m = /export \{([^}]*)\} from '\.\/figureText';/.exec(format);
  const names = m[1].split(',').map((x) => x.trim()).sort();
  assert.deepEqual(names, ['FAMILY_LABEL', 'atlasKind', 'fig', 'fmt', 'fmtEst', 'fmtFlow', 'pct', 'pctText', 'sig2']);
  assert.match(format, /export type \{ AtlasKind \} from '\.\/figureText';/);
  for (const n of names) assert.doesNotMatch(format, new RegExp(`(function|const) ${n}\\b`), `${n} is defined in format.ts again`);
  assert.match(format, /export const TOUCH|export function escapeHtml/, 'what stays in format.ts is still there');
  for (const keep of ['cite', 'FAMILY_COLOR', 'TOUCH', 'escapeHtml', 'SHARE_STOPS', 'shareOpacity']) assert.match(format, new RegExp(keep));
  const freight = text('lib/freight.ts');
  assert.match(freight, /export \{ SEGMENT_LABEL, SHARE_LABEL \} from '\.\/figureText';/);
  assert.doesNotMatch(freight, /const SEGMENT_LABEL|const SHARE_LABEL/);
  assert.deepEqual(SEGMENT_LABEL, { dry: 'Dry bulk', tanker: 'Tankers', gas: 'Gas carriers', container: 'Container' });
  assert.deepEqual(SHARE_LABEL, { 'petroleum-liquids': 'All oil (crude + products)' });
  assert.deepEqual(FAMILY_LABEL, { energy: 'Energy', metals: 'Metals & minerals', softs: 'Softs & agriculture', freight: 'Freight' });
  const imports = [...text('lib/figureText.ts').matchAll(/^import\s+(type\s+)?[^;]*?from\s+'([^']+)';/gms)];
  assert.ok(imports.length > 0 && imports.every((x) => x[1]), 'figureText.ts imports types only');

  // the doc comments of the old functions, as made cases
  assert.equal(fmt(1234), '1,234');
  assert.equal(fmt(1234.5), '1,235');
  assert.equal(fmt(0.456), '0.46');
  assert.equal(fmt(12.34), '12.3');
  assert.equal(fmt(1.5), '1.5');
  assert.equal(fmt(1.234), '1.23');
  assert.equal(fmt(-1234), '-1,234');
  assert.equal(fmt(0), '0.0');
  assert.equal(fmt(null), '—');
  assert.equal(fmt(undefined), '—');
  assert.equal(fmt(NaN), '—');
  assert.equal(sig2(11.056), 11);
  assert.equal(sig2(0.012345), 0.012);
  assert.equal(fmtEst(11.056, true), '11');
  assert.equal(fmtEst(11.056), '11.1');
  assert.equal(fmtEst(null, true), '—');
  assert.equal(fmtFlow(1234.56, 'Mt'), '1,235');
  assert.equal(fmtFlow(0.1234, 'kt'), '0.1');
  assert.equal(fmtFlow(5, 'kt'), '5.0');
  assert.equal(fmtFlow(11.056, 'Mt', true), '11');
  assert.equal(fmtFlow(null, 'kt'), '—');
  // percentages: "7.0%", "10.9%", "36.2%", "<0.1%" for a positive share below 0.1%, "0%" for a true zero, "100%" at the top
  assert.equal(pctText(7), '7.0%');
  assert.equal(pctText(10.94), '10.9%');
  assert.equal(pctText(36.2), '36.2%');
  assert.equal(pctText(0.05), '<0.1%');
  assert.equal(pctText(0), '0%');
  assert.equal(pctText(99.96), '100%');
  assert.equal(pctText(100), '100%');
  assert.equal(pctText(null), '—');
  assert.equal(pct(0.07), '7.0%');
  assert.equal(pct(0, true), '<0.1%');
  assert.equal(pct(0), '0%');
  assert.equal(pct(undefined), '—');
  // fig: a percentage a source publishes keeps its precision, the atlas's own follows the one-decimal rule, an estimate to two significant digits
  assert.equal(fig({ v: 20, u: '%', s: 'eia', y: 2024 }), '20%');
  assert.equal(fig({ v: 12.34, u: '%', s: 'atlas', y: 2024 }), '12.3%');
  assert.equal(fig({ v: 11.056, u: 'Mt', s: 'atlas', y: 2024, est: true }), '11 Mt');
  assert.equal(fig({ v: 1234.5, u: 'Mt', s: 'baci', y: 2024 }), '1,235 Mt');
  assert.equal(fig({ v: 14.7, u: 'mb/d', s: 'eia', y: '1H25' }), '14.7 mb/d');
  assert.equal(fig(undefined), '—');
  // what the atlas did to a figure
  assert.equal(atlasKind({ s: 'baci', est: true }), 'est');
  assert.equal(atlasKind({ s: 'atlas', n: 'Atlas estimate: x' }), 'est');
  assert.equal(atlasKind({ s: 'atlas', n: 'Atlas conversion: x' }), 'conv');
  assert.equal(atlasKind({ s: 'atlas' }), 'conv');
  assert.equal(atlasKind({ s: 'baci' }), null);
});

// ---------------------------------------------------------------- routes, events and the two lists

const ctx = { sources: registry, cat };
const routePages = routes.map((r) => ({ r, f: routeFacts(r, ctx) }));
const eventPages = events.map((e) => ({ e, f: eventFacts(e, ctx) }));
const hostOf = (u) => {
  try {
    return new URL(u).hostname;
  } catch {
    return '';
  }
};
const esc = (t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
/** Every word a page prints from its facts: what a search engine would read. */
const pageText = (f, { notes = true } = {}) =>
  [f.title, f.kicker, f.description, ...f.blocks.flatMap((b) => [b.heading, ...b.rows.flatMap((r) => [r.label, r.value, r.source, ...(notes ? [r.note ?? ''] : [])])]), ...f.links.flatMap((l) => [l.name, l.group ?? '']), ...(f.sourceLinks ?? []).map((l) => l.label)].join('\n');

test('routes and events: the pages written are the entries of the data less those a page cannot be made from, counted from the data; the events with no page are listed with their host', () => {
  const okRoute = (r) => !!(r.name && r.vclass && r.from?.region && r.to?.region) && routeTitle(r).length <= 80;
  const okEvent = (e) => !!proseCredit(e.src, registry) && !!e.summary && !namesHeldSource(e.title) && !namesHeldSource(e.summary) && e.title.length <= 80;
  assert.deepEqual(routePages.filter((p) => !!p.f !== okRoute(p.r)).map((p) => p.r.id), [], 'a route is written exactly when it has what a page needs');
  assert.deepEqual(eventPages.filter((p) => !!p.f !== okEvent(p.e)).map((p) => p.e.id), [], 'an event is written exactly when its host is quoted, it has a summary and nothing in its title or summary names a source the rule leaves out');
  console.log(`route pages ${routePages.filter((p) => p.f).length} of ${routes.length}; event pages ${eventPages.filter((p) => p.f).length} of ${events.length}`);
  const left = eventPages.filter((p) => !p.f);
  console.log('events with no page (id, host, reason):');
  for (const { e } of left) {
    const host = hostOf(e.src);
    const why = EVENT_PROSE_HOSTS[host] ? (e.title.length > 80 ? 'title over 80 characters' : 'its title or summary names a source the rule leaves out') : 'host not quoted (its terms are in no registry entry)';
    console.log(`  ${e.id} | ${host} | ${why}`);
  }
  // no event of a host the atlas does not quote has a page
  for (const { e, f } of eventPages) if (f) assert.ok(EVENT_PROSE_HOSTS[hostOf(e.src)], `${e.id}: a page for ${e.src}`);
  assert.ok(left.some((p) => !EVENT_PROSE_HOSTS[hostOf(p.e.src)]), 'events of other hosts exist in the data and have no page');
  // an event whose text names no held source and whose host is quoted is never lost to a missing field
  dataCheck(eventPages.filter((p) => !p.f && EVENT_PROSE_HOSTS[hostOf(p.e.src)] && p.e.summary && !namesHeldSource(p.e.title) && !namesHeldSource(p.e.summary) && p.e.title.length <= 80).length === 0, 'static pages: an event of a quoted host lost its page');
});

test('no route page holds a figure of the Baltic Exchange or of a press item, a distance, the laden days, a parcel, a duration, a rate or the text of a definition', () => {
  let checked = 0;
  for (const { r, f } of routePages) {
    if (!f) continue;
    const where = `route ${r.id}`;
    // the sources of every row and of the page
    for (const b of f.blocks)
      for (const row of b.rows)
        for (const ref of row.refs) {
          assert.ok(!/^baltic/.test(ref.s) && ref.s !== 'simandou-news', `${where}: ${row.fact} rests on ${ref.s}`);
          assert.equal(printable(registry[ref.s]), true, `${where}: ${row.fact} rests on ${ref.s}, which the rule leaves out`);
          if (['fig', 'tile', 'row'].includes(row.kind)) assert.ok(ref.y != null && ref.y !== '', `${where}: ${row.fact} has no year`);
        }
    for (const sId of f.sources) assert.ok(!/^baltic/.test(sId) && sId !== 'simandou-news' && sId !== 'eurostat-searoute', `${where}: ${sId} on the page`);
    const text = pageText(f);
    // the distance and the laden days, as a number with its unit
    const dist = new Set([String(r.distanceNm), fmt(r.distanceNm), String(Math.round(r.distanceNm)), fmt(Math.round(r.distanceNm))]);
    for (const n of dist) assert.doesNotMatch(text, new RegExp(`(^|[^\\d.,])${esc(n)}\\s*(nm|nautical)`, 'i'), `${where}: the distance ${n}`);
    assert.doesNotMatch(text, /\d\s*nm\b/i, `${where}: a distance in nautical miles`);
    for (const n of new Set([String(r.days), fmt(r.days)])) assert.doesNotMatch(text, new RegExp(`(^|[^\\d.,])${esc(n)}\\s*(d|days)\\b`, 'i'), `${where}: the laden days ${n}`);
    assert.doesNotMatch(text, /\bladen days?\b|\bworldscale\b|\bWS\s?\d|\$\s?\d|\bUSD\s?\d/i, `${where}: a rate or the laden days`);
    // the parcel and the duration of the definition
    if (r.parcel != null) for (const n of new Set([String(r.parcel), fmt(r.parcel)])) assert.doesNotMatch(text, new RegExp(`(^|[^\\d.,])${esc(n)}\\s*(t|cbm)\\b`, 'i'), `${where}: the parcel ${n}`);
    // the definition: no field of it on the page, and no word of it that the page does not already take from the route's own names
    const d = r.definition;
    if (d) {
      const fields = [d.vessel, d.cargo, d.load, d.discharge, d.duration, d.doc, d.stateNote, d.url, d.stateUrl, ...(d.index ?? []).flatMap((x) => [x.name, x.note])].filter((x) => typeof x === 'string' && x.length >= 6);
      // a field that is also the route's own name of a port or a region is the route's, not the definition's
      const ownText = [r.name, r.from.region, ...r.from.ports, r.to.region, ...r.to.ports].join(' ').toLowerCase();
      for (const field of fields) assert.ok(!text.toLowerCase().includes(field.toLowerCase()) || ownText.includes(field.toLowerCase()), `${where}: the definition's "${field.slice(0, 50)}" is on the page`);
      const words = (t) => new Set((t.toLowerCase().match(/[a-z][a-z-]{4,}/g) ?? []));
      const own = words([r.name, r.from.region, ...r.from.ports, r.to.region, ...r.to.ports, ...f.links.map((l) => `${l.name} ${l.group ?? ''}`), f.kicker, f.description, ...f.blocks.map((b) => b.heading), ...f.blocks.flatMap((b) => b.rows.map((x) => x.label))].join(' '));
      const onPage = words(pageText(f, { notes: false }));
      const defWords = words(fields.join(' '));
      const leaked = [...defWords].filter((w) => onPage.has(w) && !own.has(w));
      assert.deepEqual(leaked, [], `${where}: words of the definition on the page`);
    }
    // nothing of the stand-in, the discontinuation or the state of the benchmark
    for (const k of ['standIn', 'discontinued']) if (typeof r[k] === 'string') assert.ok(!text.includes(r[k]), `${where}: ${k}`);
    checked++;
  }
  assert.ok(checked > 100);
});

test('a route whose own source passes the rule prints its notes and cargo note; one that rests on a Baltic source or a press item prints none: every route left without notes is listed with the reason', () => {
  const left = {};
  for (const { r, f } of routePages) {
    if (!f) continue;
    const notesRow = f.blocks.find((b) => b.heading === 'Notes')?.rows.find((x) => x.fact === `route:${r.id}:notes`);
    const own = !!registry[r.s] && printable(registry[r.s]);
    if (own && r.notes && !namesHeldSource(r.notes)) {
      assert.equal(notesRow?.value, r.notes, `route ${r.id}: the notes of an atlas route are printed as they are`);
      assert.deepEqual(notesRow.refs, [{ s: r.s }]);
    } else {
      assert.ok(!notesRow, `route ${r.id} (${r.s}): notes on the page`);
      const why = !r.notes ? (own ? 'no notes' : `no notes; source ${r.s} fails the rule`) : own ? 'names a source the rule leaves out' : `source ${r.s} fails the rule`;
      (left[why] ??= []).push(r.id);
      if (r.notes) assert.ok(f.left.some((l) => l.what === `route:${r.id}:notes` && l.s === r.s), `route ${r.id}: the left-out notes are recorded`);
    }
    const cargoRow = f.blocks.flatMap((b) => b.rows).find((x) => x.fact === `route:${r.id}:cargoNote`);
    if (r.cargoNote) assert.equal(!!cargoRow, own && !namesHeldSource(r.cargoNote), `route ${r.id}: the cargo note follows the route's own source`);
    else assert.ok(!cargoRow);
  }
  console.log('routes left without notes, by reason (id list):');
  for (const [why, ids] of Object.entries(left)) console.log(`  ${why}: ${ids.length}: ${ids.join(' ')}`);
  // the sources are the registry's: a Baltic one fails the rule, the atlas's passes
  assert.equal(printable(registry.baltic), false);
  assert.equal(printable(registry['baltic-circulars']), false);
  assert.equal(printable(registry['simandou-news']), false);
  assert.equal(printable(registry.atlas), true);
  assert.ok(Object.keys(left).some((k) => /baltic/.test(k)), 'routes of the Baltic Exchange exist in the data and print no notes');
  assert.ok(routePages.some(({ r, f }) => f && r.s === 'atlas' && f.blocks.some((b) => b.heading === 'Notes')), 'atlas routes print their notes');
});

test('a route page on made data: the places, the shares of the route, the first and last year of its history, the notes of an atlas route and the passages it crosses as links', () => {
  const reg = { ...madeReg(), baltic: { id: 'baltic', publisher: 'The Baltic Exchange', licence: "The site's terms restrict copying and sharing." } };
  const share = (v, n = 'Country-pair corridor: customs data') => ({ v, u: '%', y: 2024, s: 'atlas', n });
  const route = {
    id: 'X1', name: 'Alpha – Beta', benchmark: false, generated: true, s: 'atlas', vclass: 'tstmax', cargoes: ['xite', 'thermal-coal'], notes: 'A made note of the atlas. A second sentence.', cargoNote: 'Typical cargoes of the class.',
    from: { region: 'Alphaland', ports: ['Port A', 'Port B'] }, to: { region: 'Betaland', ports: [] }, distanceNm: 12345, speedKn: 12, days: 42.5, via: ['suez', 'ghost'],
    corridor: [{ k: 'xite', g: 'xg', o: ['AAA'], d: ['BBB'] }], shareCommodity: share(12.3), shares: [{ k: 'xite', g: 'xg', f: share(12.3) }, { k: 'thermal-coal', f: share(4.5) }], shareClass: share(7, 'Atlas estimate: tonne-miles'),
    history: [{ y: 2005, v: 1 }, { y: 2010, v: 5 }, { y: 2024, v: 9 }], historyUnit: 'Mt', historySrc: 'baci', historyNote: 'All modes: the volume includes overland trade',
    definition: { code: 'X1', vessel: 'A made vessel text', cargo: 'A made cargo', state: 'active', index: [] }, parcel: 55000, parcelUnit: 't', status: [{ x: 1 }], standIn: 'A stand-in sentence', discontinued: '2025',
  };
  const catalog = { vessels: [{ id: 'tstmax', name: 'Testmax', segment: 'tanker' }], commodities: [{ id: 'xite', name: 'Xite' }, { id: 'thermal-coal', name: 'Thermal coal' }], chokepoints: [{ id: 'suez', name: 'Suez Canal' }], routes: [] };
  const f = routeFacts(route, { sources: reg, cat: catalog });
  assert.equal(f.title, 'Alpha – Beta');
  assert.equal(f.kicker, 'Atlas corridor · Tankers');
  assert.equal(f.description, 'Testmax route carrying xite and thermal coal from Alphaland to Betaland.');
  const rows = Object.fromEntries(f.blocks.map((b) => [b.heading, b.rows]));
  assert.deepEqual(rows.Route.map((r) => [r.label, r.value, r.source]), [['From', 'Alphaland · Port A, Port B', ''], ['To', 'Betaland', '']]);
  // the commodity's share and the route's two shares: the same value and product once
  assert.deepEqual(rows['Corridor shares'].map((r) => [r.label, r.value, r.source]), [['Corridor share of seaborne xite', '12.3%', 'Commodity Flows Atlas · 2024'], ['Corridor share of seaborne coal (all types)', '4.5%', 'Commodity Flows Atlas · 2024'], ['Share of class tonne-miles', '7.0%', 'Atlas estimate · 2024']]);
  assert.deepEqual(rows['Corridor volume'].map((r) => [r.label, r.value, r.source]), [['Corridor volume, all modes, 2005', '1 Mt', 'CEPII · 2005'], ['Corridor volume, all modes, 2024', '9 Mt', 'CEPII · 2024']]);
  assert.match(rows['Corridor volume'][1].note, /^All cargoes of the corridor, every mode of transport\. All modes: the volume includes overland trade$/);
  // a volume the atlas estimated says so on its source line, as the app's does; one of another source names its publisher
  const est = routeFacts({ ...route, historySrc: 'atlas', historyNote: undefined }, { sources: reg, cat: catalog });
  assert.deepEqual(est.blocks.find((b) => b.heading === 'Corridor volume').rows.map((r) => r.source), ['Atlas estimate · 2005', 'Atlas estimate · 2024']);
  for (const { r, f } of routePages) {
    if (!f || r.historySrc !== 'atlas') continue;
    assert.ok(f.blocks.find((b) => b.heading === 'Corridor volume').rows.every((x) => /^Atlas estimate · \d{4}$/.test(x.source)), `${r.id}: its history is the atlas's estimate`);
  }
  assert.ok(routePages.some(({ r, f }) => f && r.historySrc === 'atlas'), 'the data hold a route whose history is the atlas\'s own');
  assert.equal(rows['Corridor volume'][0].note, undefined);
  assert.deepEqual(rows.Notes.map((r) => r.value), ['A made note of the atlas. A second sentence.', 'Typical cargoes of the class.']);
  assert.deepEqual(f.links.map((l) => `${l.group}:${l.kind}:${l.id}:${l.name}`), ['Vessel class:vessel:tstmax:Testmax', 'Cargoes:commodity:xite:Xite', 'Cargoes:commodity:thermal-coal:Thermal coal', 'Passages crossed:chokepoint:suez:Suez Canal', 'Passages crossed:chokepoint:ghost:ghost']);
  assert.deepEqual(f.sources, ['atlas', 'baci']);
  assert.equal(f.hash, '#f=freight&sel=route:X1');
  // nothing of the definition, the parcel, the stand-in, the discontinuation, the distance or the days
  const text = pageText(f);
  for (const bad of ['made vessel', 'made cargo', '55,000', 'stand-in', '2025', '12,345', '42.5', 'nm']) assert.ok(!text.includes(bad), bad);
  // the same route resting on a Baltic source: no notes, a reason recorded; the page is still written
  const baltic = routeFacts({ ...route, s: 'baltic', benchmark: true, generated: false }, { sources: reg, cat: catalog });
  assert.equal(baltic.title, 'X1 · Alpha – Beta');
  assert.equal(baltic.kicker, 'Baltic benchmark · Tankers');
  assert.ok(!baltic.blocks.some((b) => b.heading === 'Notes'));
  assert.deepEqual(baltic.left.map((l) => [l.what, l.why, l.s]), [['route:X1:notes', 'no permission', 'baltic'], ['route:X1:cargoNote', 'no permission', 'baltic']]);
  // notes that name the Baltic Exchange are not printed even for an atlas route; the Baltic Sea is not the Exchange
  const names = routeFacts({ ...route, notes: 'The Baltic Exchange route TD24 carries the same cargo.' }, { sources: reg, cat: catalog });
  assert.ok(!names.blocks.some((b) => b.rows.some((r) => /Exchange/.test(r.value))));
  assert.equal(names.left.find((l) => l.what === 'route:X1:notes').why, 'names a source the rule leaves out');
  const sea = routeFacts({ ...route, notes: 'Ports lie in Baltic (loading) and the Baltic Sea.' }, { sources: reg, cat: catalog });
  assert.ok(sea.blocks.some((b) => b.rows.some((r) => /Baltic Sea/.test(r.value))));
  // an atlas whose licence text no longer states a permission takes the notes and the shares off the page
  const none = routeFacts(route, { sources: { ...reg, atlas: { ...reg.atlas, licence: 'CC BY 4.0 (terms to be confirmed)' } }, cat: catalog });
  assert.ok(!none.blocks.some((b) => b.heading === 'Notes' || b.heading === 'Corridor shares'));
  // a route with no name, no class or no region has no page
  for (const bad of [{ name: '' }, { vclass: '' }, { from: { region: '', ports: [] } }, { to: { region: '', ports: [] } }]) assert.equal(routeFacts({ ...route, ...bad }, { sources: reg, cat: catalog }), null);
  // a name too long for a description has no page
  assert.ok(routeFacts({ ...route, name: 'N'.repeat(80) }, { sources: reg, cat: catalog }), '80 characters fit');
  assert.equal(routeFacts({ ...route, name: 'N'.repeat(76), benchmark: true, id: 'X1' }, { sources: reg, cat: catalog }), null, 'the code in front of the name counts');
  // the heavy-traffic and the container class
  assert.equal(routeFacts({ ...route, generated: false, vclass: 'container' }, { sources: reg, cat: catalog }).kicker, 'Heavy-traffic route');
  assert.match(routeFacts({ ...route, vclass: 'container' }, { sources: reg, cat: catalog }).description, /^Container ship route/);
});

test('a corridor share whose tonnages hold a cargo counted twice stays on the page of the route: it says whose cargo that is, and leaves out the share counted once, which the atlas works out from UN Comtrade', () => {
  const AGAIN = /^[^.;]+ of \d{4} are probably counted twice(?: in part)?(, here and)?,? in the seaborne total \(CEPII BACI\); counted once, the share would be about [\d.]+%: /;
  let n = 0;
  for (const { r, f } of routePages) {
    const held = (r.shares?.map((x) => x.f) ?? [r.shareCommodity]).filter((x) => /probably counted twice/.test(x?.n ?? ''));
    for (const x of held) assert.match(x.n, AGAIN, r.id);
    // the corridor itself holds a second count, or the total alone does: the volume of the year is too high in the first case only
    const second = held.filter((x) => AGAIN.exec(x.n)[1]);
    const last = f?.blocks.flatMap((b) => b.rows).find((x) => x.fact === `route:${r.id}:history.${(r.history?.length ?? 0) - 1}`);
    // the chart's last year points to the share, which is on the page
    assert.equal(/Probably too high in \d{4} \(see the corridor share\)/.test(last?.note ?? ''), second.length > 0 && !!last, r.id);
    if (!held.length) continue;
    n++;
    const rows = f.blocks.find((b) => b.heading === 'Corridor shares')?.rows ?? [];
    assert.equal(rows.length, held.length, `${r.id}: every share is on the page`);
    for (const x of rows) {
      assert.match(x.note, /^Morocco's .+ of \d{4} are probably counted twice(?: in part)?(?:, here and)?,? in the seaborne total \(CEPII BACI\)\. Country-pair corridor/, r.id);
      assert.ok(x.note.endsWith(CLAUSE_TAKEN) && !/counted once|UN Comtrade/.test(x.note), `${r.id}: ${x.note}`);
      assert.ok(f.left.some((l) => l.what === `${x.fact}:note`), `${r.id}: the clause taken out is recorded`);
    }
  }
  if (Object.values(J('freight/caveats.json')).some((e) => e.kind === 'counted-twice')) assert.ok(n >= 12, `${n} routes`);
  // a share that is itself made from a source the rule leaves out is not printed, with the clause on the share counted once or without
  const r = routes.find((x) => AGAIN.test(x.shareCommodity?.n ?? ''));
  if (!r) return;
  const made = (note) => routeFacts({ ...r, shares: undefined, shareCommodity: { ...r.shareCommodity, n: note } }, ctx).blocks.some((b) => b.heading === 'Corridor shares');
  assert.equal(made(r.shareCommodity.n), true);
  assert.equal(made(`${r.shareCommodity.n}; Atlas estimate from the declarations of UN Comtrade`), false);
  assert.equal(made('Atlas estimate from the declarations of UN Comtrade'), false);
});

test('the product a route page names for a cargo is the chip the app shows: a generated corridor of one customs group takes the group\'s name', () => {
  const alumina = routes.find((r) => r.id === 'gen-alumina-e-australia-meg');
  const f = routeFacts(alumina, ctx);
  assert.equal(routeChipLabels(alumina.corridor, LANE_GROUPS, GROUP_LABEL, 'Coal (all types)').bauxite, 'Alumina');
  assert.ok(f.links.some((l) => l.kind === 'commodity' && l.id === 'bauxite' && l.name === 'Alumina'), 'the link is named for the group');
  assert.match(f.description, /carrying alumina from/);
  assert.ok(f.blocks.some((b) => b.rows.some((r) => r.label === 'Corridor share of seaborne alumina')), 'and so is the share');
  // the tables are the app's: freight.ts re-exports them and does not define them again
  const freight = text('lib/freight.ts');
  assert.match(freight, /import \{ GROUP_LABEL, LANE_GROUPS \} from '\.\/laneGroups';\s*\nexport \{ GROUP_LABEL, LANE_GROUPS \};/);
  assert.doesNotMatch(freight, /const LANE_GROUPS|const GROUP_LABEL/);
  const lg = text('lib/laneGroups.ts');
  assert.ok(!/^import\s/m.test(lg), 'laneGroups.ts has no import');
  assert.match(lg, /export const LANE_GROUPS: Record<string, string\[\]> = \{/);
  assert.match(lg, /export const GROUP_LABEL: Record<string, string> = \{/);
  // the label of a share comes from one function, shareOf() of lib/laneGroups.ts, on the page of the app, on the map and here
  const view = text('components/views/RouteView.tsx');
  assert.ok(view.includes('lowerName(shareOf(k, g, commodityMeta(k)?.name ?? k))'), 'the app\'s share name');
  assert.ok(text('map/modules/routes.ts').includes('lowerName(shareOf(share.k, share.g, commodityMeta(share.k)?.name ?? share.k))'), 'and the label on the map');
  assert.ok(view.includes('`Corridor share of seaborne ${name}`') && view.includes("label=\"Share of class tonne-miles\""));
  assert.ok(text('lib/prices.ts').includes("return /^[A-Z][a-z]/.test(name) ? name[0].toLowerCase() + name.slice(1) : name;"), 'the app\'s lowerName');
  const own = text('lib/pageFacts.ts');
  assert.ok(own.includes("(/^[A-Z][a-z]/.test(name) ? name[0].toLowerCase() + name.slice(1) : name)") && own.includes('lowerName(shareOf(k, g, nameOf(cat.commodities, k) || k))'));
});

test('the words of an event: eventText.ts loads as it is, the view re-exports them and defines none again, the "checked" line holds no clock and the app adds its clause to the same words', () => {
  assert.equal(fmtEventDate('2026-11-23'), '23 Nov 2026');
  assert.equal(fmtEventDate('2008-01'), 'Jan 2008');
  assert.equal(fmtEventDate('2008'), '2008');
  assert.equal(EVENT_KIND_LABEL.conflict, 'Conflict');
  assert.deepEqual(Object.keys(EVENT_KIND_LABEL).sort(), ['accident', 'canal', 'conflict', 'infrastructure', 'market', 'policy', 'weather']);
  const view = text('components/views/EventView.tsx');
  assert.match(view, /export \{ EVENT_KIND_LABEL, fmtEventDate \} from '\.\.\/\.\.\/lib\/eventText';/);
  assert.match(view, /import \{ EVENT_KIND_LABEL, fmtEventDate \} from '\.\.\/\.\.\/lib\/eventText';/);
  assert.doesNotMatch(view, /(const|function) (EVENT_KIND_LABEL|fmtEventDate|MON)\b/, 'the view defines none of them again');
  // the other importers do not change
  const files = [];
  (function walk(d) {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      if (e.isDirectory()) walk(path.join(d, e.name));
      else if (/\.(ts|tsx)$/.test(e.name)) files.push(path.join(d, e.name));
    }
  })(path.join(here, '../src'));
  const users = files.filter((f) => /import \{[^}]*\b(?:fmtEventDate|EVENT_KIND_LABEL)\b[^}]*\} from '[^']*EventView'/.test(fs.readFileSync(f, 'utf8')));
  assert.ok(users.length > 0, 'a component still imports them from the view');
  // the line says the same at any date
  const real = Date.now;
  try {
    Date.now = () => Date.parse('2026-12-01T00:00:00Z');
    const a = checkedText('2026-11-23', fmtEventDate);
    const pageA = JSON.stringify(eventPages.find((p) => p.f)?.f);
    Date.now = () => Date.parse('2031-03-09T12:00:00Z');
    const b = checkedText('2026-11-23', fmtEventDate);
    const pageB = JSON.stringify(eventPages.find((p) => p.f)?.f);
    assert.equal(a, b);
    assert.equal(a, 'Text checked against its source on 23 Nov 2026');
    assert.equal(pageA, JSON.stringify(eventFacts(eventPages.find((p) => p.f).e, ctx)), 'the page does not depend on the clock');
    assert.equal(pageA, pageB);
  } finally {
    Date.now = real;
  }
  const own = text('lib/eventText.ts').replace(/\/\*[\s\S]*?\*\//g, '');
  assert.doesNotMatch(own, /\bDate\b|\bnow\b|more than/, 'eventText.ts holds no clock and no clause of age');
  const events_ = text('lib/events.ts').replace(/\/\*[\s\S]*?\*\//g, '');
  assert.match(events_, /import \{ checkedText \} from '\.\/eventText';/);
  assert.match(events_, /return `\$\{checkedText\(checked, fmtDay\)\}\$\{old \? ` \(more than \$\{CHECK_STALE_DAYS\} days ago\)` : ''\}`;/, 'the app keeps its clause, after the same words');
  assert.doesNotMatch(events_, /Text checked against its source/);
});

test('an event page: the prose only from a host the atlas quotes, the licence short name of a Wikipedia text read from the registry, the source and its other links, the line "checked"', () => {
  let wiki = 0;
  let eia = 0;
  let credited = 0;
  for (const { e, f } of eventPages) {
    if (!f) continue;
    const where = `event ${e.id}`;
    const host = hostOf(e.src);
    assert.ok(EVENT_PROSE_HOSTS[host], `${where}: ${host}`);
    const rows = f.blocks.flatMap((b) => b.rows);
    assert.equal(rows.find((r) => r.fact === `event:${e.id}:summary`).value, e.summary, `${where}: the summary as it is`);
    const impact = rows.find((r) => r.fact === `event:${e.id}:impact`);
    if (e.impact && !namesHeldSource(e.impact)) assert.equal(impact?.value, e.impact, where);
    else assert.ok(!impact, `${where}: an impact that names a source the rule leaves out is printed`);
    if (e.impact && namesHeldSource(e.impact)) assert.ok(f.left.some((l) => l.what === `event:${e.id}:impact`), `${where}: the dropped impact is recorded`);
    const credit = rows.find((r) => r.fact === `event:${e.id}:credit`);
    // the text is adapted from Wikipedia when the main page is an article of it, when one of the other pages is, or when the text names it
    const adapted = host === 'en.wikipedia.org' || (e.also ?? []).some((x) => hostOf(x.url) === 'en.wikipedia.org') || /\bWikipedia\b/.test(`${e.title} ${e.summary} ${e.impact ?? ''}`);
    if (host === 'en.wikipedia.org') wiki++;
    else eia++;
    if (adapted) {
      credited++;
      assert.equal(credit?.value, `Text adapted from Wikipedia (${licenceShort(registry.wikipedia.licence)})`, where);
      assert.match(credit.value, /CC BY-SA 4\.0/);
      assert.ok(f.sources.includes('wikipedia'), `${where}: the closing line names Wikipedia's licence`);
      assert.match(dataLine(f.sources, registry), /Wikimedia|Wikipedia/, where);
    } else {
      assert.ok(!credit, `${where}: no adaptation line for a text that cites no Wikipedia page`);
      assert.ok(!f.sources.includes('wikipedia'), where);
    }
    assert.deepEqual(f.sources, host === 'en.wikipedia.org' ? ['wikipedia'] : adapted ? ['eia-todayinenergy', 'wikipedia'] : ['eia-todayinenergy'], where);
    assert.equal(rows.find((r) => r.fact === `event:${e.id}:checked`)?.value, checkedText(e.checked, fmtEventDate), where);
    // the description says the date was checked only when the page prints it
    if (/date it was checked/.test(f.meta)) assert.ok(e.checked && rows.some((r) => r.fact === `event:${e.id}:checked`), `${where}: the description says a date is printed`);
    assert.deepEqual(f.sourceLinks.map((l) => l.url), [e.src, ...(e.also ?? []).filter((x) => !namesHeldSource(x.label)).map((x) => x.url)], `${where}: the source and each also link`);
    assert.equal(f.sourceLinks[0].label, host.replace(/^www\./, ''));
    assert.equal(f.kicker, `Event · ${EVENT_KIND_LABEL[e.kind]}`);
    assert.equal(f.title, e.title);
    assert.equal(f.description, `${fmtEventDate(e.date)}${e.end ? ` → ${fmtEventDate(e.end)}` : ''}`);
    assert.equal(f.hash, `#sel=event:${e.id}`);
    // nothing of a held-back or Baltic source, and no price
    assert.doesNotMatch(pageText(f), /PortWatch|Baltic Exchange|Wilhelmsen/i, where);
    // a link whose label names a held source is not printed, and the event page says it left it out
    for (const x of e.also ?? []) assert.equal(f.sourceLinks.some((l) => l.url === x.url), !namesHeldSource(x.label), `${where}: ${x.label}`);
    // an event names passages, routes and countries of other files: a reference that a job left dangling is a warning in the soft mode
    for (const l of f.links) dataCheck(!!{ chokepoint: chokepoints, route: routes, country: countries.map((c) => ({ id: c.c })) }[l.kind]?.some((x) => x.id === l.id), `static pages: ${where}: link to ${l.kind} ${l.id}, which is not in the data`);
  }
  assert.ok(wiki > 0 && eia > 0, 'both quoted hosts have events');
  assert.ok(credited > wiki, 'an event of the EIA is credited to Wikipedia when it cites an article of it');
  // a made registry: the Wikipedia text changes, the line says the new licence; a text that no longer states a permission leaves the page out
  const wp = eventPages.find((p) => p.f && hostOf(p.e.src) === 'en.wikipedia.org').e;
  const re = (lic) => ({ ...registry, wikipedia: { ...registry.wikipedia, licence: lic } });
  const credit = (reg) => eventFacts(wp, { sources: reg, cat })?.blocks.flatMap((b) => b.rows).find((r) => r.fact.endsWith(':credit'))?.value;
  assert.equal(credit(registry), `Text adapted from Wikipedia (${licenceShort(registry.wikipedia.licence)})`);
  assert.equal(credit(re('CC BY-SA 3.0 (adapted)')), 'Text adapted from Wikipedia (CC BY-SA 3.0)');
  assert.equal(eventFacts(wp, { sources: re('CC BY-SA 4.0 (terms to be confirmed)'), cat }), null, 'no permission, no page');
  // an event whose main source is another publisher: the credit follows a Wikipedia article among its other pages, or its own words naming Wikipedia, and nothing else
  const eiaEvent = { ...wp, src: 'https://www.eia.gov/todayinenergy/detail.php?id=1', title: 'A made event', summary: 'A made event closed the strait for two weeks.', impact: undefined, also: [] };
  const creditOf = (ev) => eventFacts(ev, ctx).blocks.flatMap((b) => b.rows).find((r) => r.fact.endsWith(':credit'))?.value;
  assert.equal(creditOf(eiaEvent), undefined, 'a text that cites no Wikipedia page has no credit');
  assert.deepEqual(eventFacts(eiaEvent, ctx).sources, ['eia-todayinenergy']);
  const viaAlso = { ...eiaEvent, also: [{ label: 'The strait, an article', url: 'https://en.wikipedia.org/wiki/Strait' }] };
  assert.equal(creditOf(viaAlso), `Text adapted from Wikipedia (${licenceShort(registry.wikipedia.licence)})`, 'an article of Wikipedia among the other pages');
  assert.deepEqual(eventFacts(viaAlso, ctx).sources, ['eia-todayinenergy', 'wikipedia'], 'and the closing line names its licence');
  assert.match(dataLine(eventFacts(viaAlso, ctx).sources, registry), /CC BY-SA 4\.0/);
  assert.equal(creditOf({ ...eiaEvent, summary: 'According to Wikipedia, the strait closed for two weeks.' }), `Text adapted from Wikipedia (${licenceShort(registry.wikipedia.licence)})`, 'a text that names Wikipedia');
  assert.equal(creditOf({ ...eiaEvent, impact: 'Wikipedia also cites a price war.' }), `Text adapted from Wikipedia (${licenceShort(registry.wikipedia.licence)})`, 'an impact that names Wikipedia');
  assert.equal(creditOf({ ...eiaEvent, also: [{ label: 'An article', url: 'https://en.wikipedia.org.example.com/wiki/Strait' }, { label: 'A page', url: 'https://example.org/Wikipedia' }] }), undefined, 'a host that only resembles it is not Wikipedia');
  // an event page says it prints the date of its check only when it does
  const noCheck = eventFacts({ ...wp, summary: 'The canal closed in 2021. More follows.', checked: undefined }, ctx);
  assert.doesNotMatch(noCheck.meta, /checked/, 'no checked row, no claim of a date');
  assert.ok(!noCheck.blocks.flatMap((b) => b.rows).some((r) => r.fact.endsWith(':checked')));
  const withCheck = eventFacts({ ...wp, summary: 'The canal closed in 2021. More follows.', checked: '2026-11-23' }, ctx);
  assert.match(withCheck.meta, /with its source and the date it was checked\.$/);
  // an event of another host, one with no summary and one whose summary names the Baltic Exchange have no page
  assert.equal(eventFacts({ ...wp, src: 'https://www.whitehouse.gov/briefing-room/x' }, ctx), null);
  assert.equal(eventFacts({ ...wp, src: 'https://en.wikipedia.org.example.com/wiki/x' }, ctx), null);
  assert.equal(eventFacts({ ...wp, summary: '' }, ctx), null);
  assert.equal(eventFacts({ ...wp, summary: 'The Baltic Exchange index fell.' }, ctx), null);
  assert.equal(eventFacts({ ...wp, title: 'T'.repeat(81) }, ctx), null);
  // the sources of the page are those of the text, and an address that is not a web address is not linked
  const odd = eventFacts({ ...wp, also: [{ label: 'x', url: 'javascript:alert(1)' }, { label: 'y', url: 'https://example.org/a' }] }, ctx);
  assert.deepEqual(odd.sourceLinks.map((l) => l.url), [wp.src, 'https://example.org/a']);
  const held = eventFacts({ ...wp, also: [{ label: 'IMF PortWatch, Red Sea transit calls', url: 'https://portwatch.imf.org/x' }] }, ctx);
  assert.deepEqual(held.sourceLinks.map((l) => l.url), [wp.src]);
  assert.ok(held.left.some((l) => l.what.endsWith(':also') && l.why === 'names a source the rule leaves out'));
});

test('the lists hold exactly the pages given, grouped by vessel class in the order of the class list for the routes and newest first for the events; a list with no page is not made', () => {
  const given = routePages.filter((p) => p.f).map((p) => ({ id: p.r.id, name: p.f.title, vclass: p.r.vclass }));
  const rl = routesList(given, vessels);
  assert.equal(rl.title, 'Routes');
  assert.equal(rl.groups.flatMap((g) => g.items).length, given.length);
  assert.deepEqual(rl.groups.flatMap((g) => g.items.map((i) => i.id)).sort(), given.map((g) => g.id).sort());
  assert.ok(rl.groups.every((g) => g.items.every((i) => i.kind === 'route' && !i.note)));
  const order = vessels.map((v) => v.name).filter((n) => rl.groups.some((g) => g.heading === n));
  assert.deepEqual(rl.groups.map((g) => g.heading).filter((h) => order.includes(h)), order, 'the order of the class list');
  assert.equal(rl.groups.at(-1).heading, 'Container ship', 'a class the list does not hold comes last');
  for (const g of rl.groups) for (const i of g.items) assert.equal(given.find((x) => x.id === i.id).vclass, vessels.find((v) => v.name === g.heading)?.id ?? 'container', `${i.id} is in the group of its class`);
  // a route whose page is missing is not in the list
  assert.ok(!routesList(given.filter((g) => g.id !== 'C3'), vessels).groups.some((g) => g.items.some((i) => i.id === 'C3')));
  assert.equal(routesList([], vessels), null);
  const given2 = eventPages.filter((p) => p.f).map((p) => ({ id: p.e.id, name: p.f.title, kind: p.e.kind, date: p.e.date }));
  const el = eventsList(given2);
  const items = el.groups.flatMap((g) => g.items);
  assert.equal(items.length, given2.length);
  for (let i = 1; i < items.length; i++) assert.ok(given2.find((g) => g.id === items[i - 1].id).date >= given2.find((g) => g.id === items[i].id).date, `newest first at ${items[i].id}`);
  assert.ok(items.every((i) => i.kind === 'event' && /^(Conflict|Canal|Weather|Policy|Accident|Market|Infrastructure) · /.test(i.note)));
  assert.equal(items[0].note, `${EVENT_KIND_LABEL[given2.find((g) => g.id === items[0].id).kind]} · ${fmtEventDate(given2.find((g) => g.id === items[0].id).date)}`);
  assert.equal(eventsList([]), null);
  for (const l of [rl, el]) {
    assert.ok(l.meta.length >= 50 && l.meta.length <= 200, `${l.title}: ${l.meta.length} characters`);
    assert.doesNotMatch(l.meta, /\d/);
    assert.match(l.meta, /\.$/);
  }
});

test('every route and event page has a description of 50 to 200 characters that starts with its title, ends in a full sentence and holds no digit beyond its title', () => {
  const bad = [];
  let n = 0;
  for (const [kind, list] of [['route', routePages], ['event', eventPages]])
    for (const p of list) {
      const f = p.f;
      if (!f) continue;
      n++;
      const where = `${kind} ${p.r?.id ?? p.e.id}`;
      if (!(f.meta.length >= 50 && f.meta.length <= 200)) bad.push(`${where}: ${f.meta.length} characters`);
      assert.ok(f.meta.startsWith(f.title), `${where}: ${f.meta}`);
      assert.match(f.meta, /[.!?]$/, `${where} ends in the middle of a sentence`);
      assert.doesNotMatch(f.meta.slice(f.title.length), /\d/, `${where} prints a number in its description: ${f.meta}`);
      assert.doesNotMatch(f.meta, /…|\.\.\./, `${where}: cut`);
    }
  assert.ok(n > 100);
  dataCheck(bad.length === 0, `static pages: a description out of bounds: ${bad.join('; ')}`);
});

test('metaDescription of a route and of an event: the sentence of the page, else labels; the bounds hold for every name up to 80 characters and every label', () => {
  const m = (kind, p) => metaDescription(kind, p);
  assert.equal(m('route', { name: 'C3 · Tubarao – Qingdao', label: 'Baltic benchmark, Dry bulk', text: 'Capesize route carrying iron ore from Brazil to China.' }), 'C3 · Tubarao – Qingdao: Capesize route carrying iron ore from Brazil to China.');
  assert.equal(m('route', { name: 'Tin route', label: 'Heavy-traffic route', text: 'A route with a 2024 number in its sentence, too.', blocks: ['ports', 'corridor figures'] }), 'Tin route: Heavy-traffic route; regions, ports, vessel class and cargoes; corridor figures with sources and years.');
  assert.equal(m('route', { name: 'Tin route', label: 'Heavy-traffic route', text: null, blocks: ['ports'] }), 'Tin route: Heavy-traffic route; regions, ports, vessel class and cargoes.');
  assert.equal(m('route', { name: 'Tin route', label: 'Heavy-traffic route', text: null }), 'Tin route: Heavy-traffic route; regions, vessel class and cargoes.', 'a route whose ends have no port is not said to have ports');
  assert.equal(m('event', { name: 'Canal closed', label: 'Canal', text: 'The canal closed for two weeks after a ship ran aground in the channel.', blocks: ['what happened', 'impact'] }), 'Canal closed: The canal closed for two weeks after a ship ran aground in the channel.');
  assert.equal(m('event', { name: 'Canal closed', label: 'Canal', text: 'The canal closed in 2021. More follows.', blocks: ['what happened', 'impact'] }), 'Canal closed: Canal event; what happened and impact with its source and the date it was checked.');
  const routeLabels = ['Atlas corridor, Dry bulk', 'Atlas corridor, Tankers', 'Atlas corridor, Gas carriers', 'Atlas corridor, Container', 'Baltic benchmark, Dry bulk', 'Baltic benchmark, Gas carriers', 'Heavy-traffic route'];
  for (const blocks of [undefined, [], ['corridor figures'], ['ports'], ['ports', 'corridor figures']])
    for (const label of routeLabels)
      for (let n = 1; n <= 80; n++) {
        const s = m('route', { name: 'N'.repeat(n), label, text: null, blocks });
        assert.ok(s && s.length >= 50 && s.length <= 200, `route ${label} ${n} ${JSON.stringify(blocks)}: ${s?.length}`);
        assert.match(s, /\.$/);
      }
  for (const checked of [true, false])
    for (const blocks of [undefined, ['what happened'], ['what happened', 'impact']])
      for (const label of Object.values(EVENT_KIND_LABEL))
        for (let n = 1; n <= 80; n++) {
          const s = m('event', { name: 'N'.repeat(n), label, text: null, blocks, checked });
          assert.ok(s && s.length >= 50 && s.length <= 200, `event ${label} ${n} ${JSON.stringify(blocks)}: ${s?.length}`);
          assert.match(s, /\.$/);
          assert.equal(/date it was checked/.test(s), checked, `the words say a date is printed only when it is: ${s}`);
        }
  for (const kind of ['route', 'event']) assert.equal(m(kind, { name: 'N'.repeat(81), label: 'Canal', text: 'A fine sentence of text.' }), null, `${kind}: 81 characters`);
});

test('the Baltic Exchange is named by "Baltic"; the sea of that name, and the region "Baltic (loading)" of a generated corridor, are not', () => {
  assert.equal(namesHeldSource('The Baltic Exchange route on this trade, TD24'), true);
  assert.equal(namesHeldSource('Baltic standard vessel moved from 180,000 to 182,000 dwt'), true);
  assert.equal(namesHeldSource('Baltic Dry Index hit a record'), true);
  assert.equal(namesHeldSource('pairs whose typical ports lie in Baltic (loading) and East coast South America (discharge)'), false);
  assert.equal(namesHeldSource('lie in East coast South America (loading) and the Baltic (discharge), 2024'), false);
  assert.equal(namesHeldSource('Ports of the Baltic Sea'), false);
  assert.equal(namesHeldSource('no zone-to-zone corridor from Baltic already holds'), false);
  assert.equal(namesHeldSource('The Baltic Sea and the Baltic Exchange'), true, 'one occurrence of the Exchange is enough');
});

test('every figure of a route or event page that the generator will print is a figure of the data: the rows of every route page resolve in routes.json, those of an event page in events.json', () => {
  let n = 0;
  for (const { r, f } of routePages) {
    if (!f) continue;
    for (const row of f.blocks.flatMap((b) => b.rows)) {
      const rest = row.fact.split(':').slice(2).join(':');
      assert.ok(row.fact.startsWith(`route:${r.id}:`), row.fact);
      // the ports are joined as the app's route page joins them: a comma and a space
      if (rest === 'from' || rest === 'to') {
        const end = r[rest];
        assert.equal(row.value, end.ports.length ? `${end.region} · ${end.ports.join(', ')}` : end.region, row.fact);
        n++;
      }
      if (row.kind === 'fig') {
        const at = rest === 'shareCommodity' ? r.shareCommodity : rest === 'shareClass' ? r.shareClass : /^shares\.(\d+)\.f$/.test(rest) ? r.shares[Number(/(\d+)/.exec(rest)[1])].f : { ...r.history[Number(/(\d+)/.exec(rest)[1])], u: r.historyUnit, s: r.historySrc };
        assert.equal(row.value, fig(at.u !== undefined && at.y !== undefined && at.s !== undefined ? at : at), row.fact);
        assert.ok(row.fig.y != null, row.fact);
        n++;
      }
    }
  }
  assert.ok(n > 300, 'figures were checked');
});

test('the check helper fails on a data problem, or prints a warning line when asked to', () => {
  assert.equal(dataCheck(true, 'fine'), true);
  if (warnOnly) {
    const log = console.log;
    const out = [];
    console.log = (x) => out.push(x);
    try {
      assert.equal(dataCheck(false, 'a page lost'), false);
    } finally {
      console.log = log;
    }
    assert.deepEqual(out, ['::warning::a page lost']);
  } else {
    assert.throws(() => dataCheck(false, 'a page lost'), (e) => e.name === 'AssertionError' && e.message === 'a page lost');
  }
});

// ---------------------------------------------------------------- countries

const profiles = Object.fromEntries(countries.map((c) => [c.c, J(`countries/profiles/${c.c}.json`)]));
const commodityFiles = Object.fromEntries(index.map((c) => [c.id, commodityFile(c.id)]));
const cctx = { sources: registry, cat, commodities: commodityFiles };
const countryPages = countries.map((c) => ({ c, f: countryFacts(c, profiles[c.c], cctx) }));
const COUNTRY_LISTS = [['exports', 'Exports'], ['imports', 'Imports'], ['production', 'Production, share of world']];
const WORDS = { exports: 'exports', imports: 'imports', production: 'production' };
/** The ids the rule holds back now, said without the constant that holds them (emptying it is then seen): PortWatch always, a US id until the registry quotes the page it read and the date. */
const heldNow = (id) => id.startsWith('portwatch') || (US_IDS.includes(id) && !US_RULES[id](registry[id].licence));
/** A line of a profile that the rule lets through: its source is in the registry with a permission, is not link-only, is not held back; it has a year and a finite value. */
const lineOk = (e) => !!registry[e.s] && licenceAllows(registry[e.s].licence) && !isLinkOnly(registry[e.s]) && !heldNow(e.s) && e.y != null && e.y !== '' && Number.isFinite(e.v);
/** An atlas line of a list that the notes of its commodity's own table say was made from USGS or USDA figures. */
const derivedFromHeld = (e, list, held = heldNow) => {
  const names = new RegExp(['usgs-mcs', 'usda-psd'].filter((id) => held(id)).map((id) => (id === 'usgs-mcs' ? 'USGS' : 'USDA')).join('|') || '(?!)');
  return e.s === 'atlas' && !!commodityFiles[e.k] && pageTables(commodityFiles[e.k], e.k).kinds[list].some((t) => t.data.s === 'atlas' && names.test(t.data.n ?? '') && (!t.data.basis || !e.basis || t.data.basis === e.basis));
};
const passes = (e, list) => lineOk(e) && !derivedFromHeld(e, list);
const blockRows = (f, heading) => f.blocks.find((b) => b.heading === heading)?.rows ?? [];
const indexOfFact = (fact) => Number(fact.split('.').pop());

test('country pages: a page for every country of the index whose profile has a line among the first five of a list that passes the rule, computed from the data; the others are listed with the reason', () => {
  const wanted = (c) => {
    const p = profiles[c.c];
    return !!p && !p.none && COUNTRY_LISTS.some(([l]) => (p[l] ?? []).slice(0, 5).some((e) => passes(e, l))) && c.name.length <= 80;
  };
  const written = [];
  const left = [];
  for (const { c, f } of countryPages) {
    assert.equal(!!f, wanted(c), `${c.c}: a page exactly when the first five lines of its lists hold a printable line`);
    if (f) written.push(c.c);
    else left.push(`${c.c} (${countryWhy(c, profiles[c.c], cctx).code}: ${countryWhy(c, profiles[c.c], cctx).reason})`);
  }
  console.log(`country pages written: ${written.length} of ${countries.length} entries of the index`);
  console.log(`country pages not written: ${left.join('; ')}`);
  for (const { c, f } of countryPages) if (f) assert.ok(f.title === c.name && f.kicker === `Country · ${c.region}` && f.meta && f.hash === `#sel=country:${c.c}` && f.description === '', c.c);
  assert.ok(written.length > 0);
});

test('every printed line of a country page is the profile line found by the path of its fact: value, unit, share, source, year and name; its source passes the rule and a block has its own heading', () => {
  let n = 0;
  for (const { c, f } of countryPages) {
    if (!f) continue;
    // before the lists, the note on the cargoes that customs data probably count twice, for a country that has one
    const note = profiles[c.c].twice ? ['Figures probably counted twice'] : [];
    const lists = f.blocks.slice(note.length);
    assert.deepEqual(f.blocks.slice(0, note.length).map((b) => b.heading), note, c.c);
    assert.ok(lists.length > 0 && lists.every((b) => COUNTRY_LISTS.some(([, h]) => h === b.heading)), `${c.c}: the other blocks are the three lists`);
    assert.deepEqual(lists.map((b) => b.heading), COUNTRY_LISTS.map(([, h]) => h).filter((h) => lists.some((b) => b.heading === h)), `${c.c}: exports, imports, production, in that order`);
    for (const b of lists) {
      const [list] = COUNTRY_LISTS.find(([, h]) => h === b.heading);
      const lines = b.rows.filter((r) => !r.fact.endsWith('.more'));
      assert.ok(lines.length > 0 && lines.length <= 5, `${c.c} ${list}: one to five lines`);
      for (const r of lines) {
        const m = new RegExp(`^country:${c.c}:${list}\\.(\\d+)$`).exec(r.fact);
        assert.ok(m, r.fact);
        const e = profiles[c.c][list][Number(m[1])];
        assert.equal(r.label, e.label ?? index.find((x) => x.id === e.k)?.name ?? e.k, `${r.fact}: the name`);
        assert.deepEqual(r.to, index.some((x) => x.id === e.k) ? { kind: 'commodity', id: e.k } : undefined, `${r.fact}: a link to the commodity when the catalogue has it`);
        if (r.fig) {
          assert.deepEqual({ v: r.fig.v, u: r.fig.u, y: r.fig.y, s: r.fig.s }, { v: e.v, u: e.u, y: e.y, s: e.s }, r.fact);
          assert.equal(r.value, `${e.est ? fmtEst(e.v, true) : fmt(e.v)} ${e.u}`, `${r.fact}: the value as the app prints it`);
          assert.equal(r.source, factSource({ s: e.s, y: e.y }, registry), `${r.fact}: publisher and year as the file gives them`);
          assert.ok(r.note.startsWith(`${pct(e.share, e.v > 0)} of world`), `${r.fact}: the share the app prints`);
          assert.equal(r.kind, 'row');
          assert.deepEqual(r.refs, [{ s: e.s, y: e.y }]);
          assert.ok(passes(e, list), `${r.fact} rests on ${e.s}, which the rule leaves out`);
          assert.ok(printable(registry[r.refs[0].s]) && !heldNow(r.refs[0].s), r.fact);
          n++;
        } else {
          // a line the rule leaves out: its name and the statement, nothing of its figure
          assert.ok(!passes(e, list), `${r.fact}: a line that passes the rule is printed with its figure`);
          assert.equal(r.value, NOT_REPRINTED, r.fact);
          assert.equal(r.source, '', r.fact);
          assert.equal(r.note, undefined, r.fact);
          assert.equal(r.kind, 'text');
          assert.deepEqual(r.refs, [], `${r.fact}: it credits no source`);
        }
      }
    }
  }
  assert.ok(n > 100, 'lines were checked');
});

test('a block holds the first five lines of the profile\'s own list in the application\'s order: a line the rule leaves out keeps its place and is printed by its name, and a list that goes on ends with the number of lines the application holds', () => {
  let named = 0;
  let more = 0;
  for (const { c, f } of countryPages) {
    if (!f) continue;
    for (const [list, heading] of COUNTRY_LISTS) {
      const lines = profiles[c.c][list] ?? [];
      const rows = blockRows(f, heading);
      const got = rows.filter((r) => !r.fact.endsWith('.more')).map((r) => indexOfFact(r.fact));
      assert.deepEqual(got, lines.slice(0, 5).map((_, i) => i), `${c.c} ${list}: the first five lines, none skipped, in the file's order (the application's)`);
      // the lines the rule leaves out are those that print their name only, and each is recorded with its source
      const out = lines.slice(0, 5).map((e, i) => [e, i]).filter(([e]) => !passes(e, list)).map(([, i]) => i);
      assert.deepEqual(rows.filter((r) => !r.fig && !r.fact.endsWith('.more')).map((r) => indexOfFact(r.fact)), out, `${c.c} ${list}: the names alone`);
      const recorded = f.left.filter((l) => new RegExp(`^country:${c.c}:${list}\\.\\d+$`).test(l.what));
      assert.deepEqual(recorded.map((l) => indexOfFact(l.what)).sort((a, b) => a - b), out, `${c.c} ${list}: the lines left out are recorded`);
      for (const l of recorded) {
        assert.equal(l.s, lines[indexOfFact(l.what)].s, l.what);
        assert.ok(l.why && l.kind === 'country' && l.n === 1, l.what);
      }
      named += out.length;
      // the closing line: only when the list holds more than the page prints, and it gives the number of lines the application holds
      const last = rows.at(-1);
      if (lines.length > 5) {
        more++;
        assert.equal(last.fact, `country:${c.c}:${list}.more`);
        assert.equal(last.value, `The list goes on in the application: it holds ${lines.length} lines there.`);
        assert.equal(last.inApp, 'the application');
        assert.deepEqual([last.label, last.source, last.kind, last.refs], ['', '', 'text', []]);
        assert.equal(rows.length, 6, `${c.c} ${list}`);
      } else assert.ok(!rows.some((r) => r.fact.endsWith('.more')), `${c.c} ${list}: a list of ${lines.length} lines goes on nowhere`);
    }
  }
  assert.ok(named > 100 && more > 100, `names alone ${named}, lists that go on ${more}`);
});

test('every line the atlas estimated prints its own note on a country page: the method and the inputs, as the app prints them under the line', () => {
  let n = 0;
  for (const { c, f } of countryPages) {
    if (!f) continue;
    for (const [list, heading] of COUNTRY_LISTS) {
      for (const r of blockRows(f, heading).filter((x) => x.fig)) {
        const e = profiles[c.c][list][indexOfFact(r.fact)];
        if (!e.est) continue;
        n++;
        if (e.n) assert.ok(r.note.includes(e.n.replace(/[,;]? see the notes of the page(?=[).;,]|$)/i, '')), `${r.fact}: the line's own note is printed`);
        assert.ok(!/see the notes of the page/.test(r.note), `${r.fact}: no pointer to a section the page does not have`);
        assert.ok(!namesHeldSource(r.note), `${r.fact}: the note names no held-back source`);
        assert.equal((r.note.match(/Atlas estimate/g) ?? []).length >= 1, true, `${r.fact}: the mark`);
      }
    }
  }
  assert.ok(n > 50, `${n} estimated lines were checked`);
  // an atlas line that is no estimate and no conversion carries the word of the app's source line
  for (const { c, f } of countryPages) for (const [list, heading] of COUNTRY_LISTS) for (const r of blockRows(f ?? { blocks: [] }, heading).filter((x) => x.fig?.s === 'atlas')) assert.match(r.note, /Atlas (estimate|conversion)/, `${c.c} ${r.fact}`);
});

test('no figure, share, year or publisher of a line the rule leaves out is on a country page', () => {
  let n = 0;
  for (const { c, f } of countryPages) {
    if (!f) continue;
    for (const [list] of COUNTRY_LISTS) {
      for (const [i, e] of (profiles[c.c][list] ?? []).slice(0, 5).entries()) {
        if (passes(e, list)) continue;
        const row = blockRows(f, COUNTRY_LISTS.find(([l]) => l === list)[1]).find((r) => r.fact === `country:${c.c}:${list}.${i}`);
        assert.ok(row && !row.fig && row.value === NOT_REPRINTED && !row.source && !row.note && !row.refs.length, `${c.c} ${list}.${i}`);
        const publisher = registry[e.s]?.publisher;
        if (publisher) assert.ok(!f.blocks.flatMap((b) => b.rows).some((r) => r.fact === row.fact && `${r.value} ${r.source}`.includes(publisher)), `${row.fact}: the publisher`);
        n++;
      }
    }
  }
  assert.ok(n > 100, `${n} lines kept by their name were checked`);
});

test('no figure of a held-back, failing or Baltic source is on a country page; the lines kept by their name are counted by source (printed as a table), and what lifting the US ids would restore', () => {
  const inFile = {};
  const dropped = {};
  const printed = {};
  const bump = (o, k) => (o[k] = (o[k] ?? 0) + 1);
  for (const { c, f } of countryPages) {
    const p = profiles[c.c];
    if (p.none) continue;
    for (const [list] of COUNTRY_LISTS) for (const e of p[list] ?? []) bump(inFile, e.s);
    if (!f) continue;
    for (const r of f.blocks.flatMap((b) => b.rows)) {
      for (const ref of r.refs) {
        assert.ok(!heldNow(ref.s) && !/^baltic|^portwatch|^wna$/.test(ref.s) && printable(registry[ref.s]), `${c.c} ${r.fact}: ${ref.s}`);
        if (r.fig) bump(printed, ref.s); // the note on the cargoes counted twice is no line of a list
      }
    }
    for (const l of f.left) bump(dropped, `${l.s ?? '(no source)'} | ${l.why}`);
  }
  console.log('lines of the profiles of countries with data, by source: ' + Object.entries(inFile).sort().map(([k, v]) => `${k} ${v}`).join(', '));
  console.log('lines printed on country pages, by source: ' + Object.entries(printed).sort().map(([k, v]) => `${k} ${v}`).join(', '));
  console.log('lines kept by their name (their figure is not printed), by source | reason:');
  for (const [k, v] of Object.entries(dropped).sort((a, b) => b[1] - a[1])) console.log(`  ${k.padEnd(48)} ${String(v).padStart(5)}`);
  // what question 5 would restore: the same selection run again with the US ids not held, written here from the data and the registry alone: of the first five lines of each list, those that pass
  const select = (p, list, held) =>
    (p[list] ?? []).slice(0, 5).map((e, i) => [e, i]).filter(([e]) => !!registry[e.s] && licenceAllows(registry[e.s].licence) && !isLinkOnly(registry[e.s]) && !held(e.s) && e.y != null && e.y !== '' && Number.isFinite(e.v) && !(e.s === 'atlas' && derivedFromHeld(e, list, held)));
  const sums = (held) => {
    let lines = 0;
    let pages = 0;
    const at = new Map();
    for (const c of countries) {
      const p = profiles[c.c];
      if (p.none) continue;
      const k = COUNTRY_LISTS.map(([l]) => select(p, l, held).map(([e, i]) => [`${c.c}:${l}.${i}`, e.s]));
      lines += k.reduce((a, x) => a + x.length, 0);
      if (k.some((x) => x.length)) pages++;
      for (const x of k) for (const [key, src] of x) at.set(key, src);
    }
    return { lines, pages, at };
  };
  // the lines a scenario prints that the pages do not print now, by source: what lifting the ids would put back on the pages (the lines it displaces are not counted)
  const added = (more, base) => {
    const by = {};
    for (const [key, src] of more.at) if (!base.at.has(key)) bump(by, src);
    return Object.entries(by).sort().map(([k, v]) => `${k} ${v}`).join(', ') || 'none';
  };
  const now = sums(heldNow);
  const usda = sums((id) => heldNow(id) && id !== 'usda-psd');
  console.log(`printed lines: ${now.lines} on ${now.pages} pages now; ${usda.lines} on ${usda.pages} pages if usda-psd were not held`);
  console.log(`  lines that would be added by lifting usda-psd: ${added(usda, now)}`);
  assert.equal(now.lines, Object.values(printed).reduce((a, v) => a + v, 0), 'the selection written here prints the lines the page code prints');
  assert.ok(usda.lines >= now.lines && usda.pages >= now.pages);
});

test('a profile that says "none" has no page, a country of the index without a profile has none, and the aggregate of the EU, a profile with no entry in the index, is not written', () => {
  for (const { c, f } of countryPages) {
    const p = profiles[c.c];
    if (p.none) {
      assert.equal(f, null, `${c.c}: none`);
      assert.equal(countryWhy(c, p, cctx).code, 'no-description');
    }
  }
  assert.ok(countries.some((c) => profiles[c.c].none), 'the data hold a profile with none');
  assert.equal(countryFacts(countries[0], null, cctx), null);
  assert.equal(countryWhy(countries[0], null, cctx).code, 'unreadable');
  assert.equal(countryFacts(countries[0], undefined, cctx), null);
  assert.ok(!countries.some((c) => c.c === 'EU27'), 'EU27 is not in the index');
  if (fs.existsSync(path.join(root, 'data/countries/profiles/EU27.json'))) assert.ok(!countryPages.some((x) => x.c.c === 'EU27'), 'its profile is not read');
  // a profile with no line of the three lists
  const empty = { c: 'ZZZ', exports: [], imports: [], production: [] };
  assert.equal(countryFacts({ c: 'ZZZ', name: 'Zedland', region: 'Nowhere' }, empty, cctx), null);
  assert.equal(countryWhy({ c: 'ZZZ', name: 'Zedland', region: 'Nowhere' }, empty, cctx).code, 'no-description');
});

test('a country page on made profiles: a line the rule leaves out keeps its place and its name, a list that goes on says so with its count, a page with no printable figure is not written, and the reason is told', () => {
  const held = HELD_BACK[0];
  const reg = {
    ok: { id: 'ok', publisher: 'Ok Agency', licence: 'CC BY 4.0' },
    [held]: { id: held, publisher: 'Held Agency', licence: 'Public domain (US Government)' },
    linked: { id: 'linked', publisher: 'Linked', licence: 'CC BY 4.0', use: `a publisher the atlas only links to: ${LINK_ONLY_MARK}` },
    maybe: { id: 'maybe', publisher: 'Maybe', licence: 'CC BY 4.0 (terms to be confirmed)' },
    atlas: { id: 'atlas', publisher: 'The Atlas', licence: 'CC BY 4.0' },
  };
  const names = [{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }];
  const L = (k, s, o = {}) => ({ k, v: 1.5, u: 'Mt', share: 0.05, rank: 1, y: 2024, s, ...o });
  const entry = { c: 'ZZZ', name: 'Zedland', region: 'Nowhere' };
  const ctx = { sources: reg, cat: { commodities: names } };
  const facts = (profile, c = ctx) => countryFacts(entry, { c: 'ZZZ', exports: [], imports: [], production: [], ...profile }, c);
  const GOES = (n) => `The list goes on in the application: it holds ${n} lines there.`;
  // the first line held back: it keeps its place, by its name, with no value, share, year or publisher; the others are printed as before
  let f = facts({ exports: [L('a', held, { v: 99.5, share: 0.333, y: 2031 }), L('b', 'ok', { v: 9 }), L('z', 'ok', { v: 8 })] });
  const ex = blockRows(f, 'Exports');
  assert.deepEqual(ex.map((r) => r.fact), ['country:ZZZ:exports.0', 'country:ZZZ:exports.1', 'country:ZZZ:exports.2']);
  assert.deepEqual([ex[0].label, ex[0].value, ex[0].source, ex[0].note, ex[0].kind, ex[0].fig, ex[0].refs], ['Alpha', 'Figure not reprinted on this page', '', undefined, 'text', undefined, []]);
  assert.deepEqual(ex[0].to, { kind: 'commodity', id: 'a' }, 'the name is a link to the commodity page when there is one');
  assert.doesNotMatch(JSON.stringify(ex[0]), /99|0\.333|33|2031|Held Agency/, 'nothing of the held figure');
  assert.deepEqual(ex.slice(1).map((r) => [r.label, r.value, r.source]), [['Beta', '9 Mt', 'Ok Agency · 2024'], ['z', '8 Mt', 'Ok Agency · 2024']]);
  assert.deepEqual(f.left.map((l) => [l.what, l.why, l.s, l.n]), [['country:ZZZ:exports.0', 'held back', held, 1]], 'the line is recorded');
  assert.deepEqual(f.sources, ['ok'], 'the closing line credits only what is printed');
  assert.equal(f.blocks.length, 1, 'a block with no line is absent');
  assert.equal(f.meta, 'Zedland: Nowhere; lines of exports, figures with sources and years, in the order of the atlas\'s country page.');
  // exactly five lines: no closing line; six: the sixth is not printed and the block ends with the count
  f = facts({ imports: Array.from({ length: 5 }, (_, i) => L('a', 'ok', { v: 100 - i })) });
  assert.deepEqual(blockRows(f, 'Imports').map((r) => r.fact), Array.from({ length: 5 }, (_, i) => `country:ZZZ:imports.${i}`), 'exactly five lines print five lines and no closing line');
  f = facts({ imports: Array.from({ length: 6 }, (_, i) => L('a', 'ok', { v: 100 - i })) });
  assert.deepEqual(blockRows(f, 'Imports').map((r) => r.fact), [...Array.from({ length: 5 }, (_, i) => `country:ZZZ:imports.${i}`), 'country:ZZZ:imports.more']);
  assert.equal(blockRows(f, 'Imports').at(-1).value, GOES(6));
  assert.equal(blockRows(f, 'Imports').at(-1).inApp, 'the application');
  // more than five lines, the first five held back and a printable sixth: the sixth is not pulled up; five names stand and the page, with no figure, is not written
  const heldFirst = { exports: [...Array.from({ length: 5 }, () => L('a', held)), L('a', 'ok', { v: 10 }), L('b', 'ok', { v: 9 }), L('z', 'ok', { v: 8 })] };
  assert.equal(facts(heldFirst), null);
  assert.equal(countryWhy(entry, { c: 'ZZZ', exports: [], imports: [], production: [], ...heldFirst }, ctx).code, 'rule');
  // the same profile with a printable figure in another list: the page holds the five names and the closing line of the exports, the figure of the other list
  f = facts({ ...heldFirst, production: [L('b', 'ok')] });
  assert.deepEqual(blockRows(f, 'Exports').map((r) => [r.fact, r.value]), [...Array.from({ length: 5 }, (_, i) => [`country:ZZZ:exports.${i}`, NOT_REPRINTED]), ['country:ZZZ:exports.more', GOES(8)]]);
  assert.deepEqual(blockRows(f, 'Production, share of world').map((r) => r.value), ['1.5 Mt']);
  assert.deepEqual(f.left.map((l) => l.what), Array.from({ length: 5 }, (_, i) => `country:ZZZ:exports.${i}`));
  assert.match(f.meta, /lines of exports and production/);
  // a source that fails the rule for another reason keeps its place the same way; a line with no year or no value too
  f = facts({ production: [L('a', 'linked'), L('a', 'nobody'), L('a', 'maybe'), L('a', 'ok', { y: undefined }), L('a', 'ok', { v: NaN }), L('b', 'ok', { y: '2026/27', v: 0.049 })] });
  assert.equal(f, null, 'five lines that fail the rule and a printable sixth: the sixth is not pulled up, and a page of names alone is not written');
  f = facts({ production: [L('a', 'linked'), L('a', 'nobody'), L('a', 'maybe'), L('a', 'ok', { y: undefined }), L('b', 'ok', { y: '2026/27', v: 0.049 }), L('a', 'ok', { v: NaN })] });
  assert.deepEqual(f.left.map((l) => l.why), ['link only', 'unknown source', 'no permission', 'no year']);
  assert.deepEqual(blockRows(f, 'Production, share of world').map((r) => [r.value, r.source]), [[NOT_REPRINTED, ''], [NOT_REPRINTED, ''], [NOT_REPRINTED, ''], [NOT_REPRINTED, ''], ['0.049 Mt', 'Ok Agency · 2026/27'], [GOES(6), '']], 'a market year is printed as the file gives it');
  assert.equal(facts({ production: [L('a', 'linked'), L('a', 'nobody'), L('a', 'maybe'), L('a', 'ok', { y: undefined }), L('a', 'ok', { v: NaN })] }), null);
  // none printable: no page, and the reason
  const none = { exports: [L('a', held), L('b', 'linked')], production: [L('a', 'maybe')] };
  assert.equal(facts(none), null);
  assert.equal(countryWhy(entry, { c: 'ZZZ', exports: [], imports: [], production: [], ...none }, ctx).code, 'rule');
  const noYear = { exports: [L('a', 'ok', { y: undefined })] };
  assert.equal(facts(noYear), null);
  assert.equal(countryWhy(entry, { c: 'ZZZ', exports: [], imports: [], production: [], ...noYear }, ctx).code, 'missing-field');
  // a name too long for a description, a profile that says none
  assert.equal(countryFacts({ ...entry, name: 'N'.repeat(81) }, { c: 'ZZZ', exports: [L('a', 'ok')], imports: [], production: [] }, ctx), null);
  assert.equal(countryWhy({ ...entry, name: 'N'.repeat(81) }, { c: 'ZZZ', exports: [L('a', 'ok')], imports: [], production: [] }, ctx).code, 'bounds');
  assert.equal(facts({ none: 'a territory', exports: [L('a', 'ok')] }), null);
  // an estimate of the atlas: two significant digits and the mark, once; a share that rounds to nothing says "<0.1%"; the scope of a table and what the tonnage measures follow
  f = facts({ exports: [L('a', 'atlas', { v: 91.371, est: true, share: 0.0004, basis: 'fine-metal equivalent' }), L('b', 'atlas', { est: true, basis: 'fine-metal equivalent (Atlas estimate)' }), L('a', 'ok', { scope: 'EU member states', basis: 'gross weight', share: 0 })] });
  const [r0, r1, r2] = blockRows(f, 'Exports');
  assert.equal(r0.value, '91 Mt', 'an estimate is printed to two significant digits');
  assert.equal(r0.note, `${pct(0.0004, true)} of world · fine-metal equivalent · Atlas estimate`);
  assert.equal(r1.note, `${pct(0.05, true)} of world · fine-metal equivalent (Atlas estimate)`, 'the mark is not said twice');
  assert.equal(r2.note, '<0.1% of world · EU member states table · gross weight');
  // the method of an estimate is the line's own note, as the app prints it under the line; the mark is not said twice when the note begins with it
  f = facts({ imports: [L('a', 'atlas', { est: true, basis: 'fine-metal equivalent', n: 'customs gross weight 5.35 t' }), L('b', 'atlas', { est: true, n: 'Atlas estimate: 92% of this tonnage is estimated from the volume in the exporter\'s own statistics.' }), L('a', 'ok', { n: 'A note of a line that is no estimate.' })] });
  const [m0, m1, m2] = blockRows(f, 'Imports');
  assert.equal(m0.note, `${pct(0.05, true)} of world · fine-metal equivalent · Atlas estimate. customs gross weight 5.35 t`);
  assert.equal(m1.note, `${pct(0.05, true)} of world. Atlas estimate: 92% of this tonnage is estimated from the volume in the exporter's own statistics.`);
  assert.equal(m2.note, `${pct(0.05, true)} of world. A note of a line that is no estimate.`, 'the note of a line that is no estimate is printed too, as the app prints it under the line');
  // the warning of a line's table is printed after its note, as the app's `rowNote` joins them; a note that ends with a full stop is not followed by a second one
  const WARN = 'This ranks customs trade, not mine supply: countries that refine, trade or vault gold may rank high through re-exports, which the atlas does not measure.';
  f = facts({ exports: [L('a', 'ok', { warn: WARN }), L('b', 'ok', { n: 'A note of the line.', warn: WARN }), L('a', 'ok', { n: 'A note without a stop', warn: WARN }), L('b', 'atlas', { est: true, n: 'customs gross weight 5.35 t', warn: WARN }), L('a', 'ok', { n: 'Only a note' })] });
  const [w0, w1, w2, w3, w4] = blockRows(f, 'Exports').map((r) => r.note);
  assert.equal(w0, `${pct(0.05, true)} of world. ${WARN}`, 'a warning');
  assert.equal(w1, `${pct(0.05, true)} of world. A note of the line. ${WARN}`, 'a note, then the warning, with no doubled stop');
  assert.equal(w2, `${pct(0.05, true)} of world. A note without a stop. ${WARN}`);
  assert.equal(w3, `${pct(0.05, true)} of world · Atlas estimate. customs gross weight 5.35 t. ${WARN}`, 'the method of an estimate, then the warning');
  assert.equal(w4, `${pct(0.05, true)} of world. Only a note`);
  assert.deepEqual(f.left, [], 'nothing is left out');
  // the pointer to a section the page does not have is dropped from a note and from a warning, the rest of the sentence stands
  f = facts({ exports: [L('a', 'ok', { n: 'A cause (a plausible one, not established here; see the notes of the page)', warn: 'A warning, see the notes of the page.' })] });
  assert.equal(blockRows(f, 'Exports')[0].note, `${pct(0.05, true)} of world. A cause (a plausible one, not established here). A warning.`);
  // a text that names a source the rule leaves out is not printed and is recorded; the other text of the line stays
  f = facts({ exports: [L('a', 'ok', { n: 'As the USDA counts it.', warn: WARN }), L('b', 'ok', { n: 'A note.', warn: 'Compiled from the USDA balance.' }), L('a', 'ok', { n: 'Via PortWatch.', warn: 'Via Comtrade.' })] });
  const held3 = blockRows(f, 'Exports');
  assert.equal(held3[0].note, `${pct(0.05, true)} of world. ${WARN} ${CLAUSE_TAKEN}`, 'the note is left out, the warning stays, and the page says a clause was taken out');
  assert.equal(held3[1].note, `${pct(0.05, true)} of world. A note. ${CLAUSE_TAKEN}`, 'the warning is left out, the note stays');
  assert.equal(held3[2].note, `${pct(0.05, true)} of world. ${CLAUSE_TAKEN}`, 'both are left out, the share stays and the sentence says it once');
  assert.deepEqual(f.left.map((l) => [l.what, l.why, l.n]), [
    ['country:ZZZ:exports.0:note', 'names a source the rule leaves out', 0],
    ['country:ZZZ:exports.1:warning', 'names a source the rule leaves out', 0],
    ['country:ZZZ:exports.2:note', 'names a source the rule leaves out', 0],
    ['country:ZZZ:exports.2:warning', 'names a source the rule leaves out', 0],
  ]);
  // a line kept by its name prints no note and no warning, and records nothing but the line
  f = facts({ exports: [L('a', held, { n: 'A note.', warn: WARN }), L('b', 'ok')] });
  assert.deepEqual(blockRows(f, 'Exports').map((r) => [r.value, r.note]), [[NOT_REPRINTED, undefined], ['1.5 Mt', `${pct(0.05, true)} of world`]]);
  assert.deepEqual(f.left.map((l) => l.what), ['country:ZZZ:exports.0']);
  assert.doesNotMatch(JSON.stringify(f.blocks), /ranks customs|A note\./);
  // a line the rule leaves out records no note it would have had (a held-back line whose warning names a held source)
  f = facts({ exports: [L('a', held, { warn: 'As the USDA counts it.' }), L('b', 'ok')] });
  assert.deepEqual(f.left.map((l) => l.what), ['country:ZZZ:exports.0']);
  // a pointer to the app's Notes section is dropped from the method, the rest of the sentence stands
  f = facts({ imports: [L('a', 'atlas', { est: true, n: 'Atlas estimate: 92% of this tonnage is estimated (customs declared 9.33 Mt; a plausible cause, not established here; see the notes of the page)' })] });
  assert.equal(blockRows(f, 'Imports')[0].note, `${pct(0.05, true)} of world. Atlas estimate: 92% of this tonnage is estimated (customs declared 9.33 Mt; a plausible cause, not established here)`);
  // a line of the atlas that is no estimate and no conversion carries the word the application's source line gives it
  f = facts({ production: [L('a', 'atlas', { basis: 'potassium chloride equivalent' })] });
  assert.equal(blockRows(f, 'Production, share of world')[0].note, `${pct(0.05, true)} of world · potassium chloride equivalent · Atlas estimate`);
  // an estimate whose own note names a source the rule leaves out is left out whole: its name stays, its note is not printed
  f = facts({ exports: [L('a', 'atlas', { est: true, n: 'Atlas estimate from the USDA balance.' }), L('b', 'ok')] });
  assert.deepEqual(f.left.map((l) => [l.why, l.s]), [['derived from a source the rule leaves out', 'atlas']]);
  assert.deepEqual(blockRows(f, 'Exports').map((r) => [r.label, r.value]), [['Alpha', NOT_REPRINTED], ['Beta', '1.5 Mt']]);
  // a line of the atlas made from a source the rule leaves out: by its own basis, or by the notes of its commodity's own table
  f = facts({ exports: [L('a', 'atlas', { basis: 'as USDA states it' }), L('b', 'ok')] });
  assert.deepEqual(f.left.map((l) => [l.why, l.s]), [['derived from a source the rule leaves out', 'atlas']]);
  const file = { id: 'a', production: { y: 2025, s: 'atlas', u: 'Mt KCl', world: 1, n: 'Atlas conversion: USDA PSD 2026, potash mine production', basis: 'kcl', rows: [] } };
  f = facts({ production: [L('a', 'atlas', { basis: 'kcl' }), L('b', 'ok')] }, { ...ctx, commodities: { a: file } });
  assert.deepEqual(f.left.map((l) => l.why), ['derived from a source the rule leaves out']);
  assert.deepEqual(blockRows(f, 'Production, share of world').map((r) => [r.label, r.value]), [['Alpha', NOT_REPRINTED], ['Beta', '1.5 Mt']]);
  f = facts({ production: [L('a', 'atlas', { basis: 'kcl' })] }, { ...ctx, commodities: { a: { ...file, production: { ...file.production, n: 'Atlas conversion of the figures of a source that passes' } } } });
  assert.equal(blockRows(f, 'Production, share of world')[0].fig?.v, 1.5, 'a note that names no held source leaves the line');
  // the clause of a basis that names a held source is not printed, the line is, with its share and the sentence that says a clause was taken out
  f = facts({ exports: [L('a', 'ok', { basis: 'as the USDA counts it' })] });
  assert.equal(blockRows(f, 'Exports')[0].note, `${pct(0.05, true)} of world. ${CLAUSE_TAKEN}`);
  assert.deepEqual(f.left.map((l) => [l.why, l.n]), [['note names a source the rule leaves out', 0]]);
  // the sources of the page are those of the printed lines, in the order of first use
  f = facts({ exports: [L('a', 'ok')], production: [L('a', 'atlas', { est: true })] });
  assert.deepEqual(f.sources, ['ok', 'atlas']);
  assert.equal(dataLine(f.sources, reg), 'Data: Ok Agency (CC BY 4.0); The Atlas (CC BY 4.0)');
});

test('the note and the warning the application prints under a line of a country are printed under it on the page, in its words, through the guard on held-back sources', () => {
  const held = HELD_BACK[0];
  const reg = { ok: { id: 'ok', publisher: 'Ok Agency', licence: 'CC BY 4.0' }, atlas: { id: 'atlas', publisher: 'The Atlas', licence: 'CC BY 4.0' }, [held]: { id: held, publisher: 'Held Agency', licence: 'Public domain (US Government)' } };
  const ctx = { sources: reg, cat: { commodities: [{ id: 'a', name: 'Alpha' }] } };
  const L = (s, o = {}) => ({ k: 'a', v: 1.5, u: 'Mt', share: 0.05, rank: 1, y: 2024, s, ...o });
  const facts = (exports) => countryFacts({ c: 'ZZZ', name: 'Zedland', region: 'Nowhere' }, { c: 'ZZZ', exports, imports: [], production: [] }, ctx);
  const WARN = 'This ranks customs trade, not mine supply: countries that refine or trade gold may rank high through re-exports, which the atlas does not measure.';
  const share = `${pct(0.05, true)} of world`;
  // a warning, a note, both in the app's order, a note that is the method of an estimate: all under the line
  let f = facts([L('ok', { warn: WARN }), L('ok', { n: 'A note.', warn: WARN }), L('atlas', { est: true, n: 'customs gross weight 5.35 t', warn: WARN })]);
  assert.deepEqual(blockRows(f, 'Exports').map((r) => r.note), [`${share}. ${WARN}`, `${share}. A note. ${WARN}`, `${share} · Atlas estimate. customs gross weight 5.35 t. ${WARN}`]);
  // a text that names a source the rule leaves out is not printed and is recorded as left; the other text stays
  f = facts([L('ok', { n: 'As the USDA counts it.', warn: WARN }), L('ok', { n: 'A note.', warn: 'From the USDA balance.' })]);
  assert.deepEqual(blockRows(f, 'Exports').map((r) => r.note), [`${share}. ${WARN} ${CLAUSE_TAKEN}`, `${share}. A note. ${CLAUSE_TAKEN}`]);
  assert.deepEqual(f.left.map((l) => [l.what, l.why, l.n]), [['country:ZZZ:exports.0:note', 'names a source the rule leaves out', 0], ['country:ZZZ:exports.1:warning', 'names a source the rule leaves out', 0]]);
  // a line kept by its name prints no note and no warning
  f = facts([L(held, { n: 'A note.', warn: WARN }), L('ok')]);
  assert.deepEqual(blockRows(f, 'Exports').map((r) => [r.value, r.note]), [[NOT_REPRINTED, undefined], ['1.5 Mt', share]]);
  assert.deepEqual(f.left.map((l) => l.what), ['country:ZZZ:exports.0']);
});

// ---------------------------------------------------------------- notes by clause

/** Every note and warning of the data a page may print: a figure's note, a table's, a conversion's, a line's, a warning. */
function everyNote() {
  const out = new Set();
  const walk = (o) => {
    if (Array.isArray(o)) o.forEach(walk);
    else if (o && typeof o === 'object') for (const [k, v] of Object.entries(o)) (k === 'n' || k === 'warn' || k === 'caveat') && typeof v === 'string' ? out.add(v) : walk(v);
  };
  for (const c of index) walk(commodityFile(c.id));
  for (const c of countries) {
    const p = (() => {
      try {
        return J(`countries/profiles/${c.c}.json`);
      } catch {
        return null;
      }
    })();
    if (p) walk(p);
  }
  walk(chokepoints);
  walk(routes);
  return [...out];
}

test('a note is cut into clauses at "; ", " · " and the end of a sentence, outside brackets, with decimals and abbreviations whole; the cut loses nothing', () => {
  const join = (cs) => cs.map((c) => c.text + c.sep).join('');
  const t = 'World total as published (rounded); 1.5 Mt counted, e.g. by sea; the U.S. share (i.e. Alaska; Texas) is separate. Second sentence, No. 2 of 3 · a joined text';
  const cs = clausesOf(t);
  assert.deepEqual(cs.map((c) => c.text), ['World total as published (rounded)', '1.5 Mt counted, e.g. by sea', 'the U.S. share (i.e. Alaska; Texas) is separate.', 'Second sentence, No. 2 of 3', 'a joined text']);
  assert.deepEqual(cs.map((c) => c.sep), ['; ', '; ', ' ', ' · ', '']);
  assert.equal(join(cs), t);
  assert.deepEqual(clausesOf('A.B is 5.5 and ends.').map((c) => c.text), ['A.B is 5.5 and ends.']);
  assert.deepEqual(clausesOf('One. Two (three. Four').map((c) => c.text), ['One.', 'Two (three.', 'Four'], 'a text with an unclosed bracket is cut as if it had none');
  assert.deepEqual(clausesOf('Dem. Rep. of the Congo; incl. lignite. Of which lignite 64 t').map((c) => c.text), ['Dem. Rep. of the Congo', 'incl. lignite.', 'Of which lignite 64 t']);
  assert.deepEqual(clausesOf(''), []);
  // every note of the data: nothing is lost, no clause that follows a sentence begins in lower case (an abbreviation was cut), the cut is stable
  let cut = 0;
  for (const n of everyNote()) {
    const cl = clausesOf(n);
    assert.equal(join(cl), n, n.slice(0, 80));
    cl.forEach((c, i) => i > 0 && cl[i - 1].sep === ' ' && assert.doesNotMatch(c.text, /^[a-z]/, `${n.slice(0, 80)}: "${c.text.slice(0, 30)}" follows a cut that was an abbreviation`));
    if (cl.length > 1) cut++;
  }
  dataCheck(cut > 100, 'static pages: the notes of the data hold few clauses to cut');
});

test('reprint: the clauses that name a source the rule leaves out are taken out and the rest is printed, with one sentence that says so; a text that loses nothing is untouched', () => {
  // one clause of three taken out
  let r = reprint('Customs data; ICCO gives 2 Mt; counted by sea');
  assert.deepEqual(r, { text: `Customs data; counted by sea. ${CLAUSE_TAKEN}`, taken: 1, flags: 0 });
  // the clause in the middle of two sentences: the sentence before it ends where the clause stood
  assert.equal(reprint('First sentence; The USDA counts 3 Mt. Last sentence').text, `First sentence. Last sentence. ${CLAUSE_TAKEN}`);
  // a sentence, a clause taken out and a clause that a semicolon joins: no full stop before the semicolon; the full stop of a word before its own semicolon stays
  assert.equal(reprint('First sentence (here). The USDA counts 3 Mt; Last clause').text, `First sentence (here); Last clause. ${CLAUSE_TAKEN}`);
  assert.equal(reprint('First sentence. The USDA counts 3 Mt; ICCO gives 2 Mt \u00b7 last clause').text, `First sentence \u00b7 last clause. ${CLAUSE_TAKEN}`);
  assert.equal(reprint('A mine of Vale S.A.; its port; the USDA counts 3 Mt').text, `A mine of Vale S.A.; its port. ${CLAUSE_TAKEN}`);
  // all taken out: the sentence alone; none: the text as it was, the same object of text
  r = reprint('As the USDA counts it; ICCO gives 2 Mt');
  assert.deepEqual(r, { text: CLAUSE_TAKEN, taken: 2, flags: 0 });
  assert.deepEqual(reprint('A note of no source; another clause'), { text: 'A note of no source; another clause', taken: 0, flags: 0 });
  assert.deepEqual(reprint(''), { text: '', taken: 0, flags: 0 });
  // a decimal number and "e.g." inside a clause stay with their clause, and a held source named in a bracket takes its clause
  assert.equal(reprint('Shares of 12.5% (e.g. by sea); world 5.233 Mt (Comtrade: 5.1 Mt)').text, `Shares of 12.5% (e.g. by sea). ${CLAUSE_TAKEN}`);
  assert.equal(reprint('5.233 Mt, i.e. 20% above the ICCO\'s estimate (4,362 kt)').text, CLAUSE_TAKEN);
  // the texts of a line are filtered one by one and joined as the application joins them, the sentence once
  assert.deepEqual(reprint(['A note.', 'World total 20% above the ICCO\'s estimate: see the discrepancies.']), { text: `A note. ${CLAUSE_TAKEN}`, taken: 1, flags: 0 });
  assert.deepEqual(reprint(['As the USDA counts it', 'ICCO gives 2 Mt']), { text: CLAUSE_TAKEN, taken: 2, flags: 0 });
  assert.deepEqual(reprint(['A note without a stop', 'Another one']).text, 'A note without a stop. Another one');
  // idempotent: a text that carries the sentence already keeps it once, and a second pass takes nothing
  const once = reprint('Customs data; ICCO gives 2 Mt').text;
  assert.deepEqual(reprint(once), { text: once, taken: 0, flags: 0 });
  // a letter flag is printed only when a clause printed with it gives its meaning: "FAO flag: X" alone, or beside a clause that was taken out, goes; the legend of the commodity's note keeps it
  assert.deepEqual(reprint('FAO flag: X'), { text: '', taken: 0, flags: 1 });
  assert.deepEqual(reprint(['FAO flag: X', 'World total 20% above the ICCO\'s estimate: see the discrepancies.']), { text: CLAUSE_TAKEN, taken: 1, flags: 1 });
  const legend = 'tonnes converted to Mt; world total as published by FAO (note flags: E estimated, I imputed, X from international organisations; A official); FAO flag: X';
  assert.deepEqual(reprint(legend), { text: legend, taken: 0, flags: 0 });
  assert.equal(reprint(`${legend}; ICCO: 4,362 kt`).text, `${legend}. ${CLAUSE_TAKEN}`);
  assert.equal(reprint('world total (note flags: E estimated, I imputed; A official); FAO flag: X').flags, 1, 'a legend that does not give X does not explain X');
  assert.equal(reprint('FAO flag: X; ICCO gives 2 Mt').text, CLAUSE_TAKEN);
  // the real notes: what is printed names no source the rule leaves out, the sentence stands once at the end, and a second pass changes nothing
  let partial = 0;
  for (const n of everyNote()) {
    const x = reprint(n);
    assert.equal(namesHeldSource(x.text.replace(CLAUSE_TAKEN, '')), false, `${n.slice(0, 80)}`);
    assert.ok(x.text.split(CLAUSE_TAKEN).length <= 2, 'the sentence is there once');
    assert.equal(x.text.includes(CLAUSE_TAKEN), x.taken > 0, n.slice(0, 80));
    assert.ok(!/[a-z)]\. ?; /.test(x.text) || /[a-z)]\. ?; /.test(n), `${n.slice(0, 80)}: a full stop before a semicolon`);
    assert.deepEqual(reprint(x.text), { text: x.text, taken: 0, flags: 0 }, `${n.slice(0, 80)}: a second pass`);
    if (x.taken) partial++;
  }
  dataCheck(partial > 0, 'static pages: no note of the data names a source the rule leaves out');
});

test('the words of the application that point to a place a page does not have are dropped and the rest of the sentence stands: every form the data hold, on made text and on every page', () => {
  // every form found in the notes of data/commodities/*.json and data/countries/profiles/*.json that names a place the pages lack (the search is in the test below)
  const forms = [
    ['seaborne subset of BACI flows (aluminium) under the atlas\'s mode rule (method in the About window): trade by sea', 'seaborne subset of BACI flows (aluminium) under the atlas\'s mode rule: trade by sea'],
    ['Customs tonnage: some origins are recorded badly (see the notes on the commodity page)', 'Customs tonnage: some origins are recorded badly'],
    ['Customs tonnage: some origins are recorded badly (see the notes of the page).', 'Customs tonnage: some origins are recorded badly.'],
    ['the cap by quota since 1 October (see the notes)', 'the cap by quota since 1 October'],
    ['A cause (a plausible one, not established here; see the notes of the page)', 'A cause (a plausible one, not established here)'],
    ['A cause (a plausible one, see the notes on the commodity page)', 'A cause (a plausible one)'],
    ['A warning, see the notes of the page.', 'A warning.'],
    ['never above the customs gross weight, which each row\'s note gives (world: 9,468 t gross weight)', 'never above the customs gross weight (world: 9,468 t gross weight)'],
    ['the share would be about 17%: 5.9 Mt of 37 Mt (Atlas calculation; see the notes of the lanes). By sea', 'the share would be about 17%: 5.9 Mt of 37 Mt (Atlas calculation). By sea'],
    ['A tonnage that holds a second count (see the notes of the lanes). By sea', 'A tonnage that holds a second count. By sea'],
    ['a clause without a pointer (see the discrepancies of 1.5 Mt)', 'a clause without a pointer (see the discrepancies of 1.5 Mt)'],
  ];
  for (const [from, to] of forms) assert.equal(withoutPointer(from), to, from);
  // the notes of the data: no pointer to the Notes section, the About window or a row's note is left in what a page prints
  const FORMS = /\(method in the About window\)|see the notes(?: of the page| of the lanes| on the commodity page)?[).;,]|see the notes$|which each row's note gives/;
  let found = 0;
  for (const n of everyNote()) if (FORMS.test(n)) found++;
  dataCheck(found > 0, 'static pages: the data hold none of the forms the table of pointers lists');
  for (const { kind, id, f } of allPages) for (const r of f.blocks.flatMap((b) => b.rows)) assert.doesNotMatch(`${r.value} ${r.note ?? ''}`, FORMS, `${kind} ${id} ${r.fact}`);
  for (const { c, f } of countryPages) if (f) for (const r of f.blocks.flatMap((b) => b.rows)) assert.doesNotMatch(`${r.value} ${r.note ?? ''}`, FORMS, `${c.c} ${r.fact}`);
});

test('the notes the application prints under a figure: the cocoa and steel production tiles and the cocoa line of a country keep their caveats by clause, and no page prints a clause that names a source the rule leaves out', () => {
  // the data: the tiles read from the commodity files, the line of a country from its profile; every page that holds a note read back from the facts
  for (const id of ['cocoa', 'steel']) {
    const tile = commodityPages.find((p) => p.c.id === id)?.f.blocks.flatMap((b) => b.rows).find((r) => r.fact === `commodity:${id}:summary.production`);
    if (!dataCheck(!!tile, `static pages: the ${id} production tile is not on its page`)) continue;
    const own = commodityFile(id).summary?.production?.n ?? '';
    // a file without a note has nothing for the three assertions to say; a file with a note whose tile prints none is a loss of data, not of the code
    if (!own) continue;
    if (!dataCheck(!!tile.note, `static pages: the ${id} production tile prints no note although its file has one`)) continue;
    const printed = tile.note ?? '';
    // everything the tile's note says that names no such source is on the page, in the application's words
    for (const c of clausesOf(own).filter((x) => !namesHeldSource(x.text))) assert.ok(printed.includes(c.text.replace(/\.$/, '')), `${id}: "${c.text.slice(0, 50)}"`);
    assert.equal(namesHeldSource(printed.replace(CLAUSE_TAKEN, '')), false, id);
    assert.equal(printed.includes(CLAUSE_TAKEN), clausesOf(own).some((x) => namesHeldSource(x.text)), id);
  }
  let lines = 0;
  for (const { c, f } of countryPages) {
    if (!f) continue;
    const profile = J(`countries/profiles/${c.c}.json`);
    for (const r of f.blocks.flatMap((b) => b.rows)) {
      const m = /^country:[A-Z]{3}:(exports|imports|production)\.(\d+)$/.exec(r.fact);
      if (!m || !r.fig) continue;
      const e = profile[m[1]][Number(m[2])];
      const texts = [e.est ? undefined : e.n, e.warn].filter(Boolean);
      lines++;
      if (texts.some((t) => clausesOf(t).some((x) => namesHeldSource(x.text)))) {
        assert.ok(r.note.endsWith(CLAUSE_TAKEN), `${r.fact}: a clause was taken out and the line does not say so`);
        assert.ok(r.note.startsWith('') && r.fig.s, r.fact);
      }
    }
  }
  dataCheck(lines > 1000, `static pages: only ${lines} lines of the country pages were read`);
  // what the clause filter does to the notes the pages print: counted from the data (the lines of the country pages, the key figures of the commodity pages)
  const count = { full: 0, part: 0, dropped: 0, none: 0 };
  const sort = (texts) => {
    const t = texts.filter(Boolean).map(withoutPointer);
    if (!t.length) return 'none';
    const r = reprint(t);
    return !r.taken ? 'full' : r.text === CLAUSE_TAKEN ? 'dropped' : 'part';
  };
  for (const { c, f } of countryPages) {
    if (!f) continue;
    const profile = J(`countries/profiles/${c.c}.json`);
    for (const r of f.blocks.flatMap((b) => b.rows)) {
      const m = /^country:[A-Z]{3}:(exports|imports|production)\.(\d+)$/.exec(r.fact);
      if (m && r.fig) count[sort([profile[m[1]][Number(m[2])].est ? '' : profile[m[1]][Number(m[2])].n, profile[m[1]][Number(m[2])].warn])]++;
    }
  }
  for (const { c, f } of commodityPages)
    for (const r of f.blocks.flatMap((b) => b.rows).filter((x) => x.kind === 'tile')) count[sort([altKpi(commodityFile(c.id).summary[r.fact.split('.').pop()]).note])]++;
  console.log(`notes under the printed figures (country lines and key figures): ${count.full} printed in full, ${count.part} in part, ${count.dropped} reduced to the sentence that says a clause was taken out, ${count.none} with no note`);
  // a note is reduced to the sentence only when every clause of it names a source the rule leaves out (or is a flag with no meaning beside it)
  for (const { c, f } of countryPages) {
    if (!f) continue;
    const profile = J(`countries/profiles/${c.c}.json`);
    for (const r of f.blocks.flatMap((b) => b.rows)) {
      const m = /^country:[A-Z]{3}:(exports|imports|production)\.(\d+)$/.exec(r.fact);
      if (!m || !r.fig) continue;
      const e = profile[m[1]][Number(m[2])];
      const texts = [e.est ? undefined : e.n, e.warn].filter(Boolean).map(withoutPointer);
      if (sort(texts) !== 'dropped') continue;
      for (const t of texts) for (const x of clausesOf(t)) assert.ok(namesHeldSource(x.text) || /^[A-Za-z]+ flag: [A-Z]$/.test(x.text), `${r.fact}: "${x.text.slice(0, 50)}" is reduced to the sentence and does not name a source the rule leaves out`);
    }
  }
});

test('the description of a country page: its name, its region, the lines of the blocks it has and the order of the atlas\'s country page; 50 to 200 characters for every real page and for every name up to 80 characters; none for 81', () => {
  for (const { c, f } of countryPages) {
    if (!f) continue;
    dataCheck(f.meta.length >= 50 && f.meta.length <= 200, `static pages: country ${c.c} has a description of ${f.meta.length} characters`);
    assert.ok(f.meta.startsWith(`${c.name}: ${c.region}; lines of `) && f.meta.endsWith(', figures with sources and years, in the order of the atlas\'s country page.'), f.meta);
    assert.doesNotMatch(f.meta, /\b(?:largest|biggest|top|main)\b/i, f.meta);
    assert.ok(!/\d/.test(f.meta.replace(c.name, '')), `${c.c}: a digit`);
    const words = COUNTRY_LISTS.filter(([, h]) => f.blocks.some((b) => b.heading === h)).map(([l]) => WORDS[l]);
    assert.ok(words.every((w) => f.meta.includes(w)), `${c.c}: the description names the blocks the page has (${words.join(', ')})`);
  }
  const m = (name, region, blocks) => metaDescription('country', { name, label: region, blocks });
  const regions = [...new Set(countries.map((c) => c.region)), ''];
  const sets = [['exports'], ['imports'], ['production'], ['exports', 'imports'], ['exports', 'production'], ['imports', 'production'], ['exports', 'imports', 'production']];
  for (const region of regions) for (const blocks of sets) for (const len of [1, 5, 40, 80]) {
    const d = m('N'.repeat(len), region, blocks);
    assert.ok(d && d.length >= 50 && d.length <= 200, `${len} characters, "${region}", ${blocks.join(', ')}: ${d?.length}`);
  }
  assert.equal(m('N'.repeat(81), 'Nowhere', ['exports']), null);
  assert.equal(m('', 'Nowhere', ['exports']), null);
  assert.equal(m('Chad', 'Middle Africa', ['exports', 'imports', 'production']), 'Chad: Middle Africa; lines of exports, imports and production, figures with sources and years, in the order of the atlas\'s country page.');
  assert.equal(m('Chad', '', ['exports']), 'Chad: lines of exports, figures with sources and years, in the order of the atlas\'s country page.');
});

test('the list of countries: the pages that exist, by region, the regions and the names in the order of their addresses; none gives no list', () => {
  assert.equal(countriesList([]), null);
  const l = countriesList([{ id: 'B', name: 'Beta', region: 'South' }, { id: 'A', name: 'Alpha', region: 'South' }, { id: 'C', name: 'Côte', region: 'North' }, { id: 'D', name: 'Cote Two', region: 'North' }]);
  assert.deepEqual(l.groups.map((g) => [g.heading, g.items.map((i) => i.id)]), [['North', ['C', 'D']], ['South', ['A', 'B']]]);
  assert.ok(l.groups.every((g) => g.items.every((i) => i.kind === 'country')));
  assert.ok(l.meta.length >= 50 && l.meta.length <= 200 && !/\d/.test(l.meta) && l.meta === l.description);
  const pages = countryPages.filter((x) => x.f).map((x) => ({ id: x.c.c, name: x.c.name, region: x.c.region }));
  const real = countriesList(pages);
  assert.equal(real.groups.reduce((a, g) => a + g.items.length, 0), pages.length, 'every page that exists is listed once');
  assert.deepEqual(real.groups.map((g) => g.heading), [...new Set(pages.map((p) => p.region))].sort((a, b) => (slug(a) < slug(b) ? -1 : 1)));
});

test('the facts of a country read the three lists and the note on cargoes counted twice only: no company, operator, asset, balance, basket, freight or value of trade, and no word that ranks the lines by size', () => {
  const src = text('lib/pageFacts.ts');
  const code = src.slice(src.indexOf('// ---- country')).replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  assert.ok(code.includes('countryPage'));
  for (const field of ['companies', 'operators', 'infra', 'balance', 'basket', 'freight', 'other', 'gaps', 'top10', 'usd', 'years', 'hv', 'hk', 'noCode', 'stocks', 'capacity', 'reserves', 'consumption'])
    assert.ok(!new RegExp(`\\b(?:profile|e)\\.${field}\\b`).test(code), `the country facts read .${field}`);
  assert.deepEqual([...code.matchAll(/\bprofile\.(\w+)/g)].map((m) => m[1]).filter((v, i, a) => a.indexOf(v) === i).sort(), ['none', 'twice'], 'the profile is read through its three lists, `none` and `twice`');
  assert.ok(!/largest|biggest|\btop\b|ranked|top-|\bmain\b/i.test(code.replace(/COUNTRY_LINES|top10/g, '')), 'no word that ranks by size in the code that makes the words');
  for (const { c, f } of countryPages) {
    if (!f) continue;
    for (const b of f.blocks) assert.ok(!/largest|biggest|top/i.test(b.heading), `${c.c}: ${b.heading}`);
    assert.ok(f.blocks.flatMap((b) => b.rows).every((r) => /^country:[A-Z]{3}:(?:twice|(?:exports|imports|production)\.(?:\d+|more))$/.test(r.fact)), c.c);
    // the words the page adds to the data's own are free of the words that rank by size
    for (const r of f.blocks.flatMap((b) => b.rows)) if (!r.fig) assert.doesNotMatch(`${r.value}`, /\b(?:largest|biggest|top|main)\b/i, r.fact);
    assert.deepEqual(f.links, [], 'a country page links its commodities through its lines');
  }
});
