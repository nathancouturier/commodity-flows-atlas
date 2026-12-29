/**
 * A scan of the source text of the views for the ways a figure is printed with no source or no year: a tile (`<Kpi>`) with neither
 * `f=` nor `s=` and `y=`, a `<SourceLine>` with no `y=`, a `<PageLine>` with neither `y=` nor `read=`, a `<SourcesLine>` that names a source
 * with no year, a line written inline with the class of a source line that names no year or date, a sentence found in the pages of the ninth release that must not come back
 * (`Various`, `via <a news site>`, `Check ... for current`, `Atlas routing` as a whole sub-line, the bare words `Atlas estimate` closing the
 * alternative routing box), a reading year typed in the code and a distance in nautical miles printed in a block that does not name the
 * routing edition. `node web/scripts/source-lines.test.mjs`
 *
 * A tile that is not a figure of a source (a calculation, a record's attribute, a count over several sources) is listed in
 * provenance-allow.json with its reason. The scan is strict both ways: a finding that is not listed fails, and an entry that no
 * longer matches a finding fails too, so the list cannot grow silently and a tile that was fixed leaves it.
 *
 * An attribute written as nothing (`y={undefined}`, `y={null}`, `s=""`, `{...{}}`) is the attribute missing.
 *
 * What this cannot see: a `y=` whose value comes out undefined when the page runs (the data tests of provenance.test.mjs and
 * validate-data.mjs hold those), the years of a list that a `<SourcesLine items=...>` is given by name, a line built in a string (the
 * hover labels of the map), and anything that is printed by a component this scan does not read. The rendered pages are
 * checked by hand at each release (the browser check of the release list in docs/UPDATING.md): the repository has no browser
 * dependency.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { allows, applyAllow, distanceFindings, elements, itemFindings, lineFindings, literalFindings, tileFindings, yearLiteralFindings } from './source-lines-scan.mjs';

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
const SCANNED = all.filter((f) => /^components\/views\/[^/]+\.tsx$/.test(f) || /^components\/(Companies|LaneTable|MonthlyTrade|PassageCargo|RouteFinder)\.tsx$/.test(f));
/** The files that print a distance: those above, and the labels of the map. */
const DISTANCE_SCANNED = [...SCANNED, ...all.filter((f) => /^map\/modules\/[^/]+\.tsx?$/.test(f))];
/** Every component: a line written inline with the class of a source line may be in any of them (the views, the list components, the helpers of ui.tsx). */
const LINE_SCANNED = all.filter((f) => /^components\/.*\.tsx$/.test(f));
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

test('an attribute that is written as nothing is the attribute missing', () => {
  // a tile
  for (const nothing of ['{undefined}', '{null}', '""', "''", '{""}', '{``}', '{void 0}', '{(undefined)}', '{false}', '{undefined as any}', '{}']) {
    assert.equal(tiles(`const a = <Kpi label="Flow" value="5" s="baci" y=${nothing} />;`).length, 1, `y=${nothing}`);
    assert.equal(tiles(`const a = <Kpi label="Flow" value="5" y={2024} s=${nothing} />;`).length, 1, `s=${nothing}`);
    assert.equal(tiles(`const a = <Kpi label="Flow" value="5" f=${nothing} />;`).length, 1, `f=${nothing}`);
  }
  assert.match(tiles('const a = <Kpi label="Flow" value="5" s="baci" y={undefined} />;')[0].problem, /has s= but no y=/);
  assert.match(tiles('const a = <Kpi label="Flow" value="5" s="" y="" />;')[0].problem, /neither f= nor s= and y=/);
  assert.match(tiles('const a = <Kpi label="Flow" value="5" f={undefined} />;')[0].problem, /neither f= nor s= and y=/);
  // a source line and a block of pages
  for (const nothing of ['{undefined}', '{null}', '""', '{}']) {
    assert.equal(tiles(`const a = <SourceLine s="baci" y=${nothing} />;`).length, 1, `SourceLine y=${nothing}`);
    assert.equal(tiles(`const a = <PagesLine pages=${nothing} />;`).length, 1, `PagesLine pages=${nothing}`);
  }
  // an attribute that says something, even an expression that may come out undefined, is read as present (the data tests hold the run time)
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" s="baci" y={x?.y} />;').length, 0);
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" s="baci" y="2024" />;').length, 0);
  assert.equal(tiles('const a = <SourceLine s="baci" y={0} />;').length, 0, '0 is a value, not nothing');
});

test('a spread of an object literal is the attributes it lists, a spread of nothing carries nothing, a spread of anything else is taken to carry them', () => {
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" {...{}} />;').length, 1);
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" {...undefined} />;').length, 1);
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" {...null} />;').length, 1);
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" {...{ s: "baci" }} />;').length, 1);
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" {...{ s: "baci", y: undefined }} />;').length, 1);
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" {...{ s: "baci", y: 2024 }} />;').length, 0);
  assert.equal(tiles('const a = <Kpi label="Flow" value="5" s="baci" {...{ y }} />;').length, 0, 'a shorthand property is a value');
  assert.equal(tiles('const a = <SourceLine s="baci" {...{}} />;').length, 1);
  assert.equal(tiles('const a = <SourceLine s="baci" {...{ y: yearOf(x) }} />;').length, 0);
  assert.equal(tiles('const a = <SourceLine s="baci" {...{ ...more }} />;').length, 0, 'a spread inside the literal is not readable');
  assert.equal(tiles('const a = <SourceLine s="baci" {...yearProps(x)} />;').length, 0);
});

test('the line of a figure\'s own page (PageLine, local to the vessel-class view) needs y= or read=', () => {
  const page = (attrs) => tiles(`function V() { return <PageLine s="wikipedia" url={u} ${attrs} />; }`);
  assert.equal(page('y={std.y}').length, 0);
  assert.equal(page('read={std.read}').length, 0);
  assert.equal(page('y={std.y} read={std.read}').length, 0);
  const none = page('');
  assert.equal(none.length, 1);
  assert.equal(none[0].kind, 'PageLine');
  assert.equal(none[0].label, 'wikipedia');
  assert.match(none[0].problem, /neither y= nor read=/);
  assert.equal(page('y={undefined}').length, 1);
  assert.equal(page('read=""').length, 1);
  assert.equal(page('y={null} read={undefined}').length, 1);
  // the case of the foot of the World fleet block: a line with a source and an address and no year
  assert.equal(tiles('const a = <>{fleet && <PageLine s={fleet.s} url={fleet.url} />}</>;').length, 1);
  assert.equal(tiles('const a = <>{fleet && <PageLine s={fleet.s} url={fleet.url} y={fleet.y} />}</>;').length, 0);
});

test('a SourcesLine needs items, and an object written in its items that names a source names a year', () => {
  const items = (code) => itemFindings(`const a = ${code};`, 'made.tsx');
  assert.equal(items('<SourcesLine items={[{ s: "baci", y: 2024 }]} />').length, 0);
  assert.equal(items('<SourcesLine items={rows.map((r) => ({ s: r.s, y: r.y }))} />').length, 0);
  assert.equal(items('<SourcesLine items={[{ s: doc.s, y: doc.y }, ...srcs.map((x) => ({ s: x, y: doc.y }))]} n="x" />').length, 0);
  const bare = items('<SourcesLine items={shown.map((r) => ({ s: r.f.p.s }))} n="x" />');
  assert.equal(bare.length, 1);
  assert.equal(bare[0].kind, 'SourcesLine');
  assert.match(bare[0].problem, /no y:/);
  assert.match(bare[0].text, /\{ s: r\.f\.p\.s \}/);
  assert.equal(items('<SourcesLine items={[{ s: "baci", y: 2024 }, { s: "usgs-mcs" }]} />').length, 1, 'one source of two has no year');
  assert.equal(items('<SourcesLine items={[{ s: "baci", y: undefined }]} />').length, 1);
  assert.equal(items('<SourcesLine items={[{ s: "baci", y: null }]} />').length, 1);
  assert.equal(items('<SourcesLine items={[{ s: "baci", y: "" }]} />').length, 1);
  assert.equal(items('<SourcesLine items={[{ s, y }]} />').length, 0, 'a shorthand year');
  assert.equal(items('<SourcesLine items={[{ s: "baci", ...more }]} />').length, 0, 'a spread in the object is not readable');
  assert.equal(items('<SourcesLine items={[{ s: undefined }]} />').length, 0, 'an object with no source names none');
  // a list passed by name is not readable here, and an element of another name is not read
  assert.equal(items('<SourcesLine items={props.flows} />').length, 0);
  assert.equal(items('<SourcesLines items={[{ s: "baci" }]} />').length, 0);
  assert.equal(items('<Other items={[{ s: "baci" }]} />').length, 0);
  // the attribute itself
  assert.match(tiles('const a = <SourcesLine n="x" />;')[0].problem, /no items=/);
  assert.equal(tiles('const a = <SourcesLine items={undefined} />;').length, 1);
  assert.equal(tiles('const a = <SourcesLine items={rows} />;').length, 0);
});

test('a line written inline with the class of a source line names a year or a date', () => {
  const lines = (code) => lineFindings(`const a = ${code};`, 'made.tsx');
  // the lines of the pages: a date that is read, a year of the data, a month read
  assert.equal(lines('<div class="src-line">Source: <a href={u}>X</a> · read {d.read}</div>').length, 0);
  assert.equal(lines('<div class="src-line">Source: <a href={u}>X</a>{when && <> · {when}</>}</div>').length, 0);
  assert.equal(lines('<div class="src-line">Source: {name} · {doc.y}</div>').length, 0);
  assert.equal(lines('<div class="src-line">Source: {name} · read {monthYear(p.read)}</div>').length, 0);
  assert.equal(lines('<div class="src-line">Atlas estimate · {pf.y} · vessel classes</div>').length, 0);
  assert.equal(lines('<div class="src-line">Source: Wikipedia · read November 2026</div>').length, 0, 'a year written in the text');
  assert.equal(lines('<div class="src-line" data-src={s} data-y={y}>Source: {name}</div>').length, 0, 'what "Copy citation" reads');
  assert.equal(lines('<div class="src-line" data-srcs={JSON.stringify(list)}>Sources: {name}</div>').length, 0);
  assert.equal(lines('<FoldNote class="src-line" text={`Series by ${year}`} />').length, 0);
  assert.equal(lines('<div class="src-line" {...props}>Source: {name}</div>').length, 0, 'a spread is taken to carry them');
  // a line with no year: the credit of a record with no date, or a description in the class of a source line
  const bare = lines('<div class="src-line">Source: <a href={lim.url}>{sourceText(lim.s)} ↗</a></div>');
  assert.equal(bare.length, 1);
  assert.equal(bare[0].kind, 'src-line');
  assert.match(bare[0].text, /sourceText\(lim\.s\)/);
  assert.equal(lines('<div className="src-line">Source: {name}</div>').length, 1, 'className is read too');
  assert.equal(lines('<div class="src-line muted">Source: {name}</div>').length, 1, 'one class of several');
  assert.equal(lines('<FoldNote class="src-line" style={{ marginTop: "2px" }} text="Unit values of estimated rows are not shown." />').length, 1);
  assert.equal(lines('<div class="src-line" data-y={undefined}>Source: {name}</div>').length, 1, 'an empty data-y is none');
  assert.equal(lines('<div class="src-line" data-y="">Source: {name}</div>').length, 1);
  // a year in a number of the text is a year only as a word of four digits, and a name that merely contains the word does not count
  assert.equal(lines('<div class="src-line">Source: {name} · {n} 12345 kt</div>').length, 1);
  assert.equal(lines('<div class="src-line">Source: {yearly} {thready} {already}</div>').length, 1);
  // not a source line: another class, a longer class name, a comment
  assert.equal(lines('<div class="muted small">Source: {name}</div>').length, 0);
  assert.equal(lines('<div class="src-lines">Source: {name}</div>').length, 0);
  assert.equal(lines('<div class="my-src-line">Source: {name}</div>').length, 0);
  assert.equal(lines('<div class={cls}>Source: {name}</div>').length, 0, 'a class that is computed is not read');
  assert.equal(lines('{/* <div class="src-line">Source: {name}</div> */}').length, 0);
  assert.equal(lines('<div class="mf-note">Unit values of estimated rows are not shown.</div>').length, 0, 'a description has its own class');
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

test('a distance in nautical miles needs the routing edition in its block: a section or a tile, else the function', () => {
  const dist = (code) => distanceFindings(code, 'made.tsx');
  // the defect of the vessel class page: rows with a distance and no line that names the network
  const bare = 'function Rows() { return <Section title="Routes served">{rows.map((r) => <span class="meta num">{fmt(r.distanceNm)} nm</span>)}</Section>; }';
  const found = dist(bare);
  assert.equal(found.length, 1);
  assert.equal(found[0].kind, 'distance');
  assert.match(found[0].text, /fmt\(r\.distanceNm\)\} nm/);
  // the line under the rows, in the section, is the fix
  assert.equal(dist(bare.replace('</Section>', '<DistancesNote /></Section>')).length, 0);
  assert.equal(dist(bare.replace('</Section>', '<div>{distancesNote(ed)}</div></Section>')).length, 0);
  // a line of another section does not name it
  assert.equal(dist('function Rows() { return <div><Section title="A">{x}<DistancesNote /></Section><Section title="B"><b>{fmt(n)} nm</b></Section></div>; }').length, 1);
  // a tile of the network names it by its own source; a tile of another source does not
  assert.equal(dist('const a = <Kpi label="Distance" value={`${fmt(d)} nm`} sub="x" s="eurostat-searoute" y={2026} />;').length, 0);
  assert.equal(dist('const a = <Kpi label="Distance" value={`${fmt(d)} nm`} sub="x" s="atlas" y={2026} />;').length, 1);
  // outside a section or a tile the function is the block: a label builder that calls editionText is covered, one that does not is not
  assert.equal(dist('function label(r) { return `${fmt(r.distanceNm)} nm · ${editionText(ed)}`; }').length, 0);
  assert.equal(dist('function label(r) { return `${fmt(r.distanceNm)} nm`; }').length, 1);
  assert.equal(dist('function label(r) { return `${esc(a)} · ${fmt(r.distanceNm)} nm · ${fmt(r.days)} days`; }').length, 1);
  // the words the unit is told in
  assert.equal(dist('const a = `${fmt(n)} nautical miles`;').length, 1);
  assert.equal(dist('const a = <p>{fmt(n)} NM</p>;').length, 1);
  // not a distance: a key, a label of a field, a comment, a word that starts with the letters, a number with no unit
  assert.equal(dist("const k = 'nm'; const l = 'Laden distance, nm'; // 9,251 nm\nconst a = <p>{x} nmap</p>;").length, 0);
  assert.equal(dist('const a = <p>{fmt(days)} days</p>;').length, 0);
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
    for (const x of itemFindings(text, f)) out.push({ ...x, file: f });
    for (const x of literalFindings(text, f)) out.push({ ...x, file: f });
  }
  for (const f of LINE_SCANNED) for (const x of lineFindings(read(f), f)) out.push({ ...x, file: f });
  for (const f of all) for (const x of yearLiteralFindings(read(f), f)) out.push({ ...x, file: f });
  for (const f of DISTANCE_SCANNED) for (const x of distanceFindings(read(f), f)) out.push({ ...x, file: f });
  return (found = out);
}
const describe = (f) => `${f.file}:${f.line} ${f.kind} ${f.label ? `"${f.label}" ` : ''}${f.problem}`;

test('the scan reads the views: there are tiles and source lines to read', () => {
  // a scan that reads nothing would pass everything
  const kpis = SCANNED.flatMap((f) => elements(read(f), ['Kpi'], f));
  const lines = SCANNED.flatMap((f) => elements(read(f), ['SourceLine', 'PagesLine'], f));
  const pageLines = elements(read('components/views/VesselView.tsx'), ['PageLine'], 'components/views/VesselView.tsx');
  const sourcesLines = SCANNED.flatMap((f) => elements(read(f), ['SourcesLine'], f));
  assert.ok(kpis.length >= 10, `${kpis.length} tiles read`);
  assert.ok(lines.length >= 10, `${lines.length} source lines read`);
  assert.ok(pageLines.length >= 3, `${pageLines.length} lines of a figure's own page read in the vessel-class view`);
  assert.ok(sourcesLines.length >= 5, `${sourcesLines.length} lines of sources read`);
  // every component that prints a line of its own (a function whose output has the class of a source line) is read: the local ones are named
  for (const f of ['components/views/VesselView.tsx', 'components/ui.tsx', 'components/views/PortTrafficSection.tsx', 'components/views/RouteView.tsx', 'components/views/InfraView.tsx']) assert.ok(LINE_SCANNED.includes(f), `${f} is scanned for lines`);
  for (const f of ['components/views/LaneView.tsx', 'components/views/RouteView.tsx', 'components/views/VesselView.tsx', 'components/views/ChokepointView.tsx', 'components/Companies.tsx', 'components/LaneTable.tsx', 'components/PassageCargo.tsx', 'components/RouteFinder.tsx']) assert.ok(SCANNED.includes(f), `${f} is scanned`);
  assert.ok(all.some((f) => f.endsWith('.ts')) && all.some((f) => f.endsWith('.tsx')), 'both kinds of file are read for typed years');
});

test('every tile of the views has f=, or s= and y=, or is listed with its reason', () => {
  const r = applyAllow(findings().filter((f) => f.kind === 'Kpi'), allow.filter((e) => e.kind === 'Kpi'));
  assert.deepEqual(r.unallowed.map(describe), [], 'a tile with no source or no year: give it s= and y= (data-src and data-y), or list it in provenance-allow.json with the reason');
});

const LINE_KINDS = ['SourceLine', 'PagesLine', 'PageLine', 'SourcesLine', 'src-line'];
test('every source line of the views has y= or pages=, names its years, or is listed with its reason', () => {
  const r = applyAllow(findings().filter((f) => LINE_KINDS.includes(f.kind)), allow.filter((e) => LINE_KINDS.includes(e.kind)));
  assert.deepEqual(r.unallowed.map((f) => `${describe(f)} | ${f.text}`), [], 'a line with no year: give it its year (y=, read=, the year of each source of its items), or list it in provenance-allow.json with the reason');
});

test('the scan of lines reads the places that print one: the lines the data leaves without a year are found, so their entries are not stale', () => {
  assert.ok(findings().filter((f) => f.kind === 'src-line').length >= 5, 'the inline lines that name no year are found');
  assert.ok(findings().filter((f) => f.kind === 'SourcesLine').length >= 2, 'the lists of sources with no year are found');
  // the foot of the World fleet block has its year: the line that was printed with none is not a finding
  assert.ok(!findings().some((f) => f.file === 'components/views/VesselView.tsx' && f.kind === 'PageLine'));
});

test('no sentence of the ninth release is back in the views', () => {
  const r = applyAllow(findings().filter((f) => f.kind === 'literal'), allow.filter((e) => e.kind === 'literal'));
  assert.deepEqual(r.unallowed.map(describe), []);
});

test('every distance of the views, the lane table, the finder and the map labels is in a block that names the routing edition, or is listed with its reason', () => {
  const r = applyAllow(findings().filter((f) => f.kind === 'distance'), allow.filter((e) => e.kind === 'distance'));
  assert.deepEqual(r.unallowed.map((f) => `${describe(f)} | ${f.text}`), [], 'a distance with no edition: add the line `<DistancesNote />` under it, or list it in provenance-allow.json with the reason');
});

test('the scan of distances reads the files that print them', () => {
  // a scan that read nothing would pass everything: the pages and labels that carry the edition are read, and each is found to print a distance
  for (const f of ['components/views/LaneView.tsx', 'components/views/RouteView.tsx', 'components/views/VesselView.tsx', 'components/views/shared.tsx', 'components/RouteFinder.tsx', 'components/LaneTable.tsx', 'map/modules/routes.ts']) {
    assert.ok(DISTANCE_SCANNED.includes(f), `${f} is scanned for distances`);
    assert.match(read(f), /\bnm\b/, `${f} prints a distance`);
  }
  assert.ok(findings().filter((f) => f.kind === 'distance').length >= 4, 'the places left on purpose are found, so their entries are not stale');
});

test('no reading year is typed in a .ts or .tsx file of the site', () => {
  const r = applyAllow(findings().filter((f) => f.kind === 'year-literal'), allow.filter((e) => e.kind === 'year-literal'));
  assert.deepEqual(r.unallowed.map((f) => `${describe(f)} | ${f.text}`), [], 'a year in a string or a template is a year typed in the code: read it from the data');
});

test('the allow list holds no stale entry, and every entry has a reason', () => {
  const r = applyAllow(findings(), allow);
  assert.deepEqual(r.stale.map((e) => `${e.file} ${e.kind} ${e.label ?? e.text}`), [], 'an entry that matches nothing: the tile was fixed or renamed, remove the entry');
  assert.deepEqual(r.invalid.map((e) => `${e.file} ${e.kind} ${e.label ?? e.text}`), [], 'an entry needs a file, a kind, a label or a text, and a reason of a sentence');
  const kinds = new Set(['Kpi', 'SourceLine', 'PagesLine', 'PageLine', 'SourcesLine', 'src-line', 'literal', 'year-literal', 'distance']);
  for (const e of allow) assert.ok(kinds.has(e.kind), `${e.file}: unknown kind ${e.kind}`);
  assert.equal(new Set(allow.map((e) => `${e.file}|${e.kind}|${e.label ?? ''}|${e.text ?? ''}`)).size, allow.length, 'an entry is listed twice');
});

// ---------------------------------------------------------------- the block of customs districts of the lane pages

test('the block of customs districts is in the scanned lists, and its source line has s and y', () => {
  const f = 'components/views/LanePortSplit.tsx';
  assert.ok(SCANNED.includes(f), `${f} is scanned for tiles and source lines`);
  assert.ok(LINE_SCANNED.includes(f), `${f} is scanned for lines written with the class of a source line`);
  const lines = elements(read(f), ['SourceLine'], f);
  assert.equal(lines.length, 1, 'the block prints one source line');
  assert.ok(lines[0].attrs.s && !lines[0].attrs.s.missing, 'the source line has s');
  assert.ok(lines[0].attrs.y && !lines[0].attrs.y.missing, 'the source line has y');
  assert.equal(findings().filter((x) => x.file === f).length, 0, `no finding in ${f}`);
  // the line of districts under the "Load" line of the country page carries its source and year as attributes
  assert.match(read('components/views/CountryBlocks.tsx'), /data-src="atlas" data-y=\{String\(g\.y\)\}/);
});

test('mutation: a source line of the block with its y left out is a finding', () => {
  const f = 'components/views/LanePortSplit.tsx';
  const text = read(f);
  assert.ok(text.includes('<SourceLine s="atlas" y={g.y} '), 'the source line is written as the test expects');
  const bad = text.replace('<SourceLine s="atlas" y={g.y} ', '<SourceLine s="atlas" ');
  assert.ok(tileFindings(bad, f).some((x) => x.kind === 'SourceLine'), 'the scan finds the source line with no year');
  assert.equal(tileFindings(text, f).length, 0, 'the real block has none');
});
