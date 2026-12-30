/** CSV of a ranked country table (the `RankedBars` component): every row of the table, not only the rows on screen. */
import type { Ranked } from '../types';
import { commodityMeta, countryName, sourceLabel } from './data';
import { atlasKind, sig2 } from './format';
import { ATLAS_LICENCE, downloadCsv, licenceColumn, licenceOf, licenceTexts, publisherOf, slug, sourceColumn, sourceName, toCsv } from './csv';
import { licenceShort } from './licence';
import { gapLabel, gapNote } from './gapRow';
import { joined, pieces } from './notesOnce';
import { worldNote } from './worldTotal';
import { selection } from './store';

/** The title of the section a table sits in ("Top exporters"), read from the page when the button is pressed: RankedBars is not given it. */
export function tableTitle(from: Element | null): string {
  // the section's own words: the title bar may also hold a year or a note on its right
  return from?.closest('.section')?.querySelector('.section-title > span')?.textContent?.trim() ?? '';
}

/** The commodity of the open page, "" when the page is not a commodity's. */
function pageCommodity(): string {
  const s = selection.peek();
  return s?.kind === 'commodity' ? (commodityMeta(s.id)?.name ?? s.id) : '';
}

/** The registry sources an Atlas estimate or conversion is computed from, named in the table's note ("CEPII BACI 2024", "USGS MCS 2026"). */
const INPUTS: [RegExp, string][] = [
  [/CEPII BACI|\bBACI\b/, 'baci'],
  [/World Bank Pink Sheet|\bPink Sheet\b/, 'wb-pink'],
  [/\bUSGS\b/, 'usgs-mcs'],
  [/\bUSDA\b/, 'usda-psd'],
  [/\bFAOSTAT\b/, 'faostat'],
];
const inputsOf = (note: string): string[] => INPUTS.filter(([re]) => re.test(note)).map(([, id]) => id);

/** The registry sources a CSV of this table rests on: the table's own, and for an Atlas estimate or conversion the sources it is computed from. */
export function rankedSources(data: Ranked): string[] {
  return [...new Set([data.s, ...(data.srcs ?? []), ...(atlasKind(data) ? inputsOf(data.n ?? '') : []), ...(data.worldSrc ? [data.worldSrc] : [])])];
}

/** The note of an Atlas estimate or conversion, as the page prints it, without the caveat the page shows apart. */
function methodOf(data: Ranked): string {
  let n = data.n ?? '';
  if (data.caveat) n = n.replace(` · ${data.caveat}`, '').replace(data.caveat, '');
  return n.replace(/\s*·\s*$/, '').trim();
}

/**
 * Sources that a page quotes in a sentence beside its own figures and of which no file is offered: registry entries `comtrade-mirror`, `office-des-changes` and
 * `ocp-reference-document` (what is known of a cargo counted twice), and the estimates that EIA bases on Vortexa tanker tracking data (Iran's crude oil exports, registry entry
 * `eia-cab`). A file leaves out the sentences that name one of them. The first sentence of a text on a cargo counted twice says what is wrong with the figure and names none
 * (pipeline/trade/caveats.py).
 */
const RESERVED = /Vortexa|tanker tracking/i;
const QUOTED = /\bUN Comtrade\b|\bOffice des Changes\b|\bOCP S\.A\b|Vortexa|tanker tracking/i;
export const forFile = (text: string): string => (QUOTED.test(text) ? joined(pieces(text).filter((p) => !QUOTED.test(p.text))) : text);

/**
 * The warning that goes into the CSV, in the note of the total row. One that rests on the estimates of `RESERVED` gives way to its short form, or to nothing where the table
 * has none: without them the rest of it would say another thing.
 */
export function csvCaveat(data: Pick<Ranked, 'caveat' | 'caveatShort'>): string | undefined {
  if (!data.caveat || !RESERVED.test(data.caveat)) return data.caveat && forFile(data.caveat);
  return data.caveatShort && !RESERVED.test(data.caveatShort) ? data.caveatShort : undefined;
}

export function rankedCsv(data: Ranked, title: string): { file: string; text: string } {
  const kind = atlasKind(data);
  const eu = data.scope === 'EU';
  const world = data.world;
  const commodity = pageCommodity();
  // the table is shares of the world, or (the EU member states) of the total of the 27: the column and the total row say which
  const head = ['commodity', 'table', 'rank', 'country_code', 'country', 'year', 'value', 'unit', eu ? 'share_of_eu_total_pct' : data.shareOf ? 'share_of_total_pct' : 'share_of_world_pct', 'estimate', 'note', 'source', 'licence'];
  const share = (v: number) => (world ? ((v / world) * 100).toFixed(2) : '');
  const method = kind ? methodOf(data) : '';
  const inputs = kind ? inputsOf(data.n ?? '') : [];
  const lic = licenceColumn();
  const src = sourceColumn();
  // what the page says of the year: the forecast of a marketing year in progress, the estimate of the one before
  const year = data.yk ? `${data.y} ${data.yk}` : data.y;
  const out: (string | number | null)[][] = [];
  const line = (rank: number | '', iso: string, name: string, v: number, est: boolean, note: string, conv = false, rowSrc?: string) => {
    const own_s = rowSrc ?? data.s; // a table whose rows come from different sources (`srcs`): each row's own
    const own = est || kind === 'est';
    // a row the atlas estimated inside another source's table: say so in both columns, and give the atlas licence too
    const rowEst = est && kind !== 'est';
    // a row the atlas converted inside another source's table (the United States in the EIA LPG table)
    const rowConv = conv && !est && !kind;
    // an Atlas estimate or conversion carries its method and inputs on every row, as the page carries them in the table note
    const text = [note, method].filter(Boolean).join(' | ');
    const [full, short] = kind
      ? [`${ATLAS_LICENCE}; ${kind === 'conv' ? 'converted' : 'computed'} from ${inputs.map((i) => `${publisherOf(i)}: ${licenceShort(licenceOf(i))}`).join('; ') || 'the sources named in the note'}`, undefined]
      : rowEst
        ? licenceTexts([own_s], `; the estimate: ${ATLAS_LICENCE}`)
        : rowConv
          ? licenceTexts([own_s], `; the conversion: ${ATLAS_LICENCE}`)
          : licenceTexts([own_s]);
    out.push([
      commodity, title, rank, iso, name, year, own ? sig2(v) : v, data.u, share(v), own ? 'Atlas estimate' : kind === 'conv' || rowConv ? 'Atlas conversion' : '', text,
      src(
        kind
          ? sourceName('atlas', `${kind === 'conv' ? 'converted' : 'computed'} from ${inputs.map(sourceLabel).join(' and ') || 'the sources named in the note'}`)
          : sourceName(own_s, rowEst ? 'row is an Atlas estimate' : rowConv ? 'row is an Atlas conversion' : undefined),
        kind ? sourceName('atlas') : undefined,
      ),
      lic(full, short),
    ]);
  };
  data.rows.forEach((r, i) => line(i + 1, r.c, r.name ?? countryName(r.c), r.v, !!r.est, forFile(r.n ?? ''), !!r.conv, r.s));
  const other = data.other && data.other > 0 ? data.other : 0;
  if (other) line('', '', 'Other countries (as published)', other, false, "the source's own line");
  // what the world total holds beyond the rows and that line, when it is 0.05% of the world or more (as the table prints it)
  const gap = world ? world - data.rows.reduce((a, r) => a + r.v, 0) - other : 0;
  if (world && gap > world * 5e-4) line('', '', gapLabel(data, true), gap, false, eu ? 'the EU total minus the member states listed' : gapNote(data));
  // the total row also carries the warning that holds for the whole table (trade hubs, re-exports), which the page prints apart from the note
  const base = eu ? 'sum of the 27 member states, the base of the shares' : 'sum the shares are of';
  if (world && data.worldSrc) {
    // a world total the table takes from a source (or the sum of that source's lines) is not an estimate of the atlas: the figure as the file holds it
    out.push([
      commodity, title, '', 'WLD', 'World', year, world, data.u, share(world), '', [worldNote(data), csvCaveat(data)].filter(Boolean).join(' | '),
      src(sourceName(data.worldSrc, data.worldSum ? 'sum made by the atlas' : undefined), publisherOf(data.worldSrc)),
      lic(...licenceTexts([data.worldSrc])),
    ]);
  } else if (world) line('', eu ? 'EU27' : data.shareOf ? 'TOTAL' : 'WLD', eu ? 'EU total' : (data.shareOf ?? 'World'), world, false, [base, csvCaveat(data)].filter(Boolean).join(' | '), !!data.convWorld);
  // the title of a table often ends with its year ("Apparent consumption, 2024 (Atlas estimate)"): the file name does not say it twice
  const name = [commodity, title || 'table', title.includes(String(data.y)) ? '' : data.y].filter((x) => x !== '').join(' ');
  return { file: `commodity-flows-atlas-${slug(name)}.csv`, text: toCsv(head, out) };
}

export function downloadRanked(data: Ranked, from: Element | null) {
  const { file, text } = rankedCsv(data, tableTitle(from));
  downloadCsv(file, text);
}
