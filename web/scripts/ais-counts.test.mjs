/**
 * IMF PortWatch counts the ships whose AIS signal was received. The site never gives such a count as the whole traffic of a passage: every place
 * that prints one says "seen on AIS", and at a passage that many ships cross with AIS off (`ais` in data/freight/chokepoints.json, the Strait of
 * Hormuz) the sentence that says so goes with the count: in the banner, on the passage page, in the freight market page, in the list of passages, on
 * the map card, in the update window and in the feed (METHODOLOGY.md, section 5, "Chokepoint traffic").
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { SEEN_ON_AIS, chokepointDescription } from '../src/lib/announce.ts';

const read = (p) => fs.readFileSync(new URL(p, import.meta.url), 'utf8');
const src = (p) => read(`../src/${p}`);
const data = (p) => JSON.parse(read(`../../data/${p}`));
const chokepoints = data('freight/chokepoints.json');
const hormuz = chokepoints.find((c) => c.id === 'hormuz');

test('the passage of Hormuz says that its count misses ships, in one sentence, with a reason and its page', () => {
  assert.match(hormuz.ais.text, /^[A-Z][^.]*AIS off[^.]*not counted\.$/);
  assert.match(hormuz.ais.why, /AIS/);
  assert.ok(hormuz.ais.src.length >= 1);
  assert.ok(!hormuz.ais.why.includes(hormuz.ais.text), 'the reason does not repeat the sentence of the banner, which is on the same page');
});

test('every view that prints a PortWatch count says "seen on AIS" beside it and prints the sentence of the passage', () => {
  const views = {
    // the banner: "Ships seen on AIS 3% of the 2023 average ... Many ships cross with AIS off and are not counted."
    'components/ui.tsx': [/ships'\} seen on AIS/, /\{!full && m\.ais && <>\. \{m\.ais\}<\/>\}/],
    // the passage page: the key figure, the chart's title, the calendar years, and the reason with its pages
    'components/views/ChokepointView.tsx': [/'Ships seen on AIS'/, /title="Ships seen on AIS each week"/, /Calendar years: transits seen on AIS/, /\{cp\.ais\.why\}/, /<PagesLine pages=\{cp\.ais\.src\} \/>/],
    // the freight market page: its unit comes from the digest (below), its rows from the catalogue
    'components/views/FreightNowView.tsx': [/\{digest\.unit\}/, /ais=\{page\?\.passages\.get\(r\.id\)\?\.ais\?\.text\}/, /\{ais && <span>\{ais\}<\/span>\}/],
    'components/views/BoardView.tsx': [/Transits of the ships seen on AIS/, /\{r\.ais && /],
    'components/WhatChanged.tsx': [/vessels a day seen on AIS in the last week/, /\{m\.ais && /],
    'map/modules/chokepoints.ts': [/\$\{SEEN_ON_AIS\}/, /c\.ais \? /],
  };
  for (const [file, rules] of Object.entries(views)) for (const r of rules) assert.match(src(file), r, `${file}: ${r}`);
  // no other file of the site prints the figures of a passage: a new view that does belongs in the list above
  const files = fs.readdirSync(new URL('../src/', import.meta.url), { recursive: true }).map(String).filter((f) => /\.tsx?$/.test(f)).map((f) => f.replaceAll('\\', '/'));
  const prints = files.filter((f) => /\bc\.traffic\b|cp\.traffic\b|transits\.now|\.week\.toFixed|loadPortwatch\(|freight\/market-now\.json/.test(src(f)));
  const noView = ['types.ts', 'lib/freight.ts', 'lib/marketNow.ts']; // the shapes, the loaders and the digest's arithmetic
  assert.deepEqual(prints.filter((f) => !(f in views) && !noView.includes(f)).sort(), [], 'a file that prints a passage count and is not listed here');
});

test('the passage page prints the sentence with its count once: in the banner above the key figures, or under the count where no single banner holds it', () => {
  const view = src('components/views/ChokepointView.tsx');
  assert.match(view, /const banners = alerts\.filter\(\(a\) => a\.chokepoints\.includes\(cp\.id\)\);/);
  assert.match(view, /const saidAbove = banners\.length === 1 && banners\[0\]\.measures\.some\(\(m\) => m\.chokepoint === cp\.id && m\.ais\);/);
  assert.match(view, /<Kpi label=\{trafficLabel\(traffic, 'Ships seen on AIS', counter\)\} f=\{traffic\} note=\{\[traffic\.n, saidAbove \? null : cp\.ais\?\.text\]/);
  // the banners stand directly above the tiles, and the page waits for them: the count is never on screen without the sentence
  assert.match(view, /<AlertBanners chokepoints=\{\[cp\.id\]\} \/>\n[^\n]*\n\s*\{\(countsShips \|\| cp\.trafficRef \|\| periods\.length > 0\) && \(\n\s*<div class="kpis">/);
  assert.match(view, /if \(!catalogueSettled\.value \|\| !alerts \|\| /);
  // a passage has the sentence whether its count stands in one banner (which prints it, above), in several (they fold to a line) or in none
  for (const c of chokepoints.filter((x) => x.ais && x.traffic)) {
    const of = data('freight/alerts.json').filter((a) => a.chokepoints.includes(c.id));
    for (const m of of.flatMap((a) => a.measures).filter((x) => x.chokepoint === c.id)) assert.equal(m.ais, c.ais.text, c.id);
  }
});

test('the count comes after the oil flow of the EIA in the banner', () => {
  const card = src('components/ui.tsx').match(/function AlertCard\([\s\S]*?\n\}\n/)[0];
  assert.ok(card.indexOf('<FlowLine m={first} />') > 0 && card.indexOf('<FlowLine m={first} />') < card.indexOf('<PassageFigure m={first} chip='));
  const alert = data('freight/alerts.json').find((a) => a.id === 'hormuz-2026');
  const { flow, ais } = alert.measures[0];
  assert.deepEqual([flow.now.y, flow.ref.y, flow.now.u, flow.now.s], ['3Q26', '4Q25', 'mb/d', 'eia-steo-security']);
  assert.equal(ais, hormuz.ais.text);
  assert.equal(alert.title, 'Strait of Hormuz: traffic severely reduced');
});

test('the digest, the update window and the feed say it in their own data', () => {
  assert.match(data('freight/market-now.json').unit, /seen on AIS/);
  const changes = data('_status/changes.json');
  const lines = changes.entries.filter((e) => e.kind === 'passages').flatMap((e) => e.lines);
  assert.ok(lines.length > 0);
  for (const l of lines) {
    assert.match(l, / vessels a day seen on AIS in the last week, /, l);
    assert.equal(l.startsWith('Strait of Hormuz: '), l.endsWith(hormuz.ais.text), l);
  }
  for (const m of changes.passages.moves) assert.equal(m.ais, chokepoints.find((c) => c.id === m.id)?.ais?.text, m.id);
  const feed = read('../public/changes.atom');
  assert.doesNotMatch(feed, /vessels a day in the last week/);
});

test('the marker of a passage reads the count, its scope and what it misses', () => {
  const parts = { value: '2.6', unit: `vessels/day ${SEEN_ON_AIS}`, source: 'IMF PortWatch', year: '28 days to 2026-12-20' };
  assert.equal(chokepointDescription({ ...parts, ais: hormuz.ais.text }), `2.6 vessels/day seen on AIS · IMF PortWatch · 28 days to 2026-12-20. ${hormuz.ais.text}`);
  // the sentence goes with a figure, never alone
  assert.equal(chokepointDescription({ ais: hormuz.ais.text }), '');
});
