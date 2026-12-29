/** Chokepoint: PortWatch traffic chart, published flows, cargo on mapped lanes, events. */
import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import type { Chokepoint, ChokepointLanes, Fig, FreightEvent, PassageNotices, PortwatchSeries } from '../../types';
import { commodityMeta, countryName, load } from '../../lib/data';
import { fig as fmtFig, fmt as fmtNum, pctText } from '../../lib/format';
import { ESTIMATE_DEFINITION, GROUP_LABEL, chokepointName, loadChokepoints, loadEvents, loadLaneFile, loadPassageNotices, loadPortwatch, SHARE_LABEL } from '../../lib/freight';
import { getMap, isTabletLayout, viewPadding } from '../../map/controller';
import { centerForPadding, passagePadding } from '../../map/camera';
import { select } from '../../lib/store';
import { pageDateText } from '../../lib/provenance';
import { Section, SourceLine, SourcesLine, PagesLine, Kpi, Skeleton, Placeholder, AlertBanners, FoldNote, WayBack } from '../ui';
import { TimeChart, DAY, parseDate, parseEnd } from '../charts/TimeChart';
import type { TimeMarker } from '../charts/TimeChart';
import { PW_COLORS, PW_DASH, RANGES } from '../charts/pwChart';
import { EVENT_COLOR, EVENT_KIND_LABEL, fmtEventDate } from './EventView';
import { publisher, useFreightCatalogue, useLoaded } from './shared';
import { sources } from '../../lib/data';
import { ATLAS_LICENCE, csvCell, downloadCsv, licenceColumn, licenceTexts, publisherOf, slug, sourceColumn, sourceName, toCsv } from '../../lib/csv';
import { CsvAction } from '../CsvAction';
// `mt3` is the one rule for the atlas's own tonnages on this page (estimates, cargo rows, the yearly volumes by ship type): three significant digits
import { calendarYearLines, mt3 } from '../../lib/calendarYears';
import '../../styles/lane-table.css';

/** A tonnage (Mt) of a group: in kt with one decimal for a group under 1 Mt a year, as its lane file and commodity page print it. */
const tonnes = (v: number, small: boolean) => (small ? `${nf1.format(v * 1e3)} kt` : `${mt3(v)} Mt`);
const nf1 = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });

const shareLabel = (k: string) => SHARE_LABEL[k] ?? commodityMeta(k)?.name ?? k;

/** The rows of one passage: its own file, or the file of every passage when the split file is missing. */
const loadChokepointLanes = (id: string) =>
  load<ChokepointLanes>(`freight/chokepoint-lanes/${id}.json`).catch(() => load<ChokepointLanes>('freight/chokepoint-lanes.json'));

/** Every flow of the table, not only the rows on screen: one line per recorded pair whose route crosses (or may cross) the passage. */
/** The registry sources of the rows of this passage's flows table. */
const flowSources = (doc: ChokepointLanes, id: string): string[] => [...new Set((doc.chokepoints[id] ?? []).map(([g]) => doc.groups[g]?.s ?? doc.s))];

function flowsCsv(doc: ChokepointLanes, id: string, name: string, fromPairs: boolean): string {
  const head = ['commodity', 'from_iso3', 'from', 'to_iso3', 'to', 'year', 'volume_mt', 'share_of_commodity_seaborne_pct', 'passage', 'crossing', 'source', 'licence'];
  const out = [head.join(',')];
  const lic = licenceColumn();
  for (const [g, o, d, v, sure] of doc.chokepoints[id] ?? []) {
    const m = doc.groups[g];
    out.push(
      [
        m?.label ?? commodityMeta(m?.k ?? g)?.name ?? g, o, countryName(o), d, countryName(d), m?.y ?? doc.y, v,
        m?.seaborne ? ((100 * v) / m.seaborne).toFixed(2) : '', name, fromPairs ? (sure === 0 ? 'may use' : 'has to cross') : 'mapped lane',
        `${sources.value[m?.s ?? doc.s]?.name ?? m?.s ?? doc.s}; Atlas routing`,
        lic(...licenceTexts([m?.s ?? doc.s], `; Atlas routing: ${ATLAS_LICENCE}`)),
      ].map(csvCell).join(','),
    );
  }
  return out.join('\r\n') + '\r\n';
}

/** End of a published period as a decimal year, to order "2Q26", "1H25", "FY2025" and plain years. */
function periodEnd(y: number | string): number {
  const s = String(y);
  let m = /^([1-4])Q(\d{2})$/.exec(s);
  if (m) return 2000 + Number(m[2]) + Number(m[1]) / 4;
  m = /^([12])H(\d{2})$/.exec(s);
  if (m) return 2000 + Number(m[2]) + Number(m[1]) / 2;
  m = /^FY(\d{4})$/.exec(s);
  if (m) return Number(m[1]) + 0.75;
  m = /^(\d{4})$/.exec(s);
  return m ? Number(m[1]) + 1 : 0;
}

/** "Ships seen on AIS, last 28 days" only for a figure that is one; a counter that is not the chokepoint itself is named. */
function trafficLabel(f: Fig, what: string, counter?: string): string {
  const recent = String(f.y).startsWith('28 days');
  const head = counter ? `${counter}: ${what[0].toLowerCase()}${what.slice(1)}` : what;
  return recent ? `${head}, last 28 days` : head;
}

const GRID = { display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 62px 58px', gap: '8px', alignItems: 'baseline', width: '100%' };
const RIGHT = { textAlign: 'right' as const };
const TOP_GROUPS = 8;
const TOP_LANES = 10;

type Estimate = NonNullable<Chokepoint['estimates']>[number];

const TYPE_ORDER = ['dry', 'tanker', 'cargo'] as const;

/** No cargo has to cross: the "at least" tonnage rounds to nothing at the precision the page prints it (estimateMt). */
const noneMust = (e: Estimate, small = false) => !!e.mt && (small ? nf1.format(e.mt[0] * 1e3) : mt3(e.mt[0])).replace(/[.,0]/g, '') === '';

/**
 * "at least 30.2%" when only the lower figure is known, "30.2% to 40.1%" for a range, "30.2%" when both agree; "up to 40.1%"
 * when no cargo has to cross, and "<0.1%" for a floor above zero that rounds below 0.1%.
 */
function estimateText(e: Estimate, small = false): string {
  const lo = e.f.v === 0 && e.mt && !noneMust(e, small) ? '<0.1%' : pctText(e.f.v);
  if (e.hi && e.hi.v - e.f.v >= 0.05) return noneMust(e, small) ? `up to ${pctText(e.hi.v)}` : `${lo} to ${pctText(e.hi.v)}`;
  if (!e.hi && /^at least/i.test(e.f.n ?? '')) return `at least ${lo}`;
  return lo;
}

/** The upper tonnage of an estimate, or null when it does not differ from the lower one (the same test as estimateMt). */
const upperMt = (e?: Estimate): number | null => (e?.mt && e.mt[1] - e.mt[0] >= 0.5 ? e.mt[1] : null);

/** The upper figure rests on PortWatch's volume: the note of the estimate says it was capped there. */
const isCapped = (e: Estimate) => !!e.hi && /capped/i.test(e.hi.n ?? '');

/** The tonnage behind an estimate, "564 to 749 Mt". */
function estimateMt(e: Estimate, small = false): string | null {
  if (!e.mt) return null;
  const [lo, hi] = e.mt;
  if (small) return hi - lo >= 0.0005 ? (noneMust(e, true) ? `none has to cross, up to ${tonnes(hi, true)} may` : `${nf1.format(lo * 1e3)} to ${tonnes(hi, true)}`) : tonnes(lo, true);
  return hi - lo >= 0.5 ? (noneMust(e) ? `none has to cross, up to ${mt3(hi)} Mt may` : `${mt3(lo)} to ${mt3(hi)} Mt`) : `${mt3(lo)} Mt`;
}

/** Share of each commodity's seaborne trade that crosses the passage, as the atlas computes it: a floor and, where the route is not certain, a ceiling. */
function Estimates({ cp, withDefinition, small }: { cp: Chokepoint; withDefinition: boolean; small?: (g?: string) => boolean }) {
  const [all, setAll] = useState(false);
  useEffect(() => setAll(false), [cp.id]);
  const rows = useMemo(() => [...(cp.estimates ?? [])].sort((a, b) => (b.hi?.v ?? b.f.v) - (a.hi?.v ?? a.f.v)), [cp]);
  if (!rows.length) return null;
  const shown = all ? rows : rows.slice(0, TOP_GROUPS);
  const two = (e: Estimate) => e.p && e.p !== e.k && GROUP_LABEL[e.p];
  // PortWatch's volume is printed by every ship-type line and behind every capped figure
  const typeLines = TYPE_ORDER.filter((t) => cp.typeNotes?.[t]);
  return (
    <Section title="Atlas estimates" aside={<span class="num">{rows[0].f.y}</span>}>
      {withDefinition && <div class="muted small" style={{ marginBottom: '6px' }}>{ESTIMATE_DEFINITION}</div>}
      {/* a route of similar length that the atlas does not count as a choice (or counts as one) */}
      {cp.parallelNote && <div class="muted small" style={{ marginBottom: '6px' }}>{cp.parallelNote}</div>}
      {/* the atlas's tonnage of a ship type against PortWatch's, once for the passage: the line, then the reason that folds */}
      {typeLines.map((t) => (
        <div class="est-type" key={t}>
          <div class="est-type-line">{cp.typeNotes![t]!.line}</div>
          <FoldNote class="est-sub" style={{ marginTop: '2px' }} text={cp.typeNotes![t]!.n} />
        </div>
      ))}
      {shown.map((e, i) => {
        const mt = estimateMt(e, !!small?.(e.p));
        const range = !!e.hi && e.hi.v - e.f.v >= 0.05;
        return (
          <div class="est-row" key={`${e.k}-${e.p ?? ''}-${i}`} title={`${sources.value[e.f.s]?.name ?? e.f.s} · ${e.f.y}`}>
            <div class="est-head">
              <span class="est-k">{shareLabel(e.k)}{two(e) ? ` · ${GROUP_LABEL[e.p!]}` : ''}</span>
              <span class="est-v num">{estimateText(e, !!small?.(e.p))}</span>
            </div>
            {mt && <div class="est-sub num">{mt}{isCapped(e) && <span class="muted"> · capped at PortWatch volume</span>}</div>}
            <FoldNote class="est-sub" style={{ marginTop: '2px' }} text={[e.f.n, range ? e.hi!.n : null].filter(Boolean).join(' · ')} />
          </div>
        );
      })}
      {rows.length > shown.length && (
        <button class="list-btn muted small" onClick={() => setAll(true)}>
          Show all {rows.length} commodities
        </button>
      )}
      <SourcesLine
        items={[{ s: rows[0].f.s, y: rows[0].f.y }, { s: 'baci', y: rows[0].f.y }, ...(typeLines.length || shown.some(isCapped) ? [{ s: 'portwatch', y: rows[0].f.y }] : [])]}
        n="Atlas routing of every recorded seaborne pair"
      />
    </Section>
  );
}

/** Cargo that crosses the chokepoint: one row per commodity group, opening its pairs. Pairs that only may cross it are marked. */
function LaneTable({ doc, id, name, definitionHere, estimates }: { doc: ChokepointLanes; id: string; name: string; definitionHere: boolean; estimates: Estimate[] }) {
  const [open, setOpen] = useState<string | null>(null);
  const [allGroups, setAllGroups] = useState(false);
  const [allLanes, setAllLanes] = useState(false);
  const rows = doc.chokepoints[id] ?? [];
  // a fifth element tells a pair that has to cross (1) from one that may (0); files without it list mapped lanes only
  const sure = (r: (typeof rows)[number]) => r[4] !== 0;
  const fromPairs = rows.some((r) => r.length > 4);
  const hasMay = rows.some((r) => !sure(r));
  // the "up to" tonnage of a group is the one of its estimate above: capped at PortWatch's volume, or equal to the floor
  const upTo = (g: string) => upperMt(estimates.find((e) => e.p === g));
  const groups = useMemo(() => {
    const by = new Map<string, { v: number; maybe: number }>();
    for (const r of rows) {
      const e = by.get(r[0]) ?? { v: 0, maybe: 0 };
      if (sure(r)) e.v += r[3];
      else e.maybe += r[3];
      by.set(r[0], e);
    }
    return [...by.entries()].map(([g, e]) => ({ g, ...e, meta: doc.groups[g] })).sort((a, b) => b.v - a.v || b.maybe - a.maybe);
  }, [rows, doc]);
  // only a pair with a lane has a page: the others are listed, not drawn
  const laneIds = useLoaded<Set<string>>(() => (open ? loadLaneFile(open).then((f) => new Set(f.lanes.map((l) => l.id))) : Promise.resolve(null)), [open]);
  useEffect(() => {
    setOpen(null);
    setAllGroups(false);
  }, [id]);
  if (!rows.length) return null;
  const label = (g: string) => doc.groups[g]?.label ?? commodityMeta(doc.groups[g]?.k ?? g)?.name ?? g;
  const small = (g: string) => (doc.groups[g]?.seaborne ?? Infinity) < 1;
  const share = (v: number, g: string) => {
    const tot = doc.groups[g]?.seaborne;
    if (!tot) return '—';
    const p = (100 * v) / tot;
    return pctText(p);
  };
  const shown = allGroups ? groups : groups.slice(0, TOP_GROUPS);
  const srcs = [...new Set(groups.map((x) => x.meta?.s).filter(Boolean))] as string[];
  return (
    <Section title={fromPairs ? 'Cargo through this passage' : 'Cargo on mapped lanes'} aside={<span class="num">{doc.y}</span>}>
      <div class="muted small" style={{ marginBottom: '6px' }}>
        {fromPairs
          ? `Recorded seaborne pairs whose assumed route crosses this passage, by commodity (Atlas routing, not a published statistic). ${hasMay ? 'A pair marked "may use" can cross it or a parallel passage: it counts in "up to" only. ' : ''}Select a commodity to list its pairs.`
          : 'Lanes mapped in the atlas whose route crosses this passage, by commodity: an Atlas estimate, not a published statistic. Select a commodity to list its lanes.'}
        {fromPairs && definitionHere && <> {ESTIMATE_DEFINITION}</>}
      </div>
      <div class="muted small" style={{ ...GRID, padding: '0 8px' }}>
        <span>Commodity</span>
        <span style={RIGHT} title={hasMay ? 'Pairs whose route has to cross the passage; the pairs that may cross it are not in this figure' : undefined}>{hasMay ? 'At least, Mt' : 'Mt'}</span>
        <span style={RIGHT} title="Share of the commodity's seaborne trade">% seaborne</span>
      </div>
      {shown.map(({ g, v, maybe }) => {
        const lanes = open === g ? rows.filter((r) => r[0] === g) : [];
        const list = allLanes ? lanes : lanes.slice(0, TOP_LANES);
        return (
          <div key={g}>
            <button
              class="list-btn"
              aria-expanded={open === g}
              onClick={() => {
                setOpen(open === g ? null : g);
                setAllLanes(false);
              }}
              title={`${label(g)}: ${tonnes(v, small(g))} of ${small(g) ? tonnes(doc.groups[g]?.seaborne ?? 0, true) : `${fmtNum(doc.groups[g]?.seaborne)} Mt`} seaborne trade (${doc.groups[g]?.y})${maybe > 0 && upTo(g) != null ? `; up to ${tonnes(upTo(g)!, small(g))} with the pairs that may cross it` : ''}`}
            >
              <span style={GRID}>
                <span>
                  {label(g)}
                  {maybe > 0 && upTo(g) != null && <span class="est-sub" style={{ display: 'block', margin: 0 }}>up to {tonnes(upTo(g)!, small(g))} with the pairs that may cross it</span>}
                </span>
                <span class="num" style={RIGHT}>{v > 0 ? (small(g) ? tonnes(v, true) : mt3(v)) : '—'}</span>
                <span class="num" style={RIGHT}>{v > 0 ? share(v, g) : '—'}</span>
              </span>
            </button>
            {open === g && (
              <div style={{ margin: '0 0 6px 10px', borderLeft: '1px solid var(--hairline-strong)' }}>
                {list.map((r) => {
                  const [, o, d, lv] = r;
                  const lane = `${g}:${o}-${d}`;
                  const drawn = !laneIds || laneIds.has(lane);
                  const body = (
                    <span class="small" style={GRID}>
                      <span>
                        {countryName(o)} → {countryName(d)}
                        {!sure(r) && <span class="may-use"> · may use</span>}
                      </span>
                      <span class="num" style={RIGHT}>{small(g) ? tonnes(lv, true) : mt3(lv)}</span>
                      <span class="num" style={RIGHT}>{share(lv, g)}</span>
                    </span>
                  );
                  return drawn ? (
                    <button class="list-btn" key={`${o}-${d}`} style={{ padding: '4px 8px' }} onClick={() => select({ kind: 'lane', id: lane })} title="Open this lane">
                      {body}
                    </button>
                  ) : (
                    <div class="pair-static" key={`${o}-${d}`} title="Not drawn on the map: below the lanes shown for this commodity">
                      {body}
                    </div>
                  );
                })}
                {lanes.length > list.length && (
                  <button class="list-btn muted small" style={{ padding: '4px 8px' }} onClick={() => setAllLanes(true)}>
                    Show all {lanes.length} {fromPairs ? 'pairs' : 'lanes'}
                  </button>
                )}
              </div>
            )}
          </div>
        );
      })}
      {groups.length > shown.length && (
        <button class="list-btn muted small" onClick={() => setAllGroups(true)}>
          Show all {groups.length} commodities
        </button>
      )}
      <div class="lt-foot">
        <CsvAction
          sources={[...flowSources(doc, id), 'atlas']}
          onClick={() => downloadCsv(`commodity-flows-atlas-${id}-cargo-${doc.y}.csv`, flowsCsv(doc, id, name, fromPairs))}
          title="Every flow of this table, with its share of the commodity's seaborne trade, as a CSV file"
        >
          Download all {rows.length.toLocaleString('en-US')} flows (CSV)
        </CsvAction>
      </div>
      <SourcesLine items={[{ s: doc.s, y: doc.y }, ...srcs.map((x) => ({ s: x, y: doc.y }))]} n={`${fromPairs ? 'pair' : 'lane'} tonnages from customs data; shares of each commodity's seaborne trade`} />
    </Section>
  );
}

/** The whole weekly series of the passage: one row per week, ship type and measure (vessels per day, and PortWatch's estimated trade volume where the series has it). */
function weeklyCsv(pw: PortwatchSeries, id: string, name: string, counter?: string): string {
  const TYPES = [['tanker', 'Tanker'], ['dry', 'Dry bulk'], ['container', 'Container'], ['other', 'Other'], ['total', 'Total']] as const;
  const t0 = Date.parse(`${pw.start}T00:00:00Z`);
  const src = sourceColumn();
  const source = () => src(sourceName(pw.s), publisherOf(pw.s));
  const lic = licenceColumn();
  const licence = () => lic(...licenceTexts([pw.s]));
  const measures = [{ what: 'vessel transits seen on AIS', unit: pw.unit, src: pw as Pick<PortwatchSeries, 'tanker' | 'dry' | 'container' | 'other' | 'total'> }];
  if (pw.vol) measures.push({ what: 'estimated trade volume', unit: pw.vol.unit, src: pw.vol });
  const rows: (string | number | null)[][] = [];
  for (const m of measures)
    pw.total.forEach((_, i) => {
      const week = new Date(t0 + i * 7 * 86400e3).toISOString().slice(0, 10);
      for (const [k, label] of TYPES) rows.push([id, counter ?? name, week, label, m.what, m.src[k][i], m.unit, source(), licence()]);
    });
  return toCsv(['passage_id', 'passage', 'week_start', 'ship_type', 'measure', 'value', 'unit', 'source', 'licence'], rows);
}

export default function ChokepointView({ id }: { id: string }) {
  useFreightCatalogue();
  const cp = useLoaded<Chokepoint>(() => loadChokepoints().then((l) => l.find((c) => c.id === id) ?? null), [id]);
  const events = useLoaded<FreightEvent[]>(() => loadEvents(), []);
  // the series of the chokepoint's own PortWatch counter, or of the counter it points to (`seriesFrom`); none otherwise
  const seriesId = cp ? (cp.seriesFrom ?? (cp.portwatch ? cp.id : null)) : null;
  const pw = useLoaded<PortwatchSeries>(() => (seriesId ? loadPortwatch(seriesId) : Promise.resolve(null)), [seriesId]);
  const lanes = useLoaded<ChokepointLanes>(() => loadChokepointLanes(id), [id]);
  // fetched when a passage page opens, never at the start (the first view's list does not hold it); a file that cannot be read is no notices
  const notices = useLoaded<PassageNotices>(() => loadPassageNotices().catch(() => null), []);
  const [mode, setMode] = useState<'count' | 'vol'>('count');
  // the chart's visible window survives the vessels / Mt toggle; a new chokepoint starts from the default again
  const win = useRef<{ min: number; max: number } | null>(null);
  useEffect(() => {
    setMode('count');
    win.current = null;
  }, [id]);

  useEffect(() => {
    if (!cp) return;
    // the passage lands in the free area beside the open page; the flight leaves no padding on the camera (the next
    // fit of the map would add its own to it), so the centre is moved instead. On a tablet the free area is the one the
    // columns leave (the page, the folded controls, the legend along the bottom), not the desktop's fixed one
    const zoom = 4.2;
    const pad = isTabletLayout() ? viewPadding({ detail: true }) : passagePadding(window.innerWidth, window.innerHeight);
    getMap()?.flyTo({
      center: centerForPadding(cp.at, zoom, pad),
      zoom,
      duration: 1600,
    });
  }, [cp]);

  const related = useMemo(() => {
    if (!events || !cp) return [];
    const ids = new Set(cp.events ?? []);
    return events
      .filter((e) => e.chokepoints?.includes(cp.id) || ids.has(e.id))
      .sort((a, b) => (a.date < b.date ? 1 : -1));
  }, [events, cp]);

  const chart = useMemo(() => {
    if (!pw) return null;
    const t0 = parseDate(pw.start);
    const x = pw.total.map((_, i) => t0 + i * 7 * DAY);
    // vessel counts, or PortWatch's estimated trade volume of the same vessels
    const src = mode === 'vol' && pw.vol ? pw.vol : pw;
    const series = [
      { label: 'Tanker', values: src.tanker, color: PW_COLORS.tanker },
      { label: 'Dry bulk', values: src.dry, color: PW_COLORS.dry },
      { label: 'Container', values: src.container, color: PW_COLORS.container, dash: PW_DASH.container },
      { label: 'Other', values: src.other, color: PW_COLORS.other },
    ];
    return { x, series, vol: src !== pw };
  }, [pw, mode]);

  // published flows by period, latest first; rows of the latest period carry the earlier values of the same flow
  const periods = useMemo(() => {
    const by = new Map<string, { k: string; f: Fig }[]>();
    for (const s of cp?.shares ?? []) by.set(String(s.f.y), [...(by.get(String(s.f.y)) ?? []), s]);
    return [...by.entries()].map(([y, rows]) => ({ y, end: periodEnd(y), rows })).sort((a, b) => b.end - a.end);
  }, [cp]);

  const markers = useMemo<TimeMarker[]>(
    () =>
      related.map((e) => ({
        t: parseDate(e.date),
        end: e.end ? parseEnd(e.end) : undefined,
        title: `${fmtEventDate(e.date)} · ${e.title}`,
        color: EVENT_COLOR[e.kind],
      })),
    [related],
  );

  if (cp === undefined)
    return (<><div class="detail-head"><div class="detail-kicker">Chokepoint</div><h2 class="detail-title">{id}</h2></div><div class="panel-scroll"><Skeleton lines={7} /></div></>);
  if (cp === null)
    return (<><div class="detail-head"><div class="detail-kicker">Chokepoint</div><h2 class="detail-title">{id}</h2></div><div class="panel-scroll"><Placeholder>This chokepoint is not in the atlas catalogue.<WayBack onClick={() => select({ kind: 'board', id: 'chokepoints' })}>All passages</WayBack></Placeholder></div></>);

  const FlowRow = ({ k, f, before }: { k: string; f: Fig; before?: Fig[] }) => (
    // data-src and data-y: what "Copy citation" reads; a source that gives its release date (the EIA asks for the publication date) adds it
    <div class="flow-row" title={`${sources.value[f.s]?.name ?? f.s} · ${f.y}`} data-src={f.s} data-y={[sources.value[f.s]?.released, f.y].filter(Boolean).join(' ')}>
      <div class="flow-main">
        <span class="flow-k">{shareLabel(k)}</span>
        <span class="flow-v num">{fmtFig(f)}</span>
      </div>
      {before && before.length > 0 && (
        <div class="flow-main muted" style={{ marginTop: '2px' }}>
          <span>Before</span>
          <span class="num">{before.map((b) => `${fmtFig(b)} in ${b.y}`).join(' · ')}</span>
        </div>
      )}
      <div class="flow-sub">
        <span class="num">{f.y}</span> · {publisher(f.s)}
        {f.n ? ` · ${f.n}` : ''}
      </div>
    </div>
  );
  /** Earlier published values of the same flow (same key and unit), most recent first. When the latest period
   * holds several rows of that key (one per sub-passage, the note naming it) the note must match as well. */
  const earlier = (k: string, f: Fig) => {
    const twins = (periods[0]?.rows ?? []).filter((r) => r.k === k && r.f.u === f.u).length > 1;
    return periods.slice(1).flatMap((p) => p.rows.filter((r) => r.k === k && r.f.u === f.u && (!twins || r.f.n === f.n)).map((r) => r.f));
  };

  // PortWatch figures: the chokepoint's own counter, or the counter the page borrows (named, never under this name)
  const traffic = cp.seriesFrom ? pw?.headline : cp.traffic;
  const trafficVol = cp.seriesFrom ? pw?.headlineVol : cp.trafficVol;
  const counter = cp.seriesFrom ? pw?.name : cp.portwatchLabel ? cp.portwatchName : undefined;
  const seriesLabel = cp.seriesFrom ? (pw?.name ? `${pw.name} (PortWatch)` : undefined) : cp.portwatchLabel;
  const lastYears = calendarYearLines(pw?.annual);
  const laneRows = lanes ? lanes.chokepoints[cp.id] : undefined;
  // estimates written with a ceiling or a tonnage (the "at least" / "up to" form) replace the old "mapped lanes" figures
  const estimatesNew = !!cp.estimates?.some((e) => e.hi || e.mt);

  return (
    <>
      <div class="detail-head" style={{ '--kicker': 'var(--chokepoint-ink)' }}>
        <div class="detail-kicker">Chokepoint · {cp.kind}</div>
        <h2 class="detail-title">{cp.name}</h2>
      </div>
      <div class="panel-scroll">
        <div class="chips" style={{ marginTop: '8px' }}>
          <button class="chip" onClick={() => select({ kind: 'board', id: 'chokepoints' })} title="Every passage: the ships seen on AIS over the last 28 days against the 2023 average">All passages</button>
        </div>
        <AlertBanners chokepoints={[cp.id]} />
        <p class="prose" style={{ margin: '8px 0 0' }}>{cp.summary}</p>
        <PagesLine pages={cp.summarySrc} />
        {(traffic || trafficVol || cp.trafficRef) && (
          <div class="kpis">
            {traffic && <Kpi label={trafficLabel(traffic, 'Ships seen on AIS', counter)} f={traffic} note={traffic.n} span />}
            {trafficVol && <Kpi label={trafficLabel(trafficVol, 'Estimated cargo of these ships', counter)} f={trafficVol} note={trafficVol.n} span />}
            {cp.trafficRef && <Kpi label="Transits, official statistics" f={cp.trafficRef} note={cp.trafficRef.n} span />}
          </div>
        )}
        {pw === undefined ? (
          <Section title="Ships seen on AIS each week"><Skeleton lines={5} /></Section>
        ) : pw && chart ? (
          <Section
            title="Ships seen on AIS each week"
            aside={
              pw.vol && (
                <span class="tc-ranges" role="group" aria-label="Measure">
                  <button class="tc-btn" aria-pressed={mode === 'count'} onClick={() => setMode('count')} title="Vessels per day">Vessels</button>
                  <button class="tc-btn" aria-pressed={mode === 'vol'} onClick={() => setMode('vol')} title="Estimated trade volume, million tonnes per day">Mt</button>
                </span>
              )
            }
          >
            {seriesLabel && <div class="small" style={{ marginBottom: '6px', color: 'var(--ink-0)' }}>{seriesLabel}</div>}
            {cp.portwatchNote && <div class="muted small" style={{ marginBottom: '6px' }}>{cp.portwatchNote}</div>}
            {/* why the count is not the whole traffic here, with its page; the banner above has the short sentence */}
            {cp.ais && (
              <div style={{ marginBottom: '6px' }}>
                <div class="small">{cp.ais.why}</div>
                <PagesLine pages={cp.ais.src} />
              </div>
            )}
            <TimeChart
              x={chart.x}
              series={chart.series}
              unit={chart.vol ? 'Mt/day' : 'vessels/day'}
              stacked
              ranges={RANGES}
              defaultRange="3Y"
              view={win.current}
              onRange={(min, max) => { win.current = { min, max }; }}
              markers={markers}
              height={190}
              datePrefix="week of "
              ariaLabel={`${seriesLabel ?? cp.name} weekly ${chart.vol ? 'estimated trade volume of the ships seen on AIS' : 'transits seen on AIS'}`}
            />
            {lastYears.length > 0 && (
              <div class="ft" style={{ margin: '4px 0 6px' }}>
                <div class="muted small">Calendar years: transits seen on AIS and their estimated trade volume</div>
                {lastYears.map((r) => (
                  <div class="ft-row" key={r.y}>
                    <span class="ft-k num">{r.y}</span>
                    <span>
                      <span class="num">{r.n.toLocaleString('en-US')} transits · {fmtNum(r.mt)} Mt</span>
                      {r.split && <span class="muted small num" style={{ display: 'block' }}>{r.split}</span>}
                    </span>
                  </div>
                ))}
              </div>
            )}
            <SourceLine
              s={pw.s}
              y={`data to ${pw.y}`}
              n={chart.vol && pw.vol ? `${pw.vol.unit}; PortWatch's estimate of the trade volume carried, not deadweight` : pw.unit}
            />
            <div class="lt-foot">
              <CsvAction
                sources={[pw.s]}
                onClick={() => downloadCsv(`commodity-flows-atlas-${slug(cp.name)}-weekly-traffic-to-${pw.y}.csv`, weeklyCsv(pw, cp.id, cp.name, seriesLabel))}
                title="The whole weekly series, by ship type, with its source and licence, as a CSV file"
              />
            </div>
          </Section>
        ) : cp.portwatchNote ? (
          <Section title="Weekly traffic">
            <div class="muted small">{cp.portwatchNote}</div>
            {cp.seeAlso && cp.seeAlso.length > 0 && (
              <div class="chips" style={{ marginTop: '8px' }}>
                {cp.seeAlso.map((c) => (
                  <button class="chip" key={c} onClick={() => select({ kind: 'chokepoint', id: c })}>{chokepointName(c)}</button>
                ))}
              </div>
            )}
          </Section>
        ) : null}

        {periods.length > 0 && (
          <Section title="Published flows">
            {periods.map((p, pi) => (
              <div key={p.y} style={{ marginBottom: pi < periods.length - 1 ? '8px' : 0 }}>
                {periods.length > 1 && (
                  <div class="small num" style={{ color: 'var(--ink-1)', marginTop: pi ? '4px' : 0 }}>
                    {p.y}{pi === 0 ? ' · latest' : ''}
                  </div>
                )}
                {p.rows.map((s, i) => <FlowRow key={i} k={s.k} f={s.f} before={pi === 0 ? earlier(s.k, s.f) : undefined} />)}
              </div>
            ))}
          </Section>
        )}
        {/* dated sentences about a page of an authority, each with the page's address and date: nothing is drawn while the file loads or when the passage has none */}
        {notices?.[cp.id] && notices[cp.id].length > 0 && (
          <Section title="Official notices">
            {notices[cp.id].map((n, i) => (
              <div class="psg-notice" key={i} style={{ marginBottom: i < notices[cp.id].length - 1 ? '10px' : 0 }}>
                <div class="small num" style={{ color: 'var(--ink-1)' }}>{pageDateText(n.page)}</div>
                <p class="prose" style={{ margin: '2px 0 0' }}>{n.text}</p>
                <PagesLine pages={[n.page]} />
              </div>
            ))}
          </Section>
        )}
        {/* the estimates in their new form (a ceiling beside the floor), or the old fallback when no lane rows exist */}
        {cp.estimates && cp.estimates.length > 0 && (estimatesNew || !(laneRows && laneRows.length > 0)) && lanes !== undefined && (
          <Estimates cp={cp} withDefinition={estimatesNew} small={(g) => !!g && (lanes?.groups[g]?.seaborne ?? Infinity) < 1} />
        )}
        {lanes && laneRows && laneRows.length > 0 && <LaneTable doc={lanes} id={cp.id} name={cp.name} definitionHere={!estimatesNew} estimates={cp.estimates ?? []} />}
        {/* a sentence of the limits stands on a page and a date: with no page the block is not shown */}
        {cp.limits && cp.limitsSrc && cp.limitsSrc.length > 0 && (
          <Section title="Physical limits">
            <p class="prose">{cp.limits}</p>
            <PagesLine pages={cp.limitsSrc} />
          </Section>
        )}
        {((cp.alternatives && cp.alternatives.length > 0) || cp.detour) && (
          <Section title="Alternatives">
            {cp.detour && (
              <div class="alt-box" style={{ marginBottom: '8px' }} title={`${sources.value[cp.detour.s]?.name ?? cp.detour.s} · ${cp.detour.y}`}>
                <div class="alt-label">
                  Typical detour on mapped lanes: <b class="num">+{cp.detour.nm.toLocaleString('en-US')} nm / +{fmtNum(cp.detour.days)} days</b> (Atlas estimate)
                </div>
                {cp.detour.n && <div class="muted small" style={{ marginTop: '6px' }}>{cp.detour.n} · {cp.detour.y}</div>}
              </div>
            )}
            {(cp.alternatives ?? []).map((a, i) => (
              <div class="alt-box" key={i} style={{ marginBottom: '8px' }}>
                <div class="alt-label">{a.label}</div>
                {(a.extraDays != null || a.extraNm != null) && (
                  <div class="alt-stats num">
                    {a.extraDays != null && <span class="alt-days worse">{a.extraDays > 0 ? '+' : ''}{a.extraDays} days</span>}
                    {a.extraNm != null && <span>{a.extraNm > 0 ? '+' : ''}{a.extraNm.toLocaleString('en-US')} nm</span>}
                  </div>
                )}
                {a.note && <div class="muted small" style={{ marginTop: '6px' }}>{a.note}</div>}
                {a.src && a.src.length > 0 && <PagesLine pages={a.src} />}
              </div>
            ))}
          </Section>
        )}
        {related.length > 0 && (
          <Section title="Related events">
            {related.map((e) => (
              <button class="list-btn event-row" key={e.id} onClick={() => select({ kind: 'event', id: e.id })}>
                <i class="dot" style={{ background: EVENT_COLOR[e.kind] }} title={EVENT_KIND_LABEL[e.kind]} />
                <span class="grow">{e.title}</span>
                <span class="meta num">{fmtEventDate(e.date)}{e.end ? ` – ${fmtEventDate(e.end)}` : ''}</span>
              </button>
            ))}
          </Section>
        )}
        {/* PortWatch is cited under its chart; the page-level line stays on a page that shows no PortWatch series */}
        {!(cp.s === 'portwatch' && pw) && <SourceLine s={cp.s} />}
      </div>
    </>
  );
}
