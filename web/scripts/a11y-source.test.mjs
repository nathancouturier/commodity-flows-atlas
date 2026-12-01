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

const here = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.resolve(here, '../src');
const src = (rel) => fs.readFileSync(path.join(SRC, rel), 'utf8');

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
  assert.ok(imgs.length >= 4, 'the images of the pages were not found');
  for (const i of imgs) assert.doesNotMatch(i.inner, /<button|<input|<select|<textarea|<a[\s>]|role="group"|tabIndex|tabindex/, `${i.file}: <${i.name}> holds a control`);
  // the range buttons, the "Go to" field and the readout of a chart follow the image, not the other way round
  const t = src('components/charts/TimeChart.tsx');
  assert.ok(t.indexOf('role="group" aria-label="Time range"') < t.indexOf('role="img"'));
  // the small images are leaves: the sparkline of a board row, the bar of a price board, the marks of the coverage matrix
  for (const [file, name] of [['components/views/BoardView.tsx', 'svg'], ['components/PriceBoard.tsx', 'span'], ['components/Coverage.tsx', 'span']]) {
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

test('the words of the summary are the readout\'s own: the same number and date formats', () => {
  const t = src('components/charts/TimeChart.tsx');
  assert.match(t, /num: \(v, i\) => \(props\.readoutFormat \? props\.readoutFormat\(v\) : fmtEst\(v, !!props\.estimated\?\.\[i\]\)\)/);
  assert.match(t, /numTotal: \(v\) => \(props\.readoutFormat \? props\.readoutFormat\(v\) : fmt\(v\)\)/);
  assert.match(t, /date: \(t\) => fmtTime\(t, xf\)/);
  // the readout writes a value and a total with the same expressions
  assert.match(t, /props\.readoutFormat \? props\.readoutFormat\(s\.values\[i\]\) : fmtEst\(s\.values\[i\], !!props\.estimated\?\.\[i\]\)/);
  assert.match(t, /props\.readoutFormat \? \(series\.some\(\(s\) => s\.values\[i\] != null\) \? props\.readoutFormat\(total\) : '—'\) : fmt\(total\)/);
  // a stack has a total in the words exactly when it has one in the readout
  assert.match(t, /total: !!stacked && props\.showTotal !== false/);
});

test('the weekly charts say "week of" before every date; no other chart does', () => {
  for (const f of ['components/views/ChokepointView.tsx', 'components/views/PortTrafficSection.tsx']) assert.match(src(f), /height=\{190\}\n\s*datePrefix="week of "\n/, f);
  for (const [file, text] of ALL) if (!/ChokepointView|PortTrafficSection/.test(file)) assert.doesNotMatch(text, /datePrefix=/, file);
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
    if (!(f.startsWith('components/views/') || f === 'components/ui.tsx')) continue;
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
});
