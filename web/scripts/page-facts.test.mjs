/**
 * What a static page may say (src/lib/pageFacts.ts, src/lib/figureText.ts): the licence rule, the description, the addresses, the closing line of credits and the facts of a
 * commodity, a passage and a vessel class, over the real data of the repository; the figure functions that the app and the pages share; and the guards that keep the rest of
 * pageFacts.ts out of the app. Reads files of the repository only (no browser, no build, no network): `node web/scripts/page-facts.test.mjs`.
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
import { licenceAllows, licenceShort } from '../src/lib/licence.ts';
import { isLinkOnly, LINK_ONLY_MARK } from '../src/lib/linkOnly.ts';
import { pageTables } from '../src/lib/commodityTables.ts';
import {
  altKpi, commodityFacts, dataLine, EVENT_PROSE_HOSTS, exportsLabel, factSource, firstSentence, HELD_BACK, hashFor, metaDescription, namesHeldSource, pageTitle, passageFacts, printable,
  printableReason, proseCredit, shareAlike, slug, uniqueSlugs, vesselFacts,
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

test('every held-back id is in the registry; a US id leaves the list when the registry quotes the page it read and the date; the PortWatch ids only need to exist', () => {
  for (const id of HELD_BACK) assert.ok(registry[id], `${id} is in HELD_BACK and not in data/sources.json`);
  assert.equal(new Set(HELD_BACK).size, HELD_BACK.length, 'no id twice');
  for (const id of US_IDS) {
    assert.ok(HELD_BACK.includes(id), `${id} is a US government source held back for want of a sentence read`);
    const named = new RegExp(`\\bread \\d{1,2} (${MONTHS}) \\d{4}\\b`).test(registry[id].licence);
    assert.ok(!named, `the registry now says which page of ${id} was read and when: remove ${id} from HELD_BACK in src/lib/pageFacts.ts`);
  }
  for (const id of ['portwatch', 'portwatch-ports', 'portwatch-port-traffic']) assert.ok(HELD_BACK.includes(id), id);
  // the six ids are the ones the rule holds: nothing else is held back by an edit of this list alone
  assert.deepEqual([...HELD_BACK].sort(), [...US_IDS, 'portwatch', 'portwatch-ports', 'portwatch-port-traffic'].sort());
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
    const r = /^(.+)\.rows\.(\d+)$/.exec(rest);
    const table = r[1] === 'refinery' ? d.refinery : (d[r[1]] ?? d.extra.find((x) => x.key === r[1]).table);
    return { row: table.rows[Number(r[2])], table };
  }
  if (kind === 'chokepoint') {
    const cp = chokepoints.find((c) => c.id === id);
    if (rest === 'limits') return { text: cp.limits };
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
  for (const { c, f } of passagePages) if (!f && c.summary && c.name.length <= 80) lost.passage.push(c.id);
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
  for (const { f } of allPages.map((p) => p)) assert.ok(f.title && f.kicker && f.description && f.meta && f.hash.startsWith('#'));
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
    if (r.kind === 'tile') assert.equal(r.value, altKpi(at.fig).value ?? fig(at.fig), where);
    else assert.equal(r.value, fig(f), where);
    // the assumed speed of a class says "Atlas assumption" where factSource would name the registry's publisher
    const line = r.kind === 'tile' ? (altKpi(at.fig).sub ?? factSource(at.fig, registry)) : r.fact.endsWith(':speed') ? `Atlas assumption · ${f.y}` : factSource(f, registry);
    assert.equal(r.source, line, where);
  }
  assert.ok(n > 100, 'figures were checked');
});

test('a prose row, a size band and a description are the words of the data, not retyped', () => {
  for (const { kind, id, r } of allRows) {
    if (r.kind !== 'text' && r.kind !== 'range') continue;
    const at = resolve(r.fact);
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
    const rows = ['production', 'exports', 'imports'].reduce((a, k) => a + Math.min(5, t.kinds[k][0]?.data.rows.length ?? 0), 0);
    const printed = f.blocks.reduce((a, b) => a + b.rows.length, 0);
    const left = f.left.reduce((a, l) => a + l.n, 0);
    assert.equal(printed + left, tiles + rows, c.id);
  }
  for (const { c, f } of passagePages) {
    const flows = (c.shares ?? []).length;
    const printed = f.blocks.filter((b) => b.heading === 'Published flows').reduce((a, b) => a + b.rows.length, 0);
    const left = f.left.filter((l) => l.what.includes(':shares.')).reduce((a, l) => a + l.n, 0);
    assert.equal(printed + left, flows, c.id);
  }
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

test('the closing line names the publisher and the licence of every source of the page, in the order of first use', () => {
  for (const { kind, id, f } of allPages) {
    const line = dataLine(f.sources, registry);
    if (f.sources.length) assert.ok(line.startsWith('Data: '), line);
    let at = 0;
    for (const s of f.sources) {
      const part = `${registry[s].publisher} (${licenceShort(registry[s].licence)})`;
      const i = line.indexOf(part, at);
      assert.ok(i >= 0, `${kind} ${id}: ${part} is not in "${line}" after position ${at}`);
      at = i;
    }
    // a page with no figure and no quoted sentence names no source: its closing line is empty
    if (!f.sources.length) assert.equal(f.blocks.length, 0, `${kind} ${id}: rows without a source`);
    assert.equal(line === '', f.sources.length === 0, `${kind} ${id}: the closing line is "${line}" for ${f.sources.length} sources`);
  }
  assert.equal(dataLine(['atlas', 'baci', 'atlas'], registry), `Data: ${registry.atlas.publisher} (CC BY 4.0); ${registry.baci.publisher} (Etalab Open Licence 2.0)`);
  assert.equal(dataLine(['eia-intl', 'eia-chokepoints'], registry), `Data: ${registry['eia-intl'].publisher} (Public domain)`, 'one publisher with one licence is named once');
  assert.equal(dataLine(['nope'], registry), 'Data: nope');
  assert.equal(dataLine([], registry), '');
});

test('the licence short name stands beside text adapted from a share-alike source, read from the registry; a registry whose text changes changes the line', () => {
  // real data: every row that rests on a share-alike source says so
  let seen = 0;
  for (const { kind, id, r } of allRows) {
    for (const ref of r.refs) {
      const sa = shareAlike(ref.s, registry);
      if (!sa) continue;
      seen++;
      assert.ok(r.source.includes(sa), `${kind} ${id} ${r.fact}: "${r.source}" does not carry ${sa}`);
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
  const alertPage = (reg) => passageFacts(chokepoints.find((c) => c.id === 'hormuz'), alerts, reg, cat);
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
  'usgs-mcs': { id: 'usgs-mcs', publisher: 'U.S. Geological Survey', licence: 'Public domain (US Government)' },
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
      consumption: { v: 4, u: 'Mt', y: 2024, s: 'usgs-mcs' },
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
  const est = commodityFacts(madeMeta, { id: 'xite', summary: { production: { v: 11.056, u: 'Mt', y: 2024, s: 'atlas', n: 'Atlas estimate: from customs data' }, exports: { v: 7, u: 'Mt', y: 2024, s: 'atlas', n: 'Atlas conversion: USGS world total, converted' } } }, madeReg(), {});
  assert.deepEqual(est.blocks[0].rows.map((r) => [r.value, r.source]), [['11 Mt', 'Atlas estimate · 2024']]);
  assert.equal(est.left.find((l) => l.what.endsWith('summary.exports')).why, 'derived from a source the rule leaves out');
  // the note of a figure that names a source the rule leaves out is not printed; the figure is
  const noted = commodityFacts(madeMeta, { id: 'xite', summary: { production: { v: 1, u: 'Mt', y: 2024, s: 'baci', n: 'Customs data; ICCO gives 2 Mt' } } }, madeReg(), {});
  assert.equal(noted.blocks[0].rows[0].note, undefined);
  assert.ok(noted.left.some((l) => l.what.endsWith(':note') && l.n === 0));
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
  // an entry owned by a publisher whose name stands for printable sources too (the EIA), or a list of publishers, cannot be named by a pattern
  const unnamed = registryList
    .filter((s) => !printable(s) && s.publisher.length < 80 && !/^EIA|U\.S\. Energy Information/.test(s.publisher) && !/^(Each company|Foreign, Commonwealth|U\.S\. Department of the Treasury|U\.S\. Securities|Autoridad|GMK|Eurostat|US National|UN Trade|USDA Agricultural)/.test(s.publisher))
    .filter((s) => !namesHeldSource(s.publisher) && !namesHeldSource(s.name) && !namesHeldSource(s.id.replace(/-/g, ' ')))
    .map((s) => s.id);
  dataCheck(unnamed.length === 0, `static pages: registry entries that the pattern of namesHeldSource does not name: ${unnamed.join(', ')}`);
  assert.equal(namesHeldSource('Atlas conversion: USGS MCS 2026, potash'), true);
  assert.equal(namesHeldSource('ICCO: 4,362 kt for the 2023/24 crop year'), true);
  assert.equal(namesHeldSource('CEPII BACI HS92, EIA International Energy Data, FAOSTAT'), false);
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
  // a passage links the events it names, a vessel class the routes it serves
  for (const { c, f } of passagePages) for (const e of c.events ?? []) assert.ok(f.links.some((l) => l.kind === 'event' && l.id === e), `${c.id}: ${e}`);
  for (const { c, f } of vesselPages) if (f) for (const r of c.routes) assert.ok(f.links.some((l) => l.kind === 'route' && l.id === r), `${c.id}: ${r}`);
});

// ---------------------------------------------------------------- the source line and the figure functions, shared with the app

test('the key figure of the app prints its source line through factSource and holds no second publisher-and-year template', () => {
  const ui = text('components/ui.tsx');
  assert.match(ui, /import \{ factSource \} from '\.\.\/lib\/pageFacts'/);
  assert.match(ui, /props\.sub \?\? factSource\(f!, sources\.value\)/);
  assert.doesNotMatch(ui, /\.publisher \?\? [\w!.]+\.s\}\s*·/, 'the template `publisher · year` is written once, in pageFacts.ts');
  assert.doesNotMatch(ui, /`\$\{sources\.value\[[^`]*publisher[^`]*\}\s*·\s*\$\{/);
  // what the old template gave, on made cases
  const old = (f, sources) => `${sources[f.s]?.publisher ?? f.s} · ${f.y}`;
  const reg = { baci: { publisher: 'CEPII' }, nopub: {}, eia: { publisher: 'U.S. Energy Information Administration' } };
  for (const f of [{ s: 'baci', y: 2024 }, { s: 'eia', y: '2Q26' }, { s: 'nopub', y: 2020 }, { s: 'unknown-id', y: '2024/25' }, { s: 'baci', y: 'read 2026' }]) assert.equal(factSource(f, reg), old(f, reg));
  assert.equal(factSource({ s: 'baci', y: 2024 }, reg), 'CEPII · 2024');
  // the real registry: every figure of every page
  for (const { r } of allRows) if (r.fig && r.kind !== 'tile' && !r.fact.endsWith(':speed')) assert.equal(r.source, old(r.fig, registry));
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
  assert.deepEqual(importers, { 'components/ui.tsx': ['factSource'], 'components/views/CommodityView.tsx': ['altKpi', 'exportsLabel'] });
  // its own imports: the pure modules and types
  const own = text('lib/pageFacts.ts');
  const froms = [...own.matchAll(/^import\s+(type\s+)?[^;]*?from\s+'([^']+)';/gms)].map((m) => [!!m[1], m[2]]);
  const allowed = new Set(['../types', './figureText.ts', './licence.ts', './linkOnly.ts', './commodityTables.ts', './provenance.ts']);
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
