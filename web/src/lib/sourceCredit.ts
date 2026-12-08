/**
 * The credit of a source line (`SourcesLine` of components/ui.tsx). Pure (no import), so that a node test loads it as it is
 * (`web/scripts/country-capacity.test.mjs`).
 *
 * Where the atlas shows sums of a publisher's rows (the capacity lines of the country pages: Global Energy Monitor's unit rows added by country),
 * the line names the publisher in full, never its abbreviation, and says "data adapted": the licence (CC BY 4.0) asks for the credit and for the
 * indication that the material was modified. The rows themselves may keep the short name.
 */
export const ADAPTED_SOURCE: Record<string, string> = { 'gem-ggit-lng': 'Global Energy Monitor' };

/** The name and the words after it for one source of a line: "Global Energy Monitor" and ", Oct 2026, data adapted", or the short name and " 2024". */
export function sourceCredit(id: string, short: string, years: string[]): { name: string; tail: string } {
  const full = ADAPTED_SOURCE[id];
  if (!full) return { name: short, tail: years.length ? ` ${years.join(', ')}` : '' };
  return { name: full, tail: `${years.length ? `, ${years.join(', ')}` : ''}, data adapted` };
}
