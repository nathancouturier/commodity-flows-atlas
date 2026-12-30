/** Helpers shared by the freight detail views. */
import { useEffect, useMemo, useState } from 'preact/hooks';
import type { AltRouting, CoastPart, HistFlag, Lane, LaneFile, PortRef, PortRiver, PortRole } from '../../types';
import { commodityMeta, countryName, sources } from '../../lib/data';
import { FAMILY_COLOR, fmt, pct } from '../../lib/format';
import { NEUTRAL_LINE } from '../../lib/palette';
import { BASIS_QUALIFIER, altLabel, altOptions, chokepointName, loadFreightCatalogue, openFreightView, openVesselClass, vesselById, vesselClassList, vesselName, segmentOf, SEGMENT_COLOR } from '../../lib/freight';
import { commodity, select } from '../../lib/store';
import { PagesLine, Section, SourceLine, WayBack, shortSource } from '../ui';
import { monthYear } from '../../lib/infra';
import { arrivalSource } from '../../lib/portSplit';
import { coastsLine, oneVoyage, partnerCoastLine, passageShares, sharePercent } from '../../lib/coasts';
import { distancesNote, portAs, portsReadLine, routingSub, unknownPortNote } from '../../lib/provenance';
import { TimeChart, type TimeMarker } from '../charts/TimeChart';
import '../../styles/lane-engine.css';

/** Async loader hook: undefined = loading, null = missing/failed. */
export function useLoaded<T>(fn: () => Promise<T | null>, deps: unknown[]): T | null | undefined {
  const [v, setV] = useState<T | null | undefined>(undefined);
  useEffect(() => {
    let live = true;
    setV(undefined);
    fn().then(
      (r) => live && setV(r),
      () => live && setV(null),
    );
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return v;
}

/** Make sure vessel / chokepoint names resolve. */
export function useFreightCatalogue() {
  const n = vesselClassList.value.length;
  useEffect(() => {
    if (!n) loadFreightCatalogue().catch(() => {});
  }, [n]);
}

export const publisher = (s: string) => sources.value[s]?.publisher ?? s;

/** A freight route that the catalogue lacks (a generated id that a rebuild dropped, an old link): the Freight view is the way back. */
export const FreightWayBack = () => <WayBack onClick={openFreightView}>Routes by vessel class</WayBack>;

export function openCommodity(k: string) {
  if (!commodityMeta(k)) return;
  commodity.value = k;
  select({ kind: 'commodity', id: k });
}

/**
 * Chips that open commodity pages. `labels` names the product of a page where only one of its groups is meant (the ammonia of the
 * Urea & nitrogen page on a gas carrier, the oil of the Sunflower page on a tanker): the chip says the product and still opens the page.
 */
export function CommodityChips(props: { ids: string[]; labels?: Record<string, string> }) {
  return (
    <div class="chips">
      {props.ids.map((k) => {
        const page = commodityMeta(k)?.name ?? k;
        const label = props.labels?.[k];
        return (
          <button class="chip" key={k} onClick={() => openCommodity(k)} title={label ? `Opens the page ${page}` : undefined}>
            {label ?? page}
          </button>
        );
      })}
    </div>
  );
}

export function VesselChip(props: { id: string }) {
  const color = SEGMENT_COLOR[segmentOf(props.id)];
  // a class that the catalogue lacks has no page and no routes to filter: plain text, not a button
  if (vesselClassList.value.length && !vesselById.value[props.id])
    return (
      <span class="chip chip-static">
        <i class="dot" style={{ background: color }} />
        {vesselName(props.id)}
      </span>
    );
  return (
    <button class="chip" onClick={() => openVesselClass(props.id)}>
      <i class="dot" style={{ background: color }} />
      {vesselName(props.id)}
    </button>
  );
}

/**
 * Voyage strip: load port, the chokepoints crossed in order, discharge port. The two ports are captioned
 * text ("From", "To"); only chokepoints are chips, so a port is never read as a chokepoint.
 */
export function RouteStrip(props: { from: string; to: string; via: string[]; noneText?: string }) {
  return (
    <>
      <div class="strip" role="list">
        <span class="strip-port" role="listitem" title={`From ${props.from}`}>
          <span class="strip-k">From</span> {props.from}
        </span>
        {props.via.map((id) => (
          <span class="strip-step" role="listitem" key={id}>
            <span class="strip-link" aria-hidden="true" />
            <button class="strip-cp" onClick={() => select({ kind: 'chokepoint', id })} title={`Chokepoint: open ${chokepointName(id)}`}>
              {chokepointName(id)}
            </button>
          </span>
        ))}
        <span class="strip-step" role="listitem" title={`To ${props.to}`}>
          <span class="strip-link" aria-hidden="true" />
          <span class="strip-port">
            <span class="strip-k">To</span> {props.to}
          </span>
        </span>
      </div>
      {props.via.length === 0 && <div class="muted small strip-none">{props.noneText ?? 'No tracked chokepoint on this voyage.'}</div>}
    </>
  );
}

/**
 * Where the atlas read a port: the source page of its gateway row. The basis adds a short qualifier where it matters (a page that
 * names the cargo in the other direction, the plant the port serves, the country's general port). A port that no lane of the cargo uses has no page in
 * the lane file: its qualifier stands alone. Nothing for an end whose port is not known (UnknownPorts says it once for the card).
 */
export function PortSource({ p, basis, cls = 'le-src' }: { p?: Partial<PortRef> | null; basis?: string; cls?: string }) {
  const q = BASIS_QUALIFIER[p?.basis ?? basis ?? ''];
  if (!p?.s) return q ? <span class={cls}><span class="le-q"> ({q})</span></span> : null;
  const name = shortSource(p.s).replace(/\s*\(.*\)$/, '');
  return (
    <span class={cls}>
      {' · '}
      {p.url ? <a href={p.url} target="_blank" rel="noopener">{name}</a> : name}
      {q && <span class="le-q"> ({q})</span>}
    </span>
  );
}

/** The record a page cites for a port at one end of a lane or pair: the port's own in that role or, where a measured trade lands in the United States, the statistic that names the port. */
export function endPort(ports: LaneFile['ports'] | undefined, lane: Parameters<typeof arrivalSource>[0] | undefined, id: string, role: PortRole): Partial<PortRef> | null | undefined {
  const named = lane && arrivalSource(lane, role);
  return named ? { ...named, url: sources.value[named.s]?.url } : portAs(ports?.[id], role);
}

/** The share printed beside a port of a measured lane: that of the customs district of the port, not of the port alone. */
export function DistrictShare({ w }: { w: number | null | undefined }) {
  return w == null ? null : <> (its district: <span class="num">{pct(w, true)}</span>)</>;
}

type End = { unknown?: boolean } | null | undefined;

/** One line, once per card, when no page names the port of an end: `load` and `discharge` are the ports shown for each end. */
export function UnknownPorts({ load, discharge, cls = 'muted small le-unknown' }: { load: End[]; discharge: End[]; cls?: string }) {
  const some = (ports: typeof load) => ports.some((p) => p?.unknown);
  const part = [load, discharge].some((ports) => some(ports) && ports.some((p) => p && !p.unknown));
  const text = unknownPortNote(some(load), some(discharge), part);
  return text ? <div class={cls}>{text}</div> : null;
}

/**
 * The month the pages named for the ports above were read, once per block (the lane file's `portsRead`). Nothing when no port of the
 * block names a page: the gap is already said port by port, and nothing was read for this block.
 */
export function PortsRead({ month, refs, cls = 'muted small le-read' }: { month?: string; refs: (Partial<PortRef> | null | undefined)[]; cls?: string }) {
  const text = portsReadLine(month, refs, monthYear);
  return text ? <div class={cls}>{text}</div> : null;
}

/**
 * The ports of a lane, route or pair that are up a river (pipeline/freight/river_legs.py): the distance includes the leg and the
 * line is drawn straight from the port to the mouth. One sentence per port, with the page that gives the length.
 */
export function RiverNotes({ rivers }: { rivers: (PortRiver | undefined | null)[] }) {
  const seen = new Set<string>();
  const list = rivers.filter((r): r is PortRiver => !!r && !seen.has(r.n) && !!seen.add(r.n));
  if (!list.length) return null;
  return (
    <>
      {list.map((r) => (
        <div class="muted small le-river" key={r.n} style={{ marginTop: '6px' }}>
          {r.n} <a href={r.url} target="_blank" rel="noopener">{shortSource(r.s).replace(/\s*\(.*\)$/, '')}</a>
        </div>
      ))}
    </>
  );
}

/**
 * The voyage with the chokepoints it has to cross. `viaAlt` lists passages that only some options cross. Two or more
 * options (parallel straits) read "One of:", the passages one option crosses together staying together; a single
 * passage reads "May also cross:" (another port option, or a route of similar length, avoids it). `way` says that the
 * voyage is made in two ships, with a pipeline between them, and names its pages. `lane`, on the page of a lane, gives
 * the shares of a trade whose coasts do not cross the same passages; where its passages are those of the main port only
 * (`drawn`), the words speak of this voyage and not of every option of the lane.
 */
export function ViaSection(props: { from: string; to: string; via: string[]; viaAlt?: string[][]; way?: Lane['way']; lane?: CoastLane; others?: string | null }) {
  const n = props.via.length;
  const alt = props.viaAlt ?? [];
  const one = !!props.lane && oneVoyage(props.lane);
  return (
    <Section title="Voyage" aside={n > 0 && <span class="muted strip-count">{n} chokepoint{n === 1 ? '' : 's'} crossed{alt.length > 0 && !one && ' on every option'}</span>}>
      <RouteStrip from={props.from} to={props.to} via={props.via} noneText={alt.length ? (one ? 'No chokepoint has to be crossed on this voyage.' : 'No chokepoint is crossed on every option.') : undefined} />
      {alt.map((list) => (
        <div class="le-oneof" key={list.join()}>
          <span class="le-oneof-k">{altLabel(list)}</span>
          {altOptions(list).map((option, i, all) => (
            <span class="le-option" key={option.join()}>
              {option.map((id, j) => (
                <>
                  {j > 0 && <span class="le-and">and</span>}
                  <button class="chip" key={id} onClick={() => select({ kind: 'chokepoint', id })} title={`Chokepoint: open ${chokepointName(id)}`}>
                    {chokepointName(id)}
                  </button>
                </>
              ))}
              {i < all.length - 1 && <span class="le-sep" aria-hidden="true">·</span>}
            </span>
          ))}
        </div>
      ))}
      {props.others && <p class="le-note">{props.others}</p>}
      {props.way && <p class="le-note">{props.way.n}</p>}
      <PagesLine pages={props.way?.src} />
      {props.lane && <CoastShares lane={props.lane} />}
    </Section>
  );
}

type CoastLane = Pick<Lane, 'o' | 'd' | 'via' | 'viaAlt' | 'drawn' | 'coasts' | 'wSrc'>;

/**
 * What share of a trade of the United States crosses each passage, under the route drawn, when its coasts do not cross the same ones: the pages of the passages count these shares.
 * Nothing for any other lane. `source`: false where the card names the statistic beside the ports.
 */
export function CoastShares({ lane, source = true }: { lane: CoastLane; source?: boolean }) {
  const rows = passageShares(lane);
  if (!rows.length || !lane.wSrc) return null;
  const parts = lane.coasts as CoastPart[];
  const end = lane.d === 'USA' ? 'discharge' : 'load';
  const partnerLine = partnerCoastLine(parts, end, countryName(end === 'load' ? lane.d : lane.o));
  return (
    <div class="le-coasts">
      <table class="le-shares">
        <thead>
          <tr>
            <th scope="col">Share of the trade</th>
            <th scope="col">Has to cross</th>
            <th scope="col">May cross</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.ids.join()}>
              <th scope="row">
                {r.ids.map((id, i, all) => (
                  <>
                    <span class="le-gate" key={id}>
                      <button class="link-btn link-inline" onClick={() => select({ kind: 'chokepoint', id })} title={`Chokepoint: open ${chokepointName(id)}`}>
                        {chokepointName(id)}
                      </button>
                      {i < all.length - 1 && ','}
                    </span>{' '}
                  </>
                ))}
              </th>
              <td class="num">{sharePercent(r.must)}</td>
              <td class="num">{sharePercent(r.may)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p class="le-note">
        The route drawn is that of the main port. {coastsLine(parts, end, lane.wSrc.y)}{partnerLine && <> {partnerLine}</>} The pages of the passages count these shares.
      </p>
      {source && <SourceLine s="atlas" y={lane.wSrc.y} n={`${shortSource(lane.wSrc.s)} (original data), customs districts; shares and routes by the atlas`} />}
    </div>
  );
}

/** The one line under a list of distances that has no tile of its own: it names the network the distances were routed on. */
export function DistancesNote() {
  return <div class="muted small dist-note" style={{ marginTop: '6px' }}>{distancesNote(sources.value['eurostat-searoute'])}</div>;
}

function AltOne(props: { a: AltRouting; last: boolean }) {
  const a = props.a;
  const d = a.extraDays;
  return (
    <div class="alt-box">
      <div class="alt-label">{a.label}</div>
      <div class="alt-stats">
        <span class={`alt-days num ${d > 0 ? 'worse' : d < 0 ? 'better' : ''}`} title="Atlas estimate vs the main routing">
          {d > 0 ? '+' : d < 0 ? '−' : '±'}
          {fmt(Math.abs(d))} days
        </span>
        <span class="num">{fmt(a.distanceNm)} nm</span>
      </div>
      {a.via.length > 0 && (
        <div class="chips" style={{ marginTop: '8px' }}>
          {a.via.map((id) => (
            <button class="chip" key={id} onClick={() => select({ kind: 'chokepoint', id })}>
              via {chokepointName(id)}
            </button>
          ))}
        </div>
      )}
      {a.when && <div class="muted small" style={{ marginTop: '6px' }}>{a.when}</div>}
      {a.status?.map((n) => <div class="muted small alt-status" key={n.text}>{n.text}</div>)}
      {props.last && <div class="muted small" style={{ marginTop: '6px' }}>{routingSub(sources.value['eurostat-searoute'])}</div>}
    </div>
  );
}

/**
 * Alternative routings: every entry of `alts` (a lane's alternatives; `alt` alone for a route), or the `note`
 * that says why none is shown (the way round is more than three times as long).
 */
export function AltBox(props: { alt?: AltRouting; alts?: AltRouting[]; note?: string }) {
  const list = props.alts?.length ? props.alts : props.alt ? [props.alt] : [];
  if (!list.length && !props.note) return null;
  return (
    <Section title="Alternative routing">
      {list.map((a, i) => <AltOne key={a.label} a={a} last={i === list.length - 1} />)}
      {!list.length && props.note && <p class="le-note">{props.note}</p>}
    </Section>
  );
}

/** What a flagged year of a history chart is called in the chart's hover list. */
const FLAG_TITLE: Partial<Record<HistFlag, string>> = {
  est: 'Atlas estimate (tonnage from the declared value)',
  check: 'Checked against a national statistic: see the note',
  nodata: 'No figure for this year',
  suspect: 'Not shown: the declared value does not fit the tonnage',
};
/** What a flagged year is called, in the hover list of a history chart and in the table behind it. */
function flagTitle(f: HistFlag, y: string, volumeYears?: string[]): string | undefined {
  return f === 'est' && volumeYears?.includes(y) ? "Atlas estimate (tonnage from a volume in the United States' own export statistics)" : FLAG_TITLE[f];
}
const DAY = 86400;

/** Annual history bars (2005-2024 style). `flags` marks the years that are estimated, checked or have no figure. */
/** `volumeYears`: the estimated years whose tonnage is made from a volume in the United States' own export statistics, not from the declared value. */
export function HistoryChart(props: { years: number[]; values: (number | null)[]; unit: string; color?: string; label?: string; flags?: Record<string, HistFlag>; allEst?: boolean; volumeYears?: string[] }) {
  const x = useMemo(() => props.years.map((y) => Date.UTC(y, 0, 1) / 1000), [props.years]);
  const series = useMemo(
    () => [{ label: props.label ?? 'Volume', values: props.values, color: props.color ?? FAMILY_COLOR.freight }],
    [props.values, props.label, props.color],
  );
  // a ribbon under the bars, one year wide and centred on the bar
  const markers = useMemo<TimeMarker[] | undefined>(() => {
    const out: TimeMarker[] = [];
    for (const [y, f] of Object.entries(props.flags ?? {})) {
      const title = flagTitle(f, y, props.volumeYears);
      if (!title) continue;
      const t = Date.UTC(Number(y), 0, 1) / 1000;
      out.push({ t: t - 182 * DAY, end: t + 182 * DAY, title: `${y}: ${title}`, subtle: true, color: f === 'est' ? FAMILY_COLOR.energy : NEUTRAL_LINE });
    }
    return out.length ? out : undefined;
  }, [props.flags, props.volumeYears]);
  // the readout prints an estimated year with the two significant digits the lane figure has; in a group that is an
  // Atlas estimate as a whole (allEst) every year is one
  const estimated = useMemo(() => props.years.map((y) => !!props.allEst || props.flags?.[String(y)] === 'est'), [props.years, props.flags, props.allEst]);
  // the table behind the chart says what the hover list says of a flagged year, and "Atlas estimate" for any other estimated year that has a figure
  const notes = useMemo(
    () => props.years.map((y, i) => { const f = props.flags?.[String(y)]; return (f ? flagTitle(f, String(y), props.volumeYears) : undefined) ?? (estimated[i] && props.values[i] != null ? 'Atlas estimate' : undefined); }),
    [props.years, props.flags, props.volumeYears, props.values, estimated],
  );
  return <TimeChart x={x} series={series} unit={props.unit} bars xFormat="year" height={130} zoom={false} markers={markers} estimated={estimated} ariaLabel={`Annual volume, ${props.unit}`} table notes={notes} />;
}
