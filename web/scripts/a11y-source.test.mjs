/**
 * What assistive technology gets from the pages, held to the source text of web/src: `node web/scripts/a11y-source.test.mjs`.
 *
 * There is no browser in the checks on GitHub, so what can be kept for good is kept by reading the source, in the manner of
 * colour-screens.test.mjs: a chart is one image with a name and a paragraph after it, nothing that can be operated lies inside an
 * image, every image is named, and the sections of the pages stay unnamed (an unnamed `section` is not a landmark; naming all of
 * them would make a landmark of each).
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { MAX_TABLE_ROWS, facts, summary } from '../src/lib/chartText.ts';
import { ACT_WINDOW_MS, OPENED_AFTER_MS, SETTLE_CAP_MS, isActKey } from '../src/lib/announce.ts';
import { LEGEND } from '../src/lib/legendText.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.resolve(here, '../src');
const src = (rel) => fs.readFileSync(path.join(SRC, rel), 'utf8');
const ROOT = path.resolve(here, '../..');
const readRoot = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

/** Every .tsx file of web/src, as [path relative to src, text]. */
function sources(dir = SRC, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) sources(p, out);
    else if (e.name.endsWith('.tsx')) out.push([path.relative(SRC, p), fs.readFileSync(p, 'utf8')]);
  }
  return out;
}
const ALL = sources();

/** The tag that starts at `from` (a "<"): up to its closing ">" outside braces and quotes. */
function readTag(text, from) {
  let depth = 0;
  let quote = null;
  for (let i = from + 1; i < text.length; i++) {
    const c = text[i];
    if (quote) {
      if (c === quote) quote = null;
    } else if (depth > 0) {
      if (c === '{') depth++;
      else if (c === '}') depth--;
      else if (c === '"' || c === "'" || c === '`') quote = c;
    } else if (c === '{') depth++;
    else if (c === '"') quote = c;
    else if (c === '>') return { tag: text.slice(from, i + 1), end: i + 1, self: text[i - 1] === '/' };
  }
  throw new Error('a tag that does not close');
}

/** The tags `<name ...>` of a text, each with its text and the text between its opening and its closing tag ('' when self-closing). */
function elements(text, name) {
  const out = [];
  const open = new RegExp(`<${name}(?=[\\s>/])`, 'g');
  for (let m; (m = open.exec(text)); ) {
    const t = readTag(text, m.index);
    let inner = '';
    if (!t.self) {
      let depth = 1;
      const scan = new RegExp(`<(/?)${name}(?=[\\s>/])`, 'g');
      scan.lastIndex = t.end;
      for (let s; (s = scan.exec(text)); ) {
        if (s[1]) depth--;
        else if (!readTag(text, s.index).self) depth++;
        if (!depth) {
          inner = text.slice(t.end, s.index);
          break;
        }
      }
    }
    out.push({ tag: t.tag, inner, at: m.index });
  }
  return out;
}

/** Every element that carries role="img": [file, element name, its tag text, the text inside it]. */
function images() {
  const out = [];
  for (const [file, text] of ALL) {
    for (const m of text.matchAll(/role="img"/g)) {
      const open = text.lastIndexOf('<', m.index);
      const name = /^<([A-Za-z][\w.]*)/.exec(text.slice(open))[1];
      const el = elements(text, name).find((e) => e.at === open);
      out.push({ file, name, tag: el.tag, inner: el.inner });
    }
  }
  return out;
}

test('a chart is one image: role="img" is on the plot, which has a name, and the root of the chart has none', () => {
  const t = src('components/charts/TimeChart.tsx');
  assert.equal(t.match(/role="img"/g)?.length, 1);
  const plot = elements(t, 'div').find((e) => /class="tc-plot"/.test(e.tag));
  assert.ok(plot, 'the plot element is gone');
  assert.match(plot.tag, /role="img"/);
  assert.match(plot.tag, /aria-label=\{name\}/);
  const root = elements(t, 'div').find((e) => /class="tc"/.test(e.tag));
  assert.ok(root, 'the root element is gone');
  assert.doesNotMatch(root.tag, /role=|aria-label/);
  // the name is the caller's, else the series and the unit, never a fixed phrase
  assert.match(t, /const name = props\.ariaLabel \?\? \[\.\.\.series\.map\(\(s\) => s\.label\), props\.unit\]/);
  assert.doesNotMatch(t, /Time series chart/);
});

test('nothing that can be operated lies inside an image', () => {
  const imgs = images();
  assert.ok(imgs.length >= 3, 'the images of the pages were not found');
  for (const i of imgs) assert.doesNotMatch(i.inner, /<button|<input|<select|<textarea|<a[\s>]|role="group"|tabIndex|tabindex/, `${i.file}: <${i.name}> holds a control`);
  // the range buttons, the "Go to" field and the readout of a chart follow the image, not the other way round
  const t = src('components/charts/TimeChart.tsx');
  assert.ok(t.indexOf('role="group" aria-label="Time range"') < t.indexOf('role="img"'));
  // the small images are leaves: the bar of a price board, the marks of the coverage matrix (the sparkline of a board row is decoration)
  for (const [file, name] of [['components/PriceBoard.tsx', 'span'], ['components/Coverage.tsx', 'span']]) {
    const mine = imgs.filter((i) => i.file === file.replaceAll('/', path.sep));
    assert.ok(mine.length > 0, `${file}: no image`);
    for (const i of mine) assert.equal(i.name, name, `${file}`);
  }
});

test('every image has a name', () => {
  for (const i of images()) assert.match(i.tag, /aria-label=|aria-labelledby=/, `${i.file}: <${i.name}> has no name`);
});

test('the summary of a chart is a paragraph after the image, exposed, read in order and not described', () => {
  const t = src('components/charts/TimeChart.tsx');
  const para = [...t.matchAll(/<p class="sr-only">\{text\}<\/p>/g)];
  assert.equal(para.length, 1);
  // it is the line that follows the plot, before the footer line
  assert.match(t, /class="tc-plot"[^\n]*\/>\n\s*\{text && <p class="sr-only">\{text\}<\/p>\}\n/);
  assert.ok(t.indexOf('<p class="sr-only">') < t.indexOf('class="tc-foot"'));
  assert.doesNotMatch(para[0][0], /aria-hidden/);
  assert.doesNotMatch(t, /aria-hidden=\{?"?true[^>]*>\{text\}/);
  assert.doesNotMatch(t, /aria-describedby/);
  // the readout of the chart stays silent and is not touched
  assert.match(t, /<div class="tc-readout" aria-live="off">/);
  // the price chart has no summary: its series have different units and thousands of days
  assert.match(src('components/PriceDrawer.tsx'), /summary=\{false\}/);
});

/** The two memos of TimeChart that write words, each cut at its own markers: a line the summary and the table both hold must be read in the block that speaks of it. */
function wordBlocks() {
  const t = src('components/charts/TimeChart.tsx');
  const once = (marker) => {
    const at = t.indexOf(marker);
    assert.ok(at >= 0 && t.indexOf(marker, at + 1) < 0, `TimeChart.tsx holds ${marker} exactly once`);
    return at;
  };
  const a = once('const text = useMemo(');
  const b = once('const tab = useMemo(');
  const c = once('return (\n    <div class="tc">');
  assert.ok(a < b && b < c, 'the summary memo, the table memo and the markup come in this order');
  return { t, text: t.slice(a, b), tab: t.slice(b, c) };
}

test('the words of the summary are the readout\'s own: the same number and date formats, inside the summary\'s own block', () => {
  const { t, text } = wordBlocks();
  assert.ok(text.length > 200, 'the summary block is there');
  assert.ok(text.includes("num: (v, i) => (props.readoutFormat ? props.readoutFormat(v) : fmtEst(v, !!props.estimated?.[i])),"), 'the summary writes a value as the readout does');
  assert.ok(text.includes('numTotal: (v) => (props.readoutFormat ? props.readoutFormat(v) : fmt(v)),'), 'the summary writes a total as the readout does');
  assert.ok(text.includes('date: (t) => fmtTime(t, xf),'), 'the summary writes a date as the readout does');
  // the readout writes a value and a total with the same expressions
  assert.match(t, /props\.readoutFormat \? props\.readoutFormat\(s\.values\[i\]\) : fmtEst\(s\.values\[i\], !!props\.estimated\?\.\[i\]\)/);
  assert.match(t, /props\.readoutFormat \? \(series\.some\(\(s\) => s\.values\[i\] != null\) \? props\.readoutFormat\(total\) : '—'\) : fmt\(total\)/);
  // a stack has a total in the words exactly when it has one in the readout
  assert.ok(text.includes('total: !!stacked && props.showTotal !== false,'), 'the summary has a total when the stack does');
  // what the callers give the chart reaches the words: the count of estimates, the unit after each value, "week of" before each date
  assert.ok(text.includes('est: props.estimated,'), 'the summary counts the Atlas estimates the caller flags');
  assert.ok(text.includes('unit: props.unit,'), 'the summary says the caller\'s unit after every value');
  assert.ok(text.includes('datePrefix: props.datePrefix,'), 'the summary says "week of" on a weekly chart');
});

test('the summary follows the window the chart shows: the points of the window, from the scale that uPlot reports once it is loaded', () => {
  const { text } = wordBlocks();
  // the window is the one of the chart (win) when it belongs to the points drawn now, else the one the props ask for
  assert.ok(text.includes('let w: [number, number] = win && win.x === x ? win.w : [xMin, xMax];'), 'the window of the summary is the chart\'s own, for these points');
  assert.ok(text.includes('const ix = windowOf(x, w[0], w[1]);'), 'the points of the window');
  assert.ok(text.includes('from: ix ? ix[0] : 0,'), 'the summary starts at the first point of the window');
  assert.ok(text.includes('to: ix ? ix[1] : -1,'), 'the summary ends at the last point of the window');
  // a window with no point says "No values.", it is not widened to the whole series
  assert.doesNotMatch(text, /from: 0,|to: x\.length - 1,/);
  // and the memo is made again when the window moves
  assert.match(text, /\[wantText, win, x, series,/);
});

test('the weekly charts say "week of" before every date; no other chart does', () => {
  for (const f of ['components/views/ChokepointView.tsx', 'components/views/PortTrafficSection.tsx']) assert.match(src(f), /height=\{190\}\n\s*datePrefix="week of "\n/, f);
  for (const [file, text] of ALL) if (!/ChokepointView|PortTrafficSection/.test(file)) assert.doesNotMatch(text, /datePrefix=/, file);
});

test('the units of the weekly charts and the estimate flag of the lane history are the callers\' own, written where the chart is made', () => {
  // the passage chart: a volume is in Mt/day, a count in vessels/day (the summary says the unit after every value)
  const choke = src('components/views/ChokepointView.tsx');
  assert.equal(choke.match(/unit=\{chart\.vol \? /g)?.length, 1);
  assert.ok(choke.includes("unit={chart.vol ? 'Mt/day' : 'vessels/day'}"), 'a volume chart says Mt/day and a count chart says vessels/day');
  // the port chart: a count of calls, or an estimated tonnage, per week
  const port = src('components/views/PortTrafficSection.tsx');
  assert.ok(port.includes("const CHART_UNIT: Record<Measure, string> = { calls: 'calls/week', exports: 'kt/week, estimate', imports: 'kt/week, estimate' };"), 'the units of the port chart');
  assert.ok(port.includes('unit={CHART_UNIT[measure]}'), 'the port chart takes its unit from CHART_UNIT');
  // an atlas file is all estimate: the lane history says so (two significant digits in the readout, "Atlas estimate" in the words)
  const lane = src('components/views/LaneView.tsx');
  assert.equal(lane.match(/<HistoryChart\b/g)?.length, 1);
  assert.ok(lane.includes("allEst={file.s === 'atlas'}"), 'the lane history knows that a file of the atlas is an estimate');
});

test('the module that writes the summary imports nothing and keeps nothing', () => {
  const t = src('lib/chartText.ts');
  assert.doesNotMatch(t, /^\s*import\b/m);
  assert.doesNotMatch(t, /\bimport\s*\(|\brequire\s*\(/);
  assert.doesNotMatch(t, /localStorage|sessionStorage|indexedDB|location\.|\.hash\b/);
});

test('the sections of the pages stay unnamed: an unnamed section is not a landmark', () => {
  let seen = 0;
  for (const [file, text] of ALL) {
    const f = file.replaceAll(path.sep, '/');
    if (!(f.startsWith('components/views/') || f === 'components/ui.tsx' || f === 'components/MonthlyTrade.tsx')) continue;
    // the `Section` of the monthly blocks is the component of ui.tsx, which renders a `section`: it takes no name either
    if (f === 'components/MonthlyTrade.tsx') {
      for (const e of elements(text, 'Section')) {
        seen++;
        assert.doesNotMatch(e.tag, /aria-label|aria-labelledby/, `${f}: <Section> is named`);
      }
    }
    for (const name of ['section', 'aside']) {
      for (const e of elements(text, name)) {
        seen++;
        assert.doesNotMatch(e.tag, /aria-label|aria-labelledby/, `${f}: <${name}> is named`);
      }
    }
  }
  assert.ok(seen > 0, 'no section was found');
});

test('the source and the years stay beside the summary of an annual chart: the summary does not repeat them', () => {
  for (const f of ['components/views/LaneView.tsx', 'components/views/RouteView.tsx']) {
    const t = src(f);
    const at = t.indexOf('<HistoryChart');
    assert.ok(at > 0, `${f}: no history chart`);
    const rest = t.slice(at);
    const close = rest.indexOf('</Section>');
    assert.ok(close > 0, `${f}: the section does not close`);
    assert.match(rest.slice(0, close), /<SourceLine\b|<SourcesLine\b/, `${f}: the source line left the chart`);
  }
});

/** Every tag of a text, as written, skipping what the scanner cannot read (a comparison that looks like a tag). */
function tags(text) {
  const out = [];
  for (const m of text.matchAll(/<[A-Za-z][\w.]*(?=[\s>/])/g)) {
    try {
      out.push(readTag(text, m.index).tag);
    } catch {
      /* not a tag */
    }
  }
  return out;
}

test('the colour choice is a group of buttons, and a dropdown hands the focus back to its summary when a choice takes it away', () => {
  // aria-pressed is not a state a radio supports: a button that says it is pressed is a button, not a radio
  for (const [file, text] of ALL) {
    for (const tag of tags(text)) {
      assert.ok(!(/role="radio"/.test(tag) && /aria-pressed/.test(tag)), `${file}: a radio that carries aria-pressed: ${tag.slice(0, 80)}`);
    }
  }
  const panel = src('components/SidePanel.tsx');
  assert.doesNotMatch(panel, /radiogroup/);
  const group = elements(panel, 'div').filter((e) => /aria-label="Colour countries by"/.test(e.tag));
  assert.equal(group.length, 1);
  assert.match(group[0].tag, /role="group"/);
  const buttons = elements(group[0].inner, 'button');
  assert.ok(buttons.length > 0, 'the colour buttons are gone');
  for (const b of buttons) assert.match(b.tag, /aria-pressed=/);
  assert.doesNotMatch(group[0].inner, /aria-checked|role="radio"/);

  // a choice folds the dropdown under the focused button, and the x unmounts with its value: the focus falls to the page.
  // Dropdown reads where the focus is before it renders, and gives it to the summary if it was lost by the next frame
  // (the Escape key's own hand-back is the other summary focus)
  const at = panel.indexOf('function Dropdown(');
  assert.ok(at > 0, 'Dropdown is gone');
  const body = panel.slice(at, panel.indexOf('\n}\n', at));
  assert.match(body, /document\.activeElement/);
  assert.match(body, /requestAnimationFrame/);
  assert.equal(body.match(/querySelector\('summary'\)\?\.focus\(\)/g)?.length, 2, 'the summary takes the focus once for Escape and once after a choice');

  // the behaviour, not only the words: the focus is read before the render (`hadFocus`), the effect leaves at once when the focus was
  // not inside, and it gives the focus to the summary only if nothing took it by the next frame. Each line is pinned inside the block
  // it belongs to, so that a hand-back that never runs (`return;`, `hadFocus = false`) fails here.
  const read = body.indexOf('const hadFocus = !!root.current?.contains(document.activeElement);');
  assert.ok(read > 0, 'hadFocus is the focus as the render starts');
  assert.equal(body.match(/\bhadFocus\b/g)?.length, 2, 'hadFocus is written once and read once, in the effect');
  const effectAt = body.indexOf('useEffect(() => {', read);
  assert.ok(effectAt > read, 'the effect comes after the read');
  const effect = body.slice(effectAt, body.indexOf('\n  });', effectAt));
  assert.match(effect, /^useEffect\(\(\) => \{\n    if \(!hadFocus\) return;\n/, 'the effect leaves when the focus was not inside, and only then');
  const frame = effect.slice(effect.indexOf('requestAnimationFrame('));
  assert.ok(frame.startsWith('requestAnimationFrame(() => {'), 'the hand-back waits for the next frame');
  assert.match(frame, /const a = document\.activeElement;\n\s+if \(!a \|\| a === document\.body\) root\.current\?\.querySelector\('summary'\)\?\.focus\(\);/, 'it gives the focus to the summary only when it fell to the page');
});

test('one keyboard clock: the pages and the drawers ask lib/pageFocus.ts, which holds the only listener', () => {
  const focus = src('lib/pageFocus.ts');
  assert.doesNotMatch(src('components/DetailPanel.tsx'), /lastActivation/);
  assert.equal(focus.match(/let lastActivation\b/g)?.length, 1);
  assert.equal(focus.match(/addEventListener\(/g)?.length, 2, 'the key listener, and the one call that adds the three that end it');
  assert.match(focus, /for \(const type of \['pointerdown', 'popstate', 'hashchange'\]\) addEventListener\(type, \(\) => \(lastActivation = -Infinity\), true\);/, 'a press, a move in the history and an edited address end the key');
  assert.match(focus, /typeof addEventListener === 'function'/, 'the module can be imported where there is no window');
  assert.match(focus, /export function keyboardActivated\(ms = WISH_MS\): boolean/);
  assert.match(focus, /const WISH_MS = 20000;/);
  assert.match(focus, /export function wantPageFocus\(ms = WISH_MS\): void/, 'the key holds as long as the Search\'s wish');
  assert.match(focus, /document\.activeElement === heldBy/, 'a focus that has moved ends it');
  assert.match(focus, /export function peekPageFocus\(\): boolean/);
  // peek reads the wish of the search field and does not use it up
  const peek = focus.slice(focus.indexOf('export function peekPageFocus'));
  assert.doesNotMatch(peek.slice(0, peek.indexOf('\n}\n')), /until = /);
  assert.match(src('components/DetailPanel.tsx'), /asked \|\| keyboardActivated\(\)/);
  // no other file keeps a clock of the same kind
  for (const [file, text] of ALL) assert.doesNotMatch(text, /lastActivation/, `${file}: a second keyboard clock`);
});

test('Prices and History take the focus when a key opens them: the region is focusable, and nothing else moves the focus', () => {
  for (const [file, label, css] of [
    ['components/PriceDrawer.tsx', 'Price explorer', 'pd'],
    ['components/Timeline.tsx', 'History timeline', 'tl'],
  ]) {
    const text = src(file);
    assert.match(text, /import \{[^}]*\bkeyboardActivated\b[^}]*\} from '\.\.\/lib\/pageFocus'/, `${file}: the clock is not imported`);
    const sections = elements(text, 'section').filter((e) => e.tag.includes(`aria-label="${label}"`));
    assert.equal(sections.length, 1, `${file}: the section named "${label}"`);
    assert.match(sections[0].tag, /tabIndex=\{-1\}/, `${file}: the region cannot take the focus`);
    assert.match(sections[0].tag, /aria-hidden=\{!open\}/, `${file}: the closed region is hidden from assistive technology`);
    // the explorer also takes the focus when a price series is chosen with Enter in the Search (the wish of the Search, taken in the task of the request), open or not
    assert.match(text, file.includes('PriceDrawer') ? /if \(opened && keyboardActivated\(\)\) return focusWhenVisible\(el\);/ : /opened && el && keyboardActivated\(\)/, `${file}: the focus moves on a key only, and only when the drawer opens`);
    assert.match(text, /const wasOpen = useRef\(open\)/, `${file}: a drawer that is open at load does not take the focus`);
    assert.ok(css);
  }
  const css = src('styles/drawers.css');
  // a drawer that took the focus from the keyboard shows a ring inside its box, in the colour and the width of the site's other rings
  // (:focus-visible is false after a click, so a mouse visitor sees none)
  assert.match(css, /\.pd:focus-visible,\s*\.tl:focus-visible\s*\{\s*outline: 2px solid var\(--accent\);\s*outline-offset: -2px;\s*\}/);
  assert.doesNotMatch(css, /\.pd:focus-visible,\s*\.tl:focus-visible\s*\{[^}]*outline:\s*none/);
  assert.match(css, /\.pd :focus-visible,\s*\.tl :focus-visible\s*\{\s*outline: 2px solid var\(--accent\);/);
  // the Escape handling is the app's own, as before: the opener gets the focus back
  assert.match(src('App.tsx'), /restoreFocus\('prices'\)/);
  assert.match(src('App.tsx'), /restoreFocus\('history'\)/);
});

test('the header cells of the port table are in a row', () => {
  const port = src('components/views/PortTrafficSection.tsx');
  const rows = elements(port, 'div').filter((e) => /role="row"/.test(e.tag));
  const heads = elements(port, 'span').filter((e) => /role="columnheader"/.test(e.tag));
  assert.equal(heads.length, 4);
  assert.ok(rows.some((r) => elements(r.inner, 'span').filter((e) => /role="columnheader"/.test(e.tag)).length === 4), 'the header cells are not in one row');
});

test('a failure to load a block is said: the message is a status', () => {
  // the live region is in the page, empty, before the file answers; the text is put into it when the load fails
  const port = src('components/views/PortTrafficSection.tsx');
  const regions = elements(port, 'div').filter((e) => /role="status"/.test(e.tag));
  assert.equal(regions.length, 1);
  assert.match(regions[0].tag, /^<div role="status" class=\{failed \? 'section' : undefined\}>$/, 'always rendered, and the look of a section only when it holds the message');
  assert.match(regions[0].inner, /\{failed && \(/);
  assert.match(regions[0].inner, /<h3 class="section-title" aria-hidden="true">/, 'the title is drawn as the section draws it and is not read twice');
  assert.match(regions[0].inner, /Weekly port traffic is not available\./);
  assert.doesNotMatch(port, /return null;/, 'the component always renders its region');
  // the explorer's own statement: in the application's words, in a region that is in the page before any file fails, with no file name in it
  const drawer = src('components/PriceDrawer.tsx');
  assert.match(drawer, /<div role="status" class=\{error \? 'pd-msg' : undefined\}>\s+\{error \? 'The price series could not be loaded\.' : null\}\s+<\/div>/);
  assert.doesNotMatch(drawer, /Could not load the price series/);
});

test('the sparkline of a board row is decoration: the row\'s button already says the transits and the gap', () => {
  const board = src('components/views/BoardView.tsx');
  assert.doesNotMatch(board, /role="img"/);
  const spark = elements(board, 'svg').filter((e) => /viewBox=\{`0 0 \$\{w\} \$\{h\}`\}/.test(e.tag));
  assert.equal(spark.length, 1);
  assert.match(spark[0].tag, /aria-hidden="true"/);
  assert.doesNotMatch(spark[0].tag, /aria-label/);
});

test('the glyph of a fold has an empty alternative text: a fold reads without the name of the glyph', () => {
  // a browser that does not know the syntax reads the glyph, as before
  assert.match(src('styles/section-fold.css'), /\.sec-fold-btn::before\s*\{\s*content: '▸';\s*content: '▸' \/ '';/);
  assert.match(src('styles/app.css'), /\.route-group > summary::before\s*\{\s*content: '▸';\s*content: '▸' \/ '';/);
});

test('a percentage of each monthly table says what it is against, for assistive technology only', () => {
  const text = src('components/EnergyMonthly.tsx');
  const bodyOf = (name) => {
    const at = text.indexOf(`function ${name}(`);
    assert.ok(at > 0, `${name} is there`);
    return text.slice(at, text.indexOf('\n}\n', at));
  };
  const pct = (name) => elements(bodyOf(name), 'span').filter((e) => /class=\{`mo-pct/.test(e.tag));
  // the three tables, each against what its own header and data say: the average of the base year (the latest-month table and the range
  // table: the header "<year> avg"), the end of the year before (the stocks: the header "vs <month>", the row's own `end`)
  const [latest] = pct('LatestTable');
  assert.equal(pct('LatestTable').length, 1);
  assert.match(latest.inner, /r\.p != null && <span class="sr-only">against the \{base\} average: <\/span>/);
  assert.match(latest.inner, /\{signedPct\(r\.p\)\}/);
  const [range] = pct('RangeTable');
  assert.equal(pct('RangeTable').length, 1);
  assert.match(range.inner, /r\.p != null && <span class="sr-only">against the \{props\.baseYear\} average: <\/span>/);
  assert.match(range.inner, /\{signedPct\(r\.p\)\}/);
  assert.match(bodyOf('RangeTable'), /<span>\{props\.baseYear\} avg<\/span>/, 'the column the words name is the one the header names');
  const [stock] = pct('Stocks');
  assert.equal(pct('Stocks').length, 1);
  assert.match(stock.inner, /r\.end && <span class="sr-only">against \{monthName\(r\.end\.m\)\}: <\/span>/);
  assert.match(stock.inner, /\{signedPct\(chg\)\}/);
  assert.match(bodyOf('Stocks'), /const chg = r\.end \? \(r\.la\.v \/ r\.end\.v - 1\) \* 100 : null;/, 'the figure is measured from the row\'s own `end`, the month the words name');
  // no other percentage is printed by a span of this file without its words
  assert.equal(text.match(/class=\{`mo-pct/g)?.length, 3, 'a fourth percentage needs its words and a line here');
  assert.equal(text.match(/class="sr-only">against /g)?.length, 3);
});

test('the two monthly blocks: a chart with its words, a table that is a table, controls that say their state, a sparkline that is decoration', () => {
  const text = src('components/MonthlyTrade.tsx');
  const bodyOf = (name) => {
    const at = text.indexOf(`function ${name}(`);
    assert.ok(at > 0, `${name} is there`);
    return text.slice(at, text.indexOf('\n}\n', at));
  };
  // the chart of two declarations asks for the words of each; the chart of one has the ordinary paragraph; no other file asks
  assert.match(elements(bodyOf('MonthlyTwo'), 'TimeChart')[0].tag, /\ssummaryEach[\s/>]/);
  assert.doesNotMatch(elements(bodyOf('MonthlyOne'), 'TimeChart')[0].tag, /summaryEach|summary=\{false\}/);
  // both charts write the dates of their words as months ("Sep 2026"): a day would name a date that no figure has
  assert.match(elements(bodyOf('MonthlyOne'), 'TimeChart')[0].tag, /\sxFormat="month"/);
  assert.match(elements(bodyOf('MonthlyTwo'), 'TimeChart')[0].tag, /\sxFormat="month"/);
  // the table: a header row of the five columns and, in each row of the body, the five cells; nothing but rows lies inside the table
  const table = bodyOf('PartnerTable');
  const tables = elements(table, 'div').filter((e) => /role="table"/.test(e.tag));
  assert.equal(tables.length, 1);
  assert.match(tables[0].tag, /aria-label=\{`\$\{label\}, \$\{reporterLabel\(rep\)\}\$\{est \? `, \$\{ESTIMATE\}` : ''\}`\}/, 'the table is named by its group and its reporter, and for estimates ends with the estimate');
  const head = elements(tables[0].inner, 'div').filter((e) => /role="row"/.test(e.tag) && /mt-head/.test(e.tag));
  assert.equal(head.length, 1, 'one header row');
  assert.equal(elements(head[0].inner, 'span').filter((e) => /role="columnheader"/.test(e.tag)).length, 5);
  const rows = elements(tables[0].inner, 'div').filter((e) => /role="row"/.test(e.tag) && !/mt-head/.test(e.tag));
  assert.equal(rows.length, 1, 'one row of the body, written once');
  assert.equal(elements(rows[0].inner, 'span').filter((e) => /role="cell"/.test(e.tag)).length, 5);
  assert.doesNotMatch(tables[0].inner.replace(head[0].inner, '').replace(rows[0].inner, ''), /<button/, 'a control lies outside the rows, not between them: the button of "Show all" is not inside the table');
  assert.equal(elements(tables[0].inner, 'button').length, elements(rows[0].inner, 'button').length, 'the only buttons inside the table are the partners\' names');
  // the button that shows every row follows the table, after it, and carries its state
  const showAll = elements(table, 'button').filter((e) => /act-btn/.test(e.tag));
  assert.equal(showAll.length, 1);
  assert.match(showAll[0].tag, /aria-expanded=\{all\}/);
  assert.ok(showAll[0].at > tables[0].at + tables[0].inner.length, 'the button is after the table');
  // the 24-month line is decoration: its header and its cells leave the tree together, so the header row and the rows keep as many cells
  assert.match(elements(head[0].inner, 'span').find((e) => e.inner === '24 months').tag, /aria-hidden="true"/);
  const trendCell = elements(rows[0].inner, 'span').find((e) => /<TrendLine/.test(e.inner));
  assert.match(trendCell.tag, /role="cell" aria-hidden="true"/);
  assert.match(table, /<TrendLine [^>]*\/>/);
  // the column of the base year is hidden by CSS on a phone, header and cells alike
  assert.equal(elements(text, 'span').filter((e) => /mt-c-base/.test(e.tag) && /role="columnheader"/.test(e.tag)).length, 1);
  assert.equal(elements(rows[0].inner, 'span').filter((e) => /mt-c-base/.test(e.tag) && /role="cell"/.test(e.tag)).length, 1);
  assert.match(src('styles/monthly-trade.css'), /@media \(max-width: 480px\)\s*\{[^@]*\.mt-c-base\s*\{\s*display: none;/);
  // the change says what it is against, for assistive technology only, and the column it names is the one the header names
  const pct = elements(rows[0].inner, 'span').find((e) => /mt-pct/.test(e.tag));
  assert.match(pct.inner, /<span class="sr-only">against \{baseHead\(m\.base, est\)\}: <\/span>/);
  assert.match(pct.inner, /\{signedPct\(r\.change, est\)\}/);
  assert.match(table, /role="columnheader" class="mt-c-base">\{baseHead\(m\.base, est\)\}<\/span>/, 'the header of the column the words name');
  assert.equal(text.match(/class="sr-only">against /g)?.length, 1, 'a second percentage needs its words and a line here');
  // the chips are a named group of toggle buttons, and a fold carries its state (the fold is the Section of ui.tsx)
  const group = elements(bodyOf('GroupMonthly'), 'div').filter((e) => /role="group"/.test(e.tag));
  assert.equal(group.length, 1);
  assert.match(group[0].tag, /aria-label="Reporter"/);
  const chips = elements(group[0].inner, 'button');
  assert.equal(chips.length, 1);
  assert.match(chips[0].tag, /aria-pressed=\{k === at\}/);
  assert.match(src('components/ui.tsx'), /<button[^>]*sec-fold-btn[^>]*aria-expanded=\{/);
  // a name that is a country is a button, and nothing else in the blocks is a link or has a key handler
  assert.equal(elements(text, 'button').filter((e) => /onClick=\{(open|\(\) => select\()/.test(e.tag)).length, 3, 'the reporter\'s name on the chart of one declaration, on each reading of two, and the partner\'s name');
  assert.doesNotMatch(text, /onKey(Down|Up|Press)|tabIndex|role="button"|role="img"/, 'no key handler, no tab stop of its own, no role that stands for a button or an image');
});

test('in the two monthly blocks a title is never the only carrier of a figure or of a count of months: each cell of the strip and of the table prints it as text', () => {
  const text = src('components/MonthlyTrade.tsx');
  const bodyOf = (name) => {
    const at = text.indexOf(`function ${name}(`);
    assert.ok(at > 0, `${name} is there`);
    return text.slice(at, text.indexOf('\n}\n', at));
  };
  // a cell of the strip prints its label, its value (or the words in its place) and the line under it as text, whatever its title says
  const cell = elements(bodyOf('Cell'), 'div').find((e) => /class="mt-cell"/.test(e.tag));
  assert.ok(cell, 'the cell of the strip');
  assert.match(cell.inner, /<span class="mt-k">\{props\.label\}<\/span>/);
  assert.match(cell.inner, /<span class="mt-v mt-none">\{props\.none \?\? 'no figure'\}<\/span> : <span class="mt-v">\{props\.value\}<\/span>/);
  assert.match(cell.inner, /<small>\{props\.sub\}<\/small>/);
  // and each cell is given its figure through the formatting call, and its line through the module's words
  const cells = elements(bodyOf('Sums'), 'Cell');
  assert.equal(cells.length, 3, 'the last twelve months, the base year, the change');
  assert.match(cells[0].tag, /value=\{last\.sum == null \? null : fig\(last\.sum\)\}[^]*sub=\{lastLine\(last, est\)\}/);
  assert.match(cells[1].tag, /value=\{base\.sum == null \? null : fig\(base\.sum\)\}[^]*sub=\{baseLine\(base, m\.base, est\)\}/);
  assert.match(cells[2].tag, /value=\{change != null \? signedPct\(change, est\) : null\}[^]*sub=\{`last 12 months against \$\{m\.base\}`\}/);
  // the cells of the table: the name, the two sums with their counts, the change; the 24-month line is decoration and is hidden from assistive technology
  const table = bodyOf('PartnerTable');
  const row = elements(table, 'div').find((e) => /role="row"/.test(e.tag) && !/mt-head/.test(e.tag));
  const spans = elements(row.inner, 'span').filter((e) => /role="cell"/.test(e.tag));
  assert.equal(spans.length, 5);
  const [name, trend, last, base, change] = spans;
  assert.match(trend.tag, /aria-hidden="true"/);
  assert.match(name.inner, /\{name\}[^]*<\/button>/);
  // a sum prints its figure; with no month it prints "none recorded" (no figure, for an estimate) and the count "0 of 12 months" for a screen reader; from one to eleven months it prints the count, "7 of 12", with the word "months" for a screen reader
  const sumText = (w) => new RegExp(`\\{r\\.${w}\\.sum != null \\? \\(\\s*fmtFlow\\(inUnit\\(r\\.${w}\\.sum, unit\\), unit, est\\)\\s*\\) : \\(\\s*<span class="mt-none">\\s*\\{noneText\\(est\\)\\}\\s*<span class="sr-only"> \\{monthCount\\(0\\)\\}</span>\\s*</span>\\s*\\)\\}`);
  assert.match(last.inner, sumText('last'));
  assert.match(last.inner, /\{r\.last\.n > 0 && r\.last\.n < 12 && <Count n=\{r\.last\.n\} \/>\}/);
  assert.match(base.inner, sumText('base'));
  assert.match(base.inner, /\{r\.base\.n > 0 && r\.base\.n < 12 && <Count n=\{r\.base\.n\} \/>\}/);
  const count = bodyOf('Count');
  assert.match(count, /<small>\s*\{monthCountShort\(n\)\}\s*<span class="sr-only"> months<\/span>\s*<\/small>/);
  assert.match(change.inner, /\{signedPct\(r\.change, est\)\}/);
  assert.match(change.inner, /<span class="mt-none">no figure<\/span>/);
  // no cell that is read has its text only in an attribute: strip the attributes of every tag inside it and some text or expression is left
  for (const c of [name, last, base, change]) {
    const noTags = c.inner.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
    assert.ok(/[A-Za-z{]/.test(noTags), `a cell with only attributes: ${c.tag}`);
  }
  // the dagger of a row and the sentence for a screen reader are the same sentence, and the footnote that says what the dagger is is text
  assert.match(table, /<span class="sr-only">\{weights\}<\/span>/);
  assert.match(table, /\{marked && <div class="mt-note muted small">† UN Comtrade estimated part of the net weight of the partners marked\.<\/div>\}/);
  // the double dagger beside the base-year figure of a row whose pair lies outside the band: the sentence is the mark's title and its screen-reader text, not the title of the cell alone, and the footnote that says what the mark is is text
  assert.match(base.inner, /\{compared && \(\s*<span class="mt-mark" title=\{compared\}>\s*<span aria-hidden="true">‡<\/span>\s*<span class="sr-only">\{compared\}<\/span>\s*<\/span>\s*\)\}/);
  assert.match(base.tag, /title=\{baseText\}/, 'the title of the cell holds the base year as declared; the comparison is carried by the mark');
  assert.doesNotMatch(base.tag, /compared|xLine/, 'the comparison is not the title of the cell');
  assert.match(table, /\{compared\.length > 0 && <div class="mt-note mt-note-band muted small">‡ \{bandFootnote\([^}]+\}\)\)\)\}<\/div>\}/);
  assert.match(src('styles/monthly-trade.css'), /@media \(max-width: 480px\)\s*\{[^@]*\.mt-note-band\s*\{\s*display: none;/, 'the footnote goes with the column that holds its mark');
  // the header says the month the window ends in, as text for a screen reader beside its title
  assert.match(table, /<span role="columnheader" title=\{`The 12 months to \$\{toLabel\}`\}>\s*Last 12 months<span class="sr-only"> to \{toLabel\}<\/span>/);
});

test('a page whose heading is only its id has no title: the page focus and the status line wait for the name', () => {
  const panel = src('components/DetailPanel.tsx');
  const at = panel.indexOf('function readTitle(');
  assert.ok(at > 0);
  const read = panel.slice(at, panel.indexOf('\n}\n', at));
  assert.match(read, /\(sel && titleIsId\(title, sel\.id\)\)\) return null;/);
  assert.match(panel, /import \{ titleIsId \} from '\.\.\/lib\/announce';/);
  // a lane whose file has not loaded has the bare kind for kicker: its heading (two countries) is not yet the page's title
  assert.match(read, /if \(kicker === 'Seaborne lane'\) return null;/);
  assert.match(src('components/views/LaneView.tsx'), /const kicker = `\$\{mixed \? 'Sea and overland lane' : 'Seaborne lane'\} · /, 'a loaded lane never has the bare kind for kicker');
  // the loading headings are the views' own and stay as they are: the id of the page
  for (const [file, kicker] of [['RouteView', 'Freight route'], ['ChokepointView', 'Chokepoint'], ['VesselView', 'Vessel class']]) {
    assert.match(src(`components/views/${file}.tsx`), new RegExp(`<div class="detail-kicker">${kicker}</div><h2 class="detail-title">\\{id\\}</h2>`), `${file} prints its id while it loads`);
  }
  // the exact comparison: a name differs from its id by its capital
  assert.match(src('lib/announce.ts'), /export function titleIsId\(title: string, id: string\): boolean \{\n  return title === id;\n\}/);
});

test('the status line is one polite region, mounted once, fed by the pure module', () => {
  const status = src('components/Status.tsx');
  const node = elements(status, 'div').filter((e) => /role="status"/.test(e.tag));
  assert.equal(node.length, 1);
  for (const attr of ['role="status"', 'aria-live="polite"', 'aria-atomic="true"']) assert.ok(node[0].tag.includes(attr), attr);
  assert.match(node[0].tag, /class="sr-only"/);
  const app = src('App.tsx');
  assert.equal(app.match(/<Status\b/g)?.length, 1, 'App mounts the status line once');
  assert.equal(app.match(/import \{ Status \} from/g)?.length, 1);
  // the same node is not mounted anywhere else
  for (const [file, text] of ALL) if (file !== 'App.tsx') assert.doesNotMatch(text, /<Status\b/, `${file}: a second status line`);
  // the text is replaced in the next frame, so that the same sentence is spoken twice
  assert.match(status, /el\.textContent = ''/);
  assert.match(status, /requestAnimationFrame\(/);
  // it speaks only for a change that follows an act of the visitor within a short window: no permanent flag (a key pressed while the
  // page loaded must not turn the app's own colouring into a choice), the time of the last act, and only the keys that make a choice
  assert.doesNotMatch(status, /\bacted\b/, 'no flag that stays true');
  assert.doesNotMatch(status, /let lastAct\b/, 'the time of the last act is the module\'s, shared with the store');
  assert.match(status, /const act = \(\) => \{\n\s+noteAct\(clock\(\)\);\n\s+\};/);
  assert.match(status, /const actKey = \(e: KeyboardEvent\) => \{\n\s+if \(isActKey\(e\.key\)\) act\(\);\n\s+\};/);
  for (const [type, fn] of [['keydown', 'actKey'], ['pointerdown', 'act'], ['click', 'act']]) {
    assert.ok(status.includes(`window.addEventListener('${type}', ${fn}, true);`), `the ${type} listener`);
    assert.ok(status.includes(`window.removeEventListener('${type}', ${fn}, true);`), `the ${type} listener is removed`);
  }
  // a click that no press or key came before is an act (how assistive technology activates a control): it is on the list, and these are not
  assert.doesNotMatch(status, /addEventListener\('(keyup|mousedown|pointerup|focus|hashchange|popstate)'/, 'only the acts of the list: a move in the history is noted by the store (see the next test)');
  // the decision is the pure function's, called with the last act and the clock
  const decide = status.slice(status.indexOf('const decide = () => {'), status.indexOf('const stop = effect('));
  assert.match(decide, /const p = announced\(a, prev, lastAct\(\), clock\(\)\);\n\s+if \(!p\) return;/);
  assert.doesNotMatch(decide, /\bplan\(/, 'decide does not skip the window by calling plan itself');
  assert.match(status, /import \{[^}]*\bannounced\b[^}]*\bisActKey\b[^}]*\blastAct\b[^}]*\bnoteAct\b[^}]*\} from '\.\.\/lib\/announce'/);
  // one clock, read through one function that a test can replace
  assert.equal(status.match(/performance\.now\(\)/g)?.length, 1, 'the clock is read in one place');
  assert.match(status, /const clock = \(\) => performance\.now\(\);/);
  // a country the catalogue does not have is a page that opened, not an isolation of the map
  assert.match(status, /!unknownKind\(sel\)/);
});

test('a move through the history is an act that the line knows of before the change it causes is judged', () => {
  const store = src('lib/store.ts');
  const navigate = store.slice(store.indexOf('function onNavigate() {'), store.indexOf('// ---------------------------------------------------------------- route finder'));
  assert.ok(navigate.length > 100, 'onNavigate found');
  // the act is noted after the guard that ignores an address already shown, and before the address is applied
  const at = ['if (location.hash === currentHash()) return;', 'noteAct(performance.now());', 'applyHash(st);'].map((x) => navigate.indexOf(x));
  assert.ok(at.every((i) => i >= 0), 'the guard, the act and the application are all in onNavigate');
  assert.ok(at[0] < at[1] && at[1] < at[2], 'the act is noted before the address is applied');
  assert.match(store, /import \{ noteAct \} from '\.\/announce';/);
  // Back, Forward and an edited address come through this function; the one apply at load does not, so nothing is noted at load
  assert.match(store, /window\.addEventListener\('popstate', onNavigate\);/);
  assert.equal(store.match(/noteAct\(/g)?.length, 1, 'one place notes the move, and the first address applied at load is not it');
  const start = store.slice(store.indexOf('// ---------------------------------------------------------------- start'));
  assert.doesNotMatch(start.slice(0, start.indexOf("window.addEventListener('popstate'")), /noteAct|onNavigate\(/, 'the first address is applied without an act');
});

test('the status line reads the same clock as the page focus, and the cap of the module', () => {
  const status = src('components/Status.tsx');
  assert.match(status, /import \{[^}]*\bkeyboardActivated\b[^}]*\bpeekPageFocus\b[^}]*\} from '\.\.\/lib\/pageFocus'/);
  // the cap is the module's, per plan: a plan that waits for a page's title has its own, longer one
  assert.match(status, /settled\(p\.plan, p\.since, now, complete\)/);
  assert.doesNotMatch(status, /SETTLE_CAP_MS/, 'the cap is read through settled(), never as the one number of every plan');
  assert.match(src('lib/announce.ts'), /export const OPENED_CAP_MS = 10_000;/);
  assert.match(status, /OPENED_AFTER_MS/);
  assert.match(status, /keyboardActivated\(\) \|\| peekPageFocus\(\)/);
  // no second listener for Enter or Space: the clock is the one of lib/pageFocus.ts
  assert.doesNotMatch(status, /e\.key === 'Enter'/);
  assert.match(src('lib/announce.ts'), /export const SETTLE_CAP_MS = \d+;/);
  // the window of an act, for the status line: one second and a half (the page focus has its own, longer one)
  assert.match(src('lib/announce.ts'), /export const ACT_WINDOW_MS = 1500;/);
  assert.equal(ACT_WINDOW_MS, 1500);
});

test('the pure module of the status line imports nothing, and no file of it stores or reads the address', () => {
  const announce = src('lib/announce.ts');
  assert.doesNotMatch(announce, /^\s*import\b/m, 'announce.ts must run as it is, without a build');
  const files = ['lib/announce.ts', 'components/Status.tsx', 'lib/chartText.ts', 'components/charts/ChartTable.tsx'].filter((f) => fs.existsSync(path.join(SRC, f)));
  assert.ok(files.length >= 3);
  for (const f of files) {
    for (const word of ['localStorage', 'sessionStorage', 'indexedDB', 'location.', '.hash']) assert.ok(!src(f).includes(word), `${f} holds ${word}`);
  }
});

test('the map writes the counts the status line needs, from the one place that draws the lines; the layer modules are not touched', () => {
  const controller = src('map/controller.ts');
  const at = controller.indexOf('export function setLineSet(');
  assert.ok(at > 0);
  const body = controller.slice(at, controller.indexOf('\n}\n', at));
  assert.match(body, /distinctLines\(features, kind\)/);
  assert.match(body, /lineCounts\.value = \{ \.\.\.lineCounts\.peek\(\), \[key\]: \{ n: distinctLines\(features, kind\), stamp: lineStamp\.peek\(\)\[key\] \?\? 0, /);
  // of the arcs over land, those whose sea or land is not known are counted apart: the status line says them with their own words
  assert.match(body, /\(key === 'land' \? \{ unknown: distinctLines\(features\.filter\(\(f\) => f\.properties\.unknown\), kind\) \} : \{\}\)/);
  assert.match(body, /key === 'lanes' \? 'lane' : key === 'routes' \? 'route' : 'land'/);
  assert.match(controller, /import \{ distinctLines \} from '\.\.\/lib\/announce'/);
  // the effect of a layer module runs setLineSet: reading the counts there would make it depend on what it writes
  assert.doesNotMatch(body, /lineCounts\.value\b(?! =)/);
  for (const f of ['map/modules/lanes.ts', 'map/modules/routes.ts', 'map/modules/landflows.ts']) {
    assert.doesNotMatch(src(f), /lineCounts|lineStamp|announce/, `${f} does not know about the counts`);
  }
  const store = src('lib/store.ts');
  assert.match(store, /export const lineCounts = signal<Record<string, \{ n: number; stamp: number; unknown\?: number \}>>\(\{\}\);/);
  assert.match(store, /export const lineStamp = signal<Record<string, number>>\(\{\}\);/);
});

test('MOVES agrees with the effects of the lane and route modules: what one reads, the table says it moves', () => {
  const effectOf = (file) => {
    const text = src(file);
    const from = text.indexOf('effect(() => {');
    assert.ok(from > 0, `${file}: its effect`);
    // up to the first await of the effect's own data: the signals are read before it
    return text.slice(from, text.indexOf('Promise.all', from));
  };
  const lanes = effectOf('map/modules/lanes.ts');
  for (const read of ['layers.value.flows', 'family.value', 'commodity.value', 'vesselClasses.value', 'selection.value', 'year.value']) assert.ok(lanes.includes(read), `lanes.ts no longer reads ${read}`);
  const routes = effectOf('map/modules/routes.ts');
  for (const read of ['vesselClasses.value', 'layers.value.routes', 'allRoutes.value', 'commodity.value', 'selection.value']) assert.ok(routes.includes(read), `routes.ts no longer reads ${read}`);
  for (const read of ['family.value', 'year.value']) assert.ok(!routes.includes(read), `routes.ts now reads ${read}: the table must say that it moves the routes`);
  const land = effectOf('map/modules/landflows.ts');
  for (const read of ['layers.value.flows', 'commodity.value', 'year.value', 'selection.value']) assert.ok(land.includes(read), `landflows.ts no longer reads ${read}`);
  for (const read of ['family.value', 'vesselClasses.value', 'layers.value.routes']) assert.ok(!land.includes(read), `landflows.ts now reads ${read}: the table must say that it moves the overland flows`);
  // and the table says the same, in the module's own words
  const table = src('lib/announce.ts');
  const row = (name) => table.match(new RegExp(`\\b${name}: \\[([^\\]]*)\\]`))?.[1].replace(/['\s]/g, '').split(',');
  assert.deepEqual(row('vessels'), ['lanes', 'routes']);
  assert.deepEqual(row('page'), ['lanes', 'routes', 'land']);
  assert.deepEqual(row('commodity'), ['lanes', 'routes', 'land']);
  assert.deepEqual(row('allRoutes'), ['routes']);
  assert.deepEqual(row('family'), ['lanes']);
  assert.deepEqual(row('year'), ['lanes', 'land']);
  assert.deepEqual(row('flows'), ['lanes', 'land']);
  assert.deepEqual(row('routes'), ['routes']);
  // the lanes drawn on a view are decided by these two reads
  assert.match(lanes, /else if \(fam === 'freight'\) plan = \[\]/);
});

test('the map keeps its two names and its role, and the paragraph that describes it is hidden on purpose, once', () => {
  const view = src('components/MapView.tsx');
  const main = elements(view, 'main').filter((e) => /id="map"/.test(e.tag));
  assert.equal(main.length, 1);
  assert.match(main[0].tag, /<main id="map" class="map-main" aria-label="Map">/);
  const app = elements(view, 'div').filter((e) => /role="application"/.test(e.tag));
  assert.equal(app.length, 1);
  assert.match(app[0].tag, /role="application" aria-label="World map of commodity flows"/);
  // the paragraph: once in the whole of web/src, aria-hidden, after the application div and inside the main
  let found = 0;
  for (const [, text] of ALL) found += (text.match(/id="map-summary"/g) ?? []).length;
  assert.equal(found, 1);
  const para = elements(view, 'p').filter((e) => /id="map-summary"/.test(e.tag));
  assert.equal(para.length, 1);
  assert.match(para[0].tag, /<p id="map-summary" class="sr-only" aria-hidden="true">/);
  assert.match(para[0].inner, /<MapSummary \/>/);
  assert.ok(main[0].inner.includes('id="map-summary"') && main[0].inner.indexOf('role="application"') < main[0].inner.indexOf('id="map-summary"'));
  // the two choices side by side: the chart's paragraph is read in order and is not hidden, the map's is read once, on focus
  const chart = src('components/charts/TimeChart.tsx');
  assert.doesNotMatch(chart, /aria-hidden[^>]*>\{text\}/);
  assert.match(chart, /<p class="sr-only">\{text\}<\/p>/);
});

test('the canvas is named "Map view" through the library\'s own string, and described by the paragraph', () => {
  const c = src('map/controller.ts');
  const at = c.indexOf('export function initMap(');
  assert.ok(at > 0);
  const body = c.slice(at, c.indexOf('\n}\n', at));
  const ctor = body.indexOf('new maplibregl.Map({');
  const tryAt = body.lastIndexOf('try {', ctor);
  const catchAt = body.indexOf('} catch', ctor);
  assert.ok(tryAt >= 0 && tryAt < ctor && ctor < catchAt);
  const guarded = body.slice(tryAt, catchAt);
  assert.match(guarded, /locale: \{ 'Map\.Title': 'Map view' \}/);
  assert.match(guarded, /map\.getCanvas\(\)\.setAttribute\('aria-describedby', 'map-summary'\);/);
  // no handler of the keyboard on the canvas, and the application role is not set from here
  assert.doesNotMatch(body, /getCanvas\(\)\.addEventListener\('key/);
  assert.doesNotMatch(body, /setAttribute\('role'/);
  // the string is the one this build of the library reads for the name of its canvas
  const lib = path.join(here, '../node_modules/maplibre-gl/dist/maplibre-gl-dev.js');
  if (fs.existsSync(lib)) {
    const js = fs.readFileSync(lib, 'utf8');
    assert.match(js, /'Map\.Title': 'Map'/);
    assert.match(js, /setAttribute\('aria-label', this\._getUIString\('Map\.Title'\)\)/);
  }
});

test('the skip links are the way past the markers, and are not touched', () => {
  const app = src('App.tsx');
  const links = elements(app, 'a').filter((e) => /class="skip-link"/.test(e.tag));
  assert.equal(links.length, 2);
  assert.deepEqual(links.map((e) => e.inner.trim()), ['Skip to controls', 'Skip map markers']);
});

test('a chokepoint marker keeps its name and is described by what its hover card says', () => {
  const t = src('map/modules/chokepoints.ts');
  assert.match(t, /el\.setAttribute\('role', 'button'\);/);
  assert.match(t, /el\.setAttribute\('aria-label', c\.name\);/);
  assert.match(t, /el\.setAttribute\('aria-describedby', `cp-desc-\$\{c\.id\}`\);/);
  assert.match(t, /<span class="sr-only" id="cp-desc-\$\{esc\(c\.id\)\}"><\/span>/);
  // the description is made again: on every run of the effect that makes the markers (before the `continue` of a marker that
  // exists), when a selection changes what a lane may use, and when the marker takes the focus
  const effect1 = t.slice(t.indexOf('/** (Re)create markers'), t.indexOf('// which chokepoints are crossed'));
  assert.ok(effect1.indexOf('describeMarker(known)') > 0 && effect1.indexOf('describeMarker(known)') < effect1.indexOf('continue;'));
  assert.match(effect1, /el\.addEventListener\('focus', \(\) => describeMarker\(entry\)\)/);
  const apply = t.slice(t.indexOf('const apply = '), t.indexOf('syncTap();', t.indexOf('const apply = ')));
  assert.match(apply, /describeMarker\(entry\)/);
  // the pieces are the card's own, and the raw id of a source is never written
  const fn = t.slice(t.indexOf('function describeMarker('), t.indexOf('registerLayerModule('));
  assert.match(fn, /chokepointDescription\(\{/);
  for (const piece of ['mayCross.has(c.id)', 'c.portwatchLabel', 'fmt(t.v)', '`${t.u} ${SEEN_ON_AIS}`', 'c.ais?.text', 'String(t.y)', 'sources.peek()[t.s]?.name']) assert.ok(fn.includes(piece), piece);
  assert.match(fn, /t\.s === 'atlas' \? sourceLabel\(t\.s\) : sources\.peek\(\)\[t\.s\]\?\.name/);
  // the hover card still prints the same note: the description holds the same words
  const note = src('lib/announce.ts').match(/export const MAY_USE_NOTE = '([^']+)'/)[1];
  assert.ok(t.includes(`<div class="muted">${note}</div>`));
  // the registry is not read as a tracked value by the description (the selection effect would depend on it)
  assert.doesNotMatch(fn, /sources\.value/);
});

test('the About window states the limit of the canvas in the list of known limits, as a fact', () => {
  const about = src('components/AboutDialog.tsx').replace(/\s+/g, ' ');
  const at = about.indexOf('<h3>Known limits</h3>');
  assert.ok(at > 0);
  const list = about.slice(at, about.indexOf('</ul>', at));
  const items = [...list.matchAll(/<li>(.*?)<\/li>/g)].map((m) => m[1].trim());
  const sentence =
    'The lanes, routes, assets and country fills are drawn on a canvas and cannot be reached one by one with a keyboard or a screen reader. The same lanes, routes, assets, passages and countries are listed on their own pages.';
  assert.equal(items.filter((i) => i === sentence).length, 1);
  // it follows the infrastructure item
  const infra = items.findIndex((i) => i.startsWith('Infrastructure is a selection'));
  assert.equal(items[infra + 1], sentence);
  // no item of the list begins with an imperative, and the sentence points at no action
  const IMPERATIVE_FIRST = /^(use|press|click|tap|choose|pick|drag|open|see|try|select|switch|turn|zoom|pan|hover|scroll|go|visit|read|search|find|toggle|check|move)\b/i;
  for (const i of items) assert.ok(!IMPERATIVE_FIRST.test(i.replace(/<[^>]+>/g, '')), `an item of Known limits begins with an imperative: ${i.slice(0, 40)}`);
  assert.doesNotMatch(sentence, /\b(press|click|use|search|try)\b/i);
});

test('the files that describe the map store nothing and read no address', () => {
  for (const f of ['components/MapView.tsx', 'map/modules/chokepoints.ts', 'lib/announce.ts', 'components/Status.tsx']) {
    for (const word of ['localStorage', 'sessionStorage', 'indexedDB', 'location.', '.hash']) assert.ok(!src(f).includes(word), `${f} holds ${word}`);
  }
  // nothing visible is added to the map: the new words are in .sr-only elements only
  const view = src('components/MapView.tsx');
  assert.equal([...view.matchAll(/<MapSummary/g)].length, 1);
});

test('the description of the map reads the counts of the status line by the same rule: a count only with the stamp of the view as it is now', () => {
  const status = src('components/Status.tsx');
  const at = status.indexOf('export function MapSummary(');
  assert.ok(at > 0);
  const body = status.slice(at);
  assert.match(body, /usable\(counts\.lanes, stamps\.lanes \?\? 0\)/);
  assert.match(body, /usable\(counts\.routes, stamps\.routes \?\? 0\)/);
  assert.match(body, /lineStamp\.value/);
  // the entry is never read for its number without the stamp, and the facts are those of the status line
  assert.doesNotMatch(body, /\.n\b/);
  assert.match(body, /viewFacts\(\)/);
  assert.match(body, /describe\(b, /);
  // the overland and pipeline flows by the same rule, and no other set
  assert.match(body, /usable\(counts\.land, stamps\.land \?\? 0\)/);
  assert.equal(body.match(/usable\(counts\./g)?.length, 3, 'the three sets the status line counts');
});

test('the table behind an annual chart is a plain table in a clipped wrapper: no control, no download, nothing stored', () => {
  const t = src('components/charts/ChartTable.tsx');
  for (const word of ['<table', '<caption', 'scope="col"', 'scope="row"', '<thead', '<tbody']) assert.ok(t.includes(word), `ChartTable.tsx: no ${word}`);
  // the wrapper clips: a bare .sr-only table could still widen the page
  const wrapper = elements(t, 'div');
  assert.equal(wrapper.length, 1);
  assert.match(wrapper[0].tag, /class="sr-only"/);
  assert.ok(wrapper[0].inner.includes('<table'), 'the table is not inside the wrapper');
  assert.doesNotMatch(t, /<button|<input|<select|<textarea|<a[\s>]|<script|tabIndex|tabindex|onClick|onKeyDown/);
  assert.doesNotMatch(t, /download|csv|clipboard|copy/i);
  for (const word of ['localStorage', 'sessionStorage', 'indexedDB', 'location.', '.hash']) assert.ok(!t.includes(word), `ChartTable.tsx holds ${word}`);
  // the first column of a row is its header; the cells carry no class: .num would load the mono face before the chart draws its axis labels
  assert.match(t, /<th scope="row"/);
  assert.match(t, /<td key=\{k\}>\{c\}<\/td>/);
  // the branch itself: the first cell of a row (k === 0) is the th scope="row", every other cell is a td
  const branch = elements(t, 'tbody')[0]?.inner.replace(/\s+/g, ' ');
  assert.ok(branch, 'the body of the table is there');
  assert.ok(branch.includes('{r.map((c, k) => k === 0 ? ( <th scope="row" key={k}> {c} </th> ) : ( <td key={k}>{c}</td> ), )}'), 'the first cell of a row is its header, the others are data cells');
  assert.equal(t.match(/scope="row"/g)?.length, 1, 'one row header');
  assert.doesNotMatch(t, /class="num"|class=\{/);
});

test('only the annual history, the two monthly charts and the inspections chart ask for a table: HistoryChart passes it with its notes, the monthly charts and the inspections chart with theirs, no other chart does', () => {
  let seen = 0;
  let asking = [];
  for (const [file, text] of ALL) {
    for (const e of elements(text, 'TimeChart')) {
      seen++;
      if (/\stable(?=[\s=/>])/.test(e.tag)) asking.push(file.replaceAll(path.sep, '/'));
    }
  }
  assert.ok(seen >= 4, 'the callers of the chart were not found');
  // the monthly blocks ask for the table of their points too: one chart of one reporter, one of two
  assert.deepEqual(asking, ['components/MonthlyTrade.tsx', 'components/MonthlyTrade.tsx', 'components/PaceBlock.tsx', 'components/views/shared.tsx']);
  // the inspections chart writes its week number in the Note column of every point, because the earlier years are drawn under this year's dates
  const pace = elements(src('components/PaceBlock.tsx'), 'TimeChart');
  assert.equal(pace.length, 1);
  assert.match(pace[0].tag, /\stable\s+notes=\{notes\}/);
  const shared = src('components/views/shared.tsx');
  const at = shared.indexOf('export function HistoryChart(');
  assert.ok(at > 0);
  const chart = elements(shared.slice(at), 'TimeChart');
  assert.equal(chart.length, 1);
  assert.match(chart[0].tag, /\stable\s+notes=\{notes\}/);
  assert.match(chart[0].tag, /xFormat="year"/);
  // the note of a year is the hover list's own string, from one function, and "Atlas estimate" for the other estimated years
  assert.equal([...shared.matchAll(/Atlas estimate \(tonnage from a volume/g)].length, 1);
  assert.match(shared, /const title = flagTitle\(f, y, props\.volumeYears\);/);
  assert.match(shared, /\?\? \(estimated\[i\] && props\.values\[i\] != null \? 'Atlas estimate' : undefined\)/);
  // the pages that hold the chart are not touched: the props go through HistoryChart
  for (const f of ['components/views/LaneView.tsx', 'components/views/RouteView.tsx']) assert.doesNotMatch(src(f), /<TimeChart|ChartTable/, f);
});

test('the table follows the summary of the chart, before the footer line, and uses the readout\'s own formats', () => {
  const t = src('components/charts/TimeChart.tsx');
  assert.match(t, /\{text && <p class="sr-only">\{text\}<\/p>\}\n\s*\{tab && <ChartTable caption=\{name\} table=\{tab\} \/>\}\n/);
  assert.ok(t.indexOf('<ChartTable') < t.indexOf('class="tc-foot"'));
  assert.equal([...t.matchAll(/<ChartTable/g)].length, 1);
  // the table is asked for, never on: the weekly and the price charts have none
  assert.match(t, /props\.table\s*\? tableOf\(/);
  assert.match(t, /head: xf === 'year' \? 'Year' : 'Date'/);
  assert.match(t, /label: props\.unit \? `\$\{s\.label\}, \$\{props\.unit\}` : s\.label/);
  // the same number and date expressions as the readout and the summary
  const { tab } = wordBlocks();
  assert.ok(tab.length > 100);
  assert.ok(tab.includes("num: (v, i) => (props.readoutFormat ? props.readoutFormat(v) : fmtEst(v, !!props.estimated?.[i])),"), 'the table writes a value as the readout does');
  assert.ok(tab.includes('numTotal: (v) => (props.readoutFormat ? props.readoutFormat(v) : fmt(v)),'), 'the table writes a total as the readout does');
  assert.ok(tab.includes('date: (t) => fmtTime(t, xf),'), 'the table writes a date as the readout does');
  assert.ok(tab.includes('total: !!stacked && props.showTotal !== false,'), 'the table has a total when the stack does');
  assert.ok(tab.includes('notes: props.notes,'), 'the table carries the caller\'s notes in its Note column');
  // the table lists every point: it takes no window
  assert.doesNotMatch(tab, /\bfrom:|\bto:|\bwin\b/);
  // still one image, one paragraph, no second scrolling region and no colour of its own
  assert.equal(t.match(/role="img"/g)?.length, 1);
  assert.equal([...t.matchAll(/<p class="sr-only">/g)].length, 1);
});

// ---------------------------------------------------------------- the text: METHODOLOGY section 17 says what the code does

test('METHODOLOGY holds a section on what assistive technology gets, and it says what the code does and does not claim', () => {
  // found by its title, never by its number (another section may take the number before it)
  const md = readRoot('METHODOLOGY.md');
  const heading = md.match(/^## \d+\. What assistive technology gets$/m);
  assert.ok(heading, 'METHODOLOGY.md has a section titled "What assistive technology gets"');
  const raw = md.slice(heading.index + heading[0].length).split(/^## /m)[0];
  const section = raw.replace(/\s+/g, ' ').trim();
  const has = (text, what) => assert.ok(section.includes(text), `the section says ${what}: ${text}`);

  // every title of a paragraph, the table's and the status line's among them
  const hasTable = fs.existsSync(path.join(SRC, 'components/charts/ChartTable.tsx'));
  const titles = ['What is described.', 'The paragraph is exposed, the description of the map is hidden, and why.', 'The map.', 'What is announced.', 'Focus.', 'Hidden text.', 'What is not claimed.', 'What is left on purpose.'];
  if (hasTable) titles.push('The table.');
  for (const t of titles) has(`- **${t}**`, 'a paragraph with this title');

  // the figures are the ones the code holds
  const read = (re, what) => {
    const m = section.match(re);
    assert.ok(m, `the section states ${what}`);
    return Number(m[1]);
  };
  assert.equal(read(/`SETTLE_CAP_MS`, (\d+(?:\.\d+)?) seconds/, 'the wait of the status line, in seconds'), SETTLE_CAP_MS / 1000, 'SETTLE_CAP_MS');
  assert.equal(read(/`OPENED_AFTER_MS`, (\d+) milliseconds/, 'the wait of "Opened", in milliseconds'), OPENED_AFTER_MS, 'OPENED_AFTER_MS');
  assert.equal(read(/`ACT_WINDOW_MS`, (\d+(?:\.\d+)?) seconds/, 'the window of an act, in seconds'), ACT_WINDOW_MS / 1000, 'ACT_WINDOW_MS');
  const clock = Number(src('lib/pageFocus.ts').match(/const WISH_MS = (\d+);/)?.[1]);
  assert.ok(clock > 0, 'the keyboard clock has a window');
  assert.equal(read(/within the last (\d+(?:\.\d+)?) seconds/, 'the window of the keyboard clock, in seconds'), clock / 1000, 'keyboardActivated');
  if (hasTable) assert.equal(read(/`MAX_TABLE_ROWS` rows, (\d+),/, 'the guard of the table'), MAX_TABLE_ROWS, 'MAX_TABLE_ROWS');
  else assert.ok(!section.includes('MAX_TABLE_ROWS'), 'no table is built: the section does not describe one');

  // the status line: its sentences are the ones announce.ts writes, and the list of kinds is the one the section knows
  const announce = src('lib/announce.ts');
  const kinds = announce.match(/export type Kind = ([^;]+);/)?.[1].match(/'[a-z-]+'/g)?.map((k) => k.slice(1, -1));
  assert.deepEqual(kinds, ['vessels', 'freight', 'isolated', 'released', 'colour', 'colour-off', 'commodity', 'family', 'opened'], 'a new kind of sentence needs a line in section 17, then this list');
  const sentences = [
    ['Routes by vessel class:', 'Routes by vessel class:'],
    ['Freight view:', 'Freight view:'],
    [' isolated: ', ' isolated: '],
    ['the largest lanes of each commodity group', 'the largest lanes of each commodity group'],
    ['All countries shown.', 'All countries shown.'],
    [': countries coloured by ', ': countries coloured by '],
    ['Country colours off.', 'Country colours off.'],
    ['seaborne lanes shown', "const LANE_WORD = 'seaborne lane';"],
    ['overland or pipeline flows', "const LAND_WORD = 'overland or pipeline flow';"],
    ['no seaborne lanes and no overland or pipeline flows', 'no ${LANE_WORD}s and no ${LAND_WORD}s shown'],
    ['commodities.', "n(b.familyCount, 'commodity', 'commodities')"],
    ['Opened:', 'Opened: '],
  ];
  for (const [said, written] of sentences) {
    has(said, 'a sentence of the status line');
    assert.ok(announce.includes(written), `announce.ts writes ${written}`);
  }
  has('`role="status"`, `aria-live="polite"`, `aria-atomic="true"`', 'the attributes of the status line');
  assert.match(src('components/Status.tsx'), /role="status" aria-live="polite" aria-atomic="true"/);

  // the roles it names are the ones the source uses, and the names of the map and of the skip links are the ones the page prints
  const roles = [
    ['`role="img"`', 'components/charts/TimeChart.tsx', 'role="img"'],
    ['`role="status"`', 'components/Status.tsx', 'role="status"'],
    ['`role="group"`', 'components/SidePanel.tsx', 'role="group"'],
    ['`role="application"`', 'components/MapView.tsx', 'role="application"'],
    ['`role="button"`', 'map/modules/chokepoints.ts', "'role', 'button'"],
  ];
  for (const [named, file, used] of roles) {
    has(named, 'a role');
    assert.ok(src(file).includes(used), `${file} uses ${used}`);
  }
  if (hasTable) {
    has('visually hidden `table`', 'the table');
    assert.match(src('components/charts/ChartTable.tsx'), /<table>/);
  }
  has('named "Map view"', 'the name of the canvas');
  assert.match(src('map/controller.ts'), /'Map\.Title': 'Map view'/);
  has('"World map of commodity flows"', 'the name of the application region');
  assert.match(src('components/MapView.tsx'), /aria-label="World map of commodity flows"/);
  for (const link of ['Skip to controls', 'Skip map markers']) {
    has(`"${link}"`, 'a skip link');
    assert.ok(src('App.tsx').includes(link), `App.tsx prints ${link}`);
  }
  has('"against the <year> average"', 'the hidden words of the monthly tables');
  assert.match(src('components/EnergyMonthly.tsx'), /against the \{base\} average: /);
  assert.match(src('components/EnergyMonthly.tsx'), /against the \{props\.baseYear\} average: /);
  has('"against <year> as declared"', 'the hidden words of the table of the commodity block');
  has('"against <year>, same source"', 'the hidden words of the table of estimates');
  assert.match(src('components/MonthlyTrade.tsx'), /against \{baseHead\(m\.base, est\)\}: /);
  // the two monthly blocks and the exception of the rule of the summary
  has('- **The "Latest months" block of a lane page.**', 'the block of a lane page');
  has('- **The folded table "Latest months, as declared" of a commodity page.**', 'the folded table');
  has('`summaryEach` of `web/src/lib/chartText.ts`', 'the function that writes the words of each declaration');
  assert.match(src('lib/chartText.ts'), /export function summaryEach\(/);
  assert.doesNotMatch(section, /There is none for a chart with several series that are not stacked\./, 'the exception of the two declarations is written where the rule is');
  has('"against <month year>"', 'the hidden words of the stocks table');
  assert.match(src('components/EnergyMonthly.tsx'), /against \{monthName\(r\.end\.m\)\}: /);
  // the words of the lines are the Legend's
  // (they live in lib/legendText.ts: the legend prints them by key, and the status line's words are those words in lower case and in the singular)
  has(`"${LEGEND.lanes}" and "${LEGEND.overland}"`, 'the words of the Legend');
  assert.ok(src('components/Legend.tsx').includes(`<span class="legend-label">{LEGEND.lanes}</span>`), 'the legend prints the lanes by their key');
  assert.match(src('components/Legend.tsx'), /\{LEGEND\.overland\}/, 'the legend prints the overland entry by its key');
  assert.equal(announce.match(/const LANE_WORD = '([^']+)';/)?.[1], LEGEND.lanes.toLowerCase().replace(/s$/, ''), 'the status line says the legend\'s word, in lower case and in the singular');
  assert.equal(announce.match(/const LAND_WORD = '([^']+)';/)?.[1], `${LEGEND.overland.toLowerCase().replace(' / ', ' or ')} flow`, 'and the legend\'s other word, as a count of flows');
  assert.ok(isActKey('Enter') && isActKey(' ') && isActKey('Escape') && !isActKey('Tab'), 'the keys the section names');
  for (const key of ['Enter', 'Space', 'the four arrows', 'Escape']) has(key, 'a key that makes a choice');
  has('"week of <date>"', 'the date of a weekly chart');
  // the small line charts of the rows are decoration, whatever their number (a count that a weekly job changes is not written)
  has('The small line charts that sit in a row', 'the small line charts of the rows');
  const trend = src('components/ui.tsx');
  assert.match(trend.slice(trend.indexOf('export function TrendLine(')), /<svg width=\{w\} height=\{h\} viewBox=\{`0 0 \$\{w\} \$\{h\}`\} aria-hidden="true">/);
  assert.doesNotMatch(section, /\b\d+ (small )?(line charts|sparklines|trend lines)\b/i, 'no count of them is written');

  // the rules of the paragraph that the section states, each tied to the code that makes it true
  // (1) of equal values the earliest is named: the lowest and the highest of 2, 1, 3, 1, 3 are the first 1 and the first 3
  has('of equal values the earliest is named', 'the rule of a tie');
  const tie = facts([2, 1, 3, 1, 3]);
  assert.deepEqual([tie.low?.i, tie.high?.i], [1, 2], 'the earliest of equal values is the one named');
  // (2) "Latest" is the last point with a value, not the last point
  has('"Latest" is the last point with a value, not the last point', 'the rule of the latest value');
  const words = summary({ x: [0, 86400, 2 * 86400], series: [{ label: 'v', values: [1, 2, null] }], num: (v) => `<${v}>`, numTotal: String, date: (t) => `d${t / 86400}` });
  assert.match(words, /Latest <2> \(d1\)\./, 'the latest value is the last one that is there');
  assert.doesNotMatch(words, /d2/, 'the point with no value is not named');
  // (3) no summary for the price chart: the chart is asked for none, and the chart honours the request
  has('There is no summary for the price chart', 'the price chart has no summary');
  assert.match(src('components/PriceDrawer.tsx'), /summary=\{false\}/);
  assert.match(src('components/charts/TimeChart.tsx'), /const wantText = props\.summary !== false && /);

  // what is said not to be claimed, in words that do not claim it
  assert.match(section, /No conformance to WCAG or to any other standard is claimed/);
  assert.match(section, /No screen reader was used, and Firefox and Safari were not run/);
  assert.match(section, /`display: contents`/);
  assert.match(section, /https:\/\/www\.w3\.org\/TR\/wai-aria-1\.2\/, read on 1 December 2026/);
  assert.match(section, /The hover cards are for the pointer and announce nothing, by design/);
  assert.ok(section.endsWith('These are choices made without the owner, listed in PROGRESS.md.'), 'the section ends with the sentence the other sections end with');
  for (const word of [/accessible/i, /compliant/i, /conformant/i, /tested with a screen reader/i, /\bcertified\b/i, /\bowner (decided|accepted|chose|approved|agreed)\b/i]) {
    assert.doesNotMatch(section, word, `the section does not claim: ${word}`);
  }
  assert.doesNotMatch(section, /localStorage|sessionStorage|indexedDB/, 'the section stores nothing');
  assert.doesNotMatch(section, /\b(AC\d|PTOOL|LOAD|FIRST|PRICES)\b/, 'the section names no package');
  assert.doesNotMatch(section, /\b(package|review|reviewer|agent)\b/i, 'the section names no review and no agent');

  // the hand run exists, is not a test (npm test does not run it), needs no dependency of the repository, and says so; UPDATING names it
  const run = readRoot('web/scripts/a11y-run.cjs');
  assert.ok(!fs.readdirSync(path.join(ROOT, 'web/scripts')).some((f) => f === 'a11y-run.test.mjs'), 'the hand run is not a .test.mjs');
  assert.match(run, /require\('playwright'\)/);
  assert.match(run, /It asserts nothing/);
  has('`web/scripts/a11y-run.cjs`', 'the hand run');
  const updating = readRoot('docs/UPDATING.md').replace(/\s+/g, ' ');
  assert.match(updating, /web\/scripts\/a11y-run\.cjs` is the run of a release \(it is not a job, and it asserts nothing\)/);
  assert.match(updating, /Chromium only/);
});
