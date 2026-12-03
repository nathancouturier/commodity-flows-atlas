/**
 * Where the monthly layer may and may not appear: never on a static page the build writes, never as a file to download, never in the browser's storage, and nothing it
 * prints is an order to the visitor. The words of the blocks and of the two About items are read from the source with the TypeScript parser (JSX text, string and
 * template literals), so that a sentence added to a component is scanned without anyone listing it.
 *
 *     node --test web/scripts/monthly-trade-scope.test.mjs
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';
import { licenceAllows } from '../src/lib/licence.ts';
import { printable, sourceReason } from '../src/lib/pageFacts.ts';
import { MONTHLY_DISCLAIMER } from '../src/lib/monthlyTrade.ts';
import { buildPages, readSiteData } from './pages.mjs';
import { breaks } from './text-rules.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '..', '..');
const src = path.join(repo, 'web', 'src');
const read = (...p) => fs.readFileSync(path.join(repo, ...p), 'utf8');
const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));
const flat = (t) => t.replace(/\s+/g, ' ').trim();

const registry = JSON.parse(read('data', 'sources.json'));
const entry = registry.find((s) => s.id === 'eurostat-comext');

// ---------------------------------------------------------------- the registry's rule

test('the entry of the layer is in the registry and the rule that decides what a page may print and what a button may download says no to it', () => {
  assert.ok(entry, 'eurostat-comext is in the registry');
  assert.equal(licenceAllows(entry.licence), false, 'no CSV of the monthly figures');
  assert.equal(licenceAllows(entry.licence.replace(/\(terms to be confirmed\)/g, '')), false, 'the text names no permission, with or without its reservation');
  assert.equal(printable(entry), false, 'no static page prints the monthly figures');
  assert.equal(sourceReason('eurostat-comext', Object.fromEntries(registry.map((s) => [s.id, s]))), 'no permission');
});

// ---------------------------------------------------------------- the static pages

const files = walk(src).filter((f) => /\.tsx?$/.test(f)).map((f) => path.relative(src, f).split(path.sep).join('/'));

test('nothing that writes a static page reads the monthly folder, and nothing of the build names the block', () => {
  for (const f of ['pages.mjs', 'site-build.mjs', 'pages-checks.mjs']) {
    const text = read('web', 'scripts', f);
    assert.ok(!/lanes-monthly|MonthlyTrade|monthlyTrade|eurostat-comext/.test(text), f);
  }
  for (const f of ['lib/pageFacts.ts', 'lib/figureText.ts']) assert.ok(!/lanes-monthly|eurostat-comext/.test(read('web', 'src', f)), f);
  const site = readSiteData(repo);
  assert.ok(!Object.keys(site).some((k) => /monthly/i.test(k)), 'the data the generator reads');
});

test('no static page the generator writes holds the block, its words, its source or its disclaimer', () => {
  const built = buildPages(readSiteData(repo));
  assert.ok(built.pages.length > 100, `${built.pages.length} pages`);
  const found = [];
  for (const [file, html] of built.files) {
    const text = flat(String(html).replace(/<[^>]*>/g, ' ').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'"));
    for (const w of ['Latest months', 'as declared', 'eurostat-comext', 'Eurostat Comext', 'DS-045409', MONTHLY_DISCLAIMER, 'monthly, to ']) if (text.includes(w) || String(html).includes(w)) found.push(`${file}: ${w}`);
  }
  assert.deepEqual(found, []);
});

// ---------------------------------------------------------------- no download, nothing stored

test('the folder of the monthly files is read by the block alone: no CSV builder, no table of a page, no download reads it', () => {
  const readers = files.filter((f) => read('web', 'src', f).includes('lanes-monthly'));
  assert.deepEqual(readers, ['components/MonthlyTrade.tsx', 'types.ts'].filter((f) => readers.includes(f)));
  assert.ok(readers.includes('components/MonthlyTrade.tsx'));
  const types = read('web', 'src', 'types.ts');
  // the one mention in types.ts is a comment or a type's name, never a path that a CSV could read
  for (const line of types.split('\n').filter((l) => l.includes('lanes-monthly'))) assert.ok(/^\s*(\/\/|\*|\/\*)/.test(line), line);
});

test('the blocks hold no button of a download and no CsvAction', () => {
  for (const f of ['components/MonthlyTrade.tsx', 'lib/monthlyTrade.ts']) {
    const text = read('web', 'src', f);
    assert.ok(!/CsvAction|downloadMonthly|downloadCsv|\bdownload\b|\.csv|text\/csv|Blob\(|createObjectURL/i.test(text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '')), f);
  }
});

test('the block and its module use no browser storage, no cookie, no address of their own and no database', () => {
  for (const f of ['components/MonthlyTrade.tsx', 'lib/monthlyTrade.ts']) {
    const text = read('web', 'src', f);
    for (const w of ['localStorage', 'sessionStorage', 'indexedDB', 'document.cookie', 'caches.', 'serviceWorker', 'window.name', 'location.hash', 'history.pushState', 'history.replaceState']) assert.ok(!text.includes(w), `${f}: ${w}`);
  }
});

// ---------------------------------------------------------------- the words

/** Every piece of text a source file would print or hand to a person: JSX text, string literals and template literals (each `${...}` put aside as X). */
function texts(file) {
  const text = read('web', 'src', file);
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, file.endsWith('x') ? ts.ScriptKind.TSX : ts.ScriptKind.TS);
  const out = [];
  const SKIP_ATTR = new Set(['class', 'className', 'role', 'key', 'style', 'aria-pressed', 'aria-expanded', 'type', 'href', 'target', 'rel']);
  const visit = (n) => {
    if (ts.isImportDeclaration(n) || ts.isImportTypeNode(n) || ts.isTypeNode(n) || ts.isInterfaceDeclaration(n) || ts.isTypeAliasDeclaration(n)) return;
    if (ts.isJsxAttribute(n) && SKIP_ATTR.has(n.name.getText(sf))) return;
    if (ts.isJsxText(n)) { const t = flat(n.getText(sf)); if (/[A-Za-z]/.test(t)) out.push(t); return; }
    if (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) { if (/[A-Za-z]/.test(n.text)) out.push(n.text); return; }
    if (ts.isTemplateExpression(n)) {
      out.push(n.head.text + n.templateSpans.map((s) => `X${s.literal.text}`).join(''));
      n.templateSpans.forEach((s) => visit(s.expression));
      return;
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
  return out.map((t) => flat(t)).filter(Boolean);
}

// the labels of a control that the other monthly tables carry as they are: a button's name, not a sentence that tells the visitor what to do
const CONTROL_LABELS = [/^Show all \(X\)$/, /^Show fewer$/];

/** The pieces of a source file that are sentences or labels: code words (a folder, a key, a unit symbol) are not scanned for a verb at their start. */
const sentences = (file) => texts(file).filter((t) => /[A-Za-z]{3}/.test(t) && !CONTROL_LABELS.some((re) => re.test(t)) && !/^[a-z][\w/.-]*$/.test(t));

test('the strings of the two blocks tell the visitor nothing to do: none starts with a verb of the list, none holds you, your, please, should, try, note that, public domain, open licence or free to reuse', () => {
  const all = [...sentences('components/MonthlyTrade.tsx'), ...sentences('lib/monthlyTrade.ts')];
  assert.ok(all.length > 40, `${all.length} strings`);
  for (const words of ['Customs statistics of one country', 'No quantity recorded', 'No figure', 'none recorded', 'Last 12 months', 'Latest months, as declared', 'declares them', 'Each reporter declares its own trade', 'Atlas calc: sum of the monthly figures of X', MONTHLY_DISCLAIMER]) {
    assert.ok(all.some((t) => t.includes(words)), `the scan sees: ${words}`);
  }
  const found = [];
  for (const t of all) for (const b of breaks(t, { digits: true })) found.push(`${t} => ${b}`);
  assert.deepEqual(found, []);
});

test('the two items of the About window are read the same way: a fact each, no order, no figure but the dataset code', () => {
  const about = read('web', 'src', 'components', 'AboutDialog.tsx');
  const sf = ts.createSourceFile('AboutDialog.tsx', about, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  const items = [];
  const visit = (n) => {
    if (ts.isJsxElement(n) && n.openingElement.tagName.getText(sf) === 'li') {
      const raw = n.getText(sf);
      if (raw.includes('Latest months of trade.') || raw.includes('The latest months of some lanes are the monthly customs statistics')) {
        const parts = [];
        const inner = (m) => {
          if (ts.isJsxText(m)) parts.push(m.getText(sf));
          else if (ts.isJsxExpression(m) && m.expression?.getText(sf) === 'MONTHLY_DISCLAIMER') parts.push(MONTHLY_DISCLAIMER);
          else ts.forEachChild(m, inner);
        };
        ts.forEachChild(n, inner);
        items.push(flat(parts.join(' ')));
      }
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
  assert.equal(items.length, 2);
  for (const t of items) {
    assert.deepEqual(breaks(t.replace('DS-045409', 'the dataset'), { digits: false }), [], t);
    assert.ok(!/[Ss]ee |click|choose|select/.test(t), t);
  }
  assert.ok(items[0].startsWith('Latest months of trade.') && items[0].includes(MONTHLY_DISCLAIMER));
});

test('every source of a reporter in the monthly files is named in the About item "Latest months of trade", with what it is, and the registry says the same of each', () => {
  const about = read('web', 'src', 'components', 'AboutDialog.tsx');
  const sf = ts.createSourceFile('AboutDialog.tsx', about, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  let item = '';
  const visit = (n) => {
    if (ts.isJsxElement(n) && n.openingElement.tagName.getText(sf) === 'li' && n.getText(sf).includes('Latest months of trade.')) {
      const parts = [];
      const inner = (m) => {
        if (ts.isJsxText(m)) parts.push(m.getText(sf));
        else if (ts.isJsxExpression(m) && m.expression?.getText(sf) === 'MONTHLY_DISCLAIMER') parts.push(MONTHLY_DISCLAIMER);
        else ts.forEachChild(m, inner);
      };
      ts.forEachChild(n, inner);
      item = flat(parts.join(' ').replace(/&apos;/g, "'"));
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
  assert.ok(item, 'the item is there');
  // what the item says of each source: the words that name it and what it is, and the words of the registry's own name and publisher that they come from
  const named = {
    'eurostat-comext': { item: ['Eurostat, Comext dataset DS-045409, customised by reporter, product and partner', 'the imports of the European Union and of its member states'], registry: ['Comext', 'DS-045409', 'customised by reporter, product and partner'], publisher: 'Eurostat' },
    'census-trade-monthly': { item: ["the US Census Bureau's monthly export and import files", 'the Bureau is cited as the source of the original data only: the sums, the conversions and the estimates are the atlas\'s'], registry: ['monthly export files (EXDB) and import files (IMDB)'], publisher: 'Census Bureau' },
    'comtrade-monthly': { item: ["UN Comtrade (India's imports, read by hand)"], registry: ['UN Comtrade', 'India', 'imports by partner'], publisher: 'UN Comtrade' },
  };
  const used = new Set();
  for (const g of JSON.parse(read('data', 'freight', 'lanes-monthly', 'index.json')).groups) for (const r of JSON.parse(read('data', 'freight', 'lanes-monthly', `${g}.json`)).reporters) used.add(r.s);
  assert.ok(used.size >= 3, 'the files hold the three sources');
  for (const id of used) {
    assert.ok(named[id], `a source of the files that the item does not name: ${id}`);
    const reg = registry.find((s) => s.id === id);
    assert.ok(reg, id);
    for (const w of named[id].item) assert.ok(item.includes(w), `${id}: the item says "${w}"`);
    for (const w of named[id].registry) assert.ok(reg.name.includes(w), `${id}: the registry's name says "${w}"`);
    assert.ok(reg.publisher.includes(named[id].publisher), `${id}: the publisher`);
  }
  assert.ok(item.includes('Converted and summed by the atlas; the source line of each block gives the date its source was read.'));
  assert.ok(item.endsWith(MONTHLY_DISCLAIMER), 'Eurostat\'s sentence follows, as before');
});
