/**
 * Tests of the size budgets of scripts/check-size.mjs, on folders built here: `node web/scripts/check-size.test.mjs`.
 * They cover the glyph files of the map's lettering (dist/glyphs), which are neither in assets/ nor in data/, and the static pages (every .html file
 * but the root page and 404.html, and pages.css).
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { BUDGET, measure } from './check-size.mjs';

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'check-size-test-'));
const dist = (name, files) => {
  const root = path.join(tmp, name);
  for (const [rel, size] of Object.entries(files)) {
    fs.mkdirSync(path.dirname(path.join(root, rel)), { recursive: true });
    fs.writeFileSync(path.join(root, rel), Buffer.alloc(size, 97));
  }
  return root;
};

// the glyph budget exists and is the sum over dist/glyphs/**
assert.ok(BUDGET.glyphs > 0, 'the glyphs budget exists');
{
  const root = dist('ok', { 'assets/x.js': 1000, 'glyphs/a/0-255.pbf': 40000, 'glyphs/a/LICENSE.txt': 5000, 'glyphs/b/256-511.pbf': 123 });
  const { m, problems } = measure(root);
  assert.equal(m.glyphs, 45123, 'every file of dist/glyphs is summed, in every folder');
  assert.equal(m.otherJs, 1000);
  assert.deepEqual(problems, []);
}

// a missing folder is 0, and the build is still a build
{
  const { m, problems } = measure(dist('none', { 'assets/x.js': 10 }));
  assert.equal(m.glyphs, 0);
  assert.deepEqual(problems, []);
}

// over the budget: reported, with the largest file's name
{
  const root = dist('over', { 'assets/x.js': 10, 'glyphs/a/0-255.pbf': BUDGET.glyphs + 1000, 'glyphs/a/LICENSE.txt': 100 });
  const { problems } = measure(root);
  assert.equal(problems.length, 1, problems.join('; '));
  assert.match(problems[0], /^glyphs: /);
  assert.match(problems[0], /over its budget of/);
  assert.match(problems[0], /glyphs\/a\/0-255\.pbf/);
}

// exactly the budget is not over it
{
  const { problems } = measure(dist('edge', { 'assets/x.js': 10, 'glyphs/a/0-255.pbf': BUDGET.glyphs }));
  assert.deepEqual(problems, []);
}

// the font files of dist/assets have a budget of their own: the sum of the .woff and .woff2 files
assert.ok(BUDGET.fonts > 0, 'the fonts budget exists');
assert.equal(BUDGET.fonts % (100 * 1000), 0, 'the fonts budget is a multiple of 100 kB');
{
  const { m, problems } = measure(dist('fonts-ok', { 'assets/x.js': 10, 'assets/a.woff2': 300000, 'assets/b.woff': 1000 }));
  assert.equal(m.fonts, 301000, 'every .woff and .woff2 file of assets/ is summed');
  assert.deepEqual(problems, []);
}
{
  const { problems } = measure(dist('fonts-over', { 'assets/x.js': 10, 'assets/a.woff2': BUDGET.fonts + 1 }));
  assert.equal(problems.length, 1, problems.join('; '));
  assert.match(problems[0], /^fonts: /);
}

// the static pages: the sum of every .html file other than the root index.html and 404.html, plus pages.css; the largest of those files on its own line
assert.ok(BUDGET.pages > 0 && BUDGET.pageFile > 0 && BUDGET.pageFile < BUDGET.pages, 'the two page budgets exist');
// set from a build plus a fifth, rounded up to 100 kB for the total and to 10 kB for one page (the reason is written beside them)
assert.equal(BUDGET.pages % (100 * 1000), 0, 'the total of the pages is a multiple of 100 kB');
assert.equal(BUDGET.pageFile % (10 * 1000), 0, 'the largest page is a multiple of 10 kB');
{
  const root = dist('pages', {
    'assets/x.js': 10,
    'index.html': 9000,
    '404.html': 3000,
    'pages.css': 2000,
    'commodity/copper/index.html': 6000,
    'passage/hormuz/index.html': 8000,
    'vessel-class/capesize/index.html': 5000,
    // the app's own folders are not searched: a file named like a page in data/ is not a page
    'data/x/index.html': 30000,
    'glyphs/a/index.html': 30000,
  });
  const { m, problems } = measure(root);
  assert.equal(m.pages, 6000 + 8000 + 5000 + 2000, 'the pages and pages.css, not the root page, 404.html or the app folders');
  assert.equal(m.pageFile, 8000, 'the largest page');
  assert.deepEqual(problems, []);
}

// a build with no page measures 0 on both lines, and a build with only the fallback files is still a build
{
  const { m, problems } = measure(dist('nopages', { 'assets/x.js': 10, 'index.html': 500, '404.html': 500 }));
  assert.equal(m.pages, 0);
  assert.equal(m.pageFile, 0);
  assert.deepEqual(problems, []);
}

// the total over its budget: reported on its own, with no page named; one page over its own budget: reported with the page's name
{
  // pages that are each exactly at the largest-page budget, in a number whose sum passes the total
  const n = Math.floor(BUDGET.pages / BUDGET.pageFile) + 1;
  const many = Object.fromEntries(Array.from({ length: n }, (_, i) => [`commodity/c${i}/index.html`, BUDGET.pageFile]));
  const { problems } = measure(dist('pages-over', { 'assets/x.js': 10, ...many }));
  assert.ok(problems.some((p) => /^pages: .*over its budget of/.test(p)), problems.join('; '));
  assert.ok(!problems.some((p) => /^pageFile: /.test(p)), 'each page is under the largest-page budget');
}
{
  const { problems } = measure(dist('page-over', { 'assets/x.js': 10, 'passage/hormuz/index.html': BUDGET.pageFile + 1, 'passage/suez/index.html': 100 }));
  assert.equal(problems.length, 1, problems.join('; '));
  assert.match(problems[0], /^pageFile: /);
  assert.match(problems[0], /passage\/hormuz\/index\.html/);
}

// exactly the budget is not over it, on both lines
{
  const { m, problems } = measure(dist('pages-edge', { 'assets/x.js': 10, 'pages.css': BUDGET.pages - BUDGET.pageFile, 'commodity/c/index.html': BUDGET.pageFile }));
  assert.equal(m.pages, BUDGET.pages);
  assert.equal(m.pageFile, BUDGET.pageFile);
  assert.deepEqual(problems, []);
}

fs.rmSync(tmp, { recursive: true, force: true });
console.log('check-size: ok');
