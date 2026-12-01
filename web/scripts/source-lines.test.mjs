/**
 * A scan of the source text of the views for the ways a figure is printed with no source or no year: a tile (`<Kpi>`) with neither
 * `f=` nor `s=` and `y=`, a `<SourceLine>` with no `y=`, a sentence found in the pages of the ninth release that must not come back
 * (`Various`, `via <a news site>`, `Check ... for current`, `Atlas routing` as a whole sub-line, the bare words `Atlas estimate` closing the
 * alternative routing box) and a reading year typed in the code. `node web/scripts/source-lines.test.mjs`
 *
 * A tile that is not a figure of a source (a calculation, a record's attribute, a count over several sources) is listed in
 * provenance-allow.json with its reason. The scan is strict both ways: a finding that is not listed fails, and an entry that no
 * longer matches a finding fails too, so the list cannot grow silently and a tile that was fixed leaves it.
 *
 * What this cannot see: a `y=` whose value comes out undefined when the page runs (the data tests of provenance.test.mjs and
 * validate-data.mjs hold those), and anything that is printed by a component this scan does not read. The rendered pages are
 * checked by hand at each release (the browser check of the release list in docs/UPDATING.md): the repository has no browser
 * dependency.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { allows, applyAllow, elements, literalFindings, tileFindings, yearLiteralFindings } from './source-lines-scan.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = path.resolve(here, '../src');
// the entries of kind "page" excuse rendered text in the browser check (check-provenance.mjs); this scan reads the source only
const allow = JSON.parse(fs.readFileSync(path.join(here, 'provenance-allow.json'), 'utf8')).filter((e) => e.kind !== 'page');

const walk = (dir, out = []) => {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (/\.tsx?$/.test(e.name)) out.push(p);
  }
  return out;
};
const rel = (f) => path.relative(src, f).split(path.sep).join('/');
const all = walk(src).map(rel).sort();
/** The views, and the three components that print figures and source lines outside them. */
const SCANNED = all.filter((f) => /^components\/views\/[^/]+\.tsx$/.test(f) || /^components\/(Companies|LaneTable|RouteFinder)\.tsx$/.test(f));
const read = (f) => fs.readFileSync(path.join(src, f), 'utf8');

// ---------------------------------------------------------------- the scan, on made text

// built here: no file of the repository spells the name (a test of the pipeline walks the repository for it)
const NEWS_SITE = ['Rig', 'zone'].join('');
const tiles = (code) => tileFindings(code, 'made.tsx');

test('a tile needs f=, or both s= and y=', () => {
  assert.equal(tiles('const a = <Kpi label="Flow" f={fig} />;').length, 0);
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" s="baci" y={2024} />;').length, 0);
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" s={file.s} y={yearOf(file)} sub={`${pub} · ${y}`} />;').length, 0, 'a computed y is a y');
  const bare = tiles('const a = <Kpi label="Flow" value="5" sub="CEPII · 2024" />;');
  assert.equal(bare.length, 1);
  assert.equal(bare[0].label, 'Flow');
  assert.match(bare[0].problem, /neither f= nor s= and y=/);
  assert.match(tiles('const a = <Kpi label="Flow" value="5" s="baci" />;')[0].problem, /has s= but no y=/);
  assert.match(tiles('const a = <Kpi label="Flow" value="5" y={2024} />;')[0].problem, /has y= but no s=/);
});

test('the scan reads the element, not the text around it: a sub-line that holds a year is not a y=', () => {
  // the year is in `sub` only, and `s` and `y` are named in a title: still a tile with neither
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" sub="CEPII · 2024" title="s=baci y=2024" />;').length, 1);
  // a greater-than sign inside an expression and a quote inside a sentence do not end the element
  assert.equal(tiles("const a = <Kpi label={n > 3 ? 'many' : 'few'} value=\"it's 5\" note={`a > b`} sub=\"x\" />;").length, 1);
  assert.equal(tiles('const a = <Kpi label={n > 3 ? "many" : "few"} value="5" note={`a > b`} s="baci" y={2024} />;').length, 0);
  // a tile in a comment is not a tile
  assert.equal(tiles('// <Kpi label="Flow" value="5" />\n/* <Kpi label="Flow" value="5" /> */\nconst a = 1;').length, 0);
  assert.equal(tiles('const a = <div>{/* <Kpi label="x" /> */}</div>;').length, 0);
});

test('a tile with a spread is not judged (its attributes are not in the text)', () => {
  assert.equal(tiles('const a = <Kpi label="Flow" {...props} />;').length, 0);
});

test('a source line needs y=, a block of pages needs pages=', () => {
  assert.equal(tiles('const a = <SourceLine s="baci" y={2024} />;').length, 0);
  assert.equal(tiles('const a = <SourceLine s="baci" y={yearOf(x)} n="note" />;').length, 0, 'a computed y is a y');
  assert.equal(tiles('const a = <SourceLine s="baci" {...routeLineYear(r)} />;').length, 0, 'a spread of a helper that computes the year');
  const bare = tiles('const a = <SourceLine s={cp.s} />;');
  assert.equal(bare.length, 1);
  assert.equal(bare[0].kind, 'SourceLine');
  assert.equal(bare[0].label, 'cp.s');
  assert.match(bare[0].problem, /no y=/);
  assert.equal(tiles('const a = <PagesLine pages={v.constraintsSrc} />;').length, 0);
  assert.match(tiles('const a = <PagesLine />;')[0].problem, /no pages=/);
  // a Kpi is not a SourceLine, and a line of another name is not read
  assert.equal(tiles('const a = <SourceLines s="baci" />;').length, 0);
});

test('an element with children is read by its opening tag', () => {
  assert.equal(tiles('const a = <Kpi label="x" value="1" s="baci" y={2024}>child</Kpi>;').length, 0);
  assert.equal(tiles('const a = <SourceLine s="baci">child</SourceLine>;').length, 1);
});

test('the sentences of the ninth release are found in strings, templates and the text between tags, and not in comments', () => {
  const lit = (code) => literalFindings(code, 'made.tsx');
  assert.equal(lit("const a = 'Various';").length, 1);
  assert.equal(lit('const a = <b>Various</b>;').length, 1);
  assert.equal(lit('const a = `Source: ${x} · Various`;').length, 1);
  assert.equal(lit(`const a = 'Hormuz 4.9 mb/d via ${NEWS_SITE}';`).length, 1);
  assert.equal(lit("const a = 'Check Suez Canal Authority for current limits';").length, 1);
  assert.equal(lit('const a = <p>Check the pilots for current depth</p>;').length, 1);
  assert.equal(lit('const a = <Kpi sub="Atlas routing" />;').length, 1);
  assert.equal(lit("const a = { sub: 'Atlas routing' };").length, 1);
  // a sentence that only contains the words is not the whole sub-line
  assert.equal(lit("const a = 'Atlas routing of every recorded seaborne pair';").length, 0);
  assert.equal(lit("const a = `${x}; Atlas routing`;").length, 0);
  // comments are not printed
  assert.equal(lit(`// Various\n/* via ${NEWS_SITE} */\nconst a = 1;`).length, 0);
  assert.equal(lit('const a = <div>{/* Check the page for current limits */}</div>;').length, 0);
  // a word that contains the word is not the word
  assert.equal(lit("const a = 'Variously';").length, 0);
});

test('the closing line of the alternative routing box may not be the bare words Atlas estimate', () => {
  const lit = (code) => literalFindings(code, 'made.tsx');
  const bare = lit('function AltOne(props) { return <div>{props.last && <div class="muted">Atlas estimate</div>}</div>; }');
  assert.equal(bare.length, 1);
  assert.match(bare[0].problem, /bare words "Atlas estimate"/);
  assert.equal(lit("function AltOne(props) { return <div>{props.last && <div>{'Atlas estimate'}</div>}</div>; }").length, 1);
  // the title of the days is a sentence, and the edition phrase is a call: neither is the bare words
  assert.equal(lit('function AltOne(props) { return <span title="Atlas estimate vs the main routing">{routingSub(e)}</span>; }').length, 0);
  // the same words in another function (the laden-days tile, a mark of an estimate) are not this rule
  assert.equal(lit("function Other() { return <Kpi sub={ok ? 'x' : 'Atlas estimate'} />; }").length, 0);
});

test('a reading year typed in the code is found, a year inside an identifier, an address or a comment is not', () => {
  const yr = (code) => yearLiteralFindings(code, 'made.tsx');
  assert.equal(yr("const a = `Wikipedia · read 2026`;").length, 1);
  assert.equal(yr("const a = 'Source · 2026';").length, 1);
  assert.equal(yr('const a = <b>Source: Wikipedia · 2027</b>;').length, 1);
  assert.equal(yr("const a = `${x} · ${y} · 2025`;").length, 1);
  assert.equal(yr("const a = 'giignl-2026';").length, 0, 'a source id');
  assert.equal(yr("const a = 'https://example.org/2026/report';").length, 0, 'an address');
  assert.equal(yr('// read 2026\n/** "2026-11" */\nconst a = 1;').length, 0);
  assert.equal(yr("const a = '2026-11';").length, 0, 'a month is data written in a shape the data gives, not a year');
  assert.equal(yr("const a = 'since 2023';").length, 0, 'a year before 2025 is a reference year of the text');
});

test('the allow list names a finding by file, kind and label, or by a part of its text', () => {
  const f = { file: 'components/views/A.tsx', kind: 'Kpi', label: 'Flow', text: '<Kpi label="Flow" value="5" />' };
  assert.ok(allows({ file: f.file, kind: 'Kpi', label: 'Flow', reason: 'x' }, f.file, f));
  assert.ok(allows({ file: f.file, kind: 'Kpi', text: 'value="5"', reason: 'x' }, f.file, f));
  assert.ok(!allows({ file: f.file, kind: 'Kpi', label: 'Other', reason: 'x' }, f.file, f));
  assert.ok(!allows({ file: 'components/views/B.tsx', kind: 'Kpi', label: 'Flow', reason: 'x' }, f.file, f));
  assert.ok(!allows({ file: f.file, kind: 'SourceLine', label: 'Flow', reason: 'x' }, f.file, f));
  assert.ok(!allows({ file: f.file, kind: 'Kpi', reason: 'x' }, f.file, f), 'an entry with neither label nor text names nothing');
});

test('a finding that is not listed fails, an entry that matches nothing fails, an entry with no reason fails', () => {
  const finding = { file: 'components/views/A.tsx', kind: 'Kpi', label: 'Flow', text: '<Kpi label="Flow" />' };
  const reason = 'A calculation of the page, not a figure of a source: its inputs carry theirs.';
  let r = applyAllow([finding], []);
  assert.equal(r.unallowed.length, 1);
  r = applyAllow([finding], [{ file: finding.file, kind: 'Kpi', label: 'Flow', reason }]);
  assert.deepEqual([r.unallowed.length, r.stale.length, r.invalid.length], [0, 0, 0]);
  // the tile was fixed: nothing matches, so the entry is stale
  r = applyAllow([], [{ file: finding.file, kind: 'Kpi', label: 'Flow', reason }]);
  assert.equal(r.stale.length, 1);
  // renamed: the finding is unlisted and the entry stale
  r = applyAllow([{ ...finding, label: 'Flows' }], [{ file: finding.file, kind: 'Kpi', label: 'Flow', reason }]);
  assert.deepEqual([r.unallowed.length, r.stale.length], [1, 1]);
  for (const bad of [{ file: finding.file, kind: 'Kpi', label: 'Flow' }, { file: finding.file, kind: 'Kpi', label: 'Flow', reason: '' }, { file: finding.file, kind: 'Kpi', label: 'Flow', reason: 'ok' }, { kind: 'Kpi', label: 'Flow', reason }, { file: finding.file, label: 'Flow', reason }]) {
    assert.equal(applyAllow([finding], [bad]).invalid.length, 1, JSON.stringify(bad));
  }
});

// ---------------------------------------------------------------- the scan, on the source of the site

/** Every finding of the rules (a) to (d) on the files, each with its file (read once). */
let found;
function findings() {
  if (found) return found;
  const out = [];
  for (const f of SCANNED) {
    const text = read(f);
    for (const x of tileFindings(text, f)) out.push({ ...x, file: f });
    for (const x of literalFindings(text, f)) out.push({ ...x, file: f });
  }
  for (const f of all) for (const x of yearLiteralFindings(read(f), f)) out.push({ ...x, file: f });
  return (found = out);
}
const describe = (f) => `${f.file}:${f.line} ${f.kind} ${f.label ? `"${f.label}" ` : ''}${f.problem}`;

test('the scan reads the views: there are tiles and source lines to read', () => {
  // a scan that reads nothing would pass everything
  const kpis = SCANNED.flatMap((f) => elements(read(f), ['Kpi'], f));
  const lines = SCANNED.flatMap((f) => elements(read(f), ['SourceLine', 'PagesLine'], f));
  assert.ok(kpis.length >= 10, `${kpis.length} tiles read`);
  assert.ok(lines.length >= 10, `${lines.length} source lines read`);
  for (const f of ['components/views/LaneView.tsx', 'components/views/RouteView.tsx', 'components/views/VesselView.tsx', 'components/views/ChokepointView.tsx', 'components/Companies.tsx', 'components/LaneTable.tsx', 'components/RouteFinder.tsx']) assert.ok(SCANNED.includes(f), `${f} is scanned`);
  assert.ok(all.some((f) => f.endsWith('.ts')) && all.some((f) => f.endsWith('.tsx')), 'both kinds of file are read for typed years');
});

test('every tile of the views has f=, or s= and y=, or is listed with its reason', () => {
  const r = applyAllow(findings().filter((f) => f.kind === 'Kpi'), allow.filter((e) => e.kind === 'Kpi'));
  assert.deepEqual(r.unallowed.map(describe), [], 'a tile with no source or no year: give it s= and y= (data-src and data-y), or list it in provenance-allow.json with the reason');
});

test('every source line of the views has y= or pages=, or is listed with its reason', () => {
  const r = applyAllow(findings().filter((f) => f.kind === 'SourceLine' || f.kind === 'PagesLine'), allow.filter((e) => e.kind === 'SourceLine' || e.kind === 'PagesLine'));
  assert.deepEqual(r.unallowed.map(describe), []);
});

test('no sentence of the ninth release is back in the views', () => {
  const r = applyAllow(findings().filter((f) => f.kind === 'literal'), allow.filter((e) => e.kind === 'literal'));
  assert.deepEqual(r.unallowed.map(describe), []);
});

test('no reading year is typed in a .ts or .tsx file of the site', () => {
  const r = applyAllow(findings().filter((f) => f.kind === 'year-literal'), allow.filter((e) => e.kind === 'year-literal'));
  assert.deepEqual(r.unallowed.map((f) => `${describe(f)} | ${f.text}`), [], 'a year in a string or a template is a year typed in the code: read it from the data');
});

test('the allow list holds no stale entry, and every entry has a reason', () => {
  const r = applyAllow(findings(), allow);
  assert.deepEqual(r.stale.map((e) => `${e.file} ${e.kind} ${e.label ?? e.text}`), [], 'an entry that matches nothing: the tile was fixed or renamed, remove the entry');
  assert.deepEqual(r.invalid.map((e) => `${e.file} ${e.kind} ${e.label ?? e.text}`), [], 'an entry needs a file, a kind, a label or a text, and a reason of a sentence');
  const kinds = new Set(['Kpi', 'SourceLine', 'PagesLine', 'literal', 'year-literal']);
  for (const e of allow) assert.ok(kinds.has(e.kind), `${e.file}: unknown kind ${e.kind}`);
  assert.equal(new Set(allow.map((e) => `${e.file}|${e.kind}|${e.label ?? ''}|${e.text ?? ''}`)).size, allow.length, 'an entry is listed twice');
});
