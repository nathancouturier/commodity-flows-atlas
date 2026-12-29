/** Vessel size class: size band, standard vessel, world fleet, cargoes, constraints, canal limits, routes served. */
import { useState } from 'preact/hooks';
import type { FleetFile, Route, VesselClass, VesselStd } from '../../types';
import { fmt } from '../../lib/format';
import { inkOf } from '../../lib/palette';
import { load, sourceLabel } from '../../lib/data';
import { loadRoutes, loadVesselClasses, SEGMENT_COLOR, SEGMENT_LABEL, vesselName } from '../../lib/freight';
import { select } from '../../lib/store';
import { sourceText } from '../../lib/infra';
import { figureYear, pageDateText } from '../../lib/provenance';
import { Section, SourceLine, PagesLine, Kpi, Skeleton, Placeholder } from '../ui';
import { CommodityChips, DistancesNote, FreightWayBack, publisher, useFreightCatalogue, useLoaded } from './shared';
import { ShippingCompaniesBlock } from '../Companies';
import { RouteSwatch } from '../RouteSwatch';

/**
 * A figure's own page (an article or a service page) when it has one, else the registry entry. A page that carries no date has `read`
 * (the month it was read): the line says "read November 2026" and the citation takes "read 2026", never the year of the figure.
 */
function PageLine(props: { s?: string; url?: string; y?: number; read?: string; what?: string }) {
  if (!props.s) return null;
  if (!props.url || props.s === 'atlas') return <SourceLine s={props.s} y={props.y} />;
  const dated = props.read ? pageDateText({ read: props.read }) : props.y != null ? String(props.y) : undefined;
  const wiki = props.url.match(/wikipedia\.org\/wiki\/([^#?]+)/);
  const baltic = props.url.match(/balticexchange\.com\/.*\/([^/]+)\.html$/);
  // the guide is one document for every class: it is named, not labelled with the registry's general name
  const guide = /balticexchange\.com\/.*\/GMB\.pdf$/.test(props.url);
  return (
    <div class="src-line" data-src={props.s} data-y={props.read ? figureYear({ read: props.read }) : dated}>
      {props.what ?? 'Source'}:{' '}
      <a href={props.url} target="_blank" rel="noopener">
        {wiki
          ? `Wikipedia, ${decodeURIComponent(wiki[1]).replace(/_/g, ' ')} (CC BY-SA 4.0)`
          : baltic
            ? `The Baltic Exchange, ${baltic[1].replace(/-+$/, '').replace(/-+/g, ' ')} page`
            : guide
              ? 'The Baltic Exchange, Guide to Market Benchmarks'
              : sourceText(sourceLabel(props.s), props.url)}
      </a>
      {dated && <> · {dated}</>}
    </div>
  );
}

const num = (v: number) => v.toLocaleString('en-US', { maximumFractionDigits: 3 });

function StdBlock({ std, u, assumed }: { std: VesselStd; u: string; assumed?: number }) {
  const pair = (p: { laden?: number; ballast?: number } | undefined, unit: string) =>
    p && (p.laden != null || p.ballast != null)
      ? p.laden === p.ballast
        ? `${num(p.laden!)} ${unit}`
        : [p.laden != null ? `${num(p.laden)} ${unit} laden` : null, p.ballast != null ? `${num(p.ballast)} ${unit} ballast` : null].filter(Boolean).join(' · ')
      : null;
  // a page that gives the fuel at several speeds: one line a speed, in place of the two tiles
  const speeds = std.more?.length && std.speed && std.cons ? [{ speed: std.speed, cons: std.cons }, ...std.more] : null;
  const same = (speeds ?? [std]).some((x) => x.speed?.laden === assumed);
  const cells: [string, string | null][] = [
    ['Deadweight', std.dwt != null ? `${num(std.dwt)} t` : null],
    ['Length overall', std.loa != null ? `${num(std.loa)} m` : null],
    ['Beam', std.beam != null ? `${num(std.beam)} m` : null],
    ['Draught', std.draught != null ? `${num(std.draught)} m` : null],
    [u === 'cbm' ? 'Cargo capacity' : 'Grain capacity', std.cubic != null ? `${num(std.cubic)} cbm` : null],
    ['Speed', speeds ? null : pair(std.speed, 'kn')],
    ['Fuel a day', speeds ? null : pair(std.cons, 't')],
  ];
  return (
    <>
      <div class="dims">
        {cells.filter(([, v]) => v).map(([k, v]) => <div key={k}><span class="num">{v}</span><small>{k}</small></div>)}
      </div>
      {speeds && (
        <div class="ft std-speeds">
          {speeds.map((x) => (
            <div class="ft-row" key={`${x.speed.laden}|${x.speed.ballast}`}>
              <span class="ft-k">{pair(x.speed, 'kn')}</span>
              <span class="num">{pair(x.cons, 't')} a day</span>
            </div>
          ))}
        </div>
      )}
      <p class="prose small">
        {std.n}
        {assumed != null && std.speed && (same
          ? ` Laden days in the atlas use the assumed laden service speed of ${fmt(assumed)} kn above, an Atlas assumption that happens to equal ${speeds ? 'one of these laden speeds' : 'this laden speed'}.`
          : ` Laden days in the atlas use the assumed laden service speed of ${fmt(assumed)} kn above, not ${speeds ? 'one of these speeds' : 'this speed'}.`)}
      </p>
      <PageLine s={std.s} url={std.url} y={std.y} read={std.read} />
      {std.moreSrc && <PageLine what="Slower speed" s={std.moreSrc.s} url={std.moreSrc.url} read={std.moreSrc.read} />}
    </>
  );
}

function FleetBlock({ v }: { v: VesselClass }) {
  const fleet = useLoaded<FleetFile>(() => load<FleetFile>('freight/fleet.json'), []);
  const t = v.fleetType ? fleet?.types.find((x) => x.name === v.fleetType) : undefined;
  const free = 'The fleet, age and orderbook of a commercial class are not published for free.';
  if (fleet === undefined) return <Skeleton lines={2} />;
  if (!t || !fleet)
    return (
      <>
        <p class="prose">
          UNCTADstat counts the world fleet by ship type (oil tankers, bulk carriers, general cargo, container ships, other
          types of ships), and none of these is this kind of ship alone. {free}
        </p>
        {fleet && <PageLine s={fleet.s} url={fleet.url} y={fleet.y} />}
      </>
    );
  return (
    <>
      <div class="kpis">
        {t.ships && <Kpi label="Ships" f={t.ships} />}
        {t.dwt && <Kpi label="Deadweight" f={t.dwt} />}
        {t.age && <Kpi label="Average age" f={t.age} />}
      </div>
      <p class="prose small">
        All {t.name.toLowerCase()} of the world as UNCTADstat counts them, not the {v.name} class alone. {free}
      </p>
      <PageLine s={fleet.s} url={fleet.url} y={fleet.y} />
    </>
  );
}

/** Rows of "Routes served" shown before "Show all (N)": a Capesize or a Supramax is listed for more than twenty routes. */
const FIRST_ROUTES = 8;

/** The routes a class is listed for: its own first (ended benchmarks last), then those of another class it also serves. */
function RoutesServed({ v, own, also }: { v: VesselClass; own: Route[]; also: Route[] }) {
  const [all, setAll] = useState(false);
  const n = own.length + also.length;
  const ownShown = all ? own : own.slice(0, FIRST_ROUTES);
  const alsoShown = all ? also : also.slice(0, Math.max(0, FIRST_ROUTES - own.length));
  const row = (r: Route, other: boolean) => (
    <button class="list-btn" key={r.id} style={r.discontinued ? { opacity: 0.45 } : undefined} onClick={() => select({ kind: 'route', id: r.id })}>
      {r.benchmark && <span class="code-badge sm">{r.id}</span>}
      <span class="grow">
        {r.name}
        {r.discontinued && <small> (discontinued)</small>}
      </span>
      {other ? (
        <span class="meta" title={`A route of the ${vesselName(r.vclass)} class`}>{vesselName(r.vclass)}</span>
      ) : r.standIn ? (
        <span class="meta" title={r.standIn}>stand-in trace</span>
      ) : (
        <span class="meta num">{fmt(r.distanceNm)} nm</span>
      )}
    </button>
  );
  return (
    <Section title={`Routes served (${n})`}>
      {ownShown.map((r) => row(r, false))}
      {alsoShown.length > 0 && (
        <>
          <h4 class="route-sub">Also served by {v.name}</h4>
          {alsoShown.map((r) => row(r, true))}
        </>
      )}
      {/* a row prints a distance unless it is a stand-in trace or a route of another class: those rows name none */}
      {ownShown.some((r) => !r.standIn) && <DistancesNote />}
      {n > FIRST_ROUTES && (
        <button class="act-btn" style={{ alignSelf: 'flex-start' }} onClick={() => setAll(!all)} aria-expanded={all}>
          {all ? 'Show fewer' : `Show all (${n})`}
        </button>
      )}
    </Section>
  );
}

export default function VesselView({ id }: { id: string }) {
  useFreightCatalogue();
  const v = useLoaded<VesselClass>(() => loadVesselClasses().then((l) => l.find((c) => c.id === id) ?? null), [id]);
  const routes = useLoaded<Route[]>(() => loadRoutes(), []);
  if (v === undefined)
    return (<><div class="detail-head"><div class="detail-kicker">Vessel class</div><h2 class="detail-title">{id}</h2></div><div class="panel-scroll"><Skeleton page lines={6} /></div></>);
  if (v === null)
    return (<><div class="detail-head"><div class="detail-kicker">Vessel class</div><h2 class="detail-title">{id}</h2></div><div class="panel-scroll"><Placeholder>This vessel class is not in the atlas catalogue.<FreightWayBack /></Placeholder></div></>);
  const u = v.size.u === 'teu' ? 'TEU' : v.size.u;
  const byId = new Map((routes ?? []).map((r) => [r.id, r]));
  const served = v.routes.map((rid) => byId.get(rid)).filter((r): r is Route => !!r);
  // ended benchmarks after the active ones (as in the side panel); a listed route whose own class is another one apart
  const activeFirst = (l: Route[]) => [...l].sort((a, b) => Number(!!a.discontinued) - Number(!!b.discontinued));
  const own = activeFirst(served.filter((r) => r.vclass === v.id));
  const also = activeFirst(served.filter((r) => r.vclass !== v.id));
  const z = v.size;

  const short = (s: string) => (s === 'wikipedia' ? 'Wikipedia' : publisher(s));
  // the year of a figure, or "read 2026" where its page carries no date: a reading year is never printed as the year of the figure
  const rangeYear = figureYear({ y: z.y, read: z.read });
  const typicalYear = figureYear({ y: z.typicalY, read: z.typicalRead });
  // where one end of the band is the atlas's own, the line says which: the page named before it does not give that end
  const rangeSub = `${u} · ${z.s === 'atlas' ? 'Atlas convention' : short(z.s ?? v.s)} · ${rangeYear}${z.own ? ` · ${z.own} end: Atlas convention` : ''}`;
  const typicalSub = `${z.typicalS === 'atlas' ? 'Atlas convention' : short(z.typicalS ?? v.s)} · ${typicalYear}`;
  return (
    <>
      <div class="detail-head" style={{ '--kicker': inkOf(SEGMENT_COLOR[v.segment]) }}>
        <div class="detail-kicker kicker-swatch">Vessel class · {SEGMENT_LABEL[v.segment]}<RouteSwatch segment={v.segment} px={2} length={32} /></div>
        <h2 class="detail-title">{v.name}</h2>
      </div>
      <div class="panel-scroll">
        <div class="kpis">
          <Kpi
            label="Typical size"
            value={`${fmt(z.typical)} ${u}`}
            sub={typicalSub}
            title={`Typical size (${z.typicalS ?? v.s} · ${typicalYear})`}
            s={z.typicalS ?? v.s}
            y={typicalYear}
          />
          <Kpi label="Size range" value={z.min > 0 ? `${fmt(z.min)}–${fmt(z.max)}` : `up to ${fmt(z.max)}`} sub={rangeSub} title={`Size range (${z.s ?? v.s} · ${rangeYear})`} s={z.s ?? v.s} y={rangeYear} />
          <Kpi label="Assumed laden service speed" value={`${fmt(v.speed.v)} ${v.speed.u}`} sub={`Atlas assumption · ${v.speed.y}`} title={`${v.speed.s} · ${v.speed.y}`} note={v.speed.n} span s={v.speed.s} y={v.speed.y} />
          {v.fleet && <Kpi label="Fleet" f={v.fleet} note={v.fleet.n} span />}
        </div>
        {z.n && (
          <Section key={`${v.id}-band`} fold title="Size band">
            <p class="prose small">{z.n}</p>
            <PageLine s={z.s} url={z.url} y={z.y} read={z.read} />
            {/* under a band the atlas set as a whole, the note still restates the article the typical size comes from: its credit and licence stay */}
            {z.s === 'atlas' && z.typicalS === 'wikipedia' && <PageLine s={z.typicalS} url={z.typicalUrl} y={z.typicalY} read={z.typicalRead} />}
          </Section>
        )}
        {v.std && (
          <Section key={`${v.id}-std`} fold title={v.std.s === 'baltic' ? 'Standard vessel (Baltic Exchange)' : 'Typical ship'}>
            <StdBlock std={v.std} u={v.size.u} assumed={v.speed?.v ?? v.speedKn} />
          </Section>
        )}
        {v.bench && (
          <Section title="Benchmarks">
            <button class="list-btn" onClick={() => select({ kind: 'vessel', id: v.bench!.id })}>
              <span class="grow">{v.bench.n}</span>
              <span class="meta">{vesselName(v.bench.id)}</span>
            </button>
          </Section>
        )}
        <Section key={`${v.id}-fleet`} fold title="World fleet">
          <FleetBlock v={v} />
        </Section>
        <ShippingCompaniesBlock v={v} />
        {v.cargoes.length > 0 && (
          <Section title="Cargoes">
            <CommodityChips ids={v.cargoes} labels={v.cargoLabels} />
          </Section>
        )}
        {v.constraints.length > 0 && !!v.constraintsSrc?.length && (
          <Section title="Constraints">
            <ul class="bullets">{v.constraints.map((c) => <li key={c}>{c}</li>)}</ul>
            <PagesLine pages={v.constraintsSrc} />
          </Section>
        )}
        <Section title="Canals">
          <div class="ft">
            <div class="ft-row"><span class="ft-k">Suez</span><span>{v.canals.suez}<PagesLine pages={v.canalsSrc?.suez} /></span></div>
            <div class="ft-row"><span class="ft-k">Panama</span><span>{v.canals.panama}<PagesLine pages={v.canalsSrc?.panama} /></span></div>
          </div>
        </Section>
        {served.length > 0 && <RoutesServed key={`${v.id}-routes`} v={v} own={own} also={also} />}
        {v.notes && (
          <Section key={`${v.id}-notes`} fold title="Notes">
            <p class="prose">{v.notes}</p>
          </Section>
        )}
      </div>
    </>
  );
}
