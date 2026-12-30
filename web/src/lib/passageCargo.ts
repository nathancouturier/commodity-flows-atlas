/**
 * What the first part of a passage page shows of the cargo that the atlas routes through it, and the notes of that page said once.
 * The rows are those of data/freight/chokepoint-lanes/<id>.json: one recorded seaborne pair of one commodity each, with 1 when its assumed route
 * has to cross the passage and 0 when it may. The sums by country are Atlas estimates, like the shares by commodity lower on the page, and keep
 * the two apart in the same words: "at least" is what has to cross, "up to" adds what may.
 * No import but notesOnce.ts: scripts/passage-cargo.test.mjs runs this file as it is.
 */
import { isSentence, joined, pieceKey, pieces } from './notesOnce.ts';

export type CargoRow = [group: string, origin: string, destination: string, mt: number, sure?: 0 | 1, whole?: number];

/** A file whose rows have no fifth element lists mapped lanes only: each of them crosses. */
export const hasToCross = (r: CargoRow): boolean => r[4] !== 0;

/** The tonnage of the whole pair, Mt, of a row that is a part of it (the rest loads or lands on the other coast of the United States and takes another way), or null. */
export const wholeOf = (r: CargoRow): number | null => r[5] ?? null;

export interface CountrySum {
  c: string;
  /** Mt of the pairs that have to cross */
  lo: number;
  /** the same with the pairs that may cross */
  hi: number;
}

/**
 * Under a tenth of the tonnage has to cross (a strait that has a parallel one of similar length, such as Sunda or Luzon): what may cross ranks the countries and
 * leads the lanes there, because the few pairs that have to cross are not its main cargo.
 */
export function mostlyMay(rows: CargoRow[]): boolean {
  let lo = 0;
  let hi = 0;
  for (const r of rows) {
    hi += r[3];
    if (hasToCross(r)) lo += r[3];
  }
  return lo < hi / 10;
}

/** The tonnage of every country at one end of the pairs, largest first: its exports (`from`) or its imports (`to`) through the passage, every commodity together. */
export function countrySums(rows: CargoRow[], end: 'from' | 'to'): CountrySum[] {
  const by = new Map<string, CountrySum>();
  for (const r of rows) {
    const c = r[end === 'from' ? 1 : 2];
    const e = by.get(c) ?? { c, lo: 0, hi: 0 };
    e.hi += r[3];
    if (hasToCross(r)) e.lo += r[3];
    by.set(c, e);
  }
  const may = mostlyMay(rows);
  const list = [...by.values()].map((e) => ({ c: e.c, lo: Math.round(e.lo * 1e4) / 1e4, hi: Math.round(e.hi * 1e4) / 1e4 }));
  return list.sort((a, b) => (may ? b.hi - a.hi || b.lo - a.lo : b.lo - a.lo || b.hi - a.hi) || (a.c < b.c ? -1 : 1));
}

/** The largest pairs of the passage, those that have to cross apart from those that may; the kind that makes most of the cargo comes first and has more rows. */
export function mainLanes(rows: CargoRow[], first: number, second: number): { sure: boolean; rows: CargoRow[] }[] {
  const lead = !mostlyMay(rows);
  const top = (sure: boolean, n: number) => rows.filter((r) => hasToCross(r) === sure).sort((a, b) => b[3] - a[3]).slice(0, n);
  return [
    { sure: lead, rows: top(lead, first) },
    { sure: !lead, rows: top(!lead, second) },
  ].filter((x) => x.rows.length > 0);
}

/** What the sums by country hold where a cargo that crosses the passage is probably counted twice: `names`, the countries whose cargo it is. Null where there is none. */
export function twiceSums(names: string[], year: number | string): string | null {
  if (!names.length) return null;
  const who = names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}` : names[0];
  return `The sums of ${who} and of some of ${names.length > 1 ? 'their' : 'its'} partners hold cargo of ${year} that is probably counted twice: see the Atlas estimates below, by commodity.`;
}

// ---------------------------------------------------------------- the notes of the estimates, said once

const AMOUNT = '[\\d.,]+ (?:Mt|kt)';
const DEFINED = /: every recorded seaborne pair whose assumed route has to cross this passage\. Pairs that can use a parallel passage[^(]* are not in it \(CEPII BACI \d{4}, Atlas routing\)/;
const NOT_ROUTED = / \((no gateway, no sourced transit port, or one port at both ends)\)/;
const MIXED = new RegExp(`(${AMOUNT}) of [^.]+? that moves both by sea and overland \\(split not known\\) may cross it by sea and is not counted`);
const NONE = new RegExp(`^no recorded seaborne pair of the (${AMOUNT} of seaborne .+?) has an assumed route that has to cross this passage`);
const MISSING = /\. Exports that customs data do not record for (\d{4}), or record only in part, are missing: (.+?) \(see the caveat of each origin; (before the gap, [^)]*)\)/;
const MAY = /: adds the pairs that may cross it or a parallel passage of similar length, or may load or discharge on another coast \(largest: ([^)]*)\)/;
const CAPPED = new RegExp(
  `: capped at IMF PortWatch's estimate of the cargo of all .+? ships through the passage in \\d{4} \\((${AMOUNT}), IMF PortWatch, data adapted\\)(?: less the 'at least' tonnage of the atlas's other .+? groups \\((${AMOUNT})\\)| \\(the atlas's other .+? groups have almost no 'at least' tonnage here\\))?, which this cargo cannot exceed; without the cap, (${AMOUNT})`,
);

/**
 * The note of one estimate without what the page says once for all of them: the definition of "at least" and "up to", why a cargo could not be routed, that a cargo
 * whose split by mode is not known is not counted, the exports that customs data do not record, the rule of the cap. The figures stay: "at least 509 Mt of 1,874 Mt of seaborne crude oil. 0.873 Mt of seaborne crude oil could
 * not be routed; up to 751 Mt (largest origins of what may cross: ...)". A note whose words are not the builder's own stays whole.
 */
export function estimateNote(n?: string, hi?: string): string {
  const at = (n ?? '')
    .replace(MISSING, '')
    .replace(DEFINED, '')
    .replace(/^no cargo has to cross it: (?=no recorded)/, '')
    .replace(/ \(CEPII BACI \d{4}, Atlas routing\)/, '')
    .replace(NONE, 'none of the $1 has to cross it')
    .replace(NOT_ROUTED, '')
    .replace(MIXED, '$1 moves both by sea and overland');
  const up = (hi ?? '')
    .replace(CAPPED, (_, volume: string, less: string | undefined, uncapped: string) => `, capped: ${volume}${less ? ` less ${less}` : ''}; without the cap, ${uncapped}`)
    .replace(MAY, ' (largest origins of what may cross: $1)');
  return [at, up].filter(Boolean).join('; ');
}

export interface EstimateNoteInput {
  /** the name of the commodity, as the page writes it */
  name: string;
  n?: string;
  hi?: string;
}

/** What the notes of the estimates share: each sentence once for the passage, with the commodities it concerns. */
export function estimateFacts(list: EstimateNoteInput[]): { missing: string | null; notRouted: string | null; mixed: string | null; cap: string | null } {
  const origins = new Map<string, string[]>();
  let year = '';
  let why = '';
  for (const e of list) {
    const m = MISSING.exec(e.n ?? '');
    if (!m) continue;
    year = m[1];
    why = m[3];
    for (const o of m[2].split(/, | and /)) origins.set(o, [...(origins.get(o) ?? []), e.name]);
  }
  const listed = (x: string[]) => (x.length > 1 ? `${x.slice(0, -1).join(', ')} and ${x[x.length - 1]}` : x[0]);
  const missing = origins.size
    ? `Exports that customs data do not record for ${year}, or record only in part, are missing: ${[...origins].map(([o, names]) => `${o} (${listed([...new Set(names)])})`).join(', ')}. ${why[0].toUpperCase()}${why.slice(1)}.`
    : null;
  const reason = list.map((e) => NOT_ROUTED.exec(e.n ?? '')?.[1]).find(Boolean);
  const capYear = list.map((e) => (CAPPED.test(e.hi ?? '') ? /through the passage in (\d{4})/.exec(e.hi!)?.[1] : null)).find(Boolean);
  return {
    missing,
    notRouted: reason ? `A cargo that could not be routed has ${reason}.` : null,
    mixed: list.some((e) => MIXED.test(e.n ?? '')) ? 'A cargo that moves both by sea and overland (split not known) may cross the passage by sea: it is not counted.' : null,
    cap: capYear
      ? `Capped at PortWatch volume: a cargo cannot exceed IMF PortWatch's estimate of the cargo of all ships of its type through the passage in ${capYear} (data adapted), less, where a second tonnage stands beside it, the 'at least' tonnage of the atlas's other groups of that type.`
      : null,
  };
}

/** What PortWatch's volume is, with its figures for the ship type: the first reason says it, the others keep the figures. */
const VOLUME = /^IMF PortWatch's volume is an estimate made from ship movements \(([^)]+)\), and the atlas's groups are not all the cargo these ships carry/;
/** What a tonnage above that volume means: the line of the type says it. */
const ABOVE = /, so a tonnage of the atlas above it, with no alert that explains it, means that (the ports, routes or ship types the atlas assumes probably overstate the passage)/;

/** The notes on the ship types, each sentence once: the line of each type, the clause they all end with, and the reason of each without what stands above it. */
export function typeTexts(notes: { line: string; n: string }[]): { lines: string[]; common: string | null; reasons: string[] } {
  const cut = notes.map((x) => pieces(x.line));
  const last = cut.map((ps) => (ps.length > 1 ? pieceKey(ps[ps.length - 1].text) : ''));
  const alike = notes.length > 1 && !!last[0] && last.every((x) => x === last[0]);
  const lines = cut.map((ps) => (alike ? `${joined(ps.slice(0, -1)).replace(/\.$/, '')}.` : joined(ps)));
  const said = new Set(cut.flatMap((ps) => ps.map((p) => pieceKey(p.text))));
  let volume = false;
  const reasons = notes.map((x) => {
    let n = x.n.replace(ABOVE, (all, means: string) => (said.has(pieceKey(means)) ? '; no alert of the atlas explains a tonnage above it' : all));
    if (volume) n = n.replace(VOLUME, "PortWatch's volume: $1");
    volume ||= VOLUME.test(n);
    // the reason often ends its first sentence on the clause of the line, after a colon
    const kept = pieces(n, { colon: true }).filter((p) => !isSentence(p.text) || !said.has(pieceKey(p.text)));
    for (const p of kept) said.add(pieceKey(p.text));
    return joined(kept.map((p, i) => (i && p.sep === ': ' && !kept[i - 1].text.trim() ? { ...p, sep: '. ' } : p)));
  });
  return { lines, common: alike ? `In ${notes.length === 2 ? 'both cases' : 'each case'} ${joined(cut[0].slice(-1)).replace(/\.$/, '')}.` : null, reasons };
}

// ---------------------------------------------------------------- the notes of the published flows, said once

const TABLE_REF = /^(.+), (Table \d+)\.?$/;

/**
 * The notes of the published flows: `tiles`, the sentences that say what the figures of the latest period count, each with the first figure that needs it; `rows`,
 * what is left for each row of the list; `tables`, the document that the numbered tables of the rows are in.
 */
export function flowNotes(tiles: (string | undefined)[], rows: (string | undefined)[]): { tiles: string[]; rows: string[]; tables: string | null } {
  const docs = new Set<string>();
  for (const n of rows) for (const p of pieces(n ?? '')) if (TABLE_REF.test(p.text)) docs.add(TABLE_REF.exec(p.text)![1]);
  const one = docs.size === 1;
  const said = new Set<string>();
  const once = (n: string | undefined, table: boolean) => {
    const kept = pieces(n ?? '').flatMap((p) => {
      const ref = TABLE_REF.exec(p.text);
      if (ref) return table ? [{ ...p, text: one ? ref[2] : p.text }] : [];
      if (!isSentence(p.text)) return table ? [p] : [];
      if (said.has(pieceKey(p.text))) return [];
      said.add(pieceKey(p.text));
      return [p];
    });
    return joined(kept.map((p, i) => (i ? p : { ...p, sep: '' })));
  };
  return { tiles: tiles.map((n) => once(n, false)), rows: rows.map((n) => once(n, true)), tables: one ? [...docs][0] : null };
}
