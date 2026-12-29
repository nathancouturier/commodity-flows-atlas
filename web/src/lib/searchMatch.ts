/**
 * Matching of the search field: no dependency, so that scripts/search-match.test.mjs can run it as it is.
 * Case and accents are ignored; a word may be typed in part; an exact code or name comes first; a missing, added,
 * wrong or swapped letter is tolerated (one in a word of 4 to 6 letters, two from 7: fewer than a third of its letters),
 * when the first letter is right, the word holds no digit, and no item has the word whole or as the beginning of a word.
 * Among items that match equally well (`cls` of a Rank) the one with the larger tonnage comes first (`mt` of a Matchable).
 *
 * Speed: every word of the index is kept once (WORDS) and an item holds the numbers of its words, so a typed word is compared once
 * with each word of the atlas, not once for each of the thousands of items that hold it. The lanes are most of the items: each is made
 * of a cargo and two countries (`madeOf`), and a typed word is looked for once in each of these parts.
 */

/** Lower case, no accents, letters and digits only, one space between words: "Côte d'Ivoire" -> "cote d ivoire"; "Southeast" and "South-East" are the same two words. */
export function norm(s: string): string {
  return s
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/ß/g, 'ss')
    .replace(/[øØ]/g, 'o')
    .replace(/[œŒ]/g, 'oe')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .replace(/\b(north|south)(east|west)/g, '$1 $2')
    .trim();
}

export const tokens = (q: string): string[] => norm(q).split(' ').filter(Boolean);

// ---------------------------------------------------------------- the words of the index

/** Every word of the index, once. */
const WORDS: string[] = [];
const WORD_NO = new Map<string, number>();
/** A phrase as the numbers of its words; the same text gives the same object. */
type Phrase = number[];
const PHRASES = new Map<string, { s: string; p: Phrase }>();

function phrase(text: string): { s: string; p: Phrase } {
  let e = PHRASES.get(text);
  if (!e) {
    const s = norm(text);
    const p = s.split(' ').map((w) => {
      let no = WORD_NO.get(w);
      if (no === undefined) WORD_NO.set(w, (no = WORDS.push(w) - 1));
      return no;
    });
    PHRASES.set(text, (e = { s, p }));
  }
  return e;
}

/** What a match in one list of an item is worth. */
interface Worth {
  /** scores: the whole phrase, a whole word of it, the beginning of a word, the inside of a word, a word with a wrong letter (less 6 for each letter) */
  phrase: number;
  word: number;
  start: number;
  inside: number;
  typo: number;
  /** the level (see Tier) of a word, and of the beginning of a word */
  lvl: number;
  startLvl: number;
  /** the fewest letters a beginning is looked for with */
  min: number;
  /** a whole word found here counts for `whole` */
  whole: boolean;
}
/**
 * The lists of an item, the best first. The site is in English: a French name typed whole is as good as an English one, but the
 * beginning of a French word is a weaker match than the beginning of an English one ("arg" is Argentina before "argent", silver).
 */
const NAME: Worth = { phrase: 95, word: 75, start: 70, inside: 45, typo: 42, lvl: 3, startLvl: 3, min: 1, whole: true };
const FRENCH_NAME: Worth = { phrase: 90, word: 72, start: 40, inside: 0, typo: 26, lvl: 3, startLvl: 2, min: 3, whole: true };
const ABOUT: Worth = { phrase: 35, word: 32, start: 30, inside: 20, typo: 10, lvl: 2, startLvl: 2, min: 1, whole: true };
const FRENCH_ABOUT: Worth = { phrase: 34, word: 31, start: 12, inside: 0, typo: 0, lvl: 2, startLvl: 2, min: 4, whole: true };
const REST: Worth = { ...ABOUT, whole: false };
const FRENCH_REST: Worth = { ...FRENCH_ABOUT, whole: false };
const WORTH = [NAME, FRENCH_NAME, ABOUT, FRENCH_ABOUT, REST, FRENCH_REST];

/** What an item is found by. */
export interface Searchable {
  /** names (the first is the one shown), normalised */
  n: string[];
  /** codes: an exact one is the best match after the name shown ("td3c", "jpn", "c5") */
  c: string[];
  /** secondary text (operator, country, route ends): a weaker match */
  x: string[];
  /** the names of the cargoes and countries the item is about: with the names and the codes, the only words that make a whole-word match a promotion */
  k: string[];
  /** the names in French */
  f: string[];
  /** every word of these lists: 16 x its number in WORDS, 2 x the place of its list in WORTH, 1 when it is a phrase of its own */
  w: number[];
  /** for an item made of others: the parts, whose words it is found by */
  of?: Part[];
  /** for an item with several cargoes: the names of each, as their words (`withCargoes`) */
  g?: string[][][];
}
/** What many items are made of, with its number. */
export type Part = Searchable & { no: number };
let parts = 0;
export const part = (d: Searchable): Part => ({ ...d, no: parts++ });

/**
 * The French words of an item: its names, the cargoes and countries it is about, the rest of its secondary text (looked for from four letters on, so the name of a
 * kind that has thousands of items stands there too: "la" is not on its way to every lane).
 */
export interface FrenchWords {
  n?: string[];
  k?: string[];
  x?: string[];
}

const NO_PHRASE = new Map<string, Phrase>();
/** `about`: the names of the cargoes and countries of the item (a route's ports and regions are in `extra`). */
export function prepare(names: string[], codes: string[] = [], extra: string[] = [], about: string[] = [], french: FrenchWords = {}): Searchable {
  const uniq = (l: string[] | undefined) => {
    if (!l?.length) return NO_PHRASE;
    const seen = new Map<string, Phrase>();
    for (const t of l) {
      const e = phrase(t);
      if (e.s) seen.set(e.s, e.p);
    }
    return seen;
  };
  const n = uniq(names);
  const x = uniq(extra);
  const k = uniq(about);
  const f = uniq(french.n);
  const fk = uniq(french.k);
  const w: number[] = [];
  // in the order of WORTH
  [n, f, k, fk, x, uniq(french.x)].forEach((list, at) => {
    for (const [s, p] of list) if (list !== x || !k.has(s)) for (const no of p) w.push(no * 16 + at * 2 + (p.length === 1 ? 1 : 0));
  });
  return { n: [...n.keys()], c: [...uniq(codes).keys()], x: [...x.keys()], k: [...k.keys(), ...fk.keys()], f: [...f.keys()], w };
}

/** The item, with the names of each of its cargoes: the words of a question are not pieced together from two of them (`pieced`). */
export const withCargoes = (d: Searchable, cargoes: string[][]): Searchable =>
  cargoes.length < 2 ? d : { ...d, g: cargoes.map((of) => of.map((name) => phrase(name).s.split(' ').filter((w) => !LINKS.includes(w)))) };

const NONE: never[] = [];
/** An item made of others: a lane is its cargo, the country it leaves and the country it reaches. It is found by the words of each. `name`: the name shown, normalised. */
export const madeOf = (name: string, of: Part[]): Searchable => ({ n: [name], c: NONE, x: NONE, k: NONE, f: NONE, w: NONE, of });

// ---------------------------------------------------------------- a typed word and a word of the index

/**
 * The words that link two others, in English ("coal from Australia to China", "port of Santos") and in French ("mine de cuivre", "de la Chine vers le Japon"):
 * they need not be found. One or two letters at the end of what is typed are looked for all the same: "coal in" is on its way to "coal india".
 */
const LINKS = ['and', 'for', 'from', 'in', 'of', 'the', 'to', 'via', 'a', 'au', 'aux', 'd', 'de', 'des', 'du', 'en', 'et', 'l', 'la', 'le', 'les', 'pour', 'vers'];
export const isLink = (t: string): boolean => LINKS.includes(t);
const linked = (q: string[]): string[] => {
  const words = q.filter((t, i) => !LINKS.includes(t) || (i === q.length - 1 && t.length < 3));
  return words.length ? words : q;
};

/**
 * The words that ask for what the pages hold ("coal exports", "wheat trade", "largest copper producers", "production de blé"), without their accents: beside another
 * word they need not be found either. An item that has them, whole, comes before those that match as well without them ("trade war").
 */
const ASKS = (
  'export exports exporter exporters import imports importer importers trade flow flows shipments traffic transit transits production producer producers consumption consumer consumers ' +
  'reserves stock stocks ending inventory inventories supply demand market markets volume volumes tonnage data statistics largest biggest top main major world global ' +
  'finder calculator explorer ' +
  'exportation exportations exportateur exportateurs importation importations importateur importateurs commerce flux trafic producteur producteurs consommation offre demande marche marches ' +
  'statistiques donnees principal principale principaux principales mondial mondiale monde'
).split(' ');
export const isAsk = (t: string): boolean => ASKS.includes(t);
/** The typed words that have to be found. */
export function sought(q: string[]): string[] {
  const words = linked(q);
  const named = words.filter((t) => !isAsk(t));
  return named.length ? named : words;
}

/** Greatest edit distance tolerated for a typed word of this length. */
export const tolerance = (len: number): number => (len >= 6 ? 2 : len >= 4 ? 1 : 0);

/** Optimal string alignment distance (insert, delete, replace, swap two neighbours), at most `max`+1. */
export function distance(a: string, b: string, max = 2): number {
  if (a === b) return 0;
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let before: number[] = [];
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    let least = i;
    for (let j = 1; j <= b.length; j++) {
      let d = Math.min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d = Math.min(d, before[j - 2] + 1);
      row[j] = d;
      if (d < least) least = d;
    }
    // no row after this one can come back under the limit (a swap reaches back one row more, for one edit)
    if (least > max + 1) return max + 1;
    before = prev;
    prev = row;
  }
  return Math.min(prev[b.length], max + 1);
}

/** How a typed word meets a word of the index. */
const TWO_WRONG = 1;
const ONE_WRONG = 2;
const INSIDE = 3;
const START = 4;
const WHOLE = 5;
const NOT_SEEN = 255;

/** The plural of an English word: "ores", "refineries", "classes". */
const plural = (w: string): string => (/[^aeiou]y$/.test(w) ? `${w.slice(0, -1)}ies` : /(s|x|z|ch|sh)$/.test(w) ? `${w}es` : `${w}s`);

/**
 * The word, in the singular or in the plural ("ores" is "ore", "refineries" is "refinery"), or the beginning of either ("refineri"). A linking word inside a name
 * ("charbon à coke") is no whole word of it.
 */
function strictly(t: string, w: string): number {
  if (w === t) return LINKS.includes(t) ? START : WHOLE;
  if (w.startsWith(t)) return t.length >= 4 && (w === `${t}s` || w === plural(t)) ? WHOLE : START;
  if (w[0] !== t[0] || w.length < 3) return 0;
  if (t.length < w.length) return t.length >= 4 && w === plural(t) ? WHOLE : 0;
  if (t === `${w}s`) return WHOLE;
  const p = plural(w);
  // from four letters on: "dri" is not on its way to "dries"
  return p === t ? WHOLE : t.length >= 4 && p.startsWith(t) ? START : 0;
}

/** Inside a word, or a word with a wrong letter: only from four letters on both sides ("gas" is not in "Antofagasta", "bran" is not "bra"). */
function loosely(t: string, w: string): number {
  if (t.length < 4 || w.length < 4) return 0;
  if (w.includes(t)) return INSIDE;
  if (t[0] !== w[0]) return 0;
  const tol = tolerance(t.length);
  // the whole word, or its beginning when the typed word is shorter ("singapor" for "singapore")
  const head = t.length >= 5 ? distance(t, w.slice(0, t.length), 1) : tol + 1;
  const d = Math.min(distance(t, w, tol), head <= 1 ? head : tol + 1);
  // fewer edits than a third of the typed word, and the word it is mistaken for is not mostly changed ("cobalt" is not "coal" or "coast")
  return d <= tol && d * 3 < t.length && d * 2 < w.length ? (d === 1 ? ONE_WRONG : TWO_WRONG) : 0;
}

/** A typed word, with how it meets each word of the index, filled in as the words are looked at. */
interface Typed {
  t: string;
  digit: boolean;
  strict: Uint8Array;
  loose: Uint8Array;
  /** what `look` finds in each part that items are made of, by its number: without and with the wrong letters */
  parts: [Int16Array, Int16Array];
}
const TYPED = new Map<string, Typed>();
function typed(t: string): Typed {
  let e = TYPED.get(t);
  if (!e || e.strict.length < WORDS.length || e.parts[0].length < parts) {
    // the words typed last are kept: "australia" is not looked for again at each letter of "china"
    if (TYPED.size > 40) TYPED.clear();
    const table = () => new Uint8Array(WORDS.length + 256).fill(NOT_SEEN);
    const found = () => new Int16Array(parts + 32).fill(-1);
    TYPED.set(t, (e = { t, digit: /[0-9]/.test(t), strict: table(), loose: table(), parts: [found(), found()] }));
  }
  return e;
}

/**
 * How well a match is, from the weakest to the best; the group of results and the item inside it are ordered by it first.
 * A typo-tolerant or inside-a-word match (1) never outranks an exact or prefix one.
 *  4  the whole query is a name or a code of the item ("TD3C", "Panama Canal")
 *  3  every word is a word, or the beginning of a word, of a name or a code
 *  2  as 3, but a word is found only in the secondary text (operator, country, route ends)
 *  1  a word is found inside another word, or with a wrong letter
 */
export type Tier = 0 | 1 | 2 | 3 | 4;

/**
 * The order of the kinds of results when two groups match equally well (same tier): the first comes first. The only place
 * it is written. A commodity, a country, a chokepoint, a vessel class, a lane, a route or a company that is named by the query
 * comes before an asset, a port, an event or a price series that only holds the word.
 */
export const TIE_ORDER = ['commodity', 'country', 'chokepoint', 'vessel', 'lane', 'route', 'company', 'infra', 'port', 'event', 'price'] as const;

// what `look` found last: a score 0 (not at all) to 100 (the phrase or a code), the level (see Tier), whether the word is a whole word of the item (`whole` of a
// Rank), and whether it is one of any of its texts
let hitS = 0;
let hitLvl = 0;
let hitWhole = false;
let hitWord = false;

/**
 * One typed word against an item: codes, then names, then the secondary text; false when it matches nothing. `typo`: a word found
 * inside another or with a wrong letter counts; never for a word with a digit ("2026" is not "2023").
 */
function look(q: Typed, d: Searchable, typo: boolean): boolean {
  if (d.of) return lookParts(q, d.of, typo);
  hitS = 0;
  hitLvl = 0;
  hitWhole = false;
  hitWord = false;
  const { t, strict, loose } = q;
  for (const c of d.c) {
    if (c === t) {
      hitS = 100;
      hitLvl = 3;
      hitWhole = hitWord = true;
      return true;
    }
    // a code of several words is looked for with the whole text (`rankOf`)
    if (t.length >= 2 && hitS < 55 && c.startsWith(t) && !c.includes(' ')) {
      hitS = 55;
      hitLvl = 3;
    }
  }
  const far = typo && !q.digit && t.length >= 4;
  const { w } = d;
  for (let i = 0; i < w.length; i++) {
    const no = w[i] >> 4;
    let m = strict[no];
    if (m === NOT_SEEN) m = strict[no] = strictly(t, WORDS[no]);
    if (!m && far) {
      m = loose[no];
      if (m === NOT_SEEN) m = loose[no] = loosely(t, WORDS[no]);
    }
    if (!m) continue;
    const v = WORTH[(w[i] >> 1) & 7];
    if (m === START && t.length < v.min) continue;
    const s = m === WHOLE ? (w[i] & 1 ? v.phrase : v.word) : m === START ? v.start : m === INSIDE ? v.inside : v.typo - (m === ONE_WRONG ? 6 : 12);
    if (s <= 0) continue;
    if (s > hitS) hitS = s;
    const lvl = m === WHOLE ? v.lvl : m === START ? v.startLvl : 1;
    if (lvl > hitLvl) hitLvl = lvl;
    if (m === WHOLE) {
      hitWord = true;
      if (v.whole) hitWhole = true;
    }
  }
  return hitS > 0;
}

/** The same for an item made of parts: the best of what each holds, worked out once for the word (score, 128 x level, 1024 and 2048 for the two kinds of whole words). */
function lookParts(q: Typed, of: Part[], typo: boolean): boolean {
  const seen = q.parts[typo ? 1 : 0];
  let s = 0;
  let lvl = 0;
  let flags = 0;
  for (const p of of) {
    let v = seen[p.no];
    if (v < 0) v = seen[p.no] = look(q, p, typo) ? hitS + 128 * hitLvl + (hitWhole ? 1024 : 0) + (hitWord ? 2048 : 0) : 0;
    if (!v) continue;
    if ((v & 127) > s) s = v & 127;
    if (((v >> 7) & 7) > lvl) lvl = (v >> 7) & 7;
    flags |= v;
  }
  hitS = s;
  hitLvl = lvl;
  hitWhole = (flags & 1024) > 0;
  hitWord = (flags & 2048) > 0;
  return s > 0;
}

/**
 * The last word of several is on its way to another: it is a word that need not be found, or the beginning of one ("coal fro", "zinc expor"), or one or two letters
 * that begin a word of the index ("engrais az").
 */
export function unfinished(q: string[]): boolean {
  const t = q.at(-1) ?? '';
  const begins = (w: string) => w.startsWith(t);
  return q.length > 1 && (LINKS.some(begins) || ASKS.some(begins) || (t.length < 3 && WORDS.some(begins)));
}

/**
 * The typed words that some item has whole or as the beginning of a word: for them a typo is not looked for ("iran" is
 * the name of Iran, so it does not also find Iraq). The beginning of a company's name does not count: there are hundreds, and "coper" (the
 * beginning of Copersucar) must still find Copper. A lane holds the words of its cargo and countries, which are items too.
 */
export function exactWords(q: string[], items: { d: Searchable; kind?: string }[]): Set<string> {
  const out = new Set<string>();
  for (const t of linked(q)) {
    const w = typed(t);
    if (items.some((it) => it.kind !== 'lane' && look(w, it.d, false) && (hitWord || it.kind !== 'company'))) out.add(t);
  }
  return out;
}

export interface Rank {
  s: number;
  tier: Tier;
  /**
   * Every typed word is a whole word of a name, a code, a cargo or a country of the item: "dri" is a word of "Pig iron & DRI", the beginning
   * of "Dried pulses". A word found only in the rest of the secondary text (a port, a region, an operator) does not count: "chi" is a whole
   * word of the port "Ho Chi Minh City", and it must not put that route before the routes of China.
   */
  whole: boolean;
  /**
   * How well the item matches among the items of its kind; two items with the same number match equally well.
   *  7  the query is the name shown
   *  6  it is a code of the item
   *  5  it is another name of the item: a trade name, a French name
   *  4  every word is a whole word of its names, its codes or the cargoes and countries it is about
   *  3 to 1  the tier
   * and a half more when a linking word was typed and a name has the words in that order ("china to australia" is not the lane from Australia to China), a quarter
   * more when the item has the words that need not be found ("trade war").
   */
  cls: number;
}

const NOTHING: Rank = { s: 0, tier: 0, whole: false, cls: 0 };
const BEGUN_CODE: Rank = { s: 55, tier: 3, whole: false, cls: 3 };

/** A query made ready for many items. */
interface Query {
  words: Typed[];
  /** the words that need not be found (ASKS), when there is another */
  asks: Typed[];
  typo: boolean[];
  /** the whole text, normalised, and the same followed by a space, between two spaces and after a space */
  all: string;
  head: string;
  middle: string;
  tail: string;
  /** a linking word was typed between two others */
  link: boolean;
}
function query(q: string[], exact?: Set<string>): Query {
  const every = linked(q);
  const words = sought(q);
  const asks = words.length < every.length ? every.filter(isAsk) : [];
  const all = q.join(' ');
  return { words: words.map(typed), asks: asks.map(typed), typo: words.map((t) => !exact?.has(t)), all, head: `${all} `, middle: ` ${all} `, tail: ` ${all}`, link: every.length < q.length };
}

/** How the whole text stands in the names: 4 it is one, 3 the first words of one, 2 other whole words of one, 1 the beginning of one. */
function standing(q: Query, names: string[]): number {
  let most = 0;
  for (const n of names) {
    if (!n.includes(q.all)) continue;
    if (n === q.all) return 4;
    const s = n.startsWith(q.head) ? 3 : n.includes(q.middle) || n.endsWith(q.tail) ? 2 : n.startsWith(q.all) ? 1 : 0;
    if (s > most) most = s;
  }
  return most;
}

/**
 * True when an item has the typed words only by piecing them together from two of its cargoes: "copper scrap" is no port of copper concentrate and of ferrous scrap,
 * "coal iron ore" is a port of both. The words found in the names of its cargoes are those of one name, or make whole names (the last one may still be typed).
 */
function pieced(words: Typed[], d: Searchable): boolean {
  if (!d.g || words.length < 2) return false;
  const meets = (t: string, name: string[]) => name.some((w) => strictly(t, w) >= START);
  const cargoes = d.g.flat();
  const held = words.map((w) => w.t).filter((t) => cargoes.some((n) => meets(t, n)) && !d.n.some((n) => meets(t, n.split(' '))));
  if (held.length < 2 || cargoes.some((n) => held.every((t) => meets(t, n)))) return false;
  const typedWhole = cargoes.filter((n) => n.every((w) => held.some((t) => strictly(t, w) >= START)));
  return !held.every((t) => typedWhole.some((n) => meets(t, n)));
}

function rankOf(q: Query, d: Searchable): Rank {
  const { all, words, asks } = q;
  const several = words.length + asks.length > 1;
  const shown = d.n[0] === all;
  // a code of several words ("S15_63", "P1A_82") typed whole, or its beginning: its words are not each a word of the item
  if (several && d.c.includes(all)) return { s: 160, tier: 4, whole: true, cls: shown ? 7 : 6 };
  const least = several && all.length > 4 && d.c.some((c) => c.startsWith(all)) ? BEGUN_CODE : NOTHING;
  let sum = 0;
  let lvl = 4;
  let whole = true;
  for (let i = 0; i < words.length; i++) {
    if (!look(words[i], d, q.typo[i])) return least;
    sum += hitS;
    if (hitLvl < lvl) lvl = hitLvl;
    if (!hitWhole) whole = false;
  }
  if (pieced(words, d)) return least;
  let bonus = 0;
  let cls = whole ? 4 : lvl;
  const code = d.c.includes(all);
  const stands = code ? 4 : Math.max(standing(q, d.n), d.f.length ? standing(q, d.f) : 0);
  if (stands === 4) {
    bonus = 60;
    lvl = 4;
    cls = shown ? 7 : code ? 6 : 5;
  } else if (stands > 1) bonus = several ? 20 : stands === 3 ? 15 : 12;
  else if (stands) bonus = 6;
  if (q.link && bonus && cls < 5) cls += 0.5;
  if (asks.length && cls < 5 && asks.every((w) => look(w, d, false) && hitWord)) cls += 0.25;
  return cls < least.cls ? least : { s: sum / words.length + bonus, tier: lvl as Tier, whole, cls };
}

/**
 * Rank of a query (its words, from `tokens`) against an item: score 0 when a word matches nothing, otherwise the mean of
 * the words' scores, plus a bonus for the whole query being the name, or whole words of it, or the beginning of it.
 * Every word has to match, in the name, a code or the secondary text. `exact`: the words not to look for with a typo (exactWords).
 */
export function rank(q: string[], d: Searchable, exact?: Set<string>): Rank {
  return q.length ? rankOf(query(q, exact), d) : { s: 1, tier: 1, whole: false, cls: 1 };
}

export const score = (q: string[], d: Searchable): number => rank(q, d).s;

// ---------------------------------------------------------------- the order of the results

/** What the grouping needs of an item. */
export interface Matchable {
  kind: string;
  label: string;
  d: Searchable;
  /** position in the kind's own order (a list with no query) */
  order: string | number;
  /** the tonnage the atlas holds for the item, in Mt a year (searchTonnage.ts): among items that match a query equally well the larger comes first. None: after those that have one */
  mt?: number;
  /** its tonnage by cargo (the commodity's own words, and Mt a year), for an item that has several: a company */
  by?: { d: Searchable; mt: number }[];
}

type Match<T> = Rank & { item: T; mt: number };

/** The tonnage that counts for this query: for an item that has one for each of its cargoes, that of the cargo most of the typed words name; else the item's own. */
function tonnage(q: Query, it: Matchable): number {
  let most = 0;
  let mt = it.mt ?? 0;
  for (const c of it.by ?? []) {
    const n = q.words.filter((w) => look(w, c.d, false)).length;
    if (n > most || (n > 0 && n === most && c.mt > mt)) {
      most = n;
      mt = c.mt;
    }
  }
  return mt;
}

/**
 * Best first: how well an item matches (`cls`; "DRI": the pig iron and DRI routes, then the "Dried pulses" ones, which are not hidden),
 * the fewest wrong letters, the larger tonnage, then the score and the kind's own order.
 */
const compare = <T extends Matchable>(a: Match<T>, b: Match<T>): number =>
  b.cls - a.cls || (a.cls < 2 ? b.s - a.s : 0) || b.mt - a.mt || b.s - a.s || (a.item.order < b.item.order ? -1 : a.item.order > b.item.order ? 1 : 0) || a.item.label.localeCompare(b.item.label);

/** The items of one kind that match, best first; with no query, the kind's own order. */
export function matchKind<T extends Matchable>(q: string[], items: T[], kind: string, exact = exactWords(q, items)): Match<T>[] {
  const of = items.filter((it) => it.kind === kind);
  if (!q.length) {
    const all = of.map((item) => ({ item, s: 1, tier: 1 as Tier, whole: false, cls: 1, mt: 0 }));
    return all.sort((a, b) => (a.item.order < b.item.order ? -1 : a.item.order > b.item.order ? 1 : 0) || a.item.label.localeCompare(b.item.label));
  }
  const query_ = query(q, exact);
  const out: Match<T>[] = [];
  for (const item of of) {
    const r = rankOf(query_, item.d);
    if (r.s > 0) out.push({ item, ...r, mt: tonnage(query_, item) });
  }
  return out.sort(compare);
}

export interface KindGroup<T> {
  kind: string;
  items: T[];
  total: number;
  tier: Tier;
  s: number;
}

/**
 * The kinds that have a match, best group first: by the tier of its best item, then by TIE_ORDER (not by the raw score:
 * a prefix of a long word at the start of an event's title must not lead the commodity named by the query), then by score.
 * One pass over the items: each group keeps its `per` best, not the sorted list of all its matches (unless `per` is Infinity). `least`: the matches of a lower
 * `cls` are left out.
 */
export function groupKinds<T extends Matchable>(q: string[], items: T[], per: number, least = 0): KindGroup<T>[] {
  if (!q.length) return [];
  const query_ = query(q, exactWords(q, items));
  return grouped(items, per, least, () => query_);
}

/** `of`: the query an item is ranked against, by its place in the list; none leaves it out. */
function grouped<T extends Matchable>(items: T[], per: number, least: number, of: (at: number) => Query | undefined): KindGroup<T>[] {
  const groups = new Map<string, { best: Match<T>[]; total: number; tier: Tier; s: number }>();
  for (let i = 0; i < items.length; i++) {
    const item = items[i];
    const query_ = of(i);
    if (!query_) continue;
    const r = rankOf(query_, item.d);
    if (r.s <= 0 || r.cls < least) continue;
    let g = groups.get(item.kind);
    if (!g) groups.set(item.kind, (g = { best: [], total: 0, tier: 0, s: 0 }));
    g.total++;
    // the group is as good as its best item, which is not the first when a whole-word item of a lower tier leads it
    if (r.tier > g.tier) {
      g.tier = r.tier;
      g.s = r.s;
    } else if (r.tier === g.tier && r.s > g.s) g.s = r.s;
    const mt = tonnage(query_, item);
    const last = g.best.length === per ? g.best[per - 1] : null;
    // most of the matches of a short query stop here
    if (last && (r.cls < last.cls || (r.cls === last.cls && r.cls >= 2 && mt < last.mt))) continue;
    const m: Match<T> = { item, ...r, mt };
    if (per === Infinity) {
      g.best.push(m);
      continue;
    }
    if (last && compare(m, last) >= 0) continue;
    let at = g.best.length;
    while (at > 0 && compare(m, g.best[at - 1]) < 0) at--;
    g.best.splice(at, 0, m);
    if (g.best.length > per) g.best.pop();
  }
  const place = (kind: string) => TIE_ORDER.indexOf(kind as (typeof TIE_ORDER)[number]);
  return [...groups]
    .filter(([kind]) => place(kind) >= 0)
    .map(([kind, g]) => ({ kind, items: (per === Infinity ? g.best.sort(compare) : g.best).map((m) => m.item), total: g.total, tier: g.tier, s: g.s }))
    .sort((a, b) => b.tier - a.tier || place(a.kind) - place(b.kind) || b.s - a.s);
}

/**
 * For a text that no item holds: the items that have the most of its words, each ranked for the words it has ("copper scrap": the copper page, then the page of
 * ferrous scrap). The words have to be whole ("port state" is not "Portugal, United States"), but for the last one, which may still be typed. `unknown`: the words
 * that no item has, whole or as a beginning; `mistyped`: none of these is a part of a word of the index, so a wrong letter is the likely reason ("hormus", not the
 * "rates" of "freight rates").
 */
export function nearest<T extends Matchable>(q: string[], items: T[], per: number): { groups: KindGroup<T>[]; unknown: string[]; mistyped: boolean } {
  // eight words are more than a name or a question holds
  const words = linked(q).slice(0, 8);
  const ways = words.map(typed);
  let seen = 0;
  const has = items.map((it) => {
    const mask = ways.reduce((bits, w, i) => {
      if (!look(w, it.d, false)) return bits;
      seen |= 1 << i;
      return hitWord || (i === words.length - 1 && w.t.length > 2) ? bits | (1 << i) : bits;
    }, 0);
    return pieced(ways.filter((_, i) => mask & (1 << i)), it.d) ? 0 : mask;
  });
  const count = (mask: number) => words.filter((_, i) => mask & (1 << i)).length;
  const asked = new Map<number, Query>();
  let most = 1;
  for (const mask of new Set(has)) {
    const n = count(mask);
    if (n < most) continue;
    if (n > most) asked.clear();
    most = n;
    const held = words.filter((_, i) => mask & (1 << i));
    asked.set(mask, query(held, new Set(held)));
  }
  const unknown = words.filter((_, i) => !(seen & (1 << i)));
  return { groups: grouped(items, per, 2, (i) => asked.get(has[i])), unknown, mistyped: !unknown.some((t) => WORDS.some((w) => w.includes(t))) };
}
