/**
 * The line of counts at the top of the About window: how many commodities, freight routes, vessel classes, chokepoints and infrastructure
 * assets the atlas holds. The numbers come from the files the map has loaded, the same counts as Search's "Browse by kind" (lib/search.ts);
 * nothing here knows a number. Pure: no import, because a node test reads this file without the app's bundler.
 */

export interface ScopeCounts {
  release?: string | number | null;
  commodities?: number | null;
  routes?: number | null;
  vesselClasses?: number | null;
  chokepoints?: number | null;
  infrastructure?: number | null;
}

/** The nouns are the ones Search uses for the same kinds (`one` in lib/search.ts KINDS). */
const NOUNS: { key: Exclude<keyof ScopeCounts, 'release'>; one: string; many: string }[] = [
  { key: 'commodities', one: 'commodity', many: 'commodities' },
  { key: 'routes', one: 'freight route', many: 'freight routes' },
  { key: 'vesselClasses', one: 'vessel class', many: 'vessel classes' },
  { key: 'chokepoints', one: 'chokepoint', many: 'chokepoints' },
  { key: 'infrastructure', one: 'infrastructure asset', many: 'infrastructure assets' },
];

/** 1234 -> "1,234". */
function grouped(n: number): string {
  return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

/** A release number the sentence can state: a positive whole number, or the digits of one. Anything else leaves "As of release" out. */
function releaseOf(r: string | number | null | undefined): string | null {
  if (typeof r === 'number') return Number.isInteger(r) && r > 0 ? String(r) : null;
  if (typeof r !== 'string') return null;
  const s = r.trim();
  return /^\d+$/.test(s) && Number(s) > 0 ? String(Number(s)) : null;
}

/** "A", "A and B", "A, B and C". */
function list(items: string[]): string {
  if (items.length < 2) return items.join('');
  return `${items.slice(0, -1).join(', ')} and ${items[items.length - 1]}`;
}

/**
 * "As of release 13 the atlas holds 51 commodities, 301 freight routes, 20 vessel classes, 30 chokepoints and 657 infrastructure assets."
 * A count that is not a positive whole number is left out with its noun; with none left the result is '' (the About tab draws no paragraph).
 * Without a release the sentence starts "The atlas holds". The numbers in this comment are an example, not a statement of any release.
 */
export function scopeLine(c: ScopeCounts): string {
  const parts: string[] = [];
  for (const noun of NOUNS) {
    const n = c[noun.key];
    if (typeof n !== 'number' || !Number.isInteger(n) || n < 1) continue;
    parts.push(`${grouped(n)} ${n === 1 ? noun.one : noun.many}`);
  }
  if (!parts.length) return '';
  const release = releaseOf(c.release);
  return `${release ? `As of release ${release} the atlas` : 'The atlas'} holds ${list(parts)}.`;
}
