/**
 * What a static page says, and the rule that decides which figures it may print. The pages of the build and the app
 * write a figure with the same functions (`figureText.ts`, `factSource`, `altKpi`, `exportsLabel`); this file adds what
 * only a page needs: the licence rule (`printable`), the description a search engine shows (`metaDescription`), the
 * address of a page (`slug`, `uniqueSlugs`), the link that opens the same page in the app (`hashFor`), the closing line
 * of credits (`dataLine`) and, for a commodity, a passage, a vessel class, a route, an event and a country, the facts of the page, and the three lists of routes, countries and events.
 *
 * Pure: it imports only other pure modules and types, so that a node test loads it as it is
 * (`web/scripts/page-facts.test.mjs`). The app imports three functions of it (`factSource`, `altKpi`, `exportsLabel`):
 * the rest must stay out of its bundle, and the top level of this file holds literals only so that it does.
 */
import type { Alert, Chokepoint, CommodityData, CommodityMeta, CountryMeta, CountryProfile, Fig, FreightEvent, PageRef, ProfileEntry, Ranked, Route, Source, VesselClass } from '../types';
import { routeChipLabels } from './cargoChips.ts';
import { checkedText, EVENT_KIND_LABEL, fmtEventDate } from './eventText.ts';
import { atlasKind, fig as fmtFig, fmt, pct, FAMILY_LABEL, SEGMENT_LABEL, SHARE_LABEL } from './figureText.ts';
import { licenceAllows, licenceShort } from './licence.ts';
import { GROUP_LABEL, LANE_GROUPS } from './laneGroups.ts';
import { isLinkOnly } from './linkOnly.ts';
import { pageTables, type Table } from './commodityTables.ts';
import { figureYear, pageDateText, pageDateToken } from './provenance.ts';

// ---------------------------------------------------------------- the licence rule

/**
 * Registry entries whose licence text states a permission but whose terms no page read supports, or whose terms do not name the
 * way the atlas uses the data. Their figures stay in the app and stay off the static pages (a search engine copies a page; the
 * app is a reading of the data). Each leaves this list by a decision written elsewhere, never because this file is edited.
 */
export const HELD_BACK: readonly string[] = [
  // The registry text is "Public domain (US Government)" with no sentence, address or date read. Leaves when the registry quotes
  // the sentence of the USDA's terms of use with its address and the date it was read.
  'usda-psd',
  // The IMF's special terms for statistical data name a list of datasets that does not include PortWatch; the registry says that
  // applying them to PortWatch is the atlas's reading. Leaves only when the owner decides that these figures may be printed on
  // pages a search engine copies; the credit the registry quotes and the statement that the weekly figures are the atlas's
  // averages then travel with each figure.
  'portwatch',
  // The same terms and the same reason, for the ports database.
  'portwatch-ports',
  // The same terms and the same reason, for the port calls and estimated trade volumes.
  'portwatch-port-traffic',
];

/**
 * The hosts whose pages a static page may quote prose from (an event's text, an alert's banner), with the registry entry whose
 * licence stands beside the words. English Wikipedia: CC BY-SA 4.0, named next to the text. The EIA: US government publications,
 * with the acknowledgment the EIA asks for. The terms of any other host are in no registry entry, so its text is not quoted.
 */
export const EVENT_PROSE_HOSTS: Readonly<Record<string, string>> = {
  'en.wikipedia.org': 'wikipedia',
  'www.eia.gov': 'eia-todayinenergy',
};

export type Registry = Record<string, Source>;

/** True when the figures and sentences of this registry entry may be printed on a page: the entry is there, it is not a publisher the atlas only links to, its licence text states a permission and it is not held back. */
export function printable(source: Source | null | undefined): boolean {
  return !!source && !isLinkOnly(source) && licenceAllows(source.licence) && !HELD_BACK.includes(source.id);
}

export type Reason = 'unknown source' | 'link only' | 'no permission' | 'held back' | 'no year' | 'no value';

/** Why a figure may not be printed, or null when it may: a source in the registry that passes `printable`, a year and a finite value. */
export function printableReason(f: { s: string; y?: number | string | null; v?: number | null }, sources: Registry): Reason | null {
  return sourceReason(f.s, sources) ?? (f.y == null || f.y === '' ? 'no year' : typeof f.v !== 'number' || !Number.isFinite(f.v) ? 'no value' : null);
}

/** Why a registry id may not be printed, or null when it may. */
export function sourceReason(id: string, sources: Registry): Reason | null {
  const s = sources[id];
  if (!s) return 'unknown source';
  if (isLinkOnly(s)) return 'link only';
  if (!licenceAllows(s.licence)) return 'no permission';
  if (HELD_BACK.includes(s.id)) return 'held back';
  return null;
}

/**
 * A sentence that names a source the rule leaves out stays off the page whatever source stands under it: the data quote one
 * source inside the sentences of another (a class's notes quote the Baltic Exchange's standard vessel under a Wikipedia label, the
 * note of a cocoa figure quotes ICCO's). A figure of the atlas that its own note says is converted or estimated from such a source
 * is left out too. The names are those of the registry's entries that fail the rule or are held back; a test reads the registry
 * and lists an entry the pattern does not name. "Baltic" names the Baltic Exchange; the sea of that name ("Baltic Sea") and the region of a
 * generated corridor ("Baltic (loading)", "from Baltic already holds") are not it.
 */
const NAMES_HELD_SOURCE = /\b(Baltic(?!\s+Sea\b|\s*\((?:loading|discharge)\)|\s+already\s+holds)|Wilhelmsen|PortWatch|USDA|ICCO|GIIGNL|World Nuclear|World Steel|worldsteel|World Gold|International Gas Union|Comtrade|Sodir|Cochilco|ICSG|ILZSG|International Copper Study Group|International Lead and Zinc Study Group|SeaRoute|Shanghai Shipping|World Port Index|Alberta Energy Regulator|Panama Canal Authority|Suez Canal Authority|Natural Resources Canada|NRCan|Refinitiv|Vortexa|IMF|International Monetary Fund|PCPS|Office des Changes|OCP S\.A)\b/i;

/** True when the text names a source that the rule leaves out. */
export function namesHeldSource(text: string): boolean {
  return NAMES_HELD_SOURCE.test(text);
}

/** The one sentence a printed note ends with when a clause of it was taken out: a fact about the page, the same on every page. */
export const CLAUSE_TAKEN = 'One clause of this note cites a figure of another publisher and is not reprinted here.';

/** A word before a full stop that does not end a sentence: "i.e.", "e.g.", "incl.", "Dem. Rep. of the Congo", "No. 2". Single letters and initials ("U.S.") are tested apart. */
const ABBREVIATION = /(?:^|[\s(])(?:(?:[A-Za-z]\.)*[A-Za-z]|i\.e|e\.g|incl|excl|approx|vs|No|Nos|Rep|Dem|St|Dr|Mr|Mrs|Ms|Inc|Ltd|Co|Corp|Jr|Sr|Fig)$/;

/**
 * A note in its clauses: each with the separator that follows it in the note ("; ", " · " or, after a full stop, " "; "" for the last). The note is cut at "; ", at " · " (the
 * app joins a figure's note, its conversion's note and its table's warning with it) and after a full stop that ends a sentence (the next word begins with a capital, a digit or a
 * bracket and the word before the stop is not an abbreviation), only outside brackets, so that a decimal ("1.5"), an abbreviation ("i.e.", "U.S.") and a list inside a bracket stay whole.
 */
export function clausesOf(text: string): { text: string; sep: string }[] {
  const cut = (inBrackets: boolean): { text: string; sep: string }[] => {
    const out: { text: string; sep: string }[] = [];
    let depth = 0;
    let from = 0;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (c === '(' || c === '[') depth++;
      else if (c === ')' || c === ']') depth = Math.max(0, depth - 1);
      if (inBrackets && depth > 0) continue;
      let sep = '';
      if (text.startsWith('; ', i)) sep = '; ';
      else if (text.startsWith(' · ', i)) sep = ' · ';
      else if (c === '.' && text[i + 1] === ' ' && /[A-Z0-9("\u201c]/.test(text[i + 2] ?? '') && !ABBREVIATION.test(text.slice(from, i))) {
        out.push({ text: text.slice(from, i + 1), sep: ' ' });
        from = i + 2;
        continue;
      }
      if (sep) {
        out.push({ text: text.slice(from, i), sep });
        from = i + sep.length;
        i = from - 1;
      }
    }
    out.push({ text: text.slice(from), sep: '' });
    return out.filter((x) => x.text.trim());
  };
  // a text with an unclosed bracket is cut as if it had none
  const depthEnd = [...text].reduce((d, c) => (c === '(' || c === '[' ? d + 1 : c === ')' || c === ']' ? Math.max(0, d - 1) : d), 0);
  return cut(depthEnd === 0);
}

/** "FAO flag: X": a bare flag, which means nothing without the list of the flags' meanings. Returns the letter. */
const bareFlag = (clause: string): string | null => /^[A-Za-z]+ flag: ([A-Z])$/.exec(clause.trim())?.[1] ?? null;
/** True when a clause is the list of the flags' meanings and gives this letter's. */
const legendOf = (clause: string, letter: string): boolean => /\bflags?:/i.test(clause) && new RegExp(`(?:^|[ (,;])${letter} [a-z]`).test(clause);

/**
 * What a static page prints of a note or a warning (or of the several texts the application joins under a line): each text without the clauses that name a source the rule
 * leaves out, and without a bare flag ("FAO flag: X") that no clause printed with it explains (the application explains the flags in the commodity's note; a country line
 * does not carry it). The texts that remain are joined as the application joins them. When at least one clause that names such a source was taken out the result ends with
 * `CLAUSE_TAKEN`, once (a flag taken out says nothing of another publisher, and has no sentence of its own); a text that loses nothing is returned as it is, and one that already
 * ends with the sentence keeps it, once. `taken` counts the clauses taken out for naming a source, `flags` the flags taken out; `text` is '' when nothing is left (a note of which every clause was taken out is the sentence alone).
 */
export function reprint(notes: string | string[]): { text: string; taken: number; flags: number } {
  let taken = 0;
  let flags = 0;
  let said = false;
  const kept: string[] = [];
  for (const note of Array.isArray(notes) ? notes : [notes]) {
    if (!note) continue;
    // a text that already ends with the sentence (one page's note was made of texts reprinted before) is read without it
    const plain = note.endsWith(CLAUSE_TAKEN) ? note.slice(0, note.length - CLAUSE_TAKEN.length).trim() : note;
    if (plain !== note) said = true;
    const clauses = clausesOf(plain);
    const keep = clauses.map((c) => !namesHeldSource(c.text));
    taken += keep.filter((k) => !k).length;
    clauses.forEach((c, i) => {
      const letter = bareFlag(c.text);
      if (letter && keep[i] && !clauses.some((o, j) => j !== i && keep[j] && legendOf(o.text, letter))) {
        keep[i] = false;
        flags++;
      }
    });
    if (keep.every(Boolean)) {
      if (plain) kept.push(plain);
      continue;
    }
    let out = '';
    let gap = '';
    // the separator that the last clause kept had after it: ' ' when it ends a sentence with a full stop
    let own = '';
    clauses.forEach((c, i) => {
      if (!keep[i]) {
        // the separator that stood before the next clause is the one this clause had after it
        gap = c.sep;
        return;
      }
      if (out) {
        const before = gap || ' ';
        // a sentence that ended before the clause taken out ends here too
        if (before === ' ' && !/[.!?]$/.test(out)) out += '.';
        // and one that ended with a full stop where a semicolon now follows is joined by the semicolon alone
        else if (before !== ' ' && own === ' ') out = out.replace(/\.$/, '');
        out += before;
      }
      out += c.text;
      gap = c.sep;
      own = c.sep;
    });
    out = out.trim().replace(/\s*[;·]$/, '').trim();
    if (out) kept.push(out);
  }
  const join = (all: string, t: string) => (all ? `${all}${/[.!?]$/.test(all) ? ' ' : '. '}${t}` : t);
  const text = kept.reduce(join, '');
  return { text: taken || said ? join(text, CLAUSE_TAKEN) : text, taken, flags };
}

/** The licence short name beside text adapted from a share-alike source (Wikipedia), read from the registry's text; '' for any other. */
export function shareAlike(id: string, sources: Registry): string {
  const short = licenceShort(sources[id]?.licence);
  return /^CC BY-SA/.test(short) ? short : '';
}

/**
 * The credit of a quoted prose page: the registry entry of its host (`EVENT_PROSE_HOSTS`) and, for a share-alike source, the
 * licence short name. Null when the address is not on a host the atlas quotes or the entry does not pass `printable`.
 */
export function proseCredit(url: string | null | undefined, sources: Registry): { s: string; credit: string } | null {
  let host = '';
  try {
    host = new URL(url ?? '').hostname;
  } catch {
    return null;
  }
  const id = EVENT_PROSE_HOSTS[host];
  if (!id || sourceReason(id, sources)) return null;
  const sa = shareAlike(id, sources);
  return { s: id, credit: `${sources[id].publisher}${sa ? ` · ${sa}` : ''}` };
}

// ---------------------------------------------------------------- what the app prints too

/**
 * The short name of a source whose registry publisher is a sentence, which would make a key figure taller than its neighbours: the tables print it too
 * (`shortSource` of components/ui.tsx reads this map), and the long text stays the title of the line.
 */
export const SOURCE_SHORT_NAME: Record<string, string> = {
  'wikipedia-reserves-oil': 'Wikipedia (OPEC figures)',
  'wikipedia-reserves-gas': 'Wikipedia (EIA figures)',
};

/** The line `publisher · year` under a figure: the app's key figure and the static page print this one string. */
export function factSource(f: { s: string; y: number | string }, sources: Record<string, { publisher?: string }>): string {
  return `${SOURCE_SHORT_NAME[f.s] ?? sources[f.s]?.publisher ?? f.s} · ${f.y}`;
}

/** "World exports (concentrate, gross wt)" when the figure counts ore or concentrate rather than metal. */
export function exportsLabel(f: Fig, tbl?: Ranked): string {
  const n = `${f.n ?? ''} ${tbl?.n ?? ''}`;
  const parts: string[] = [];
  if (/concentrate/i.test(n)) parts.push('concentrate');
  else if (/\bores?\b/i.test(n)) parts.push('ore');
  if (/gross weight/i.test(n)) parts.push('gross wt');
  return parts.length ? `World exports (${parts.join(', ')})` : 'World exports';
}

/**
 * Value, source line and note of a KPI. The second unit of an Atlas conversion goes in brackets, its factor after the source's own note.
 * An estimated figure (`est`) is printed to two significant digits and says "Atlas estimate"; a figure the atlas only converted
 * (source `atlas`, no `est`) is printed as the file gives it and says "Atlas conversion".
 */
export function altKpi(f: Fig): { value?: string; sub?: string; note?: string } {
  const kind = atlasKind(f);
  const g = kind === 'est' ? { ...f, est: true } : f;
  const sub = kind ? `${kind === 'est' ? 'Atlas estimate' : 'Atlas conversion'} · ${f.y}` : undefined;
  // the History year can replace the seaborne figure by another year's: the conversion belongs to the latest year only
  if (!f.alt || String(f.alt.y) !== String(f.y)) return { value: kind === 'est' ? fmtFig(g) : undefined, sub, note: f.n };
  // no break inside a figure: a narrow card wraps before the bracket, not inside "3,140 Mt LNG"
  const nb = (t: string) => t.replace(/ /g, '\u00a0');
  return { value: `${nb(fmtFig(g))} (${nb(`${fmt(f.alt.v)} ${f.alt.u}`)})`, sub, note: f.n ? `${f.n} · ${f.alt.n}` : f.alt.n };
}

// ---------------------------------------------------------------- the description a search engine shows

const META_MIN = 50;
const META_MAX = 200;
/** A name longer than this gives no description: the page is not written (the fixed words of the last candidate need room). */
const META_NAME_MAX = 80;

export type MetaKind = 'commodity' | 'passage' | 'vessel' | 'route' | 'event' | 'country';

export interface MetaParts {
  /** the page's name, as its heading prints it */
  name: string;
  /** the label the page prints with the name: the family of a commodity, the kind of a passage, the segment of a vessel class, the kind of a route ("Atlas corridor, Dry bulk") or of an event ("Conflict"), the region of a country */
  label: string;
  /** the page's own words: the blurb of a commodity, the summary of a passage or an event, the sentence a route's fields make (a vessel class's are not used) */
  text?: string | null;
  /** the blocks the page has, in the words their headings use ("world production", "published flows") */
  blocks?: string[];
  /** true when the page prints at least one figure with its source and year: only then do the words say "with sources and years" (a commodity, a passage and a vessel class say it; the other kinds decide by their blocks) */
  figures?: boolean;
  /** true when the page links to related pages: a page with no figure says so */
  related?: boolean;
  /** an event: true when the page prints the date the text was checked, the only case in which its description says so (default true) */
  checked?: boolean;
}

/** "a, b and c". */
function listWords(xs: string[]): string {
  return xs.length > 1 ? `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}` : (xs[0] ?? '');
}

/**
 * The first full sentence of a text, with its closing mark, or null when the text holds no sentence end. A full stop after a
 * single capital letter or an abbreviation ("U.S.", "St.", "e.g.") does not end a sentence.
 */
export function firstSentence(text: string): string | null {
  const t = text.trim();
  const re = /[.!?]+["')\]]*(?=\s+["'(\[]?[A-Z0-9])|[.!?]+["')\]]*$/g;
  for (const m of t.matchAll(re)) {
    const before = t.slice(0, m.index);
    if (m[0].startsWith('.') && /(?:^|[\s(])(?:[A-Z]|U\.S|U\.K|e\.g|i\.e|etc|vs|approx|Dr|Mr|Mrs|Ms|Inc|Ltd|Co|Corp)$/.test(before)) continue;
    return t.slice(0, m.index! + m[0].length);
  }
  return null;
}

/**
 * The description of a page (the meta description and the Open Graph description), from an ordered list of candidates built from
 * fields: the first that is 50 to 200 characters wins. No candidate is cut inside a sentence, and a sentence that holds a digit is
 * not used (a number must not be printed without its source on the same page). The last candidate of each kind is made of labels
 * the page prints and is within the bounds for any name up to 80 characters; a longer name gives null.
 */
export function metaDescription(kind: MetaKind, p: MetaParts): string | null {
  const name = p.name.trim();
  if (!name || name.length > META_NAME_MAX) return null;
  const s = p.text ? firstSentence(p.text) : null;
  const first = s && !/\d/.test(s) ? s : null;
  // the last candidates are made of the labels the page prints: with every block it has, then with fewer (so that a long list never pushes a long name past the bound), then with the one the kind always has
  const labels = (head: string, tail: string, words: string[]) => {
    const out: string[] = [];
    for (let k = words.length; k >= 1; k--) out.push(`${head}${listWords(words.slice(0, k))}${tail}`);
    return out;
  };
  const cands: string[] = [];
  // a page that prints no figure does not say it holds sources and years: it says what it holds (its summary and its links)
  const figures = p.figures ?? true;
  if (kind === 'commodity') {
    if (first) cands.push(`${name}: ${first}`, `${name}, ${p.label}: ${first}`);
    if (figures) cands.push(...labels(`${name}: ${p.label} commodity; `, ' with sources and years.', p.blocks?.length ? p.blocks : ['key figures']), `${name}: ${p.label} commodity; key figures with sources and years.`);
    else cands.push(`${name}: ${p.label} commodity; summary${p.related ? ' and related passages and vessel classes' : ''}.`);
  } else if (kind === 'passage') {
    if (first) cands.push(`${name}: ${p.label}. ${first}`);
    if (figures) cands.push(...labels(`${name}: ${p.label}; `, ' with sources and years.', p.blocks?.length ? p.blocks : ['published flows']));
    else cands.push(`${name}: ${p.label}; summary${p.related ? ' and related events and commodities' : ''}.`);
  } else if (kind === 'route') {
    // the sentence the route's own fields make, else labels; "corridor figures" in the blocks says the page prints shares or volumes with their sources
    if (first) cands.push(`${name}: ${first}`);
    // a route whose ends have no port is given by its regions: the words say ports only when the page prints some
    const head = `${name}: ${p.label}; ${p.blocks?.includes('ports') ? 'regions, ports' : 'regions'}, vessel class and cargoes`;
    if (p.blocks?.includes('corridor figures')) cands.push(`${head}; corridor figures with sources and years.`);
    cands.push(`${head}.`);
  } else if (kind === 'event') {
    if (first) cands.push(`${name}: ${first}`);
    cands.push(...labels(`${name}: ${p.label} event; `, (p.checked ?? true) ? ' with its source and the date it was checked.' : ' with a link to its source.', p.blocks?.length ? p.blocks : ['what happened']));
  } else if (kind === 'country') {
    // a country has no sentence of its own: its lines are the page, and the words say which blocks it holds and in whose order
    const head = `${name}: ${p.label ? `${p.label}; ` : ''}lines of `;
    const words = p.blocks?.length ? p.blocks : ['exports'];
    cands.push(...labels(head, ', figures with sources and years, in the order of the atlas\'s country page.', words), ...labels(head, ', figures with sources and years.', words));
  } else {
    // the words of a class's band are quotations with figures and a missing-page statement: only the labels of the page make its description
    const words = p.blocks?.length ? p.blocks : ['size band', 'constraints and routes'];
    if (figures) cands.push(...labels(`${name}: Vessel class, ${p.label}; `, '.', words), ...labels(`${name}: Vessel class, ${p.label}; `, ' with sources and years.', words));
    else cands.push(`${name}: Vessel class, ${p.label}; summary${p.related ? ' and routes' : ''}.`);
  }
  return cands.find((c) => c.length >= META_MIN && c.length <= META_MAX) ?? null;
}

/** The title of a page: its name and the site's (the site name is the `og:site_name` of the document, read by the generator). */
export function pageTitle(name: string, siteName: string): string {
  return `${name} · ${siteName}`;
}

// ---------------------------------------------------------------- addresses

/** A text as an address segment: lower case, accents folded, every run of characters outside a-z and 0-9 one hyphen, none at either end ("C10_14" gives "c10-14"). */
export function slug(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

/**
 * One address segment per item, all different. The first choice is the id's own slug (or the name's with `first: 'name'`); the items
 * that collapse onto one segment move to the other of the two, then to the code's, then take a number. Same items, same segments.
 */
export function uniqueSlugs(items: { id: string; name?: string; code?: string }[], opts: { first?: 'id' | 'name' } = {}): Map<string, string> {
  const order = opts.first === 'name' ? (i: { id: string; name?: string; code?: string }) => [i.name, i.id, i.code] : (i: { id: string; name?: string; code?: string }) => [i.id, i.name, i.code];
  const chain = items.map((i) => order(i).map((t) => slug(t ?? '')).filter((t, k, a) => t && a.indexOf(t) === k));
  const at = items.map(() => 0);
  const seg = (i: number) => chain[i][Math.min(at[i], chain[i].length - 1)] ?? '';
  for (let round = 0; round <= 3; round++) {
    const by = new Map<string, number[]>();
    items.forEach((_, i) => by.set(seg(i), [...(by.get(seg(i)) ?? []), i]));
    let moved = false;
    for (const group of by.values())
      if (group.length > 1)
        for (const i of group)
          if (at[i] < chain[i].length - 1) {
            at[i]++;
            moved = true;
          }
    if (!moved) break;
  }
  const out = new Map<string, string>();
  const taken = new Set<string>();
  items.forEach((it, i) => {
    let s = seg(i) || slug(it.id) || 'page';
    for (let n = 2; taken.has(s); n++) s = `${seg(i) || 'page'}-${n}`;
    taken.add(s);
    out.set(it.id, s);
  });
  return out;
}

export type PageKind = 'commodity' | 'chokepoint' | 'vessel' | 'route' | 'event' | 'country';

/** The hash the app writes for a page, so that a link into the app opens the same page. */
export function hashFor(kind: PageKind, id: string): string {
  switch (kind) {
    case 'commodity':
      return `#c=${id}&sel=commodity:${id}`;
    case 'vessel':
      return `#f=freight&sel=vessel:${id}`;
    case 'route':
      return `#f=freight&sel=route:${id}`;
    default:
      return `#sel=${kind}:${id}`;
  }
}

// ---------------------------------------------------------------- the closing line

/**
 * The closing line of credits: "Data: U.S. Energy Information Administration (Public domain); CEPII (Etalab Open Licence 2.0)": the publisher and the licence short name of every source of the
 * page's figures, in the order of first use; nothing for a page with no source. A source whose entry carries a `cite` (the citation its publisher's terms ask for) is credited by it, in place of
 * the publisher and the licence. A credit is an item of the list when it is "publisher (licence)" or a citation that neither ends with a full stop nor begins with "Source:" (CEPII's); a citation
 * that is a sentence of its own (it ends with a full stop, as the FAO's, or begins with "Source:", as the EIA's) is printed after the list, word for word, as a sentence ending with one full stop,
 * in the order of first use: "Data: CEPII (Etalab Open Licence 2.0); U.S. Geological Survey (Public domain). FAO. 2025. FAOSTAT: Crops and livestock products. Accessed on 22 November 2026. https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0.".
 * A page whose credits are all sentences prints them without the label ("Source: U.S. Energy Information Administration (Mar 2026)."): "Data:" introduces the list only.
 */
export function dataLine(sourceIds: string[], sources: Registry): string {
  const items: string[] = [];
  const sentences: string[] = [];
  for (const id of sourceIds) {
    const s = sources[id];
    const c = s?.cite?.trim();
    if (!c) {
      const p = `${s?.publisher ?? id}${s ? ` (${licenceShort(s.licence)})` : ''}`;
      if (!items.includes(p)) items.push(p);
    } else if (c.endsWith('.') || c.startsWith('Source:')) {
      const t = c.endsWith('.') ? c : `${c}.`;
      if (!sentences.includes(t)) sentences.push(t);
    } else if (!items.includes(c)) items.push(c);
  }
  const list = items.length ? `Data: ${items.join('; ')}${sentences.length ? '.' : ''}` : '';
  return [list, ...sentences].filter(Boolean).join(' ');
}

// ---------------------------------------------------------------- the facts of a page

/** The source and year a row rests on: what the test checks against the registry and the data. */
export interface Ref {
  s: string;
  y?: number | string;
}

export interface FactRow {
  label: string;
  /** the text of the figure, made by `fig()` (`altKpi` for a key figure of a commodity), or the prose */
  value: string;
  /** the line under it: `publisher · year` from `factSource()`, the pages of a block of sentences, the credit of a quotation */
  source: string;
  note?: string;
  /** where the row was read from: `commodity:crude-oil:summary.production` */
  fact: string;
  /** tile: a key figure; row: a row of a ranked table or of a country's list; fig: a published figure; range, text: a size band, a sentence */
  kind: 'tile' | 'row' | 'fig' | 'range' | 'text';
  /** the page the label is a link to, when that page exists in the run (a country's line names a commodity) */
  to?: { kind: PageKind; id: string };
  /** the words of `value` that link to the page of the same thing in the application (the address the page's own "Open on the map" link has) */
  inApp?: string;
  /** the figure as printed (kinds tile, row, fig) */
  fig?: Fig;
  refs: Ref[];
}

export interface FactBlock {
  heading: string;
  rows: FactRow[];
}

export interface FactLink {
  kind: PageKind;
  id: string;
  name: string;
  /** the heading of the run of links this one belongs to, when it is not the one of its kind ("Cargoes", not "Commodities") */
  group?: string;
}

/** A figure or a block the rule left out: `what` is its path, `why` the reason, `s` the source, `n` how many figures. */
export interface Left {
  what: string;
  why: string;
  s?: string;
  n: number;
  /** the kind of page and of block, for the table of what the pages lose */
  kind: 'commodity' | 'passage' | 'vessel' | 'route' | 'event' | 'country';
}

export interface PageFacts {
  /** the name, as the heading prints it */
  title: string;
  kicker: string;
  /** the page's own words, printed under the heading */
  description: string;
  /** the line under the description when its words rest on pages (a passage's summary): the application's own "Sources: ..." line, from `pagesLine` */
  descriptionSource?: string;
  /** the meta and Open Graph description */
  meta: string;
  blocks: FactBlock[];
  links: FactLink[];
  hash: string;
  /** the registry ids of the figures and sentences printed, in the order of first use */
  sources: string[];
  left: Left[];
  /** where the words of the page come from, as outside addresses (an event's source and its `also` links) */
  sourceLinks?: { label: string; url: string }[];
}

/** The lists the facts of a page link to; each is read from the data files the generator already loads. */
export interface Catalog {
  countries?: { c: string; name: string }[];
  commodities?: { id: string; name: string }[];
  chokepoints?: Chokepoint[];
  vessels?: VesselClass[];
  routes?: { id: string; name: string; benchmark?: boolean }[];
  events?: Pick<FreightEvent, 'id' | 'title' | 'chokepoints'>[];
}

/** What the facts of a route or an event read besides the item itself: the registry and the lists the page links to. */
export interface PageCtx {
  sources: Registry;
  cat?: Catalog;
}

/** The name of a route page: a benchmark's code and its name ("C3 · Tubarao – Qingdao"), the name of any other route. */
export const routeTitle = (r: { id: string; name: string; benchmark?: boolean }): string => (r.benchmark ? `${r.id} · ${r.name}` : r.name);

type Kind = Left['kind'];

class Page {
  blocks: FactBlock[] = [];
  left: Left[] = [];
  refs: Ref[] = [];
  kind: Kind;
  sources: Registry;
  constructor(kind: Kind, sources: Registry) {
    this.kind = kind;
    this.sources = sources;
  }
  /** a row that passes the rule, or a note of what was left out */
  add(heading: string, row: FactRow): void {
    let b = this.blocks.find((x) => x.heading === heading);
    if (!b) this.blocks.push((b = { heading, rows: [] }));
    b.rows.push(row);
    this.refs.push(...row.refs);
  }
  skip(what: string, why: string, s?: string, n = 1): void {
    this.left.push({ what, why, s, n, kind: this.kind });
  }
  /**
   * A figure: printed when the rule passes, else left out. A figure of the atlas whose basis (its note, or its table's) names a source
   * the rule leaves out is left out; the clauses of its note that name such a source are not printed (`reprint`: the figure stays with the rest of its note).
   */
  fig(heading: string, row: Omit<FactRow, 'refs'>, f: Fig, s = f.s, basis = f.n): void {
    const why = printableReason({ ...f, s }, this.sources) ?? (s === 'atlas' && basis && namesHeldSource(basis) ? 'derived from a source the rule leaves out' : null);
    if (why) {
      this.skip(row.fact, why, s);
      return;
    }
    if (row.note) {
      row = { ...row, note: withoutPointer(row.note) };
      const r = reprint(row.note!);
      if (r.taken || r.flags) {
        if (r.taken) this.skip(`${row.fact}:note`, 'note names a source the rule leaves out', s, 0);
        if (r.flags) this.skip(`${row.fact}:flag`, 'flag without its meaning on the page', s, 0);
        row = { ...row, note: r.text || undefined };
      }
    }
    this.add(heading, { ...row, fig: f, refs: [{ s, y: f.y }] });
  }
  ids(): string[] {
    return [...new Set(this.refs.map((r) => r.s))];
  }
}

const monthYear = (iso: string): string => {
  const m = /^(\d{4})-(\d{2})(?:-\d{2})?$/.exec(iso);
  return m ? new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, 1)).toLocaleString('en-US', { month: 'long', year: 'numeric', timeZone: 'UTC' }) : iso;
};

/** The pages a block of sentences rests on, in the words the app's source line uses: `label · date`, the licence of a share-alike page in brackets. */
function pagesSource(pages: PageRef[], sources: Registry): string {
  return pages
    .map((p) => {
      const sa = shareAlike(p.s, sources);
      return `${p.label ?? sources[p.s]?.publisher ?? p.s} · ${pageDateText(p)}${sa ? ` (${sa})` : ''}`;
    })
    .join(' · ');
}

/** The line the application prints under a block of sentences: "Sources: " (one page: "Source: ") and the pages as `pagesSource` writes them. */
function pagesLine(pages: PageRef[], sources: Registry): string {
  return `${pages.length > 1 ? 'Sources' : 'Source'}: ${pagesSource(pages, sources)}`;
}

/** True for a page that is an article of English Wikipedia: its registry id says so or its address is on that host. */
const isWikipedia = (p: PageRef): boolean => /^wikipedia/.test(p.s) || sourceHost(p.url) === 'en.wikipedia.org';

/** Why a block of sentences may not be printed: it needs at least one page and every page must pass; the text must not name a source the rule leaves out. */
function pagesReason(pages: PageRef[] | undefined, text: string, sources: Registry): { why: string; s?: string } | null {
  if (!pages?.length) return { why: 'no page' };
  for (const p of pages) {
    const why = sourceReason(p.s, sources);
    if (why) return { why, s: p.s };
  }
  if (namesHeldSource(text)) return { why: 'names a source the rule leaves out' };
  return null;
}

const nameOf = (list: { id: string; name: string }[] | undefined, id: string) => list?.find((x) => x.id === id)?.name;

// ---- commodity

/** The note a table of the atlas's own begins with: it says what the atlas did and how. */
const METHOD_NOTE = /^Atlas (?:estimate|conversion)\b/i;

/** The note of a table as the app prints it under the table: its warning (`caveat`) is a line of its own there. */
function tableNote(t: Ranked): string | undefined {
  const cv = t.caveat;
  const n = cv && t.n ? t.n.replace(` · ${cv}`, '').replace(cv, '').replace(/ · $/, '') : t.n;
  return n?.trim() || undefined;
}

/**
 * What a page says of a row the atlas estimated or converted: the method, in the row's own note when it begins "Atlas estimate" or "Atlas conversion",
 * else in the table's note when that does (the app prints it under the table); the mark alone when neither does.
 */
function methodNote(row: { n?: string }, table: Ranked, mark: string): string {
  if (row.n && METHOD_NOTE.test(row.n)) return withoutPointer(row.n);
  const n = tableNote(table);
  return n && METHOD_NOTE.test(n) ? withoutPointer(n) : mark;
}

/**
 * The country that the warning of a table is about, by the rule of the lines of the country pages (`caveat_concerns` in pipeline/commodities/build_profiles.py): the one
 * whose name it opens with ("Morocco's sulphur imports of 2024 are probably counted twice"), when the table has no short form of the warning. Undefined for a warning
 * about the whole table.
 */
function caveatCountry(t: Ranked, countries: Catalog['countries']): string | undefined {
  if (!t.caveat || t.caveatShort) return undefined;
  const bare = (x: string) => x.replace(/^The /, '');
  const text = bare(t.caveat);
  const named = (countries ?? []).filter(({ name }) => text.startsWith(bare(name)) && !/^[\p{L}\p{N}]/u.test(text.slice(bare(name).length)));
  return named.sort((a, b) => b.name.length - a.name.length)[0]?.c; // the longest: a text on Guinea-Bissau opens with the name of Guinea too
}

/**
 * The words of the application that point to a place a static page does not have are dropped and the rest of the sentence stands: its Notes section ("see the notes of the page",
 * "(see the notes on the commodity page)"), its lanes ("(see the notes of the lanes)"), its About window ("(method in the About window)") and the note of a table row, which the application shows as a tooltip and the page does not print
 * ("which each row's note gives").
 */
export const withoutPointer = (t: string): string =>
  t
    .replace(/\s*\((?:see the notes(?: of the page| of the lanes| on the commodity page)?|method in the About window)\)/gi, '')
    .replace(/[,;]? see the notes (?:of the page|on the commodity page)(?=[).;,]|$)/gi, '')
    .replace(/, which each row's note gives(?=[ ).;,]|$)/g, '');

/**
 * What the note of a world figure says of a cargo counted twice that the figure holds ("the total holds Morocco's sulphur imports, probably counted twice: ... (CEPII BACI); counted once,
 * ... (UN Comtrade)"): the exports and the seaborne trade of a page both hold it, and a page prints it under the first of its key figures alone.
 */
const HOLDS_TWICE = /(?:^|; )([Tt]he total holds [^;]+, probably counted twice[^;]*; counted once, [^;]+)/g;

const TILES = ['production', 'exports', 'reserves', 'consumption', 'seaborne'] as const;
const TABLES = ['production', 'exports', 'imports'] as const;
/** Rows of a table a page prints: the largest five. */
const TOP_ROWS = 5;
/**
 * The tables of a kind whose rows a page prints: the first, as the app opens it. When the rule leaves that one's source out (GIIGNL's ranking of the LNG exporters), its rows
 * are counted as left out and the main table of the kind stands in its place, under its own title ("Exporters (customs data)").
 */
const printedTables = (ts: Table[], k: string, sources: Registry): Table[] =>
  ts.filter((t, i) => i === 0 || (t.key === k && !!sourceReason(ts[0].data.s, sources)));

/**
 * The facts of a commodity page: the tiles of its summary with the app's labels, and the five largest rows of its production, exports
 * and imports tables (printedTables), each with publisher and year; a warning about one country (`caveatCountry`) stands on the row of that country, or under the
 * rows when none of them is the country's; the passages and vessel classes that carry it, as links. Null when the commodity
 * has no description or its name is too long for a description.
 */
export function commodityFacts(index: CommodityMeta, file: CommodityData | null | undefined, sources: Registry, cat: Catalog = {}): PageFacts | null {
  if (!index.blurb) return null;
  const p = new Page('commodity', sources);
  const d = file ?? undefined;
  const id = index.id;
  if (d?.summary) {
    const labels: Record<(typeof TILES)[number], string> = {
      production: d.kpis?.production ?? 'World production',
      exports: d.kpis?.exports ?? (d.summary.exports ? exportsLabel(d.summary.exports, d.exports) : 'World exports'),
      reserves: d.kpis?.reserves ?? 'World reserves',
      consumption: d.kpis?.consumption ?? 'World consumption',
      seaborne: d.kpis?.seaborne ?? 'Seaborne trade',
    };
    // the sentences of HOLDS_TWICE already printed, without their first letter: it is a capital where the note says nothing else
    const held = new Set<string>();
    for (const k of TILES) {
      const f = d.summary[k];
      if (!f) continue;
      let a = altKpi(f);
      const fact = `commodity:${id}:summary.${k}`;
      // the bracketed value is the atlas's conversion and goes with the note that says so, as in the app; when that note names a source the rule leaves out the value stays out of the page with it
      if (f.alt && String(f.alt.y) === String(f.y)) {
        if (namesHeldSource(f.alt.n)) {
          a = altKpi({ ...f, alt: undefined });
          p.skip(`${fact}.alt`, 'derived from a source the rule leaves out', f.alt.s, 0);
        }
      }
      const note = a.note?.replace(HOLDS_TWICE, (x: string, said: string) => (held.has(said.slice(1)) ? '' : (held.add(said.slice(1)), x))).replace(/^; /, '') || undefined;
      p.fig('Key figures', { label: labels[k], value: a.value ?? fmtFig(f), source: a.sub ?? factSource(f, sources), note, fact, kind: 'tile' }, f);
    }
  }
  if (d) {
    const tables = pageTables(d, id);
    for (const t of TABLES.flatMap((k) => printedTables(tables.kinds[k], k, sources))) {
      const kind = atlasKind(t.data);
      const about = caveatCountry(t.data, cat.countries);
      const top = t.data.rows.slice(0, TOP_ROWS);
      top.forEach((r, i) => {
        const s = r.s ?? t.data.s;
        const fact = `commodity:${id}:${t.key}.rows.${i}`;
        const f: Fig = { v: r.v, u: t.data.u, y: t.data.y, s, ...(kind === 'est' || r.est ? { est: true } : {}) };
        const name = r.name ?? cat.countries?.find((c) => c.c === r.c)?.name ?? r.c;
        const mark = r.est || kind === 'est' ? 'Atlas estimate' : r.conv || kind === 'conv' ? 'Atlas conversion' : undefined;
        // the app's line under a row is its table's: a row the atlas estimated from the table's source says that source, and the method stands beside it
        const lineS = t.data.s;
        const why = lineS !== s ? sourceReason(lineS, sources) : null;
        if (why) {
          p.skip(fact, why, lineS);
          return;
        }
        const before = p.refs.length;
        const note = [mark && methodNote(r, t.data, mark), r.c === about ? t.data.caveat : undefined].filter(Boolean).join(' · ') || undefined;
        p.fig(t.title, { label: name, value: fmtFig(f), source: factSource({ ...f, s: lineS }, sources), note, fact, kind: 'row' }, f, s, t.data.n);
        if (lineS !== s && p.refs.length > before) p.refs.push({ s: lineS, y: t.data.y });
      });
      if (about && !top.some((r) => r.c === about) && p.blocks.some((b) => b.heading === t.title)) {
        const fact = `commodity:${id}:${t.key}.caveat`;
        const said = reprint(withoutPointer(t.data.caveat!));
        const at = { s: t.data.s, y: t.data.y };
        if (said.text) p.add(t.title, { label: '', value: said.text, source: factSource(at, sources), fact, kind: 'text', refs: [at] });
        if (said.taken) p.skip(fact, 'names a source the rule leaves out', t.data.s, 0);
      }
    }
  }
  const links: FactLink[] = [];
  for (const c of cat.chokepoints ?? [])
    if (c.estimates?.some((e) => e.k === id) || c.shares?.some((s) => s.k === id)) links.push({ kind: 'chokepoint', id: c.id, name: c.name });
  for (const v of cat.vessels ?? []) if (v.cargoes.includes(id)) links.push({ kind: 'vessel', id: v.id, name: v.name });
  const tileHas = (k: string) => p.blocks.some((b) => b.rows.some((r) => r.fact.endsWith(`.${k}`)));
  const tableHas = (k: string) => p.blocks.some((b) => b.rows.some((r) => r.fact.startsWith(`commodity:${id}:${k}.rows`)));
  const blocks = [
    ...(tileHas('production') || tableHas('production') ? ['world production'] : []),
    ...(tileHas('exports') || tableHas('exports') ? ['exports'] : []),
    ...(tableHas('imports') ? ['imports'] : []),
    ...(tileHas('reserves') ? ['reserves'] : []),
    ...(tileHas('consumption') ? ['consumption'] : []),
  ];
  const meta = metaDescription('commodity', { name: index.name, label: FAMILY_LABEL[index.family], text: index.blurb, blocks, figures: p.blocks.length > 0, related: links.length > 0 });
  if (!meta) return null;
  return { title: index.name, kicker: `Commodity · ${FAMILY_LABEL[index.family]}`, description: index.blurb, meta, blocks: p.blocks, links, hash: hashFor('commodity', id), sources: p.ids(), left: p.left };
}

// ---- passage

/** The word that stands before the kind of a passage ("Strait chokepoint"). */
const kindLabel = (k: string) => `${k.charAt(0).toUpperCase()}${k.slice(1)} chokepoint`;

/**
 * The facts of a passage page: the banner of an alert that names it, the published flows whose source passes, with their period,
 * and its physical limits when every page they rest on passes; the summary, unless it names a source the rule leaves out; the events and
 * commodities it links. PortWatch's traffic and the atlas's estimates are not printed. Null when the passage has no summary, or its name is
 * too long for a description, or the page would hold no sentence and no figure of its own (links alone do not make a page): `passageWhy` says which.
 */
export function passageFacts(cp: Chokepoint, alerts: Alert[], sources: Registry, cat: Catalog = {}): PageFacts | null {
  if (!cp.summary) return null;
  const { p, summary, summarySource } = passagePage(cp, alerts, sources, cat);
  // links alone do not make a page: with no sentence and no figure of its own the page is not written
  if (!summary && !p.blocks.length) return null;
  const id = cp.id;
  const links: FactLink[] = [];
  const evIds = new Set(cp.events ?? []);
  for (const e of cat.events ?? []) if (evIds.has(e.id) || e.chokepoints?.includes(id)) links.push({ kind: 'event', id: e.id, name: e.title });
  const ks = new Set<string>();
  for (const k of [...(cp.estimates ?? []).map((e) => e.k), ...(cp.shares ?? []).map((s) => s.k)]) {
    const name = nameOf(cat.commodities, k);
    if (name && !ks.has(k)) {
      ks.add(k);
      links.push({ kind: 'commodity', id: k, name });
    }
  }
  const blocks = [...(p.blocks.some((b) => b.heading === 'Active disruption') ? ['active disruption'] : []), ...(p.blocks.some((b) => b.heading === 'Published flows') ? ['published flows'] : []), ...(p.blocks.some((b) => b.heading === 'Physical limits') ? ['physical limits'] : [])];
  const meta = metaDescription('passage', { name: cp.name, label: kindLabel(cp.kind), text: summary || null, blocks, figures: blocks.length > 0, related: links.length > 0 });
  if (!meta) return null;
  return { title: cp.name, kicker: `Chokepoint · ${cp.kind}`, description: summary, ...(summarySource ? { descriptionSource: summarySource } : {}), meta, blocks: p.blocks, links, hash: hashFor('chokepoint', id), sources: p.ids(), left: p.left };
}

/** The blocks of a passage page, its summary as the page prints it ('' when it may not be printed) and the line of the pages the summary rests on. */
function passagePage(cp: Chokepoint, alerts: Alert[], sources: Registry, cat: Catalog): { p: Page; summary: string; summarySource: string } {
  const p = new Page('passage', sources);
  const id = cp.id;
  for (const a of alerts.filter((x) => x.chokepoints.includes(id))) {
    const fact = `alert:${a.id}`;
    const c = proseCredit(a.src, sources);
    if (!c) p.skip(fact, 'prose source not quoted');
    else if (namesHeldSource(`${a.title} ${a.text}`)) p.skip(fact, 'names a source the rule leaves out', c.s);
    else p.add('Active disruption', { label: a.title, value: a.text, source: c.credit, note: `Since ${monthYear(a.since)}`, fact, kind: 'text', refs: [{ s: c.s, y: a.since.slice(0, 4) }] });
  }
  (cp.shares ?? []).forEach((sh, i) => {
    const label = SHARE_LABEL[sh.k] ?? nameOf(cat.commodities, sh.k) ?? sh.k;
    p.fig('Published flows', { label, value: fmtFig(sh.f), source: factSource(sh.f, sources), note: sh.f.n, fact: `chokepoint:${id}:shares.${i}.f`, kind: 'fig' }, sh.f);
  });
  if (cp.limits) {
    const fact = `chokepoint:${id}:limits`;
    const r = pagesReason(cp.limitsSrc, cp.limits, sources);
    if (r) p.skip(fact, r.why, r.s);
    else p.add('Physical limits', { label: 'Limits', value: cp.limits, source: pagesSource(cp.limitsSrc!, sources), fact, kind: 'text', refs: cp.limitsSrc!.map((x) => ({ s: x.s, y: pageDateToken(x) ?? undefined })) });
  }
  // the summary is the atlas's own sentence about the passage, and it rests on the pages `summarySrc` names (the application prints them under it): like every other block of
  // words it is printed only when it names no source the rule leaves out and every page it rests on passes the rule (several summaries say that the passage is one of those
  // counted by IMF PortWatch, with their count). The passage's own `s` is the source of its figures, not the credit of these words: the pages are.
  const why = namesHeldSource(cp.summary) ? { why: 'names a source the rule leaves out', s: undefined } : pagesReason(cp.summarySrc, cp.summary, sources);
  if (why) {
    p.skip(`chokepoint:${id}:summary`, why.why, why.s, 0);
    return { p, summary: '', summarySource: '' };
  }
  const pages = cp.summarySrc!;
  p.refs.push(...pages.map((x) => ({ s: x.s, y: pageDateToken(x) ?? undefined })));
  // text adapted from a Wikipedia article carries its credit and its licence, as an event's does
  const wiki = pages.find(isWikipedia);
  if (wiki) {
    const sa = shareAlike(wiki.s, sources);
    p.add('Source', { label: '', value: `Text adapted from Wikipedia${sa ? ` (${sa})` : ''}`, source: '', fact: `chokepoint:${id}:credit`, kind: 'text', refs: [{ s: wiki.s }] });
  }
  return { p, summary: cp.summary, summarySource: pagesLine(pages, sources) };
}

/**
 * Why a passage has no page when its facts are null, in the build's words: it has no summary, its summary names a source the rule leaves out and
 * no figure or sentence of its own takes its place (`rule`: a page of links alone is not written), or no description fits its name (`bounds`).
 */
export function passageWhy(cp: Chokepoint, alerts: Alert[], sources: Registry, cat: Catalog = {}): { code: 'no-description' | 'rule' | 'bounds'; reason: string } | null {
  if (!cp.summary) return { code: 'no-description', reason: 'it has no summary' };
  const { p, summary } = passagePage(cp, alerts, sources, cat);
  if (!summary && !p.blocks.length) return { code: 'rule', reason: 'its summary names a source the rule leaves out, or rests on a page that does not pass it, and no figure or sentence of its own stands in its place: links alone do not make a page' };
  return passageFacts(cp, alerts, sources, cat) ? null : { code: 'bounds', reason: 'no description of 50 to 200 characters can be made from its name' };
}

// ---- vessel class

/** The sentences of a text in order, each with its closing mark (the rest of a text with no sentence end is the last). */
function sentencesOf(text: string): string[] {
  const out: string[] = [];
  let rest = text.trim();
  while (rest) {
    const t = firstSentence(rest);
    if (!t) {
      out.push(rest);
      break;
    }
    out.push(t);
    rest = rest.slice(t.length).trim();
  }
  return out;
}

/** "Wikipedia" for the article source, the publisher for any other (as the app's vessel page names them). */
const shortSource = (s: string, sources: Registry) => (s === 'wikipedia' ? 'Wikipedia' : (sources[s]?.publisher ?? s));

/**
 * The facts of a vessel class page: its size band and, when its own source passes, its typical size, the assumed laden speed, the
 * fleet, the constraints and the canal limits whose pages pass, the first sentence of its notes and the routes it serves as links.
 * The Baltic Exchange's standard vessel and typical size are left out because their source fails the rule. Null when the class has
 * no description of its own (the first sentence of its size band, else of its notes) or its name is too long for a description.
 */
export function vesselFacts(v: VesselClass, sources: Registry, cat: Catalog = {}): PageFacts | null {
  const p = new Page('vessel', sources);
  const id = v.id;
  const z = v.size;
  const u = z.u === 'teu' ? 'TEU' : z.u;
  const bandSource = z.s ?? v.s;
  const bandYear = z.y ?? z.read;
  // the description: the first sentence of the size band's own words, else of the notes, each only when its source passes
  const sentence = (text: string | undefined) => (text ? firstSentence(text) : null);
  const usable = (s: string, text: string | undefined) => {
    const t = sentence(text);
    return t && !sourceReason(s, sources) && !namesHeldSource(t) ? t : null;
  };
  const fromBand = usable(bandSource, z.n);
  const description = fromBand ?? usable(v.s, v.notes);
  if (!description) return null;
  // the sentences the page prints from the data's own words, to see whether they name Wikipedia (a figure quoted from an article is credited to it)
  const printedWords: string[] = [description];
  const range = z.min > 0 ? `${fmt(z.min)}–${fmt(z.max)} ${u}` : `up to ${fmt(z.max)} ${u}`;
  const rangeSource = `${bandSource === 'atlas' ? 'Atlas convention' : shortSource(bandSource, sources)} · ${figureYear({ y: z.y, read: z.read })}`;
  const sa = (s: string) => (shareAlike(s, sources) ? ` (${shareAlike(s, sources)})` : '');
  // where one end of the band is the atlas's own, the row says which: the page named before it does not give that end
  const ownEnd = z.own ? ` · ${z.own} end: Atlas convention` : '';
  const bandWhy = printableReason({ s: bandSource, y: bandYear, v: z.max }, sources);
  if (bandWhy) p.skip(`vessel:${id}:size`, bandWhy, bandSource);
  else {
    // the note of the band stands under the range, as in the app's "Size band" fold: it says where the limits come from, so a range that is the atlas's convention is never read as the source's.
    // A sentence of it that names a source the rule leaves out (the typical size of the Baltic Exchange's reference ship) is not printed.
    // When the lede is the first sentence of this note, the note is printed from its second sentence on.
    const said = sentencesOf(z.n ?? '').slice(fromBand ? 1 : 0);
    const kept = said.filter((t) => !namesHeldSource(t));
    printedWords.push(...kept);
    if (kept.length < said.length) p.skip(`vessel:${id}:size:note`, 'note names a source the rule leaves out', bandSource, 0);
    p.add('Size', { label: 'Size range', value: range, source: `${rangeSource}${sa(bandSource)}${ownEnd}`, note: kept.join(' ') || undefined, fact: `vessel:${id}:size`, kind: 'range', refs: [{ s: bandSource, y: bandYear }] });
  }
  const typicalS = z.typicalS ?? v.s;
  const typicalWhy = printableReason({ s: typicalS, y: z.typicalY ?? z.typicalRead, v: z.typical }, sources);
  if (typicalWhy) p.skip(`vessel:${id}:size.typical`, typicalWhy, typicalS);
  else p.add('Size', { label: 'Typical size', value: `${fmt(z.typical)} ${u}`, source: `${typicalS === 'atlas' ? 'Atlas convention' : shortSource(typicalS, sources)} · ${figureYear({ y: z.typicalY, read: z.typicalRead })}${sa(typicalS)}`, fact: `vessel:${id}:size.typical`, kind: 'range', refs: [{ s: typicalS, y: z.typicalY ?? z.typicalRead }] });
  // the standard vessel of a class is not printed; the rule leaves it out when its source fails (the Baltic Exchange's)
  const stdWhy = v.std ? sourceReason(v.std.s, sources) : null;
  if (v.std && stdWhy) p.skip(`vessel:${id}:std`, stdWhy, v.std.s);
  if (v.speed) p.fig('Size', { label: 'Assumed laden service speed', value: fmtFig(v.speed), source: `Atlas assumption · ${v.speed.y}`, note: v.speed.n, fact: `vessel:${id}:speed`, kind: 'fig' }, v.speed);
  if (v.fleet) p.fig('Size', { label: 'Fleet', value: fmtFig(v.fleet), source: factSource(v.fleet, sources), note: v.fleet.n, fact: `vessel:${id}:fleet`, kind: 'fig' }, v.fleet);
  if (v.constraints.length) {
    const r = pagesReason(v.constraintsSrc, v.constraints.join(' '), sources);
    if (r) p.skip(`vessel:${id}:constraints`, r.why, r.s, v.constraints.length);
    else
      v.constraints.forEach((c, i) =>
        p.add('Constraints', { label: '', value: c, source: pagesSource(v.constraintsSrc!, sources), fact: `vessel:${id}:constraints.${i}`, kind: 'text', refs: v.constraintsSrc!.map((x) => ({ s: x.s, y: pageDateToken(x) ?? undefined })) }),
      );
  }
  for (const [k, label] of [['suez', 'Suez'], ['panama', 'Panama']] as const) {
    const pages = v.canalsSrc?.[k];
    const r = pagesReason(pages, v.canals[k], sources);
    if (r) p.skip(`vessel:${id}:canals.${k}`, r.why, r.s);
    else p.add('Canals', { label, value: v.canals[k], source: pagesSource(pages!, sources), fact: `vessel:${id}:canals.${k}`, kind: 'text', refs: pages!.map((x) => ({ s: x.s, y: pageDateToken(x) ?? undefined })) });
  }
  // the first sentence of the notes, when it is not the description already printed
  const noteSentence = sentence(v.notes);
  if (noteSentence && noteSentence !== description) {
    const why = sourceReason(v.s, sources) ?? (namesHeldSource(noteSentence) ? 'names a source the rule leaves out' : null);
    if (why) p.skip(`vessel:${id}:notes`, why, v.s);
    else {
      p.add('Notes', { label: '', value: noteSentence, source: `${shortSource(v.s, sources)}${sa(v.s)}`, fact: `vessel:${id}:notes`, kind: 'text', refs: [{ s: v.s }] });
      printedWords.push(noteSentence);
    }
  }
  // the description is printed whatever the rest of the page keeps: its source is credited with the figures
  p.refs.push(fromBand ? { s: bandSource, y: bandYear } : { s: v.s });
  // a sentence that quotes an article of Wikipedia ("Wikipedia, Oil tanker") names it: the page then credits it with its licence, as the pages that rest on its articles do. The data
  // record no month of reading for such a quotation inside a band the atlas set itself, so none is printed.
  if (printedWords.some((t) => /\bWikipedia\b/.test(t)) && !p.ids().some((x) => shareAlike(x, sources)) && !sourceReason('wikipedia-vessel-classes', sources)) p.refs.push({ s: 'wikipedia-vessel-classes' });
  const links: FactLink[] = [];
  for (const rid of v.routes) {
    const rt = cat.routes?.find((x) => x.id === rid);
    if (rt) links.push({ kind: 'route', id: rid, name: routeTitle(rt) });
  }
  const blocks = [...(p.blocks.some((b) => b.heading === 'Size') ? ['size band'] : []), ...(p.blocks.some((b) => b.heading === 'Constraints' || b.heading === 'Canals') ? ['constraints'] : []), ...(links.length ? ['routes'] : [])];
  const meta = metaDescription('vessel', { name: v.name, label: SEGMENT_LABEL[v.segment], blocks, figures: p.blocks.some((b) => b.rows.some((r) => r.refs.some((x) => x.y != null && x.y !== ''))), related: links.length > 0 });
  if (!meta) return null;
  return { title: v.name, kicker: `Vessel class · ${SEGMENT_LABEL[v.segment]}`, description, meta, blocks: p.blocks, links, hash: hashFor('vessel', id), sources: p.ids(), left: p.left };
}

// ---- route

/** "uranium", "rare earths": a catalogue name inside a sentence (acronyms such as LNG keep their capitals). The same rule as `lowerName` of lib/prices.ts. */
const lowerName = (name: string): string => (/^[A-Z][a-z]/.test(name) ? name[0].toLowerCase() + name.slice(1) : name);

/** The product a corridor share names: all coal for either coal page (customs codes do not separate them), else the customs group's name, else the commodity's. The same rule as the route page of the app. */
function shareName(k: string, g: string | undefined, cat: Catalog): string {
  return k === 'thermal-coal' || k === 'met-coal' ? 'coal (all types)' : lowerName((g && GROUP_LABEL[g]) || nameOf(cat.commodities, k) || k);
}

/**
 * What a corridor share is made from, read in its note: the note without the clause on the tonnage that a second count adds ("the excess is about 4.7 Mt (Atlas calculation from CEPII BACI and
 * UN Comtrade; see the notes of the lanes)"). That excess is a calculation beside the share, which is of CEPII BACI's tonnes alone: its clause stays off the page, and the share does not.
 */
const shareBasis = (note: string | undefined): string =>
  clausesOf(note ?? '')
    .filter((c) => !/^the excess is about /.test(c.text))
    .map((c) => c.text)
    .join('; ');

/**
 * The facts of a route page: where it goes (the regions and ports it joins), its vessel class, cargoes and the passages it crosses as links, the
 * corridor shares and the first and last year of its volume history when their source passes, and the route's own notes and cargo note when the
 * route's own source passes the rule (an atlas route: the notes of a route that rests on the Baltic Exchange, on its circulars or on a press item
 * are left out). Nothing of the benchmark's definition, parcel, duration, status or stand-in, no distance, no laden days and no rate: the
 * definitions are the Baltic Exchange's, and the distance and the days rest on a network whose terms are to be confirmed. Null when the route lacks
 * a name, a vessel class or its two regions, or its name is too long for a description.
 */
export function routeFacts(r: Route, ctx: PageCtx): PageFacts | null {
  const { sources, cat = {} } = ctx;
  if (!r.name || !r.vclass || !r.from?.region || !r.to?.region) return null;
  const p = new Page('route', sources);
  const id = r.id;
  const vessel = cat.vessels?.find((v) => v.id === r.vclass);
  const segment = vessel?.segment ?? (r.vclass === 'container' ? 'container' : 'dry');
  const vesselName = vessel?.name ?? (r.vclass === 'container' ? 'Container ship' : r.vclass);
  const kicker = r.generated ? `Atlas corridor · ${SEGMENT_LABEL[segment]}` : r.benchmark ? `Baltic benchmark · ${SEGMENT_LABEL[segment]}` : 'Heavy-traffic route';
  const chips = routeChipLabels(r.corridor, LANE_GROUPS, GROUP_LABEL);
  const cargoName = (k: string) => chips?.[k] ?? nameOf(cat.commodities, k) ?? k;
  const end = (e: Route['from']) => (e.ports.length ? `${e.region} · ${e.ports.join(', ')}` : e.region);
  // the places are the route's own words: no source line, no figure
  p.add('Route', { label: 'From', value: end(r.from), source: '', fact: `route:${id}:from`, kind: 'text', refs: [] });
  p.add('Route', { label: 'To', value: end(r.to), source: '', fact: `route:${id}:to`, kind: 'text', refs: [] });

  // corridor shares: the commodity's, then each of the route's own, one per product and value (the app's rule)
  const seen = new Set<string>();
  const share = (fact: string, k: string, f: Fig, g?: string) => {
    const key = `${k}:${g ?? ''}:${f.v}`;
    if (seen.has(key)) return;
    seen.add(key);
    p.fig('Corridor shares', { label: `Corridor share of seaborne ${shareName(k, g, cat)}`, value: fmtFig(f), source: factSource(f, sources), note: f.n, fact, kind: 'fig' }, f, f.s, shareBasis(f.n));
  };
  if (r.shareCommodity) {
    const match = r.shares?.find((x) => x.f.v === r.shareCommodity!.v);
    share(`route:${id}:shareCommodity`, match?.k ?? r.cargoes[0], r.shareCommodity, match?.g);
  }
  (r.shares ?? []).forEach((x, i) => share(`route:${id}:shares.${i}.f`, x.k, x.f, x.g));
  if (r.shareClass) p.fig('Corridor shares', { label: 'Share of class tonne-miles', value: fmtFig(r.shareClass), source: `Atlas estimate · ${r.shareClass.y}`, note: r.shareClass.n, fact: `route:${id}:shareClass`, kind: 'fig' }, r.shareClass);

  // the first and the last year of the corridor's history, all cargoes of the corridor
  if (r.history && r.history.length > 1) {
    const allModes = /^all modes/i.test(r.historyNote ?? '');
    const last = r.history.length - 1;
    [0, last].forEach((i) => {
      const h = r.history![i];
      const f: Fig = { v: h.v, u: r.historyUnit ?? '', y: h.y, s: r.historySrc ?? '' };
      const note = i === last ? `All cargoes of the corridor${allModes ? ', every mode of transport' : ''}${r.historyNote ? `. ${r.historyNote}` : ''}` : undefined;
      // a volume the atlas estimated says so, as the app's source line does ("Commodity Flows Atlas estimate (derived; ...)"): the same words as the class share's line
      p.fig('Corridor volume', { label: `Corridor volume${allModes ? ', all modes' : ''}, ${h.y}`, value: fmtFig(f), source: f.s === 'atlas' ? `Atlas estimate · ${h.y}` : factSource(f, sources), note, fact: `route:${id}:history.${i}`, kind: 'fig' }, f);
    });
  }

  // the route's own words, only when the route's own source passes the rule
  const own = sourceReason(r.s, sources);
  for (const [key, text] of [['notes', r.notes], ['cargoNote', r.cargoNote]] as const) {
    const fact = `route:${id}:${key}`;
    if (!text) {
      if (!own && key === 'notes') p.skip(fact, 'no notes', r.s);
    } else if (own) p.skip(fact, own, r.s);
    else if (namesHeldSource(text)) p.skip(fact, 'names a source the rule leaves out', r.s);
    else p.add('Notes', { label: '', value: text, source: shortSource(r.s, sources), fact, kind: 'text', refs: [{ s: r.s }] });
  }

  const links: FactLink[] = [{ kind: 'vessel', id: r.vclass, name: vesselName, group: 'Vessel class' }];
  for (const k of r.cargoes) links.push({ kind: 'commodity', id: k, name: cargoName(k), group: 'Cargoes' });
  for (const c of r.via) links.push({ kind: 'chokepoint', id: c, name: cat.chokepoints?.find((x) => x.id === c)?.name ?? c, group: 'Passages crossed' });

  const cargoNames = r.cargoes.map((k) => lowerName(cargoName(k)));
  const lede = `${vesselName} route${cargoNames.length ? ` carrying ${listWords(cargoNames)}` : ''} from ${r.from.region} to ${r.to.region}.`;
  const title = routeTitle(r);
  const figures = p.blocks.some((b) => b.heading === 'Corridor shares' || b.heading === 'Corridor volume');
  const meta = metaDescription('route', { name: title, label: kicker.replace(' · ', ', '), text: lede, blocks: [...(r.from.ports.length || r.to.ports.length ? ['ports'] : []), ...(figures ? ['corridor figures'] : [])] });
  if (!meta) return null;
  return { title, kicker, description: lede, meta, blocks: p.blocks, links, hash: hashFor('route', id), sources: p.ids(), left: p.left };
}

// ---- event

/** The host of an address without its "www.", as the app prints an event's source. */
function sourceHost(u: string): string {
  try {
    return new URL(u).hostname.replace(/^www\./, '');
  } catch {
    return u;
  }
}

/** True for an address a page may link to as the source of its words. */
const webAddress = (u: string): boolean => /^https?:\/\/[^\s"<>]+$/i.test(u);

/**
 * The facts of an event page: its kind and dates, what happened and its impact (the atlas's own words, printed only when the source is on a
 * host the atlas quotes, `EVENT_PROSE_HOSTS`), the passages, routes and countries it names, the source it points to and the date the text was last
 * checked against it. When the event's main page, one of its other pages or its own text is Wikipedia, the page says the text is adapted from it, with the licence short name read from the registry. A
 * sentence that names a source the rule leaves out is not printed (an event whose summary does has no page), nor is the label of a link that does. Null when the host is not quoted, the
 * event has no summary, or its title is too long for a description.
 */
export function eventFacts(e: FreightEvent, ctx: PageCtx): PageFacts | null {
  const { sources, cat = {} } = ctx;
  const credit = proseCredit(e.src, sources);
  if (!credit || !e.summary || namesHeldSource(e.title) || namesHeldSource(e.summary)) return null;
  const p = new Page('event', sources);
  const id = e.id;
  const refs: Ref[] = [{ s: credit.s }];
  // the words are adapted from Wikipedia when the event's main page is a Wikipedia article, when one of its other pages is, or when its text names Wikipedia:
  // each case carries the credit and the licence, read from the registry
  const wikipedia = credit.s === 'wikipedia' || (e.also ?? []).some((x) => sourceHost(x.url) === 'en.wikipedia.org') || /\bWikipedia\b/.test(`${e.title} ${e.summary} ${e.impact ?? ''}`);
  p.add('What happened', { label: '', value: e.summary, source: '', fact: `event:${id}:summary`, kind: 'text', refs });
  if (e.impact) {
    if (namesHeldSource(e.impact)) p.skip(`event:${id}:impact`, 'names a source the rule leaves out', credit.s);
    else p.add('Impact', { label: '', value: e.impact, source: '', fact: `event:${id}:impact`, kind: 'text', refs });
  }
  if (wikipedia && !sourceReason('wikipedia', sources)) {
    const sa = shareAlike('wikipedia', sources);
    p.add('Source', { label: '', value: `Text adapted from Wikipedia${sa ? ` (${sa})` : ''}`, source: '', fact: `event:${id}:credit`, kind: 'text', refs: [{ s: 'wikipedia' }] });
  }
  if (e.checked) p.add('Source', { label: '', value: checkedText(e.checked, fmtEventDate), source: '', fact: `event:${id}:checked`, kind: 'text', refs });
  const links: FactLink[] = [];
  for (const c of e.chokepoints ?? []) links.push({ kind: 'chokepoint', id: c, name: cat.chokepoints?.find((x) => x.id === c)?.name ?? c });
  for (const rid of e.routes ?? []) {
    const rt = cat.routes?.find((x) => x.id === rid);
    links.push({ kind: 'route', id: rid, name: rt ? routeTitle(rt) : rid });
  }
  for (const c of e.countries ?? []) links.push({ kind: 'country', id: c, name: cat.countries?.find((x) => x.c === c)?.name ?? c });
  // the other pages the event points to are linked by the label the data give them; a label that names a source the rule leaves out is not printed
  const also = (e.also ?? []).filter((x) => {
    const named = namesHeldSource(x.label);
    if (named) p.skip(`event:${id}:also`, 'names a source the rule leaves out', credit.s, 0);
    return !named;
  });
  const sourceLinks = [{ label: sourceHost(e.src), url: e.src }, ...also.map((x) => ({ label: x.label, url: x.url }))].filter((l) => webAddress(l.url));
  const blocks = ['what happened', ...(p.blocks.some((b) => b.heading === 'Impact') ? ['impact'] : [])];
  const kindLabel = EVENT_KIND_LABEL[e.kind] ?? e.kind;
  const meta = metaDescription('event', { name: e.title, label: kindLabel, text: e.summary, blocks, checked: !!e.checked });
  if (!meta) return null;
  const dates = `${fmtEventDate(e.date)}${e.end ? ` → ${fmtEventDate(e.end)}` : ''}`;
  return { title: e.title, kicker: `Event · ${kindLabel}`, description: dates, meta, blocks: p.blocks, links, hash: hashFor('event', id), sources: p.ids(), left: p.left, sourceLinks };
}

// ---- the lists

/** A list page: groups of pages, each item the name of a page that exists and, for an event, its kind and date. */
export interface ListFacts {
  title: string;
  kicker: string;
  description: string;
  meta: string;
  groups: { heading: string; items: { kind: PageKind; id: string; name: string; note?: string }[] }[];
}

/** The pages of a list, grouped by vessel class in the order of the app's class list (the classes the catalogue does not hold, container ships first, come last). Null when there is none. */
export function routesList(pages: { id: string; name: string; vclass: string }[], vessels: { id: string; name: string }[] = []): ListFacts | null {
  if (!pages.length) return null;
  const order = [...vessels.map((v) => v.id), ...pages.map((x) => x.vclass).filter((c) => !vessels.some((v) => v.id === c))];
  const groups = [...new Set(order)]
    .map((c) => ({
      heading: vessels.find((v) => v.id === c)?.name ?? (c === 'container' ? 'Container ship' : c),
      items: pages.filter((x) => x.vclass === c).map((x) => ({ kind: 'route' as const, id: x.id, name: x.name })),
    }))
    .filter((g) => g.items.length);
  const description = 'Freight routes of the atlas by vessel class: Baltic benchmarks, atlas corridors and heavy-traffic routes, each with its regions and cargoes and, where it has them, its ports and passages.';
  return { title: 'Routes', kicker: 'Freight', description, meta: description, groups };
}

/** The events that have a page, newest first, each with its kind and date; the date of an event with an end is its start. */
export function eventsList(pages: { id: string; name: string; kind: string; date: string }[]): ListFacts | null {
  if (!pages.length) return null;
  const sorted = [...pages].sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : a.id < b.id ? -1 : 1));
  const items = sorted.map((x) => ({ kind: 'event' as const, id: x.id, name: x.name, note: `${EVENT_KIND_LABEL[x.kind as FreightEvent['kind']] ?? x.kind} · ${fmtEventDate(x.date)}` }));
  const description = 'Dated events that changed seaborne trade, newest first, each with its kind and date and, where it names any, its passages, routes and countries.';
  return { title: 'Events', kicker: 'Freight', description, meta: description, groups: [{ heading: '', items }] };
}

// ---- country

/** The lists of a country's profile that its page prints, each under the heading the app's country page gives it. */
const COUNTRY_LISTS = [
  ['exports', 'Exports'],
  ['imports', 'Imports'],
  ['production', 'Production, share of world'],
] as const;
/** Lines a block of a country page holds: the first five of the profile's own list, in the order the application gives them. */
const COUNTRY_LINES = 5;
/** What a line whose figure the rule leaves out says in the place of its value: the line keeps its place and its name, and no figure of it is printed. */
export const NOT_REPRINTED = 'Figure not reprinted on this page';
/** The words of the closing line of a block whose list goes on in the application, with the words that link there. */
export const IN_APP = 'the application';
const goesOn = (n: number): string => `The list goes on in ${IN_APP}: it holds ${n} lines there.`;
/** The heading of the text on the cargoes that customs data probably count twice (the profile's `twice`), before the lists, and the sentence that ends it. */
const TWICE_HEADING = 'Figures probably counted twice';
export const TWICE_IN_APP = `The declarations that this rests on are in ${IN_APP}.`;
/** The words of a country page's list, in the order of its blocks, for the description. */
const COUNTRY_BLOCK_WORDS: Record<(typeof COUNTRY_LISTS)[number][0], string> = { exports: 'exports', imports: 'imports', production: 'production' };

/** What the facts of a country read besides the country and its profile: the registry, the catalogue's names and the commodity files (the notes of the atlas's own tables). */
export interface CountryCtx extends PageCtx {
  commodities?: Record<string, CommodityData | null | undefined>;
}

/** The notes of the atlas's own tables that hold a commodity's line of the same list and basis: what an atlas line of a profile was made from. */
function atlasTableNotes(d: CommodityData | null | undefined, k: string, list: 'exports' | 'imports' | 'production', basis: string | undefined): string[] {
  if (!d) return [];
  return pageTables(d, k)
    .kinds[list].filter((t) => t.data.s === 'atlas' && t.data.n && (!t.data.basis || !basis || t.data.basis === basis))
    .map((t) => t.data.n!);
}

/** The block lines of a country, with what was left out to fill them. */
function countryPage(entry: Pick<CountryMeta, 'c' | 'name' | 'region'>, profile: CountryProfile | null | undefined, ctx: CountryCtx): Page | null {
  if (!profile || profile.none) return null;
  const { sources, cat = {} } = ctx;
  const p = new Page('country', sources);
  // the note that the application prints above the lists: its text is about the customs file, the declarations under it are UN Comtrade's and stay out
  if (profile.twice) {
    const fact = `country:${entry.c}:twice`;
    const at = { s: 'baci', y: profile.twice.y };
    const why = sourceReason(at.s, sources);
    if (why) p.skip(fact, why, at.s, 0);
    else p.add(TWICE_HEADING, { label: '', value: `${profile.twice.text} ${TWICE_IN_APP}`, source: factSource(at, sources), fact, kind: 'text', inApp: IN_APP, refs: [at] });
    p.skip(`${fact}.rows`, sourceReason('comtrade-mirror', sources) ?? 'names a source the rule leaves out', 'comtrade-mirror', 4 * profile.twice.rows.length);
  }
  for (const [list, heading] of COUNTRY_LISTS) {
    const lines = profile[list] ?? [];
    // the first five lines of the profile's list, in the order the application gives them: a line the rule leaves out keeps its place and is printed by its name
    lines.slice(0, COUNTRY_LINES).forEach((e: ProfileEntry, i) => {
      const f: Fig = { v: e.v, u: e.u, y: e.y, s: e.s, ...(e.est ? { est: true } : {}) };
      // the word the application gives a figure of the atlas's own: its source line reads "Atlas estimate" for any of them
      const mark = e.est ? 'Atlas estimate' : e.conv ? 'Atlas conversion' : e.s === 'atlas' ? 'Atlas estimate' : null;
      const saysMethod = (t: string | undefined) => !!t && /Atlas (estimate|conversion)/i.test(t);
      // the method of an estimate is the line's own note, as the app prints it under the line
      const method = e.est && e.n ? withoutPointer(e.n) : null;
      // the words the app prints under a line: its share of the world, the table it belongs to and what the tonnage measures, then the method of an estimate
      const note = [
        [
          e.share != null ? `${pct(e.share, e.v > 0)} of world` : null,
          e.scope ? `${e.scope} table` : null,
          e.basis ?? null,
          e.once ? `${e.once.v == null ? 'value ' : ''}probably counted twice${e.once.part ? ' in part' : ''}` : null,
          mark && !saysMethod(e.basis) && !(method && /^Atlas (estimate|conversion)/i.test(method)) ? mark : null,
        ]
          .filter(Boolean)
          .join(' · '),
        method,
      ]
        .filter(Boolean)
        .join('. ');
      // What the application prints under the line after those words (its `rowNote`, in the view of a country): the sentence on a pair that is probably counted twice, the line's
      // own note, which for an estimate is the method above, then the warning of its table. A tooltip is not printed here: the line's `title` repeats the note, and the marks' titles explain the estimate. A text that
      // names a source the rule leaves out is not printed and is recorded below; the pointer to the notes of the page, a section a page does not have, is dropped.
      const under = [{ t: e.pair, what: 'pair' }, { t: e.est ? undefined : e.n, what: 'note' }, { t: e.warn, what: 'warning' }].map(({ t, what }) => ({ t: t ? withoutPointer(t) : '', what })).filter((x) => x.t);
      // by clause: the clauses that name such a source are taken out and the rest is printed, with one sentence that says so (`reprint`)
      const said = reprint(under.map((x) => x.t));
      const heldBack = under.filter((x) => reprint(x.t).taken > 0);
      const flagged = under.filter((x) => reprint(x.t).flags > 0);
      const named = nameOf(cat.commodities, e.k);
      // a line of the atlas that its profile, its own note or the notes of its commodity's own table say was made from a source the rule leaves out is left out with it
      const basis = e.s === 'atlas' ? [e.basis, e.n, ...atlasTableNotes(ctx.commodities?.[e.k], e.k, list, e.basis)].filter(Boolean).join(' ') : undefined;
      const label = e.label ?? named ?? e.k;
      const to = named ? { to: { kind: 'commodity' as const, id: e.k } } : {};
      const fact = `country:${entry.c}:${list}.${i}`;
      const had = p.blocks.find((b) => b.heading === heading)?.rows.length ?? 0;
      // the app joins the words under a line with a full stop: a note that ends with one is not followed by a second
      const noted = [note, said.text].filter(Boolean).reduce((all, t) => (all ? `${all}${/[.!?]$/.test(all) ? ' ' : '. '}${t}` : t), '');
      p.fig(heading, { label, value: fmtFig(f), source: factSource(f, sources), note: noted || undefined, fact, kind: 'row', ...to }, f, e.s, basis);
      if ((p.blocks.find((b) => b.heading === heading)?.rows.length ?? 0) === had) p.add(heading, { label, value: NOT_REPRINTED, source: '', fact, kind: 'text', ...to, refs: [] });
      else {
        for (const x of heldBack) p.skip(`${fact}:${x.what}`, 'names a source the rule leaves out', e.s, 0);
        for (const x of flagged) p.skip(`${fact}:${x.what}:flag`, 'flag without its meaning on the page', e.s, 0);
      }
    });
    if (lines.length > COUNTRY_LINES) p.add(heading, { label: '', value: goesOn(lines.length), source: '', fact: `country:${entry.c}:${list}.more`, kind: 'text', inApp: IN_APP, refs: [] });
  }
  return p;
}

/**
 * The facts of a country page: the text on the cargoes that customs data probably count twice, where the profile has one, then for exports, imports and production the
 * first five lines of the profile's own list in the order the application gives them, each with the commodity's name (a link when its page exists). A line whose source the
 * rule allows has the value as the app prints it, its share of the world, and the publisher and year; a line whose figure the rule leaves out keeps its place and is printed by its name with the statement that its figure is
 * not reprinted here, no value, share, year or publisher; a list that holds more lines than the page prints ends with a line that says it goes on in the
 * application and how many lines it holds. No company, operator, asset, balance, basket or price. Null when the country has no profile or an empty one,
 * no line of the first five passes the rule (a page of names alone is not written), its name is too long for a description, or its region is missing from
 * the catalogue's words.
 */
export function countryFacts(entry: Pick<CountryMeta, 'c' | 'name' | 'region'>, profile: CountryProfile | null | undefined, ctx: CountryCtx): PageFacts | null {
  const p = countryPage(entry, profile, ctx);
  if (!p || !hasFigure(p)) return null;
  const blocks = COUNTRY_LISTS.filter(([, heading]) => p.blocks.some((b) => b.heading === heading)).map(([list]) => COUNTRY_BLOCK_WORDS[list]);
  const meta = metaDescription('country', { name: entry.name, label: entry.region, blocks });
  if (!meta) return null;
  return { title: entry.name, kicker: `Country${entry.region ? ` · ${entry.region}` : ''}`, description: '', meta, blocks: p.blocks, links: [], hash: hashFor('country', entry.c), sources: p.ids(), left: p.left };
}

/** True when a page prints at least one figure: a line kept by its name does not make a page. */
const hasFigure = (p: Page): boolean => p.blocks.some((b) => b.rows.some((r) => r.fig));

/**
 * Why a country has no page, in the build's words: its profile is missing, it says the atlas has no data for the country, it holds no line, every line fails the
 * rule (`rule`) or lacks a year or a value (`missing-field`), or no description fits its name (`bounds`). Null when it has a page.
 */
export function countryWhy(entry: Pick<CountryMeta, 'c' | 'name' | 'region'>, profile: CountryProfile | null | undefined, ctx: CountryCtx): { code: 'unreadable' | 'no-description' | 'rule' | 'missing-field' | 'bounds'; reason: string } | null {
  if (!profile) return { code: 'unreadable', reason: 'its profile file is missing or cannot be read' };
  if (profile.none) return { code: 'no-description', reason: 'its profile says the atlas has no data for it' };
  if (countryFacts(entry, profile, ctx)) return null;
  const p = countryPage(entry, profile, ctx)!;
  if (hasFigure(p)) return { code: 'bounds', reason: 'no description of 50 to 200 characters can be made from its name' };
  if (!p.left.length) return { code: 'no-description', reason: 'its profile has no line of exports, imports or production' };
  if (p.left.some((l) => l.why === 'no year' || l.why === 'no value')) return { code: 'missing-field', reason: 'no line among the first five of each list of its profile has a year and a value' };
  return { code: 'rule', reason: 'no line among the first five of each list of its profile passes the licence rule' };
}

/** The pages of a list of countries, by region (the regions and the names in the order of their addresses), each item the name of a page that exists. Null when there is none. */
export function countriesList(pages: { id: string; name: string; region: string }[]): ListFacts | null {
  if (!pages.length) return null;
  const by = new Map<string, { id: string; name: string }[]>();
  for (const x of pages) by.set(x.region, [...(by.get(x.region) ?? []), { id: x.id, name: x.name }]);
  const order = (a: string, b: string) => (slug(a) < slug(b) ? -1 : slug(a) > slug(b) ? 1 : a < b ? -1 : a > b ? 1 : 0);
  const groups = [...by.entries()]
    .sort(([a], [b]) => order(a, b))
    .map(([heading, items]) => ({ heading, items: items.sort((a, b) => order(a.name, b.name)).map((x) => ({ kind: 'country' as const, id: x.id, name: x.name })) }));
  const description = 'Countries and territories of the atlas, by region: lines of exports, imports and production in the order of the atlas\'s country page, the figures with their sources and years.';
  return { title: 'Countries', kicker: 'Country profiles', description, meta: description, groups };
}
