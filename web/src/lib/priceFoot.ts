/**
 * The one line under the chart of the price explorer: where the figures come from. The rest of what the chart says of itself (the basis,
 * the units, the marks, the events) is in the notes, behind the information icon beside this line. A series that is late keeps its word
 * here: it is a state of the figures, not a note.
 *
 * Pure, with no import, so that a node test can load it.
 */
export interface FootSeries {
  name: string;
  /** the source as every figure of the explorer names it, with the words of a conversion */
  source: string;
  /** daily, monthly, annual */
  freq: string;
  /** first and last period of the series (YYYY, YYYY-MM or YYYY-MM-DD) */
  start: string;
  end: string;
  /** the words of a late series, or of one that no job reads (lib/priceWords.ts, lateLine), empty else */
  late: string;
}

/** "World Bank Pink Sheet · monthly, 1960-01 to 2026-11"; for several series the distinct sources, then each late series by its name. */
export function footLine(list: FootSeries[], rates = ''): string {
  if (!list.length) return '';
  const tail = rates ? ` · ${rates}` : '';
  if (list.length === 1) {
    const s = list[0];
    return `Source: ${s.source} · ${s.freq}, ${s.start.slice(0, 7)} to ${s.end.slice(0, 7)}${s.late}${tail}`;
  }
  const names = [...new Set(list.map((s) => s.source))];
  const late = list.filter((s) => s.late).map((s) => ` · ${s.name}: ${s.late.replace(/^ · /, '')}`);
  return `${names.length > 1 ? 'Sources' : 'Source'}: ${names.join('; ')}${late.join('')}${tail}`;
}
