/**
 * The official notices of the passage pages (data/freight/passage-notices.json, written by pipeline/freight/build_passage_notices.py; ChokepointView.tsx):
 * the page fetches the file when a passage opens, never at the start, prints each notice with the date of its page, its sentence and the page's line (`PagesLine`)
 * in a block folded to its title, and has no such block for a passage that has no record. No table, no chart, no CSV action, no control. The data file holds no figure in a
 * `link` text and none of the words that read as a present state. `node --test web/scripts/passage-notices.test.mjs`
 *
 * Mutations caught: `loadPassageNotices` called at the start (the list of the first view, or any file but the page, asks for the file: tests 3 and 4); the section drawn
 * for a passage with no record (test 2); a figure in a `link` record or the word "currently" in a text (test 5); the line of the page left out of a notice (test 1).
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { firstViewFiles } from '../src/lib/firstViewPlan.ts';
import { pageRefProblem } from './validate-freight.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');
const data = (rel) => JSON.parse(fs.readFileSync(path.join(here, '../../data', rel), 'utf8'));
const view = src('components/views/ChokepointView.tsx');
const body = view.slice(view.indexOf('export default function ChokepointView'));
const section = body.slice(body.indexOf('<Section title="Official notices" fold={fold}>'), body.indexOf('{/* the estimates in their new form'));

test('the view reads the file inside the view and prints each notice with the date of its page, its sentence and the line of the page', () => {
  assert.match(view, /import \{[^}]*\bloadPassageNotices\b[^}]*\} from '..\/..\/lib\/freight';/);
  assert.match(body, /const notices = useLoaded<PassageNotices>\(\(\) => loadPassageNotices\(\)\.catch\(\(\) => null\), \[\]\);/);
  assert.match(src('lib/freight.ts'), /export const loadPassageNotices = \(\) => load<PassageNotices>\('freight\/passage-notices\.json'\);/);
  assert.ok(section.length > 100, 'the section "Official notices" is not in the view');
  assert.match(section, /notices\[cp\.id\]\.map\(\(n, i\) =>/);
  assert.match(section, /pageDateText\(n\.page\)/);
  assert.match(section, /\{n\.text\}/);
  assert.match(section, /<PagesLine pages=\{\[n\.page\]\} \/>/);
  assert.match(view, /import \{ pageDateText \} from '..\/..\/lib\/provenance';/);
});

test('the section is drawn after "Published flows" and before the estimates, and not without a record: no placeholder, no table, no chart, no control', () => {
  const flows = body.indexOf('<Section title="Published flows" fold={fold}>');
  const notices = body.indexOf('<Section title="Official notices" fold={fold}>');
  const estimates = body.indexOf('{/* the estimates in their new form');
  assert.ok(flows > 0 && flows < notices && notices < estimates, 'the order of the blocks');
  // the condition: a loaded file with at least one record for this passage (while it loads, `notices` is undefined; a file that cannot be read gives null)
  assert.match(body, /\{notices\?\.\[cp\.id\] && notices\[cp\.id\]\.length > 0 && \(\s*<Section title="Official notices" fold=\{fold\}>/);
  for (const bad of ['Skeleton', 'Placeholder', 'CsvAction', 'TimeChart', '<table', '<button', '<input', '<select', 'onClick', 'downloadCsv', 'toCsv']) assert.ok(!section.includes(bad), `the block holds ${bad}`);
});

test('the file is not asked for at the start: not by the plan of the first view, not by any file of the app but the passage page', () => {
  const states = [{ family: 'all', commodity: null, selection: false, year: null, vessels: 0, finder: false, prices: false }, { family: 'freight', commodity: null, selection: false, year: null, vessels: 0, finder: false, prices: false }];
  for (const s of states) assert.ok(!firstViewFiles(s, []).some((f) => f.includes('passage-notices')), `the first view asks for the notices (${JSON.stringify(s)})`);
  for (const f of ['lib/firstViewPlan.ts', 'lib/firstView.ts']) {
    assert.ok(!/passage-notices|loadPassageNotices/.test(src(f)), `${f} names the notices`);
    assert.ok(!/from '\.\/freight'/.test(src(f)), `${f} imports lib/freight.ts`);
  }
});

test('loadPassageNotices is called in one place only: the passage page', () => {
  const callers = [];
  const walk = (dir) => {
    for (const e of fs.readdirSync(path.join(here, '../src', dir), { withFileTypes: true })) {
      const rel = path.posix.join(dir, e.name);
      if (e.isDirectory()) walk(rel);
      else if (/\.tsx?$/.test(e.name) && /loadPassageNotices\(/.test(src(rel))) callers.push(rel);
    }
  };
  walk('.');
  assert.deepEqual(callers.sort(), ['components/views/ChokepointView.tsx']);
  // and in the view the call sits in the body of the component, not at the top of the module
  assert.ok(view.indexOf('loadPassageNotices()') > view.indexOf('export default function ChokepointView'));
});

test('the data file: passages of the catalogue, at most six records, five kinds, a page that passes the rules of the other pages, no figure in a link, no present-state word', () => {
  const doc = data('freight/passage-notices.json');
  const ids = new Set(data('freight/chokepoints.json').map((c) => c.id));
  const registry = new Set(data('sources.json').map((s) => s.id));
  const kinds = ['statistics', 'operations', 'listing', 'season', 'link'];
  let n = 0;
  for (const [pid, records] of Object.entries(doc)) {
    assert.ok(ids.has(pid), `${pid} is not a passage`);
    assert.ok(records.length >= 1 && records.length <= 6, `${pid}: ${records.length} records`);
    records.forEach((r, i) => {
      n++;
      assert.deepEqual(Object.keys(r).sort(), ['kind', 'page', 'text'], `${pid}[${i}]`);
      assert.ok(kinds.includes(r.kind), `${pid}[${i}]: kind ${r.kind}`);
      assert.equal(pageRefProblem(r.page, registry), null, `${pid}[${i}]: ${pageRefProblem(r.page, registry)}`);
      assert.doesNotMatch(r.text, /\b(current|currently|now|latest|until further notice)\b/i, `${pid}[${i}]`);
      if (r.kind === 'link') assert.doesNotMatch(r.text, /\d/, `${pid}[${i}]: a link holds no figure`);
    });
  }
  assert.ok(n >= 6);
  assert.deepEqual(Object.keys(doc).sort(), ['panama', 'suez']);
});

test('the Panama page has the notices that say what the Authority published and prints no lake level, toll value or slot count', () => {
  const panama = data('freight/passage-notices.json').panama;
  assert.deepEqual(panama.map((r) => r.kind), ['operations', 'link', 'link', 'statistics']);
  const urls = panama.map((r) => r.page.url);
  assert.ok(urls.includes('https://evtms-rpts.pancanal.com/eng/h2o/index.html') && urls.includes('https://pancanal.com/en/tolls/'));
  const all = panama.map((r) => r.text).join(' ');
  assert.doesNotMatch(all, /\bslots?\b|28 September/i);
  assert.doesNotMatch(panama.filter((r) => r.kind === 'link').map((r) => r.text).join(' '), /\d/);
  const chk = data('freight/chokepoints.json').find((c) => c.id === 'panama');
  assert.equal(chk.trafficRef.y, 'FY2026');
  assert.match(chk.trafficRef.n, /PC\/UMS tons, the unit the Authority names, which the atlas does not convert/);
});
