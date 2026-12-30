/**
 * Which caveat of data/freight/caveats.json applies to a pair, and what it says of it. The rule is the one of pipeline/trade/caveats.py (`lookup`), by which the builders tag
 * the lanes and the pairs. No import but types: scripts/caveats.test.mjs and scripts/commodity-notes.test.mjs run this file as it is.
 */
import type { CaveatEntry, CaveatsFile } from '../types';

/** The caveat that applies to a pair, or null: an entry for the exact pair wins over one for the importer's cargo (no origin, the seller among its `pairs`), which wins over one for the origin. */
export function caveatFor(file: CaveatsFile | null, group: string, o: string, d: string): { id: string; entry: CaveatEntry } | null {
  let cargo: { id: string; entry: CaveatEntry } | null = null;
  let best: { id: string; entry: CaveatEntry } | null = null;
  for (const [id, entry] of Object.entries(file ?? {})) {
    if (entry.group !== group || (entry.d != null && entry.d !== d)) continue;
    if (entry.o == null) {
      if (entry.d === d && entry.pairs?.[o]) cargo ??= { id, entry };
    } else if (entry.o === o) {
      if (entry.d === d) return { id, entry };
      best ??= { id, entry };
    }
  }
  return cargo ?? best;
}

/** What a caveat says under the row of one seller: the sentence on that pair where the caveat is about the importer's whole cargo, else its text. */
export const caveatText = (entry: CaveatEntry, o: string): string => (entry.o == null ? entry.pairs?.[o]?.n : undefined) ?? entry.text;

/** What the note of a pair says beyond the warning printed above it: the note of a pair counted twice opens with the same sentences. Undefined when it says nothing more. */
export const beyondWarning = (note: string | undefined, warning: string | undefined): string | undefined =>
  note && warning && note.startsWith(warning) ? note.slice(warning.length).replace(/^\.\s*/, '') || undefined : note;
