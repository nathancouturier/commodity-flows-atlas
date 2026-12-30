/** Seaborne lane (origin -> destination for one commodity group). */
import { useEffect } from 'preact/hooks';
import type { CaveatsFile, HistFlag, LaneFile, Lane, LaneTransit, PortSplitFile, Route } from '../../types';
import { countryName, commodityMeta, sources } from '../../lib/data';
import { editionYear, ladenSub, portsReadPlace, routingSub, routingTitle } from '../../lib/provenance';
import { fmt, fmtEst, fmtFlow, pct, FAMILY_COLOR } from '../../lib/format';
import { drawnVoyage, otherPortsLine } from '../../lib/coasts';
import { LANE_GROUPS, altOptions, beyondWarning, caveatText, chokepointName, closedText, corridorHas, lacksSpeed, laneChipLabels, laneEst, laneGroup, laneShare, laneVoyage, loadCaveats, loadLaneFile, loadRoutes, pairSaid, transitWho, vesselById } from '../../lib/freight';
import { flyToLine } from '../../map/controller';
import { loadPortArrivals, loadPortSplit } from '../../lib/infra';
import { arrivalEntry, arrivalLine, arrivalPorts, coverage, endPorts, entryFor, gatewayLine, openPortsLine } from '../../lib/portSplit';
import { inkOf } from '../../lib/palette';
import { select, year } from '../../lib/store';
import { Section, SourceLine, SourcesLine, FoldNote, Kpi, Skeleton, Placeholder, AlertBanners, WayBack, shortSource } from '../ui';
import { LaneMonthly } from '../MonthlyTrade';
import LanePortSplit from './LanePortSplit';
import { AltBox, CommodityChips, DistancesNote, DistrictShare, HistoryChart, PortSource, PortsRead, RiverNotes, UnknownPorts, ViaSection, VesselChip, endPort, openCommodity, publisher, useFreightCatalogue, useLoaded } from './shared';
import '../../styles/lane-engine.css';

interface Loaded { file: LaneFile; lane: Lane }

/** Years of a history flag, in order. */
const flagYears = (flags: Record<string, HistFlag> | undefined, f: HistFlag) =>
  Object.entries(flags ?? {}).filter(([, v]) => v === f).map(([y]) => y).sort();

/** One line per kind of flagged year under the history chart (estimated, no record, hidden, checked, kept). */
function HistFlagNotes({ lane }: { lane: Lane }) {
  const flags = lane.histFlags;
  const notes = lane.histNotes ?? {};
  // the years estimated from a volume in the United States' own export statistics are told apart from those estimated from the declared value
  const fromVolume = flagYears(flags, 'est').filter((y) => lane.histVolume?.includes(y));
  const est = flagYears(flags, 'est').filter((y) => !fromVolume.includes(y));
  const nodata = flagYears(flags, 'nodata');
  const kept = flagYears(flags, 'kept');
  const lines: [string | null, string][] = [];
  if (fromVolume.length) lines.push(['Atlas estimate', `tonnage computed from a volume in the United States' own export statistics (all modes): ${fromVolume.join(', ')}`]);
  if (est.length) lines.push(['Atlas estimate', `tonnage computed from the declared value: ${est.join(', ')}`]);
  for (const y of flagYears(flags, 'suspect')) lines.push([null, notes[y] ?? `${y}: the declared value does not fit the tonnage; not shown`]);
  // a year can lack a figure because customs data hold none, or because the atlas does not read the series before a
  // given year (the lane's own notes then say why): the two are not the same statement
  const why = nodata.filter((y) => notes[y]);
  const none = nodata.filter((y) => !notes[y]);
  if (why.length) lines.push(['No figure', `${why.length > 1 ? `${why[0]} to ${why[why.length - 1]}` : why[0]}: ${lane.histNote ?? notes[why[0]].replace(/^\d{4}: /, '')}`]);
  if (none.length) lines.push(['No customs record', none.join(', ')]);
  for (const y of flagYears(flags, 'check')) lines.push([`${y}, checked`, notes[y] ?? 'checked against another source']);
  if (kept.length) lines.push(['Kept as reported', `the declared value moved with the tonnage: ${kept.join(', ')}`]);
  if (!lines.length) return null;
  return (
    <ul class="le-flags">
      {lines.map(([k, t]) => <li key={k + t}>{k && <><b>{k}</b>: </>}{t}</li>)}
    </ul>
  );
}

export default function LaneView({ id }: { id: string }) {
  useFreightCatalogue();
  const d = useLoaded<Loaded>(
    () =>
      loadLaneFile(laneGroup(id)).then((file) => {
        const lane = file.lanes.find((l) => l.id === id);
        return lane ? { file, lane } : null;
      }),
    [id],
  );
  const routes = useLoaded<Route[]>(() => loadRoutes(), []);
  const caveats = useLoaded<CaveatsFile>(() => loadCaveats(), []);

  useEffect(() => {
    if (d?.lane.g) flyToLine(d.lane.g);
  }, [d]);

  const [, pair = ''] = id.split(':');
  const [o, dd] = pair.split('-');
  // the split of the United States' exports between customs districts and terminals, or of its imports between the districts where they land: asked for by its lanes only
  const split = useLoaded<PortSplitFile>(() => (o === 'USA' ? loadPortSplit() : dd === 'USA' ? loadPortArrivals() : Promise.resolve(null)), [o, dd]);
  const head = (kicker: string) => (
    <div class="detail-head">
      <div class="detail-kicker">{kicker}</div>
      <h2 class="detail-title">{o && dd ? `${countryName(o)} → ${countryName(dd)}` : id}</h2>
    </div>
  );
  if (d === undefined)
    return (<>{head('Seaborne lane')}<div class="panel-scroll"><Skeleton page lines={7} /></div></>);
  // the page of the lane's commodity, when its id names one: the way back from a lane that the files no longer have
  const group = id.split(':')[0];
  const page = commodityMeta(group) ? group : Object.keys(LANE_GROUPS).find((k) => LANE_GROUPS[k].includes(group) && commodityMeta(k));
  if (d === null)
    return (<>{head('Seaborne lane')}<div class="panel-scroll"><Placeholder>This lane is not in the atlas.{page && <WayBack onClick={() => openCommodity(page)}>{`${commodityMeta(page)?.name} page`}</WayBack>}</Placeholder></div></>);

  const { file, lane } = d;
  const meta = commodityMeta(lane.k);
  const color = meta ? FAMILY_COLOR[meta.family] : undefined;
  const mixed = lane.mode === 'mixed';
  const kicker = `${mixed ? 'Sea and overland lane' : 'Seaborne lane'} · ${file.label ?? meta?.name ?? file.group}`;
  const pub = publisher(file.s);
  const portNames = (ids: string[]) => ids.map((p) => file.ports[p]?.name ?? p);
  // a sentence names the country of an end whose port is not known
  const placeNames = (ids: string[], iso: string) => ids.map((p) => (file.ports[p]?.unknown ? countryName(iso) : (file.ports[p]?.name ?? p)));
  const loadP = portNames(lane.load);
  const disP = portNames(lane.discharge);
  const matching = (routes ?? []).filter((r) => corridorHas(r, file.group, lane.o, lane.d));
  const groupName = file.label ?? meta?.name ?? file.group;
  // History timeline: the flow and its share of seaborne trade are those of the selected year
  const yr = year.value;
  const yi = yr != null ? file.years.indexOf(yr) : -1;
  const past = yi >= 0 && yr !== lane.flow.y;
  const caveat = lane.caveat ? caveats?.[lane.caveat] : undefined;
  // a warning on a country's whole cargo opens with the sentence on this lane, and its text is folded under it
  const warning = caveat && caveatText(caveat, lane.o, lane.d);
  // the note on the flow describes the latest year, not the one the timeline shows (a past year has its own, if any); the warning above it is not said again
  const n = past ? lane.histNotes?.[String(yr)] : beyondWarning(lane.flow.n, warning);
  const flowV = past ? lane.hist[yi] : lane.flow.v;
  const flowY = past ? yr! : lane.flow.y;
  // an estimated tonnage is an Atlas estimate: labelled as one and printed with two significant digits
  const est = past ? lane.histFlags?.[String(yr)] === 'est' : laneEst(lane);
  const seaV = past ? file.seaborne[yi] : null;
  // the history of a pair whose split by mode is known is in all modes: its figure of a past year is no share of the seaborne trade
  const share = past ? (flowV != null && seaV && !lane.histAll ? flowV / seaV : null) : laneShare(lane, file);
  const shareY = past ? yr! : file.y;
  const noFigure = !flowV;
  const flowLabel = `Flow${mixed || (lane.histAll && past) ? ', all modes' : lane.histAll || lane.seaSrc ? ', by sea' : ''} · ${flowY}`;
  // two mainland countries of the EU: the tonnage is the part by sea of the port statistics, whatever the year
  const flowPub = lane.seaSrc ? `${pub} and ${shortSource(lane.seaSrc)}` : pub;
  // sea through a foreign port: one transit port, or two when both ends are landlocked (loading end first)
  const transits: { t: LaneTransit; end: string | null }[] = [];
  if (lane.transit) transits.push({ t: lane.transit, end: lane.transit2 ? lane.o : lane.load.includes(lane.transit.port) ? lane.o : lane.discharge.includes(lane.transit.port) ? lane.d : null });
  if (lane.transit2) transits.push({ t: lane.transit2, end: lane.d });
  const who = transitWho(transits.filter((x) => !!x.end).map((x) => ({ end: x.end!, c: x.t.c, landlocked: x.t.landlocked })), countryName);
  // the line that dates the port pages sits where the page it dates is named: under "Sea via" when only a transit port names one
  const portRefs = [
    ...endPorts(lane, 'load').map((x) => endPort(file.ports, lane, x.id, 'load')),
    ...endPorts(lane, 'discharge').map((x) => endPort(file.ports, lane, x.id, 'discharge')),
  ];
  const readAt = portsReadPlace(portRefs, transits.map((x) => x.t));
  const classSpeed = lane.vclass[0] ? vesselById.value[lane.vclass[0]]?.speed : undefined;
  // undefined until the registry has loaded: the tile then prints the label without version and year
  const edition = sources.value['eurostat-searoute'];
  const noSpeed = !classSpeed && lacksSpeed(lane.vclass[0]);
  // the same three figures end the label of the ship that runs the lane on the map (map/voyageShip.ts)
  const voyage = laneVoyage(lane);
  // coast options: "9,251 nm from New Orleans, or 4,352 nm from Kalama"
  const opts = lane.opts ?? [];
  const loadsDiffer = opts.some((o) => !lane.load.includes(o.load));
  const disDiffer = opts.some((o) => !lane.discharge.includes(o.discharge));
  const where = (l: string[], t: string[]) => [loadsDiffer && `from ${placeNames(l, lane.o).join(' / ')}`, disDiffer && `to ${placeNames(t, lane.d).join(' / ')}`].filter(Boolean).join(' ');
  const distances = opts.length
    ? [
        { nm: lane.distanceNm, at: where(lane.load, lane.discharge) },
        ...opts.map((o) => ({ nm: o.nm, at: where([o.load], [o.discharge]) })),
      ]
    : [];
  // the ports of the United States of a lane whose shares are measured: that of the district which has half, or those of the two largest, with their shares
  const loads = endPorts(lane, 'load');
  const discharges = endPorts(lane, 'discharge');
  // a lane that has a split by customs district or terminal: the sentence under the shares replaces the one that says no source splits the trade
  const arrives = lane.d === 'USA';
  // a lane into the United States kept for its history ends at the usual port of its cargo: the arrivals of the file are of one year, and its page says which where it has a choice of ports
  const arrived = arrives ? arrivalEntry(split, file.group, lane.o) : null;
  const splitEntry = !arrives ? entryFor(split, file.group, lane.d) : lane.set === 'history' ? null : arrived;
  const basisNote = split && splitEntry
    ? arrives
      ? arrivalLine(
          arrivalPorts(split, splitEntry, lane.o).slice(0, discharges.length).map((x, i) => ({ ...x, port: portNames([discharges[i].id])[0] })),
          { y: split.groups[file.group].y, country: countryName(lane.o), mixed, part: coverage(splitEntry, split.groups[file.group].y, { kt: lane.flow.u === 'Mt' ? lane.flow.v * 1000 : lane.flow.v, y: lane.flow.y }) },
        )
      : gatewayLine(lane.portBasis, portNames(loads.map((x) => x.id)), mixed, loads.map((x) => (file.ports[x.id]?.c && file.ports[x.id].c !== lane.o ? countryName(file.ports[x.id].c) : null)))
    : lane.portBasis === 'open'
      ? openPortsLine(!!lane.portRule, arrived && split ? split.groups[file.group].y : null)
      : lane.portBasis === 'measured'
        ? `The port of ${arrives ? 'arrival' : 'loading'} comes from the shares of the customs districts.`
        : lane.portBasis === 'rule'
          ? 'Ports chosen by a coast rule (Atlas assumption).'
          : null;

  return (
    <>
      <div class="detail-head" style={{ '--kicker': color ? inkOf(color) : undefined }}>
        <div class="detail-kicker">{kicker}</div>
        <h2 class="detail-title">{countryName(lane.o)} → {countryName(lane.d)}</h2>
      </div>
      <div class="panel-scroll">
        <AlertBanners chokepoints={drawnVoyage(lane).via} status={lane.status} />
        {caveat && (
          <div class="alert alert-medium le-caveat" role="note">
            <div class="alert-head"><b>Note on the customs data</b></div>
            <p>{closedText(warning)}</p>
            {warning !== caveat.text && <FoldNote text={caveat.text} />}
          </div>
        )}
        <div class="kpis">
          {flowV == null ? (
            <Kpi label={flowLabel} value="—" sub={`${flowPub} · ${flowY}`} note={n ?? lane.histNote ?? `No figure for ${flowY}`} span s={file.s} y={flowY} />
          ) : flowV === 0 ? (
            <Kpi label={flowLabel} value="—" sub={`${flowPub} · ${flowY}`} note={`No ${lane.seaSrc ? 'tonnage by sea' : 'flow'} recorded in ${flowY}.${lane.set === 'history' ? ' The lane is drawn on the map only in the years when it was among the largest pairs of its group.' : ''}`} span s={file.s} y={flowY} />
          ) : est ? (
            <Kpi label={flowLabel} value={`${fmtEst(flowV, true)} ${file.unit}`} sub={`Atlas estimate · ${flowY}`} title={`Atlas estimate, ${flowY}`} note={n ?? 'Atlas estimate: tonnage computed from the declared value (CEPII BACI).'} span s="atlas" y={flowY} />
          ) : (
            <Kpi label={flowLabel} f={past ? { v: flowV, u: file.unit, y: flowY, s: file.s } : lane.flow} sub={lane.seaSrc ? `${flowPub} · ${flowY}` : undefined} value={`${fmtFlow(flowV, file.unit)} ${file.unit}`} note={n} span={!!n} />
          )}
          {!mixed && !noFigure && !(lane.histAll && past) && (
            <Kpi label="Share of seaborne trade" value={pct(share, (flowV ?? 0) > 0)} sub={`${pub} · ${shareY}`} title={`Share of seaborne ${groupName} trade (${file.s}, ${shareY}); Atlas calc`} s={file.s} y={shareY} />
          )}
          {lane.shareDest != null && !noFigure && !lane.flow.est && (
            <Kpi label={`Share of ${countryName(lane.d)} imports${past ? ` · ${file.y}` : ''}`} value={pct(lane.shareDest, lane.flow.v > 0)} sub={`${pub} · ${file.y}`} title={`Share of ${countryName(lane.d)}'s imports of ${groupName} (${file.s}, ${file.y}); Atlas calc`} s={file.s} y={file.y} />
          )}
          <Kpi label="Distance" value={`${voyage.nm} nm`} sub={routingSub(edition, { mainPorts: opts.length > 0 })} title={`${mixed ? 'Along the sea route the atlas draws; this trade also moves overland' : 'Along the mapped sea route'}. ${routingTitle(edition)}`} s="eurostat-searoute" y={editionYear(edition) ?? undefined} />
          <Kpi
            label="Laden days"
            value={voyage.days != null ? `${voyage.days} d` : '—'}
            sub={classSpeed ? ladenSub(voyage.kn!, classSpeed.y) : noSpeed ? 'No assumed speed for this class' : 'Atlas estimate'}
            s={classSpeed ? 'atlas' : undefined}
            y={classSpeed?.y}
            title={
              classSpeed
                ? `Distance at the assumed laden service speed of the primary vessel class, ${fmt(classSpeed.v)} kn (Atlas assumption)`
                : noSpeed
                  ? 'The atlas publishes no assumed laden service speed for the primary vessel class, so it shows no laden days'
                  : 'Distance at the assumed laden service speed of the primary vessel class (Atlas assumption)'
            }
          />
        </div>
        <LaneMonthly file={file} lane={lane} color={color} said={pairSaid(caveat, lane.o, lane.d)} />
        {lane.vclass.length > 0 && (
          <Section title="Typical vessels">
            <div class="chips">{lane.vclass.map((v) => <VesselChip key={v} id={v} />)}</div>
            <div class="muted small" style={{ marginTop: '6px' }}>Typical (Atlas assumption), primary class first.</div>
          </Section>
        )}
        {(loadP.length > 0 || disP.length > 0) && (
          <Section title="Typical ports (Atlas assumption)">
            {transits.length > 0 && (
              <div class="le-transit">
                Sea via{' '}
                {transits.map(({ t }, i) => (
                  <span key={t.port}>
                    {i > 0 && ' and '}
                    <b>{file.ports[t.port]?.name ?? t.port}</b>, {countryName(t.c)}
                    <PortSource p={{ s: t.s, url: t.url, basis: t.basis }} />
                  </span>
                ))}
                .{who && <> {who}</>}
                {readAt === 'transit' && <PortsRead month={file.portsRead} refs={transits.map((x) => x.t)} />}
              </div>
            )}
            <div class="ft">
              {loadP.length > 0 && (
                <div class="ft-row"><span class="ft-k">Load</span><span>{loads.map(({ id: p, w }) => <span class="le-port" key={p}>{portNames([p])[0]}{loads.length > 1 && <DistrictShare w={w} />}<PortSource p={endPort(file.ports, lane, p, 'load')} /></span>)}</span></div>
              )}
              {disP.length > 0 && (
                <div class="ft-row"><span class="ft-k">Discharge</span><span>{discharges.map(({ id: p, w }) => <span class="le-port" key={p}>{portNames([p])[0]}{discharges.length > 1 && <DistrictShare w={w} />}<PortSource p={endPort(file.ports, lane, p, 'discharge')} /></span>)}</span></div>
              )}
            </div>
            {readAt === 'ports' && <PortsRead month={file.portsRead} refs={[...portRefs, ...transits.map((x) => x.t)]} />}
            <UnknownPorts load={loads.map((x) => file.ports[x.id])} discharge={discharges.map((x) => file.ports[x.id])} />
            {lane.set === 'history' && [...loads, ...discharges].some((x) => file.ports[x.id] && !file.ports[x.id].unknown) && (
              <div class="muted small le-years">These are the ports of the trades of {file.y}. In the years of this lane the cargo may have used another port.</div>
            )}
            {distances.length > 0 && (
              <div class="le-dist">
                {distances.map((x, i) => (
                  <span key={i}>
                    {i > 0 && ', or '}
                    <span class="num">{fmt(x.nm)} nm</span>{x.at && ` ${x.at}`}
                  </span>
                ))}
              </div>
            )}
            {distances.length > 0 && <DistancesNote />}
            {basisNote && !splitEntry && <div class="muted small" style={{ marginTop: '6px' }}>{basisNote}</div>}
            <RiverNotes rivers={[...lane.load, ...lane.discharge, ...opts.flatMap((o) => [o.load, o.discharge])].map((id) => file.ports[id]?.river)} />
          </Section>
        )}
        {split && splitEntry && <LanePortSplit split={split} entry={splitEntry} groupName={groupName} country={countryName(arrives ? lane.o : lane.d)} note={basisNote} />}
        <ViaSection
          from={placeNames(lane.load, lane.o)[0] ?? countryName(lane.o)}
          to={placeNames(lane.discharge, lane.d)[0] ?? countryName(lane.d)}
          {...drawnVoyage(lane)}
          way={lane.way}
          lane={lane}
          others={otherPortsLine(lane, (p, end) => placeNames([p], end === 'load' ? lane.o : lane.d)[0], { passage: chokepointName, options: altOptions })}
        />
        <AltBox alts={lane.alts} alt={lane.alt} note={lane.altNote} />
        {lane.hist.length > 1 && (
          <Section title={`Volume ${file.years[0]}–${file.years[file.years.length - 1]}${lane.histAll ? ', all modes' : lane.seaSrc ? ', by sea' : ''}`}>
            <HistoryChart years={file.years} values={lane.hist} unit={file.unit} color={color} flags={lane.histFlags} allEst={file.s === 'atlas'} volumeYears={lane.histVolume} />
            <HistFlagNotes lane={lane} />
            {lane.histSrc || lane.seaSrc ? (
              // the estimated years are the atlas's own figures made from other sources, and the part by sea is Eurostat's: they are named beside the customs file
              <SourcesLine
                items={[{ s: file.s, y: `${file.years[0]}–${file.years[file.years.length - 1]}` }, ...(lane.seaSrc ? [{ s: lane.seaSrc, y: `${file.years[0]}–${file.years[file.years.length - 1]}` }] : []), ...Object.entries(lane.histSrc ?? {}).map(([y, s]) => ({ s, y }))]}
                n={`${file.unit}${lane.histAll ? ', all modes of transport' : ''}${lane.seaSrc && lane.histNote && !lane.histFlags ? ` · ${lane.histNote}` : ''}`}
              />
            ) : (
              <SourceLine s={file.s} y={`${file.years[0]}–${file.years[file.years.length - 1]}`} n={lane.histNote && !lane.histFlags ? `${file.unit} · ${lane.histNote}` : file.unit} />
            )}
          </Section>
        )}
        {matching.length > 0 && (
          <Section title="Routes on this corridor">
            {matching.map((r) => (
              <button class="list-btn" key={r.id} onClick={() => select({ kind: 'route', id: r.id })}>
                {r.benchmark && <span class="code-badge sm">{r.id}</span>}
                <span class="grow">{r.name}</span>
                <span class="meta num">{fmt(r.distanceNm)} nm</span>
              </button>
            ))}
            <DistancesNote />
          </Section>
        )}
        <Section title="Commodity">
          <CommodityChips ids={[lane.k]} labels={laneChipLabels(lane)} />
        </Section>
      </div>
    </>
  );
}
