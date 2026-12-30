/**
 * "Latest months" of a lane page: what the reporting country of one end of the lane declared, month by month, to its latest month
 * (data/freight/lanes-monthly/<group>.json, one file per group, loaded when the group has one). A reading by reporter: it is shown
 * beside the yearly CEPII BACI flow of the lane and never added to it, compared with it or printed as a share of it. Nothing is drawn
 * for a lane with no series or with fewer than three months of figures. The commodity page has the same reading for the bloc as a whole: a folded
 * table of the bloc's largest partners (CommodityMonthly).
 */
import { useMemo, useState } from 'preact/hooks';
import type { CaveatsFile, Lane, LaneFile, LanesMonthlyFile, LanesMonthlyIndex, MonthlyReporter, MonthlySeries } from '../types';
import { caveatFor, pairSaid } from '../lib/caveats';
import { commodityMeta, countryName, isCountry, load, loadOptional, sources } from '../lib/data';
import { FAMILY_COLOR, fmtFlow, sig2 } from '../lib/format';
import { GROUP_LABEL, LANE_GROUPS } from '../lib/laneGroups';
import { lowerName } from '../lib/prices';
import {
  ESTIMATE,
  EXPORT_DASH,
  MONTHLY_DEFINITION,
  ROWS_SHOWN,
  arrangeReadings,
  asMonthlyFile,
  bandFootnote,
  baseHead,
  baseLine,
  baseYear,
  blocReporters,
  changeTitle,
  chartSpan,
  comtradeCredit,
  coverRule,
  coverText,
  coverTitle,
  declaredBase,
  declaredBy,
  disclaimerFor,
  enough,
  estimatedWeights,
  foreignLine,
  gapRanges,
  gapText,
  volumeLine,
  volumeTitle,
  inUnit,
  last12,
  lastLine,
  laneSeries,
  leadOf,
  monthAt,
  monthCount,
  monthCountShort,
  monthLabel,
  monthNotes,
  monthNumber,
  noneText,
  nullGaps,
  partnerRows,
  reporterLabel,
  shownGroups,
  signedPct,
  sourceNote,
  staleText,
  sumTitle,
  twoNote,
  windowChange,
  xLine,
  type PartnerRow,
} from '../lib/monthlyTrade';
import { select } from '../lib/store';
import { FoldWait, Section, SourceLine, SourcesLine, TrendLine } from './ui';
import { useLoaded } from './views/shared';
import { TimeChart } from './charts/TimeChart';
import '../styles/monthly-trade.css';

const FOLDER = 'freight/lanes-monthly';

/** What a page prints where the block would be when a group file that the index lists cannot be loaded. */
const NOT_LOADED = 'The latest months could not be loaded.';

/**
 * The file of a group that the index lists: null when its request fails, answers an error status or answers something that is not a monthly file (a group
 * with no file is told apart by the index, which is never asked about it here). `loadOptional` returns null for a failure and for a missing file alike.
 */
function loadGroup(group: string): Promise<LanesMonthlyFile | null> {
  return load<unknown>(`${FOLDER}/${group}.json`).then(asMonthlyFile, () => null);
}

/**
 * The status region of a block that can fail to load: in the page, empty, from the first render (a region that arrives with its text is announced
 * unreliably), and holding the sentence once a listed group's file has failed. An index that cannot be loaded prints nothing: the page cannot tell which groups have a file.
 */
function NotLoaded({ failed }: { failed: boolean }) {
  return <div role="status" class={failed ? 'pd-msg mt-failed' : undefined}>{failed ? NOT_LOADED : null}</div>;
}

/** The count a row of the table prints under a sum of fewer than twelve months ("7 of 12"); the word "months" is read aloud only, the column's header says what the twelve are. */
function Count({ n }: { n: number }) {
  return (
    <small>
      {monthCountShort(n)}
      <span class="sr-only"> months</span>
    </small>
  );
}

/** One figure of the strip with its label above and a line under it; `none` takes the place of a missing figure. */
function Cell(props: { label: string; value: string | null; sub: string; title?: string; none?: string }) {
  return (
    <div class="mt-cell" title={props.title}>
      <span class="mt-k">{props.label}</span>
      {props.value == null ? <span class="mt-v mt-none">{props.none ?? 'no figure'}</span> : <span class="mt-v">{props.value}</span>}
      <small>{props.sub}</small>
    </div>
  );
}

const COMTRADE = 'comtrade-monthly';

/**
 * The source line of UN Comtrade's figures: its own words first ("Source: UN Comtrade."), then the name of the dataset, the month the reading reaches
 * and the note. The link is the registry's address for the source.
 */
function ComtradeLine(props: { rep: MonthlyReporter; y: string; n: string }) {
  const src = sources.value[props.rep.s];
  const credit = comtradeCredit(src?.name);
  const lead = 'UN Comtrade';
  return (
    <div class="src-line" data-src={props.rep.s} data-y={props.y}>
      Source:{' '}
      {src ? (
        <a href={src.url} target="_blank" rel="noopener">
          {lead}
        </a>
      ) : (
        lead
      )}
      {credit.slice(lead.length)} · {props.y} · {props.n}
    </div>
  );
}

/** The source line of a reading: the reporter's source, and for a volume converted by the atlas the atlas and the reporter's source together. */
function Src(props: { rep: MonthlyReporter; y: string; n: string }) {
  const { rep } = props;
  if (rep.s === COMTRADE) return <ComtradeLine rep={rep} y={props.y} n={props.n} />;
  return rep.est ? <SourcesLine items={[{ s: 'atlas', y: props.y }, { s: rep.s, y: props.y }]} n={props.n} /> : <SourceLine s={rep.s} y={props.y} n={props.n} />;
}

/** The note of the source line: the group, the flow, and what the atlas did to the figures. */
function srcNote(label: string, rep: MonthlyReporter, flow: 'M' | 'X', unit: string, stale: string): string {
  return sourceNote(label, rep, flow, unit, stale, rep.name ?? countryName(rep.r));
}

/**
 * The sentence on the goods of foreign origin that the United States' exports leave out (the year's two totals of the reporter), under the figures of such a
 * reporter; nothing where the reporter has no such totals. `who` names the reporter where the block holds the readings of two countries.
 */
function Foreign(props: { m: LanesMonthlyFile; rep: MonthlyReporter; label: string; who?: string }) {
  const { m, rep, who } = props;
  const text = foreignLine(lowerName(props.label), m.base, rep.foreign, m.unit, !!rep.est, fmtFlow);
  return text ? <div class="mt-note mt-foreign muted small">{who ? `${declaredBy(who)}: ` : ''}{text}</div> : null;
}

/**
 * The strip of a reporter's sums (the last twelve months, the base year of the same source, the change), then the line of the weights that UN Comtrade
 * estimated where the series has them and the line of the ratio to the yearly flow where the series has one. A sum is of the months that have a figure.
 */
function Sums(props: { m: LanesMonthlyFile; s: MonthlySeries; rep: MonthlyReporter; file: LaneFile; said?: string }) {
  const { m, s, rep, file, said } = props;
  const unit = m.unit;
  const name = countryName(rep.r);
  const est = !!rep.est;
  const fig = (kt: number) => `${fmtFlow(inUnit(kt, unit), unit, est)} ${unit}`;
  const last = last12(s.v, m.from, rep.to);
  // the base year is the lane file's own: a monthly file not rebuilt after the yearly flows moved prints the last twelve months alone
  const same = m.base === file.y;
  const base = baseYear(s, m.from, m.base);
  const staleIn12 = last.n > 0 ? staleText(rep.stale, (mo) => monthNumber(mo) >= monthNumber(last.first) && monthNumber(mo) <= monthNumber(last.last)) : '';
  const calc = `Atlas calc: sum of the monthly figures of ${name}${est ? `. ${volumeTitle(rep.how)}` : ''}`;
  const lastTitle = sumTitle(last, lastLine(last), last.sum == null ? '' : fig(last.sum), name, `the 12 months to ${monthLabel(rep.to)}`, calc, est);
  const baseTitle = sumTitle(base, baseLine(base, m.base), base.sum == null ? '' : fig(base.sum), name, `the 12 months of ${m.base}`, calc, est);
  const change = windowChange(last, base);
  const weights = estimatedWeights(s.e12, same ? s.eb : undefined, m.base);
  return (
    <>
      <div class="mt-strip">
        <Cell label="Last 12 months" value={last.sum == null ? null : fig(last.sum)} none={noneText(est)} sub={lastLine(last, est)} title={`${lastTitle}${staleIn12 ? `. ${staleIn12}` : ''}`} />
        {same && (
          <>
            <Cell label={`${m.base}, same source`} value={base.sum == null ? null : fig(base.sum)} none={noneText(est)} sub={baseLine(base, m.base, est)} title={baseTitle} />
            <Cell label="Change" value={change != null ? signedPct(change, est) : null} sub={`last 12 months against ${m.base}`} title={changeTitle(last, base, String(m.base), name, est)} />
          </>
        )}
      </div>
      {weights && <div class="mt-weights muted small">{weights}</div>}
      {same && s.x != null && s.xk != null && <div class="mt-x muted small">{xLine(m.base, name, s.x, est, `${fmtFlow(inUnit(s.xk, unit), unit)} ${unit}`, said)}</div>}
    </>
  );
}

/** The reporter and what it declared, its chart, the strip of sums, the note, the source line and the disclaimer. */
function MonthlyOne(props: { m: LanesMonthlyFile; s: MonthlySeries; rep: MonthlyReporter; lane: Lane; file: LaneFile; color?: string; said?: string }) {
  const { m, s, rep, lane, file } = props;
  const unit = m.unit;
  const name = countryName(rep.r);
  const partner = countryName(s.p);
  // the reporter's own first month: the file's, or later where its reading starts after it (the values before are null and are not drawn)
  const lead = leadOf(m, rep);
  const span = monthNumber(rep.to) - monthNumber(m.from) + 1 - lead;
  // the chart runs to the reporter's own last month: a month the series does not reach has no figure, and is drawn as a gap
  const x = useMemo(() => Array.from({ length: span }, (_, i) => Date.UTC(Number(m.from.slice(0, 4)), Number(m.from.slice(5)) - 1 + lead + i, 1) / 1000), [m.from, span, lead]);
  const series = useMemo(
    () => [{ label: s.f === 'M' ? 'Imports' : 'Exports', values: Array.from({ length: span }, (_, i) => (typeof s.v[lead + i] === 'number' ? inUnit(s.v[lead + i] as number, unit) : null)), color: props.color ?? FAMILY_COLOR.freight }],
    [s, span, unit, props.color, lead],
  );
  // a volume converted to tonnes by the atlas: two significant digits, named under each figure and in the readout of the chart
  const est = !!rep.est;
  const without = gapText(gapRanges(s.v, m.from, rep.to, span), est);
  const notes = useMemo(() => monthNotes([{ est, v: s.v, first: lead, last: lead + span - 1 }], lead, span), [s, est, lead, span]);
  const group = file.label ?? commodityMeta(lane.k)?.name ?? file.group;
  const stale = staleText(rep.stale);
  const disclaimer = disclaimerFor(rep.s);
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
      <TimeChart
        x={x}
        series={series}
        unit={unit}
        bars
        xFormat="month"
        height={110}
        zoom={false}
        foot={false}
        {...(est ? { estimated: x.map(() => true) } : {})}
        readoutFormat={(v) => fmtFlow(v, unit, est)}
        ariaLabel={`Monthly ${est ? 'volume converted to tonnes' : 'net mass'} declared by ${name}, ${unit}`}
        table
        notes={notes}
      />
      {without && <div class="mt-gaps muted small">{without}</div>}
      <Sums m={m} s={s} rep={rep} file={file} said={props.said} />
      {!est && (
        <div class="mt-note muted small">
          Customs statistics of one country, in net mass and all modes of transport. Not reconciled with the other side's declaration and not added to the CEPII BACI figure of {lane.flow.y}.
        </div>
      )}
      {est && (
        <div class="mt-note muted small">
          {volumeLine(rep.how)} Customs statistics of one country, all modes of transport. Not reconciled with the other side's declaration and not added to the CEPII BACI figure of {lane.flow.y}.
        </div>
      )}
      <Foreign m={m} rep={rep} label={group} />
      <Src rep={rep} y={`monthly, to ${monthLabel(rep.to)}`} n={srcNote(group, rep, s.f, unit, stale)} />
      {disclaimer && <div class="mt-disclaimer muted small">{disclaimer}</div>}
    </div>
  );
}

type Reading = { s: MonthlySeries; rep: MonthlyReporter };

/** One reporter of a lane that two countries declare: what it declared, its strip of sums, the line of its base year if the pair lies outside the band, its gaps. */
function ReadingRow(props: { m: LanesMonthlyFile; r: Reading; file: LaneFile; said?: string }) {
  const { m, r, file } = props;
  const { s, rep } = r;
  const name = countryName(rep.r);
  const partner = countryName(s.p);
  const lead = leadOf(m, rep);
  const span = monthNumber(rep.to) - monthNumber(m.from) + 1 - lead;
  const without = gapText(gapRanges(s.v, m.from, rep.to, span), !!rep.est, name);
  const open = () => select({ kind: 'country', id: rep.r });
  const who = isCountry(rep.r) ? (
    <button class="mt-name" onClick={open}>
      {name}
    </button>
  ) : (
    <span>{name}</span>
  );
  return (
    <div class="mt-row-reporter">
      <div class="mt-line muted small">
        {s.f === 'M' ? 'Imports of ' : 'Exports of '}
        {who}
        {` ${s.f === 'M' ? 'from' : 'to'} ${partner}, as ${name} declares them`}
      </div>
      <Sums m={m} s={s} rep={rep} file={file} said={props.said} />
      {without && <div class="mt-gaps muted small">{without}</div>}
    </div>
  );
}

/**
 * A lane that two countries declare (the importer and the exporter): one chart with a line for each, the first solid and the second dashed so that they
 * are told apart without colour, one readout, a row of sums for each reporter, one note, and a source line for each. Never averaged or added.
 */
function MonthlyTwo(props: { m: LanesMonthlyFile; rows: Reading[]; lane: Lane; file: LaneFile; color?: string; said?: string }) {
  const { m, rows, lane, file } = props;
  const unit = m.unit;
  const { lead, span } = chartSpan(m, rows.map((r) => r.rep));
  const x = useMemo(() => Array.from({ length: span }, (_, i) => Date.UTC(Number(m.from.slice(0, 4)), Number(m.from.slice(5)) - 1 + lead + i, 1) / 1000), [m.from, span, lead]);
  const series = useMemo(
    () =>
      rows.map(({ s, rep }, k) => {
        // the readout of a chart prints a figure as it is plotted: a converted volume is plotted to two significant digits and its line is named
        const values = Array.from({ length: span }, (_, i) => (typeof s.v[lead + i] === 'number' ? (rep.est ? sig2(inUnit(s.v[lead + i] as number, unit)) : inUnit(s.v[lead + i] as number, unit)) : null));
        const gaps = nullGaps(values, x);
        return { label: rep.est ? [declaredBy(countryName(rep.r)), ESTIMATE].join(', ') : declaredBy(countryName(rep.r)), values, color: props.color ?? FAMILY_COLOR.freight, ...(k > 0 ? { dash: EXPORT_DASH } : {}), ...(gaps.length ? { gaps } : {}) };
      }),
    [rows, span, unit, props.color, lead, x],
  );
  const notes = useMemo(
    () => monthNotes(rows.map(({ s, rep }) => ({ who: countryName(rep.r), est: !!rep.est, v: s.v, first: leadOf(m, rep), last: monthNumber(rep.to) - monthNumber(m.from) })), lead, span),
    [rows, m, lead, span],
  );
  const group = file.label ?? commodityMeta(lane.k)?.name ?? file.group;
  const names = rows.map((r) => countryName(r.rep.r));
  const disclaimer = rows.map((r) => disclaimerFor(r.rep.s)).find(Boolean);
  return (
    <div class="mt-one mt-two">
      <TimeChart x={x} series={series} unit={unit} xFormat="month" height={110} zoom={false} foot={false} summaryEach table notes={notes} readoutFormat={(v) => fmtFlow(v, unit)} ariaLabel={`Monthly ${rows.some((r) => r.rep.est) ? 'figures' : 'net mass'} declared by ${names.join(' and by ')}, ${unit}`} />
      {rows.map((r) => (
        <ReadingRow key={`${r.s.r}${r.s.f}`} m={m} r={r} file={file} said={props.said} />
      ))}
      <div class="mt-note muted small">{twoNote(lane.flow.y, rows.some((r) => r.rep.est))}</div>
      {rows.filter((r) => r.rep.est).map((r) => (
        <div key={`${r.s.r}${r.s.f}`} class="mt-note muted small">
          {declaredBy(countryName(r.rep.r))}: {volumeLine(r.rep.how)}
        </div>
      ))}
      {rows.map((r) => (
        <Foreign key={`${r.s.r}${r.s.f}`} m={m} rep={r.rep} label={group} who={countryName(r.rep.r)} />
      ))}
      {rows.map(({ s, rep }) => (
        <Src key={`${s.r}${s.f}`} rep={rep} y={`monthly, to ${monthLabel(rep.to)}`} n={srcNote(group, rep, s.f, unit, staleText(rep.stale))} />
      ))}
      {disclaimer && <div class="mt-disclaimer muted small">{disclaimer}</div>}
    </div>
  );
}

/**
 * The block of a lane page; nothing at all (no placeholder) when the group has no monthly file or the lane has no series worth drawing. `said`: what the lane's
 * own warning says that its yearly figure probably is ("counted twice", "too high").
 */
export function LaneMonthly({ file, lane, color, said }: { file: LaneFile; lane: Lane; color?: string; said?: string }) {
  const group = file.group;
  const m = useLoaded<LanesMonthlyFile | 'failed'>(
    () => loadOptional<LanesMonthlyIndex>(`${FOLDER}/index.json`).then((ix) => (Array.isArray(ix?.groups) && ix.groups.includes(group) ? loadGroup(group).then((f) => f ?? 'failed') : null)),
    [group],
  );
  if (m === undefined || m === 'failed') return <NotLoaded failed={m === 'failed'} />;
  if (!m) return null;
  const rows = arrangeReadings(
    laneSeries(m, lane)
      .map((s) => ({ s, rep: m.reporters.find((r) => r.r === s.r && r.f === s.f) }))
      .filter((x): x is { s: MonthlySeries; rep: MonthlyReporter } => !!x.rep && enough(x.s.v)),
  );
  if (!rows.length) return null;
  return (
    <Section title="Latest months" latest>
      {rows.length === 2 && rows[0].s.f !== rows[1].s.f ? (
        <MonthlyTwo m={m} rows={rows} lane={lane} file={file} color={color} said={said} />
      ) : (
        rows.map(({ s, rep }) => <MonthlyOne key={`${s.r}${s.f}${s.p}`} m={m} s={s} rep={rep} lane={lane} file={file} color={color} said={said} />)
      )}
    </Section>
  );
}

// ---------------------------------------------------------------- the commodity page

/** How a group is named on the page: its lane file's label, else the product's name. */
function groupName(m: LanesMonthlyFile): string {
  return m.label && m.label !== m.group ? m.label : (GROUP_LABEL[m.group] ?? commodityMeta(m.group)?.name ?? m.group);
}

/** "Oct 2024 3.3 → Sep 2026 3.6 Mt": the first and the last month of the 24-month line that have a figure. */
function trendTitle(r: PartnerRow, unit: string, est = false): string {
  const at = r.trend.map((x, i) => (x == null ? -1 : i)).filter((i) => i >= 0);
  if (!at.length) return '';
  const one = (i: number) => `${monthLabel(monthAt(r.trendFrom, i))} ${fmtFlow(inUnit(r.trend[i] as number, unit), unit, est)}`;
  return `${one(at[0])} → ${one(at[at.length - 1])} ${unit}`;
}

/**
 * The largest partners of one bloc reporter: name, 24-month line, last twelve months, the base year as the reporter declared it, and the change. `caveats`: the warnings on the
 * yearly figures that the rows are compared with.
 */
function PartnerTable({ m, rep, label, color, caveats }: { m: LanesMonthlyFile; rep: MonthlyReporter; label: string; color?: string; caveats: CaveatsFile | null }) {
  const [all, setAll] = useState(false);
  const unit = m.unit;
  const rows = useMemo(() => partnerRows(m, rep), [m, rep]);
  const shown = all ? rows : rows.slice(0, ROWS_SHOWN);
  const who = rep.name ?? countryName(rep.r);
  const est = !!rep.est;
  const fig = (kt: number) => `${fmtFlow(inUnit(kt, unit), unit, est)} ${unit}`;
  const calc = `Atlas calc: sum of the monthly figures of ${who}${est ? `. ${volumeTitle(rep.how)}` : ''}`;
  const toLabel = monthLabel(rep.to);
  const staleIn12 = staleText(rep.stale, (mo) => monthNumber(mo) > monthNumber(rep.to) - 12 && monthNumber(mo) <= monthNumber(rep.to));
  const marked = shown.some((r) => r.e12 != null || r.eb != null);
  const compared = shown.filter((r) => r.x != null && r.xk != null);
  // what the warning of the pair says that its yearly figure probably is ("counted twice"), for the year of the comparison
  const said = (r: PartnerRow) => {
    const [o, d] = rep.f === 'M' ? [r.p, rep.r] : [rep.r, r.p];
    const entry = caveatFor(caveats, m.group, o, d)?.entry;
    return entry?.y === m.base ? pairSaid(entry, o, d) : undefined;
  };
  return (
    <>
      <div class="mt-table" role="table" aria-label={`${label}, ${reporterLabel(rep)}${est ? `, ${ESTIMATE}` : ''}`} style={{ '--bar-color': color }}>
        <div class="mt-row mt-head" role="row">
          <span role="columnheader">{rep.f === 'M' ? 'Origin' : 'Destination'}, {unit}</span>
          <span role="columnheader" aria-hidden="true">24 months</span>
          <span role="columnheader" title={`The 12 months to ${toLabel}`}>
            Last 12 months<span class="sr-only"> to {toLabel}</span>
          </span>
          <span role="columnheader" class="mt-c-base">{baseHead(m.base, est)}</span>
          <span role="columnheader">Change</span>
        </div>
        {shown.map((r) => {
          const name = countryName(r.p);
          const baseText = declaredBase(r.base, m.base, r.base.sum == null ? '' : fig(r.base.sum), who, est);
          const weights = estimatedWeights(r.e12, r.eb, m.base);
          const lastTitle = sumTitle(r.last, lastLine(r.last), r.last.sum == null ? '' : fig(r.last.sum), who, `the 12 months to ${toLabel}`, calc, est);
          // the comparison with the yearly flows: the series carries both of its figures or neither
          const compared = r.x != null && r.xk != null ? xLine(m.base, who, r.x, est, `${fmtFlow(inUnit(r.xk, unit), unit)} ${unit}`, said(r), '') : '';
          return (
            <div class="mt-row" role="row" key={`${r.p}`} title={`${name}: ${baseText}`}>
              <span role="cell" class="mt-pn">
                {isCountry(r.p) ? (
                  <button class="mt-pb" title={name} onClick={() => select({ kind: 'country', id: r.p })}>
                    {name}
                  </button>
                ) : (
                  <span title={name}>{name}</span>
                )}
                {weights && (
                  <span class="mt-mark" title={weights}>
                    <span aria-hidden="true">†</span>
                    <span class="sr-only">{weights}</span>
                  </span>
                )}
              </span>
              <span role="cell" aria-hidden="true">
                <TrendLine vals={r.trend} at={r.trend.length - 1} w={56} title={trendTitle(r, unit, est)} />
              </span>
              <span role="cell" class="mt-fig" title={`${lastTitle}${r.last.n > 0 && staleIn12 ? `. ${staleIn12}` : ''}`}>
                {r.last.sum != null ? (
                  fmtFlow(inUnit(r.last.sum, unit), unit, est)
                ) : (
                  <span class="mt-none">
                    {noneText(est)}
                    <span class="sr-only"> {monthCount(0)}</span>
                  </span>
                )}
                {r.last.n > 0 && r.last.n < 12 && <Count n={r.last.n} />}
              </span>
              <span role="cell" class="mt-fig mt-c-base" title={baseText}>
                <span>
                  {r.base.sum != null ? (
                    fmtFlow(inUnit(r.base.sum, unit), unit, est)
                  ) : (
                    <span class="mt-none">
                      {noneText(est)}
                      <span class="sr-only"> {monthCount(0)}</span>
                    </span>
                  )}
                  {compared && (
                    <span class="mt-mark" title={compared}>
                      <span aria-hidden="true">‡</span>
                      <span class="sr-only">{compared}</span>
                    </span>
                  )}
                </span>
                {r.base.n > 0 && r.base.n < 12 && <Count n={r.base.n} />}
              </span>
              <span role="cell" class="mt-pct" title={changeTitle(r.last, r.base, baseHead(m.base, est), who, est)}>
                {r.change != null ? (
                  <>
                    <span class="sr-only">against {baseHead(m.base, est)}: </span>
                    {signedPct(r.change, est)}
                  </>
                ) : (
                  <span class="mt-none">no figure</span>
                )}
              </span>
            </div>
          );
        })}
      </div>
      {marked && <div class="mt-note muted small">† UN Comtrade estimated part of the net weight of the partners marked.</div>}
      {compared.length > 0 && <div class="mt-note mt-note-band muted small">‡ {bandFootnote(compared.map((r) => ({ name: countryName(r.p), said: said(r) })))}</div>}
      {rows.length > ROWS_SHOWN && (
        // the table is 2px wider than its box on each side: the same offset aligns the button, which follows the table, with the table's edge
        <div class="lt-foot" style={{ marginTop: '10px', marginInline: '-2px' }}>
          <button class="act-btn" onClick={() => setAll(!all)} aria-expanded={all}>
            {all ? 'Show fewer' : `Show all (${rows.length})`}
          </button>
        </div>
      )}
    </>
  );
}

/**
 * One group of the page: its name, the chips of its reporters, the table of the chosen one, the share of the group that it covers and its source line. `said`:
 * a group above it prints the rule on what the tables cover.
 */
function GroupMonthly({ m, title, color, at, setAt, said, caveats }: { m: LanesMonthlyFile; title?: string; color?: string; at: number; setAt: (k: number) => void; said: boolean; caveats: CaveatsFile | null }) {
  const reps = useMemo(() => blocReporters(m), [m]);
  if (!reps.length) return null;
  const rep = reps[Math.min(at, reps.length - 1)];
  const name = groupName(m);
  const cover = rep.cover as NonNullable<MonthlyReporter['cover']>;
  return (
    <div class="mt-group">
      {title && <div class="mt-sub">{title}</div>}
      {reps.length > 1 && (
        <div class="chips mt-chips" role="group" aria-label="Reporter">
          {reps.map((x, k) => (
            <button class="chip" key={`${x.r}${x.f}`} aria-pressed={k === at} onClick={() => setAt(k)}>
              {reporterLabel(x)}
            </button>
          ))}
        </div>
      )}
      <PartnerTable key={`${rep.r}${rep.f}`} m={m} rep={rep} label={name} color={color} caveats={caveats} />
      {rep.est && <div class="mt-note muted small">{volumeLine(rep.how)}</div>}
      <div class="mt-note muted small" title={coverTitle({ ...rep, cover }, lowerName(name), m.unit)}>
        {coverText({ ...rep, cover }, lowerName(name), m.unit, said)}
      </div>
      <Foreign m={m} rep={rep} label={name} />
      <Src rep={rep} y={`monthly, to ${monthLabel(rep.to)}`} n={srcNote(name, rep, rep.f, m.unit, staleText(rep.stale))} />
    </div>
  );
}

/**
 * The folded table of a commodity page: the largest partners of the bloc as the bloc's members declared them, for each customs group of the page that has
 * a monthly file. Nothing at all (no request for a group file) for a page whose groups have none: the empty status region and the place of the block's
 * line are in the page only while the index and the files load, and the region stays after that only to hold the sentence of a file that failed. The
 * chips are component state. `caveats`: the warnings on the yearly flows (data/freight/caveats.json), which the page loads where one of its tables needs them.
 */
export function CommodityMonthly({ id, color, caveats }: { id: string; color?: string; caveats: CaveatsFile | null }) {
  const groups = LANE_GROUPS[id];
  // the reporter chosen in each group: component state, nothing stored
  const [chosen, setChosen] = useState<Record<string, number>>({});
  const got = useLoaded<{ files: LanesMonthlyFile[]; failed: boolean }>(
    () =>
      groups?.length
        ? loadOptional<LanesMonthlyIndex>(`${FOLDER}/index.json`).then((ix) =>
            Promise.all(shownGroups(ix, groups).map(loadGroup)).then((r) => ({ files: r.filter((x): x is LanesMonthlyFile => !!x), failed: r.some((x) => !x) })),
          )
        : Promise.resolve({ files: [], failed: false }),
    [id],
  );
  if (!groups?.length) return null;
  const files = got?.files ?? [];
  const status = <NotLoaded failed={!!got?.failed} />;
  // with nothing to show: the region and the place of the block's line while the load runs, the region when a listed file failed, and nothing once the load
  // has ended without a failure
  const bare = !got ? <>{status}<FoldWait /></> : got.failed ? status : null;
  if (!files.length) return bare;
  const page = commodityMeta(id)?.name;
  // the group's name is a sub-title when the page has several groups, or when the group is not the page's own commodity (coal on the thermal coal page)
  const titled = (m: LanesMonthlyFile) => files.length > 1 || groupName(m).toLowerCase() !== page?.toLowerCase();
  const groupsShown = files.filter((m) => blocReporters(m).length > 0);
  if (!groupsShown.length) return bare;
  const reporters = groupsShown.map((m) => { const r = blocReporters(m); return r[Math.min(chosen[m.group] ?? 0, r.length - 1)]; });
  // what the chosen reporters' terms ask to print under their figures, once
  const disclaimer = reporters.map((r) => disclaimerFor(r.s)).find(Boolean);
  // the rule on what the tables cover, once under the first table that has it
  const rules = reporters.map(coverRule);
  return (
    <>
      {status}
      <Section fold latest title="Latest months, as declared">
        <div class="mt-define muted small">{MONTHLY_DEFINITION}</div>
        {groupsShown.map((m, i) => (
          <GroupMonthly key={m.group} m={m} title={titled(m) ? groupName(m) : undefined} color={color} at={chosen[m.group] ?? 0} setAt={(k) => setChosen({ ...chosen, [m.group]: k })} said={rules.indexOf(rules[i]) < i} caveats={caveats} />
        ))}
        {disclaimer && <div class="mt-disclaimer muted small">{disclaimer}</div>}
      </Section>
    </>
  );
}
