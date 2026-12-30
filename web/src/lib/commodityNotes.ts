/**
 * What a commodity page prints as notes, each sentence once. The files give every figure its complete note, so the method of the customs extract
 * stands in the note of a tile, of two tables and sometimes of the page's Notes. `commodityNotes` reads them in the order of the page and returns
 * what each place prints:
 * - a sentence that two tables share goes to the Notes section with the names of its tables; one about an estimate, or about the History year,
 *   stands under the first of them; the notes on the series by year of the exporters and the importers stand in the Notes too;
 * - the method of an Atlas estimate that two tables share stands under the first one, whole, and the second says where it is;
 * - a tile keeps its source line: what its note says besides the tables is under "What the key figures count";
 * - a sentence that several rows of Main flows share stands under the list, with the numbers of the rows, or "Each row"; the rule of an estimate that a table
 *   or a note holds whole (the price of a precious metal, the unit value of Chile's copper concentrate, the LPG of the United States to Mexico) is named there,
 *   and a row keeps its own figures;
 * - a note or a discrepancy leaves out what is printed above it, and notes that end alike are one note, with the end said once.
 * The files are not changed: the title of a tile holds the whole note, and a CSV file the notes of its rows, the method of an estimate and the warning of its table.
 * No import but pure files: scripts/commodity-notes.test.mjs runs it on the data of every page.
 */
import type { CropBalance, Ranked } from '../types';
import { coverText, listText, tableLabel, type Table } from './commodityTables.ts';
import { isSentence, joined, pieceKey, pieces, splitNotes, type Piece } from './notesOnce.ts';

export interface NotesInput {
  /**
   * the tables in the order of the page, each with the data shown (the latest table, or the one of the History year) and the notes on its series; the
   * balance of a USDA crop is one more (`balanceTable`)
   */
  tables: { t: Table; data: Ranked; series?: string[]; estimate: boolean }[];
  /**
   * the key figures in the order of the tiles, each with the source and the year on its tile, its note, and the note of the figure in brackets (`alt`): the
   * table that counts the same has the same key
   */
  figures: { key: string; label: string; s?: string; y?: number | string; note?: string; alt?: string }[];
  /** the page has the block of the lanes, which prints in its own words what is not in the seaborne figure and the share estimated from value */
  lanes: boolean;
  /** that block shows a past year: what it says of the latest one (a cargo that its total holds twice) is not on the page then */
  lanesPast?: boolean;
  gaps: string[];
  /** the rows of Main flows, largest first: the warning on the row and the method of its estimate */
  flows: { caveat?: string; est?: string }[];
  /** how many of the rows are on screen */
  flowsShown: number;
  notes: string[];
  discrepancies: string[];
}

export interface TableNotes {
  /** what the source line, or the note under it, says of the table */
  n: string;
  caveat: string;
  series: string[];
  /** the first table in USDA's marketing years: the page says under it, once, what these years are */
  marketing: boolean;
}

export interface PageNotes {
  tables: Record<string, TableNotes>;
  figures: { label: string; text: string }[];
  /** a row's own warning and method; what several rows share, and where the text of a gap in the record stands, is under the list */
  flows: { caveat: string; est: string }[];
  flowsFoot: string[];
  notes: string[];
  discrepancies: string[];
}

const BALANCE = 'balance';
/** The balance of a USDA crop (components/CropBalance.tsx) as a table of the page: its note is read with theirs. */
export function balanceTable(b: CropBalance): NotesInput['tables'][number] {
  const data: Ranked = { y: b.years.map((x) => x.y).join(' and '), s: b.s, u: '', rows: [], n: b.n };
  return { t: { key: BALANCE, title: 'Balance', data }, data, estimate: false };
}

/** The title of the block that holds the gaps in the customs record, above the lanes and Main flows. */
export const GAP_TITLE = 'Gap in the customs record';

/** What USDA's marketing years are: the page prints it in its own words (`marketing`), so it is left out of the notes. */
const MARKETING_YEARS = /^local marketing years, which start in different months by country$/;

const capital = (t: string) => t.replace(/^[a-z]/, (c) => c.toUpperCase());
/** The first letter small where the first word is a common one: a name or an acronym ("Switzerland", "EIA") keeps its capital. */
const small = (t: string) => t.replace(/^(?:A|An|The|This|These|It|In|No|Where|Material|Incomplete|Unrecorded|Pipeline|Customs)(?= )/, (w) => w.toLowerCase());
const sentence = (t: string) => (/[.!?]$/.test(t) ? t : `${t}.`);

/**
 * The rules that stand at a colon beside a figure of their own ("... is 1.5% above that sum: shares are computed on the sum"): the rule may be
 * shared by tables whose figures differ, so a note is cut there too. No other colon cuts a note: what stands before it names what follows.
 */
const RULES = [
  /^shares are computed on the sum$/,
  /^the countries and USGS 'Other countries' add up to .+ that sum$/,
  /^CEPII BACI \d{4}, .+ \(HS [^)]+\)$/,
  /^a unit it lists as operating may be damaged or idle$/,
  /^'Construction' is GEM's status for a unit being built, whether or not a final investment decision has been taken$/,
  /^countries that .+ may rank high\b/,
];
const isRule = (t: string) => RULES.some((r) => r.test(t.trim()));
/** The rule on the countries that re-export is one rule, whatever it says that they do with the metal ("refine, trade or vault gold", "refine or vault gold"). */
const warningKey = (t: string) => pieceKey(t).replace(/^(countries that) .+ (may rank high through re-exports)\b.*$/, '$1 $2');
/** "the shares are of the total of the 27 member states, not of the world: 63.1 Mt": the rule, and the total under its own name. */
const totalNamed = (n: string) => n.replace(/(the shares are of the total of [^:;]+, not of the world): /, '$1; their total: ');
/** A note of a table in its pieces, the rules above apart. */
export function cutNote(text: string): Piece[] {
  return pieces(text).flatMap((p) => {
    if (!p.text.includes(': ')) return [p];
    const out: Piece[] = [];
    for (const x of pieces(p.text, { colon: true })) {
      const last = out[out.length - 1];
      if (!last) out.push({ text: x.text, sep: p.sep });
      else if (isRule(last.text) || isRule(x.text)) out.push({ text: x.text, sep: ': ' });
      else last.text += `: ${x.text}`;
    }
    return out;
  });
}

/** The note of a table without the warning that the page prints apart. */
export function ownNote(t: Pick<Ranked, 'n' | 'caveat'>): string {
  const cv = t.caveat;
  return (cv && t.n ? t.n.replace(` · ${cv}`, '').replace(cv, '').replace(/ · $/, '') : (t.n ?? '')).trim();
}

/** The two tables that are open when the page opens. */
const OPEN = new Set(['exports', 'imports']);

/**
 * The notes on the series by year. One that several tables share is said once for its tables; where they differ only by the year a country has
 * figures of its own from, each year has its tables in brackets and the rest is said once. A note of the tables of exporters or importers is said
 * with these: under an open table, it would push the page down when the file of the series arrives.
 */
function seriesNotes(tables: NotesInput['tables']): { own: string[][]; shared: string[] } {
  const groups = new Map<string, { note: string; head: string; at: number[] }[]>();
  tables.forEach(({ series }, i) => {
    for (const n of new Set(series ?? [])) {
      const c = n.indexOf(': ');
      const cut = c > 0 && isSentence(n.slice(c + 2));
      const tail = cut ? n.slice(c + 2) : n;
      const g = groups.get(tail) ?? [];
      const same = g.find((x) => x.note === n);
      if (same) same.at.push(i);
      else g.push({ note: n, head: cut ? n.slice(0, c) : '', at: [i] });
      groups.set(tail, g);
    }
  });
  const own: string[][] = tables.map(() => []);
  const cover = (at: number[], lead: string) => coverText(at.map((i) => tables[i].t), lead, lead).trim();
  const same = new Map<string, string[]>(); // the notes of the same tables stand on one line
  const byYear: string[] = [];
  for (const [tail, g] of groups) {
    if (g.length > 1) byYear.push(`Series by year: ${g.map((x) => `${x.head.replace(/\.$/, '')} (${cover(x.at, '')}).`).join(' ')} ${capital(tail)}`);
    else if (g[0].at.length === 1 && !OPEN.has(tables[g[0].at[0]].t.key)) own[g[0].at[0]].push(g[0].note);
    else {
      const k = cover(g[0].at, 'Series by year of');
      same.set(k, [...(same.get(k) ?? []), sentence(g[0].note)]);
    }
  }
  return { own, shared: [...[...same].map(([k, ns]) => `${k}: ${ns.join(' ')}`), ...byYear] };
}

/** The last words of notes that end alike: from the first piece on which they agree up to the end, with at least one whole sentence. */
function commonEnd(list: Piece[][]): number {
  let n = 0;
  while (list.every((ps) => ps.length > n + 1 && pieceKey(ps[ps.length - 1 - n].text) === pieceKey(list[0][list[0].length - 1 - n].text))) n++;
  return list[0].slice(list[0].length - n).some((p) => isSentence(p.text)) ? n : 0;
}

/** The sentences of the key figures that the block of the lanes prints, two of them in its own words (LaneSummary, LaneTable). */
const LANES_SAY = /that move both by sea and overland \(split not known\) are not in it\.?$|^[\d.]+% of this tonnage (?:estimated from value|is an Atlas estimate)|^\d{4} includes .+, read as sea \(split by mode known for \d{4} only\b/;
/**
 * What it says in its latest year alone: the cargo that customs data probably count twice in the total of that year ("the total holds Morocco's sulphur imports, probably counted twice:
 * 12.8 Mt (CEPII BACI); counted once, 8.29 Mt (UN Comtrade)"). While the block shows a past year, a key figure that stays the latest one keeps this sentence.
 */
const LANES_SAY_LATEST = /^[Tt]he total holds .+, probably counted twice\b|^counted once, [\d.]+ Mt \(UN Comtrade\)\.?$/;

/**
 * What the note of a key figure says in other words than the note of its table, with the words of the table: it is left out where the table has these words, and
 * the figure is "counted as in the table".
 */
export const TABLE_SAYS: [piece: RegExp, words: string][] = [
  [/^USGS MCS \d{4}, world total as published \(rounded\)$/, 'USGS world total is rounded'],
  [/^the countries it names and its 'Other countries' line add up to (.+), on which the shares of the table are computed$/, 'add up to $1'],
  [/^(.+ \(HS [^)]+\)), BACI(?:, (?:gross|product) weight)?$/, 'CEPII BACI HS92 $1'],
  [/^sum of all BACI .+ flows, tonnes \(all modes\)$/, 'world = sum of all reported flows'],
  [/^EIA (crude oil including lease condensate), world$/, '$1'],
  [/^EIA (dry natural gas exports), world total: pipeline and LNG together$/, '$1'],
  [/^Total oil demand \(EIA (petroleum and other liquids consumption)\): all liquids, not crude or refined products alone$/, '$1: total oil demand, all liquids'],
  [/^Atlas conversion of (EIA International Energy Data, .+)$/, '$1'],
  [/^EIA's own world total in tonnes is (.+)$/, "EIA's own total in tonnes is $1"],
  [/^Atlas conversion of the USGS world total of .+?, ([\d.,]+ \S+ K2O), at [\d.]+ t of K2O per tonne of .+$/, 'add up to $1'],
  [/^All coal minus metallurgical coal \(EIA\), so lignite is included: (.+), (\d+%) of the total$/, 'includes lignite: $1 of the world total ($2'],
  [/^Thermal coal only \(EIA: all coal minus metallurgical coal\)$/, 'all coal exports minus metallurgical coal exports (EIA)'],
  [/^All coal, (not split thermal\/metallurgical)$/, '$1'],
  [/^EIA estimates last revised in (\d{4})$/, 'last revised by EIA in $1'],
  [/^ICCO: ([\d.,]+ kt) for the (\S+ crop year) \(see the discrepancies\)$/, "the ICCO's estimate for the $2 ($1)"],
];
/** The words of the table's note that say the same as a piece of the note of its key figure: the piece itself, when the table has it, or the words above. Null: the table does not say it. */
export function inTable(piece: string, table: string): string | null {
  const t = piece.trim().replace(/\.$/, '');
  if (pieces(table).some((x) => pieceKey(x.text) === pieceKey(t))) return t;
  const words = TABLE_SAYS.flatMap(([r, w]) => (r.test(t) ? [t.replace(r, w)] : []));
  return words.find((w) => table.includes(w)) ?? null;
}

/** The price that turns a declared value into tonnes of a precious metal: "divided by 2,388 USD per troy ounce, the 2024 average gold price (World Bank Pink Sheet), i.e. ... per troy ounce". */
const PRICE = / divided by [\d.,]+ USD per troy ounce, the (\d{4}) average .+? g per troy ounce/;
/** The ratio in the estimates of Chile's copper concentrate, which the page's Notes explain: ", that unit value of Peru times 1.125, the median ratio of ... (2002, 2009, 2014 to 2020 and 2023)". */
const RATIO = /, that unit value of Peru times ([\d.]+), the median ratio of [^()]+\([^()]+\)/;
/** How the LPG of the United States to Mexico is estimated and how its part by sea is read, in the note of the flow; two of the page's Notes explain both. */
const US_LPG = [/\. In \d{4}, \d+% of the pair's .+ is the split by mode known(?=;)/, /; this customs tonnage is [\d.]+ times the tonnage that the United States' own volume gives .+ for butanes\)/];
const US_LPG_NOTES = [/^United States to Mexico: /, /^United States to Mexico, mode: /];

/**
 * The notes of the figures of a list of companies: a conversion that several rows share ("converted at 0.0283168 cubic metres per cubic foot") is said once,
 * under the rows, with their names. The rest of a note (what the company states, its financial year, its filing) stays on the row.
 */
export function companyNotes(rows: { name: string; n?: string }[]): { own: string[]; foot: string[] } {
  const cut = rows.map((r) => pieces(r.n ?? ''));
  const at = new Map<string, number[]>();
  cut.forEach((ps, i) => ps.forEach((x) => /^converted at /.test(x.text.trim()) && at.set(pieceKey(x.text), [...(at.get(pieceKey(x.text)) ?? []), i])));
  const shared = (x: Piece) => (at.get(pieceKey(x.text))?.length ?? 0) > 1;
  return {
    own: cut.map((ps) => joined(ps.filter((x) => !shared(x)))),
    foot: [...at].filter(([, l]) => l.length > 1).map(([k, l]) => `${capital(k)}: ${listText(l.map((i) => rows[i].name))}`),
  };
}

/** Notes that end with the same sentence, as one note that says it once: "... In both cases: incomplete declarations by both sides may be the cause; ...". */
export function mergeAlike(notes: string[]): string[] {
  const cut = notes.map((n) => pieces(n));
  const used = new Set<number>();
  const out: string[] = [];
  notes.forEach((n, i) => {
    if (used.has(i)) return;
    const group = [i, ...notes.map((_, j) => j).filter((j) => j > i && !used.has(j) && commonEnd([cut[i], cut[j]]) > 0)];
    const end = group.length > 1 ? commonEnd(group.map((j) => cut[j])) : 0;
    if (!end) {
      out.push(n);
      return;
    }
    for (const j of group) used.add(j);
    const heads = group.map((j) => sentence(joined(cut[j].slice(0, cut[j].length - end))));
    out.push(`${heads.join(' ')} In ${group.length === 2 ? 'both cases' : 'each case'}: ${small(joined(cut[i].slice(cut[i].length - end)))}`);
  });
  return out;
}

/** The rule that several discrepancies end with, inside their brackets ("...: possible misreport, kept as reported: only gross errors ... are corrected ...)"): said by the first. */
function onceReason(list: string[]): string[] {
  const said = new Set<string>();
  return list.map((n) => {
    const m = /: ([^:]+)\)\.?$/.exec(n);
    if (!m || !isSentence(m[1])) return n;
    if (said.has(m[1])) return n.replace(`: ${m[1]})`, ')');
    said.add(m[1]);
    return n;
  });
}

export function commodityNotes(p: NotesInput): PageNotes {
  /** every sentence printed so far, by its key */
  const printed = new Set<string>();
  const say = (text: string) => {
    for (const x of [...pieces(text), ...cutNote(text)]) if (isSentence(x.text)) printed.add(pieceKey(x.text));
    return text;
  };
  const name = (at: number[], lead: string, collapsed: string) => coverText(at.map((i) => p.tables[i].t), lead, collapsed);

  /** the table as the Notes section names it: "exporters", "ferro-silicon importers" */
  const label = (i: number) => tableLabel(p.tables[i].t, p.tables.map((x) => x.t));
  /** "in the table of importers", "in the tables of rapeseed oil producers and rapeseed meal producers, and in the balance" */
  const inTables = (at: number[]) => {
    const rest = at.filter((i) => p.tables[i].t.key !== BALANCE);
    const of = rest.length > 1 ? name(rest, 'in the tables of', 'in the tables of') : rest.length ? `in the table of ${label(rest[0])}` : '';
    return rest.length === at.length ? of : of ? `${of}, and in the balance` : 'in the balance';
  };

  // ---- the tables
  const est = p.tables.map((x) => x.estimate);
  const full = p.tables.map((x) => totalNamed(ownNote(x.data)));
  // the method of an estimate stays whole under its table, but for a sentence that two tables of a source share: it is said once for the three
  const times = new Map<string, number>();
  full.forEach((n, i) => !est[i] && new Set(cutNote(n).map((x) => pieceKey(x.text))).forEach((k) => times.set(k, (times.get(k) ?? 0) + 1)));
  const shares = (x: Piece) => isSentence(x.text) && (times.get(pieceKey(x.text)) ?? 0) > 1;
  const raw = full.map((n, i) => (est[i] ? joined(cutNote(n).filter((x) => !shares(x))) : n));
  const { own, shared } = splitNotes(full.map((n, i) => (est[i] ? joined(cutNote(n).filter(shares)) : n)), { cut: cutNote, skip: (x) => MARKETING_YEARS.test(x) });
  const firstUsda = p.tables.findIndex((x) => x.data.s === 'usda-psd');
  const lead = p.tables.map(() => [] as string[]);
  const toNotes: { at: number[]; text: string }[] = [];
  const put = (at: number[], ps: Piece[]) => {
    if (!ps.length) return;
    const text = joined(ps);
    const same = toNotes.find((x) => x.at.join() === at.join());
    if (same) same.text = `${same.text.replace(/\.$/, '')}; ${text}`;
    else toNotes.push({ at, text });
  };
  for (const s of shared) {
    const ps = pieces(s.text);
    const about = ps.filter((x) => /estimat|^ranking of /i.test(x.text));
    if (about.length) {
      const text = joined(about);
      // a share of the tonnage names its year with its tables
      const dated = /\d/.test(text) && !/\b(?:19|20)\d\d\b/.test(text) ? ` (${p.tables[s.at[0]].data.y})` : '';
      lead[s.at[0]].push(`Here and ${inTables(s.at.slice(1))}${dated}: ${small(text)}`);
      say(text);
    }
    put(s.at, ps.filter((x) => !about.includes(x)));
  }
  const series = seriesNotes(p.tables);
  const tables: Record<string, TableNotes> = {};
  // the sentences of the methods of the atlas's own tables, with the table that prints them
  const method = new Map<string, number>();
  const known = (x: Piece) => isSentence(x.text) && method.has(pieceKey(x.text));
  p.tables.forEach(({ t, data }, i) => {
    let n = est[i] ? raw[i] : own[i];
    const ps = cutNote(n);
    // the first piece of a published table says what it counts: it stays
    const from = ps.slice(est[i] ? 0 : 1).find(known);
    if (from) {
      const kept = ps.filter((x, j) => !known(x) || (!est[i] && j === 0));
      const left = kept.some((x) => isSentence(x.text)) ? joined(kept) : '';
      n = `${left ? `${sentence(left)} The rest of the note` : 'The note'} is under the table of ${label(method.get(pieceKey(from.text))!)}.`;
    }
    if (est[i]) for (const x of ps) if (isSentence(x.text) && !known(x)) method.set(pieceKey(x.text), i);
    tables[t.key] = { n: lead[i].reduce((a, x) => (a ? `${sentence(a)} ${x}` : x), n), caveat: data.caveat ?? '', series: series.own[i], marketing: i === firstUsda };
  });
  // a warning that two tables share stands under the first one, for both
  p.tables.forEach(({ t, data }, i) => {
    if (!data.caveat || !tables[t.key].caveat) return;
    const at = p.tables.flatMap((x, j) => (j >= i && x.data.caveat === data.caveat ? [j] : []));
    if (at.length < 2) return;
    tables[t.key].caveat = `${capital(listText(at.map((j) => p.tables[j].t.title)))}: ${small(data.caveat)}`;
    for (const j of at.slice(1)) tables[p.tables[j].t.key].caveat = '';
  });
  // and a rule that ends two warnings stands in the first one
  const warned = new Set<string>();
  for (const { t } of p.tables) {
    const ps = cutNote(tables[t.key].caveat);
    const kept = ps.filter((x) => !(isSentence(x.text) && warned.has(warningKey(x.text))));
    if (kept.length < ps.length) tables[t.key].caveat = kept.length ? sentence(joined(kept)) : '';
    for (const x of ps) warned.add(warningKey(x.text));
  }

  // ---- the notes of the page, first what they share with a warning under a table: the note is printed there
  let notes = [...p.notes];
  for (const { t } of p.tables) {
    const cv = tables[t.key].caveat;
    if (!cv) continue;
    const cvPieces = pieces(cv);
    const keys = cvPieces.map((x) => pieceKey(x.text));
    notes = notes.filter((n) => {
      const ps = pieces(n);
      const has = (x: Piece) => keys.includes(pieceKey(x.text));
      if (ps.every((x) => has(x) || !isSentence(x.text))) return false; // the whole note stands under the table
      let end = 0;
      while (end < ps.length - 1 && has(ps[ps.length - 1 - end])) end++;
      if (!ps.slice(ps.length - end).some((x) => isSentence(x.text)) || ps.slice(0, ps.length - end).some(has)) return true;
      const tail = ps.slice(ps.length - end);
      const at = keys.indexOf(pieceKey(tail[0].text));
      const rest = joined([...cvPieces.slice(0, at), ...cvPieces.slice(at + end).map((x, i) => (i === 0 ? { ...x, sep: '. ' } : x))]);
      tables[t.key].caveat = `${sentence(rest)} ${sentence(joined(ps.slice(0, ps.length - end)))} In both cases: ${small(joined(tail))}`;
      return false;
    });
  }
  for (const { t } of p.tables) {
    say(tables[t.key].n);
    say(tables[t.key].caveat);
  }
  for (const x of toNotes) say(x.text);
  // out of its table, a rule names what it is about
  for (const x of toNotes)
    x.text = x.text
      .replace(/\bshares are computed on the sum(?=;|$)/, "shares are computed on the sum of the source's lines, not on its rounded world total")
      .replace(/\ba unit it lists as operating\b/, 'a unit that GEM lists as operating');
  const without = (text: string, skip?: (piece: string) => boolean) =>
    splitNotes([text], { cut: cutNote, skip: (x) => (isSentence(x) && printed.has(pieceKey(x))) || !!skip?.(x) }).own[0];

  // ---- the key figures: what the tables and the lanes do not say; a sentence that a note of the page holds stands there
  const tableOf = p.figures.map((f) => p.tables.find((x) => x.t.key === f.key));
  const inNotes = (x: string) => isSentence(x) && p.notes.some((t) => t.includes(x));
  const besides = p.figures.map((f, i) => {
    const table = tableOf[i] ? `${ownNote(tableOf[i].data)} · ${tableOf[i].data.caveat ?? ''}` : '';
    return without(f.note ?? '', (x) => (p.lanes && (LANES_SAY.test(x) || (!p.lanesPast && LANES_SAY_LATEST.test(x)))) || (firstUsda >= 0 && MARKETING_YEARS.test(x)) || inTable(x, table) !== null);
  });
  // the note of the figure in brackets says so, but for a conversion, which names itself
  const brackets = p.figures.map((f) => without(f.alt ?? '', inNotes).replace(/^(?!Atlas conversion|$)/, 'in brackets: '));
  const figs = splitNotes(besides.map((n, i) => [without(n, inNotes), brackets[i]].filter(Boolean).join(' · ')), { cut: cutNote });
  // an amount whose note names no year has the year of its tile beside the name of the figure
  const figureName = (at: number[], text: string) => {
    const years = /\d (?:Mt|kt)\b/.test(text) && !/\b(?:19|20)\d\d\b/.test(text) ? [...new Set(at.flatMap((i) => (p.figures[i].y == null ? [] : [String(p.figures[i].y)])))] : [];
    return `${listText(at.map((i) => p.figures[i].label))}${years.length ? `, ${listText(years)}` : ''}`;
  };
  // a figure whose note stands with its table counts the same; one of another source has there the text that compares the two
  const byTable = p.figures.map((f, i) => (f.note && !besides[i] ? tableOf[i] : undefined));
  const same = p.figures.map((f, i) => !!byTable[i] && (!f.s || f.s === byTable[i]!.data.s));
  const counts = (at: number[]) => `counted as in the table${at.length > 1 ? 's' : ''} of ${listText(at.map((i) => tableLabel(byTable[i]!.t)))}`;
  const alike = p.figures.flatMap((_, i) => (same[i] && !figs.own[i] ? [i] : []));
  const figures = p.figures.flatMap((f, i) => {
    if (alike.includes(i)) return i === alike[0] ? [{ label: listText(alike.map((j) => p.figures[j].label)), text: counts(alike) }] : [];
    const text = [same[i] ? counts([i]) : byTable[i] ? `the note is under the table of ${tableLabel(byTable[i]!.t)}` : '', figs.own[i]].filter(Boolean).join(' · ');
    return text ? [{ label: figureName([i], figs.own[i]), text }] : [];
  });
  for (const s of figs.shared) figures.push({ label: figureName(s.at, s.text), text: s.text });
  for (const f of figures) say(f.text);

  // ---- the gaps in the customs record, then the flows
  for (const g of p.gaps) say(g);
  const inGap = p.flows.map((f) => !!f.caveat && p.gaps.some((g) => g.includes(f.caveat!)));
  // the rule of an estimate that stands whole under a table (the price of a precious metal) or in the Notes (Chile's copper concentrate, the LPG of the United
  // States to Mexico): a row keeps its own figures, and one line under the list says the rule and where it is
  const rules: { words: string[]; text: string }[] = [];
  const priced = (m: RegExpExecArray) => raw.findIndex((n, i) => est[i] && n.includes(m[0]));
  const price = p.flows.map((f) => PRICE.exec(f.est ?? '')).find((m) => m && priced(m) >= 0);
  if (price) rules.push({ words: [price[0]], text: `the declared value divided by the average price of ${price[1]}, given under the table of ${label(priced(price))}` });
  const ratio = p.flows.map((f) => RATIO.exec(f.est ?? '')).find((m) => m && p.notes.some((n) => n.includes(`Peru's unit value times ${m[1]}, the median ratio of`)));
  if (ratio) rules.push({ words: [ratio[0]], text: `divided by that unit value of Peru times ${ratio[1]}, a rule that the Notes explain` });
  const lpg = p.flows.map((f) => US_LPG.flatMap((r) => r.exec(f.est ?? '')?.[0] ?? [])).find((m) => m.length === US_LPG.length);
  if (lpg && US_LPG_NOTES.every((r) => p.notes.some((n) => r.test(n)))) rules.push({ words: lpg, text: 'the Notes explain this estimate and its part by sea' });
  const followsRule = (t: string | undefined, r: { words: string[] }) => !!t && r.words.every((w) => t.includes(w));
  const ruled = rules.map((r) => ({ at: p.flows.flatMap((f, i) => (followsRule(f.est, r) ? [i] : [])), text: r.text }));
  const estOf = (t?: string) => {
    const of = rules.filter((r) => followsRule(t, r)).flatMap((r) => r.words);
    return of.length ? of.reduce((a, w) => a.replace(w, ''), t!).replace(/^Atlas estimate: fine-metal equivalent, /, '') : t;
  };
  const skip = (x: string) => isSentence(x) && printed.has(pieceKey(x));
  const cv = splitNotes(p.flows.map((f, i) => (inGap[i] ? '' : f.caveat)), { skip });
  const es = splitNotes(p.flows.map((f) => estOf(f.est)), { skip });
  const onScreen = Math.min(p.flowsShown, p.flows.length);
  const rows = (at: number[]) => (at.length > 1 && at.length === onScreen ? 'Each row' : `${at.length > 1 ? 'Rows' : 'Row'} ${listText(at.map((i) => String(i + 1)))}`);
  const foot: { at: number[]; text: string }[] = [];
  for (const s of [...ruled, ...cv.shared, ...es.shared]) {
    const same = foot.find((x) => x.at.join() === s.at.join());
    if (same) same.text = joined([...pieces(same.text), ...pieces(s.text).map((x, i) => (i ? x : { ...x, sep: /^[a-z]/.test(x.text) ? '; ' : '. ' }))]);
    else foot.push({ ...s });
  }
  const flows = p.flows.map((_, i) => ({ caveat: cv.own[i], est: es.own[i] }));
  const gapRows = inGap.flatMap((x, i) => (x ? [i] : []));
  // the notes under the list name the rows that are on screen
  const under = [{ at: gapRows, text: `the note is under "${GAP_TITLE}" above` }, ...foot].map((s) => ({ ...s, at: s.at.filter((i) => i < onScreen) })).filter((s) => s.at.length);
  const flowsFoot = under.map((s) => `${rows(s.at)}: ${s.text}`);
  for (const s of under) say(s.text);
  for (const f of flows.slice(0, p.flowsShown)) {
    say(f.caveat);
    say(f.est);
  }

  // ---- the Notes section: what is left, notes that end alike as one
  const rest = (list: string[]) =>
    list.flatMap((n) => {
      const t = without(n);
      if (t === n.trim()) return [t];
      return pieces(t).some((x) => isSentence(x.text)) ? [/\.$/.test(n) ? sentence(t) : t] : [];
    });
  // a reason in brackets that a note above gives in full: "(rule 5 of the cleaning rules: ...)"
  const above: string[] = [];
  const lines = mergeAlike(rest(notes)).map((n) => {
    const t = n.replace(/\(([^():]+): ([^()]+)\)/g, (all, head: string, why: string) => (isSentence(why) && above.some((x) => x.includes(why)) ? `(${head})` : all));
    above.push(t);
    return t;
  });
  for (const n of lines) say(n);
  return {
    tables,
    figures,
    flows,
    flowsFoot,
    notes: [...lines, ...toNotes.map((x) => `${name(x.at, 'In the tables of', 'Tables of')}: ${x.text}`), ...series.shared],
    discrepancies: onceReason(rest(p.discrepancies)),
  };
}
