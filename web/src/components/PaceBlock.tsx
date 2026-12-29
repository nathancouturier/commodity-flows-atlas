/**
 * "US export inspections" on the pages of the four grains the Federal Grain Inspection Service counts (data/commodities/pace/<id>.json, loaded when the
 * page opens): the cumulative weekly inspections of the marketing year against the year before, the mean of the complete years before it and the USDA's
 * number for the year (the exports of the United States of the page's own history file), the gap of the last complete year, and the months in which
 * inspections are certified. The curves and the sentences are built by lib/pace.ts. The counts are inspections, not sales and not customs exports.
 */
import { useMemo } from 'preact/hooks';
import type { CommodityData, PaceFile } from '../types';
import { commodityMeta, loadHistory, loadOptional } from '../lib/data';
import { HUES } from '../lib/palette';
import {
  PACE_PAGES, calibration, dateText, dayText, monthBars, monthsText, monthsTitle, paceCurves, paceHeadline, paceRows, usdaLineLabel, usdaOf, MIN_WEEKS,
  type PaceCurves, type PaceRows, type UsdaSeries,
} from '../lib/pace';
import { FoldWait, Section, SourceLine } from './ui';
import { TimeChart, type TimeSeries } from './charts/TimeChart';
import { reportMonth } from './CropBalance';
import { useLoaded } from './views/shared';
import '../styles/pace.css';

const NOTE =
  'Weeks end on Thursday and count the certificates dated in the week, whatever the carrier (ship, rail, truck, barge, container) and the service type. The earlier years and the average are drawn at the same week number as this year, under this year\'s dates. Inspections are not sales and not customs exports.';
const MONTHS_NOTE = 'Derived by the atlas from the dates of the certificates; it is not a calendar of harvest or of loading.';
const COUNT_WORD = ['Zero', 'One', 'Two', 'Three', 'Four', 'Five'];

interface Loaded {
  usda: UsdaSeries | null;
  /** the years of the page's balance with the month of the USDA report that gives each one ("2026-11") */
  balance: { y: string; rel: string }[];
}

const one = (v: number) => v.toFixed(1);

/** `report` is the month of the USDA report that gives the newest year's number, "November 2026". */
function Chart({ id, c, report }: { id: string; c: PaceCurves; report: string | null }) {
  const x = useMemo(() => c.x.map((d) => Date.parse(`${d}T00:00:00Z`) / 1000), [c]);
  const series = useMemo(() => {
    const out: TimeSeries[] = [];
    if (c.week >= MIN_WEEKS) out.push({ label: c.y, values: c.thisYear, color: HUES.green });
    if (c.lastYear && c.prev) out.push({ label: c.prev, values: c.lastYear, color: HUES.grey, dash: [6, 3] });
    if (c.average) out.push({ label: `${COUNT_WORD[c.averageYears.length] ?? c.averageYears.length}-year average`, values: c.average, color: HUES.lavender, dash: [1.5, 3] });
    if (c.target != null) out.push({ label: usdaLineLabel(c.targetKind, report), values: c.x.map(() => c.target), color: HUES.amber, dash: [10, 3, 2, 3] });
    return out;
  }, [c, report]);
  if (!series.length) return null;
  const notes = useMemo(() => c.x.map((_, i) => `week ${i + 1}`), [c]);
  const grain = (commodityMeta(id)?.name ?? id).toLowerCase();
  const against = [c.prev, c.average ? 'the five-year average' : null].filter(Boolean).join(' and ');
  return (
    <TimeChart
      x={x}
      series={series}
      unit="Mt"
      height={170}
      zoom={false}
      foot={false}
      xFormat="date"
      readoutFormat={one}
      summary={false}
      table
      notes={notes}
      ariaLabel={`Cumulative US ${grain} export inspections by week, ${c.y}${against ? ` against ${against}` : ''}; the earlier years are drawn at the same week number`}
    />
  );
}

function Table({ rows, c }: { rows: PaceRows; c: PaceCurves }) {
  const heads: Record<string, string | undefined> = {
    this: `Inspected to week ${rows.week} of ${c.y}`,
    last: c.prev ? `Inspected to week ${rows.week} of ${c.prev}` : undefined,
    average: `Mean of the ${COUNT_WORD[c.averageYears.length]?.toLowerCase() ?? c.averageYears.length} complete marketing years before ${c.y}, to week ${rows.week}`,
  };
  const cell = (v: number | null, f: (v: number) => string) => (v == null ? '—' : f(v));
  return (
    <>
      <table class="pace-tab">
        <thead>
          <tr>
            <td />
            {rows.columns.map((k) => (
              <th scope="col" key={k.key} title={heads[k.key]}>
                {k.head}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">
              Inspected to week {rows.week} ({dayText(rows.date)}), Mt
            </th>
            {rows.columns.map((k) => (
              <td key={k.key} class="num">
                {cell(k.cum, one)}
              </td>
            ))}
          </tr>
          {rows.shares && (
            <tr>
              <th scope="row">Share of the USDA&apos;s number for the year, %</th>
              {rows.columns.map((k) => (
                <td key={k.key} class="num">
                  {cell(k.share, one)}
                </td>
              ))}
            </tr>
          )}
        </tbody>
      </table>
      {!rows.shares && <div class="muted small pace-nofig">no USDA figure for {c.y}</div>}
    </>
  );
}

function Months({ file }: { file: PaceFile }) {
  const months = file.months;
  const bars = monthBars(months);
  if (!months || !bars) return null;
  const top = Math.max(...bars.map((b) => b.v));
  return (
    <div class="pace-months">
      <div class="pace-months-t">{monthsTitle(months)}</div>
      <div class="pace-bars" role="img" aria-label={`${monthsTitle(months)}: ${monthsText(months)}`}>
        {bars.map((b) => (
          <div class="pace-bar" key={b.name} title={`${b.name}: ${one(b.v)}%`}>
            <span class="pace-bar-v num">{one(b.v)}</span>
            <span class="pace-bar-track">
              <span class="pace-bar-fill" style={{ height: `${top > 0 ? (100 * b.v) / top : 0}%` }} />
            </span>
            <span class="pace-bar-m">{b.name.slice(0, 1)}</span>
          </div>
        ))}
      </div>
      <div class="muted small pace-note">Share of the year&apos;s inspections, in %. {MONTHS_NOTE}</div>
    </div>
  );
}

/** The block of one commodity page: nothing for a page that has no pace file. */
export function PaceBlock({ id }: { id: string }) {
  const file = useLoaded<PaceFile>(() => (PACE_PAGES.has(id) ? loadOptional<PaceFile>(`commodities/pace/${id}.json`) : Promise.resolve(null)), [id]);
  const ctx = useLoaded<Loaded>(
    () =>
      PACE_PAGES.has(id)
        ? Promise.all([loadHistory(id), loadOptional<CommodityData>(`commodities/${id}.json`)]).then(([hist, data]) => ({ usda: usdaOf(hist), balance: data?.balance?.years ?? [] }))
        : Promise.resolve(null),
    [id],
  );
  const view = useMemo(() => {
    if (!file || !ctx || !file.my.length) return null;
    const c = paceCurves(file, ctx.usda);
    if (!c) return null;
    const report = reportMonth(ctx.balance.find((y) => y.y === c.y)?.rel);
    return { c, rows: paceRows(file, ctx.usda), cal: calibration(file, ctx.usda), headline: paceHeadline(file, ctx.usda), report };
  }, [file, ctx]);
  if (PACE_PAGES.has(id) && (file === undefined || ctx === undefined)) return <FoldWait wrapped={1} />;
  if (!file || !ctx || !view) return null;
  const { c, rows, cal, headline, report } = view;
  const wait = c.week < MIN_WEEKS;
  return (
    <Section fold latest title="US export inspections" aside={<span class="year-tag pace-head">{headline}</span>}>
      {wait && <div class="pace-wait">{c.y}: first inspections not yet reported</div>}
      <Chart id={id} c={c} report={report} />
      {rows && <Table rows={rows} c={c} />}
      {cal && <div class="pace-cal">{cal.text}</div>}
      <div class="muted small pace-note">{NOTE}</div>
      <Months file={file} />
      <SourceLine s="usda-fgis" y={c.y} n={`weeks to ${dateText(file.through)}, inspections by certificate, week ending Thursday`} />
      {c.target != null && (
        <SourceLine s="usda-psd" y={`${c.y}${c.targetKind ? ` ${c.targetKind}` : ''}${report ? `, USDA report of ${report}` : ''}`} n="exports of the United States by marketing year, the USDA's latest figure for each year" />
      )}
    </Section>
  );
}
