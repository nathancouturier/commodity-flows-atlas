/**
 * The first part of a passage page after its key figures: the countries whose cargo the atlas routes through the passage (what has to cross it, and with it what
 * may), then its largest lanes. The figures are sums of the rows of data/freight/chokepoint-lanes/<id>.json (lib/passageCargo.ts). While that file loads, rows of
 * the same height stand in their place, so that nothing under them moves.
 */
import type { ComponentChildren } from 'preact';
import { useMemo, useState } from 'preact/hooks';
import type { ChokepointLanes } from '../types';
import { commodityMeta, countryName, isCountry } from '../lib/data';
import { loadLaneFile } from '../lib/freight';
import { mt3 } from '../lib/calendarYears';
import { countrySums, mainLanes, wholeOf, type CargoRow } from '../lib/passageCargo';
import { select } from '../lib/store';
import { Section, SourcesLine } from './ui';
import { useLoaded } from './views/shared';
import '../styles/lane-table.css';
import '../styles/passage-cargo.css';

const TOP_COUNTRIES = 5;
/** The largest pairs that have to cross, then the largest of those that may (the other way round where most of the cargo may only). */
const TOP_LANES = 7;
const TOP_OTHER = 3;

/** The name of a commodity group of the rows: its own label, or its commodity's. */
export const groupLabel = (doc: ChokepointLanes, g: string): string => doc.groups[g]?.label ?? commodityMeta(doc.groups[g]?.k ?? g)?.name ?? g;

const cargoSources = (y: number | string) => <SourcesLine items={[{ s: 'atlas', y }, { s: 'baci', y }]} />;

/** The largest exporters (`from`) or importers (`to`) of the cargo of a passage, every commodity together. `two`: some of the cargo may take another way, so a second figure stands beside the first. */
export function CargoCountries(props: { title: string; end: 'from' | 'to'; rows?: CargoRow[]; two: boolean; y: number | string; children?: ComponentChildren }) {
  const { rows, two, y } = props;
  const [all, setAll] = useState(false);
  const list = useMemo(() => (rows ? countrySums(rows, props.end) : null), [rows, props.end]);
  const shown = list ? (all ? list : list.slice(0, TOP_COUNTRIES)) : null;
  const max = Math.max(...(shown ?? []).map((r) => r.hi), 1e-9);
  const cols = two ? '' : ' pc-one';
  return (
    <Section title={props.title} aside={<span class="num">{y}</span>}>
      {props.children}
      <div class={`pc-row pc-head${cols}`}>
        <span />
        <span>Country</span>
        <span>{two ? 'At least, Mt' : 'Mt'}</span>
        {two && <span>Up to, Mt</span>}
      </div>
      <div class="bars">
        {shown
          ? shown.map((r, i) => {
              const Row = isCountry(r.c) ? 'button' : 'div';
              return (
                <Row class={`bar-row pc-row${cols}`} key={r.c} onClick={Row === 'button' ? () => select({ kind: 'country', id: r.c }) : undefined}>
                  <span class="bar-rank">{i + 1}</span>
                  <span>
                    <span class="bar-label">{countryName(r.c)}</span>
                    <div class="bar-track pc-track">
                      <div class="pc-may" style={{ width: `${(r.hi / max) * 100}%` }} />
                      <div class="bar-fill" style={{ width: `${(r.lo / max) * 100}%` }} />
                    </div>
                  </span>
                  <span class="bar-value">
                    {two && <span class="sr-only"> at least </span>}
                    {mt3(r.lo)}
                    <span class="sr-only"> Mt{two ? ',' : ''}</span>
                  </span>
                  {two && (
                    <span class="bar-value pc-hi">
                      <span class="sr-only"> up to </span>
                      {mt3(r.hi)}
                      <span class="sr-only"> Mt</span>
                    </span>
                  )}
                </Row>
              );
            })
          : Array.from({ length: TOP_COUNTRIES }, (_, i) => (
              <div class={`bar-row pc-row${cols}`} key={i} aria-hidden="true">
                <span class="bar-rank" />
                <span>
                  <span class="bar-label">&nbsp;</span>
                  <div class="bar-track" />
                </span>
              </div>
            ))}
      </div>
      <div class="lt-foot pc-foot">
        {(!list || list.length > TOP_COUNTRIES) && (
          <button class="act-btn" onClick={() => setAll(!all)} aria-expanded={all} disabled={!list}>
            {all ? 'Show fewer' : `Show all${list ? ` (${list.length})` : ''}`}
          </button>
        )}
      </div>
      {cargoSources(y)}
    </Section>
  );
}

/** The largest pairs of the passage, one row each, those that have to cross apart from those that may. A row opens the page of its lane, where the atlas draws one. */
export function MainLanes(props: { doc?: ChokepointLanes; rows?: CargoRow[]; y: number | string }) {
  const { doc, rows, y } = props;
  const parts = useMemo(() => (rows ? mainLanes(rows, TOP_LANES, TOP_OTHER) : null), [rows]);
  const files = parts ? [...new Set(parts.flatMap((p) => p.rows.map((r) => r[0])))] : [];
  // only a pair with a lane has a page; until the files that say so arrive, and for a file that cannot be read, a row stays a link
  const drawn = useLoaded<Map<string, Set<string>>>(
    () =>
      Promise.all(files.map((g) => loadLaneFile(g).then((f) => [g, new Set(f.lanes.map((l) => l.id))] as const, () => null))).then(
        (l) => new Map(l.filter((x): x is readonly [string, Set<string>] => !!x)),
      ),
    [files.join()],
  );
  return (
    <Section title="Main lanes" aside={<span class="num">{y}</span>}>
      {parts && doc
        ? parts.map((p) => (
            <div key={String(p.sure)}>
              <div class="lt-rest-title pc-lane-head">{p.sure ? 'Has to cross, Mt' : 'May cross, Mt'}</div>
              <div class="lt-list">
                {p.rows.map((r) => {
                  const [g, o, d, v] = r;
                  const whole = wholeOf(r);
                  const id = `${g}:${o}-${d}`;
                  const ids = drawn?.get(g);
                  const body = (
                    <>
                      <span>
                        <span class="pc-route">{countryName(o)} → {countryName(d)}</span> <span class="muted">· {groupLabel(doc, g)}{whole != null && <span class="pc-part"> · part of {mt3(whole)} Mt</span>}</span>
                      </span>
                      <span class="lt-fig">
                        {mt3(v)}
                        <span class="sr-only"> Mt</span>
                      </span>
                    </>
                  );
                  return !ids || ids.has(id) ? (
                    <button class="lt-row" key={id} onClick={() => select({ kind: 'lane', id })} title="Open this lane">
                      {body}
                    </button>
                  ) : (
                    <div class="lt-row" key={id} title="Not drawn on the map: below the lanes shown for this commodity">
                      {body}
                    </div>
                  );
                })}
              </div>
            </div>
          ))
        : [TOP_LANES, TOP_OTHER].map((n) => (
            <div key={n} aria-hidden="true">
              <div class="lt-rest-title pc-lane-head">&nbsp;</div>
              <div class="lt-list">
                {Array.from({ length: n }, (_, i) => (
                  <div class="lt-row" key={i}>&nbsp;</div>
                ))}
              </div>
            </div>
          ))}
      {cargoSources(y)}
    </Section>
  );
}
