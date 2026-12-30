/**
 * Blocks of the country page built from the full data (pipeline/commodities/build_profiles.py): the value of a line in the
 * History year, trade balance and partners, freight (mode, typical ports, passages), the basket of all goods at HS4, the
 * notes of the customs data, asset operators and the EU link.
 */
import { useEffect, useState } from 'preact/hooks';
import type { ComponentChildren } from 'preact';
import type { BasketRow, CountryProfile, FreightProduct, InfraType, Passage, PortSplitFile, ProfileBalance, ProfileEntry, ProfilePartners } from '../../types';
import { commodityMeta, countryName, isCountry } from '../../lib/data';
import { fmt, fmtEst, pct } from '../../lib/format';
import { BASIS_QUALIFIER, chokepointName, groupTitle } from '../../lib/freight';
import { loadPortArrivals, loadPortSplit, ownerYear } from '../../lib/infra';
import { allEntry, basisPhrase, kindLabel, topRows } from '../../lib/portSplit';
import { fmtDate } from '../../lib/status';
import { commodity, select } from '../../lib/store';
import { EstMark, Section, SourceLine, SourcesLine, shortSource } from '../ui';
import { useFreightCatalogue, useLoaded } from './shared';
import { loadInfra, type InfraFeature } from '../../map/modules/infrastructure';
import '../../styles/country.css';
import '../../styles/port-split.css';

/** A block whose title folds it. It starts folded at every width (the panel is as narrow on a desktop as on a phone), or open with `open`. */
export function FoldSection(props: { title: string; aside?: ComponentChildren; children: ComponentChildren; open?: boolean }) {
  const [open, setOpen] = useState(!!props.open);
  return (
    <Section
      title={
        <button class="fold-title" aria-expanded={open} onClick={() => setOpen(!open)}>
          <span class="fold-caret" aria-hidden="true">{open ? '▾' : '▸'}</span>
          {props.title}
        </button>
      }
      aside={props.aside}
    >
      {open ? props.children : null}
    </Section>
  );
}

/** A list that shows its first rows and the rest behind "Show all (N)". */
function ShowAll<T>(props: { rows: T[]; first: number; render: (r: T, i: number) => ComponentChildren }) {
  const [all, setAll] = useState(false);
  useEffect(() => setAll(false), [props.rows]);
  const shown = all ? props.rows : props.rows.slice(0, props.first);
  return (
    <>
      {shown.map(props.render)}
      {props.rows.length > props.first && (
        <button class="act-btn" style={{ alignSelf: 'flex-start' }} onClick={() => setAll(!all)} aria-expanded={all}>
          {all ? 'Show fewer' : `Show all (${props.rows.length})`}
        </button>
      )}
    </>
  );
}

const productName = (k: string, label?: string) => label ?? commodityMeta(k)?.name ?? k;
const groupName = (g: string, k: string) => groupTitle(g) ?? commodityMeta(k)?.name ?? g;
function openCommodity(k: string) {
  if (!commodityMeta(k)) return;
  commodity.value = k;
  select({ kind: 'commodity', id: k });
}

// ---------------------------------------------------------------- a line in the History year

/** What a profile line shows in the History year `yr`: that year's value, share and rank where its series has the year. */
export interface EntryShown {
  v: number | null;
  share: number | null;
  rank: number | null;
  y: number | string;
  est: boolean;
  /** the figure is the atlas's conversion of the source's figure */
  conv?: boolean;
  /** the figure is of a past year (no USD value then: the customs value is of the latest year) */
  past: boolean;
  /** words next to the line: no series for that year, or no figure that year */
  note: string | null;
  /** index of the year shown in the series (the dot on the trend line) */
  i: number | null;
  name: string | null;
}

export function entryAt(e: ProfileEntry, p: CountryProfile, yr: number | null): EntryShown {
  const ys = e.hk ? p.years?.[e.hk] : undefined;
  const last = ys ? ys.y.length - 1 : null;
  const latest: EntryShown = { v: e.v, share: e.share ?? null, rank: e.rank ?? null, y: e.y, est: !!e.est, conv: !!e.conv, past: false, note: null, i: last, name: null };
  if (yr == null) return latest;
  const i = ys ? ys.y.indexOf(yr) : -1;
  if (!ys || i < 0) {
    const same = String(e.y) === String(yr) || String(e.y).startsWith(`${yr}/`);
    return { ...latest, note: same ? null : `${e.y}: no series for ${yr}` };
  }
  if (i === last) return latest;
  const label = ys.l?.[i] ?? String(ys.y[i]);
  const v = e.hv?.[i] ?? null;
  const out = !!e.hout?.includes(i);
  if (v == null || v <= 0 || out) {
    return { v: null, share: null, rank: null, y: label, est: false, past: true, i, name: null,
      note: out ? `${label}: the source's figure is far out of line with the years around it, not ranked` : `no figure for ${label}` };
  }
  const w = ys.w[i];
  return {
    v,
    share: w ? v / w : null,
    rank: e.rank != null ? (e.hr?.[i] ?? null) : null,
    y: label,
    est: !!e.hest?.includes(i) || (e.s === 'atlas' && !!e.est),
    conv: !!e.hconv?.includes(i),
    past: true,
    note: e.hsrc?.includes(i) ? 'estimated by the source' : null,
    i,
    name: e.hcl?.[i] ?? null,
  };
}

/** The values a line's trend draws: a value out of line is left out, and the line breaks where the row's entity changes. */
export function entryTrend(e: ProfileEntry): { vals: (number | null)[]; breaks: number[] } | null {
  if (!e.hv || e.hv.length < 2) return null;
  return { vals: e.hv.map((v, i) => (e.hout?.includes(i) ? null : v)), breaks: e.hbrk ?? [] };
}

/** "2005 3.7 → 2024 202 Mt" for the title of a line's trend. */
export function entryTrendTitle(e: ProfileEntry, p: CountryProfile): string {
  const ys = e.hk ? p.years?.[e.hk] : undefined;
  if (!ys || !e.hv) return '';
  const pts = e.hv.map((v, i) => (v == null || e.hout?.includes(i) ? null : `${ys.l?.[i] ?? ys.y[i]} ${fmt(v)}`)).filter(Boolean);
  return pts.length ? `${pts[0]} → ${pts[pts.length - 1]} ${e.u}` : '';
}

// ---------------------------------------------------------------- customs gaps, EU, no code

/**
 * What customs data miss or blur for this origin (exports not recorded, recorded above production, hubs): the engine's caveats.
 * A text already printed under an export line above (`above`, with the number of the line) is not printed again: a pointer instead.
 */
export function GapNotes({ p, above = [] }: { p: CountryProfile; above?: { text: string; n: number }[] }) {
  if (!p.gaps?.length) return null;
  return (
    <div class="cp-gaps">
      {p.gaps.map((g) => {
        const row = above.find((r) => r.text.includes(g.text));
        return (
          <div class="cp-gap" key={g.id}>
            <b>{groupName(g.g, g.k)}</b>: {row ? `see the note under line ${row.n} above.` : g.text}
          </div>
        );
      })}
    </div>
  );
}

/**
 * The cargoes of the country that the customs file probably holds twice: one warning for all of them, above the lists, and folded under it what the country and its partners
 * declare. The table holds the declarations to UN Comtrade alone: the figures of the atlas stand on the lines of the page, each with what is counted once (`onceText`). The
 * text on each cargo is on the page of its commodity, but for one whose tables there come from another source (sugar: USDA), which has it on its lanes alone.
 */
export function TwiceNote({ p }: { p: CountryProfile }) {
  const [open, setOpen] = useState(false);
  const t = p.twice;
  if (!t) return null;
  return (
    <div class="table-caveat cp-twice" role="note">
      <p>{t.text}</p>
      <button class="fold-title" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span class="fold-caret" aria-hidden="true">{open ? '▾' : '▸'}</span>
        What {countryName(p.c)} and its partners declare
      </button>
      {open && (
        <>
          <table class="cp-twice-tab">
            <thead>
              <tr>
                <th scope="col" rowSpan={2}>Million tonnes, {t.y}</th>
                <th scope="col" rowSpan={2}>Total</th>
                <th scope="col" rowSpan={2}>Counted once</th>
                <th scope="colgroup" colSpan={2}>Pairs both declare</th>
              </tr>
              <tr>
                <th scope="col">Partners</th>
                <th scope="col">{countryName(p.c)}</th>
              </tr>
            </thead>
            {(['exports', 'imports'] as const).map((side) => {
              const rows = t.rows.filter((r) => r.side === side);
              return (
                rows.length > 0 && (
                  <tbody key={side}>
                    <tr class="cp-twice-side">
                      <th scope="rowgroup" colSpan={5}>{side === 'exports' ? 'Exports' : 'Imports'}</th>
                    </tr>
                    {rows.map((r) => (
                      <tr key={r.g}>
                        <th scope="row">
                          <button class="link-btn link-inline" onClick={() => openCommodity(r.k)} title={`Open ${commodityMeta(r.k)?.name ?? r.k}`}>{r.label}</button>
                        </th>
                        {[r.declared, r.once, r.theirs, r.own].map((v, i) => <td class="num" key={i}>{fmt(v)}</td>)}
                      </tr>
                    ))}
                  </tbody>
                )
              );
            })}
          </table>
          <SourceLine s="comtrade-mirror" y={t.y} n={`read on ${fmtDate(t.read)}`} />
          {t.notes.map((n) => <p key={n}>{n}</p>)}
        </>
      )}
    </div>
  );
}

export function EuLink({ p }: { p: CountryProfile }) {
  if (p.eu) {
    return (
      <div class="cp-eu">
        Member of the European Union. USDA gives one figure for the Union in its crop tables:{' '}
        <button class="link-btn" onClick={() => select({ kind: 'country', id: p.eu! })}>
          {countryName(p.eu)}
        </button>
        .
      </div>
    );
  }
  if (p.members?.length) {
    return (
      <div class="cp-eu">
        One figure for the Union, as USDA publishes it. Member states:{' '}
        {p.members.map((c, i) => (
          <>
            {i > 0 && ', '}
            <button class="link-btn" key={c} onClick={() => select({ kind: 'country', id: c })}>
              {countryName(c)}
            </button>
          </>
        ))}
        .
      </div>
    );
  }
  return null;
}

// ---------------------------------------------------------------- balance and partners

/** "3,849 of 10,000, like 2.6 equal suppliers": the Herfindahl index in plain words. */
function hhiText(x: ProfilePartners, who: string): string {
  const eq = x.hhi > 0 ? 10000 / x.hhi : 0;
  const one = who.replace(/s$/, '');
  const like = fmt(eq) === '1' ? `all from one ${one}` : `as if ${fmt(eq)} ${who} had equal shares`;
  return `concentration ${fmt(x.hhi)} on a scale of 0 to 10,000 (Herfindahl index; 10,000 = one ${one}), ${like}`;
}

function PartnerLine({ x, title, who }: { x: ProfilePartners; title: string; who: string }) {
  return (
    <div class="cp-partners">
      <span class="cp-k">{title}</span>
      <span>
        {x.rows.map((r, i) => (
          <span key={r.c}>
            {i > 0 && ', '}
            {isCountry(r.c) ? (
              <button class="link-btn" onClick={() => select({ kind: 'country', id: r.c })}>{countryName(r.c)}</button>
            ) : (
              countryName(r.c)
            )}{' '}
            <span class="num">{pct(r.share, true)}</span>
            {r.est && <EstMark />}
          </span>
        ))}
        {x.n > x.rows.length && <span class="muted"> · {x.n} in all</span>}
        <span class="cp-hhi muted"> · {hhiText(x, who)}{x.basis ? `; shares of ${x.basis}` : ''}</span>
        {x.est && x.estShare != null && <span class="muted"> · {pct(x.estShare, true)} of it is an Atlas estimate{shareBasisText(x.estShare, x.estVolShare)}</span>}
      </span>
    </div>
  );
}

function BalanceRow({ b }: { b: ProfileBalance }) {
  const name = productName(b.k, b.label);
  const net = b.net;
  const word = net ? (net.v > 0 ? 'Net exporter' : net.v < 0 ? 'Net importer' : 'Exports equal imports') : null;
  return (
    <div class="cp-bal">
      <div class="cp-bal-head">
        <button class="link-btn cp-bal-name" onClick={() => openCommodity(b.k)} disabled={!commodityMeta(b.k)}>{name}</button>
        {word && net && (
          <span class="cp-net num" title={net.n}>
            {word} {net.v !== 0 && <>{fmtEst(Math.abs(net.v), net.est)} {net.u}</>}
            {net.est && <EstMark />}
          </span>
        )}
      </div>
      {net && (
        <div class="cp-sub muted">
          exports {net.exp != null ? `${fmtEst(net.exp, net.est)} ${net.u}` : 'none in the table'}, imports {net.imp != null ? `${fmtEst(net.imp, net.est)} ${net.u}` : 'none in the table'} · {net.y}
        </div>
      )}
      {b.dep && (
        <div class="cp-sub">
          Imports equal <b class="num">{pct(b.dep.v, true)}</b> of consumption ({fmt(b.dep.imp)} against {fmt(b.dep.cons)} {b.dep.u}, {b.dep.y}): imports over
          consumption in the same unit and year, not the share of consumption that is imported (imports can be re-exported or stocked)
        </div>
      )}
      {b.hub && (
        <div class="cp-hub">
          Trading or refining hub (derived): exports {pct(b.hub.exp, true)} and imports {pct(b.hub.imp, true)} of the world total, and no
          production line in the {shortSource(b.hub.prodS)} table of {b.hub.prodY}, which lists every producing country
        </div>
      )}
      {b.customers && <PartnerLine x={b.customers} title="Customers" who="customers" />}
      {b.suppliers && <PartnerLine x={b.suppliers} title="Suppliers" who="suppliers" />}
    </div>
  );
}

export function BalanceBlock({ p }: { p: CountryProfile }) {
  const rows = p.balance ?? [];
  if (!rows.length) return null;
  // the products the country trades most come first: the order of its export and import lines, by value
  const order = new Map<string, number>();
  [...p.exports, ...p.imports].forEach((e, i) => {
    const key = e.k + (e.label ?? '');
    if (!order.has(key)) order.set(key, i);
  });
  const sorted = [...rows].sort((a, b) => (order.get(a.k + (a.label ?? '')) ?? 999) - (order.get(b.k + (b.label ?? '')) ?? 999));
  const srcs: { s: string; y: number | string }[] = rows.flatMap((b) => [b.net, b.customers, b.suppliers, b.dep].flatMap((x) => (x ? [{ s: x.s, y: x.y }] : [])));
  return (
    <FoldSection title="Trade balance and partners" aside={<span class="muted num">{rows.length}</span>}>
      <div class="cp-list">
        <ShowAll rows={sorted} first={6} render={(b) => <BalanceRow key={b.k + b.t} b={b} />} />
      </div>
      <SourcesLine
        items={srcs}
        n="net position from the export and import tables of the same unit and year; partners are the recorded pairs of the latest customs year, all transport modes, shares of tonnes unless stated; arithmetic on the published figures"
      />
    </FoldSection>
  );
}

// ---------------------------------------------------------------- freight

function modeText(x: { modes: FreightProduct['modes'] }): string {
  const m = x.modes;
  const sea = (m.sea ?? 0) + (m.transit ?? 0);
  return [
    sea ? `${pct(sea, true)} by sea${m.transit ? ` (${pct(m.transit, true)} through a port of another country)` : ''}` : null,
    m.mixed ? `${pct(m.mixed, true)} by sea and overland, split not known` : null,
    m.land ? `${pct(m.land, true)} overland` : null,
    m.unknown ? `${pct(m.unknown, true)} sea or land not known` : null,
  ]
    .filter(Boolean)
    .join(', ');
}

/**
 * "at least 3.9%", "at least 3.9%, up to 12%": "up to" only where it differs once printed. A floor that rounds to nothing is said
 * in words: "none has to cross, up to 12% may".
 */
function passageText(v: Passage): string {
  const high = pct(v.high);
  const up = !v.capped && v.high > v.low && high !== pct(v.low, v.low > 0);
  if (v.low < 0.0005) return `none has to cross${up ? `, up to ${high} may` : ''}${v.capped ? ', no "up to"' : ''}`;
  // a floor that prints as "<0.1%" is not put behind "at least"
  if (v.low < 0.001) return `under 0.1% has to cross${up ? `, up to ${high} may` : ''}${v.capped ? ', no "up to"' : ''}`;
  const low = pct(v.low);
  return `at least ${low}${up && high !== low ? `, up to ${high}` : ''}${v.capped ? ', no "up to"' : ''}`;
}

/** `may`: the passages that part of the cargo may cross and for which no share can be printed (types.ts, `viaMay`). */
function Passages({ via, may = [] }: { via: Passage[]; may?: string[] }) {
  if (!via.length && !may.length) return <span class="muted">no tracked passage reaches 2% of the seaborne tonnes or 1 Mt</span>;
  return (
    <>
      {via.map((v, i) => (
        <span key={v.id} class="cp-pass">
          {i > 0 && ' · '}
          <button class="link-btn" onClick={() => select({ kind: 'chokepoint', id: v.id })}>{chokepointName(v.id)}</button>{' '}
          <span class="num">{passageText(v)}</span>
        </span>
      ))}
      {may.length > 0 && (
        <span class="cp-pass">
          {via.length > 0 && ' · '}part of it may cross, share not given:{' '}
          {may.map((id, i) => (
            <span key={id}>
              {i > 0 && ', '}
              <button class="link-btn" onClick={() => select({ kind: 'chokepoint', id })}>{chokepointName(id)}</button>
            </span>
          ))}
        </span>
      )}
      <EstMark />
    </>
  );
}

/** What the part of a partner table or of a country's freight tonnes that is an Atlas estimate is made from: the declared value, a volume in the United States' own export statistics, or both. */
function shareBasisText(est: number, vol: number | undefined, fmtv: (v: number) => string = (v) => pct(v, true)): string {
  if (!vol) return ' from the declared value';
  if (vol >= est - 1e-4) return " from a volume in the United States' own export statistics";
  return `: ${fmtv(vol)} from a volume in the United States' own export statistics, ${fmtv(est - vol)} from the declared value`;
}
const estBasisText = (estKt: number, volKt?: number) => shareBasisText(estKt, volKt, (v) => `${fmt(v / 1000)} Mt`);

/** The line of customs districts (or terminals) under the ports of a group of the United States' exports or imports: the shares of the file's places over every partner, five at most. */
function SplitLine({ x, split }: { x: FreightProduct; split: PortSplitFile }) {
  const entry = allEntry(split, x.g);
  const g = split.groups[x.g];
  if (!entry || !g) return null;
  const rows = topRows(entry, split.places).filter((r) => !r.other);
  if (!rows.length) return null;
  return (
    <div class="cp-sub" data-src="atlas" data-y={String(g.y)}>
      <span class="cp-k">{kindLabel(g.kind)}</span>{' '}
      {rows.map((r, i) => (
        <span key={r.key}>
          {i > 0 && ' · '}
          {r.name} <span class="num">{r.pct}%</span>
        </span>
      ))}{' '}
      <span class="muted">({g.inputs.map(shortSource).join(' and ')}, {g.y}, {basisPhrase(g.basis)}; shares computed by the atlas)</span>
    </div>
  );
}

function FreightRow({ x, side, split }: { x: FreightProduct; side: 'exports' | 'imports'; split?: PortSplitFile | null }) {
  const via = (x.via ?? []).slice(0, 4);
  return (
    <div class="cp-fr">
      <div class="cp-bal-head">
        <button class="link-btn cp-bal-name" onClick={() => openCommodity(x.k)} disabled={!commodityMeta(x.k)}>{groupName(x.g, x.k)}</button>
        {/* two significant digits only for a group whose tonnes are wholly an Atlas estimate; a total with an estimated part prints in full */}
        <span class="num cp-net">{fmtEst(x.kt / 1000, x.s === 'atlas')} Mt{x.est && <EstMark title={x.s === 'atlas' ? undefined : 'Part of these tonnes is an Atlas estimate from the declared value: the line under the name says how much'} />}</span>
      </div>
      <div class="cp-sub">
        {modeText(x)}
        {x.s !== 'atlas' && x.estKt != null && x.estKt > 0 && (
          <span class="muted"> · {fmt(x.estKt / 1000)} Mt of it is an Atlas estimate{estBasisText(x.estKt, x.estVolKt)}</span>
        )}
        {x.added != null && x.added.kt > 0 && (
          <span class="muted"> · {fmt(x.added.kt / 1000)} Mt of it is not in the customs file: the atlas takes it from the importer's own declaration ({shortSource(x.added.s)})</span>
        )}
      </div>
      {x.ports && x.ports.length > 0 && (
        <div class="cp-sub">
          <span class="cp-k">{side === 'exports' ? 'Load' : 'Discharge'}</span>{' '}
          {x.ports.map((pt, i) => (
            <span key={pt.name}>
              {i > 0 && ', '}
              {pt.name}
              {pt.c !== '' && <span class="muted">, {countryName(pt.c)}</span>} <span class="num">{pct(pt.share, true)}</span>
              {/* a weaker basis than a page that names the cargo at the port is said */}
              {pt.basis && BASIS_QUALIFIER[pt.basis] && <span class="muted"> ({BASIS_QUALIFIER[pt.basis]})</span>}
            </span>
          ))}
        </div>
      )}
      {split && <SplitLine x={x} split={split} />}
      {x.seaKt != null && x.seaKt > 0 && (
        <div class="cp-sub">
          <span class="cp-k">Passages</span> <Passages via={via} may={x.viaMay?.slice(0, 4)} />
        </div>
      )}
      {x.unrouted != null && <div class="cp-sub muted">{pct(x.unrouted, true)} of the seaborne tonnes could not be routed</div>}
    </div>
  );
}

function FreightSide({ p, side, split }: { p: CountryProfile; side: 'exports' | 'imports'; split?: PortSplitFile | null }) {
  const fr = p.freight!;
  const rows = fr[side];
  const tot = fr[side === 'exports' ? 'exportsTotal' : 'importsTotal'];
  if (!rows.length || !tot) return null;
  return (
    <div class="cp-fr-side">
      <h4 class="route-sub">{side === 'exports' ? 'Exports' : 'Imports'}</h4>
      <div class="cp-sub">
        {fmt(tot.kt / 1000)} Mt over the atlas's customs groups: <b>{pct(tot.sea, true)}</b> by sea{tot.mixed ? `, ${pct(tot.mixed, true)} by sea and overland` : ''}{tot.unknown ? `, ${pct(tot.unknown, true)} sea or land not known` : ''}
      </div>
      {tot.via && tot.via.length > 0 && (
        <div class="cp-sub">
          <span class="cp-k">Passages</span> <Passages via={tot.via.slice(0, 6)} />
          <span class="muted"> · share of the seaborne tonnes of all these groups</span>
        </div>
      )}
      <div class="cp-list">
        <ShowAll rows={rows} first={5} render={(x) => <FreightRow key={x.g} x={x} side={side} split={p.c === 'USA' ? split : null} />} />
      </div>
    </div>
  );
}

export function FreightBlock({ p }: { p: CountryProfile }) {
  useFreightCatalogue();
  // the districts of the United States' exports and imports: asked for by its country page only
  const usa = p.c === 'USA';
  const split = useLoaded<PortSplitFile>(() => (usa ? loadPortSplit() : Promise.resolve(null)), [p.c]);
  const arrivals = useLoaded<PortSplitFile>(() => (usa ? loadPortArrivals() : Promise.resolve(null)), [p.c]);
  if (!p.freight || (!p.freight.exports.length && !p.freight.imports.length)) return null;
  const fr = p.freight;
  const capped = [...fr.exports, ...fr.imports, fr.exportsTotal, fr.importsTotal].some((x) => x?.via?.some((v) => v.capped)) || [...fr.exports, ...fr.imports].some((x) => x.viaMay);
  // a group whose tonnes are wholly the atlas's own estimate is not the customs source's figure: the source line says so
  const own = [...new Set([...fr.exports, ...fr.imports].filter((x) => x.s === 'atlas').map((x) => groupName(x.g, x.k)))];
  // a group of which part of the tonnes is not in the customs file but in the importer's own declaration: the source line names that source too
  const added = [...new Set([...fr.exports, ...fr.imports].filter((x) => x.added).map((x) => `${groupName(x.g, x.k)}: part of the tonnes from ${shortSource(x.added!.s)}`))];
  return (
    <FoldSection title="Freight" aside={<span class="muted num">{fr.exports.length + fr.imports.length} · {fr.y}</span>}>
      <FreightSide p={p} side="exports" split={split} />
      <FreightSide p={p} side="imports" split={arrivals} />
      <div class="muted small cp-fr-note">
        Typical ports (Atlas assumption). {fr.note ?? 'The port of each recorded pair.'}{' '}
        {usa && 'Where the customs districts are known by partner, a lane drawn on the map, and any other import by sea of which the customs records hold enough, has the port of the district with the largest share of it; every other trade has the usual port of its cargo. So the shares of the ports are not those of the districts. '}
        A port with no mention: a page read names this cargo at this port. The others say what they
        rest on: a page that names the cargo in the other direction, a page that names the plant (a steel works) and not the cargo, the general port of the country. "Port not known": no page that the atlas has read names the port of this cargo. Passages: the share of the seaborne tonnes whose assumed route has
        to cross the passage ("at least") or may cross it ("up to"), from the routes of the trade-flow engine; a passage is listed from 2% of these tonnes or
        1 Mt, four at most for a cargo and six for the total, the largest "at least" first. Mode by cargo family (Atlas rule).
        {capped &&
          ' "No up to": the page of the passage caps its own "up to" for this cargo at IMF PortWatch\'s count of all ships through it, below what the routes that may cross it add up to, so no country\'s share of it is given; a passage that part of the cargo may cross is then named without one, four at most. The passages of all the groups together are not capped.'}
      </div>
      <SourceLine
        s={p.freight.s}
        y={p.freight.y}
        n={`recorded pairs, all transport modes; ports, modes and routes: Atlas assumptions${own.length ? `; ${own.join(', ')}: tonnes are an Atlas estimate` : ''}${added.length ? `; ${added.join(', ')}` : ''}`}
      />
    </FoldSection>
  );
}

// ---------------------------------------------------------------- basket

/** The trades of this origin that customs data are known not to record (the engine's caveats of kind "unrecorded"). */
export function unrecorded(p: CountryProfile): string[] {
  // "crude oil", "LPG": a name inside a sentence
  const lower = (n: string) => (/^[A-Z]{2}/.test(n) ? n : n.charAt(0).toLowerCase() + n.slice(1));
  return [...new Set((p.gaps ?? []).filter((g) => g.kind === 'unrecorded').map((g) => lower(groupName(g.g, g.k))))];
}

/** "crude oil and LPG" */
const andList = (xs: string[]) => (xs.length > 1 ? `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}` : (xs[0] ?? ''));

/** One line under the exports of all goods, or on a key figure, where customs data miss a trade of the country. */
export function unrecordedNote(p: CountryProfile): string | null {
  const miss = unrecorded(p);
  return miss.length
    ? `Customs data do not record all of ${countryName(p.c)}'s exports of ${andList(miss)} (see the notes under Exports): the total and the shares leave them out.`
    : null;
}

function BasketList({ side, x, note }: { side: string; x: { total: number; rows: BasketRow[] }; note?: string | null }) {
  return (
    <div class="cp-basket">
      <h4 class="route-sub">
        {side} <span class="muted num">· {fmt(x.total)} bn USD in all</span>
      </h4>
      {note && <div class="cp-gap cp-basket-gap">{note}</div>}
      {x.rows.map((r, i) => (
        <button key={r.hs4} class="bar-row" style={{ width: '100%' }} title={r.d ? `HS ${r.hs4}, subheadings: ${r.d}` : `HS ${r.hs4}`} onClick={r.k ? () => openCommodity(r.k!) : undefined} disabled={!r.k}>
          <span class="bar-rank">{i + 1}</span>
          <span>
            <span class="bar-label cp-wrap">{r.label}</span>
            <div class="bar-track">
              <div class="bar-fill" style={{ width: `${Math.max(2, r.share * 100)}%` }} />
            </div>
            <span class="bar-sub">HS {r.hs4}{r.k ? ` · ${commodityMeta(r.k)?.name ?? r.k} in the atlas` : ''}</span>
          </span>
          <span class="bar-value">
            {fmt(r.usd)} bn USD<small>{pct(r.share, true)}</small>
          </span>
        </button>
      ))}
    </div>
  );
}

/** The line on the totals of all goods where they hold goods counted twice (`twice.goods`), for the year that the lists show; null elsewhere. */
export const goodsNote = (p: CountryProfile): string | null => (p.basket && p.twice?.y === p.basket.y && p.twice.goods) || null;

export function BasketBlock({ p }: { p: CountryProfile }) {
  const b = p.basket;
  if (!b || (!b.exports && !b.imports)) return null;
  const twice = goodsNote(p);
  return (
    <FoldSection title="All goods: largest exports and imports" aside={<span class="muted num">{(b.exports?.rows.length ?? 0) + (b.imports?.rows.length ?? 0)}</span>}>
      {twice && <div class="cp-gap cp-basket-gap">{twice}</div>}
      {b.exports && <BasketList side="Exports" x={b.exports} note={unrecordedNote(p)} />}
      {b.imports && <BasketList side="Imports" x={b.imports} />}
      <SourceLine
        s={b.s}
        y={b.y}
        n={`HS headings of four digits, every chapter, named from the descriptions of their six-digit subheadings in the archive's product list; shares are of the country's total merchandise exports or imports in the same file${b.n ? `. ${b.n}` : ''}`}
      />
    </FoldSection>
  );
}

// ---------------------------------------------------------------- operators

/**
 * The operator field of each asset, as the infrastructure layer gives it, with the assets that carry it. The field is not
 * split or counted as companies: it can name several owners with their shares ("ExxonMobil Guyana (45%), Chevron (30%)").
 */
export function OperatorsBlock({ p }: { p: CountryProfile }) {
  const ops = p.operators ?? [];
  const all = useLoaded<InfraFeature[]>(() => (ops.length ? loadInfra() : Promise.resolve([])), [ops.length > 0]);
  if (!ops.length) return null;
  const names = new Map((all ?? []).map((f) => [`${f.p.type}:${f.p.id}`, f.p.name]));
  const srcs = new Map((all ?? []).map((f) => [`${f.p.type}:${f.p.id}`, f.p.s]));
  // the year of the owners: once after the name when its assets share it, else after each asset
  const years = new Map((all ?? []).map((f) => [`${f.p.type}:${f.p.id}`, ownerYear(f.p)]));
  const yearOf = (o: { assets: string[] }) => {
    const ys = [...new Set(o.assets.flatMap((a) => years.get(a) ?? []))];
    return ys.length === 1 ? ys[0] : null;
  };
  const assets = new Set(ops.flatMap((o) => o.assets)).size;
  return (
    <FoldSection title="Operators of the assets listed" aside={<span class="muted num">{assets} asset{assets === 1 ? '' : 's'}</span>}>
      <div class="cp-list">
        <ShowAll
          rows={ops}
          first={6}
          render={(o) => (
            <div class="cp-op" key={o.name}>
              <span>
                {o.name}
                {yearOf(o) && <span class="muted"> · {yearOf(o)}</span>}
              </span>
              <span class="muted cp-op-assets">
                {o.assets.map((a, i) => (
                  <span key={a}>
                    {i > 0 && ', '}
                    <button class="link-btn" onClick={() => select({ kind: 'infra', id: a.slice(a.indexOf(':') + 1), layer: a.split(':')[0] as InfraType })}>
                      {names.get(a) ?? a.slice(a.indexOf(':') + 1)}
                    </button>
                    {!yearOf(o) && years.has(a) && ` (${years.get(a)})`}
                  </span>
                ))}
              </span>
            </div>
          )}
        />
      </div>
      <SourcesLine
        items={[...new Set(ops.flatMap((o) => o.assets))].flatMap((a) => (srcs.get(a) ? [{ s: srcs.get(a)! }] : []))}
        n="the operator field of each asset as the infrastructure layer of the atlas gives it, not split into companies; each asset's page gives its source and year"
      />
    </FoldSection>
  );
}
