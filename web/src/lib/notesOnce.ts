/**
 * One rule for the pages: a method note is printed once. The files give each figure its own complete note, so a sentence that holds for
 * several figures ("world = sum of all reported flows in the Atlas BACI extract") stands in several of them. These functions cut the notes in
 * sentences, take out of each what another place of the page prints, and return what is shared with the places it belongs to, so that the page
 * says it once, in one place, and each figure keeps its source line.
 * No import: scripts/notes-once.test.mjs runs this file as it is.
 */

/** A piece of a note, with the separator that stands before it in the note ('' for the first). */
export interface Piece {
  text: string;
  sep: string;
}

/** A shorter piece ("it is not established here") may be said again: it is not a note. */
const SIX_WORDS = /^\s*(?:\S+\s+){5}\S/;
export const isSentence = (text: string): boolean => SIX_WORDS.test(text);
/** A sentence that says something on its own: "it is not established here, and the atlas has no free source to measure it" speaks of what stands before it. */
const standsAlone = (text: string): boolean => isSentence(text) && !/^\s*it is /i.test(text);

/** A word before a full stop that does not end a sentence: "i.e.", "e.g.", "incl.", "No. 2", "Dem. Rep. of the Congo", an initial. */
const ABBREVIATION = /(?:^|[\s(])(?:(?:[A-Za-z]\.)*[A-Za-z]|incl|excl|approx|vs|cat|no|No|Nos|Rep|Dem|Barb|St|Inc|Ltd|Co|Corp)$/;

/** Where a note can be cut, and the brackets that keep a piece whole. One search for all: a page cuts hundreds of notes before it draws its first figure. */
const CUTS = /[()[\]]|; | · |: |\. (?=[A-Z0-9("\u201c])/g;

/** A note in its pieces: cut at "; ", at " · " and after a full stop that ends a sentence, outside brackets. With `colon`, also at ": " (a figure, then its rule). */
export function pieces(text: string, opts: { colon?: boolean } = {}): Piece[] {
  const out: Piece[] = [];
  let depth = 0;
  let from = 0;
  let sep = '';
  const push = (to: number, next: string, step: number) => {
    const t = text.slice(from, to);
    if (t.trim()) out.push({ text: t, sep });
    else next = sep || next;
    sep = next;
    from = to + step;
  };
  for (const { 0: c, index: i } of text.matchAll(CUTS)) {
    if (c === '(' || c === '[') depth++;
    else if (c === ')' || c === ']') depth = Math.max(0, depth - 1);
    else if (depth > 0 || (c === ': ' && !opts.colon) || (c === '. ' && ABBREVIATION.test(text.slice(from, i)))) continue;
    else push(i, c, c.length);
  }
  push(text.length, '', 0);
  return out;
}

/** Two pieces say the same when they differ only by a capital or a small first letter, or by the full stop at the end. */
export const pieceKey = (text: string): string => text.trim().replace(/[.;]$/, '').replace(/^[A-Z](?=[a-z ])/, (c) => c.toLowerCase());

/** The pieces written as one text again, each after its own separator. */
export function joined(ps: Piece[]): string {
  let out = '';
  for (const p of ps) {
    const t = p.text.trim();
    if (!t) continue;
    out = out ? `${out.replace(/[.;]$/, '')}${p.sep === '; ' || p.sep === ': ' || p.sep === ' · ' ? p.sep : '. '}${t}` : t;
  }
  return out;
}

export interface SharedNote {
  text: string;
  /** the indexes of the notes that hold it */
  at: number[];
}

/**
 * The notes of several figures: `own` is each note without the sentences that another of them holds too, `shared` is those sentences, each once,
 * with the notes they stand in. Neighbours that stand in the same notes stay together, and so does a few words, or a clause that speaks of the
 * sentence, that follow it in every one of them ("...; it is not established here"). `skip`: a sentence printed elsewhere on the page, which is only
 * taken out. `cut`: how a note is cut in its pieces.
 */
export function splitNotes(
  notes: (string | null | undefined)[],
  opts: { cut?: (text: string) => Piece[]; skip?: (piece: string) => boolean } = {},
): { own: string[]; shared: SharedNote[] } {
  const cut = notes.map((n) => (opts.cut ?? pieces)(n ?? ''));
  const at = new Map<string, number[]>();
  // the few words after a sentence, when they are the same in every note that holds it
  const after = new Map<string, string | null>();
  cut.forEach((ps, i) => {
    ps.forEach((p, j) => {
      if (!standsAlone(p.text)) return;
      const k = pieceKey(p.text);
      const where = at.get(k) ?? [];
      if (where[where.length - 1] !== i) at.set(k, [...where, i]);
      const next = ps[j + 1];
      const words = next && next.sep === '; ' && !standsAlone(next.text) ? pieceKey(next.text) : null;
      after.set(k, after.has(k) && after.get(k) !== words ? null : words);
    });
  });
  const skipped = (p: Piece) => !!opts.skip?.(p.text.trim());
  const common = (p: Piece) => standsAlone(p.text) && (at.get(pieceKey(p.text))?.length ?? 0) > 1;
  const own: string[] = [];
  const shared: SharedNote[] = [];
  const done = new Set<string>();
  for (const ps of cut) {
    const kept: Piece[] = [];
    let gone = false;
    let last: { note: SharedNote; ps: Piece[]; key: string } | null = null;
    for (let j = 0; j < ps.length; j++) {
      const p = ps[j];
      const k = pieceKey(p.text);
      const out = skipped(p);
      if (!out && !common(p)) {
        // what follows a sentence that was taken out is no longer joined to it: it starts a sentence, or a clause, of its own
        kept.push(gone && kept.length && p.sep !== ' · ' ? { ...p, sep: /^[A-Z0-9"\u201c]/.test(p.text) ? '. ' : '; ' } : p);
        gone = false;
        last = null;
        continue;
      }
      gone = true;
      const tail = after.get(k) ? ps[j + 1] : null;
      if (tail) j++;
      if (out) {
        last = null;
        continue;
      }
      if (done.has(k)) {
        last = null;
        continue;
      }
      done.add(k);
      const where = at.get(k)!;
      const key = where.join(',');
      const add = tail ? [p, tail] : [p];
      if (last && last.key === key) last.ps.push(...add);
      else {
        last = { note: { text: '', at: where }, ps: [{ ...p, sep: '' }, ...add.slice(1)], key };
        shared.push(last.note);
      }
      last.note.text = joined(last.ps);
    }
    own.push(joined(kept));
  }
  return { own, shared };
}
