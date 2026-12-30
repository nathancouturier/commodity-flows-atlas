/// <reference types="vite/client" />
/**
 * Global picture of one commodity. First the key figures, then the top exporters and importers, then the main lanes (the main flows where the atlas maps no
 * lane); everything else is folded under its title and opens with one click. Each note is printed once (lib/commodityNotes.ts). The first part is drawn in
 * one go, once what stands in it has arrived, and each block that loads later keeps its place: nothing moves while the page loads.
 */
import { Fragment } from 'preact';
import { useEffect, useMemo, useState } from 'preact/hooks';
import type { CaveatsFile, Company, CommodityData, CommodityHistory, Fig, Flow, HistTable, LaneFile, Ranked } from '../../types';
import { catalogueSettled, loadOptional, loadHistory, commodityMeta, countryName, isCountry, sourceLabel } from '../../lib/data';
import { SMALL_BASE, largestChanges, rowName, tableAt, yearLabel, type Change } from '../../lib/tableYears';
import { FAMILY_COLOR, FAMILY_LABEL, atlasKind, fmt, fmtEst, fmtFlow, pct } from '../../lib/format';
import { inkOf } from '../../lib/palette';
import { GROUP_LABEL, LANE_GROUPS, caveatText, loadCaveats, loadLaneFile, loadPairs } from '../../lib/freight';
import { layers, select, toggleLayer, year } from '../../lib/store';
import { infraMatches, loadInfra, type InfraFeature } from '../../map/modules/infrastructure';
import { Section, Placeholder, Skeleton, Kpi, RankedBars, SourceLine, SourcesLine, RowBtn, ModeBadge, EstMark, FoldNote, FoldWait, AlertBanners, shortSource, useAlerts } from '../ui';
import { CompanyRows, linkedCompany } from '../Companies';
import LaneTable, { estimateBasis, estimatedShare, estimatedVolume, yearNote } from '../LaneTable';
import { EventList } from '../EventList';
import { openCommodity, useLoaded } from './shared';
import { PageGaps } from '../PageGaps';
import { InfraList } from './InfraList';
import { MetalFigures } from './MetalFigures';
import '../../styles/history-year.css';
import { PRICE_COVERAGE_NOTE, loadPriceFigures, lowerName, openPrices, priceFigures } from '../../lib/prices';
import { PriceFigure } from '../PriceFigure';
import { EnergyMonthly } from '../EnergyMonthly';
import { CoalBlocks } from '../CoalBlocks';
import { ProductBalance } from '../ProductBalance';
import { PaceBlock } from '../PaceBlock';
import { CommodityMonthly } from '../MonthlyTrade';
import AgriBlocks from '../AgriBlocks';
import { CsvAction } from '../CsvAction';
import { downloadFlows, flowSources } from '../../lib/blockCsv';
import { mixedShown } from '../../lib/mixedShown';
import { UNKNOWN_MODE, mixedModeText } from '../../lib/flowMode';
import { altKpi, exportsLabel } from '../../lib/pageFacts';
import { allCoalTag, flowDefinitions, hasSeveralSources, showsSourceTag } from '../../lib/flowSources';
import { allTables, furtherTitle, listText, pageTables, sectionTitle, type Kind, type Table } from '../../lib/commodityTables';
import { balanceTable, commodityNotes, ownNote, type PageNotes, type TableNotes } from '../../lib/commodityNotes';

/** Rows shown at first in the tables of exporters and importers, and in Main flows where it takes the place of the lanes: the others are under "Show all". */
const FIRST_ROWS = 5;
/** Rows shown at first in Main flows once its line is opened. */
const FLOW_ROWS = 10;

/**
 * Opens the bottom price drawer on this commodity's series. `none` is true once the price catalogue is
 * loaded and holds no series for the commodity: the button then says so instead of opening a chart.
 * `settled`: the catalogue has been read, or cannot be read.
 */
function usePriceDrawer(id: string): { open: () => void; none: boolean; settled: boolean } {
  const loaded = useLoaded(() => loadPriceFigures(), []);
  // prices/figures.json has an entry for every commodity that has a price series: the page does not load the whole index
  const figures = priceFigures.value;
  return { open: () => openPrices({ commodity: id }), none: figures !== null && !figures[id], settled: figures !== null || loaded === null };
}

type CompanyMap = Record<string, { producers?: Company[]; processors?: Company[]; traders?: Company[] }>;

type Shown = ReturnType<typeof tableAt>;

/**
 * Ranked table with what the page prints of its notes, each in one place: the source line, the warning, the notes on the series by year. The first table in
 * USDA PSD marketing years says what these years are.
 */
function RankedBlock(props: { data: Ranked; color?: string; hist?: HistTable; at?: number | null; said: TableNotes; limit?: number; wait?: boolean }) {
  const { data, said } = props;
  const shown = useMemo(() => ({ ...data, n: ownNote(data) || undefined }), [data]);
  return (
    <>
      <RankedBars data={shown} color={props.color} hist={props.hist} at={props.at} limit={props.limit} wait={props.wait} note={said.n} />
      {said.caveat && <FoldNote class="table-caveat" text={said.caveat} />}
      {/* notes on the series by year (a first year set by a rule, a change of membership or coverage, a country that split) */}
      {said.series.length > 0 && <FoldNote class="src-line" style={{ marginTop: '2px' }} text={`Series by year: ${said.series.join(' ')}`} />}
      {said.marketing && <div class="muted small my-cap">USDA PSD tables are in local marketing years, which start in different months by country.</div>}
    </>
  );
}

/**
 * A ranked table that follows the History year when its series by year holds that year (heading, source line, shares on
 * that year's world total); otherwise the latest table, with the words "2025: no series for 2010" next to the heading.
 */
function TableSection(props: { title: string; latestY: number | string; shown: Shown; said: TableNotes; hist?: HistTable; color?: string; loading?: boolean; fold?: boolean; limit?: number; wait?: boolean }) {
  const { table, i, note, past } = props.shown;
  // a title that names the latest year ("EIA 2024") names the year shown; a table dated otherwise (reserves "last revised
  // 2022", whose series runs to 2025) keeps its title, and the year shown goes next to it
  const dated = !!props.hist && String(props.latestY) === yearLabel(props.hist, props.hist.years.length - 1);
  const title = past && dated ? props.title.split(String(props.latestY)).join(String(table.y)) : props.title;
  // a USDA table says what its marketing year is in USDA's words: the forecast of the year in progress, or the estimate of the one before
  const aside = note ? <span class="year-tag">{note}</span> : table.yk ? <span class="year-tag">{table.y} {table.yk}</span> : past && title === props.title ? <span class="year-tag">{table.y}</span> : null;
  return (
    <Section title={title} aside={aside} fold={props.fold}>
      {/* `wait`: a table of exporters or importers has a series by year unless the atlas computed it (commodity-notes.test.mjs), so its lines keep their place while the file loads */}
      <RankedBlock data={table} color={props.color} hist={props.hist} at={i} said={props.said} limit={props.limit} wait={props.wait && props.loading && !atlasKind(table)} />
    </Section>
  );
}

/** "+12.3" / "−4.1": a change with its sign. */
const signed = (v: number, est: boolean) => `${v > 0 ? '+' : '−'}${fmtEst(Math.abs(v), est)}`;

/**
 * The five largest increases and decreases of the exporters and of the importers from one year to the next, from the
 * series by year; the History year when the series holds it, else its latest year.
 */
export function LargestChanges({ hist, data, color }: { hist: CommodityHistory; data: CommodityData; color?: string }) {
  const yr = year.value;
  const series = (['exports', 'imports'] as const).flatMap((k) => (hist.t[k] && hist.t[k].years.length >= 2 ? [{ k, h: hist.t[k] }] : []));
  if (!series.length) return null;
  // the History year is the first year of the series: there is no year before it to compare with
  const first = yr != null && series.every(({ h }) => h.years.indexOf(yr) === 0) ? yearLabel(series[0].h, 0) : null;
  if (first)
    return (
      <Section fold title="Largest changes" aside={<span class="year-tag">no year before {first}</span>}>
        <div class="muted small">The series by year start in {first}: there is no year before it to compare with.</div>
      </Section>
    );
  const sides = series.flatMap(({ k, h }) => {
    const at = yr != null && h.years.indexOf(yr) >= 1 ? h.years.indexOf(yr) : h.years.length - 1;
    const ch = largestChanges(h, at);
    return ch && (ch.up.length || ch.down.length) ? [{ k, h, at, ch }] : [];
  });
  if (!sides.length) return null;
  const { h, at } = sides[0];
  // a USDA marketing year says what it is: the change from an estimate to a forecast is not a change between two settled years
  const withKind = (i: number) => `${yearLabel(h, i)}${h.kinds?.[i] ? ` ${h.kinds[i]}` : ''}`;
  const from = yearLabel(h, at - 1);
  const to = yearLabel(h, at);
  const anyEst = sides.some((s) => [...s.ch.up, ...s.ch.down].some((c) => c.est));
  // a table that probably holds a cargo twice in one of the two years alone (0: the later one, 1: the earlier one): a part of what rose is that second count, or a part of
  // what fell is its end. The other warnings of a table say nothing of its changes
  const twiceIn = (before: 0 | 1) => sides.some(({ h: s, at: i }) => !!s.twice?.includes(i - before) && !s.twice.includes(i - 1 + before));
  const note = yr != null && !h.years.includes(yr) ? <span class="year-tag">no series for {yr}</span> : null;
  // no percentage where one year has no figure or a very small one: the words say why
  const pctText = (c: Change) =>
    c.p != null
      ? `${c.p > 0 ? '+' : '−'}${pct(Math.abs(c.p))}`
      : c.why === 'none-before'
        ? `none in ${from}`
        : c.why === 'none-after'
          ? `none in ${to}`
          : `<0.1% in ${from}`;
  const pctTitle = (c: Change) =>
    c.why === 'small'
      ? `Under ${pct(SMALL_BASE)} of the world total in ${from}: no percentage change`
      : c.why
        ? `No figure in ${c.why === 'none-before' ? from : to}: the source gives none${h.s === 'baci' ? ', or the flows are under its reporting threshold (1,000 t and 1 million USD)' : ''}, or it rounds to 0; counted as 0`
        : '';
  return (
    <Section fold title={`Largest changes, ${withKind(at - 1)} to ${withKind(at)}`} aside={note}>
      {sides.map(({ k, h: s, ch }) => (
        <div class="chg-block" key={k} style={{ '--bar-color': color }}>
          <div class="chg-head">{k === 'exports' ? 'Exporters' : 'Importers'}{data[k]?.basis ? ` — ${data[k]!.basis}` : ''}</div>
          {[...ch.up, ...ch.down].map((c) => {
            // an aggregate that is not a country of the index (USDA's European Union) has no page: plain text
            const Row = isCountry(c.c) ? 'button' : 'div';
            const name = rowName(s, c.c, at);
            return (
              <Row
                class={`chg-row ${c.d > 0 ? 'chg-up' : 'chg-down'}`}
                key={c.c}
                onClick={Row === 'button' ? () => select({ kind: 'country', id: c.c }) : undefined}
                title={`${name}: ${fmt(s.c[c.c][at - 1])} ${s.u} in ${yearLabel(s, at - 1)}, ${fmt(s.c[c.c][at])} ${s.u} in ${yearLabel(s, at)}${c.est ? '; an Atlas estimate on one side' : ''}`}
              >
                <span class="chg-name">
                  {name}
                  {c.est && <EstMark />}
                </span>
                <span class="chg-d">
                  {signed(c.d, c.est)} {s.u}
                </span>
                <span class="chg-p" title={pctTitle(c) || undefined}>
                  {pctText(c)}
                </span>
              </Row>
            );
          })}
        </div>
      ))}
      {twiceIn(0) && <div class="muted small my-cap">Part of the rises of {to} is probably the same cargo counted twice: see the warnings under the tables above.</div>}
      {twiceIn(1) && <div class="muted small my-cap">The tables of {from} probably hold a cargo counted twice: part of the falls of {to} may be the end of that second count.</div>}
      <SourceLine
        s={h.s}
        y={`${from} and ${to}`}
        n={
          `change in ${h.u}, this year minus the year before, from the series by year; a country with no figure in one year counts as 0 there, with no percentage ` +
          `(the source gives none${h.s === 'baci' ? ', or its flows are under the reporting threshold of 1,000 t and 1 million USD' : ''}, or it rounds to 0); ` +
          `a figure out of line with the years around it, or a row that changes entity, gives no change${anyEst ? '; a change with an Atlas estimate on either side is marked' : ''}`
        }
      />
    </Section>
  );
}

/** Names of the ports that landlocked countries' sea cargo goes through, from the lane and pairs files of the commodity's groups. */
function useTransitPorts(id: string, flows: Flow[] | undefined): Record<string, string> | null | undefined {
  const need = !!flows?.some((f) => f.transit);
  return useLoaded<Record<string, string>>(async () => {
    const groups = LANE_GROUPS[id] ?? [];
    if (!need || !groups.length) return {};
    const out: Record<string, string> = {};
    await Promise.all(
      groups.map(async (g) => {
        const [lf, pf] = await Promise.all([loadLaneFile(g).catch(() => null), loadPairs(g).catch(() => null)]);
        for (const p of pf?.ports ?? []) out[p[0]] = p[1];
        for (const p of Object.values(lf?.ports ?? {})) out[p.id] = p.name;
      }),
    );
    return out;
  }, [id, need]);
}

/** Main flows, the largest first. `first`: the rows on screen before "Show all"; `said`: the notes of the rows and what several of them share, once under the list. */
function FlowRows(props: { id: string; flows: Flow[]; tag?: string; first: number; all: boolean; setAll: (v: boolean) => void; said: PageNotes; defs?: string[] }) {
  const { all, setAll, flows: sorted, said } = props;
  const rows = all ? sorted : sorted.slice(0, props.first);
  const ports = useTransitPorts(props.id, sorted);
  // the footer names the customs source; flows re-based by the atlas say so on their own row
  const first = rows.find((f) => f.s !== 'atlas') ?? rows[0];
  // a list whose rows come from more than one source (the Metallurgical coal page: two exporters' own statistics) names the source of each row
  // and every source in the footer; a list with one source is drawn as before
  const several = hasSeveralSources(props.flows);
  const anyEst = rows.some((f) => f.est);
  const defsText = flowDefinitions(props.flows, props.defs);
  // the two bases of an Atlas estimate are told apart: a volume in the United States' own export statistics, the declared value
  const estBases = [rows.some((f) => f.est && f.estBy === 'volume') && "a volume in the United States' own export statistics", rows.some((f) => f.est && f.estBy !== 'volume') && 'the declared value'].filter(Boolean).join(' or ');
  return (
    <>
      {rows.map((f, i) => {
        // the port's name when a lane or pairs file of the commodity has it, else the country it is in
        const via = f.transit ? (ports === undefined ? '…' : (ports?.[f.transit.port] ?? `a port in ${countryName(f.transit.c)}`)) : null;
        // a code that is not a country of the index (Gibraltar, "Asia, not specified") is plain text
        const open = f.lane ? () => select({ kind: 'lane', id: f.lane! }) : isCountry(f.o) ? () => select({ kind: 'country', id: f.o }) : undefined;
        // a row with no lane page opens the page of its origin: it says so, in its title and to a screen reader
        const opens = !f.lane && open ? `Opens the page of ${countryName(f.o)}` : null;
        return (
          <div key={`${f.o}-${f.d}-${i}`}>
            <RowBtn
              lead={<span class="bar-rank">{i + 1}</span>}
              title={<>{countryName(f.o)} <span class="arrow">→</span> {countryName(f.d)}</>}
              sub={
                <>
                  {/* a flow with no mode is not modelled (precious metals): say so rather than leave the badge out */}
                  {f.mode ? <ModeBadge mode={f.mode} via={via ?? undefined} seaShare={f.seaShare} /> : <span class="muted-cap">mode not modelled</span>}
                  {f.transit && <span class="mode-via"> via {via}</span>}
                  {props.tag && <span class="muted-cap"> {props.tag}</span>}
                  {f.est ? <EstMark /> : showsSourceTag(f, props.flows, rows) && <span class="muted-cap"> {shortSource(f.s)}</span>}
                  {opens && <span class="sr-only"> · {opens}</span>}
                </>
              }
              meta={<>{fmtFlow(f.v, f.u, f.est && !f.cap)} {f.u}</>}
              tip={`${opens ? `${opens} · ` : ''}${sourceLabel(f.s)} · ${f.y}${f.n ? ' · ' + f.n : ''}${f.mode === 'mixed' ? ` · by ${mixedModeText(f)}` : f.mode === 'unknown' ? ` · ${UNKNOWN_MODE}` : f.mode && f.mode !== 'sea' ? ' · ' + f.mode : ''}${f.transit ? ' · sea via ' + via : ''}`}
              onClick={open}
            />
            {/* the method of an Atlas estimate and a gap in the reporting are written out under the row, not only in its tooltip */}
            {[said.flows[i]?.est, said.flows[i]?.caveat].map((t, k) => t && <FoldNote key={k} text={t} style={{ margin: '0 4px 3px 30px', width: 'auto' }} />)}
          </div>
        );
      })}
      <div class="lt-foot" style={{ marginTop: '6px' }}>
        {sorted.length > props.first && (
          <button class="act-btn" onClick={() => setAll(!all)} aria-expanded={all}>
            {all ? 'Show fewer' : `Show all (${sorted.length})`}
          </button>
        )}
        <CsvAction
          sources={flowSources(props.flows)}
          onClick={() => downloadFlows(commodityMeta(props.id)?.name ?? props.id, 'Main flows', props.flows)}
          title="Every flow of this table with its year, source and licence, as a CSV file"
        />
      </div>
      {said.flowsFoot.map((t) => <FoldNote key={t} text={t} class="lt-note" />)}
      {!!defsText && <div class="src-line">{defsText}</div>}
      {several && <SourcesLine items={props.flows} n="bilateral flows, each exporter's own statistics; the sources are not added to one another" />}
      {!several && first && <SourceLine s={first.s} y={first.y} n={`bilateral flows, all transport modes${anyEst ? `; an Atlas estimate is a tonnage computed from ${estBases}, shown to two significant digits` : ''}`} />}
    </>
  );
}

/** History timeline on another year: the year a block really shows, next to its title. */
function YearTag({ y }: { y?: number | string }) {
  const yr = year.value;
  if (yr == null || y == null || String(y) === String(yr)) return null;
  return <span class="year-tag">latest: {y}</span>;
}

/** KPI label with the figure's own year when the History timeline is on another year. */
function kpiLabel(label: string, f: Fig): string {
  const yr = year.value;
  return yr != null && String(f.y) !== String(yr) ? `${label} · ${f.y}` : label;
}

/**
 * Seaborne trade of the History year. The summary figure is the latest value of the yearly series of the
 * commodity's first lane group; the year replaces it only when that link holds (same source, unit and value).
 */
export function seaborneAt(f: Fig | undefined, file: LaneFile | null | undefined, yr: number | null): Fig | undefined {
  if (!f || !file || yr == null || String(f.y) === String(yr)) return f;
  const i = file.years.indexOf(yr);
  const latest = file.seaborne[file.years.indexOf(Number(f.y))];
  if (i < 0 || file.seaborne[i] == null || latest == null) return f;
  if (file.s !== f.s || file.unit !== f.u || Math.abs(latest - f.v) > 0.005 * Math.abs(f.v)) return f;
  // the clauses of the note that are figures of the latest year (the tonnage whose split between sea and land is not known, the share estimated from
  // value) are said again for the year shown, from the same lane file; a cargo counted twice in the latest year is not in the total of another
  const mixed = file.mixed?.[i] ?? 0;
  const est = estimatedShare(file, yr);
  const bare = (f.n ?? '')
    .replace(/; [\d.,]+ \S+ whose split between sea and land is not known are not in it/, '')
    .replace(/; [\d.]+% of this tonnage (?:estimated from value|is an Atlas estimate: [^;]*)/, '')
    .replace(/; \d{4} includes [^;]*\(split by mode known for \d{4} only[^)]*\)/, '')
    .replace(/; the total holds [^;]+, probably counted twice[^;]*; counted once, [^;]+/, '');
  // each clause is added for the year shown, whether or not the note of the latest year had one
  const add = (base: string, clause: string) => (!clause ? base : base ? base.replace(/(\.?)$/, `; ${clause}$1`) : clause);
  const withMixed = add(bare, mixedShown(mixed, file.unit) ? `${fmt(mixed)} ${file.unit} whose split between sea and land is not known are not in it` : '');
  const estVol = est ? estimatedVolume(file, est.year) : 0;
  const withEst = add(withMixed, est ? (estVol > 0 ? `${pct(est.share)} of this tonnage is ${estimateBasis(est.share, estVol)}` : `${pct(est.share)} of this tonnage estimated from value`) : '');
  return { ...f, v: file.seaborne[i], y: yr, n: withEst || undefined };
}

function LaneSummary({ id, color }: { id: string; color?: string }) {
  const groups = LANE_GROUPS[id];
  const files = useLoaded<LaneFile[]>(
    () => (groups?.length ? Promise.all(groups.map((g) => loadLaneFile(g).catch(() => null))).then((r) => r.filter((x): x is LaneFile => !!x)) : Promise.resolve([])),
    [id],
  );
  // the block keeps its place while its files load
  if (files === undefined && groups?.length)
    return (
      <Section title="Seaborne lanes">
        <div class="lanes-wait" style={{ '--lane-groups': String(groups.length) }}><Skeleton lines={6} /></div>
      </Section>
    );
  if (!files || !files.length) return null;
  const on = layers.value.flows;
  const hy = year.value;
  // the main set is what the map draws with no year chosen; sea-and-overland lanes belong to it (drawn dashed)
  const main = (f: LaneFile) => f.lanes.filter((l) => l.set !== 'history');
  const mixedN = files.reduce((n, f) => n + main(f).filter((l) => l.mode === 'mixed').length, 0);
  // in a past year: the lanes that have a figure that year, as on the map
  const pastAt = (f: LaneFile) => (hy != null && hy !== f.y ? f.years.indexOf(hy) : -1);
  const total = files.reduce((n, f) => {
    const at = pastAt(f);
    return n + (at >= 0 ? f.lanes.filter((l) => (l.hist[at] ?? 0) > 0).length : main(f).length);
  }, 0);
  const past = files.some((f) => pastAt(f) >= 0);
  const shownY = hy != null && files[0].years.includes(hy) ? hy : files[0].y;
  return (
    <Section title="Seaborne lanes">
      <div class="lane-sum">
        <div class="lane-sum-n num" style={{ color: color ? inkOf(color) : undefined }}>{total}</div>
        <div class="lane-sum-t">
          {past ? `lane${total === 1 ? '' : 's'} with a flow in ${shownY}` : `mapped lane${total === 1 ? '' : 's'}`}
          {!past && mixedN > 0 && <span class="muted"> · {mixedN} by sea and overland</span>}
        </div>
      </div>
      <div class="ft" style={{ marginTop: '8px' }}>
        {files.map((f) => {
          // the History year when the series has it, else the latest year
          const at = hy != null ? f.years.indexOf(hy) : -1;
          const i = at >= 0 ? at : f.years.length - 1;
          const last = f.seaborne[i];
          const yr = f.years[i];
          const active = pastAt(f) >= 0 ? f.lanes.filter((l) => (l.hist[i] ?? 0) > 0).length : main(f).length;
          const mixed = f.mixed?.[i] ?? 0;
          const note = yearNote(f, hy);
          return (
            <div key={f.group}>
              <div class="ft-row ft-wide" title={`${sourceLabel(f.s)} · ${yr}`}>
                <span class="ft-k">{f.label ?? GROUP_LABEL[f.group] ?? commodityMeta(f.group)?.name ?? commodityMeta(id)?.name ?? f.group}</span>
                <span class="num">
                  {last != null ? `${fmt(last)} ${f.unit} seaborne` : '—'} <span class="muted">· {yr} · {active} lanes{at >= 0 ? ' with a flow' : ''}</span>
                </span>
              </div>
              {(mixedShown(mixed, f.unit) || note) && (
                <div class="lt-note" style={{ margin: '2px 0 0 0' }}>
                  {mixedShown(mixed, f.unit) && <div>Plus {fmt(mixed)} {f.unit} whose split between sea and land is not known: not in the seaborne figure.</div>}
                  {note && <div>{note}</div>}
                </div>
              )}
            </div>
          );
        })}
      </div>
      <LaneTable files={files} yr={hy} name={id} />
      <SourceLine s={files[0].s} y={shownY} n="Atlas lane method, seaborne subset of customs flows" />
      <button class="act-btn" disabled={on} onClick={() => toggleLayer('flows', true)}>
        {on ? 'Lanes shown on the map' : 'Show lanes on the map'}
      </button>
    </Section>
  );
}

function KeyInfra({ id }: { id: string }) {
  const all = useLoaded<InfraFeature[]>(() => loadInfra(), []);
  const on = layers.value.infrastructure;
  const mine = useMemo(() => (all ?? []).filter((f) => infraMatches(f.p.k, id)), [all, id]);
  if (all === undefined) return <FoldWait />;
  if (!all || !mine.length) return null;
  return (
    <Section fold title="Key infrastructure" aside={<span class="muted num">{mine.length}</span>}>
      <InfraList key={id} items={mine} commodity={id} showCountry />
      {mine.length > 0 && (
        <button class="act-btn" disabled={on} onClick={() => toggleLayer('infrastructure', true)}>
          {on ? `${mine.length} asset${mine.length === 1 ? '' : 's'} shown on the map` : `Show ${mine.length} asset${mine.length === 1 ? '' : 's'} on the map`}
        </button>
      )}
    </Section>
  );
}

export default function CommodityView({ id }: { id: string }) {
  const meta = commodityMeta(id);
  const [d, setD] = useState<CommodityData | null | undefined>(undefined);
  const co = useLoaded<CompanyMap>(() => loadOptional<CompanyMap>('commodities/companies.json'), []);
  const prices = usePriceDrawer(id);
  const alerts = useAlerts();
  const seaFile = useLoaded<LaneFile>(() => (LANE_GROUPS[id]?.[0] ? loadLaneFile(LANE_GROUPS[id][0]) : Promise.resolve(null)), [id]);
  const yr = year.value;
  useEffect(() => {
    let live = true;
    setD(undefined);
    loadOptional<CommodityData>(`commodities/${id}.json`).then((x) => live && setD(x));
    return () => {
      live = false;
    };
  }, [id]);
  const color = meta ? FAMILY_COLOR[meta.family] : undefined;
  const companies = d?.companies ?? co?.[id];
  const hasCo = !!companies && (companies.producers?.length || companies.processors?.length || companies.traders?.length);
  const seaborne = seaborneAt(d?.summary.seaborne, seaFile, yr);
  const seaFollows = !!seaborne && String(seaborne.y) === String(yr);
  const hist = useLoaded<CommodityHistory>(() => loadHistory(id), [id]);
  const ht = (key: string): HistTable | undefined => hist?.t[key];
  const tables = useMemo(() => (d ? pageTables(d, id) : null), [d, id]);
  // each table as the History year shows it, by its key
  const shown = useMemo(() => new Map<string, Shown>((tables ? allTables(tables) : []).map((t) => [t.key, tableAt(t.data, ht(t.key), yr)])), [tables, hist, yr]);
  const flows = useMemo(() => [...(d?.flows ?? [])].sort((a, b) => b.v - a.v), [d]);
  // the lanes the atlas maps, or the main flows where it maps none, stand in the first part of the page
  const hasLanes = !!LANE_GROUPS[id]?.length;
  const firstFlows = hasLanes ? FLOW_ROWS : FIRST_ROWS;
  const [flowsAll, setFlowsAll] = useState(false);
  useEffect(() => setFlowsAll(false), [id]);
  // the text of the reporting gaps that apply to the listed flows (freight/caveats.json), and what it says of the pairs of a cargo counted twice, for the monthly table
  const needCaveats = flows.some((f) => f.caveat) || (tables ? allTables(tables) : []).some((t) => t.data.twice);
  const caveats = useLoaded<CaveatsFile>(() => (needCaveats ? loadCaveats() : Promise.resolve(null)), [id, needCaveats]);
  const sum = d?.summary;
  const tiles = [
    { key: 'production', f: sum?.production, label: d?.kpis?.production ?? 'World production' },
    { key: 'exports', f: sum?.exports, label: d?.kpis?.exports ?? (sum?.exports ? exportsLabel(sum.exports, d!.exports) : '') },
    { key: 'reserves', f: sum?.reserves, label: d?.kpis?.reserves ?? 'World reserves' },
    { key: 'consumption', f: sum?.consumption, label: d?.kpis?.consumption ?? 'World consumption' },
    { key: 'seaborne', f: seaborne, label: d?.kpis?.seaborne ?? 'Seaborne trade' },
  ].flatMap(({ key, f, label }) => (f ? [{ key, f, label, ...altKpi(f) }] : []));
  // the first part is drawn once, when what stands in it has arrived (or cannot be read): the names and the sources, the figures, the prices, the banners.
  // Nothing is then put above something that is on screen. With a History year, nothing is said of the year until the series by year is loaded either: no
  // latest table, no "no series" tag, no latest seaborne figure
  const yearRead = yr == null || (hist !== undefined && seaFile !== undefined);
  const ready = catalogueSettled.value && d !== undefined && prices.settled && !!alerts && yearRead;
  // the notes are read once the first part can be drawn, not at each file that comes before
  const said = useMemo(
    () =>
      ready &&
      commodityNotes({
        tables: [
          ...(tables ? allTables(tables) : []).map((t) => {
            const data = shown.get(t.key)!.table;
            return { t, data, series: ht(t.key)?.n, estimate: !!atlasKind(data) };
          }),
          ...(d?.balance ? [balanceTable(d.balance)] : []),
        ],
        figures: tiles.map(({ key, f, label, note }) => ({ key, label, s: f.s, y: f.y, note: f.n, alt: note === f.n ? undefined : f.alt?.n })),
        lanes: hasLanes,
        lanesPast: !!seaFile && yr != null && yr !== seaFile.y && seaFile.years.includes(yr),
        gaps: d?.gaps?.map((g) => g.text) ?? [],
        flows: flows.map((f) => ({ caveat: f.caveat && caveats?.[f.caveat] ? caveatText(caveats[f.caveat], f.o, f.d) : undefined, est: f.est ? f.n : undefined })),
        flowsShown: flowsAll ? flows.length : firstFlows,
        notes: d?.notes ?? [],
        discrepancies: d?.discrepancies ?? [],
      }),
    [ready, d, tables, shown, caveats, flowsAll, seaborne, seaFile, yr],
  );
  const head = (
    <div class="detail-head" style={{ '--kicker': color ? inkOf(color) : undefined }}>
      <div class="detail-kicker">{meta ? FAMILY_LABEL[meta.family] : 'Commodity'}</div>
      <h2 class="detail-title">{meta?.name ?? id}</h2>
      {meta?.blurb && <p class="muted" style={{ margin: '4px 0 0', fontSize: '13px' }}>{meta.blurb}</p>}
    </div>
  );
  if (d === undefined || !said)
    return (
      <>
        {head}
        <div class="panel-scroll">{catalogueSettled.value && <Skeleton page lines={8} />}</div>
      </>
    );
  const tableEl = (t: Table, opts: { fold?: boolean; limit?: number; wait?: boolean } = {}) => (
    <TableSection key={t.key} title={t.title} latestY={t.data.y} shown={shown.get(t.key)!} said={said.tables[t.key]} hist={ht(t.key)} loading={hist === undefined} color={color} {...opts} />
  );
  /** The tables of a kind: the main one, open for the exporters and the importers, then the others, folded under one line that names them. */
  const kindEl = (k: Kind, first?: boolean) => {
    const [main, ...others] = tables!.kinds[k];
    if (!main) return null;
    return (
      <>
        {tableEl(main, first ? { limit: FIRST_ROWS, wait: true } : { fold: true })}
        {others.length > 0 && (
          <Section fold latest={!others.some((t) => yr != null && ht(t.key)?.years.includes(yr))} title={furtherTitle(others.map((t) => t.title))}>
            {others.map((t) => tableEl(t))}
          </Section>
        )}
      </>
    );
  };
  const flowsEl = d?.flows && d.flows.length > 0 && (
    <Section fold={hasLanes} title={sectionTitle(d, 'flows', 'Main flows')} aside={<YearTag y={d.flows[0].y} />}>
      <FlowRows id={id} flows={flows} tag={allCoalTag(id)} first={firstFlows} all={flowsAll} setAll={setFlowsAll} said={said} defs={d.flowDefs} />
    </Section>
  );
  const coCount = (companies?.producers?.length ?? 0) + (companies?.processors?.length ?? 0) + (companies?.traders?.length ?? 0);
  const noteCount = said.notes.length + said.discrepancies.length;
  // what follows the History year on this page
  const following = [
    yr != null && hist && Object.values(hist.t).some((h) => h.years.includes(yr)) ? 'the tables that have a series by year' : null,
    seaFollows ? 'the seaborne trade figure' : null,
    hasLanes ? 'the seaborne lanes' : null,
  ].filter((x): x is string => !!x);
  return (
    <>
      {head}
      <div class="panel-scroll">
        {yr != null && d && (
          <div class="year-note">
            History year <b class="num">{yr}</b>:{' '}
            {following.length
              ? `${following.length > 1 ? `${following.slice(0, -1).join(', ')} and ${following[following.length - 1]}` : `only ${following[0]}`} follow it. Every other figure and table`
              : 'no yearly series for this commodity. Every figure and table'}{' '}
            is the latest published and shows its own year.
            {d.balance && d.balance.years.length >= 2 && (
              <> The USDA tables follow the History year; the {d.balance.years.map((b) => `${b.y}${b.yk ? ` ${b.yk}` : ''}`).join(' and ')} are shown when History is closed.</>
            )}
          </div>
        )}
        {/* a tile holds the figure, its source and its year; what it counts is under "What the key figures count" */}
        {tiles.length > 0 && (
          <div class="kpis">
            {tiles.map(({ key, f, label, value, sub }) => (
              <Kpi key={key} label={key === 'seaborne' ? `${label}${yr != null ? ` · ${f.y}` : ''}` : kpiLabel(label, f)} f={f} value={value} sub={sub} />
            ))}
          </div>
        )}
        {d?.see?.map((s) => (
          <div class="muted small my-cap" key={s.k}>
            See{' '}
            <button class="link-btn link-inline" onClick={() => openCommodity(s.k)} disabled={!commodityMeta(s.k)}>
              {commodityMeta(s.k)?.name ?? s.k}
            </button>{' '}
            for {s.text}.
          </div>
        ))}
        <PriceFigure commodity={id} />
        <AlertBanners commodity={id} />
        {prices.none ? (
          <button class="act-btn act-prices" disabled title="The atlas only charts prices from free sources; none is available for this commodity yet.">
            No free price series for {lowerName(meta?.name ?? id)} yet
          </button>
        ) : (
          <button class="act-btn act-prices" onClick={prices.open}>
            Price history
          </button>
        )}
        {!prices.none && PRICE_COVERAGE_NOTE[id] && <div class="muted small my-cap">{PRICE_COVERAGE_NOTE[id]}</div>}
        {d === null ? (
          <Placeholder>Data for this commodity is being compiled and will appear in a later release.</Placeholder>
        ) : (
          <Fragment key={id}>
            {said.figures.length > 0 && (
              <Section fold title="What the key figures count">
                <ul class="bullets small-print">
                  {said.figures.map((x) => <li key={x.label}><b>{x.label}</b>: {x.text}</li>)}
                </ul>
              </Section>
            )}
            {kindEl('exports', true)}
            {kindEl('imports', true)}
            {/* above the lanes and the flows it is about */}
            <AgriBlocks d={d} color={color} part="gaps" />
            {!hasLanes && flowsEl}
            <LaneSummary id={id} color={color} />
            <CommodityMonthly id={id} color={color} caveats={caveats ?? null} />
            {/* the secondary blocks, folded to their title: the other tables and the flows, then the blocks of the commodity's family */}
            {kindEl('production')}
            {kindEl('consumption')}
            {kindEl('reserves')}
            {tables!.other.map((t) => tableEl(t, { fold: true }))}
            {hasLanes && flowsEl}
            <ProductBalance id={id} />
            <PaceBlock id={id} />
            <EnergyMonthly id={id} />
            <CoalBlocks id={id} />
            <AgriBlocks d={d} color={color} part="balance" note={said.tables.balance?.n} />
            {tables!.stocks.map((t) => tableEl(t, { fold: true }))}
            {tables!.eu.length > 0 && (
              <Section fold latest={!tables!.eu.some((t) => yr != null && ht(t.key)?.years.includes(yr))} title={`EU member states: ${listText(tables!.eu.map((t) => t.key.replace(/^eu-/, '')))}`}>
                {tables!.eu.map((t) => tableEl(t))}
              </Section>
            )}
            <MetalFigures id={id} d={d} hist={hist} color={color} />
            {hist && <LargestChanges hist={hist} data={d} color={color} />}
            {hist === undefined && [d.exports, d.imports].some((t) => t && !atlasKind(t)) && <FoldWait wrapped={d.exports?.s === 'usda-psd' ? 1 : 0} />}
            <KeyInfra id={id} />
            {!d.companies && co === undefined && <FoldWait />}
            {hasCo && (
              <Section key={linkedCompany(companies!.producers, companies!.processors, companies!.traders) ?? ''} fold latest
                open={!!linkedCompany(companies!.producers, companies!.processors, companies!.traders)} title="Main companies" aside={<span class="muted num">{coCount}</span>}>
                <CompanyRows title="Producers" list={companies!.producers ?? []} />
                <CompanyRows title="Processors" list={companies!.processors ?? []} />
                <CompanyRows title="Traders" list={companies!.traders ?? []} />
              </Section>
            )}
            <EventList commodity={id} fold />
            {noteCount > 0 && (
              <Section fold title="Notes" aside={<span class="muted num">{noteCount}</span>}>
                <ul class="bullets small-print">
                  {said.notes.map((n, i) => <li key={'n' + i}>{n}</li>)}
                  {said.discrepancies.map((n, i) => <li key={'d' + i} class="disc">Discrepancy: {n}</li>)}
                </ul>
              </Section>
            )}
            <PageGaps id={id} />
          </Fragment>
        )}
      </div>
    </>
  );
}
