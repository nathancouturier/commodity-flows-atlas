/**
 * "Latest months" of a lane page: what the reporting country of one end of the lane declared, month by month, to its latest month
 * (data/freight/lanes-monthly/<group>.json, one file per group, loaded when the group has one). A reading by reporter: it is shown
 * beside the yearly CEPII BACI flow of the lane and never added to it, compared with it or printed as a share of it. Nothing is drawn
 * for a lane with no series or with fewer than three months of figures.
 */
import { useMemo } from 'preact/hooks';
import type { Lane, LaneFile, LanesMonthlyFile, LanesMonthlyIndex, MonthlyReporter, MonthlySeries } from '../types';
import { commodityMeta, countryName, isCountry, loadOptional } from '../lib/data';
import { FAMILY_COLOR, fmtFlow } from '../lib/format';
import { MONTHLY_DISCLAIMER, baseSum, changePct, enough, inUnit, last12, laneSeries, monthLabel, monthNumber, monthsWithout, readText, signedPct, xLine } from '../lib/monthlyTrade';
import { select } from '../lib/store';
import { Section, SourceLine } from './ui';
import { useLoaded } from './views/shared';
import { TimeChart } from './charts/TimeChart';
import '../styles/monthly-trade.css';

const FOLDER = 'freight/lanes-monthly';

/** One figure of the strip with its label above and a line under it; `none` takes the place of a missing figure. */
function Cell(props: { label: string; value: string | null; sub: string; title?: string }) {
  return (
    <div class="mt-cell" title={props.title}>
      <span class="mt-k">{props.label}</span>
      {props.value == null ? <span class="mt-v mt-none">no figure</span> : <span class="mt-v">{props.value}</span>}
      <small>{props.sub}</small>
    </div>
  );
}

/** How many of the twelve months from index `at` have a figure. */
const figures = (v: (number | null)[], at: number) => {
  let n = 0;
  for (let i = at; i < at + 12; i++) if (typeof v[i] === 'number') n++;
  return n;
};

/** The reporter and what it declared, its chart, the strip of sums, the note, the source line and the disclaimer. */
function MonthlyOne(props: { m: LanesMonthlyFile; s: MonthlySeries; rep: MonthlyReporter; lane: Lane; file: LaneFile; color?: string }) {
  const { m, s, rep, lane, file } = props;
  const unit = m.unit;
  const name = countryName(rep.r);
  const partner = countryName(s.p);
  const span = monthNumber(rep.to) - monthNumber(m.from) + 1;
  // the chart runs to the reporter's own last month: a month the series does not reach has no figure, and is drawn as a gap
  const x = useMemo(() => Array.from({ length: span }, (_, i) => Date.UTC(Number(m.from.slice(0, 4)), Number(m.from.slice(5)) - 1 + i, 1) / 1000), [m.from, span]);
  const series = useMemo(
    () => [{ label: s.f === 'M' ? 'Imports' : 'Exports', values: Array.from({ length: span }, (_, i) => (typeof s.v[i] === 'number' ? inUnit(s.v[i] as number, unit) : null)), color: props.color ?? FAMILY_COLOR.freight }],
    [s, span, unit, props.color],
  );
  const fig = (kt: number) => `${fmtFlow(inUnit(kt, unit), unit)} ${unit}`;
  const l12 = last12(s.v, m.from, rep.to);
  const atBase = monthNumber(`${m.base}-01`) - monthNumber(m.from);
  // the base year is the lane file's own: a monthly file not rebuilt after the yearly flows moved prints the last twelve months alone
  const same = m.base === file.y;
  const base = same ? baseSum(s.v, m.from, m.base) : null;
  const change = l12 && base != null ? changePct(l12.sum, base) : null;
  const without = monthsWithout(s.v, m.from, rep.to, span);
  const calc = `Atlas calc: sum of the monthly figures of ${name}`;
  const open = () => select({ kind: 'country', id: rep.r });
  const who = isCountry(rep.r) ? (
    <button class="mt-name" onClick={open}>
      {name}
    </button>
  ) : (
    <span>{name}</span>
  );
  return (
    <div class="mt-one">
      <div class="mt-line muted small">
        {s.f === 'M' ? 'Imports of ' : 'Exports of '}
        {who}
        {` ${s.f === 'M' ? 'from' : 'to'} ${partner}, as ${name} declares them`}
      </div>
      <TimeChart x={x} series={series} unit={unit} bars xFormat="month" height={110} zoom={false} foot={false} readoutFormat={(v) => fmtFlow(v, unit)} ariaLabel={`Monthly net mass declared by ${name}, ${unit}`} />
      {without.length > 0 && <div class="mt-gaps muted small">No figure: {without.join(', ')}</div>}
      <div class="mt-strip">
        <Cell
          label="Last 12 months"
          value={l12 ? fig(l12.sum) : null}
          sub={l12 ? `${monthLabel(l12.first)} to ${monthLabel(l12.last)}` : `${figures(s.v, span - 12)} of 12 months`}
          title={l12 ? `${fig(l12.sum)}, ${monthLabel(l12.first)} to ${monthLabel(l12.last)}. ${calc}` : `${name} gives a figure for ${figures(s.v, span - 12)} of the 12 months to ${monthLabel(rep.to)}, so no sum is shown`}
        />
        {same && (
          <>
            <Cell
              label={`${m.base}, same source`}
              value={base != null ? fig(base) : null}
              sub={base != null ? `Jan to Dec ${m.base}` : `${atBase >= 0 ? figures(s.v, atBase) : 0} of 12 months`}
              title={base != null ? `${fig(base)}, Jan to Dec ${m.base}. ${calc}` : `${name} gives a figure for ${atBase >= 0 ? figures(s.v, atBase) : 0} of the 12 months of ${m.base}, so no sum is shown`}
            />
            <Cell
              label="Change"
              value={change != null ? signedPct(change) : null}
              sub={`last 12 months against ${m.base}`}
              title={`Atlas calc: the last 12 months against ${m.base}, both sums of the monthly figures of ${name}`}
            />
          </>
        )}
      </div>
      {same && s.x != null && <div class="mt-x muted small">{xLine(m.base, name, s.x)}</div>}
      <div class="mt-note muted small">
        Customs statistics of one country, in net mass and all modes of transport. Not reconciled with the other side's declaration and not added to the CEPII BACI figure of {lane.flow.y}.
      </div>
      <SourceLine
        s={rep.s}
        y={`monthly, to ${monthLabel(rep.to)}`}
        n={[`${file.label ?? commodityMeta(lane.k)?.name ?? file.group}, ${s.f === 'M' ? 'imports by country of origin' : 'exports by country of destination'}; converted to ${unit} and summed by the atlas`, readText(rep.read)].filter(Boolean).join('; ')}
      />
      <div class="mt-disclaimer muted small">{MONTHLY_DISCLAIMER}</div>
    </div>
  );
}

/** The block of a lane page; nothing at all (no placeholder) when the group has no monthly file or the lane has no series worth drawing. */
export function LaneMonthly({ file, lane, color }: { file: LaneFile; lane: Lane; color?: string }) {
  const group = file.group;
  const m = useLoaded<LanesMonthlyFile>(
    () => loadOptional<LanesMonthlyIndex>(`${FOLDER}/index.json`).then((ix) => (ix?.groups.includes(group) ? loadOptional<LanesMonthlyFile>(`${FOLDER}/${group}.json`) : null)),
    [group],
  );
  if (!m) return null;
  const rows = laneSeries(m, lane)
    .map((s) => ({ s, rep: m.reporters.find((r) => r.r === s.r && r.f === s.f) }))
    .filter((x): x is { s: MonthlySeries; rep: MonthlyReporter } => !!x.rep && enough(x.s.v));
  if (!rows.length) return null;
  return (
    <Section title="Latest months" latest>
      {rows.map(({ s, rep }) => (
        <MonthlyOne key={`${s.r}${s.f}${s.p}`} m={m} s={s} rep={rep} lane={lane} file={file} color={color} />
      ))}
    </Section>
  );
}
