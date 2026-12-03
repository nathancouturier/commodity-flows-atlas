/**
 * The rules the atlas's own interface sentences follow, as code: no sentence tells the visitor what to do (indicative mood only), no second
 * person, and none of the phrases a source's terms are never summed up with. A helper for the tests of the About tab and of every text that
 * describes the interface; it is not a test file, so `npm test` does not run it.
 *
 *   breaks(text, { digits })  the list of violations in a text, one string each; an empty list means the text follows the rules
 *   sentencesOf(text)         the sentences the rules are applied to
 *   IMPERATIVE_STARTS         the verbs a sentence may not start with
 *   FORBIDDEN                 the words and phrases that may appear nowhere
 */

export const IMPERATIVE_STARTS = [
  'Click', 'Choose', 'Select', 'Pick', 'Use', 'Press', 'Tap', 'Drag', 'Hover', 'Open', 'Try', 'See', 'Type', 'Touch', 'Scroll', 'Zoom', 'Show',
  'Hide', 'Turn', 'Go', 'Note', 'Check', 'Find', 'Read', 'Start', 'Enter', 'Switch', 'Toggle', 'Filter', 'Look', 'Visit', 'Download', 'Copy',
];

export const FORBIDDEN = [
  /\byou\b/i,
  /\byour(s|self|selves)?\b/i,
  /\bplease/i,
  /\bshould/i,
  /\btry\b/i,
  /note that/i,
  /let's/i,
  /public domain/i,
  /open licence/i,
  /free to reuse/i,
];

/** A number standing alone: not the digit inside a unit symbol or a formula ("K2O", "Cr2O3") or a name ("H2"). */
const STANDALONE_DIGIT = /\b\d[\d,.]*\b/;

/**
 * The sentences of a text: it is cut after a full stop, a question mark or a colon that is followed by a capital letter, and each piece
 * starts a sentence (so does the text itself).
 */
export function sentencesOf(text) {
  return String(text)
    .split(/(?<=[.?:])\s+(?=[A-Z])/)
    .map((s) => s.trim())
    .filter(Boolean);
}

/** The violations of a text: a sentence starting with one of IMPERATIVE_STARTS, a FORBIDDEN word, a standalone digit unless `digits` is true. */
export function breaks(text, { digits = false } = {}) {
  const out = [];
  for (const s of sentencesOf(text)) {
    const first = /^[A-Za-z]+/.exec(s)?.[0];
    if (first && IMPERATIVE_STARTS.includes(first)) out.push(`starts with the verb "${first}": ${s}`);
  }
  for (const re of FORBIDDEN) {
    const m = re.exec(text);
    if (m) out.push(`holds "${m[0]}"`);
  }
  if (!digits) {
    const m = STANDALONE_DIGIT.exec(text);
    if (m) out.push(`holds the number "${m[0]}"`);
  }
  return out;
}
