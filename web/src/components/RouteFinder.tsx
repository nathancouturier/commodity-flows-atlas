/**
 * Route finder: "if I buy coal from Indonesia to China, which route and vessel class is
 * typical, and what share of that trade does it represent?"
 * Answers for every pair CEPII BACI records for the latest year (the pairs files), whether it is drawn as a
 * lane, only listed, moves overland, moves by sea and overland, moves in a way no source gives, or is not recorded. The question can start
 * from the origin or from the destination and lives in the address (`rf=`).
 */
import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import { batch } from '@preact/signals';
import type { CaveatsFile, Lane, LaneFile, PairsFile, PortRef, PortRole, Route } from '../types';
import { commodityMeta, countryName, sourceLabel, sources } from '../lib/data';
import {
  GROUP_LABEL,
  LANE_GROUPS,
  altLabel,
  altOptions,
  beyondWarning,
  caveatFor,
  caveatText,
  chokepointName,
  closedText,
  corridorHas,
  decodePairs,
  familyLabel,
  finderCommodity,
  ladenDays,
  lacksSpeed,
  laneEst,
  loadCaveats,
  loadLaneFile,
  loadPairs,
  loadRoutes,
  originCaveats,
  sameVesselFamily,
  transitWho,
  vesselById,
  vesselName,
  NO_SPEED,
  type LaneStatus,
  type Pair,
} from '../lib/freight';
import { drawnVoyage, oneVoyage, optionLine } from '../lib/coasts';
import { UNKNOWN_MODE } from '../lib/flowMode';
import { fmt, pct, sig2 } from '../lib/format';
import { editionText, ladenSub, portsReadPlace, routingTitle } from '../lib/provenance';
import { rfCommodity, rfDest, rfFrom, rfGroup, rfOrigin, routeFinderOpen, select } from '../lib/store';
import { isSheetLayout } from '../map/controller';
import { endPorts, lanesUse, measuredPair, measuredPorts, measuredSide, smallTradeLine } from '../lib/portSplit';
import { PagesLine, SourceLine, SourcesLine } from './ui';
import { CoastShares, DistrictShare, PortSource, PortsRead, RiverNotes, UnknownPorts, endPort } from './views/shared';
import '../styles/finder.css';

/** One "Coal" entry covers both coal commodities: customs data do not separate thermal and metallurgical coal. */
const COAL = 'coal';
/** Coke and semi-coke (HS 2704) has its own customs group, beside the coal group of the two coal pages: its own entry, so that the coal entry stays as it was. */
const COKE = 'coke';
const commodityLabel = (k: string) => (k === COAL ? 'Coal (thermal + met)' : k === COKE ? 'Coke and semi-coke' : (commodityMeta(k)?.name ?? k));
const groupsOf = (k: string) => (k === COAL ? ['coal'] : k === COKE ? [COKE] : (LANE_GROUPS[k] ?? []));
const OPTIONS = [COAL, COKE, ...Object.keys(LANE_GROUPS).filter((id) => id !== 'thermal-coal' && id !== 'met-coal')];
/**
 * The finder's commodities in the order of the commodity list (the `rank` of the index): the coal entry stands where thermal coal does and
 * coke after metallurgical coal. Until the index is loaded the order is that of LANE_GROUPS.
 */
function inListOrder(ids: string[]): string[] {
  const rankOf = (id: string) => (id === COAL ? commodityMeta('thermal-coal')?.rank : id === COKE ? (commodityMeta('met-coal')?.rank ?? NaN) + 0.5 : commodityMeta(id)?.rank);
  return ids
    .map((id, i) => ({ id, i, r: rankOf(id) }))
    .sort((a, b) => (Number.isFinite(a.r) ? a.r! : 1e3) - (Number.isFinite(b.r) ? b.r! : 1e3) || a.i - b.i)
    .map((x) => x.id);
}
/** Below this tonnage (kt) a country is not offered as the starting point of a question. */
const MIN_KT = 50;
/** Lane last opened by the finder itself on a phone: the same answer is not forced open again (a re-opened dropdown, say). */
let autoOpened: string | null = null;

/**
 * Customs tonnes (kt) as printed everywhere in the finder (lists, Flow, overland sentence): Mt from 100 kt, kt below,
 * "under 1 kt" under 1 kt (the files keep 0.1 kt, so nothing finer is known). An estimate keeps two significant digits.
 */
function tonnage(kt: number, est = false, group?: string): string {
  if (kt < 1) return 'under 1 kt';
  // a group under 1 Mt a year is printed in kt throughout, as its lane file and commodity page print it
  const small = !!group && SMALL_GROUPS.has(group);
  if (kt < 100 || small) {
    const v = est ? sig2(kt) : kt;
    // a small group keeps the 0.1 kt of its files under 100 kt, as its lane page prints it
    if (small && !est && kt < 100) return `${v.toFixed(1)} kt`;
    return `${kt < 10 ? fmt(v) : Math.round(v)} kt`;
  }
  const mt = kt / 1000;
  return `${fmt(est ? sig2(mt) : mt)} Mt`;
}
/** Groups whose pairs file holds under 1 Mt of seaborne trade (filled as the files load). */
const SMALL_GROUPS = new Set<string>();
const KIND_HINT: Record<Pair['kind'], string> = { sea: '', transit: '', mixed: 'sea + overland', land: 'overland', unknown: UNKNOWN_MODE };
/** The name of a source without its description ("UN Comtrade (public preview): China's imports..." is "UN Comtrade"). */
const shortSource = (id: string) => sourceLabel(id).split(/ \(|: /)[0];
/** Where a row's figure comes from, for the overland sentence: a row the atlas adds from the importer's declaration is not in the customs file. */
const rowSource = (pair: Pair, y: number) =>
  pair.added ? `${shortSource(pair.added)}, ${countryName(pair.d)}'s import declaration ${y}` : `CEPII BACI ${y}`;

type Loaded = { k: string; files: PairsFile[]; pairs: Pair[] };

export function RouteFinder() {
  const known = OPTIONS.includes(finderCommodity(rfCommodity.value));
  const k = known ? finderCommodity(rfCommodity.value) : COAL;
  const from = rfFrom.value;
  const origin = rfOrigin.value;
  const dest = rfDest.value;
  const group = rfGroup.value;
  const multi = groupsOf(k).length > 1;
  const [data, setData] = useState<Loaded | 'error' | 'none' | null>(null);
  const [caveats, setCaveats] = useState<CaveatsFile | null>(null);
  const [routes, setRoutes] = useState<Route[]>([]);
  const [laneSlot, setLaneSlot] = useState<{ group: string; file: LaneFile | null } | null>(null);

  // the pairs files of the chosen commodity's groups: every recorded pair of the latest year
  useEffect(() => {
    let live = true;
    setData(null);
    // a group whose pairs file the builder has not written yet is left out; with none at all the commodity has no table yet
    Promise.all(groupsOf(k).map((g) => loadPairs(g).catch(() => null)))
      .then((all) => {
        const files = all.filter((f): f is PairsFile => !!f);
        for (const f of files) if (f.seaborne < 1000) SMALL_GROUPS.add(f.group);
        if (live) setData(files.length ? { k, files, pairs: files.flatMap(decodePairs).sort((a, b) => b.kt - a.kt) } : 'none');
      })
      .catch(() => live && setData('error'));
    return () => {
      live = false;
    };
  }, [k]);
  useEffect(() => {
    loadCaveats().then(setCaveats).catch(() => setCaveats({}));
    loadRoutes().then(setRoutes).catch(() => undefined);
  }, []);

  // a link with a commodity the finder does not know: the question is dropped, the finder starts empty
  useEffect(() => {
    if (known) return;
    batch(() => {
      rfCommodity.value = COAL;
      rfOrigin.value = null;
      rfDest.value = null;
      rfGroup.value = null;
    });
  }, [known]);

  // a group that is not one of the commodity's two products is dropped from the question (and so from the address)
  useEffect(() => {
    if (group && !(multi && groupsOf(k).includes(group))) rfGroup.value = null;
  }, [group, k, multi]);

  const ready = data && data !== 'error' && data !== 'none' && data.k === k ? data : null;
  const pairs = ready?.pairs ?? [];
  const lead = from === 'o' ? origin : dest;
  const other = from === 'o' ? dest : origin;
  const leadOf = (p: Pair) => (from === 'o' ? p.o : p.d);
  const otherOf = (p: Pair) => (from === 'o' ? p.d : p.o);

  // the first field: every country with a recorded flow on that side (an origin that customs data do not record, but that carries a caveat, too)
  const leads = useMemo(() => {
    const sum = new Map<string, number>();
    // a pair whose part by another mode is read apart (the United States to Mexico: the part by sea is the pair's row) counts in all modes, as the exporters table
    // does; the card of the pair says which part is read as overland (the option stays the total alone: a longer text is cut in the closed list at 1440 px)
    for (const p of pairs) sum.set(leadOf(p), (sum.get(leadOf(p)) ?? 0) + p.kt + p.restKt);
    const list = [...sum].filter(([, v]) => v >= MIN_KT).sort((a, b) => b[1] - a[1]);
    if (from === 'o' && caveats) {
      const gs = groupsOf(k);
      const unrecorded = new Set(Object.values(caveats).filter((e) => e.o && e.d == null && e.group && gs.includes(e.group)).map((e) => e.o!));
      for (const c of unrecorded) if (!sum.has(c)) list.push([c, 0]);
    }
    if (lead && !list.some(([c]) => c === lead)) list.push([lead, sum.get(lead) ?? 0]);
    return list;
  }, [pairs, from, caveats, lead, k]);

  // the second field: every country with a flow with the first, largest first, one entry per customs group
  const counterparts = useMemo(() => (lead ? pairs.filter((p) => leadOf(p) === lead) : []), [pairs, lead, from]);
  // pairs that customs data do not record but a caveat explains (crude oil from Russia to Turkey): offered too, so the caveat can be reached
  const absent = useMemo(() => {
    const out: { group: string; c: string }[] = [];
    if (!lead || !caveats) return out;
    const gs = groupsOf(k);
    for (const e of Object.values(caveats)) {
      const c = from === 'o' ? (e.o === lead ? e.d : null) : e.d === lead ? e.o : null;
      if (!c || !e.group || !gs.includes(e.group)) continue;
      const g = e.group;
      if (counterparts.some((p) => p.group === g && otherOf(p) === c) || out.some((a) => a.group === g && a.c === c)) continue;
      out.push({ group: g, c });
    }
    return out;
  }, [lead, caveats, counterparts, from, k]);

  const sel = useMemo(() => {
    if (!origin || !dest) return undefined;
    const both = pairs.filter((p) => p.o === origin && p.d === dest);
    return both.find((p) => p.group === group) ?? both[0];
  }, [pairs, origin, dest, group]);

  // the lane file of the answer: the lane itself when the pair is drawn, the ports' source pages when it is only routed
  const selGroup = sel && (sel.lane || (sel.load && sel.dis)) ? sel.group : null;
  useEffect(() => {
    if (!selGroup) return;
    let live = true;
    loadLaneFile(selGroup)
      .then((f) => live && setLaneSlot({ group: selGroup, file: f }))
      .catch(() => live && setLaneSlot({ group: selGroup, file: null }));
    return () => {
      live = false;
    };
  }, [selGroup]);
  const laneFile = selGroup && laneSlot?.group === selGroup ? laneSlot.file : null;
  // a drawn pair waits for its lane file (a card without the lane's own figures would change under the reader's eyes)
  const waiting = !!sel?.lane && laneSlot?.group !== sel.group;
  // only a main lane is drawn (a pair that was large in some earlier year has a history lane the file also holds)
  const lane = sel?.lane && laneFile?.group === sel.group ? laneFile.lanes.find((l) => l.o === sel.o && l.d === sel.d) : undefined;
  const pf = sel ? ready?.files.find((f) => f.group === sel.group) : undefined;

  const complete = !!(origin && dest && ready);
  const benchmarks = useMemo(() => {
    if (!sel || !pf || sel.kind === 'land' || sel.kind === 'unknown') return [];
    return routes.filter((r) => corridorHas(r, pf.group, sel.o, sel.d));
  }, [sel, pf, routes]);

  const root = useRef<HTMLDivElement>(null);
  const matchId = lane?.id;
  // bottom-sheet layouts: the answer sits far below the lists and the open sheet hides the map, so
  // a found route opens its page (the lane is drawn and framed above the sheet); an answer without a lane is scrolled to
  useEffect(() => {
    if (!complete) {
      autoOpened = null;
      return;
    }
    if (!isSheetLayout()) return;
    if (matchId) {
      if (autoOpened === matchId) return;
      autoOpened = matchId;
      select({ kind: 'lane', id: matchId });
    } else if (!sel?.lane) {
      const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      root.current?.querySelector('.rf-card')?.scrollIntoView({ block: 'nearest', behavior: calm ? 'auto' : 'smooth' });
    }
  }, [complete, matchId]);

  const setLead = (c: string | null) =>
    batch(() => {
      if (from === 'o') {
        rfOrigin.value = c;
        rfDest.value = null;
      } else {
        rfDest.value = c;
        rfOrigin.value = null;
      }
      rfGroup.value = null;
    });
  const setOther = (v: string) =>
    batch(() => {
      const i = v.indexOf(':');
      const c = i < 0 ? null : v.slice(i + 1) || null;
      if (from === 'o') rfDest.value = c;
      else rfOrigin.value = c;
      rfGroup.value = c && multi ? v.slice(0, i) : null;
    });

  const originCav = from === 'o' && origin && ready && !counterparts.length && caveats ? originCaveats(caveats, groupsOf(k), origin) : [];

  // Start from: with only one end chosen, that end moves into the first field of the new direction
  const switchFrom = (f: 'o' | 'd') => {
    if (f === from) return;
    batch(() => {
      if (!(origin && dest)) {
        const c = origin ?? dest;
        rfOrigin.value = f === 'o' ? c : null;
        rfDest.value = f === 'd' ? c : null;
        rfGroup.value = null;
      }
      rfFrom.value = f;
    });
  };

  const gs = groupsOf(k);
  const otherValue = sel
    ? `${sel.group}:${other}`
    : other
      ? `${group && gs.includes(group) ? group : (absent.find((a) => a.c === other)?.group ?? gs[0])}:${other}`
      : '';
  const absentGroups = gs.filter((g) => !group || g === group);
  // no row for the pair: the caveats that name it (and, unless the origin's own card shows it, the origin's)
  const noRowCav =
    complete && !sel && caveats
      ? [...new Map(absentGroups.map((g) => caveatFor(caveats, g, origin!, dest!)).filter((x) => x && (x.entry.d === dest || !originCav.length)).map((x) => [x!.id, x!])).values()]
      : [];
  const noRowExplained = noRowCav.some((x) => x.entry.d === dest);
  const leadName = from === 'o' ? 'origin' : 'destination';
  const otherName = from === 'o' ? 'destination' : 'origin';

  const announce = !complete
    ? ''
    : !sel
      ? `No trade recorded between ${countryName(origin!)} and ${countryName(dest!)}.`
      : waiting
        ? 'Loading the route…'
        : [
            `${countryName(sel.o)} to ${countryName(sel.d)}, ${multi ? (GROUP_LABEL[sel.group] ?? sel.group) : commodityLabel(k)}: ${tonnage(sel.kt, sel.est, sel.group)}`,
            sel.kind === 'land' ? 'overland' : sel.kind === 'unknown' ? UNKNOWN_MODE : sel.kind === 'mixed' ? 'sea and overland' : sel.nm > 0 && sel.cls ? `${vesselName(sel.cls)} (typical class), ${fmt(sel.nm)} nautical miles` : 'sea, no route modelled',
          ].join(', ') + '.';

  return (
    <div class="rf" ref={root}>
      <label class="rf-field">
        <span>Commodity</span>
        <select
          class="rf-select"
          value={k}
          onChange={(e) =>
            batch(() => {
              rfCommodity.value = (e.target as HTMLSelectElement).value;
              rfOrigin.value = null;
              rfDest.value = null;
              rfGroup.value = null;
            })
          }
        >
          {inListOrder(OPTIONS).map((id) => (
            <option value={id}>{commodityLabel(id)}</option>
          ))}
        </select>
        {k === COAL && <small class="rf-note">Customs data do not separate thermal and metallurgical coal.</small>}
      </label>
      <div class="rf-switch" role="group" aria-label="Start from">
        <span>Start from</span>
        <span class="rf-switch-seg">
          <button type="button" aria-pressed={from === 'o'} onClick={() => switchFrom('o')}>
            Origin
          </button>
          <button type="button" aria-pressed={from === 'd'} onClick={() => switchFrom('d')}>
            Destination
          </button>
        </span>
      </div>
      <label class="rf-field">
        <span>{from === 'o' ? 'Origin' : 'Destination'}</span>
        <select class="rf-select" value={lead ?? ''} disabled={!ready} onChange={(e) => setLead((e.target as HTMLSelectElement).value || null)}>
          <option value="">{data === 'error' || data === 'none' ? 'Not available' : ready ? `Select ${leadName}…` : 'Loading…'}</option>
          {leads.map(([c, v]) => (
            <option value={c}>
              {countryName(c)} · {v > 0 ? tonnage(v, false, gs.every((g) => SMALL_GROUPS.has(g)) ? gs[0] : undefined) : 'no recorded tonnage'}
            </option>
          ))}
        </select>
      </label>
      <label class="rf-field">
        <span>{from === 'o' ? 'Destination' : 'Origin'}</span>
        <select class="rf-select" value={otherValue} disabled={!lead} onChange={(e) => setOther((e.target as HTMLSelectElement).value)}>
          <option value="">Select {otherName}…</option>
          {counterparts.map((p) => (
            <option value={`${p.group}:${otherOf(p)}`}>
              {[countryName(otherOf(p)), multi ? (GROUP_LABEL[p.group] ?? p.group) : '', tonnage(p.kt, p.est, p.group), p.restKt > 0 ? 'by sea' : KIND_HINT[p.kind]].filter(Boolean).join(' · ')}
            </option>
          ))}
          {absent.map((a) => (
            <option value={`${a.group}:${a.c}`}>{[countryName(a.c), multi ? (GROUP_LABEL[a.group] ?? a.group) : '', 'no recorded tonnage'].filter(Boolean).join(' · ')}</option>
          ))}
          {lead && other && !sel && !absent.some((a) => a.c === other) && <option value={otherValue}>{countryName(other)} · no record</option>}
        </select>
      </label>

      {(data === 'error' || data === 'none') && (
        <div class="rf-card">
          <p class="rf-empty">{data === 'none' ? 'The atlas has no trade table for this commodity yet.' : 'The trade table for this commodity could not be loaded.'}</p>
        </div>
      )}
      {originCav.length > 0 && origin && (
        <div class="rf-card">
          <div class="rf-title">
            {countryName(origin)}
            <small>{commodityLabel(k)}</small>
          </div>
          {originCav.map(({ id, entry }) => (
            <div class="rf-status" role="note" key={id}>
              <span>{entry.text}</span>
            </div>
          ))}
        </div>
      )}
      {complete && !sel && (
        <div class="rf-card">
          {noRowCav.map(({ id, entry }) => (
            <div class="rf-status" role="note" key={id}>
              <span>{entry.text}</span>
            </div>
          ))}
          <p class="rf-empty">
            No trade recorded between {countryName(origin!)} and {countryName(dest!)} for this commodity (CEPII BACI {ready!.files[0]?.y ?? ''}
            {noRowExplained ? '' : '; flows under 1,000 t and USD 1 million are not kept'}).
          </p>
        </div>
      )}
      {sel && pf && (
        <Answer
          key={`${sel.group}:${sel.o}-${sel.d}`}
          pair={sel}
          pf={pf}
          lane={lane}
          laneFile={laneFile?.group === sel.group ? laneFile : null}
          loading={waiting}
          caveats={caveats}
          benchmarks={benchmarks}
          name={multi ? (GROUP_LABEL[sel.group] ?? sel.group) : commodityLabel(k)}
          importsKt={ready!.pairs.filter((p) => p.group === sel.group && p.d === sel.d).reduce((s, p) => s + p.kt + p.restKt, 0)}
        />
      )}
      <div class="sr-only" role="status" aria-live="polite">
        {announce}
      </div>
    </div>
  );
}

function Answer({
  pair,
  pf,
  lane,
  laneFile,
  loading,
  caveats,
  benchmarks,
  name,
  importsKt,
}: {
  pair: Pair;
  pf: PairsFile;
  lane?: Lane;
  laneFile: LaneFile | null;
  loading: boolean;
  caveats: CaveatsFile | null;
  benchmarks: Route[];
  name: string;
  importsKt: number;
}) {
  const { kind } = pair;
  const title = (
    <div class="rf-title">
      {countryName(pair.o)} → {countryName(pair.d)}
      <small>{name}</small>
    </div>
  );
  const est = lane ? laneEst(lane) : pair.est;
  const vy = lane?.flow.y ?? pf.y;

  if (loading) {
    return (
      <div class="rf-card">
        {title}
        <p class="rf-empty">Loading the route…</p>
      </div>
    );
  }

  // overland, pipeline, or a mode that no source gives: nothing to route
  if (kind === 'land' || kind === 'unknown') {
    return (
      <div class="rf-card">
        {title}
        <p class="rf-empty">
          {kind === 'land' ? 'Recorded as overland or pipeline trade' : 'Sea or land not known'}: <span class="num">{tonnage(pair.kt, est, pair.group)}</span> ({rowSource(pair, pf.y)}).
          {kind === 'unknown' && " Eurostat's port statistics have no figure for this cargo between the two countries, so no ship is drawn."}
        </p>
        <Notes pair={pair} pf={pf} lane={lane} caveats={caveats} est={est} />
      </div>
    );
  }

  const routed = pair.nm > 0 && !!pair.load && !!pair.dis;
  const shown = lane ?? undefined;
  const portName = (id: string) => laneFile?.ports[id]?.name ?? id;
  // the ports of the United States of a lane whose shares are measured: that of the district which has half, or those of the two largest, with their shares
  const side = shown ? measuredSide(shown) : null;
  const measured = shown && side ? measuredPorts(shown, side) : [];
  // a trade with no lane may have the port of its own customs districts too: the statistic is its source, and the reason that the file gives for the other trades of that port is not its own
  const cited = shown ?? measuredPair(pair);
  const counted = cited ? measuredSide(cited) : null;
  const idsAt = (role: PortRole) => endPorts(shown!, role).map((x) => x.id);
  const loadIds = shown ? idsAt('load') : pair.load ? [pair.load.id] : [];
  const disIds = shown ? idsAt('discharge') : pair.dis ? [pair.dis.id] : [];
  const pairBasis = (id: string) => [pair.load, pair.dis].find((p) => p?.id === id)?.basis;
  // the page of a port, and what it names. The record of a port in the lane file is that of its lanes: a trade that the map does not draw takes what the pairs file says of the port at an end
  // where no lane uses it (New Orleans loads the corn of the lanes, and its page names no corn that lands)
  const pageOf = (id: string, role: PortRole) => {
    const p = endPort(laneFile?.ports, cited, id, role);
    return shown || counted === role || lanesUse(laneFile?.lanes, id, role) ? p : { ...p, basis: pairBasis(id) };
  };
  const [usEnd, usRole] = pair.d === 'USA' ? ([pair.dis, 'discharge'] as const) : ([pair.load, 'load'] as const);
  const usLine =
    pair.o === 'USA' || pair.d === 'USA'
      ? smallTradeLine(pair, pair.customs ? shortSource(pair.customs.s) : '', usEnd ? (pageOf(usEnd.id, usRole)?.basis ?? usEnd.basis) : undefined)
      : null;
  const portsOf = (ids: string[], role: PortRole) =>
    ids.map((id, i) => (
      <span key={id}>
        {i > 0 && ', '}
        {shown ? portName(id) : ([pair.load, pair.dis].find((p) => p?.id === id)?.name ?? id)}
        {side === role && measured.length > 1 && <DistrictShare w={measured.find((x) => x.id === id)?.w} />}
        <PortSource p={pageOf(id, role)} basis={counted === role ? undefined : pairBasis(id)} cls="rf-src" />
      </span>
    ));
  // the ends as the card names them, for the line that says once that a port is not known
  const ends = (ids: string[]) => ids.map((id) => laneFile?.ports[id] ?? [pair.load, pair.dis].find((p) => p?.id === id));
  const status = (shown as (Lane & { status?: LaneStatus[] }) | undefined)?.status ?? [];
  const classes = shown ? shown.vclass : pair.cls ? [pair.cls] : [];
  const typical = classes[0];
  const { via, viaAlt: alsoVia } = shown ? drawnVoyage(shown) : { via: pair.via, viaAlt: pair.viaAltLists };
  const alts = shown ? (shown.alts ?? (shown.alt ? [shown.alt] : [])) : [];
  const nm = shown ? shown.distanceNm : pair.nm;
  // from the pairs row, as the chokepoint list does (a lane's stored share is rounded to four decimals)
  const share = kind === 'mixed' ? null : pair.kt / pf.seaborne;
  const shareDest = est ? null : shown ? (shown.shareDest ?? null) : importsKt > 0 ? pair.kt / importsKt : null;
  // the flow figure is the pairs row's, so the list, the card and the overland sentence print the same number
  const kt = pair.kt;
  // a landlocked end, or an end with a coast that ships through another country's port (DR Congo through Dar es Salaam)
  const transits =
    kind !== 'transit' && kind !== 'sea'
      ? []
      : shown?.transit
        ? [shown.transit, shown.transit2].filter((t): t is NonNullable<typeof t> => !!t).map((t) => {
            const atEnd = t === shown.transit2 || (!shown.transit2 && !shown.load.includes(t.port));
            return { id: t.port, name: portName(t.port), c: t.c as string | undefined, end: atEnd ? pair.d : pair.o, landlocked: t.landlocked, p: { s: t.s, url: t.url, basis: t.basis } as Partial<PortRef> };
          })
        : transitPorts(pair).map((t) => ({ ...t, landlocked: pf.landlocked ? pf.landlocked.includes(t.end) : undefined, p: laneFile?.ports[t.id] }));
  // the line that dates the port pages sits where the page it dates is named: under "Sea via" when only a transit port names one
  const portRefs = [...loadIds.map((id) => endPort(laneFile?.ports, cited, id, 'load')), ...disIds.map((id) => endPort(laneFile?.ports, cited, id, 'discharge'))];
  const readAt = portsReadPlace(portRefs, transits.map((t) => t.p));
  // a class with no speed in the catalogue: the days cannot be checked against a speed, so none is printed and the card says so
  const noSpeed = !!typical && lacksSpeed(typical);
  const days = noSpeed ? undefined : shown ? shown.days : ladenDays(nm, typical ?? null)?.days;
  const speed = !shown ? ladenDays(nm, typical ?? null) : null;
  // the distances rest on the routing network (its edition, from the registry), the days on the class's assumed speed (the year it was set)
  const edition = sources.value['eurostat-searoute'];
  const speedClass = typical ? vesselById.value[typical] : undefined;
  const speedYear = speedClass?.speed?.y;
  const speedKn = speedClass?.speed?.v ?? speedClass?.speedKn;

  return (
    <div class="rf-card">
      {title}
      {shown && (
        <button class="rf-map-btn rf-map-top" onClick={() => select({ kind: 'lane', id: shown.id })}>
          Show on map
        </button>
      )}
      {kind === 'mixed' && (
        <div class="rf-status" role="note">
          <span>Moves by sea and overland; the split is not known. The tonnage is the customs total for all modes, so it is not counted as seaborne.</span>
        </div>
      )}
      <dl class="rf-stats">
        <div class={pair.restKt > 0 ? 'rf-stat-note' : undefined}>
          <dt>
            {kind === 'mixed' ? 'Flow, all modes' : pair.restKt > 0 ? 'Flow, by sea' : 'Flow'}
            {est && <em class="rf-est">Atlas estimate</em>}
          </dt>
          <dd class="num">
            {tonnage(kt, est, pair.group)}
            <small> · {vy}</small>
          </dd>
          {pair.restKt > 0 && (
            <small class="rf-small">
              Part by sea of {tonnage(kt + pair.restKt, est, pair.group)} in all modes; {pair.restSrc && pair.restSrc === pf.seaSrc ? <>Eurostat's port statistics give the part by sea, and the other {tonnage(pair.restKt, false, pair.group)} went overland, or by sea through a port of a third country.</> : <>the source gives the part by vessel only, and the other {tonnage(pair.restKt, false, pair.group)} is read as overland (rail, road or pipeline).</>}
            </small>
          )}
        </div>
        {share != null && (
          <div>
            <dt>Share of seaborne trade</dt>
            <dd class="num">{pct(share, true)}</dd>
          </div>
        )}
        {shareDest != null && (
          <div>
            <dt>Share of {countryName(pair.d)} imports</dt>
            <dd class="num">{pct(shareDest, true)}</dd>
          </div>
        )}
        {routed && (
          <div>
            <dt>{days != null ? 'Distance · laden' : 'Distance'}</dt>
            <dd class="num" title={[routingTitle(edition, 'the ports of this pair'), speed?.note ?? (noSpeed ? `The atlas publishes ${NO_SPEED}` : shown ? 'At the assumed laden service speed of the primary vessel class (Atlas assumption)' : undefined)].filter(Boolean).join(' ')}>
              {fmt(nm)} nm{days != null ? ` · ${fmt(days)} days` : ''}
              {days == null && noSpeed && <small> · {NO_SPEED}</small>}
            </dd>
          </div>
        )}
      </dl>
      {pair.restSrc && !est ? <SourcesLine items={[{ s: pf.s, y: vy }, { s: pair.restSrc, y: vy }]} n="flow and shares" /> : <SourceLine s={est ? 'atlas' : (shown?.flow.s ?? pf.s)} y={vy} n="flow and shares" />}
      <Notes pair={pair} pf={pf} lane={shown} caveats={caveats} est={est} />

      {!routed ? (
        <p class="rf-empty">
          {kind === 'transit'
            ? 'Sea through a port of another country, which the atlas does not know. No route is modelled.'
            : kind === 'mixed'
              ? 'No sea route is modelled: a port is missing for one end, or the only port the atlas has is on the far coast of the country.'
              : 'Counted as seaborne, but no route is modelled: a port is missing for one end, the only port the atlas has is on the far coast of the country, or both ends use the same port.'}
        </p>
      ) : (
        <>
          {transits.length > 0 && (
            <p class="rf-line">
              Sea via{' '}
              {transits.map((t, i) => (
                <span key={t.id}>
                  {i > 0 && ' and '}
                  {t.name}
                  {t.c ? ` (${countryName(t.c)})` : ''}
                  <PortSource p={t.p} basis={pairBasis(t.id)} cls="rf-src" />
                </span>
              ))}
              : {transitWho(transits.map((t) => ({ end: t.end, c: t.c ?? '', landlocked: t.landlocked })), countryName)}
            </p>
          )}
          {readAt === 'transit' && <PortsRead month={laneFile?.portsRead} refs={transits.map((t) => t.p)} cls="rf-read muted small" />}
          <dl class="rf-stats rf-ports">
            <div>
              <dt>Load port{loadIds.length > 1 ? 's' : ''}</dt>
              <dd>{loadIds.length ? portsOf(loadIds, 'load') : 'n/a'}</dd>
            </div>
            <div>
              <dt>Discharge port{disIds.length > 1 ? 's' : ''}</dt>
              <dd>{disIds.length ? portsOf(disIds, 'discharge') : 'n/a'}</dd>
            </div>
          </dl>
          {readAt === 'ports' && <PortsRead month={laneFile?.portsRead} refs={[...portRefs, ...transits.map((t) => t.p)]} cls="rf-read muted small" />}
          <UnknownPorts load={ends(loadIds)} discharge={ends(disIds)} cls="rf-read muted small" />
          <RiverNotes rivers={[...loadIds, ...disIds, ...(shown?.opts ?? []).flatMap((o) => [o.load, o.discharge])].map((id) => laneFile?.ports[id]?.river ?? [pair.load, pair.dis].find((p) => p?.id === id)?.river)} />
          {shown?.opts && shown.opts.length > 0 && (
            <>
              <div class="rf-sub">Other port options</div>
              {shown.opts.map((o) => (
                <p class="rf-line">
                  {portName(o.load)} → {portName(o.discharge)}: <span class="num">{fmt(o.nm)} nm</span>, <span class="num">{fmt(o.days)} days</span>
                  {(shown.drawn || o.via.length > 0) && ` · ${optionLine(o, { passage: chokepointName, options: altOptions })}`}
                </p>
              ))}
              {!measured.length && <p class="rf-small">The ports above are each country's principal gateway; customs data do not say which port the cargo used.</p>}
            </>
          )}
          {measured.length > 0 && shown?.wSrc && (
            <p class="rf-small">
              Port{measured.length > 1 ? 's' : ''} of {side === 'discharge' ? 'arrival' : 'loading'} from the shares of the customs districts in this trade ({shortSource(shown.wSrc.s)}, {shown.wSrc.y}).
            </p>
          )}
          {status.map((st) => (
            <div class="rf-status" role="note">
              <span>{st.text}</span>
              {st.event && (
                <button class="rf-status-link" onClick={() => select({ kind: 'event', id: st.event! })}>
                  View event
                </button>
              )}
            </div>
          ))}

          <div class="rf-sub">Typical vessel class</div>
          <div class="rf-tags">
            {classes.length ? (
              classes.map((v, i) => (
                <span class="rf-tag">
                  {vesselName(v)}
                  {i === 0 && <em>typical</em>}
                </span>
              ))
            ) : (
              <span class="muted">n/a</span>
            )}
          </div>

          <div class="rf-sub">Chokepoints crossed</div>
          <div class="rf-tags">
            {via.length ? (
              via.map((c) => (
                <button class="rf-tag rf-link" onClick={() => select({ kind: 'chokepoint', id: c })}>
                  {chokepointName(c)}
                </button>
              ))
            ) : (
              <span class="muted">{!alsoVia.length ? 'None (direct passage)' : shown && oneVoyage(shown) ? 'None has to be crossed on this voyage' : 'None on every option'}</span>
            )}
          </div>
          {alsoVia.map((list) => (
            <div class="rf-tags rf-or">
              <span>{altLabel(list)}</span>
              {altOptions(list).map((option, i, all) => (
                <>
                  {option.map((c, j) => (
                    <>
                      {j > 0 && <span>and</span>}
                      <button class="rf-tag rf-link" onClick={() => select({ kind: 'chokepoint', id: c })}>
                        {chokepointName(c)}
                      </button>
                    </>
                  ))}
                  {i < all.length - 1 && <span aria-hidden="true">·</span>}
                </>
              ))}
            </div>
          ))}
          {/* a trade that the map does not draw: its row has the passages of every port, and the card names the main ones only */}
          {!shown && !pair.lane && alsoVia.some((l) => altOptions(l).length === 1) && (
            <p class="rf-small">"May also cross": the trade can also use ports that this card does not name, or a route of similar length. A passage that only some of these voyages cross is listed here, even when the voyage between the ports named has to cross it.</p>
          )}

          {shown?.way && <p class="rf-small">{shown.way.n}</p>}
          <PagesLine pages={shown?.way?.src} />
          {shown && <CoastShares lane={shown} source={false} />}

          {alts.length > 0 && (
            <>
              <div class="rf-sub">Alternative routing</div>
              {alts.map((a) => (
                <p class="rf-alt">
                  {a.label}: <span class="num">{fmt(a.distanceNm)} nm</span>,{' '}
                  <span class="num">
                    {a.extraDays > 0 ? '+' : ''}
                    {fmt(a.extraDays)} days
                  </span>
                </p>
              ))}
            </>
          )}
          {shown?.altNote && <p class="rf-small">{shown.altNote}</p>}
          {speed && (
            <p class="rf-small">
              Days at {speed.speedKn} kn, the assumed laden service speed of the {vesselName(typical!)} (Atlas assumption{speedYear != null ? ` · ${speedYear}` : ''}).
            </p>
          )}
          <div class="src-line">Atlas estimate · {pf.y} · vessel classes · distances {editionText(edition)}{days != null && speedKn != null ? ` · days ${ladenSub(fmt(speedKn), speedYear)}` : ''}</div>
          {!shown && !pair.lane && (
            <p class="rf-small">
              Not drawn on the map (below the lanes shown for this commodity).
              {usLine && ` ${usLine}`}
            </p>
          )}

          {benchmarks.length > 0 && (
            <>
              <div class="rf-sub">Routes on this corridor</div>
              <div class="muted small">Ports and distance above are this country-to-country pair's own; the routes below have their own ports and distance.</div>
              {benchmarks.map((r) => (
                <button class="list-btn rf-route" onClick={() => select({ kind: 'route', id: r.id })}>
                  {r.benchmark && <span class="code">{r.id}</span>}
                  <span class="rf-route-name">{r.name}</span>
                  <span class="meta">
                    {typical && r.vclass !== typical && sameVesselFamily(typical, r.vclass) ? (familyLabel(r.vclass) ?? vesselName(r.vclass)) : vesselName(r.vclass)}
                  </span>
                </button>
              ))}
            </>
          )}
        </>
      )}
    </div>
  );
}

/** The sea route's transit ports, from the pairs table, when the lane does not name them: the ports that lie in a third country (one per landlocked end). */
function transitPorts(pair: Pair): { id: string; name: string; c?: string; end: string }[] {
  const foreign = (p: Pair['load'], end: string) => (p && p.c.length === 3 && p.c !== end ? { id: p.id, name: p.name, c: p.c, end } : null);
  return [foreign(pair.load, pair.o), foreign(pair.dis, pair.d)].filter((t): t is NonNullable<typeof t> => !!t);
}

/** Caveat box, estimate note and check note of an answer. */
function Notes({ pair, pf, lane, caveats, est }: { pair: Pair; pf: PairsFile; lane?: Lane; caveats: CaveatsFile | null; est: boolean }) {
  const cav = lane?.caveat && caveats?.[lane.caveat] ? caveats[lane.caveat] : pair.caveat ? caveatFor(caveats, pair.group, pair.o, pair.d)?.entry : undefined;
  // the lane's note, or the pairs file's for a pair that has no lane
  const note = lane?.flow.n ?? pf.notes?.[`${pair.o}-${pair.d}`];
  // a warning on a country's whole cargo: here the sentence on this pair, with which its note opens
  const warning = cav && caveatText(cav, pair.o, pair.d);
  const more = beyondWarning(note, warning);
  return (
    <>
      {cav && (
        <div class="rf-status" role="note">
          <span>{closedText(warning)}</span>
        </div>
      )}
      {pair.added && note && <p class="rf-small">{note}</p>}
      {est && (
        <p class="rf-small">
          {note?.startsWith('Atlas estimate')
            ? note
            : 'Atlas estimate: the atlas computed this tonnage from the declared value (CEPII BACI) and a reference unit value; the inputs for this pair are not published yet. The method is in the methodology.'}
        </p>
      )}
      {pair.flagged && (more || !note) && (
        <p class="rf-small">
          {more && !est
            ? more
            : 'An atlas data check flags this figure: it changed sharply against the previous year, or differs from another source. Treat it with care.'}
        </p>
      )}
    </>
  );
}

/**
 * Where the finder lives in the side panel: always expanded on the Freight tab,
 * behind a single "Route finder" button elsewhere.
 */
export function RouteFinderSlot({ always }: { always?: boolean }) {
  const open = always || routeFinderOpen.value;
  return (
    <>
      {!always && (
        <button class="rf-toggle" aria-expanded={open} onClick={() => (routeFinderOpen.value = !open)}>
          <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
            <path d="M2 11c3 0 2-8 5-8s2 8 5 8" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
          Route finder
          <span class="chev" aria-hidden="true">{open ? '–' : '+'}</span>
        </button>
      )}
      {open && <RouteFinder />}
    </>
  );
}
