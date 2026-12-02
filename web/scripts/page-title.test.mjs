/**
 * The name of the tab and of the page shown (src/lib/title.ts), and where it is used: the brand is the page's og:site_name, never the document's
 * title (which is the long one on the home view), and the report and citation links name the page, never the long title.
 *
 *     node --test web/scripts/page-title.test.mjs
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { FALLBACK_BRAND, brandOf, tabTitle, pageName } from '../src/lib/title.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.resolve(here, rel), 'utf8');
const html = read('../index.html');
const BRAND = 'Commodity Flows Atlas';
const HOME = 'Commodity Flows Atlas: raw materials, trade and freight';

test('brandOf: the trimmed og:site_name, else the fallback', () => {
  assert.equal(brandOf('Some Atlas'), 'Some Atlas');
  assert.equal(brandOf('  Some Atlas \n'), 'Some Atlas');
  for (const none of [null, undefined, '', '   ']) assert.equal(brandOf(none), FALLBACK_BRAND, String(JSON.stringify(none)));
});

test('the fallback brand is the og:site_name of index.html', () => {
  const tag = html.match(/<meta\b[^>]*property="og:site_name"[^>]*>/)[0];
  assert.equal(FALLBACK_BRAND, /content="([^"]+)"/.exec(tag)[1]);
});

test('tabTitle: "<name> · <brand>" for a view that has a name, the home title otherwise', () => {
  assert.equal(tabTitle('Copper', BRAND, HOME), 'Copper · Commodity Flows Atlas');
  assert.equal(tabTitle('Freight', BRAND, HOME), 'Freight · Commodity Flows Atlas');
  assert.equal(tabTitle('Strait of Hormuz · chokepoint', BRAND, HOME), 'Strait of Hormuz · chokepoint · Commodity Flows Atlas');
  for (const none of [null, undefined, '']) assert.equal(tabTitle(none, BRAND, HOME), HOME);
});

test('pageName: the view\'s title, else the tab\'s title without the brand, else the brand', () => {
  // the view gave a title
  assert.equal(pageName('Copper', 'Whatever', BRAND), 'Copper');
  // a page that is still loading: the tab says "<name> · <brand>"
  assert.equal(pageName(null, 'Copper · Commodity Flows Atlas', BRAND), 'Copper');
  assert.equal(pageName(undefined, 'Copper · Commodity Flows Atlas', BRAND), 'Copper');
  assert.equal(pageName('', 'Copper · Commodity Flows Atlas', BRAND), 'Copper');
  // the home view: the long title is not a page's name
  assert.equal(pageName(null, HOME, BRAND), BRAND);
  assert.equal(pageName('', HOME, BRAND), BRAND);
  // a name that itself holds " · " is not cut in the middle
  assert.equal(pageName(null, 'Strait of Hormuz · chokepoint · Commodity Flows Atlas', BRAND), 'Strait of Hormuz · chokepoint');
  assert.equal(pageName('Strait of Hormuz · chokepoint', HOME, BRAND), 'Strait of Hormuz · chokepoint');
  // a title that is only the suffix names the atlas
  assert.equal(pageName(null, ' · Commodity Flows Atlas', BRAND), BRAND);
  // another brand
  assert.equal(pageName(null, 'Copper · Other Atlas', 'Other Atlas'), 'Copper');
  assert.equal(pageName(null, 'Copper · Commodity Flows Atlas', 'Other Atlas'), 'Other Atlas');
});

test('title.ts has no import and stores nothing', () => {
  const code = read('../src/lib/title.ts').replace(/\/\*[\s\S]*?\*\//g, '');
  assert.doesNotMatch(code, /^\s*import\b/m);
  assert.doesNotMatch(code, /\bdocument\b|\blocation\b|localStorage|sessionStorage/);
});

test('view.ts reads the brand with brandOf from og:site_name, never from the document title, and writes the tab title with tabTitle', () => {
  const view = read('../src/lib/view.ts').replace(/\/\/.*$/gm, '');
  assert.match(view, /import \{[^}]*\bbrandOf\b[^}]*\} from '\.\/title';/);
  assert.match(view, /const BRAND = brandOf\(document\.querySelector\('meta\[property="og:site_name"\]'\)\?\.getAttribute\('content'\)\);/);
  assert.match(view, /const HOME = document\.title;/);
  assert.equal((view.match(/document\.title/g) ?? []).length, 3, 'document.title is read for the home title and the page name and written once, nowhere else');
  assert.match(view, /document\.title = tabTitle\(name, BRAND, HOME\);/);
  assert.match(view, /export function currentPageName\(\): string \{\s*return pageName\(detailTitle\.peek\(\), document\.title, BRAND\);/);
  // the brand is never taken from the title
  assert.doesNotMatch(view, /BRAND\s*=\s*[^;]*document\.title/);
  assert.doesNotMatch(view, /SITE\b/);
});

test('the report link and the citation name the page with currentPageName, and no longer cut the title by a pattern', () => {
  for (const [file, importPath] of [['../src/components/ReportLink.tsx', '../lib/view'], ['../src/lib/cite.ts', './view']]) {
    const code = read(file).replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
    assert.match(code, new RegExp(`import \\{ currentPageName \\} from '${importPath.replace(/[./]/g, '\\$&')}';`), file);
    assert.match(code, /currentPageName\(\)/, file);
    assert.ok(!code.includes('/ · [^·]*$/'), `${file} still cuts the title by a pattern`);
    assert.doesNotMatch(code, /document\.title/, file);
    assert.doesNotMatch(code, /\bdetailTitle\b/, file);
  }
});
