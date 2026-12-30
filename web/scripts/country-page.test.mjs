/**
 * The country pages (src/components/views/CountryView.tsx): the head keeps the region and the name of the country, the key figures open the text that scrolls,
 * the first part is drawn in one go, and the next country opens on its key figures. `node --test web/scripts/country-page.test.mjs`.
 */
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';

const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), 'utf8');
const view = src('components/views/CountryView.tsx');
const page = view.slice(view.indexOf('export default function CountryView'));
const at = (s) => {
  const i = page.indexOf(s);
  assert.ok(i > 0, `the page holds ${s}`);
  assert.equal(page.indexOf(s, i + 1), -1, `${s} stands once`);
  return i;
};

test('the order of a country page: the region and the name in the head, then, in the text that scrolls, the key figures, the banners and the tables', () => {
  const order = [
    'const head = (', '<div class="detail-head">', '<div class="detail-kicker">', '<h2 class="detail-title">', 'if (p === undefined || !drawn.current)', '{kpis}', '<AlertBanners country={id} />', '<PartnerTables ', '<EuLink p={p} />', 'title="Exports"',
    'title="Imports"', 'title="Production, share of world"', 'title="Consumption, share of world"', '<BalanceBlock ', '<FreightBlock ', '<BasketBlock ', '<CountryInfra ', '<OperatorsBlock ', '<CompaniesBlock ', '<CountryLanes ', '<EventList country={id} />',
  ].map(at);
  assert.deepEqual(order, [...order].sort((a, b) => a - b));
  // the key figures are the first thing of the text
  assert.match(page, /\{head\}\s+<div class="panel-scroll" ref=\{text\}>\s+\{kpis\}\s+<AlertBanners country=\{id\} \/>/);
});

test('no page keeps key figures in its head: on a phone at half height, the head of the United States left 135 pixels to the text', () => {
  let read = 0;
  for (const f of readdirSync(new URL('../src/components/views/', import.meta.url)).filter((n) => n.endsWith('.tsx'))) {
    const t = src(`components/views/${f}`);
    // from the opening of a head to the line that closes it, at the same indentation; a head written on one line is that line
    const heads = [...t.matchAll(/^( *)[^\n]*<div class="detail-head"(?:[^\n]*<\/h2><\/div>|[\s\S]*?\n\1<\/div>)/gm)].map((m) => m[0]);
    assert.equal(heads.length, t.split('class="detail-head"').length - 1, `${f}: every head is read`);
    for (const h of heads) assert.doesNotMatch(h, /kpis|<Kpi\b/, f);
    read += heads.length;
  }
  assert.ok(read >= 20, `${read} heads read`);
});

test('a country without a key figure has no row of tiles, and the three key figures are still those of the page', () => {
  assert.match(page, /const ranked = top10 > 0 && pubs\.length > 0;\s+kpis = \(ranked \|\| topExp \|\| allGoods\) && \(\s+<div class="kpis">/);
  assert.deepEqual([...page.matchAll(/<Kpi\s+label="([^"]+)"/g)].map((m) => m[1]), ['World top-10 in', 'Largest raw-material export', 'Largest export, all goods']);
});

test('nothing is put above something on screen: the first part waits for the names, the figures, the banners and the partners, then is drawn in one go', () => {
  assert.match(page, /if \(catalogueSettled\.value && p !== undefined && alerts && partners !== undefined\) drawn\.current = true;/);
  assert.match(page, /if \(p === undefined \|\| !drawn\.current\)\s+return \(\s+<>\s+\{head\}\s+<div class="panel-scroll" ref=\{text\}>\{catalogueSettled\.value && <Skeleton page lines=\{6\} \/>\}<\/div>/);
  // once drawn it stays drawn until the next country: a commodity selected meanwhile does not blank the page
  assert.match(page, /useEffect\(\(\) => \{\s+drawn\.current = false;\s+\}, \[id\]\);/);
  // the page loads the partners itself; their tables, which stand above the exports, load nothing that would come later
  assert.match(page, /const partners = usePartners\(\);/);
  const tables = view.slice(view.indexOf('function PartnerTables('), view.indexOf('function CountryInfra('));
  assert.ok(tables.length > 100);
  assert.doesNotMatch(tables, /useLoaded|loadPairs/);
  // a file that cannot be read does not hold the page: a failure settles it too
  const load = view.slice(view.indexOf('function usePartners('), view.indexOf('function PartnerTables('));
  assert.match(load, /loadPairs\(g\)\.catch\(\(\) => null\)/);
  assert.match(load, /loadCaveats\(\)\.catch\(\(\) => null\)/);
  assert.match(src('components/ui.tsx'), /load<Alert\[\]>\('freight\/alerts\.json'\)\.catch\(\(\) => \[\]\)/);
  assert.match(src('lib/data.ts'), /finally \{\s*catalogueSettled\.value = true;/);
});

test('the next country opens on its key figures, and the title still takes the focus of a page opened from the keyboard', () => {
  assert.match(page, /useLayoutEffect\(\(\) => \{\s+if \(text\.current\) text\.current\.scrollTop = 0;\s+\}, \[id\]\);/);
  assert.equal(page.match(/<div class="panel-scroll" ref=\{text\}>/g).length, page.match(/class="panel-scroll"/g).length, 'the text is the same element while the page loads and once it is drawn');
  // not by a key on the view: that takes the pressed link (a member state, the European Union) off the page before the panel has seen that it holds the focus (keyboardActivated)
  assert.match(src('components/DetailPanel.tsx'), /<CountryView id=\{s\.id\} \/>/);
});
