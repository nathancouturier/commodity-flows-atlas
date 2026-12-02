/**
 * A scan of the source text of the views for the defects that print a figure with no source or no year (the checks are in
 * source-lines.test.mjs, which names the files and the allow list). It reads the text with the TypeScript parser that the project
 * already uses to type check, so that a comment, a quotation mark inside a sentence and a `>` inside an expression are not
 * mistaken for code. Nothing here runs the site: a source line whose year is computed and comes out undefined at run time
 * passes this scan, and the data tests (provenance.test.mjs, validate-data.mjs) are what stop that.
 */
import ts from 'typescript';

const squash = (s) => s.replace(/\s+/g, ' ').trim();

/** Parsed file: the tree and a way to read the line of a node. */
function parse(text, file = 'view.tsx') {
  const kind = file.endsWith('.tsx') ? ts.ScriptKind.TSX : ts.ScriptKind.TS;
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, kind);
  return { sf, line: (n) => sf.getLineAndCharacterOfPosition(n.getStart(sf)).line + 1 };
}

/** Every node of the tree, in order. */
function* nodes(n) {
  yield n;
  const kids = [];
  // forEachChild stops at the first callback that returns something: the callback returns nothing
  ts.forEachChild(n, (c) => {
    kids.push(c);
  });
  for (const c of kids) yield* nodes(c);
}

/** The expression without the parentheses, `as` casts and `!` around it. */
function unwrap(e) {
  while (e && (ts.isParenthesizedExpression(e) || ts.isAsExpression(e) || ts.isNonNullExpression(e) || ts.isSatisfiesExpression(e))) e = e.expression;
  return e;
}

/**
 * Is this expression written as nothing: `undefined`, `null`, `void 0`, `false`, an empty or blank string, an empty template? The text
 * of the code says so, whatever the page does at run time: `y={undefined}` is a year that is missing, not a year.
 */
function isEmptyExpr(e) {
  e = unwrap(e);
  if (!e) return true;
  if (ts.isIdentifier(e)) return e.text === 'undefined';
  if (ts.isVoidExpression(e)) return true;
  if (e.kind === ts.SyntaxKind.NullKeyword || e.kind === ts.SyntaxKind.FalseKeyword) return true;
  if (ts.isStringLiteral(e) || ts.isNoSubstitutionTemplateLiteral(e)) return e.text.trim() === '';
  return false;
}

/** The text of an attribute's value as written: a string is its content, an expression its source, no value is `true`. `missing`: the value is written as nothing. */
function attrValue(a, sf) {
  const i = a.initializer;
  if (!i) return { literal: true, text: 'true', missing: false };
  if (ts.isStringLiteral(i)) return { literal: true, text: i.text, missing: i.text.trim() === '' };
  if (ts.isJsxExpression(i) && i.expression) {
    const e = i.expression;
    if (ts.isStringLiteral(e) || ts.isNoSubstitutionTemplateLiteral(e)) return { literal: true, text: e.text, missing: e.text.trim() === '' };
    return { literal: false, text: squash(e.getText(sf)), missing: isEmptyExpr(e) };
  }
  // an empty expression container (`y={}`) holds nothing
  if (ts.isJsxExpression(i)) return { literal: false, text: '', missing: true };
  return { literal: false, text: squash(i.getText(sf)), missing: false };
}

/** The properties of an object literal written as attributes (`{...{ s: 'baci', y: 2024 }}` is `s="baci" y={2024}`); false when a property is not readable (a spread inside it). */
function literalProps(obj, sf, attrs) {
  let opaque = false;
  for (const p of obj.properties) {
    if (ts.isPropertyAssignment(p) && (ts.isIdentifier(p.name) || ts.isStringLiteral(p.name))) {
      const e = unwrap(p.initializer);
      attrs[p.name.text] = { literal: ts.isStringLiteral(e), text: ts.isStringLiteral(e) ? e.text : squash(e.getText(sf)), missing: isEmptyExpr(e) };
    } else if (ts.isShorthandPropertyAssignment(p)) attrs[p.name.text] = { literal: false, text: p.name.text, missing: p.name.text === 'undefined' };
    else opaque = true;
  }
  return !opaque;
}

/**
 * The attributes and the spreads of an opening tag. A spread of an object literal is read as the attributes it lists, and a spread of
 * nothing (`{...{}}`, `{...undefined}`) carries nothing; any other spread (`{...routeLineYear(r)}`) is opaque and is taken to carry them.
 */
function attributesOf(el, sf) {
  const attrs = {};
  const spreads = [];
  for (const p of el.attributes.properties) {
    if (ts.isJsxSpreadAttribute(p)) {
      const e = unwrap(p.expression);
      if (isEmptyExpr(e)) continue;
      if (ts.isObjectLiteralExpression(e) && literalProps(e, sf, attrs)) continue;
      spreads.push(squash(p.expression.getText(sf)));
    } else attrs[p.name.getText(sf)] = attrValue(p, sf);
  }
  return { attrs, spreads };
}

/** The elements called `names` (`<Kpi .../>`): their attributes by name, the spreads (`{...x}`) and the text of the element. */
export function elements(text, names, file) {
  const { sf, line } = parse(text, file);
  const out = [];
  for (const n of nodes(sf)) {
    const el = ts.isJsxSelfClosingElement(n) ? n : ts.isJsxOpeningElement(n) ? n : null;
    if (!el) continue;
    const name = el.tagName.getText(sf);
    if (!names.includes(name)) continue;
    const { attrs, spreads } = attributesOf(el, sf);
    out.push({ name, line: line(el), attrs, spreads, text: squash(el.getText(sf)) });
  }
  return out;
}

/**
 * The tiles and source lines that print a figure without saying where it comes from or what year it is. Each finding has the kind
 * of element, its line, the text that names it in the allow list (`label`: a Kpi's label, a source line's `s`) and what is missing.
 * An attribute counts only if it says something: `y={undefined}`, `y={null}`, `s=""` and `{...{}}` are the attribute missing.
 *  - a `<Kpi>` has `f=` (a figure with its own source and year), or both `s=` and `y=` (the source and the year of a tile given as
 *    text; they become `data-src` and `data-y`, which "Copy citation" reads);
 *  - a `<SourceLine>` has `y=`, a `<PageLine>` (the line of a figure's own page, local to the vessel-class view) has `y=` or `read=`
 *    (the month its page was read), and a `<PagesLine>` has `pages=` (each page carries its own date). A spread (`{...x}`) of
 *    anything but an object literal is taken to carry them: the spread of a helper that computes the year is tested with the data,
 *    not here;
 *  - a `<SourcesLine>` has `items=`, and each object literal written in it that names a source (`{ s: ... }`) names a year (`y:`) too.
 *    An `items` that is a variable or a list built elsewhere (`items={props.flows}`) is not readable here.
 */
export function tileFindings(text, file) {
  const out = [];
  for (const e of elements(text, ['Kpi', 'SourceLine', 'PageLine', 'PagesLine', 'SourcesLine'], file)) {
    const has = (k) => k in e.attrs && !e.attrs[k].missing;
    const spread = e.spreads.length > 0;
    if (e.name === 'Kpi') {
      if (has('f') || (has('s') && has('y')) || spread) continue;
      out.push({ kind: 'Kpi', line: e.line, label: e.attrs.label?.text ?? '', text: e.text, problem: has('s') ? 'has s= but no y=' : has('y') ? 'has y= but no s=' : 'has neither f= nor s= and y=' });
    } else if (e.name === 'SourceLine') {
      if (has('y') || spread) continue;
      out.push({ kind: 'SourceLine', line: e.line, label: e.attrs.s?.text ?? '', text: e.text, problem: 'has no y=' });
    } else if (e.name === 'PageLine') {
      if (has('y') || has('read') || spread) continue;
      out.push({ kind: 'PageLine', line: e.line, label: e.attrs.s?.text ?? '', text: e.text, problem: 'has neither y= nor read=' });
    } else if (e.name === 'SourcesLine') {
      if (has('items') || spread) continue;
      out.push({ kind: 'SourcesLine', line: e.line, label: 'items', text: e.text, problem: 'has no items=' });
    } else if (!has('pages') && !spread) {
      out.push({ kind: 'PagesLine', line: e.line, label: '', text: e.text, problem: 'has no pages=' });
    }
  }
  return out;
}

/**
 * The sources of a `<SourcesLine items=...>` written in the code: an object literal with `s:` and no `y:` (or `y: undefined`) prints a
 * source with no year. Only the literals of the attribute are read; a list built elsewhere and passed by name is not.
 */
export function itemFindings(text, file) {
  const out = [];
  const { sf, line } = parse(text, file);
  for (const n of nodes(sf)) {
    const el = ts.isJsxSelfClosingElement(n) ? n : ts.isJsxOpeningElement(n) ? n : null;
    if (!el || el.tagName.getText(sf) !== 'SourcesLine') continue;
    const items = el.attributes.properties.find((p) => ts.isJsxAttribute(p) && p.name.getText(sf) === 'items');
    if (!items?.initializer || !ts.isJsxExpression(items.initializer) || !items.initializer.expression) continue;
    for (const o of nodes(items.initializer.expression)) {
      if (!ts.isObjectLiteralExpression(o)) continue;
      const props = {};
      const opaque = !literalProps(o, sf, props) || o.properties.some((p) => ts.isSpreadAssignment(p));
      if (!('s' in props) || props.s.missing || opaque) continue;
      if ('y' in props && !props.y.missing) continue;
      out.push({ kind: 'SourcesLine', line: line(o), label: 'items', text: squash(o.getText(sf)).slice(0, 160), problem: 'names a source in items= with no y:' });
    }
  }
  return out;
}

/** The names that carry a year or a date in the code of a source line: `y`, `doc.y`, `d.read`, `monthYear(...)`, `when`. */
const YEAR_NAMES = /^(?:y|ys|year|years|read|date|dated|day|when|updated|published|released|edition|month|monthYear|dayText|pageDate|pageDateText|figureYear|yearText|stateDate)$/i;
/** A year written in the text of a line. */
const YEAR_DIGITS = /\b(?:1[89]|20)\d{2}\b/;

/**
 * The lines written inline with the class of a source line (`<div class="src-line">`, `<FoldNote class="src-line" .../>`): a line must
 * carry its year or date. It does if it has a `data-y` or a `data-srcs` (the attributes "Copy citation" reads), or if its code names a
 * year or a date (an identifier such as `doc.y` or `d.read`, or a year written in its text). A line with none is the credit of a
 * record with no year of its own, or a description printed in the class of a source line. This reads the names, not the values: an
 * expression that names `y` and comes out undefined at run time passes it.
 */
export function lineFindings(text, file) {
  const out = [];
  const { sf, line } = parse(text, file);
  for (const n of nodes(sf)) {
    const open = ts.isJsxElement(n) ? n.openingElement : ts.isJsxSelfClosingElement(n) ? n : null;
    if (!open) continue;
    const { attrs, spreads } = attributesOf(open, sf);
    const cls = attrs.class ?? attrs.className;
    if (!cls?.literal || !/(?:^|\s)src-line(?:\s|$)/.test(cls.text)) continue;
    const has = (k) => k in attrs && !attrs[k].missing;
    if (has('data-y') || has('data-srcs') || spreads.length) continue;
    let dated = false;
    for (const m of nodes(n)) {
      if (ts.isIdentifier(m) && YEAR_NAMES.test(m.text)) dated = true;
      else if ((ts.isStringLiteral(m) || ts.isNoSubstitutionTemplateLiteral(m) || ts.isTemplateHead(m) || ts.isTemplateMiddle(m) || ts.isTemplateTail(m) || ts.isJsxText(m)) && YEAR_DIGITS.test(m.text)) dated = true;
      if (dated) break;
    }
    if (dated) continue;
    out.push({ kind: 'src-line', line: line(open), label: '', text: squash(n.getText(sf)).slice(0, 400), problem: 'is printed with the class of a source line and names no year or date' });
  }
  return out;
}

/** The pieces of text a file prints or builds: string literals, the parts of a template literal and the text between tags. */
function* pieces(text, file) {
  const { sf, line } = parse(text, file);
  for (const n of nodes(sf)) {
    if (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) yield { kind: 'string', text: n.text, line: line(n), node: n };
    else if (ts.isTemplateHead(n) || ts.isTemplateMiddle(n) || ts.isTemplateTail(n)) yield { kind: 'template', text: n.text, line: line(n), node: n };
    else if (ts.isJsxText(n)) yield { kind: 'jsx', text: squash(n.text), line: line(n), node: n };
  }
}

/** Words that a source line or a note must not carry (each with the reason it is on the list). */
// the name of the news site is built here so that no file of the repository spells it (a test of the pipeline walks the repository for it)
const NEWS_SITE = ['Rig', 'zone'].join('');
const WORDS = [
  [/\bVarious\b/, 'a source that is not named'],
  [new RegExp(`\\bvia ${NEWS_SITE}\\b`, 'i'), 'a second-hand source where the publisher\'s own table exists'],
  [/\bCheck\b[^.]{0,80}\bfor current\b/, 'an instruction to the visitor, and a limit no page was read for'],
];

/**
 * The sentences that were found in the pages of the ninth release and must not come back: `Various`, `via <a news site>`, `Check ... for
 * current ...`, the whole text `Atlas routing` as the sub-line of a tile, and the bare words `Atlas estimate` as the closing line of
 * the alternative routing box (the function `AltOne`), which says nothing of the network or its year.
 */
export function literalFindings(text, file) {
  const out = [];
  const { sf } = parse(text, file);
  const altOne = [];
  for (const n of nodes(sf)) if (ts.isFunctionDeclaration(n) && n.name?.text === 'AltOne') altOne.push(n);
  const inAltOne = (node) => altOne.some((f) => node.getStart(sf) >= f.getStart(sf) && node.getEnd() <= f.getEnd());
  for (const p of pieces(text, file)) {
    for (const [re, why] of WORDS) if (re.test(p.text)) out.push({ kind: 'literal', line: p.line, text: p.text.slice(0, 120), problem: `contains ${re.source} (${why})` });
    if (p.kind !== 'template' && p.text.trim() === 'Atlas routing') out.push({ kind: 'literal', line: p.line, text: p.text, problem: 'is "Atlas routing" as a whole sub-line' });
    if (p.kind !== 'template' && p.text.trim() === 'Atlas estimate' && inAltOne(p.node)) out.push({ kind: 'literal', line: p.line, text: p.text, problem: 'closes the alternative routing box with the bare words "Atlas estimate", with no edition and no year' });
  }
  return out;
}

/** A year of the atlas's own reading, from 2025 on: typed in a string, a template or the text of a tag, it is a year typed in the code. */
const YEAR = /(?<![\w/.-])20(?:2[5-9]|[3-9]\d)(?![\w/-])/;

/**
 * A reading year typed in the code (`2026` in a template or a string, or between tags). A year a source states is data and is read
 * from the data; a year the atlas read a page in is written by the data too (`read: "2026-11"`, printed as `read November 2026`).
 */
export function yearLiteralFindings(text, file) {
  const out = [];
  for (const p of pieces(text, file)) {
    const m = p.text.match(YEAR);
    if (m) out.push({ kind: 'year-literal', line: p.line, text: p.text.slice(0, 160), problem: `types the year ${m[0]}` });
  }
  return out;
}

/** The unit that follows a figure: `nm` or `nautical miles`, at the start of a piece of text that follows an expression. */
const DISTANCE_UNIT = /^\s*(?:nm|nautical miles?)\b/i;
/** What names the routing network in a block: the edition phrase, the tile sub-line, the distances note, or a tile of the network (`s="eurostat-searoute"`). */
const NAMES_EDITION = /\beditionText\(|\broutingSub\(|\broutingTitle\(|\bdistancesNote\(|<DistancesNote\b|\bs="eurostat-searoute"/;

/** The block a printed distance belongs to: its section or tile, else the whole function (component or label builder) that prints it. */
function blockOf(n, sf) {
  let top = null;
  for (let a = n.parent; a; a = a.parent) {
    if ((ts.isJsxElement(a) || ts.isJsxSelfClosingElement(a)) && ['Section', 'Kpi'].includes((ts.isJsxElement(a) ? a.openingElement : a).tagName.getText(sf))) return a;
    if (a.parent && ts.isSourceFile(a.parent)) top = a;
  }
  return top ?? n;
}

/**
 * A distance printed in nautical miles (`{fmt(x.distanceNm)} nm`, `${n} nm`, `nautical miles` after an expression) in a block that
 * does not name the routing edition: a block is the `<Section>` or `<Kpi>` that holds it, or the function when it is in neither. A
 * block names it by calling `editionText`, `routingSub`, `routingTitle` or `distancesNote`, by holding a `<DistancesNote />`, or by a
 * tile with `s="eurostat-searoute"`. The text of a finding is the smallest element or template that holds the unit, so that an allow
 * entry can name it by a part of it.
 */
export function distanceFindings(text, file) {
  const out = [];
  const { sf, line } = parse(text, file);
  for (const p of pieces(text, file)) {
    // the unit follows an expression: the text between tags, or the middle or the tail of a template (a whole string such as 'nm' is a key)
    if (p.kind === 'string' || ts.isTemplateHead(p.node) || !DISTANCE_UNIT.test(p.text)) continue;
    const holder = (() => {
      for (let a = p.node.parent; a; a = a.parent) if (ts.isJsxElement(a) || ts.isTemplateExpression(a) || ts.isJsxSelfClosingElement(a)) return a;
      return p.node;
    })();
    const block = blockOf(p.node, sf);
    if (NAMES_EDITION.test(block.getText(sf))) continue;
    out.push({ kind: 'distance', line: line(p.node), text: squash(holder.getText(sf)).slice(0, 240), problem: 'prints a distance in a block that does not name the routing edition' });
  }
  return out;
}

/** Does an entry of the allow list name this finding? The file and the kind must agree, then the label (exactly) or the text (a part). */
export function allows(entry, file, f) {
  if (entry.file !== file || entry.kind !== f.kind) return false;
  if (entry.label != null) return entry.label === f.label;
  if (entry.text != null) return squash(f.text).includes(squash(entry.text));
  return false;
}

/**
 * Decide the findings against an allow list. Returns what is left (`unallowed`), the entries that match nothing (`stale`: the tile was
 * fixed or renamed, so the entry must go) and the entries with no reason or no way to match (`invalid`).
 */
export function applyAllow(findings, allow) {
  const used = new Set();
  const unallowed = [];
  for (const f of findings) {
    const hit = allow.findIndex((e) => allows(e, f.file, f));
    if (hit < 0) unallowed.push(f);
    else used.add(hit);
  }
  const stale = allow.filter((_, i) => !used.has(i));
  const invalid = allow.filter((e) => !e.file || !e.kind || (e.label == null && e.text == null) || typeof e.reason !== 'string' || e.reason.trim().length < 20);
  return { unallowed, stale, invalid };
}
