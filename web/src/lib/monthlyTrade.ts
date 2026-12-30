/**
 * The arithmetic and the words of the "Latest months" block of a lane page (components/MonthlyTrade.tsx): which series of a
 * monthly file belongs to a lane, the sum of the months that have a record among the last twelve, the same for the base year as the
 * same reporter declared it, the change between them, the months with no record and the labels of months. Pure (no import but
 * types), so that a node test loads it as it is: `web/scripts/monthly-trade.test.mjs`. A month is "YYYY-MM"; a series holds one value
 * per month from the file's `from`, in thousand tonnes, with `null` for a month that has no figure; a month past the end of the series
 * has none either.
 */
import type { LanesMonthlyFile, MonthlyReporter, MonthlySeries } from '../types';

/** What Eurostat's copyright notice asks for where its data are modified: said once, printed under the source line and in the notices. */
export const MONTHLY_DISCLAIMER = 'Eurostat is not responsible for the figures as converted and summed by the atlas.';

/** The sentence a source's terms ask to print under its figures, or null: only Eurostat's does (the US Census Bureau asks to be cited as the source, which the source line does). */
export function disclaimerFor(source: string | undefined): string | null {
  return source === 'eurostat-comext' ? MONTHLY_DISCLAIMER : null;
}

/**
 * The clause of a source note that says what the United States' export figures leave out: the Census Bureau's files count the goods
 * of foreign origin that leave again apart, and the atlas reads the domestic exports. Null for every other reporter and flow.
 */
export function domesticClause(source: string | undefined, flow: 'M' | 'X'): string | null {
  return source === 'census-trade-monthly' && flow === 'X' ? 'domestic exports (goods of foreign origin shipped out again are not counted)' : null;
}

/** The year's two totals of the United States' exports that a reporter carries (`foreign`): both positive numbers, or nothing. */
function foreignTotals(foreign: unknown): { b: number; d: number } | null {
  const f = foreign as { b?: unknown; d?: unknown } | null | undefined;
  return f && typeof f === 'object' && typeof f.b === 'number' && typeof f.d === 'number' && Number.isFinite(f.b) && Number.isFinite(f.d) && f.b > 0 && f.d > 0 ? { b: f.b, d: f.d } : null;
}

/**
 * The sentence under the figures of the United States' exports of a group whose goods of foreign origin shipped out again are a part of the Census
 * Bureau's exports (`foreign` of the reporter: the year's two totals, to all destinations, in thousand tonnes): what the series leave out and how much it
 * is. `name` is the group as the page names it, `flow` writes a figure as the site writes every flow. For a volume converted by the atlas (`est`) both
 * totals are estimates and say so. Empty when the field is missing or is not two positive numbers.
 */
export function foreignLine(name: string, base: number | string, foreign: unknown, unit: string, est: boolean, flow: (v: number, unit: string, est: boolean) => string): string {
  const t = foreignTotals(foreign);
  if (!t) return '';
  const fig = (kt: number) => `${est ? 'an estimated ' : ''}${flow(inUnit(kt, unit), unit, est)} ${unit}`;
  return `Not counted here: the exports of goods of foreign origin shipped out again, which the Census Bureau records apart. For ${name} they were ${fig(t.b)} in ${base}, to all destinations, against ${fig(t.d)} of domestic exports.`;
}

/** What the cells of a converted figure say under it: the atlas converted a volume to tonnes with a density, so the figure is an estimate. */
export const ESTIMATE = 'Atlas estimate';

/**
 * The note of the source line of a figure that is a volume converted by the atlas: where the volume comes from, what the atlas did to it (the factor in
 * words, as the file gives it), and that the result is an estimate. The Census Bureau is credited in the same line (the source ids are `atlas` and the Bureau's).
 */
export function volumeNote(label: string, flow: 'M' | 'X', how: string | undefined, clause: string | null = null): string {
  const side = flow === 'M' ? 'imports by country of origin' : 'exports by country of destination';
  return `${label}, ${side}; ${clause ? `${clause}; ` : ''}volume of the Census Bureau converted to tonnes by the atlas${how ? ` (${how})` : ''} and summed by the atlas; ${ESTIMATE}`;
}

/** The title of a cell of an estimate: what the atlas did, in words. */
export function volumeTitle(how: string | undefined): string {
  return `${ESTIMATE}: volume converted to tonnes${how ? ` (${how})` : ''}, printed to two significant digits`;
}

/** The line under the note of a block whose figures are a volume converted to tonnes: the note above says net mass, and these figures are not. */
export function volumeLine(how: string | undefined): string {
  return `${ESTIMATE}: the quantities of this reporter are volumes, not net mass, converted to tonnes${how ? ` (${how})` : ''} and printed to two significant digits.`;
}

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** Months since year 0 of "YYYY-MM": the order and the distance of two months. */
export function monthNumber(m: string): number {
  return Number(m.slice(0, 4)) * 12 + Number(m.slice(5, 7)) - 1;
}

/** The month `i` months after `from` ("2024-11", 3 -> "2025-02"); `i` may be negative. */
export function monthAt(from: string, i: number): string {
  const t = monthNumber(from) + i;
  return `${Math.floor(t / 12)}-${String((t % 12) + 1).padStart(2, '0')}`;
}

/** "2026-09" -> "Sep 2026". */
export function monthLabel(m: string): string {
  return `${MON[Number(m.slice(5, 7)) - 1]} ${m.slice(0, 4)}`;
}

/**
 * "−2.1%", "+4.8%", "0.0%", "—" for no figure: one decimal, and a change that rounds to zero carries no sign. A change of two estimates (`est`) is
 * printed to two significant digits ("+330%", "−12%", "+4.5%", "−0.36%"): it is not more exact than the sums it is computed from.
 */
export function signedPct(p: number | null | undefined, est = false): string {
  if (p == null || !Number.isFinite(p)) return '—';
  if (est) {
    const r = Number(Math.abs(p).toPrecision(2));
    return `${r === 0 ? '' : p > 0 ? '+' : '−'}${r.toFixed(r === 0 ? 0 : Math.max(0, 1 - Math.floor(Math.log10(r))))}%`;
  }
  const r = Math.round(Math.abs(p) * 10) / 10;
  return `${r === 0 ? '' : p > 0 ? '+' : '−'}${r.toFixed(1)}%`;
}

/**
 * The series of a monthly file that speak for a lane: what the destination declared it imported from the origin (`f` "M"), or what
 * the origin declared it exported to the destination (`f` "X"). More than one series can belong to a lane (one for each reporter).
 */
export function laneSeries(file: Pick<LanesMonthlyFile, 'series'>, lane: { o: string; d: string }): MonthlySeries[] {
  return file.series.filter((s) => (s.f === 'M' ? s.r === lane.d && s.p === lane.o : s.r === lane.o && s.p === lane.d));
}

const has = (x: number | null | undefined): x is number => typeof x === 'number' && Number.isFinite(x);

/** Whether a series has figures enough to be drawn: three months or more. */
export function enough(v: (number | null)[]): boolean {
  return v.filter(has).length >= 3;
}

/** What `len` months hold: how many of them have a figure, the sum of those (null when none has one), and the first and the last month of the window. */
export interface WindowSum {
  n: number;
  sum: number | null;
  first: string;
  last: string;
}

/**
 * The `len` months that end with `last` of a series that starts at `from`: the months that have a figure are counted and added, a month with no record
 * adds nothing (it is not a zero), and a month before the start or after the end of the series has no figure. The window ends where the reporter's own
 * months end, not where the series does.
 */
export function windowSum(v: (number | null)[], from: string, last: string, len = 12): WindowSum {
  const end = monthNumber(last) - monthNumber(from);
  const first = monthAt(last, 1 - len);
  if (!Number.isFinite(end)) return { n: 0, sum: null, first, last };
  let n = 0;
  let sum = 0;
  for (let i = end - len + 1; i <= end; i++) {
    const x = v[i];
    if (has(x)) {
      n++;
      sum += x;
    }
  }
  return { n, sum: n > 0 ? sum : null, first, last };
}

/** The twelve months that end with the reporter's latest month `to`. */
export function last12(v: (number | null)[], from: string, to: string): WindowSum {
  return windowSum(v, from, to, 12);
}

/**
 * The base year as the reporter declared it: the sum the file gives (`b`, read from the year-to-date fields of the Bureau's file of December, which
 * adds the months that have a record) counts as the whole year, else the sum of the months of January to December that have a figure.
 */
export function baseYear(s: Pick<MonthlySeries, 'v' | 'b'>, from: string, base: number): WindowSum {
  if (typeof s.b === 'number' && Number.isFinite(s.b)) return { n: 12, sum: s.b, first: `${base}-01`, last: `${base}-12` };
  return windowSum(s.v, from, `${base}-12`, 12);
}

/** How many months of the file come before the reporter's own first month (the values there are `null`): 0 unless the reporter says `from`. */
export function leadOf(file: { from: string }, rep: { from?: string }): number {
  return rep.from ? Math.max(0, monthNumber(rep.from) - monthNumber(file.from)) : 0;
}

/** `a` against `b` in per cent; null unless both are numbers and `b` is above zero. */
export function changePct(a: number | null | undefined, b: number | null | undefined): number | null {
  return has(a) && has(b) && b > 0 ? (a / b - 1) * 100 : null;
}

/**
 * The last twelve months against the base year, each as the sum of the months that have a figure: null unless both windows hold a figure and the base
 * year's sum is above zero.
 */
export function windowChange(last: WindowSum, base: WindowSum): number | null {
  return last.n >= 1 && base.n >= 1 ? changePct(last.sum, base.sum) : null;
}

/** The words of the cell of a sum that no month backs. */
export const NONE_RECORDED = 'none recorded';

/** What the cell of a sum prints in place of a number: a month of an estimate can lack a density, so an estimate is not said to be unrecorded. */
export function noneText(est = false): string {
  return est ? 'no figure' : NONE_RECORDED;
}

/** "9 of 12 months": how many of the twelve months of a window have a figure. */
export const monthCount = (n: number) => `${n} of 12 months`;

/** The count a table row prints under a sum of fewer than twelve months, without the word the column's header supplies ("9 of 12"): the word is read aloud only. */
export const monthCountShort = (n: number) => `${n} of 12`;

/**
 * The line under the sum of the last twelve months: the months it covers when all twelve have a figure ("Oct 2025 to Sep 2026"), else how many have
 * ("9 of 12 months to Sep 2026"). A converted volume says it is an estimate first.
 */
export function lastLine(w: WindowSum, est = false): string {
  if (w.n === 12) return est ? ESTIMATE : `${monthLabel(w.first)} to ${monthLabel(w.last)}`;
  return `${est ? `${ESTIMATE}, ` : ''}${monthCount(w.n)} to ${monthLabel(w.last)}`;
}

/** The line under the sum of the base year: "Jan to Dec 2024" when all twelve months have a figure, else "7 of 12 months of 2024". */
export function baseLine(w: WindowSum, base: number | string, est = false): string {
  if (w.n === 12) return est ? ESTIMATE : `Jan to Dec ${base}`;
  return `${est ? `${ESTIMATE}, ` : ''}${monthCount(w.n)} of ${base}`;
}

/**
 * The title of the cell of a sum: the figure and the line under it, then what the atlas did; a window with no figure says that no quantity is recorded
 * (no figure, for an estimate) and that no sum is shown. `fig` is the sum as printed, `who` the reporter, `span` the window ("the 12 months to Sep 2026").
 */
export function sumTitle(w: WindowSum, line: string, fig: string, who: string, span: string, calc: string, est = false): string {
  return w.n > 0 ? `${fig}, ${line}. ${calc}` : `${who} has ${est ? 'no figure' : 'no quantity recorded'} for ${span} (${monthCount(0)}), so no sum is shown`;
}

/** The header of the base-year column of a table, and what a sentence calls that year: "2024 as declared", and for figures that are volumes converted by the atlas, "2024, same source". */
export function baseHead(base: number | string, est = false): string {
  return est ? `${base}, same source` : `${base} as declared`;
}

/**
 * What a row of the table says of its base year when the column is not in view: "2024 as declared 3.2 Mt", "... 3.2 Mt, 7 of 12 months", or that no
 * quantity is recorded (no figure, for an estimate) and no sum is shown. For an estimate the year is "2024, same source" and the figure is named an Atlas estimate.
 */
export function declaredBase(w: WindowSum, base: number | string, fig: string, who: string, est = false): string {
  if (w.n === 0) return `${baseHead(base, est)}: ${who} has ${est ? 'no figure' : 'no quantity recorded'} for the 12 months of ${base} (${monthCount(0)}), so no sum is shown`;
  return `${baseHead(base, est)}${est ? `: ${ESTIMATE}` : ''} ${fig}${w.n < 12 ? `, ${monthCount(w.n)}` : ''}`;
}

/**
 * The title of the change: both sums are of the months with a quantity recorded, and the counts when either is under twelve. `against` names the base
 * ("2024", "2024, same source"). The change of two estimates is worked out on the sums before they are rounded to two significant digits.
 */
export function changeTitle(last: WindowSum, base: WindowSum, against: string, who: string, est = false): string {
  const counts = last.n < 12 || base.n < 12 ? `; ${monthCount(last.n)} against ${monthCount(base.n)}` : '';
  return `Atlas calc: the last 12 months against ${against}, both sums of the months with a quantity recorded in the monthly figures of ${who}${counts}${est ? '. Computed from the sums before they are rounded to two significant digits' : ''}`;
}

/** A run of consecutive months with no figure: the first and the last month and how many. */
export interface GapRange {
  from: string;
  to: string;
  count: number;
}

/**
 * The months with no figure among the last `n` months up to `to` (a month past the end of the series has none), as runs of consecutive months, in
 * order. The months before the file's first month are not months of the series.
 */
export function gapRanges(v: (number | null)[], from: string, to: string, n: number): GapRange[] {
  const end = monthNumber(to) - monthNumber(from);
  const out: GapRange[] = [];
  for (let i = Math.max(0, end - n + 1); i <= end; i++) {
    if (has(v[i])) continue;
    const last = out[out.length - 1];
    if (last && monthNumber(last.to) === monthNumber(from) + i - 1) {
      last.to = monthAt(from, i);
      last.count++;
    } else out.push({ from: monthAt(from, i), to: monthAt(from, i), count: 1 });
  }
  return out;
}

/**
 * The line under the chart of a block that names the months with no figure: a single month by its name, a run as "Mar 2025 to Apr 2025", with the
 * count from three months on. A reporter whose figures are an estimate says "No figure" (a month can lack a density); every other says that no quantity is
 * recorded. `who` is the reporter's name where a block has more than one line. Empty when no month lacks a figure.
 */
export function gapText(ranges: GapRange[], est = false, who?: string): string {
  if (!ranges.length) return '';
  const run = (r: GapRange) => (r.count === 1 ? monthLabel(r.from) : `${monthLabel(r.from)} to ${monthLabel(r.to)}${r.count >= 3 ? ` (${r.count} months)` : ''}`);
  return `${est ? 'No figure' : 'No quantity recorded'}${who ? `, ${who}` : ''}: ${ranges.map(run).join(', ')}`;
}

/**
 * The line of the share of a series' mass that UN Comtrade estimated (`e12`, `eb`: 0 to 1; each is written only where it is at least 0.005): the parts
 * that are there, in per cent with one decimal; empty when neither is.
 */
export function estimatedWeights(e12: number | undefined, eb: number | undefined, base: number | string): string {
  const parts = [has(e12) ? `${sharePct(e12)} % of the mass of the last 12 months` : '', has(eb) ? `${sharePct(eb)} % of ${base}` : ''].filter(Boolean);
  return parts.length ? `UN Comtrade estimated part of these net weights: ${parts.join(', ')}.` : '';
}

/**
 * The words UN Comtrade asks for under its figures, then the name of the dataset as the registry gives it: "UN Comtrade. Monthly merchandise trade of
 * India (HS, imports by partner)". The registry's leading "UN Comtrade, " is the first of the two; the rest of the name is printed as the registry has it.
 * Only the credit when the registry has no name that starts so.
 */
export function comtradeCredit(name: string | undefined): string {
  const rest = (name ?? '').replace(/^UN Comtrade,\s*/, '').trim();
  return name?.startsWith('UN Comtrade, ') && rest ? `UN Comtrade. ${rest[0].toUpperCase()}${rest.slice(1)}` : 'UN Comtrade.';
}

/** The file's thousand tonnes in the unit of the lane page: million tonnes for "Mt", unchanged otherwise. */
export function inUnit(kt: number, unit: string): number {
  return unit === 'Mt' ? kt / 1000 : kt;
}

/** "2026-12-15" -> "15 Dec 2026"; empty when the text is not a date. */
export function dayText(day: string | null | undefined): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(day ?? '');
  return m ? `${Number(m[3])} ${MON[Number(m[2]) - 1]} ${m[1]}` : '';
}

/** "2026-12-15" -> "accessed 15 Dec 2026": the date the dataset was read, as the source line states it; empty when there is none. */
export function readText(read: string | null | undefined): string {
  const d = dayText(read);
  return d ? `accessed ${d}` : '';
}

/** "read by hand on 3 Dec 2026": a reporter whose figures nothing refreshes (UN Comtrade's India) says when a person read them; "read by hand" alone when the date is not one. */
export function readByHand(read: string | null | undefined): string {
  const d = dayText(read);
  return d ? `read by hand on ${d}` : 'read by hand';
}

/**
 * The months the source posted again that the atlas has not read again yet, with the date of the file whose figures the page shows
 * ("Mar 2025, Apr 2025: figures of the file read on 5 Dec 2026"); empty when there is none. Months of one reading are named together.
 * `within` keeps the months of a window (the last twelve months of a sum).
 */
export function staleText(stale: Record<string, string> | undefined, within?: (month: string) => boolean): string {
  const by = new Map<string, string[]>();
  for (const m of Object.keys(stale ?? {}).sort()) if (!within || within(m)) by.set(stale![m], [...(by.get(stale![m]) ?? []), monthLabel(m)]);
  return [...by.entries()].map(([d, ms]) => `${ms.join(', ')}: figures of the file read on ${dayText(d)}`).join('; ');
}

/**
 * The note of the source line of a block: the group and the flow, what the atlas did to the figures, the date the dataset was read, and the months that
 * the atlas has not read again. A reading by hand (UN Comtrade's India) says on which day a person read it and that the net weight is as UN Comtrade gives
 * it, declared or estimated by UN Comtrade; the Census Bureau's exports are domestic exports; a converted volume is an estimate. `who` names the reporter.
 */
export function sourceNote(label: string, rep: Pick<MonthlyReporter, 's' | 'hand' | 'est' | 'how' | 'read'>, flow: 'M' | 'X', unit: string, stale: string, who: string): string {
  if (rep.hand) return [`${label}, imports by country of origin`, readByHand(rep.read), `net weight as UN Comtrade gives it for the declarations of ${who} (declared, or estimated by UN Comtrade where it says so), summed by the atlas`, stale].filter(Boolean).join('; ');
  const clause = domesticClause(rep.s, flow);
  const what = rep.est
    ? volumeNote(label, flow, rep.how, clause)
    : `${label}, ${flow === 'M' ? 'imports by country of origin' : 'exports by country of destination'}; ${clause ? `${clause}; ` : ''}converted to ${unit} and summed by the atlas`;
  return [what, readText(rep.read), stale].filter(Boolean).join('; ');
}

/**
 * The readings of a lane in the order the page shows them: what the importer declared first, what the exporter declared second. A lane with one
 * reading keeps it; the order of two never depends on which end is the United States.
 */
export function arrangeReadings<T extends { s: { f: 'M' | 'X' } }>(rows: T[]): T[] {
  return [...rows].sort((a, b) => Number(a.s.f === 'X') - Number(b.s.f === 'X'));
}

/** The stroke of the second line of a chart that draws the two declarations of a lane (px: dash, gap): the lines are told apart by it, not by colour. */
export const EXPORT_DASH = [5, 4];

/** The name of one line of the chart of a lane with two declarations, and of its row. */
export function declaredBy(name: string): string {
  return `Declared by ${name}`;
}

/**
 * The note of a lane with two declarations: each country's figures are its own, not reconciled and not averaged, and not added to the yearly
 * CEPII BACI figure. It claims no cause for a difference.
 */
export function twoNote(base: number | string, estimate = false): string {
  const what = estimate ? `in net mass, except where marked ${ESTIMATE} (a volume), and all modes of transport` : 'in net mass and all modes of transport';
  return `Customs statistics of each country, ${what}. Each country declares its own trade; the two figures are not reconciled and are not averaged. Neither is added to the CEPII BACI figure of ${base}.`;
}

/**
 * The months a chart of several declarations spans: from the earliest first month of any of them (`lead` months after the file's `from`) to the latest
 * last month; the number of months and the lead.
 */
export function chartSpan(file: { from: string }, reps: { from?: string; to: string }[]): { lead: number; span: number } {
  const lead = Math.min(...reps.map((r) => leadOf(file, r)));
  const end = Math.max(...reps.map((r) => monthNumber(r.to)));
  return { lead, span: end - monthNumber(file.from) + 1 - lead };
}

/**
 * The stretches of a series where it has no figure between two figures, as [the x of the figure before, the x of the figure after]: the chart does not
 * join them. Months before the first figure and after the last are not stretches (nothing is drawn there).
 */
export function nullGaps(values: (number | null)[], x: number[]): [number, number][] {
  const out: [number, number][] = [];
  let before = -1;
  for (let i = 0; i < values.length; i++) {
    if (!has(values[i])) continue;
    if (before >= 0 && i - before > 1) out.push([x[before], x[i]]);
    before = i;
  }
  return out;
}

/** One reading as the table behind a monthly chart needs it: the reporter's name (given where the chart has several), whether its figures are estimates, its values and its own first and last month as positions in the file. */
export interface NoteSeries {
  who?: string;
  est: boolean;
  v: (number | null)[];
  first: number;
  last: number;
}

/**
 * What the table behind a monthly chart says of each month (its Note column), for the `span` months that start `lead` months after the file's first: where
 * a reporter has no figure in a month of its own window, the words of the block ("none recorded"; "no figure" for an estimate), and a month of an
 * estimate that has a figure is named an Atlas estimate. A chart of several readings names the reporter before each note. A month outside a reporter's own
 * window has no note.
 */
export function monthNotes(series: NoteSeries[], lead: number, span: number): (string | undefined)[] {
  return Array.from({ length: span }, (_, i) => {
    const at = lead + i;
    const parts = series.flatMap((s) => {
      if (at < s.first || at > s.last) return [];
      const word = has(s.v[at]) ? (s.est ? ESTIMATE : '') : noneText(s.est);
      return word ? [s.who ? `${declaredBy(s.who)}: ${word}` : word] : [];
    });
    return parts.length ? parts.join('; ') : undefined;
  });
}

/**
 * The sentence of a series whose base-year sum lies outside the band of the comparison with the yearly flows (`x`: the declared sum over the raw CEPII
 * BACI sum of the pair, printed with two decimals; `xk`: that CEPII BACI sum, in thousand tonnes, `ref` as printed with its unit). The file carries both or neither. It claims no cause:
 * `said` is what the pair's own warning says that its yearly figure probably is ("counted twice", "too high"), and the line then says the same instead of "does not establish why".
 * `as`: the box that holds that warning, for a page that prints it (the lane's).
 */
export function xLine(base: number, reporter: string, x: number, estimate: boolean, ref: string, said?: string, as = ', as the note on the customs data says'): string {
  const who = estimate ? 'that the atlas estimates from the volume declared by' : 'declared by';
  return `The ${base} figure ${who} ${reporter} is ${x.toFixed(2)} times the ${ref} that CEPII BACI has for the pair (the atlas's extract, all modes); ${said ? `the CEPII BACI figure is probably ${said}${as}` : 'the atlas does not establish why'}.`;
}

/**
 * The footnote of the table's mark for such a series: the fact, without the figures of the row (they are the mark's hover text and accessible text). It
 * says "the base-year figure", not "the figure declared": a table of volumes converted by the atlas carries the mark too, and its figures are estimates.
 */
export const BAND_FOOTNOTE = 'The base-year figure lies outside the usual range around the CEPII BACI figure of the pair; the atlas does not establish why.';

/**
 * The footnote of a table by the rows that have the mark: `BAND_FOOTNOTE`, except for the partners whose CEPII BACI figure has a warning of its own (`said`: "counted twice"),
 * which it names with what the warning says.
 */
export function bandFootnote(marked: { name: string; said?: string }[]): string {
  const by = new Map<string, string[]>();
  for (const { name, said } of marked) if (said) by.set(said, [...(by.get(said) ?? []), name]);
  if (!by.size) return BAND_FOOTNOTE;
  const known = [...by].map(([said, names]) => `for ${names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}` : names[0]}, the CEPII BACI figure is probably ${said}`);
  return `${BAND_FOOTNOTE.slice(0, BAND_FOOTNOTE.indexOf(';'))}: ${[...known, ...(marked.some((r) => !r.said) ? ['for the others, the atlas does not establish why'] : [])].join('; ')}.`;
}

// ---------------------------------------------------------------- the commodity page's table

/** What the table says of the declarations it holds: said once under the table. */
export const MONTHLY_DEFINITION = "Each reporter declares its own trade: the figures are not reconciled with the other side's and are not added to the BACI flows.";

/** The rows a table shows before "Show all". */
export const ROWS_SHOWN = 10;

/** The groups of a commodity page that have a monthly file, in the page's order; none when the index is missing or is not a list of groups. */
export function shownGroups(index: { groups: string[] } | null | undefined, groups: string[] | undefined): string[] {
  return index && Array.isArray(index.groups) ? (groups ?? []).filter((g) => index.groups.includes(g)) : [];
}

const MONTH_TEXT = /^\d{4}-\d{2}$/;

/**
 * A group file as the blocks read it, or null: JSON that is well formed and has another shape (an error page that a server answers with a 200, a file of
 * another version) is no file. The blocks read these fields with no further check, so a file without them is refused here and the block is not drawn.
 */
export function asMonthlyFile(x: unknown): LanesMonthlyFile | null {
  const f = x as Partial<LanesMonthlyFile> | null;
  if (!f || typeof f !== 'object') return null;
  if (typeof f.group !== 'string' || (f.unit !== 'Mt' && f.unit !== 'kt') || typeof f.base !== 'number' || typeof f.from !== 'string' || !MONTH_TEXT.test(f.from)) return null;
  if (!Array.isArray(f.reporters) || !Array.isArray(f.series)) return null;
  const reporters = f.reporters.every((r) => !!r && typeof r.r === 'string' && (r.f === 'M' || r.f === 'X') && typeof r.s === 'string' && typeof r.to === 'string' && MONTH_TEXT.test(r.to));
  const series = f.series.every((s) => !!s && typeof s.r === 'string' && (s.f === 'M' || s.f === 'X') && typeof s.p === 'string' && Array.isArray(s.v));
  return reporters && series ? (f as LanesMonthlyFile) : null;
}

/** The reporters of a file that are blocs of countries (a name and a coverage) and have series: the chips of the table. */
export function blocReporters<R extends { r: string; f: string; name?: string; cover?: unknown }>(file: { reporters: R[]; series: { r: string; f: string }[] }): R[] {
  return file.reporters.filter((r) => r.name != null && r.cover != null && file.series.some((s) => s.r === r.r && s.f === r.f));
}

/** "European Union (27), imports": the label of a chip. */
export function reporterLabel(rep: { name?: string; r: string; f: string }): string {
  return `${rep.name ?? rep.r}, ${rep.f === 'M' ? 'imports' : 'exports'}`;
}

/** One partner of a bloc: its last twelve months, its base year and its 24-month line, as the reporter declared them. */
export interface PartnerRow {
  p: string;
  v: (number | null)[];
  x?: number;
  /** the CEPII BACI figure of the pair in thousand tonnes, given with `x` */
  xk?: number;
  /** the shares (0 to 1) of the mass of the last twelve months and of the base year that UN Comtrade estimated (India's series) */
  e12?: number;
  eb?: number;
  /** the months that have a figure among the twelve that end with the reporter's latest month: how many, and their sum */
  last: WindowSum;
  /** the same for the base year (all twelve when the file gives the year's sum) */
  base: WindowSum;
  change: number | null;
  /** the last 24 months up to the reporter's last month (null where there is no figure) */
  trend: (number | null)[];
  /** the month of the first value of `trend` */
  trendFrom: string;
}

/**
 * The rows of a table in the order it prints them: by the sum of the last twelve months, the largest first, ties by partner code; a row with no month
 * recorded among the twelve comes after the rows that have a sum, in the order of the base year's sum (a row with neither last), ties by partner code.
 */
export function orderRows<T extends { p: string; last: WindowSum; base: WindowSum }>(rows: T[]): T[] {
  const byCode = (a: T, b: T) => (a.p < b.p ? -1 : a.p > b.p ? 1 : 0);
  const rank = (r: T) => (r.last.n > 0 ? 0 : 1);
  const size = (r: T) => (r.last.n > 0 ? r.last.sum : r.base.sum) ?? -1;
  return [...rows].sort((a, b) => rank(a) - rank(b) || size(b) - size(a) || byCode(a, b));
}

/**
 * The partner rows of one bloc reporter of a file: its series, each with the sums the table prints. Each sum is of the months that have a figure, with
 * their count. Ordered by `orderRows`. The sum of partners is never made.
 */
export function partnerRows(file: Pick<LanesMonthlyFile, 'from' | 'base' | 'series'>, rep: { r: string; f: string; to: string; from?: string }): PartnerRow[] {
  const end = monthNumber(rep.to) - monthNumber(file.from);
  const lead = leadOf(file, rep);
  const rows = file.series
    .filter((s) => s.r === rep.r && s.f === rep.f)
    .map((s): PartnerRow => {
      const last = last12(s.v, file.from, rep.to);
      const base = baseYear(s, file.from, file.base);
      const lo = Math.max(lead, end - 23);
      const trend = Array.from({ length: end - lo + 1 }, (_, i) => (has(s.v[lo + i]) ? (s.v[lo + i] as number) : null));
      return {
        p: s.p,
        v: s.v,
        x: s.x,
        xk: s.xk,
        e12: s.e12,
        eb: s.eb,
        last,
        base,
        change: windowChange(last, base),
        trend,
        trendFrom: monthAt(file.from, lo),
      };
    });
  return orderRows(rows);
}

/** "2,263.5": a total as the file gives it, with a thousands separator and no figure that the file does not have. */
export function totalText(tot: number): string {
  return new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 }).format(tot);
}

/** "20.6": a share of the file (0 to 1) as a percentage with one decimal. */
export function sharePct(v: number): string {
  return (Math.round(v * 1000) / 10).toFixed(1);
}

/** The pairs a table covers, in words: "Pairs whose exporter is the United States", or the bloc as importer or exporter. */
function coverLead(rep: { name?: string; r: string; f: string }): string {
  const us = rep.r === 'USA' || rep.r === 'IND';
  const country = rep.r === 'IND' ? 'India' : 'the United States';
  const who = rep.r === 'EU27' && rep.f === 'M' ? 'importer is a member state of the European Union and whose exporter is outside it' : us ? `${rep.f === 'M' ? 'importer' : 'exporter'} is ${country}` : null;
  return who ? `Pairs whose ${who}` : `Pairs with ${rep.name ?? rep.r} as ${rep.f === 'M' ? 'importer' : 'exporter'}`;
}

/** What the share of a table is a share of: the atlas's yearly flows of the group, which are CEPII BACI with the atlas's own corrections and estimates. */
const COVER_BASIS = "(CEPII BACI with the atlas's corrections and estimates)";

/** The share of a table: "Pairs whose exporter is the United States are 20.6 % of the 2,263.5 Mt of the atlas's yearly flows for crude oil in 2024 (...)". */
function coverShare(rep: { name?: string; r: string; f: string; cover: { v: number; y: number; tot: number } }, label: string, unit: string): string {
  return `${coverLead(rep)} are ${sharePct(rep.cover.v)} % of the ${totalText(rep.cover.tot)} ${unit} of the atlas's yearly flows for ${label} in ${rep.cover.y} ${COVER_BASIS}`;
}

/** Whose declarations a table gives, and that it covers no other pair. */
export function coverRule(rep: { r: string; f: string }): string {
  const us = rep.r === 'USA' || rep.r === 'IND';
  const decl = us ? `the declarations of the ${rep.f === 'M' ? 'importer' : 'exporter'}` : rep.f === 'M' ? 'the declarations of the importers' : 'the declarations of the exporters';
  return `The table gives ${decl}; it covers no other pair.`;
}

/**
 * The line under a table (an Atlas calc from the reporter's `cover`): what share of the atlas's yearly flows of the group the pairs of the table are, and
 * that the table covers no other pair. Said even when the share is small: silence would suggest that the table covers the commodity. `said`: a table above it
 * on the page has the same rule, which is printed once, there.
 */
export function coverText(rep: { name?: string; r: string; f: string; cover: { v: number; y: number; tot: number } }, label: string, unit: string, said = false): string {
  return `${coverShare(rep, label, unit)}.${said ? '' : ` ${coverRule(rep)}`}`;
}

/** The title of that line: its share, said as a calculation. */
export function coverTitle(rep: { name?: string; r: string; f: string; cover: { v: number; y: number; tot: number } }, label: string, unit: string): string {
  return `Atlas calc: ${coverShare(rep, label, unit)}`;
}
