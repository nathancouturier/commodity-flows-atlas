/**
 * Which caveat of data/freight/caveats.json applies to a pair, and what it says of it. The rule is the one of pipeline/trade/caveats.py (`lookup`), by which the builders tag
 * the lanes and the pairs. No import but types and the pure functions that write a figure: scripts/caveats.test.mjs and scripts/commodity-notes.test.mjs run this file as it is.
 */
import type { CaveatEntry, CaveatsFile, ProfileEntry, TwiceSaid } from '../types';
import { fmt } from './figureText.ts';

/** What a caveat on a cargo that one country declares twice has of one pair (its `pairs` are named by the partner): undefined for a partner it does not name, and for any other caveat. */
export const caveatPair = (entry: CaveatEntry | undefined, o: string, d: string) => entry?.pairs?.[entry.o == null ? o : d];

/** The caveat that applies to a pair, or null: an entry for the exact pair wins over one for a cargo counted twice (the pair among its `pairs`), which wins over one for the origin. */
export function caveatFor(file: CaveatsFile | null, group: string, o: string, d: string): { id: string; entry: CaveatEntry } | null {
  let cargo: { id: string; entry: CaveatEntry } | null = null;
  let best: { id: string; entry: CaveatEntry } | null = null;
  for (const [id, entry] of Object.entries(file ?? {})) {
    if (entry.group !== group || (entry.o != null && entry.o !== o) || (entry.d != null && entry.d !== d)) continue;
    if (entry.pairs) {
      if (caveatPair(entry, o, d)) cargo ??= { id, entry };
    } else if (entry.o != null) {
      if (entry.d != null) return { id, entry };
      best ??= { id, entry };
    }
  }
  return cargo ?? best;
}

/** What a caveat says of one pair: the sentence on that pair where the caveat is about a cargo counted twice, else its text. */
export const caveatText = (entry: CaveatEntry, o: string, d: string): string => caveatPair(entry, o, d)?.n ?? entry.text;

/** That text as a page prints it by itself, closed with a full stop: the sentence on a pair has none in the data, where longer notes hold it too. */
export const closedText = (t: string | undefined): string | undefined => (t && !/[.!?]$/.test(t) ? `${t}.` : t);

/** What the tonnage of a pair in the customs file probably is, for a pair of a cargo counted twice: undefined where it is the partner's own declaration, and for any other pair. */
export const pairSaid = (entry: CaveatEntry | undefined, o: string, d: string): TwiceSaid | undefined => caveatPair(entry, o, d)?.said;

/**
 * The few words on a pair of a cargo counted twice, for a list that has no room for its sentence (the lane of the pair has it): "probably counted twice: 3.94 Mt counted once",
 * or that the figure is the partner's own declaration. Undefined for any other pair.
 */
export function pairLabel(entry: CaveatEntry | undefined, o: string, d: string): string | undefined {
  const p = caveatPair(entry, o, d);
  if (!p) return undefined;
  const said = pairSaid(entry, o, d);
  return said ? `probably ${said}: ${fmt(p.once!)} Mt counted once` : `matches the ${entry!.o == null ? 'seller' : 'buyer'}'s own declaration`;
}

/** The few words on a line of a country page whose customs figures are probably counted twice: "probably counted twice: 3.94 Mt, 2.07 bn USD counted once". Null for any other line. */
export function onceText(once: ProfileEntry['once']): string | null {
  if (!once) return null;
  const figures = [once.v != null ? `${fmt(once.v)} Mt` : null, once.usd != null ? `${fmt(once.usd)} bn USD` : null].filter(Boolean).join(', ');
  // the tonnage of the line may come from another source (sugar: USDA), and its value from the customs file
  return `${once.v == null ? 'value ' : ''}probably counted twice${once.part ? ' in part' : ''}: ${figures} counted once`;
}

/** The same of the value alone, for the tile of a country's largest export: "Probably counted twice: 2.07 bn USD counted once". Undefined for a line whose value is not concerned. */
export const onceTile = (once: ProfileEntry['once']): string | undefined =>
  once?.usd != null ? `Probably counted twice${once.part ? ' in part' : ''}: ${fmt(once.usd)} bn USD counted once` : undefined;

/** What the note of a pair says beyond the warning printed above it: the note of a pair counted twice opens with the same sentences. Undefined when it says nothing more. */
export const beyondWarning = (note: string | undefined, warning: string | undefined): string | undefined =>
  note && warning && note.startsWith(warning) ? note.slice(warning.length).replace(/^\.\s*/, '') || undefined : note;
