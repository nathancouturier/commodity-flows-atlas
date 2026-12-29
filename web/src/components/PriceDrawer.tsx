/**
 * Price explorer: a bottom drawer with a searchable series picker (up to 3 series; a second axis for two
 * units, an index beyond that), a zoomable time chart, a date lookup ("1986", "Q3 2008", "Mar 2008",
 * "14 Mar 2008"), key stats for the visible window and toggleable, clickable freight-event markers.
 * Every number carries its date and source.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'preact/hooks';
import { signal } from '@preact/signals';
import { commodity, priceDrawer, priceSeries, priceView, select } from '../lib/store';
import { commodityMeta, load, sourceLabel, sources } from '../lib/data';
import { withoutCredit } from '../lib/credit';
import { focusIdle, focusWhenVisible, keyboardActivated, takePageFocus } from '../lib/pageFocus';
import { holdsOwnEscape, restoreFocus } from '../lib/focusOpeners';
import { canPlay, playOnce } from '../lib/playOnce';
import { PRICE_LINE_MS, countText, lineShare, priceAtShare } from '../lib/priceLine';
import { canLog } from '../lib/logAxis';
import { priceChartName } from '../lib/chartText';
import { FAMILY_COLOR, TOUCH } from '../lib/format';
import { AVERAGE_DASH, EVENT_COLOR, HUES, INK, PRICE_PALETTE as PALETTE, UI } from '../lib/palette';
import { termsNotConfirmed } from '../lib/csv';
import { downloadPrices, offeredPrices, priceSources } from '../lib/pricesCsv';
import { altsOf, convLabel, convLine, convertCurrency, convertUnit, convTitle, currencyEligible, firstRateMonth, fxClosingLine, monthLabel, rateNote, type RatesFile, type UnitsFile } from '../lib/priceUnits';
import { AVG_DEFINITION, AVG_LABEL, AVG_NOT_ANNUAL, SEASON_LABEL, SEASON_NOT_ANNUAL, SEASON_NOT_DEVIATION, VOL_LABEL, VOL_TITLE, VOL_UNIT, averageOf, fmtVolatility, volatilityOf } from '../lib/priceAnalysis';
import { baseIndexes, baseNote as baseNoteOf, baseValues } from '../lib/priceBase';
import { lateLine, priceWords } from '../lib/priceWords';
import { footLine } from '../lib/priceFoot';
import { fmtDate } from '../lib/status';
import { CsvAction } from './CsvAction';
import { loadEvents } from '../lib/freight';
import { eventShownForAny, useAlertEvents } from '../lib/events';
import {
  DAY_S,
  FREQ_WORD,
  GROUP_LABEL,
  GROUP_ORDER,
  PRICE_COVERAGE_NOTE,
  annualRun,
  annualWord,
  closePrices,
  defaultSeriesIds,
  findMeta,
  fmtObsDate,
  fmtPct,
  groupOf,
  inEstimate,
  isAnnualSeries,
  isLate,
  monthlyFrom,
  periodStats,
  fmtSeriesValue,
  loadPriceIndex,
  loadSeries,
  lookupEnd,
  lowerBound,
  lowerName,
  mergeSeries,
  obsEnd,
  observationAt,
  parseLookup,
  priceIndex,
  seriesBounds,
  seriesCovering,
  seriesForCommodity,
  spreadMetas,
  type LoadedSeries,
  type ParsedDate,
  type PriceGroup,
  type PriceMeta,
} from '../lib/prices';
import { TimeChart, fmtTime, parseDate, parseEnd, type TimeMarker, type TimeSeries } from './charts/TimeChart';
import { PriceBoard, PriceStatusLine } from './PriceBoard';
import { PricePop } from './PricePop';
import { PriceCurrency, PriceUnitRows, type UnitRow } from './PriceUnits';
import { CloseIcon } from './ui';
import type { FreightEvent } from '../types';
import '../styles/drawers.css';
import { seriesCovers } from '../lib/priceWindow';

const MAX_SERIES = 3;
const RANGES = [
  { label: '1M', seconds: 30 * DAY_S, dailyOnly: true },
  { label: '1Y', seconds: 365.25 * DAY_S },
  { label: '5Y', seconds: 5 * 365.25 * DAY_S },
  { label: '20Y', seconds: 20 * 365.25 * DAY_S },
  { label: 'All', seconds: null as number | null },
];
const SPREAD_GROUP = 'Spreads and ratios';
/** A series listed in the picker: a few words of its basis, the rest is in the side column. */
const shortBasis = (b: string): string => (b.length > 110 ? b.slice(0, 107).replace(/[\s,;(]+\S*$/, '') + '…' : b);
/** A deviation from a trend or an average (two freight indicators) crosses zero: it has no base to index on. */
const isDeviation = (m: PriceMeta): boolean => /deviation/i.test(m.unit);

interface Lookup {
  query: string;
  parsed: ParsedDate;
}
interface Win {
  min: number;
  max: number;
}

function pickColors(list: PriceMeta[]): string[] {
  const used = new Set<string>();
  return list.map((m) => {
    const fam = groupOf(m);
    const pref = fam !== 'index' ? FAMILY_COLOR[fam] : undefined;
    const c = pref && !used.has(pref) && PALETTE.includes(pref) ? pref : PALETTE.find((p) => !used.has(p)) ?? PALETTE[0];
    used.add(c);
    return c;
  });
}

const EVENT_KINDS = Object.keys(EVENT_COLOR) as FreightEvent['kind'][];
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const WEEKDAY = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

/** "2022-02-24" -> "24 Feb 2022", "2020-10" -> "Oct 2020". */
function eventDate(s: string): string {
  const [y, m, d] = s.split('-');
  return m ? `${d ? `${Number(d)} ` : ''}${MON[Number(m) - 1]} ${y}` : y;
}

/** Start of the last day of the period a lookup names. */
function endOfPeriod(p: ParsedDate): number {
  return lookupEnd(p) - DAY_S;
}

/** The lookup as an address writes it: 2008, 2008-Q3, 2008-03, 2008-03-14 (parseLookup reads all four). */
function lookupKey(p: ParsedDate): string {
  const d = new Date(p.t * 1000);
  const y = d.getUTCFullYear();
  const m = String(d.getUTCMonth() + 1).padStart(2, '0');
  if (p.precision === 'year') return String(y);
  if (p.precision === 'quarter') return `${y}-Q${d.getUTCMonth() / 3 + 1}`;
  if (p.precision === 'month') return `${y}-${m}`;
  return `${y}-${m}-${String(d.getUTCDate()).padStart(2, '0')}`;
}

function lookupLabel(p: ParsedDate): string {
  const d = new Date(p.t * 1000);
  const M = MON[d.getUTCMonth()];
  if (p.precision === 'year') return String(d.getUTCFullYear());
  if (p.precision === 'quarter') return `Q${d.getUTCMonth() / 3 + 1} ${d.getUTCFullYear()}`;
  if (p.precision === 'month') return `${M} ${d.getUTCFullYear()}`;
  return `${d.getUTCDate()} ${M} ${d.getUTCFullYear()}`;
}

export function PriceDrawer() {
  const req = priceDrawer.value;
  const open = req !== null;
  const ids = priceSeries.value;
  const [everOpen, setEverOpen] = useState(false);
  // the series as published; `data` below is the same list in the units the visitor chose, and every reader but the CSV reads that one
  const [loaded, setLoaded] = useState<LoadedSeries[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [focus, setFocus] = useState(0);
  const [view, setView] = useState<Win | null>(null);
  const [win, setWin] = useState<Win | null>(null);
  const [events, setEvents] = useState<FreightEvent[]>([]);
  const byAlert = useAlertEvents();
  const [showEvents, setShowEvents] = useState(true);
  const [indexed, setIndexed] = useState(false);
  const [hover, setHover] = useState<number | null>(null);
  const [lookup, setLookup] = useState<Lookup | null>(null);
  const [query, setQuery] = useState('');
  const [queryErr, setQueryErr] = useState(false);
  const [noSeries, setNoSeries] = useState<string | null>(null);
  const [openedFor, setOpenedFor] = useState<string | null>(null);
  const [h, setH] = useState(160);
  const [board, setBoard] = useState(false);
  // the full height button: the explorer runs from the top bar to the bottom edge, until it is pressed again or the explorer closes
  const [tall, setTall] = useState(false);
  // the window that is open: the options or the notes, one at a time
  const [pop, setPop] = useState<'options' | 'notes' | null>(null);
  const [real, setReal] = useState(false);
  const [log, setLog] = useState(false);
  const [avg, setAvg] = useState(false);
  // the unit chosen for a series ({ 'copper-m': 'lb' }); the table of units is read when the explorer opens or an address names one
  const [units, setUnits] = useState<Record<string, string>>({});
  const [unitsFile, setUnitsFile] = useState<UnitsFile | null>(null);
  const [unitsFail, setUnitsFail] = useState(false);
  const [wantUnits, setWantUnits] = useState(false);
  // the currency the prices are shown in, and the ECB's rates, read when the explorer opens or an address names a currency
  const [ccy, setCcy] = useState<string | null>(null);
  const [fxFile, setFxFile] = useState<RatesFile | null>(null);
  const [fxFail, setFxFail] = useState(false);
  const [wantFx, setWantFx] = useState(false);
  const boardOpen = useRef(false);
  boardOpen.current = board;
  const chartBox = useRef<HTMLDivElement>(null);
  const resetView = useRef(true);
  // a currency chosen or removed cuts or restores the months of the chart: the window in view is cut to them
  const clampView = useRef(false);
  const pendingDate = useRef<string | null>(null);
  const pendingRange = useRef<[number, number] | null>(null);
  const [rangeTick, setRangeTick] = useState(0);
  const rootRef = useRef<HTMLElement>(null);
  const reqKey = req?.nonce ?? 0;
  // the last request whose series are the ones chosen now
  const appliedReq = useRef(0);

  if (open && !everOpen) setEverOpen(true);

  // ---- apply an open request (commodity / explicit series / date)
  useEffect(() => {
    if (!req) return;
    let alive = true;
    loadPriceIndex().then(() => {
      if (!alive) return;
      appliedReq.current = reqKey;
      const cur = priceSeries.peek();
      const k = req.commodity ?? commodity.peek();
      let next = cur;
      setNoSeries(null);
      setOpenedFor(k ?? null);
      // the ids of an address are checked against the index: a series that does not exist is left out
      const wanted = req.series?.filter((id) => findMeta(id));
      if (wanted?.length) next = wanted.slice(0, MAX_SERIES);
      else if (k && !seriesForCommodity(k).length) {
        // no series for this commodity: say so, and never show another commodity's price, even an earlier selection
        setNoSeries(lowerName(commodityMeta(k)?.name ?? k));
        next = [];
      } else if (!cur.length) next = defaultSeriesIds(k);
      else if (k && !cur.some((id) => findMeta(id)?.k === k)) next = defaultSeriesIds(k);
      // the period and date of the page before are not those of this request: the address stops carrying them until it settles
      if (req.range || req.date) priceView.value = null;
      if (next.join() !== cur.join()) {
        priceSeries.value = next;
        resetView.current = true;
        setFocus(0);
        setLookup(null);
        setQuery('');
      }
      if (req.date) pendingDate.current = req.date;
      // what an address carries beyond the series: the period, index to 100, real prices
      pendingRange.current = req.range ?? null;
      setRangeTick((t) => t + 1);
      if (req.index != null) setIndexed(req.index);
      if (req.real != null) setReal(req.real);
      if (req.log != null) setLog(req.log);
      if (req.avg != null) setAvg(req.avg);
      // the currency is the drawer's own unless the request names one (an address does: `pc`, or none)
      if (req.ccy !== undefined) {
        setCcy(req.ccy);
        if (req.ccy) setWantFx(true);
      }
      // an address names the units of its series; any other request that changes the series leaves the old choices behind
      if (req.units) {
        setUnits(req.units);
        if (Object.keys(req.units).length) setWantUnits(true);
      } else if (next.join() !== cur.join()) setUnits({});
    });
    return () => {
      alive = false;
    };
  }, [reqKey]);

  // Real prices: each selected series is replaced by its annual real counterpart (constant 2010 US dollars, deflated by
  // the MUV index). Possible only when every selected series has one.
  const realOk = ids.length > 0 && ids.every((id) => !!findMeta(id)?.real);
  const realOn = real && realOk;
  // a closed series and the annual series that goes on after it share one real twin: it is loaded once
  const loadIds = realOn ? [...new Set(ids.map((id) => findMeta(id)!.real!))] : ids;
  // the visitor's window is kept across the switch while the series that is loaded covers it; the real twin of a closed monthly series
  // is annual and ends earlier, and a window that reaches past its end is opened afresh (checked once the series is loaded, below)
  const recheckView = useRef(false);
  useEffect(() => {
    recheckView.current = true;
  }, [realOn]);

  // ---- load the selected series lazily
  useEffect(() => {
    if (!loadIds.length) {
      setLoaded([]);
      return;
    }
    let alive = true;
    setLoading(true);
    Promise.all(loadIds.map(loadSeries))
      .then((r) => {
        if (!alive) return;
        setLoaded(r);
        setError(null);
        setLoading(false);
      })
      .catch((e) => {
        if (!alive) return;
        // the text is not shown: it names a file (`prices/x.json: HTTP 404`); the state only says that a file failed
        setError(String(e.message ?? e) || 'failed');
        setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [loadIds.join()]);

  useEffect(() => {
    if (open) return;
    setBoard(false);
    setTall(false);
  }, [open]);
  // the board covers the buttons the two windows hang from: they close with it, and with the explorer
  useEffect(() => {
    if (board || !open) setPop(null);
  }, [board, open]);

  useEffect(() => {
    if (open && !events.length) loadEvents().then(setEvents).catch(() => undefined);
  }, [open]);

  // the two small tables (units, rates) are asked for when the explorer opens, so that the Options window has them when it opens;
  // the first view of the atlas asks for neither
  useEffect(() => {
    if (!open) return;
    setWantUnits(true);
    setWantFx(true);
  }, [open]);
  // the table of units, read once when it is first needed; a table that cannot be read leaves every chart in its published units
  useEffect(() => {
    if (!wantUnits || unitsFile) return;
    let alive = true;
    load<UnitsFile>('price-tools/units.json').then(
      (f) => alive && (f?.format === 1 && Array.isArray(f.groups) ? setUnitsFile(f) : setUnitsFail(true)),
      () => alive && setUnitsFail(true),
    );
    return () => {
      alive = false;
    };
  }, [wantUnits]);
  // a conversion applies to a charted series that has that alternative in the table, and not to real prices (constant 2010 dollars)
  const unitsOn = useMemo(() => {
    const out: Record<string, string> = {};
    if (realOn || !unitsFile) return out;
    for (const id of ids) if (units[id] && altsOf(unitsFile, id).some((a) => a.id === units[id])) out[id] = units[id];
    return out;
  }, [units, ids, unitsFile, realOn]);
  // the table of rates, read once when it is first needed; a table that cannot be read leaves every chart in dollars
  useEffect(() => {
    if (!wantFx || fxFile) return;
    let alive = true;
    load<RatesFile>('price-tools/fx-monthly.json').then(
      (f) => alive && (f?.base === 'EUR' && f.ccy && typeof f.start === 'string' && typeof f.to === 'string' ? setFxFile(f) : setFxFail(true)),
      () => alive && setFxFail(true),
    );
    return () => {
      alive = false;
    };
  }, [wantFx]);
  // `staged`: the series after the unit step; `data` below is that list after the currency step, and every reader but the CSV reads it
  const staged = useMemo(() => {
    const out = loaded.map((d) => {
      const alt = unitsOn[d.meta.id] ? altsOf(unitsFile, d.meta.id).find((a) => a.id === unitsOn[d.meta.id]) : undefined;
      return alt ? convertUnit(d, alt) : d;
    });
    return out.some((d, i) => d !== loaded[i]) ? out : loaded;
  }, [loaded, unitsOn, unitsFile]);
  // a currency applies to the monthly prices in dollars among the charted series, and not to real prices (constant 2010 dollars)
  const ccyAny = staged.some((d) => currencyEligible(d.meta));
  const ccyOn = !!ccy && !!fxFile && !realOn && ccyAny;
  const priced = useMemo(() => (ccyOn ? staged.map((d) => convertCurrency(d, ccy!, fxFile!)) : staged), [staged, ccyOn, ccy, fxFile]);
  // a series with no month that has a rate is not drawn (its chip stays and says so): `kept` holds the places of the others in `staged`
  const kept = useMemo(() => priced.flatMap((d, i) => (d ? [i] : [])), [priced]);
  const data = useMemo(() => (kept.length === priced.length ? (priced as LoadedSeries[]) : kept.map((i) => priced[i]!)), [priced, kept]);

  // ---- derived chart data
  const ready = data.length > 0;
  // the 12-month average of each monthly or daily series is a series of its own, after the charted ones: the columns of `merged` past
  // `data.length` are the averages, and everything that reads `merged.cols[i]` for i < data.length is as before
  const avgOk = data.some((d) => d.meta.freq !== 'A');
  const avgOn = avg && avgOk;
  const avgList = useMemo(() => {
    if (!avgOn) return [];
    return data.flatMap((d, i) => {
      const a = averageOf(d);
      return a ? [{ i, s: a }] : [];
    });
  }, [data, avgOn]);
  const merged = useMemo(() => (ready ? mergeSeries([...data, ...avgList.map((a) => a.s)]) : null), [data, avgList, ready]);
  // the file holds the series whose source states a permission to reuse its data: the daily EIA spot prices stay on the chart and are left out of it
  // (a file is of the series as published: never of a converted one)
  const fileOf = useMemo(() => offeredPrices(loaded), [loaded]);
  // a series keeps its colour when a currency leaves it out of the chart
  const stagedColors = useMemo(() => pickColors(staged.map((d) => d.meta)), [staged]);
  const colors = useMemo(() => kept.map((i) => stagedColors[i]), [kept, stagedColors]);
  // two axes carry two units; with a third, the series are indexed rather than sharing an axis with an unrelated unit
  const unitCount = new Set(data.map((d) => d.meta.unit)).size;
  const forcedIndex = unitCount > 2;
  const allDeviation = data.length > 0 && data.every((d) => isDeviation(d.meta));
  if (allDeviation && indexed) setIndexed(false);
  const idxOn = (indexed || forcedIndex) && !allDeviation;
  // in an indexed chart a deviation keeps its own unit on the right axis; a second deviation unit has no axis left and is not drawn
  const devUnit = idxOn ? data.find((d) => isDeviation(d.meta))?.meta.unit : undefined;
  const roles = data.map((d) => (!idxOn ? 'own' : !isDeviation(d.meta) ? 'index' : d.meta.unit === devUnit ? 'own' : 'off'));
  const roleKey = roles.join();
  // the log scale needs every value of every series drawn above zero, whatever the window in view (a series not drawn is left out)
  const logOk = data.length > 0 && data.every((d, i) => roles[i] === 'off' || canLog(d.v));
  const logOn = log && logOk;
  // "Index to 100": each series rebased at the first observation inside the visible range
  const baseKey = idxOn && win ? baseIndexes(data, win.min).join() : '';
  const chartSeries: TimeSeries[] = useMemo(() => {
    if (!merged) return [];
    const u0 = data[0].meta.unit;
    const second = data.find((d) => d.meta.unit !== u0)?.meta.unit;
    const bases = baseKey ? baseValues(data, baseKey.split(',').map(Number), roles) : null;
    const lines: TimeSeries[] = data.map((d, i) => ({
      label: bases && roles[i] === 'index' ? `${d.meta.name} (index)` : d.meta.name,
      values: !bases || roles[i] === 'own' ? merged.cols[i] : merged.cols[i].map((v) => (v == null || bases[i] == null ? null : (v / bases[i]!) * 100)),
      color: colors[i],
      scale: bases ? (roles[i] === 'own' ? 'y2' : 'y') : d.meta.unit === u0 || d.meta.unit !== second ? 'y' : 'y2',
      gaps: d.gaps,
      step: isAnnualSeries(d.meta),
    }));
    // an average has its series' colour and axis, a dash, and the series' base when the chart is indexed (the average of rebased values is the rebased average)
    const dashed: TimeSeries[] = avgList.flatMap((a, j) => {
      if (roles[a.i] === 'off') return [];
      const col = merged.cols[data.length + j];
      const base = bases?.[a.i];
      return [{
        label: a.s.meta.name,
        values: !bases || roles[a.i] === 'own' ? col : col.map((v) => (v == null || base == null ? null : (v / base) * 100)),
        color: colors[a.i],
        scale: lines[a.i].scale,
        gaps: a.s.gaps,
        step: false,
        dash: AVERAGE_DASH,
      }];
    });
    return [...lines, ...dashed];
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [merged, data, colors, baseKey, roleKey]);
  // the unit written along each vertical axis: the index when the series are rebased, else the unit of the series drawn against it
  const axisLabels = useMemo(() => {
    const seen: { y: string[]; y2: string[] } = { y: [], y2: [] };
    data.forEach((d, i) => {
      const s = chartSeries[i];
      if (!s || (baseKey && roles[i] === 'off')) return;
      const label = baseKey && roles[i] === 'index' ? 'index (start = 100)' : d.meta.unit;
      const list = s.scale === 'y2' ? seen.y2 : seen.y;
      if (!list.includes(label)) list.push(label);
    });
    return { y: seen.y.join(' / ') || undefined, y2: seen.y2.join(' / ') || undefined };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chartSeries, data, baseKey, roleKey]);
  // the dates the index is 100 at: one when every rebased series starts on the same observation, else each with its name
  const baseNote = useMemo(() => (baseKey ? baseNoteOf(data, baseKey.split(',').map(Number), roles) : ''), [baseKey, data, roleKey]);
  const xMin = merged ? merged.x[0] : 0;
  const xMax = merged ? merged.x[merged.x.length - 1] : 0;
  const hasDaily = data.some((d) => d.meta.freq === 'D');

  // a currency applied or removed: the months of the chart change, and the window in view is cut to them
  const ccyKey = ccyOn ? ccy : '';
  useEffect(() => {
    clampView.current = true;
  }, [ccyKey]);

  // default window once data is there
  useEffect(() => {
    if (!merged) return;
    // after the switch to real prices (or back): the window in view, which the new chart is to open on
    const seen = recheckView.current ? (win ?? view) : null;
    recheckView.current = false;
    const clamp = clampView.current;
    clampView.current = false;
    const outside = !!seen && !seriesCovers(seen, xMin, xMax, DAY_S);
    const fresh = () => {
      resetView.current = false;
      const w = { min: Math.max(xMin, xMax - 20 * 365.25 * DAY_S), max: xMax };
      setView(w);
      setWin(w);
    };
    if (resetView.current || !view || outside) fresh();
    else if (clamp) {
      // the window in view, as far as the chart now goes: never a window the series does not reach
      const w0 = win ?? view;
      const w = { min: Math.max(xMin, w0.min), max: Math.min(xMax, w0.max) };
      if (w.max > w.min) {
        setView(w);
        setWin(w);
      } else fresh();
    } else if (seen) setView({ min: seen.min, max: seen.max });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [merged]);

  // ---- lookup
  const windowAround = (p: ParsedDate): Win => {
    const yr = 365.25 * DAY_S;
    let centre = p.t;
    let half: number;
    if (p.precision === 'year') {
      centre = p.t + yr / 2;
      half = 0.75 * yr;
    } else if (p.precision === 'quarter') {
      centre = p.t + 45 * DAY_S;
      half = hasDaily ? 120 * DAY_S : 3 * yr;
    } else if (p.precision === 'month') {
      centre = p.t + 15 * DAY_S;
      half = hasDaily ? 75 * DAY_S : 3 * yr;
    } else half = hasDaily ? 45 * DAY_S : 3 * yr;
    const span = Math.min(half * 2, xMax - xMin);
    let mn = centre - span / 2;
    let mx = centre + span / 2;
    if (mn < xMin) [mn, mx] = [xMin, xMin + span];
    if (mx > xMax) [mn, mx] = [xMax - span, xMax];
    return { min: mn, max: mx };
  };

  const runLookup = (text: string) => {
    const p = parseLookup(text);
    if (!p) {
      // an answer left on screen under the error would read as the answer to the new question
      setQueryErr(true);
      setLookup(null);
      return;
    }
    setQueryErr(false);
    setLookup({ query: text, parsed: p });
    if (merged) setView(windowAround(p));
  };

  useEffect(() => {
    if (merged && pendingDate.current) {
      const t = pendingDate.current;
      pendingDate.current = null;
      setQuery(t);
      runLookup(t);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [merged, reqKey]);

  // the period of an address, after the date lookup (which zooms around its date) so that the period wins
  useEffect(() => {
    const r = pendingRange.current;
    // only once the chart holds the series the request names (the series of the page before it may still be there)
    if (!merged || !r || loaded.map((d) => d.meta.id).join() !== loadIds.join() || (ccy && wantFx && !fxFile && !fxFail)) return;
    pendingRange.current = null;
    const w = { min: Math.max(xMin, Math.min(r[0], xMax)), max: Math.min(xMax, Math.max(r[1], xMin)) };
    if (w.max > w.min) {
      setView(w);
      setWin(w);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [merged, reqKey, rangeTick, fxFile, fxFail]);

  // what the drawer shows beyond its series goes to the address, once it has settled (a drag-zoom fires many times)
  useEffect(() => {
    if (!open) {
      priceView.value = null;
      return;
    }
    // not while a requested period is still to be applied, nor while the chart holds the series of the page before
    if (pendingRange.current || loaded.map((d) => d.meta.id).join() !== loadIds.join()) return;
    // nor while the table of units or of rates is awaited: the address would lose the units or the currency it was opened with
    if (wantUnits && !unitsFile && !unitsFail) return;
    if (ccy && wantFx && !fxFile && !fxFail) return;
    const id = setTimeout(() => {
      priceView.value = {
        range: win && merged ? [Math.floor(win.min), Math.floor(win.max)] : null,
        date: lookup ? lookupKey(lookup.parsed) : null,
        index: indexed,
        real: realOn,
        log: logOn,
        avg: avgOn,
        units: unitsOn,
        ccy: ccyOn ? ccy : null,
      };
    }, 350);
    return () => clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, win, merged, lookup, indexed, realOn, logOn, avgOn, unitsOn, unitsFile, unitsFail, ccyOn, ccy, fxFile, fxFail, loaded, data, rangeTick]);

  const lookupRows = useMemo(() => {
    if (!lookup || !ready) return null;
    const p = lookup.parsed;
    const rows = data.map((d, i) => withYoy(d, p.precision === 'day' || isAnnualSeries(d.meta) ? rowAt(d, colors[i], p.t) : periodRow(d, colors[i], p), p));
    const answered = new Set(data.filter((_, i) => !rows[i].pre).map((d) => d.meta.k));
    // a series without data for the date names the other series of its commodity that have some, unless one is already charted
    return rows.map((r, i) => {
      if (r.sparse) {
        // the monthly average of the same commodity covers the whole month: offer it
        const mon = data[i].meta.monthly ? findMeta(data[i].meta.monthly!) : undefined;
        const offer = mon && !ids.includes(mon.id) && !loadIds.includes(mon.id) ? [mon] : [];
        return offer.length ? { ...r, offer, offerLead: 'The monthly average of the same benchmark covers the whole period:' } : r;
      }
      if (!r.pre || answered.has(data[i].meta.k)) return r;
      // the same benchmark at another frequency first ("Brent crude" for "Brent crude, daily spot")
      const head = data[i].meta.name.split(/[ ,]/)[0];
      const same = (m: PriceMeta) => (m.name.split(/[ ,]/)[0] === head ? 0 : 1);
      return { ...r, offer: seriesCovering(data[i].meta.k, p.t, lookupEnd(p), ids).sort((a, b) => same(a) - same(b)).slice(0, 3) };
    });
    // priceIndex feeds the offers; it is loaded before any series
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lookup, data, colors, ready]);

  const hoverRows = useMemo(() => {
    if (hover == null || !merged) return null;
    const t = merged.x[hover];
    if (t == null) return null;
    // under the row of a series, the row of its average where the average has a value at that date
    return data.flatMap((d, i) => {
      const row = rowAt(d, colors[i], t);
      const a = avgList.find((x) => x.i === i);
      const ar = a && roles[i] !== 'off' ? averageRowAt(a.s, colors[i], t) : null;
      return ar ? [row, ar] : [row];
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hover, merged, data, colors, avgList, roleKey]);

  // ---- stats for every series over the visible window
  const fi = Math.min(focus, data.length - 1);
  const fs = ready ? data[fi] : null;
  const allStats = useMemo(() => (win ? data.map((d) => windowStats(d, win)) : []), [data, win]);
  const stats = allStats[fi] ?? null;
  // the volatility of the focused series over the window in view, in the units shown (the single-series tiles only)
  const volat = useMemo(() => (fs && win && data.length <= 1 ? volatilityOf(fs, win, isDeviation(fs.meta)) : null), [fs, win, data]);
  // a figure of nine characters or more (yen or rupees a tonne) takes more of a row than the four columns give it
  const statsWide = data.length > 1 && allStats.some((st, i) => st && [st.last.v, st.min.v, st.max.v].some((v) => fmtSeriesValue(data[i].meta, v).length > 8));

  // ---- markers
  const markers: TimeMarker[] = useMemo(() => {
    const m: TimeMarker[] = [];
    if (showEvents && merged) {
      // the rule of the timeline (lib/events.ts): an event that names a charted commodity, or names none (a general shipping
      // or market event), or belongs to an alert that covers one
      const charted = new Set(data.map((d) => d.meta.k));
      for (const e of events) {
        if (!eventShownForAny(e, charted, byAlert)) continue;
        const t = parseDate(e.date);
        const end = e.end ? parseEnd(e.end) : undefined;
        if ((end ?? t) < xMin || t > xMax) continue;
        m.push({ t, end, id: e.id, title: `${eventDate(e.date)}${e.end ? ' to ' + eventDate(e.end) : ''} · ${e.title}`, tag: e.kind, color: EVENT_COLOR[e.kind], subtle: true });
      }
    }
    // changes of basis (thin lines), runs of annual values (grey tint) and months the source marks as estimates (amber tint)
    data.forEach((d, i) => {
      for (const b of d.meta.breaks ?? []) {
        const t = parseDate(b.at);
        if (t < xMin || t > xMax) continue;
        m.push({ t, subtle: true, color: colors[i], tag: 'basis change', title: `${d.meta.name} · ${eventDate(b.at)}: ${b.now}${b.before ? ` (before: ${b.before})` : ''}` });
      }
      for (const [y0, y1] of d.meta.annual ?? []) {
        const t = Date.UTC(y0, 0, 1) / 1000;
        const end = Date.UTC(y1, 11, 31) / 1000;
        if (end < xMin || t > xMax) continue;
        m.push({ t, end, shade: true, color: UI.navy, shadeAlpha: '0f', tag: 'unchanged all year', title: `${d.meta.name} · ${y0 === y1 ? y0 : `${y0} to ${y1}`}: the twelve monthly values of each year are identical` });
      }
      for (const [a, b] of d.meta.est ?? []) {
        const t = parseDate(a);
        const end = parseEnd(b);
        if (end < xMin || t > xMax) continue;
        m.push({ t, end, shade: true, color: HUES.amber, shadeAlpha: '24', tag: 'estimate', title: `${d.meta.name} · ${eventDate(a)}${b !== a ? ' to ' + eventDate(b) : ''}: estimated by the source` });
      }
    });
    if (lookup) {
      const e = endOfPeriod(lookup.parsed);
      m.push({
        t: lookup.parsed.t,
        end: e > lookup.parsed.t ? e : undefined,
        title: `Lookup · ${lookupLabel(lookup.parsed)}`,
        color: HUES.cyan,
      });
    }
    return m;
  }, [events, byAlert, showEvents, lookup, merged, xMin, xMax, data, colors]);

  // ---- the price line: each time the window opens, once, the curves are drawn from left to right (lib/priceLine.ts). It waits for the chart of
  // the series that the request names; a period, a scale or a series that is changed later draws nothing again, and a chart that is built
  // again meanwhile goes on where the clock is
  const lineDue = useRef(false);
  const chartOf = useRef<number[] | null>(null);
  const stopLine = useRef<(() => void) | null>(null);
  useLayoutEffect(() => {
    lineDue.current = open;
    if (!open) stopLine.current?.();
  }, [open]);
  const playLine = () => {
    if (!lineDue.current || appliedReq.current !== reqKey) return;
    const waits = loadIds.length > 0 && (!merged || chartOf.current !== merged.x || loaded.map((d) => d.meta.id).join() !== loadIds.join());
    if (waits) return;
    lineDue.current = false;
    // a window without a series has no curve
    if (!merged || !canPlay()) return;
    drawnShare.value = 0;
    stopLine.current = playOnce({
      ms: PRICE_LINE_MS,
      draw: (at) => {
        drawnShare.value = lineShare(at);
      },
      end: () => {
        drawnShare.value = 1;
      },
    });
  };
  useLayoutEffect(playLine);

  // ---- chart height follows its box
  useEffect(() => {
    const el = chartBox.current;
    if (!el) return;
    const ro = new ResizeObserver(() => {
      const next = Math.max(120, Math.round((el.clientHeight - 20) / 6) * 6);
      setH((p) => (Math.abs(p - next) >= 6 ? next : p));
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [everOpen]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      // a press that was already taken (a Controls dropdown folded, a layer App.tsx closed) is not this drawer's
      if (e.key !== 'Escape' || e.defaultPrevented || (e.target as HTMLElement)?.closest?.('.pd-pop')) return;
      if (boardOpen.current) {
        // App.tsx leaves the drawer open while the board is: the board closes first, the drawer with the next press
        e.preventDefault();
        setBoard(false);
        // the board's own buttons go with it: the focus returns to the button that opened it
        requestAnimationFrame(() => rootRef.current?.querySelector<HTMLElement>('.pd-board-btn')?.focus());
      } else {
        // this listener runs before App.tsx's when the explorer was open at load (its effect ran first): the press is taken here, so that App
        // does not go on to close the page with it, and the focus goes back as it does when App closes the explorer
        e.preventDefault();
        closePrices();
        restoreFocus('prices');
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  // opened from the keyboard (Enter or Space on Prices): the drawer takes the focus, so that the next Tab is in it.
  // A click, a link, a restored address do not move it. Closing is the opener's: App.tsx hands the focus back on Escape.
  // A series chosen with Enter in the Search asks for it too, as a page does (the wish is the Search's, one for both), whether the explorer
  // was closed or already open: the field has closed, so the focus is nowhere. The wish is taken in the task that renders the request.
  const wasOpen = useRef(open);
  const askedBySearch = useRef(false);
  useLayoutEffect(() => {
    askedBySearch.current = !!req && takePageFocus();
  }, [reqKey]);
  useEffect(() => {
    const opened = open && !wasOpen.current;
    wasOpen.current = open;
    const el = rootRef.current;
    if (!el || !open) return;
    if (askedBySearch.current) {
      askedBySearch.current = false;
      return focusWhenVisible(el, 1000, () => focusIdle(true));
    }
    if (opened && keyboardActivated()) return focusWhenVisible(el);
  }, [open, reqKey]);

  const setIds = (next: string[]) => {
    priceSeries.value = next;
    // a series that leaves the chart takes its unit with it
    setUnits((u) => (Object.keys(u).every((id) => next.includes(id)) ? u : Object.fromEntries(Object.entries(u).filter(([id]) => next.includes(id)))));
    setNoSeries(null);
    setFocus((f) => Math.max(0, Math.min(f, next.length - 1)));
  };
  const full = ids.length >= MAX_SERIES;
  const addSeries = (id: string) => {
    if (!full && !ids.includes(id)) setIds([...ids, id]);
  };
  const readBox = useRef<HTMLDivElement>(null);
  // a lookup answers in the side column: bring the answer into view when the statistics above push it down,
  // but never by more than it takes to leave the chart's top edge in view (stacked on a short screen the
  // answer sits under the chart, and scrolling all the way to it used to push the chart out of sight)
  useEffect(() => {
    const box = readBox.current;
    if (!lookup || !box) return;
    let sc: HTMLElement | null = box.parentElement;
    while (sc && !(sc.scrollHeight > sc.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
    const chart = box.closest('.pd')?.querySelector('.pd-chart');
    if (!sc || !chart) {
      box.scrollIntoView?.({ block: 'nearest' });
      return;
    }
    const view = sc.getBoundingClientRect();
    const b = box.getBoundingClientRect();
    if (b.top < view.top) sc.scrollTop += b.top - view.top;
    else if (b.bottom > view.bottom) sc.scrollTop += Math.min(b.bottom - view.bottom, Math.max(0, chart.getBoundingClientRect().top - view.top));
  }, [lookup]);
  const rangeActive = (r: (typeof RANGES)[number]) => {
    if (!win || !merged) return false;
    const tol = 4 * DAY_S;
    if (Math.abs(win.max - xMax) > tol) return false;
    const want = r.seconds == null ? xMin : Math.max(xMin, xMax - r.seconds);
    return Math.abs(win.min - want) < tol;
  };

  // a unit chosen: the chart is built again, and opens on the window in view, not on the last one a button or the address set
  const chooseUnit = (id: string, alt: string | null) => {
    if (win) setView({ min: win.min, max: win.max });
    setUnits((u) => {
      const next = { ...u };
      if (alt == null) delete next[id];
      else next[id] = alt;
      return next;
    });
  };
  // a currency chosen or removed: the chart is built again on the months that have a rate, and opens on the window in view as far as it goes
  const chooseCcy = (code: string | null) => {
    if (win) setView({ min: win.min, max: win.max });
    setCcy(code);
    if (code) setWantFx(true);
  };
  // the rows are of the series after the unit step (a series the currency leaves out of the chart keeps its unit choice)
  const unitRows: UnitRow[] = unitsFile
    ? staged.flatMap((d, j) => {
        const alts = altsOf(unitsFile, d.meta.id);
        return alts.length ? [{ id: d.meta.id, name: d.meta.name, color: stagedColors[j], from: d.meta.conv?.from ?? d.meta.unit, alts, chosen: unitsOn[d.meta.id] ?? null }] : [];
      })
    : [];
  // before the table is read nothing says which series have other units, so the section is there unless no series could have (a spread has none)
  const unitsOffered = unitsFile ? unitRows.length > 0 : !unitsFail && ids.some((id) => !id.startsWith('spread:'));
  // what the window says in place of the units and the currencies when neither applies
  const unitsNone = realOn
    ? 'Real prices are in constant 2010 dollars; units and currencies apply to nominal series'
    : unitsOffered || ccyAny
      ? null
      : unitsFail
        ? 'The unit table could not be loaded'
        : 'No charted series has another unit or another currency';
  // something the visitor chose differs from how the explorer opens: the Options button shows it while its window is closed
  const optionsOn = (indexed && !allDeviation) || !showEvents || realOn || logOn || avgOn || Object.keys(unitsOn).length > 0 || ccyOn;

  const meta = priceIndex.value;
  const shown = RANGES.filter((r) => !r.dailyOnly || hasDaily);
  const lookupBlock: Row[] | null = hoverRows ?? lookupRows;
  // while a currency is on, the line under the chart and the notes name the ECB
  const fxLine = !!fxFile && data.some((d) => d.meta.conv?.ccy);
  const stateOf = (m: PriceMeta): string => lateLine(isLate(publishedMeta(m)), m.read && fmtDate(m.read)) + (m.closed ? ' · closed: no new values' : '');
  // the terms of every charted source leave no file to offer: the button is greyed, and the notes say why
  const fileSources = priceSources(fileOf.offered.length ? fileOf.offered : data);
  const noFile = data.length > 0 && termsNotConfirmed(fileSources).length > 0;

  return (
    <section
      ref={rootRef}
      class={`pd glass${open ? ' open' : ''}${tall ? ' pd-full' : ''}${board ? ' pd-board-open' : ''}`}
      aria-label="Price explorer"
      aria-hidden={!open}
      tabIndex={-1}
    >
      {everOpen && (
        <div class="pd-grid">
          <div class="pd-main">
            <div class="pd-head">
              <div class="pd-chips" role="group" aria-label="Selected price series">
                {staged.map((s, j) => {
                  const i = kept.indexOf(j);
                  // a series with no month that has a rate is not drawn: its chip stays, and says why
                  if (i < 0)
                    return (
                      <span class="pd-chip" key={s.meta.id} style={{ '--c': stagedColors[j] }}>
                        <button class="pd-chip-main" aria-disabled="true" title={noRateTitle(s.meta, ccy!, fxFile!)}>
                          <i />
                          <span class="pd-chip-name" title={s.meta.name}>{s.meta.name}</span>
                          <small class="num">
                            <span class="pd-chip-unit">no rate</span>
                          </small>
                        </button>
                        {staged.length > 1 && (
                          <button class="pd-chip-x" aria-label={`Remove ${s.meta.name}`} onClick={() => setIds(ids.filter((_, k) => k !== j))}>
                            <CloseIcon />
                          </button>
                        )}
                      </span>
                    );
                  const d = data[i];
                  return (
                  <span class={`pd-chip${i === fi ? ' on' : ''}`} key={d.meta.id} style={{ '--c': colors[i] }}>
                    <button
                      class="pd-chip-main"
                      aria-pressed={i === fi}
                      title="Shows the statistics of this series"
                      onClick={() => setFocus(i)}
                    >
                      <i />
                      <span class="pd-chip-name" title={d.meta.name}>{d.meta.name}</span>
                      <small
                        class="num"
                        title={
                          roles[i] === 'off'
                            ? `Not drawn: in ${d.meta.unit}, it crosses zero and cannot be indexed, and the right axis holds another unit`
                            : roles[i] === 'index'
                              ? `Indexed to 100; published in ${d.meta.conv?.from ?? d.meta.unit}`
                              : `${d.meta.conv ? convTitle(d.meta.conv) : d.meta.unit}${chartSeries[i]?.scale === 'y2' ? ', plotted on the right axis' : ''}`
                        }
                      >
                        <span class="pd-chip-unit">{roles[i] === 'index' ? 'index' : roles[i] === 'off' ? 'not drawn' : d.meta.unit}</span>
                        {roles[i] !== 'off' && chartSeries[i]?.scale === 'y2' ? ' · R' : ''}
                      </small>
                    </button>
                    {staged.length > 1 && (
                      <button class="pd-chip-x" aria-label={`Remove ${d.meta.name}`} onClick={() => setIds(ids.filter((_, k) => k !== j))}>
                        <CloseIcon />
                      </button>
                    )}
                  </span>
                  );
                })}
              </div>
              <button
                class="pd-close pd-size"
                aria-label="Full height"
                aria-pressed={tall}
                title={tall ? 'The explorer takes the whole height under the top bar' : 'Gives the explorer the whole height under the top bar'}
                onClick={() => setTall(!tall)}
              >
                <HeightIcon on={tall} />
              </button>
              <button class="pd-close" aria-label="Close price explorer" onClick={closePrices}>
                <CloseIcon />
              </button>
            </div>

            <div class="pd-tools">
              <Picker meta={meta} ids={ids} onPick={addSeries} onRemove={(id) => setIds(ids.filter((x) => x !== id))} />
              <button class="pd-add pd-board-btn" onClick={() => setBoard(true)} title="Every series with its last value and its changes">
                Price board
              </button>
              <CsvAction
                class="pd-add pd-board-btn"
                sources={fileSources}
                greyed
                disabled={!merged || !win}
                onClick={() => merged && win && downloadPrices(fileOf.offered, win.min, win.max)}
                title={
                  fileOf.withheld.length
                    ? `${fileOf.offered.map((d) => d.meta.name).join(', ')}, over the period shown, with source and licence, as a CSV file (values as published, not indexed and not converted). Left out: ${fileOf.withheld.map((d) => d.meta.name).join(', ')}, because the licence of their source states no permission to reuse its data (see Sources in About)`
                    : 'The series shown, over the period shown, with their source and licence, as a CSV file (values as published, not indexed and not converted)'
                }
              >
                {fileOf.withheld.length ? `CSV · ${fileOf.offered.length} of ${data.length}` : undefined}
              </CsvAction>
              <PricePop
                name="Options"
                label="Options"
                title="Index, events, real prices, log scale, average, unit and currency of the chart"
                buttonClass="pd-add pd-board-btn pd-opts-btn"
                popClass="pd-opts"
                active={optionsOn}
                open={pop === 'options'}
                onToggle={(on) => setPop(on ? 'options' : null)}
              >
                <div class="pdo-switches">
                  <button
                    class="pd-toggle"
                    role="switch"
                    aria-checked={idxOn}
                    disabled={forcedIndex || allDeviation}
                    onClick={() => setIndexed(!indexed)}
                    title={
                      allDeviation
                        ? `${data.length > 1 ? 'These series are deviations' : 'This series is a deviation'} from a trend or an average: ${data.length > 1 ? 'they cross' : 'it crosses'} zero and cannot be indexed to 100`
                        : forcedIndex
                          ? `${unitCount} different units cannot share two axes: the series are shown as an index`
                          : 'Rebases every series to 100 at the start of the visible range, to compare series in different units'
                    }
                  >
                    <span class="switch" aria-hidden="true" />
                    Index to 100
                  </button>
                  <button class="pd-toggle" role="switch" aria-checked={showEvents} onClick={() => setShowEvents(!showEvents)} title="Freight and market events from the Atlas timeline. An event that names commodities is shown when one of them is charted, or when an alert that covers one points to it; general events always">
                    <span class="switch" aria-hidden="true" />
                    Events
                  </button>
                  <button
                    class="pd-toggle"
                    role="switch"
                    aria-checked={realOn}
                    disabled={!realOk}
                    onClick={() => setReal(!real)}
                    title={
                      realOk
                        ? 'Annual averages in constant 2010 US dollars, deflated by the World Bank MUV index (monthly and daily prices stay in current dollars)'
                        : 'Real prices exist for the World Bank price series (and Brent, WTI and Henry Hub through them), not for the other series or for spreads'
                    }
                  >
                    <span class="switch" aria-hidden="true" />
                    Real prices
                  </button>
                  <button
                    class="pd-toggle"
                    role="switch"
                    aria-checked={logOn}
                    disabled={!logOk}
                    onClick={() => {
                      // the chart is built again: it opens on the window in view, not on the last one a button or the address set
                      if (win) setView({ min: win.min, max: win.max });
                      setLog(!log);
                    }}
                    title={
                      logOk
                        ? 'Equal steps on the axis are equal percentage changes'
                        : 'Equal steps on the axis are equal percentage changes. Not available while a charted value is zero or negative'
                    }
                  >
                    <span class="switch" aria-hidden="true" />
                    Log scale
                  </button>
                  <button
                    class="pd-toggle"
                    role="switch"
                    aria-checked={avgOn}
                    disabled={!avgOk}
                    onClick={() => {
                      // the chart is built again: it opens on the window in view, not on the last one a button or the address set
                      if (win) setView({ min: win.min, max: win.max });
                      setAvg(!avg);
                    }}
                    title={avgOk ? `Dashed line: ${AVG_DEFINITION}. Not drawn where a month is missing` : AVG_NOT_ANNUAL}
                  >
                    <span class="switch" aria-hidden="true" />
                    {AVG_LABEL}
                  </button>
                </div>
                {unitsNone ? (
                  <div class="pdu-note">{unitsNone}</div>
                ) : (
                  <>
                    <PriceUnitRows rows={unitRows} onChoose={chooseUnit} loading={wantUnits && !unitsFile && !unitsFail} failed={unitsFail} />
                    <PriceCurrency
                      file={fxFile}
                      loading={wantFx && !fxFile && !fxFail}
                      failed={fxFail}
                      applied={ccyOn ? ccy : null}
                      onChoose={chooseCcy}
                      eligible={ccyAny}
                      stays={staged.filter((d) => !currencyEligible(d.meta)).map((d) => ({ name: d.meta.name, why: d.meta.freq === 'D' ? 'daily series' : d.meta.freq === 'A' ? 'annual series' : d.meta.unit }))}
                      firstMonth={(code: string) => (fxFile ? firstRateMonth(fxFile, code) : null)}
                    />
                  </>
                )}
              </PricePop>
              <div class="tc-ranges" role="group" aria-label="Time range">
                {shown.map((r) => (
                  <button
                    key={r.label}
                    class="tc-btn"
                    aria-pressed={rangeActive(r)}
                    disabled={!merged}
                    onClick={() => merged && setView({ min: r.seconds == null ? xMin : Math.max(xMin, xMax - r.seconds), max: xMax })}
                  >
                    {r.label}
                  </button>
                ))}
              </div>
              <form
                class={`pd-lookup${queryErr ? ' bad' : ''}`}
                onSubmit={(e) => {
                  e.preventDefault();
                  runLookup(query);
                }}
              >
                <label>
                  <span>Date</span>
                  <input
                    type="text"
                    inputMode="text"
                    value={query}
                    placeholder="e.g. Mar 2008"
                    aria-label="Date lookup: year, quarter, month or day"
                    title="A year (2008), a quarter (Q3 2008), a month (Mar 2008 or 2008-03) or a day (14 Mar 2008, 2008-03-14 or 14/03/2008)"
                    aria-invalid={queryErr}
                    autocomplete="off"
                    onInput={(e) => {
                      setQuery((e.target as HTMLInputElement).value);
                      setQueryErr(false);
                    }}
                  />
                </label>
                <button type="submit" class="tc-btn pd-go" disabled={!merged || !query.trim()}>
                  Go
                </button>
                {queryErr && <em role="alert">Not a date: the lookup reads a year, a quarter, a month or a day, as 2008, Q3 2008, Mar 2008 or 14 Mar 2008</em>}
              </form>
            </div>

            <div class="pd-chart" ref={chartBox}>
              {/* the status region is in the page, empty, before a file fails: a region that arrives with its text is announced unreliably */}
              <div role="status" class={error ? 'pd-msg' : undefined}>
                {error ? 'The price series could not be loaded.' : null}
              </div>
              {error ? null : merged ? (
                <TimeChart
                  x={merged.x}
                  series={chartSeries}
                  height={h}
                  zoom
                  yZero={false}
                  readout={false}
                  foot={false}
                  xFormat="date"
                  markers={markers}
                  onMarker={(m) => m.id && select({ kind: 'event', id: m.id })}
                  view={view}
                  onCursor={setHover}
                  onRange={(min, max) => {
                    setWin((w) => (w && Math.abs(w.min - min) < 1 && Math.abs(w.max - max) < 1 ? w : { min, max }));
                    // keep the controlled view in step so that rebasing never snaps a drag-zoom back
                    if (idxOn) setView((v) => (v && Math.abs(v.min - min) < 1 && Math.abs(v.max - max) < 1 ? v : { min, max }));
                  }}
                  summary={false}
                  logY={logOn}
                  axisLabels={axisLabels}
                  drawn={drawnShare}
                  onBuilt={(x) => {
                    chartOf.current = x;
                    playLine();
                  }}
                  ariaLabel={priceChartName({
                    series: data.map((d, i) => ({ name: d.meta.name, unit: d.meta.unit, role: roles[i] as 'own' | 'index' | 'off' })),
                    real: realOn,
                    log: logOn,
                    average: avgOn && avgList.length > 0,
                    period: win ? `${fmtTime(win.min, 'month')} to ${fmtTime(win.max, 'month')}` : undefined,
                  })}
                />
              ) : (
                <div class="pd-msg">
                  {loading ? (
                    'Loading prices…'
                  ) : staged.length > 0 && ccyOn ? (
                    `The ECB has no rate for ${ccy} in the months of ${staged.length > 1 ? 'these series' : 'this series'}`
                  ) : noSeries ? (
                    <b>No free price series for {noSeries} yet.</b>
                  ) : (
                    'No price series is charted.'
                  )}
                </div>
              )}
              {loading && merged && <span class="pd-loading">Loading…</span>}
            </div>

            <div class="pd-foot">
              {merged && (
                <>
                  <span class="pd-source">
                    {footLine(
                      data.map((d) => ({ name: d.meta.name, source: sourceOf(d.meta), freq: FREQ_WORD[d.meta.freq], start: d.meta.start, end: d.meta.end, late: stateOf(d.meta) })),
                      fxLine ? 'rates: ECB, modified by the Atlas' : '',
                    )}
                  </span>
                  <PricePop
                    name="Notes on the chart"
                    icon
                    label={<InfoIcon />}
                    title="Sources, units and marks of the chart"
                    buttonClass="pd-info"
                    popClass="pd-notes"
                    open={pop === 'notes'}
                    onToggle={(on) => setPop(on ? 'notes' : null)}
                  >
                    {openedFor && PRICE_COVERAGE_NOTE[openedFor] && data.some((d) => d.meta.k === openedFor) && <div class="pd-note">{PRICE_COVERAGE_NOTE[openedFor]}</div>}
                    {data.map((d, i) => (
                      <div key={d.meta.id} class="pd-src" style={{ '--c': colors[i] }}>
                        <i />
                        <span>
                          {d.meta.name}: {sourceLabel(d.meta.s)}
                          {d.meta.basis ? ` · ${shortBasis(withoutCredit(d.meta.basis, sources.value[d.meta.s]))}` : ''}
                          {d.meta.note ? ` · ${d.meta.note}` : ''} · {d.meta.conv ? convLine(d.meta.unit, d.meta.conv) : d.meta.unit} · {FREQ_WORD[d.meta.freq]} {d.meta.start.slice(0, 7)} to {d.meta.end.slice(0, 7)}
                          {d.gaps?.length ? ` · ${d.gaps.length} stretch${d.gaps.length === 1 ? '' : 'es'} ${d.meta.freq === 'M' ? 'with a month that has no value' : 'of more than 7 days without a quote'} left blank` : ''}
                          {stateOf(d.meta)}
                        </span>
                      </div>
                    ))}
                    {fxLine && <div class="pd-hint">{fxClosingLine(fxFile)}</div>}
                    {realOn && (
                      <div class="pd-hint">
                        Real prices: annual averages in constant 2010 US dollars, deflated by the World Bank MUV index (workbook CMO-Historical-Data-Annual, sheet "Annual Prices (Real)").
                      </div>
                    )}
                    {noFile && (
                      <div class="pd-hint">
                        <CsvAction sources={fileSources} onClick={() => undefined} title="" />
                      </div>
                    )}
                    {idxOn && (
                      <div class={forcedIndex || roles.includes('off') ? 'pd-hint pd-warn' : 'pd-hint'}>
                        {forcedIndex ? `${unitCount} different units cannot share two axes, so the chart is indexed: ` : 'Index: '}
                        each series = 100 at the start of the visible range{baseNote}; readouts and statistics stay in native units.
                        {devHint(data.find((_, i) => roles[i] === 'own')?.meta, data.find((_, i) => roles[i] === 'off')?.meta)}
                      </div>
                    )}
                    {showEvents && events.length > 0 && (
                      <div class="pd-hint pd-kinds">
                        <span>Events:</span>
                        {EVENT_KINDS.map((k) => (
                          <span key={k} style={{ '--c': EVENT_COLOR[k] }}>
                            <i />
                            {k}
                          </span>
                        ))}
                        <span>· click a marker to open the event</span>
                      </div>
                    )}
                    <div class="pd-hint">{TOUCH ? 'Touch the chart to read values · the range buttons zoom' : 'Drag to zoom · double-click resets · Esc closes'}</div>
                  </PricePop>
                </>
              )}
            </div>
          </div>

          <aside class="pd-side">
            <div class={`pd-stats${statsWide ? ' pd-stats-wide' : ''}`} aria-label="Statistics for the visible range">
              {data.length <= 1 ? (
                <>
                  <div class="pd-stats-head">
                    {fs ? (
                      <>
                        <b>{fs.meta.name}</b>
                        <span>
                          {stats ? `${stats.first.d} to ${stats.last.d}` : 'no data in view'} · {sourceOf(fs.meta)}
                        </span>
                      </>
                    ) : (
                      <span>Visible range</span>
                    )}
                  </div>
                  {stats && fs && (
                    <div class="pd-tiles">
                      <Tile label="Last" value={<LastPrice d={fs} win={win} last={stats.last.v} />} unit={fs.meta.unit} sub={stats.last.d} />
                      <Tile
                        label="Change"
                        value={stats.change == null ? '—' : fmtPct(stats.change)}
                        tone={stats.change == null ? undefined : stats.change >= 0 ? 'up' : 'down'}
                        sub={`since ${stats.first.d}`}
                      />
                      <Tile label="Low" value={fmtSeriesValue(fs.meta, stats.min.v)} unit={fs.meta.unit} sub={stats.min.d} />
                      <Tile label="High" value={fmtSeriesValue(fs.meta, stats.max.v)} unit={fs.meta.unit} sub={stats.max.d} />
                      {volat && (
                        <Tile
                          wide
                          label={VOL_LABEL}
                          title={VOL_TITLE}
                          value={volat.vol ? fmtVolatility(volat.vol.value) : '—'}
                          unit={volat.vol ? VOL_UNIT : undefined}
                          sub={
                            volat.vol
                              ? `${FREQ_WORD[fs.meta.freq]} returns, ${fmtObsDate(volat.vol.first, fs.meta.freq)} to ${fmtObsDate(volat.vol.last, fs.meta.freq)}`
                              : volat.note
                          }
                        />
                      )}
                    </div>
                  )}
                </>
              ) : (
                <>
                  <div class="pd-st-g pd-st-cols">
                    <span>Last</span>
                    <span>Change</span>
                    <span>Low</span>
                    <span>High</span>
                  </div>
                  {data.map((d, i) => {
                    const st = allStats[i];
                    return (
                      <div class={`pd-st${i === fi ? ' on' : ''}`} key={d.meta.id} style={{ '--c': colors[i] }} title={sourceOf(d.meta)}>
                        <div class="pd-st-h">
                          <i />
                          <b>{d.meta.name}</b>
                          <small class="num" title={d.meta.unit}>{d.meta.unit}</small>
                        </div>
                        {st ? (
                          <div class="pd-st-g">
                            <span>
                              <b class="num"><LastPrice d={d} win={win} last={st.last.v} /></b>
                              <small>{st.last.d}</small>
                            </span>
                            <span>
                              <b class={`num${st.change == null ? '' : st.change >= 0 ? ' up' : ' down'}`}>{st.change == null ? '—' : fmtPct(st.change)}</b>
                              <small>since {st.first.d}</small>
                            </span>
                            <span>
                              <b class="num">{fmtSeriesValue(d.meta, st.min.v)}</b>
                              <small>{st.min.d}</small>
                            </span>
                            <span>
                              <b class="num">{fmtSeriesValue(d.meta, st.max.v)}</b>
                              <small>{st.max.d}</small>
                            </span>
                          </div>
                        ) : (
                          <div class="pd-st-none">no data in view</div>
                        )}
                      </div>
                    );
                  })}
                </>
              )}
            </div>

            {ready && fs && <SeasonalBlock d={fs} color={colors[fi]} win={win} />}

            <div class="pd-read" aria-live="polite" ref={readBox}>
              <div class="pd-read-head">
                <span>{hoverRows ? 'At cursor' : lookup ? `Lookup · ${lookupLabel(lookup.parsed)}` : 'Readout'}</span>
                {lookup && !hoverRows && (
                  <button
                    class="pd-clear"
                    onClick={() => {
                      setLookup(null);
                      setQuery('');
                    }}
                  >
                    Clear
                  </button>
                )}
              </div>
              {lookupBlock ? (
                lookupBlock.map((r) => (
                  <div class="pd-row" key={r.id} style={{ '--c': r.color }}>
                    <i />
                    <span>
                      <b>{r.name}</b>
                      {r.pre && <em> · {r.pre}</em>}
                      {r.value != null && (
                        <>
                          {' · '}
                          {r.label}{' '}
                          <b class="num pd-val">
                            {r.value} {r.unit}
                          </b>
                          {r.change && <> · {r.change}</>}
                        </>
                      )}
                      {r.detail && <> · {r.detail}</>}
                      {r.value != null && <> · {r.source}</>}
                      {r.post && <em> · {r.post}</em>}
                      {r.offer && r.offer.length > 0 && lookup && (
                        <span class="pd-offers">
                          {r.offerLead ?? `Other ${lowerName(commodityMeta(r.k)?.name ?? r.k)} series with data for ${lookupLabel(lookup.parsed)}:`}
                          {r.offer.map((m) => (
                            <button
                              key={m.id}
                              class="pd-offer"
                              disabled={full}
                              title={full ? `The chart holds ${MAX_SERIES} series at most: this one is added once another is removed` : 'Adds this series to the chart'}
                              onClick={() => addSeries(m.id)}
                            >
                              {full ? '' : '+ '}
                              {m.name} · {FREQ_WORD[m.freq]}, {m.start.slice(0, 4)} to {m.end.slice(0, 4)}
                            </button>
                          ))}
                        </span>
                      )}
                    </span>
                  </div>
                ))
              ) : (
                <div class="pd-empty">The readout gives the exact value under the pointer, or for a year, a quarter, a month or a day typed in the Date field (2008, Q3 2008 or 14 Mar 2008).</div>
              )}
            </div>
            {ready && <BasisBlock data={data} colors={colors} avg={avgOn && avgList.length > 0} />}
            <div class="pd-hint">
              <PriceStatusLine />
            </div>
          </aside>
        </div>
      )}
      {everOpen && board && (
        <PriceBoard
          onClose={() => setBoard(false)}
          onOpen={(id) => {
            // a row chosen with Enter: the row goes with the board, and the focus goes to the explorer (the rule of a price result of the Search)
            const byKey = keyboardActivated();
            priceSeries.value = [id];
            setUnits({});
            resetView.current = true;
            setNoSeries(null);
            setFocus(0);
            setLookup(null);
            setQuery('');
            setBoard(false);
            if (byKey && rootRef.current) focusWhenVisible(rootRef.current);
          }}
        />
      )}
    </section>
  );
}

/** Two arrows away from each other, or towards each other while the full height is on. */
function HeightIcon({ on }: { on: boolean }) {
  return (
    <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
      <path d={on ? 'M7 1v4.4M4.6 3.3L7 5.7l2.4-2.4M7 13V8.6M4.6 10.7L7 8.3l2.4 2.4' : 'M7 6V1.4M4.6 3.7L7 1.3l2.4 2.4M7 8v4.6M4.6 10.3L7 12.7l2.4-2.4'} />
    </svg>
  );
}

function InfoIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round">
      <circle cx="8" cy="8" r="6.6" />
      <path d="M8 7.4v3.8M8 4.9v.1" />
    </svg>
  );
}

interface Row {
  id: string;
  /** commodity (or 'freight') of the series */
  k: string;
  name: string;
  color: string;
  unit: string;
  source: string;
  /** what the value is: "14 Mar 2008", "Mar 2008 monthly average", "2008 average" */
  label: string | null;
  value: string | null;
  /** low, high and count of a period */
  detail: string | null;
  /** caveat stated before the value (no data, not published yet) and after it (previous trading day, partial period) */
  pre: string | null;
  post: string | null;
  /** series of the same commodity that cover the date asked */
  offer?: PriceMeta[];
  /** words that introduce the offer, when it is not the default */
  offerLead?: string;
  /** a daily series with too few quotes in the period asked for it to stand for the period */
  sparse?: boolean;
  /** the figure as a number, and its change on the same period one year earlier ("+74% on Jul 2007") */
  num?: number;
  change?: string;
}

/**
 * The source of a figure: its registry name, and for a converted series the Atlas conversion that was made; given the date of the observation
 * (`at`), a series converted to a currency names the rate or rates of that month ("ECB average of Oct 2026, 1 EUR = 1.1202 USD").
 */
const sourceOf = (m: PriceMeta, at?: number): string => {
  const rates = at != null && m.conv?.ccy ? rateNote(m.conv.ccy, at) : null;
  return sourceLabel(m.s) + (m.conv ? ` · ${convLabel(m.conv)}${rates ? `: ${rates}` : ''}` : '');
};
/** The series as the source publishes it, for the questions that are about the source: the last month of a converted series is the last month with a rate. */
const publishedMeta = (m: PriceMeta): PriceMeta => (m.conv?.ccy ? { ...m, start: m.conv.ccy.publishedStart, end: m.conv.ccy.publishedEnd } : m);
/** Why a series with no month that has a rate is not drawn: the first month the currency has a rate, or the last one of the file. */
function noRateTitle(m: PriceMeta, code: string, file: RatesFile): string {
  const first = firstRateMonth(file, code);
  if (first && m.end.slice(0, 7) < first) return `The ECB has no rate for ${code} before ${monthLabel(first)}`;
  if (m.start.slice(0, 7) > file.to) return `The ECB has no rate for ${code} after ${monthLabel(file.to)}, the latest month of its average`;
  return `The ECB has no rate for ${code} in the months of this series`;
}
const plural = (n: number, w: string) => `${n} ${w}${n === 1 ? '' : 's'}`;
/** "14 Mar 2008" for a daily quote; "Mar 2008 monthly average" for a monthly price ("monthly value" for an index, "annual unit value" for a unit value): the words of lib/priceWords.ts. */
const obsLabel = (d: LoadedSeries, i: number) => {
  const f = d.meta.freq;
  const year = new Date(d.x[i] * 1000).getUTCFullYear();
  if (f === 'A') return `${year} ${annualWord(d.meta)}`;
  return fmtObsDate(d.x[i], f) + (f !== 'M' ? '' : ` ${monthlyWord(d.meta)}`);
};
const monthlyWord = (m: PriceMeta) => priceWords(m).monthly;

/**
 * What an indexed chart does with the deviation series (two exist, in two units): the first keeps its unit on the right
 * axis, the other has no axis left and is not drawn.
 */
function devHint(own?: PriceMeta, off?: PriceMeta): string {
  let s = own ? ` ${own.name}: not indexed (it crosses zero), right axis in ${own.unit}.` : '';
  if (off) s += ` ${off.name}: not drawn (it crosses zero too, and no axis is left for its unit).`;
  return s;
}

/**
 * What a figure of a series with years of twelve identical monthly values is: said next to the value, as what is
 * observed. The source may publish one price a year there, or a price that did not move (gold reads 35.00 in 1960 to
 * 1967): only the iron ore row of the source says "annual contract prices", and that is its own annual series.
 */
function annualNote(m: PriceMeta, year: number): string | null {
  const run = annualRun(m, year);
  if (!run) return null;
  const mf = monthlyFrom(m);
  const lead = mf != null && run[0] === Number(m.start.slice(0, 4));
  return `unchanged all year: the twelve monthly values of ${year} are identical${lead ? `; the values differ from month to month from ${mf}` : ''}`;
}

/** Caveats of one observation: an annual value in a monthly series, a month the source estimates. */
function obsCaveats(d: LoadedSeries, i: number): string[] {
  const out: string[] = [];
  if (d.meta.freq === 'M') {
    const a = annualNote(d.meta, new Date(d.x[i] * 1000).getUTCFullYear());
    if (a) out.push(a);
  }
  if (d.meta.freq !== 'D' && inEstimate(d.meta, d.x[i])) out.push('estimated by the source');
  return out;
}

function blankRow(d: LoadedSeries, color: string): Row {
  return { id: d.meta.id, k: d.meta.k, name: d.meta.name, color, unit: d.meta.unit, source: sourceOf(d.meta), label: null, value: null, detail: null, pre: null, post: null };
}

/** Wording for a date outside the series. `asked` names the date or period ("Nov 2026", "21 Nov 2026"). */
function outside(d: LoadedSeries, row: Row, kind: 'before' | 'after', i: number, asked: string, askedStart: number): Row {
  const f = d.meta.freq;
  // a series converted to a currency stops where the rates start or end, while the published series may go on: the words say which it is
  const c = d.meta.conv?.ccy;
  if (c && kind === 'before' && c.publishedStart < c.first) return { ...row, pre: `no exchange rate before ${monthLabel(c.first)}` };
  if (c && kind === 'after' && c.publishedEnd > c.last) return { ...row, pre: `no exchange rate after ${monthLabel(c.last)}, the latest month of the ECB's average` };
  if (kind === 'before') return { ...row, pre: `no data before ${fmtObsDate(d.x[i], f)}, the start of this series` };
  // a past date just after the last value is a publication lag, not the end of the series: show the latest value, named as such
  const lag = askedStart - obsEnd(d.x[i], f);
  if (askedStart * 1000 <= Date.now() && lag <= (f === 'D' ? 14 : 92) * DAY_S)
    return { ...row, pre: `${asked} is not published yet`, label: `latest: ${obsLabel(d, i)}`, value: fmtSeriesValue(d.meta, d.v[i]), source: sourceOf(d.meta, d.x[i]) };
  return { ...row, pre: `no data after ${fmtObsDate(d.x[i], f)}, the latest value of this series` };
}

/** The row of an average under the cursor: the average at that date where it has one, and the Atlas as its source (the source publishes the observations, not the mean). */
function averageRowAt(a: LoadedSeries, color: string, t: number): Row | null {
  const o = observationAt(a, a.meta.freq, t);
  if ((o.kind !== 'exact' && o.kind !== 'period') || a.v[o.i] == null) return null;
  return { ...blankRow(a, color), source: `computed by the Atlas from ${sourceOf(a.meta)}`, label: fmtObsDate(a.x[o.i], a.meta.freq), value: fmtSeriesValue(a.meta, a.v[o.i]) };
}

/** The value at one day (lookup by day, or the chart cursor): see observationAt for the rules. */
function rowAt(d: LoadedSeries, color: string, t: number): Row {
  const row = blankRow(d, color);
  const f = d.meta.freq;
  const o = observationAt(d, f, t);
  if (o.kind === 'missing') return { ...row, pre: 'no value at this date' };
  if (o.kind === 'before' || o.kind === 'after') return outside(d, row, o.kind, o.i, fmtObsDate(t, f), t);
  const notes = obsCaveats(d, o.i);
  const out = { ...row, label: obsLabel(d, o.i), value: fmtSeriesValue(d.meta, d.v[o.i]), num: d.v[o.i] ?? undefined, post: notes.length ? notes.join(' · ') : null, source: sourceOf(d.meta, d.x[o.i]) };
  if (o.kind !== 'previous') return out;
  const gap = Math.round((t - d.x[o.i]) / DAY_S);
  const day = `${WEEKDAY[new Date(t * 1000).getUTCDay()]} ${fmtObsDate(t, 'D')}`;
  return { ...out, post: gap <= 5 ? `previous trading day: no quote on ${day}` : `last quote before ${day}, ${gap} days earlier (gap in the series)` };
}

/** Average, low and high over the named year, quarter or month. */
function periodRow(d: LoadedSeries, color: string, p: ParsedDate): Row {
  const row = blankRow(d, color);
  const f = d.meta.freq;
  const b = seriesBounds(d);
  if (!b) return { ...row, pre: 'no value at this date' };
  const name = lookupLabel(p);
  const t1 = lookupEnd(p);
  const dataEnd = obsEnd(d.x[b.last], f);
  if (t1 <= d.x[b.first]) return outside(d, row, 'before', b.first, name, p.t);
  if (p.t >= dataEnd) return outside(d, row, 'after', b.last, name, p.t);
  const st = periodStats(d, p.t, t1 - 1);
  if (!st) return { ...row, pre: `no observations in ${name}` };
  // what is missing from the period: a late start, an early end (often a period still running), or gaps
  const caveats: string[] = [];
  // daily series: a year that opens or closes on a holiday or a weekend is not a partial year
  const slack = f === 'D' ? 5 * DAY_S : 0;
  if (d.x[b.first] > p.t + slack) caveats.push(`the series starts ${fmtObsDate(d.x[b.first], f)}`);
  if (dataEnd < t1 - slack) caveats.push(`data to ${fmtObsDate(d.x[b.last], f)}${t1 * 1000 > Date.now() ? ', period not finished' : ''}`);
  if (f === 'M') {
    const from = new Date(Math.max(p.t, d.x[b.first]) * 1000);
    const to = new Date(Math.min(t1, dataEnd) * 1000);
    const months = (to.getUTCFullYear() - from.getUTCFullYear()) * 12 + to.getUTCMonth() - from.getUTCMonth();
    if (st.n < months) caveats.push(`${st.n} of ${months} months have a value`);
  }
  // monthly series: months that are annual values or estimates of the source
  let annualMonths = 0;
  let estMonths = 0;
  let months = 0;
  if (f === 'M') {
    for (let t = Math.max(p.t, d.x[b.first]); t < Math.min(t1, dataEnd); ) {
      const dt = new Date(t * 1000);
      months++;
      if (annualRun(d.meta, dt.getUTCFullYear())) annualMonths++;
      if (inEstimate(d.meta, t)) estMonths++;
      t = Date.UTC(dt.getUTCFullYear(), dt.getUTCMonth() + 1, 1) / 1000;
    }
  }
  const allAnnual = months > 0 && annualMonths === months;
  if (annualMonths && !allAnnual) caveats.push(`${plural(annualMonths, 'month')} of ${months} are in years whose twelve monthly values are identical`);
  // a daily series with far fewer quotes than the period has trading days does not stand for the period
  const expected = f === 'D' ? { month: 21, quarter: 63, year: 252 }[p.precision as 'month' | 'quarter' | 'year'] : undefined;
  const sparse = expected != null && st.n < expected * 0.7;
  if (estMonths) caveats.push(`${plural(estMonths, 'month')} estimated by the source`);
  const post = [
    allAnnual ? annualNote(d.meta, new Date(Math.max(p.t, d.x[b.first]) * 1000).getUTCFullYear()) : null,
    sparse ? `the source has a quote on only ${st.n} of about ${expected} trading days: this average does not stand for the period` : null,
    caveats.length ? `partial period: ${caveats.join('; ')}` : null,
  ]
    .filter(Boolean)
    .join(' · ') || null;
  if (f === 'M' && p.precision === 'month') return { ...row, label: obsLabel(d, st.min.i), value: fmtSeriesValue(d.meta, st.avg), num: st.avg, post, source: sourceOf(d.meta, d.x[st.min.i]) };
  const on = (i: number) => fmtObsDate(d.x[i], f);
  return {
    ...row,
    // the source publishes the observations, not this average
    source: allAnnual ? row.source : `average computed by the atlas from ${row.source}${d.meta.conv?.ccy ? ', each month at the ECB average rate of its own' : ''}`,
    label: allAnnual
      ? `${name} value, unchanged all year`
      : f === 'M'
        ? `${name} average of ${plural(st.n, monthlyWord(d.meta))}`
        : `${name} average`,
    value: fmtSeriesValue(d.meta, st.avg),
    num: st.avg,
    detail: allAnnual ? null : `low ${fmtSeriesValue(d.meta, st.min.v)} (${on(st.min.i)}) · high ${fmtSeriesValue(d.meta, st.max.v)} (${on(st.max.i)})${f === 'M' ? '' : ` · ${plural(st.n, 'daily price')}`}`,
    post,
    sparse,
  };
}

/** The same day, month, quarter or year one year earlier. */
function yearBefore(p: ParsedDate): ParsedDate {
  const d = new Date(p.t * 1000);
  return { ...p, t: Date.UTC(d.getUTCFullYear() - 1, d.getUTCMonth(), d.getUTCDate()) / 1000 };
}

/** Adds "+74% on Jul 2007": the figure against the same period a year earlier, from the same series (arithmetic on the published values). */
function withYoy(d: LoadedSeries, row: Row, p: ParsedDate): Row {
  if (row.num == null || row.pre) return row;
  const q = yearBefore(p);
  let prev: number | null = null;
  if (p.precision === 'day' || isAnnualSeries(d.meta)) {
    const o = observationAt(d, d.meta.freq, q.t);
    if (o.kind === 'exact' || o.kind === 'period' || (o.kind === 'previous' && d.x[o.i] > q.t - 7 * DAY_S)) prev = d.v[o.i];
  } else {
    const st = periodStats(d, q.t, lookupEnd(q) - 1);
    // a daily average over a handful of quotes is not a reference
    const enough = d.meta.freq !== 'D' || st == null || st.n >= { month: 15, quarter: 44, year: 176, day: 1 }[q.precision];
    prev = st && enough ? st.avg : null;
  }
  if (prev == null || !(prev > 0) || row.num < 0 || /deviation/i.test(d.meta.unit)) return row;
  // a monthly series answers a day with its month: the reference is the same month a year before
  const label = isAnnualSeries(d.meta) ? String(new Date(q.t * 1000).getUTCFullYear()) : p.precision === 'day' && d.meta.freq === 'M' ? fmtObsDate(q.t, 'M') : lookupLabel(q);
  return { ...row, change: `${fmtPct((row.num / prev - 1) * 100)} on ${label}` };
}

/** Last, change, low and high of one series over the visible window. */
function windowStats(fs: LoadedSeries, win: Win) {
  const lo = lowerBound(fs.x, win.min - 1);
  let first = -1;
  let last = -1;
  let mn = -1;
  let mx = -1;
  for (let i = lo; i < fs.x.length && fs.x[i] <= win.max + 1; i++) {
    const v = fs.v[i];
    if (v == null) continue;
    if (first < 0) first = i;
    last = i;
    if (mn < 0 || v < fs.v[mn]!) mn = i;
    if (mx < 0 || v > fs.v[mx]!) mx = i;
  }
  if (first < 0) return null;
  const f = fs.meta.freq;
  const d = (i: number) => fmtObsDate(fs.x[i], f);
  // a deviation from a trend or an average has no change in percent (it crosses zero)
  const change = fs.v[first]! !== 0 && !/deviation/i.test(fs.meta.unit) ? (fs.v[last]! / fs.v[first]! - 1) * 100 : null;
  return {
    last: { v: fs.v[last]!, d: d(last) },
    first: { d: d(first) },
    change,
    min: { v: fs.v[mn]!, d: d(mn) },
    max: { v: fs.v[mx]!, d: d(mx) },
    n: last - first + 1,
  };
}

type SeasonalModule = typeof import('./SeasonalFold');

/**
 * The fold "Seasonal pattern" for the focused series over the window in view: closed on load, open or closed as a state of this block
 * alone (never stored, never in the address). The fold's body is a file of its own, read the first time the fold opens; an annual series
 * and a deviation series (it crosses zero) have no pattern and the fold is a line that says so.
 */
function SeasonalBlock({ d, color, win }: { d: LoadedSeries; color: string; win: Win | null }) {
  const [open, setOpen] = useState(false);
  const [body, setBody] = useState<SeasonalModule | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (!open || body || failed) return;
    import('./SeasonalFold').then(setBody, () => setFailed(true));
  }, [open]);
  if (d.meta.freq === 'A') return <div class="pd-fold pd-fold-none">{SEASON_NOT_ANNUAL}</div>;
  if (isDeviation(d.meta)) return <div class="pd-fold pd-fold-none">{SEASON_NOT_DEVIATION}</div>;
  const Fold = body?.default;
  return (
    <details class="pd-fold" open={open} onToggle={(e) => setOpen((e.currentTarget as HTMLDetailsElement).open)}>
      <summary>{SEASON_LABEL}</summary>
      {open && failed && <div class="pdf-none">The seasonal pattern could not be loaded</div>}
      {open && Fold && win && (
        <Fold name={d.meta.name} color={color} x={d.x} v={d.v} freq={d.meta.freq} annual={d.meta.annual} win={win} source={sourceLabel(d.meta.s)} />
      )}
    </details>
  );
}

/**
 * What each charted price measures and when that changed, read from the source's own description. A series that is a unit value or an index
 * is not a price (lib/priceWords.ts): when one is charted, the heading says "series".
 */
function BasisBlock({ data, colors, avg }: { data: LoadedSeries[]; colors: string[]; avg: boolean }) {
  const noted = data.some((d) => d.meta.basis || d.meta.breaks?.length || d.meta.annual?.length || d.meta.est?.length || d.meta.at?.length);
  if (!noted && !avg) return null;
  const word = data.some((d) => d.meta.kind) ? 'series' : 'price';
  return (
    <div class="pd-basis" aria-label={`What each ${word} measures`}>
      <div class="pd-read-head">
        <span>{`What the ${word} measures`}</span>
      </div>
      {noted && <div class="pd-bs-key">Thin lines on the chart mark a change of basis, grey bands years whose twelve monthly values are identical, amber bands months the source estimates; a label at the top of the chart names the one at the point being read.</div>}
      {avg && <div class="pd-bs-key">The dashed line is the {AVG_DEFINITION}.</div>}
      {noted && data.map((d, i) => {
        const m = d.meta;
        const mf = monthlyFrom(m);
        const inner = (m.annual ?? []).filter((r) => !(mf != null && r[0] === Number(m.start.slice(0, 4))));
        const runs = (l: [number, number][]) => l.map((r) => (r[0] === r[1] ? r[0] : `${r[0]} to ${r[1]}`)).join(', ');
        return (
          <div class="pd-bs" key={m.id} style={{ '--c': colors[i] }}>
            <b>
              <i />
              {m.name}
            </b>
            {m.basis && <p>{m.basis}</p>}
            {!!m.at?.length && (
              <p class="pd-bs-at">
                Quoted at{' '}
                {m.at.slice(0, 2).map((a, j) => (
                  <span key={a.id}>
                    {j > 0 && ', '}
                    <button class="port-link" title={`Opens the asset page of ${a.n}`} onClick={() => select({ kind: 'infra', id: a.id, layer: a.t })}>
                      {a.n}
                    </button>
                  </span>
                ))}
              </p>
            )}
            {!!m.breaks?.length && (
              <ul>
                {[...m.breaks].reverse().map((b) => (
                  <li key={b.at}>
                    <b class="num">{eventDate(b.at)}</b> {b.now}
                    {b.before && <em> (before: {b.before})</em>}
                  </li>
                ))}
              </ul>
            )}
            {mf != null && (
              <p>
                {m.start.slice(0, 4)} to {mf - 1}: the twelve monthly values of each year are identical (the source may publish one price a year, or the price did not move). They differ from month to month from {mf}.
              </p>
            )}
            {inner.length > 0 && <p>Twelve identical monthly values in each year of: {runs(inner)}.</p>}
            {!!m.est?.length && (
              <p>
                Estimated by the source:{' '}
                {m.est
                  .map((r) => {
                    const [a, b] = m.freq === 'A' ? [r[0].slice(0, 4), r[1].slice(0, 4)] : [eventDate(r[0]), eventDate(r[1])];
                    return a === b ? a : `${a} to ${b}`;
                  })
                  .join(', ')}
                .
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}

/** The share of the plot on which the curves are drawn at the moment: 1 but for the second after the window has opened. */
const drawnShare = signal(1);

/**
 * The last price of a series in view. While the curves are being drawn, the price at the end of its own curve stands in its place; the last
 * price keeps its width from the first moment, so that nothing moves, and is the only one that assistive technology reads.
 */
function LastPrice({ d, win, last }: { d: LoadedSeries; win: Win | null; last: number }) {
  const share = drawnShare.value;
  const text = fmtSeriesValue(d.meta, last);
  const price = share < 1 && win ? priceAtShare(d, win, share) : null;
  if (price == null) return <>{text}</>;
  return (
    <span class="pd-count">
      <span>{text}</span>
      <span aria-hidden="true">{countText(text, price)}</span>
    </span>
  );
}

function Tile(props: { label: string; value: ComponentChildren; unit?: string; sub: string; tone?: 'up' | 'down'; title?: string; wide?: boolean }) {
  return (
    <div class={props.wide ? 'pd-tile pd-tile-wide' : 'pd-tile'} title={props.title}>
      <div class="pd-tile-l">{props.label}</div>
      <div class={`pd-tile-v num${props.tone ? ' ' + props.tone : ''}`}>
        {props.value}
        {props.unit && <wbr />}
        {props.unit && <small title={props.unit}>{props.unit}</small>}
      </div>
      <div class="pd-tile-s num">{props.sub}</div>
    </div>
  );
}

function Picker(props: { meta: PriceMeta[]; ids: string[]; onPick: (id: string) => void; onRemove: (id: string) => void }) {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState('');
  const wrap = useRef<HTMLSpanElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const full = props.ids.length >= MAX_SERIES;

  useEffect(() => {
    if (!open) return;
    setTimeout(() => input.current?.focus(), 0);
    const down = (e: PointerEvent) => {
      if (!wrap.current?.contains(e.target as Node)) setOpen(false);
    };
    const key = (e: KeyboardEvent) => {
      // a layer the focus is in (a Controls dropdown, the Search, the About window) takes its own press
      if (e.key === 'Escape' && !e.defaultPrevented && !holdsOwnEscape(e.target as Element)) {
        // the press is taken: the Options or notes window, whose own handler may run after this one, leaves it (the DOM no longer shows the picker by then)
        e.preventDefault();
        e.stopPropagation();
        setOpen(false);
        (wrap.current?.querySelector('.pd-add') as HTMLElement | null)?.focus();
      }
    };
    document.addEventListener('pointerdown', down);
    document.addEventListener('keydown', key, true);
    return () => {
      document.removeEventListener('pointerdown', down);
      document.removeEventListener('keydown', key, true);
    };
  }, [open]);

  const spreads = useMemo(() => spreadMetas(props.meta), [props.meta]);
  const groups = useMemo(() => {
    const needle = q.trim().toLowerCase();
    const match = (m: PriceMeta) => !needle || `${m.name} ${commodityMeta(m.k)?.name ?? ''} ${m.unit} ${m.id}`.toLowerCase().includes(needle);
    const out: { fam: PriceGroup | 'spread'; items: PriceMeta[] }[] = [];
    for (const fam of GROUP_ORDER) {
      const items = props.meta.filter((m) => !m.hidden && groupOf(m) === fam && match(m));
      if (items.length) out.push({ fam, items });
    }
    const sp = spreads.filter(match);
    if (sp.length) out.push({ fam: 'spread', items: sp });
    return out;
  }, [props.meta, spreads, q]);

  const option = (m: PriceMeta) => {
    const sel = props.ids.includes(m.id);
    // at the limit nothing is replaced silently: the other series are disabled until one is removed
    const blocked = full && !sel;
    return (
      <button
        key={m.id}
        role="option"
        aria-selected={sel}
        class="pd-opt"
        disabled={blocked}
        title={[m.basis, blocked ? `The chart holds ${MAX_SERIES} series at most: another is removed first` : sel ? 'In the chart: chosen again, it is removed' : ''].filter(Boolean).join(' · ') || undefined}
        onClick={() => {
          if (sel) {
            // removing at the limit keeps the list open, to pick the replacement
            if (props.ids.length > 1) props.onRemove(m.id);
            if (!full) setOpen(false);
          } else {
            props.onPick(m.id);
            setOpen(false);
          }
        }}
      >
        <span class="pd-opt-name">
          {m.name}
          <small>{commodityMeta(m.k)?.name ?? m.k}</small>
          {m.basis && <em class="pd-opt-basis">{shortBasis(m.basis)}</em>}
        </span>
        <span class="pd-opt-meta num">
          {m.unit} · {FREQ_WORD[m.freq]} {m.start.slice(0, 4)}
          {m.closed ? ` to ${m.end.slice(0, 4)} · closed` : ''}
        </span>
        {sel && <span class="pd-check" aria-hidden="true">✓</span>}
      </button>
    );
  };

  return (
    <span class="pd-pick" ref={wrap}>
      <button
        class="pd-add"
        aria-haspopup="listbox"
        aria-expanded={open}
        title={full ? `The chart holds ${MAX_SERIES} series at most: another is added once one is removed` : undefined}
        onClick={() => {
          // a search left from the last visit would hide the series shown and the note about the limit
          if (!open) setQ('');
          setOpen(!open);
        }}
      >
        <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
          <path d="M6 1v10M1 6h10" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
        </svg>
        {full ? `Series ${MAX_SERIES}/${MAX_SERIES}` : 'Add series'}
      </button>
      {open && (
        <div class="pd-pop" role="dialog" aria-label="Price series picker">
          <input
            ref={input}
            type="search"
            class="pd-search"
            placeholder="Series, e.g. copper, TTF, USD/t"
            aria-label="Search price series"
            value={q}
            onInput={(e) => setQ((e.target as HTMLInputElement).value)}
          />
          {full && (
            <div class="pd-max" role="status">
              The chart holds {MAX_SERIES} series at most; another is added once one of the series shown is removed.
            </div>
          )}
          <div class="pd-list" role="listbox" aria-multiselectable="true" aria-label="Price series">
            {full && !q.trim() && (
              <div>
                <div class="pd-fam">Shown now · chosen again, a series is removed</div>
                {props.ids.map((id) => findMeta(id, props.meta)).map((m) => m && option(m))}
              </div>
            )}
            {groups.length === 0 && <div class="pd-empty">No series match.</div>}
            {groups.map((g) => (
              <div key={g.fam}>
                <div class="pd-fam" style={{ color: g.fam === 'index' || g.fam === 'spread' ? undefined : INK[g.fam] }}>
                  {g.fam === 'spread' ? SPREAD_GROUP : GROUP_LABEL[g.fam]}
                </div>
                {g.items.map(option)}
              </div>
            ))}
          </div>
        </div>
      )}
    </span>
  );
}
