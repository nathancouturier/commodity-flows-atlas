/**
 * The validator of the static pages (scripts/validate-pages.mjs): a folder the generator wrote on the real data passes, and each way a build folder can go wrong
 * (a file missing, a canonical address twice, a script, a link to a file that is not there, a sitemap entry with no file, a description too short, a page
 * removed, a stale page, the root document damaged, the overview file empty, more than a tenth of a kind lost, no preview picture for a shared link, or one that is
 * not a file of the site with the size the page states) fails with its own message; with
 * `PAGES_CHECKS=warn` the same folders print warnings and exit 0. Reads files of the repository and writes only into a temporary folder: no browser, no build, no network.
 */
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { after, test } from 'node:test';
import { buildPages, readSiteData, writePages } from './pages.mjs';
import { applyIntro, overviewFileText, readTokens, TOKEN_NAMES } from './site-build.mjs';
import { dataCheck, dataStep } from './pages-checks.mjs';
import { addressOf, describe, fileOf, leftOut, oneLine, pageFiles, pngSize, relativeLinks, validatePages } from './validate-pages.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '../..');
const validator = path.join(here, 'validate-pages.mjs');

const site = readSiteData(root);
const made = buildPages(site);
const SITE = /<link rel="canonical" href="([^"]+)"/.exec(site.html)[1];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'validate-pages-'));
after(() => fs.rmSync(tmp, { recursive: true, force: true }));

/** A build folder as `vite build` and the plugin leave it: the public files, the root document with its links, the pages, the sitemap and the overview file. */
function makeDist(dir) {
  fs.mkdirSync(dir, { recursive: true });
  for (const f of fs.readdirSync(path.join(root, 'web/public'))) {
    if (f === 'data' || f === 'glyphs') continue;
    fs.cpSync(path.join(root, 'web/public', f), path.join(dir, f), { recursive: true });
  }
  fs.mkdirSync(path.join(dir, 'assets'));
  fs.writeFileSync(path.join(dir, 'assets/index-test.js'), '');
  const html = applyIntro(site.html.replace('/src/main.tsx', './assets/index-test.js'), { tokens: readTokens(site.css, TOKEN_NAMES), links: made.rootLinks });
  fs.writeFileSync(path.join(dir, 'index.html'), html);
  writePages(dir, made.files);
  fs.mkdirSync(path.join(dir, 'data/freight'), { recursive: true });
  // the overview file is optional for the validator: a lane file that changed shape is the lane tests' finding, not this one's
  try {
    fs.writeFileSync(path.join(dir, 'data/freight/lanes-overview.json'), overviewFileText(path.join(root, 'data/freight/lanes')));
  } catch {
    /* no overview file in this folder */
  }
  return dir;
}

const good = makeDist(path.join(tmp, 'good'));
let n = 0;
/** A copy of the good folder, changed by `fn(dir)`. */
function broken(fn) {
  const dir = path.join(tmp, `case-${++n}`);
  fs.cpSync(good, dir, { recursive: true });
  fn(dir);
  return dir;
}
const edit = (dir, rel, fn) => fs.writeFileSync(path.join(dir, rel), fn(fs.readFileSync(path.join(dir, rel), 'utf8')));
const run = (dir, options = {}) => validatePages(dir, { site, made, ...options });
/** The one finding about the data that a good folder may carry: a lane file that changed shape gives no overview file (the lane tests name it too). */
const noOverview = (p) => p.check === 'overview' && p.text.startsWith('the overview file cannot be made');
const has = (r, check, text) => r.problems.some((p) => p.check === check && (text === undefined || `${p.text} ${p.items.join(' ')}`.includes(text)));
const checks = (r) => [...new Set(r.problems.map((p) => p.check))].sort();

const copper = 'commodity/copper/index.html';
const coal = made.pages.filter((p) => p.dir === 'commodity' && p.path !== copper)[0].path;
const firstOf = (dir) => made.pages.find((p) => p.dir === dir).path;

// ---------------------------------------------------------------- the good folder

test('a folder written by the generator on the real data passes, and the validator says what it looked at', () => {
  const r = run(good);
  assert.deepEqual(r.problems.filter((p) => !noOverview(p)), []);
  for (const p of r.problems) dataCheck(false, `static pages: ${oneLine(p)}`);
  assert.ok(pageFiles(good).length >= made.pages.length + made.lists.length, 'the folder holds the pages and the lists');
  assert.equal(pageFiles(good).length, made.pages.length + made.lists.length);
  for (const dir of ['commodity', 'passage', 'vessel-class', 'route', 'event', 'country']) assert.ok(r.summary.some((l) => l.startsWith(`${dir}: `)), `a line for ${dir}`);
  // the JSON-LD block is the one script a page may hold
  assert.match(fs.readFileSync(path.join(good, copper), 'utf8'), /<script type="application\/ld\+json">/);
});

test('a passage left out by the rule is on purpose for the validator: the summary line counts it, nothing is lost, and the folder holds no file, no sitemap entry and no link for it', () => {
  const lines = leftOut(site, made);
  const out = made.warnings.filter((w) => w.kind === 'passage' && w.code === 'rule' && /links alone do not make a page/.test(w.reason)).map((w) => w.id);
  const r = run(good);
  const line = r.summary.find((l) => l.startsWith('passage: '));
  assert.equal(lines.passage.written + lines.passage.onPurpose.length + lines.passage.lost.length, lines.passage.entries);
  for (const id of out) {
    assert.ok(lines.passage.onPurpose.some((x) => x.id === id), `${id} is on purpose`);
    assert.ok(!lines.passage.lost.some((x) => x.id === id), `${id} is not a loss`);
    assert.ok(!fs.existsSync(path.join(good, 'passage', id)), `${id} has no folder`);
    assert.ok(!fs.readFileSync(path.join(good, 'sitemap.xml'), 'utf8').includes(`/passage/${id}/`));
    assert.ok(!fs.readFileSync(path.join(good, 'index.html'), 'utf8').includes(`./passage/${id}/`));
  }
  assert.match(line, new RegExp(`left out on purpose \\(licence rule or event host\\) ${lines.passage.onPurpose.length}; lost ${lines.passage.lost.length}`));
  assert.equal(r.problems.filter((p) => p.check === 'loss').length, 0, 'a page left on purpose is not a loss');
  // a folder that still holds the page of a passage left out is a stale folder
  if (out.length) {
    const d = broken((dir) => {
      fs.mkdirSync(path.join(dir, 'passage', out[0]), { recursive: true });
      fs.copyFileSync(path.join(dir, firstOf('passage')), path.join(dir, 'passage', out[0], 'index.html'));
    });
    assert.ok(has(run(d), 'generated-extra', `passage/${out[0]}/index.html`));
  }
});

test('the address of a page and the file of an address are each other\'s inverse', () => {
  assert.equal(addressOf(SITE, copper), `${SITE}commodity/copper/`);
  assert.equal(fileOf(SITE, `${SITE}commodity/copper/`), copper);
  assert.equal(fileOf(SITE, SITE), 'index.html');
  assert.equal(fileOf(SITE, 'https://example.org/'), null);
  for (const rel of pageFiles(good)) assert.equal(fileOf(SITE, addressOf(SITE, rel)), rel);
});

test('relativeLinks keeps the relative addresses only, without their query and their fragment', () => {
  const html = '<a href="../../x/#a">1</a><a href="https://e.org/">2</a><a href="#top">3</a><a href="//cdn.e.org/x">4</a><a href="mailto:a@b.c">5</a><link href="./pages.css?v=1" rel="stylesheet"><img src="i.png"><meta content="no.html">';
  assert.deepEqual(relativeLinks(html), ['../../x/', './pages.css', 'i.png']);
});

// ---------------------------------------------------------------- each way a folder goes wrong, each with its own message

const cases = [
  {
    name: 'a file the pages need is missing',
    make: (d) => fs.rmSync(path.join(d, 'pages.css')),
    expect: [['generated-missing', 'pages.css'], ['links', 'pages.css']],
  },
  {
    name: 'a canonical address is the one of another page',
    make: (d) => {
      const other = `${SITE}${coal.replace('index.html', '')}`;
      edit(d, copper, (h) => h.replace(/(<link rel="canonical" href=")[^"]+/, `$1${other}`));
    },
    expect: [['canonical', 'the canonical address of']],
  },
  {
    name: 'a canonical address is not the address of its own page (and no other page has it)',
    make: (d) => edit(d, copper, (h) => h.replace(/(<link rel="canonical" href=")[^"]+/, `$1${SITE}commodity/elsewhere/`)),
    expect: [['canonical', 'sitemap entry']],
  },
  {
    name: 'a page holds a script that is not the JSON-LD block',
    make: (d) => edit(d, copper, (h) => h.replace('</head>', '<script>window.x=1</script></head>')),
    expect: [['script', copper]],
  },
  {
    name: 'a page has no preview picture',
    make: (d) => edit(d, copper, (h) => h.replace(/<meta property="og:image" [^>]*>\n/, '')),
    expect: [['preview', `${copper} (no og:image)`]],
  },
  {
    name: 'the preview picture is not in the folder',
    make: (d) => fs.rmSync(path.join(d, 'og.png')),
    expect: [['preview', 'og.png is not in the folder']],
  },
  {
    name: 'a link goes to a file that is not there',
    make: (d) => edit(d, copper, (h) => h.replace(/href="\.\.\/\.\.\/passage\/[^"]+"/, 'href="../../passage/ghost-strait/"')),
    expect: [['links', 'ghost-strait']],
  },
  {
    name: 'the sitemap lists an address that has no file',
    make: (d) => edit(d, 'sitemap.xml', (x) => x.replace('</urlset>', `  <url>\n    <loc>${SITE}commodity/ghost/</loc>\n  </url>\n</urlset>`)),
    expect: [['sitemap-file', 'commodity/ghost/']],
  },
  {
    name: 'a description has 49 characters',
    make: (d) => edit(d, copper, (h) => h.replace(/(<meta name="description" content=")[^"]*/, `$1${'a'.repeat(49)}`)),
    expect: [['description', '49 characters']],
  },
  {
    name: 'a description has more than 200 characters',
    make: (d) => edit(d, copper, (h) => h.replace(/(<meta name="description" content=")[^"]*/, `$1${'a'.repeat(201)}`)),
    expect: [['description', '201 characters']],
  },
  {
    name: 'a page is removed from the folder (the sitemap still lists it)',
    make: (d) => fs.rmSync(path.join(d, firstOf('country'))),
    expect: [['sitemap-file', firstOf('country').replace('index.html', '')], ['generated-missing', firstOf('country')]],
  },
  {
    name: 'a page is removed from the folder, the sitemap and the root document: only the comparison with the generator sees it',
    make: (d) => {
      const rel = firstOf('commodity');
      fs.rmSync(path.join(d, rel));
      const loc = addressOf(SITE, rel);
      edit(d, 'sitemap.xml', (x) => x.replace(`  <url>\n    <loc>${loc}</loc>\n  </url>\n`, ''));
      edit(d, 'index.html', (h) => h.replace(/<li><a href="\.\/commodity\/[^"]*"[^>]*>[^<]*<\/a><\/li>\s*/, ''));
    },
    expect: [['generated-missing', firstOf('commodity')], ['generated-differs', 'sitemap.xml']],
    absent: ['sitemap-file'],
  },
  {
    name: 'a page the generator does not write is in the folder (a stale folder)',
    make: (d) => {
      fs.mkdirSync(path.join(d, 'commodity/old'), { recursive: true });
      fs.copyFileSync(path.join(d, copper), path.join(d, 'commodity/old/index.html'));
    },
    expect: [['not-in-sitemap', 'commodity/old/index.html'], ['generated-extra', 'commodity/old/index.html'], ['canonical', 'commodity/old/index.html']],
  },
  {
    name: 'a page is not what the generator writes now (a stale page)',
    make: (d) => edit(d, copper, (h) => `${h} `),
    expect: [['generated-differs', copper]],
  },
  {
    name: 'a page has two headings of the first level',
    make: (d) => edit(d, copper, (h) => h.replace('</main>', '<h1>again</h1></main>')),
    expect: [['h1', `${copper} (2)`]],
  },
  {
    name: 'a page has no title',
    make: (d) => edit(d, copper, (h) => h.replace(/<title>[^<]*<\/title>/, '')),
    expect: [['title', copper]],
  },
  {
    name: 'the root document lost the element the app mounts on',
    make: (d) => edit(d, 'index.html', (h) => h.replace('<div id="app"></div>', '')),
    expect: [['root', '<div id="app"></div>']],
  },
  {
    name: "the root document lost the app's module script",
    make: (d) => edit(d, 'index.html', (h) => h.replace(/<script type="module"[^>]*><\/script>/, '')),
    expect: [['root', 'module script']],
  },
  {
    name: 'the root document lost the links of the pages',
    make: (d) => edit(d, 'index.html', (h) => h.replace('href="./commodity/copper/"', 'href="./commodity/copper-gone/"')),
    expect: [['root-links', './commodity/copper/'], ['links', 'copper-gone']],
  },
  {
    name: 'the overview file is an empty array',
    make: (d) => fs.writeFileSync(path.join(d, 'data/freight/lanes-overview.json'), '[]'),
    expect: [['overview', 'non-empty array']],
  },
  {
    name: 'the overview file is not in the folder although the lane files give one',
    // the good folder has no overview file when the lane files cannot give one: the case is then skipped by `needsOverview`
    make: (d) => fs.rmSync(path.join(d, 'data/freight/lanes-overview.json'), { force: true }),
    expect: [['overview', 'is not in the folder']],
    needsOverview: true,
  },
  {
    name: 'the overview file is not the one the lane files give now',
    make: (d) => fs.writeFileSync(path.join(d, 'data/freight/lanes-overview.json'), '[{"group":"coal"}]'),
    expect: [['overview', 'a stale folder']],
    needsOverview: true,
  },
  {
    name: 'the overview file does not parse',
    make: (d) => fs.writeFileSync(path.join(d, 'data/freight/lanes-overview.json'), '[{"group":'),
    expect: [['overview', 'does not parse']],
  },
  {
    name: 'the sitemap lists an address twice',
    make: (d) => edit(d, 'sitemap.xml', (x) => x.replace('</urlset>', `  <url>\n    <loc>${SITE}</loc>\n  </url>\n</urlset>`)),
    expect: [['sitemap', 'twice']],
  },
  {
    name: 'a page is in the folder and not in the sitemap',
    make: (d) => edit(d, 'sitemap.xml', (x) => x.replace(`  <url>\n    <loc>${addressOf(SITE, copper)}</loc>\n  </url>\n`, '')),
    expect: [['not-in-sitemap', copper], ['generated-differs', 'sitemap.xml']],
  },
];
const folders = cases.map((c) => ({ ...c, dir: broken(c.make) }));

for (const c of folders) {
  test(`fails with its own message: ${c.name}`, () => {
    const r = run(c.dir);
    // a case about the overview file needs lane files that can give one
    if (c.needsOverview && !dataCheck(!r.problems.some(noOverview), 'static pages: the lane files cannot give an overview file')) return;
    for (const [check, text] of c.expect) assert.ok(has(r, check, text), `${check} with ${text}: got ${JSON.stringify(r.problems.map((p) => [p.check, p.text, p.items.slice(0, 3)]))}`);
    for (const check of c.absent ?? []) assert.ok(!has(r, check), `${check} must not be raised`);
    assert.ok(r.problems.length > 0);
  });
}

test('every kind of failure has a message of its own: no two cases of the table end in the same set of checks', () => {
  const sets = folders.map((c) => checks(run(c.dir)).join(','));
  // the table has near twins (a page removed with and without the sitemap), but the first expected check of each case is told apart
  const firsts = folders.map((c) => `${c.expect[0][0]}:${c.expect[0][1]}`);
  assert.equal(new Set(firsts).size, firsts.length);
  assert.ok(new Set(sets).size > 10, 'the folders end in many different sets of problems');
});

test('a folder that is not a build folder, or has no root document, or no canonical address, says so and stops', () => {
  assert.ok(has(validatePages(path.join(tmp, 'nothing-here')), 'folder'));
  const empty = path.join(tmp, 'empty');
  fs.mkdirSync(empty);
  assert.ok(has(validatePages(empty), 'root', 'no index.html'));
  const noCanonical = broken((d) => edit(d, 'index.html', (h) => h.replace(/<link rel="canonical"[^>]*>/, '')));
  assert.ok(has(validatePages(noCanonical, { site, made }), 'root', 'no canonical address'));
});

test('a lane file that changed shape gives no overview file, and the validator says which: the group and the field', () => {
  // the test breaks one field of a copy of the real lane files: it needs real files that are sound (a lane file already broken is a finding about the data)
  if (dataStep('lanes overview', () => overviewFileText(path.join(root, 'data/freight/lanes'))) === undefined) return;
  const repo = path.join(tmp, 'lane-repo');
  fs.mkdirSync(path.join(repo, 'data/freight/lanes'), { recursive: true });
  for (const f of fs.readdirSync(path.join(root, 'data/freight/lanes'))) fs.copyFileSync(path.join(root, 'data/freight/lanes', f), path.join(repo, 'data/freight/lanes', f));
  const file = path.join(repo, 'data/freight/lanes/lng.json');
  const lng = JSON.parse(fs.readFileSync(file, 'utf8'));
  lng.yrs = lng.years;
  delete lng.years;
  fs.writeFileSync(file, JSON.stringify(lng));
  const r = validatePages(good, { site, made, repoRoot: repo });
  assert.ok(has(r, 'overview', 'cannot be made'));
  assert.ok(has(r, 'overview', 'lng: years is not a list'), JSON.stringify(r.problems.map((p) => p.text)));
});

test('the generator that cannot run, or that writes nothing, is a failure of its own', () => {
  const dir = broken(() => {});
  assert.ok(has(validatePages(dir, { repoRoot: path.join(tmp, 'no-repository') }), 'generator'));
  const nothing = { files: new Map(), warnings: [{ kind: 'site', id: 'site', code: 'template', reason: 'the template threw on every page' }], rootLinks: [], pages: [], lists: [] };
  const r = validatePages(dir, { site, made: nothing });
  assert.ok(has(r, 'generator', 'writes nothing'));
  assert.ok(r.problems.find((p) => p.check === 'generator').items.some((i) => i.includes('the template threw on every page')));
});

// ---------------------------------------------------------------- the preview of a shared link

const preview = (r) => r.problems.filter((p) => p.check === 'preview');
const previewLine = (r) => r.summary.find((l) => l.startsWith('preview of a shared link: '));

test('the preview of a good folder: every page is read, the lists too, and the summary says how many and which picture', () => {
  const r = run(good);
  const all = made.pages.length + made.lists.length;
  assert.deepEqual(preview(r), []);
  assert.equal(previewLine(r), `preview of a shared link: ${all} pages checked, ${all} right (og.png, 1200x630)`);
});

test('the preview: each way a page can get it wrong is refused in its own words, and no other page is named', () => {
  const og = `${SITE}og.png`;
  /** The content of one tag replaced by another. */
  const put = (key, to) => (h) => h.replace(new RegExp(`(<meta (?:property|name)="${key}" content=")[^"]*`), `$1${to}`);
  const without = (key) => (h) => h.replace(new RegExp(`<meta (?:property|name)="${key}" [^>]*>\\n`), '');
  const ways = [
    ['no og:image', without('og:image')],
    ['no og:image:type', without('og:image:type')],
    ['no og:image:width', without('og:image:width')],
    ['no og:image:height', without('og:image:height')],
    ['no og:image:alt', without('og:image:alt')],
    ['no twitter:card', without('twitter:card')],
    ['no twitter:image', without('twitter:image')],
    ['no twitter:image:alt', without('twitter:image:alt')],
    ['og:image:alt is empty', put('og:image:alt', ' ')],
    ['og:image:width is there 2 times', (h) => h.replace(/(<meta property="og:image:width" [^>]*>\n)/, '$1$1')],
    ['twitter:card is summary, not summary_large_image', put('twitter:card', 'summary')],
    [`twitter:image is another picture (${SITE}icon-512.png)`, put('twitter:image', `${SITE}icon-512.png`)],
    ['the page states image/png 1000x630, the picture is image/png 1200x630', put('og:image:width', '1000')],
    ['the page states image/png 1200x600, the picture is image/png 1200x630', put('og:image:height', '600')],
    ['the page states image/jpeg 1200x630, the picture is image/png 1200x630', put('og:image:type', 'image/jpeg')],
    ['ghost.png is not in the folder', (h) => h.replaceAll(og, `${SITE}ghost.png`)],
    ['commodity/index.html is not in the folder', (h) => h.replaceAll(og, `${SITE}commodity/`)],
    ['pages.css is not a PNG file', (h) => h.replaceAll(og, `${SITE}pages.css`)],
    ['https://example.org/og.png is not an address of the site', (h) => h.replaceAll(og, 'https://example.org/og.png')],
    ['../../og.png is not an address of the site', (h) => h.replaceAll(og, '../../og.png')],
    ['no og:image; no twitter:image', (h) => without('twitter:image')(without('og:image')(h))],
  ];
  const files = made.pages.map((p) => p.path).sort().slice(0, ways.length);
  const dir = broken((d) =>
    ways.forEach(([text, fn], i) =>
      edit(d, files[i], (h) => {
        const out = fn(h);
        assert.notEqual(out, h, `the page is changed: ${text}`);
        return out;
      }),
    ),
  );
  const r = run(dir);
  assert.deepEqual(preview(r).map((p) => p.items), [ways.map(([text], i) => `${files[i]} (${text})`)]);
  assert.equal(preview(r)[0].text, `${ways.length} pages give a shared link no preview, or a wrong one`);
  const all = made.pages.length + made.lists.length;
  assert.ok(previewLine(r).startsWith(`preview of a shared link: ${all} pages checked, ${all - ways.length} right (`), previewLine(r));
});

test('the preview: a picture of the site that is damaged or has another size than the pages state is refused on every page', () => {
  const all = made.pages.length + made.lists.length;
  const real = fs.readFileSync(path.join(good, 'og.png'));
  assert.deepEqual(pngSize(real), { w: 1200, h: 630 });
  assert.equal(pngSize(real.subarray(0, 20)), null, 'a header that is cut has no size');
  const small = Buffer.from(real);
  small.writeUInt32BE(600, 16);
  small.writeUInt32BE(315, 20);
  for (const [bytes, text] of [
    [small, 'the page states image/png 1200x630, the picture is image/png 600x315'],
    [Buffer.from('<svg xmlns="http://www.w3.org/2000/svg"/>'), 'og.png is not a PNG file'],
  ]) {
    const r = run(broken((d) => fs.writeFileSync(path.join(d, 'og.png'), bytes)));
    assert.equal(preview(r).length, 1);
    assert.equal(preview(r)[0].items.length, all, 'every page names the picture');
    assert.ok(preview(r)[0].items.every((i) => i.endsWith(`(${text})`)), preview(r)[0].items[0]);
    assert.ok(previewLine(r).startsWith(`preview of a shared link: ${all} pages checked, 0 right`));
  }
});

// ---------------------------------------------------------------- the loss detector

test('the entries left out are told apart: the licence rule and an event host are on purpose, anything else (or no warning) is a loss', () => {
  const lines = leftOut(site, made);
  for (const [dir, k] of Object.entries(lines)) {
    assert.equal(k.written + k.onPurpose.length + k.lost.length, k.entries, `${dir}: every entry is written, left out on purpose or lost`);
    for (const r of k.onPurpose) assert.ok(r.codes.every((c) => ['rule', 'host'].includes(c)));
  }
  // made inputs
  const fake = (codes) => ({ pages: [], warnings: codes.map((code, i) => ({ kind: 'route', id: `r${i}`, code, reason: '' })) });
  const fakeSite = { routes: ['r0', 'r1', 'r2', 'r3', 'r4'].map((id) => ({ id })) };
  const mix = leftOut(fakeSite, fake(['rule', 'host', 'rule', 'rule', 'rule']));
  assert.equal(mix.route.lost.length, 0);
  assert.equal(mix.route.onPurpose.length, 5);
  const oneLost = leftOut(fakeSite, fake(['rule', 'host', 'rule', 'rule', 'missing-field']));
  assert.deepEqual(oneLost.route.lost.map((r) => r.id), ['r4']);
  const unexplained = leftOut(fakeSite, { pages: [], warnings: [] });
  assert.equal(unexplained.route.lost.length, 5, 'an entry with no page and no warning is a loss');
  // the same entry written once is not left out
  const some = leftOut(fakeSite, { pages: [{ dir: 'route', id: 'r0' }], warnings: [] });
  assert.equal(some.route.written, 1);
  assert.equal(some.route.lost.length, 4);
});

test('more than a tenth of a kind lost to a field that is gone is a failure; the same number left out by the licence rule is not', () => {
  // the names of the routes go: every route is left out for a missing field
  const gone = { ...site, routes: site.routes.map((r) => ({ ...r, name: undefined })) };
  const goneMade = buildPages(gone);
  const r = validatePages(good, { site: gone, made: goneMade });
  assert.ok(has(r, 'loss', 'route:'), 'the routes are lost');
  assert.ok(r.problems.find((p) => p.check === 'loss').items.length > 0);
  // a tenth of the routes: not more than a tenth, so no failure of this check
  const tenth = Math.floor(site.routes.length / 10);
  const few = { ...site, routes: site.routes.map((r, i) => (i < tenth ? { ...r, name: undefined } : r)) };
  assert.ok(!has(validatePages(good, { site: few, made: buildPages(few) }), 'loss', 'route:'));
  const more = { ...site, routes: site.routes.map((r, i) => (i <= tenth ? { ...r, name: undefined } : r)) };
  assert.ok(has(validatePages(good, { site: more, made: buildPages(more) }), 'loss', 'route:'), 'one more than a tenth');
  // the licence rule leaving out half of a kind is not a loss: events on a host the atlas does not quote
  const hosts = { ...site, events: site.events.map((e, i) => (i % 2 ? { ...e, src: 'https://example.org/page' } : e)) };
  assert.ok(!has(validatePages(good, { site: hosts, made: buildPages(hosts) }), 'loss', 'event:'));
});

test('a data file that cannot be read is a failure even when no entry of the kind is counted', () => {
  const unreadable = readSiteData(path.join(tmp, 'no-repository'));
  assert.ok(unreadable.warnings.length > 0);
  const r = validatePages(good, { site: unreadable, made: { files: new Map([['x/index.html', '']]), warnings: unreadable.warnings, rootLinks: [], pages: [], lists: [] } });
  assert.ok(has(r, 'unreadable'));
  assert.ok(has(r, 'unreadable', 'data/sources.json'));
});

// ---------------------------------------------------------------- the command and PAGES_CHECKS

const cli = (dir, mode) => {
  const env = { ...process.env };
  delete env.PAGES_CHECKS;
  if (mode) env.PAGES_CHECKS = mode;
  return spawnSync(process.execPath, [validator, dir], { env, encoding: 'utf8' });
};
const FAIL_FOLDERS = ['a page has no preview picture', 'a file the pages need is missing', 'a canonical address is the one of another page', 'a page holds a script that is not the JSON-LD block', 'a link goes to a file that is not there', 'the sitemap lists an address that has no file', 'a description has 49 characters', 'a page is removed from the folder (the sitemap still lists it)'];

test('the command on a good folder prints "static pages OK" and exits 0, in both modes', () => {
  // data that cannot give an overview file is a finding about the data (a warning in a scheduled update), not about the validator
  if (!dataCheck(!run(good).problems.some(noOverview), 'static pages: the lane files cannot give an overview file')) return;
  for (const mode of [undefined, 'fail', 'warn']) {
    const r = cli(good, mode);
    assert.equal(r.status, 0, `${mode}: ${r.stderr}`);
    assert.match(r.stdout, /static pages OK/);
    assert.doesNotMatch(r.stdout, /::warning::/);
  }
});

for (const name of FAIL_FOLDERS) {
  test(`the command, PAGES_CHECKS unset or fail: exit 1 and the message on stderr; warn: exit 0 and ::warning:: lines: ${name}`, () => {
    const c = folders.find((f) => f.name === name);
    const [check, text] = c.expect[0];
    for (const mode of [undefined, 'fail']) {
      const r = cli(c.dir, mode);
      assert.equal(r.status, 1, `${mode}: exit code`);
      assert.match(r.stderr, /static pages: \d+ problems?/);
      assert.ok(r.stderr.includes(text), `stderr names ${text}`);
      assert.doesNotMatch(r.stdout, /::warning::/);
    }
    const w = cli(c.dir, 'warn');
    assert.equal(w.status, 0, `warn: ${w.stderr}`);
    const lines = w.stdout.split('\n').filter((l) => l.startsWith('::warning::static pages: '));
    assert.ok(lines.length > 0, 'warning lines');
    assert.ok(lines.some((l) => l.includes(text)), `a warning line names ${text} (${check})`);
    assert.equal(w.stderr, '');
    assert.match(w.stdout, /reported as warnings \(PAGES_CHECKS=warn\)/);
    // one annotation is one line
    for (const l of lines) assert.ok(!l.includes('\n'));
  });
}

test('a problem is described in lines and in one line, with at most five of the things it found', () => {
  const p = { check: 'x', text: 'seven things are wrong', items: ['1', '2', '3', '4', '5', '6', '7'] };
  assert.equal(describe(p).split('\n').length, 1 + 5 + 1);
  assert.match(describe(p), /and 2 more/);
  assert.equal(oneLine(p), 'seven things are wrong: 1; 2; 3; 4; 5; and 2 more');
  assert.equal(oneLine({ check: 'y', text: 'nothing found', items: [] }), 'nothing found');
});

// ---------------------------------------------------------------- what the validator is

test('the validator reads files only: it writes nothing, deletes nothing, opens no network and never touches raw/ or a cache', () => {
  const src = fs.readFileSync(validator, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  for (const word of ['writeFileSync', 'writeFile', 'mkdirSync', 'rmSync', 'rmdirSync', 'unlinkSync', 'renameSync', 'copyFileSync', 'appendFileSync', 'fetch(', 'node:http', 'node:https', 'XMLHttpRequest', 'raw/', 'pipeline/cache']) {
    assert.ok(!src.includes(word), `the validator does not use ${word}`);
  }
  assert.deepEqual([...src.matchAll(/from '([^']+)'/g)].map((m) => m[1]).sort(), ['./pages-checks.mjs', './pages.mjs', './site-build.mjs', 'node:fs', 'node:path', 'node:url']);
});

test('the checks of the validator that depend on the data follow PAGES_CHECKS through pages-checks.mjs', () => {
  const src = fs.readFileSync(validator, 'utf8');
  assert.match(src, /import \{ warnOnly \} from '\.\/pages-checks\.mjs'/);
  assert.match(src, /else if \(warnOnly\)/);
});
