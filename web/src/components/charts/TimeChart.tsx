/**
 * Reusable uPlot time-series wrapper in the Abyssal style.
 * x = unix timestamps in seconds. Supports lines, stacked areas, bars, a crosshair
 * readout (instead of uPlot's legend), event markers (hover lists every event under the
 * cursor, a click opens one), range buttons, drag-to-zoom (double-click resets) and a
 * "jump to date" month input.
 */
import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import type { ReadonlySignal } from '@preact/signals';
import type uPlot from 'uplot';
import { fmt, fmtEst, TOUCH } from '../../lib/format';
import { summary, summaryEach, tableOf, windowOf, type TextInput } from '../../lib/chartText';
import { ChartTable } from './ChartTable';
import { HUES, UI } from '../../lib/palette';
import { axisNum, logSplits, tickLabels } from '../../lib/logAxis';
import '../../styles/timechart.css';

export interface TimeSeries {
  label: string;
  values: (number | null)[];
  color: string;
  /** y scale: 'y2' draws against a second axis on the right (default 'y') */
  scale?: 'y' | 'y2';
  /**
   * x ranges (seconds, [last point before, first point after]) over which the line is not drawn: the source has no
   * observation there. A point left alone between two ranges is drawn as a dot. Without it nulls are joined.
   */
  gaps?: [number, number][];
  /** each value holds until the next observation (annual values), instead of a sloping line */
  step?: boolean;
  /** a stroke pattern in px (dash, gap, ...), so that a series is told from a neighbour of near colour without the colour; the readout's sample takes it too */
  dash?: number[];
}

export interface TimeMarker {
  /** seconds */
  t: number;
  /** optional end (seconds) draws a shaded band */
  end?: number;
  title: string;
  color?: string;
  /**
   * dense event sets: a thin line with a small top mark instead of the flag, and a period drawn as a
   * ribbon along the bottom of the plot instead of a full-height shade, so that it hides nothing
   */
  subtle?: boolean;
  /** opaque key handed back to onMarker; a marker without one is not clickable */
  id?: string;
  /** short qualifier shown after the title in the hover list (e.g. the kind of event) */
  tag?: string;
  /** a period (needs `end`) drawn as a plain tint over the plot, with no line or flag, still listed on hover */
  shade?: boolean;
  /** the tint of a shaded period, two hex digits of alpha appended to its colour (default 26, 15 percent) */
  shadeAlpha?: string;
}

export interface TimeRange {
  label: string;
  /** window length in seconds, ending at the last point; null = all data */
  seconds: number | null;
}

export type XFormat = 'year' | 'month' | 'date';

export interface TimeChartProps {
  x: number[];
  series: TimeSeries[];
  unit?: string;
  height?: number;
  stacked?: boolean;
  bars?: boolean;
  markers?: TimeMarker[];
  ranges?: TimeRange[];
  /** label of the range applied initially (default: last of `ranges`, or all) */
  defaultRange?: string;
  zoom?: boolean;
  jump?: boolean;
  xFormat?: XFormat;
  /** show a total in the readout (stacked mode default true) */
  showTotal?: boolean;
  /** decimals hint for the readout; default smart formatting */
  ariaLabel?: string;
  /** writes each value of the readout, the total's too, instead of the atlas's number format; with it a total over a point where no series has a value reads "—", not zero */
  readoutFormat?: (v: number) => string;
  /** y axis includes zero for positive data (default true); false fits the visible window (prices) */
  yZero?: boolean;
  /** built-in crosshair readout (default true) */
  readout?: boolean;
  /** per point of `x`: the value is an Atlas estimate, read out with two significant digits and named as one */
  estimated?: boolean[];
  /** "Drag to zoom" footer hint (default true when zoom is on) */
  foot?: boolean;
  /** controlled x window (seconds); applied on mount, on data change and whenever it changes */
  view?: { min: number; max: number } | null;
  /** called whenever the visible x window changes (zoom, ranges, view) */
  onRange?: (min: number, max: number) => void;
  /** called with the cursor index into `x` (null = cursor left the plot) */
  onCursor?: (i: number | null) => void;
  /** called when a marker that has an `id` is clicked */
  onMarker?: (m: TimeMarker) => void;
  /** a paragraph for assistive technology after the chart: what the series shows over the window (default true; a chart of one series, a stack, or several series with summaryEach has one) */
  summary?: boolean;
  /** several series that are not stacked, each told apart by its label: the paragraph is then one run of words for each series, led by its label, with that series' own first and last month, latest, lowest and highest */
  summaryEach?: boolean;
  /** written before every date of that paragraph ("week of " for weekly points) */
  datePrefix?: string;
  /** a table of every point after the paragraph, for assistive technology only (never painted; refused over MAX_TABLE_ROWS points); the annual charts and the monthly chart of a lane ask for one */
  table?: boolean;
  /** per point of `x`: what the table says of that point (its Note column) */
  notes?: (string | undefined)[];
  /** the vertical scale (and the second one) is logarithmic, base 10; ignored for bars and stacked areas. The caller has checked that every value is above zero */
  logY?: boolean;
  /** the unit written along each vertical axis (y: the left one, y2: the right one) */
  axisLabels?: { y?: string; y2?: string };
  /** the share of the plot, from its left edge, on which the series are drawn (default 1, all of it), for a caller that draws them once from left to right; the axes, the grid and the markers are whole at every moment, and the cursor reads every point */
  drawn?: ReadonlySignal<number>;
  /** called each time the chart has been built, before it is drawn, with the x values it holds */
  onBuilt?: (x: number[]) => void;
}

export const DAY = 86400;
export const YEAR = 365.25 * DAY;

const SANS = '11px "Inter Tight Variable", "Inter Tight", system-ui, sans-serif';
const AXIS_TEXT = UI.ink2;
const GRID = 'rgba(20, 38, 74, 0.08)';
const AXIS_LINE = 'rgba(20, 38, 74, 0.28)';
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
/** x-axis labels, day first like every other date of the site (uPlot's default writes 3/14). */
const DATE_AXIS = [
  [365 * DAY, '{YYYY}', null, null, null, null, null, null, 1],
  [28 * DAY, '{MMM}', '\n{YYYY}', null, null, null, null, null, 1],
  [DAY, '{D} {MMM}', '\n{YYYY}', null, null, null, null, null, 1],
  [3600, '{HH}:{mm}', '\n{D} {MMM} {YYYY}', null, '\n{D} {MMM}', null, null, null, 1],
];

/** Pointer tolerance around a point marker, CSS px. */
const HIT = 5;
/** Period ribbons along the bottom of the plot: height, gap and number of rows, CSS px. */
const RIBBON = { h: 3, gap: 2, rows: 4 };
/** Rows of the hover list before "+ n more". */
const MK_ROWS = 5;

interface Band {
  m: TimeMarker;
  x1: number;
  x2: number;
  row: number;
}

/** Ribbon rows for subtle periods: each takes the lowest row free at its start (CSS px along x). */
function layoutBands(u: uPlot, markers: TimeMarker[]): Band[] {
  const ends: number[] = [];
  const out: Band[] = [];
  const list = markers.filter((m) => m.subtle && m.end != null).sort((a, b) => a.t - b.t);
  for (const m of list) {
    const x1 = u.valToPos(m.t, 'x');
    const x2 = Math.max(x1 + 2, u.valToPos(m.end!, 'x'));
    let row = ends.findIndex((e) => e <= x1 - 2);
    if (row < 0) row = ends.length < RIBBON.rows ? ends.length : ends.indexOf(Math.min(...ends));
    ends[row] = x2;
    out.push({ m, x1, x2, row });
  }
  return out;
}
/** Top of a ribbon row, CSS px from the top of the plot area. */
const ribbonTop = (plotH: number, row: number) => plotH - (row + 1) * (RIBBON.h + RIBBON.gap);

/**
 * Markers under the pointer: point events first (nearest first), then the periods that contain it
 * (most recent first). A long period therefore never hides the events inside it.
 */
function markersAt(u: uPlot, markers: TimeMarker[], left: number): TimeMarker[] {
  const pts: { m: TimeMarker; d: number }[] = [];
  const spans: TimeMarker[] = [];
  for (const m of markers) {
    const x1 = u.valToPos(m.t, 'x');
    if (m.end == null) {
      if (Math.abs(left - x1) <= HIT) pts.push({ m, d: Math.abs(left - x1) });
    } else {
      const x2 = u.valToPos(m.end, 'x');
      if (left >= Math.min(x1, x2) - 2 && left <= Math.max(x1, x2) + 2) spans.push(m);
    }
  }
  pts.sort((a, b) => a.d - b.d);
  spans.sort((a, b) => b.t - a.t);
  return [...pts.map((p) => p.m), ...spans];
}

/** The marker a click at (left, top) opens: the nearest point event, else the period whose ribbon is under the pointer. */
function clickTarget(u: uPlot, markers: TimeMarker[], left: number, top: number): TimeMarker | null {
  const pt = markersAt(u, markers, left).find((m) => m.end == null && m.id);
  if (pt) return pt;
  const plotH = u.over.clientHeight;
  for (const b of layoutBands(u, markers)) {
    const y = ribbonTop(plotH, b.row);
    if (b.m.id && left >= b.x1 - 2 && left <= b.x2 + 2 && top >= y - 3 && top <= y + RIBBON.h + 3) return b.m;
  }
  return null;
}

export function fmtTime(t: number, f: XFormat): string {
  const d = new Date(t * 1000);
  const y = d.getUTCFullYear();
  if (f === 'year') return String(y);
  if (f === 'month') return `${MON[d.getUTCMonth()]} ${y}`;
  return `${d.getUTCDate()} ${MON[d.getUTCMonth()]} ${y}`;
}

/** "2026-02" / "2026-02-14" / "2026" -> seconds (UTC). */
export function parseDate(s: string): number {
  const [y, m = '1', d = '1'] = s.split('-');
  return Date.UTC(Number(y), Number(m) - 1, Number(d)) / 1000;
}

/** End of a period given as "2026", "2026-02" or "2026-02-14": its last day ("2022-11" ends on 30 Nov). */
export function parseEnd(s: string): number {
  const [y, m, d] = s.split('-');
  if (d) return parseDate(s);
  if (m) return Date.UTC(Number(y), Number(m), 0) / 1000;
  return Date.UTC(Number(y), 11, 31) / 1000;
}

export function TimeChart(props: TimeChartProps) {
  const { x, series, stacked, bars, markers, ranges, zoom = !bars, jump } = props;
  const xf: XFormat = props.xFormat ?? 'date';
  const height = props.height ?? 170;
  const host = useRef<HTMLDivElement>(null);
  const uref = useRef<uPlot | null>(null);
  const expected = useRef<[number, number] | null>(null);
  const [idx, setIdx] = useState<number | null>(null);
  const [mk, setMk] = useState<TimeMarker[]>([]);
  const [mkHot, setMkHot] = useState<TimeMarker | null>(null);
  const initial = props.defaultRange ?? (ranges && ranges.length ? ranges[ranges.length - 1].label : undefined);
  const [active, setActive] = useState<string | null>(initial ?? null);
  // the window the chart shows, for the summary; tied to the `x` it was read from so that another series never inherits it
  const [win, setWin] = useState<{ x: number[]; w: [number, number] } | null>(null);
  const markersRef = useRef<TimeMarker[]>([]);
  markersRef.current = markers ?? [];
  const cbRef = useRef({ onRange: props.onRange, onCursor: props.onCursor, onMarker: props.onMarker, view: props.view, drawn: props.drawn, onBuilt: props.onBuilt });
  cbRef.current = { onRange: props.onRange, onCursor: props.onCursor, onMarker: props.onMarker, view: props.view, drawn: props.drawn, onBuilt: props.onBuilt };
  const yZero = props.yZero !== false;
  const hasY2 = series.some((s) => s.scale === 'y2');
  const logY = !!props.logY && !bars && !stacked;
  const labelY = props.axisLabels?.y;
  const labelY2 = props.axisLabels?.y2;

  const xMin = x[0];
  const xMax = x[x.length - 1];

  const data = useMemo(() => {
    const cols: (number | null)[][] = [];
    if (stacked) {
      const acc = x.map(() => 0);
      const cum = series.map((s) => s.values.map((v, i) => (acc[i] += v ?? 0)));
      // draw the tallest (total) first so lower layers paint over it
      for (let i = cum.length - 1; i >= 0; i--) cols.push(cum[i]);
    } else for (const s of series) cols.push(s.values);
    return [x, ...cols] as uPlot.AlignedData;
  }, [x, series, stacked]);

  const window_ = (u: uPlot, seconds: number | null) => {
    const mn = seconds == null ? xMin : Math.max(xMin, xMax - seconds);
    expected.current = [mn, xMax];
    u.setScale('x', { min: mn, max: xMax });
  };

  const applyRange = (label: string | null) => {
    const u = uref.current;
    if (!u) return;
    const r = ranges?.find((r) => r.label === label);
    window_(u, r ? r.seconds : null);
  };

  useEffect(() => {
    const el = host.current;
    if (!el || !x.length) return;
    let cancelled = false;
    let cleanup: (() => void) | null = null;
    // uPlot is loaded on demand so it stays out of the initial bundle
    Promise.all([import('uplot'), import('uplot/dist/uPlot.min.css')]).then(([mod]) => {
      if (cancelled) return;
      const uPlot = mod.default;
      const drawOrder = stacked ? [...series].reverse() : series;
      const yRange = (mn: number, mx: number): [number, number] => {
        if (!yZero && !stacked && !bars) {
          const pad = (mx - mn) * 0.08 || Math.abs(mx) * 0.05 || 1;
          return [mn - pad, mx + pad];
        }
        return [stacked || bars || mn > 0 ? Math.min(0, mn) : mn, mx + (mx - Math.min(0, mn)) * 0.08 || 1];
      };
      // uPlot's own log range would round out to whole decades (5,000 to 15,000 would become 1,000 to 100,000)
      const logRange = (_u: uPlot, mn: number, mx: number): [number, number] => [mn / 1.08, mx * 1.08];
      // the unit along the axis: uPlot adds the label's own size to the axis, so the tick labels keep the width they have
      const axisLab = (label?: string) => (label ? { label, labelSize: 14, labelFont: SANS } : {});
      // on a log axis uPlot hands null ticks to `values`: tickLabels lets them through
      const logAxis = logY ? { splits: (_u: uPlot, _ai: number, mn: number, mx: number) => logSplits(mn, mx), filter: (_u: uPlot, sp: number[]) => sp, space: 20 } : {};
      const stepGuess = x.length > 1 ? (xMax - xMin) / (x.length - 1) : YEAR;
      let cut = false;
      const opts: uPlot.Options = {
        width: Math.max(220, el.clientWidth),
        height,
        padding: [8, 6, 0, 0],
        legend: { show: false },
        cursor: {
          drag: { x: zoom, y: false, setScale: zoom },
          points: { size: 7, width: 2, fill: UI.white },
          bind: { dblclick: () => null },
        },
        select: { show: zoom, left: 0, top: 0, width: 0, height: 0 },
        scales: {
          x: {
            time: true,
            range: bars ? (_u, mn, mx) => [mn - stepGuess / 2, mx + stepGuess / 2] : undefined,
          },
          y: logY ? { distr: 3, log: 10, range: logRange } : { range: (_u, mn, mx) => yRange(mn, mx) },
          ...(hasY2 ? { y2: logY ? { distr: 3, log: 10, range: logRange } : { range: (_u: uPlot, mn: number, mx: number) => yRange(mn, mx) } } : {}),
        },
        axes: [
          {
            stroke: AXIS_TEXT,
            font: SANS,
            grid: { stroke: GRID, width: 1 },
            ticks: { show: false },
            border: { show: true, stroke: AXIS_LINE, width: 1 },
            size: 40,
            gap: 2,
            ...(xf === 'year' ? { values: (_u: uPlot, sp: number[]) => sp.map((v) => String(new Date(v * 1000).getUTCFullYear())) } : { values: DATE_AXIS }),
          },
          {
            stroke: AXIS_TEXT,
            font: SANS,
            grid: { stroke: GRID, width: 1 },
            ticks: { show: false },
            border: { show: true, stroke: AXIS_LINE, width: 1 },
            size: 40,
            gap: 4,
            ...axisLab(labelY),
            ...logAxis,
            values: (_u: uPlot, sp: (number | null)[]) => tickLabels(sp, axisNum),
          },
          ...(hasY2
            ? [
                {
                  scale: 'y2',
                  side: 1,
                  stroke: AXIS_TEXT,
                  font: SANS,
                  grid: { show: false },
                  ticks: { show: false },
                  border: { show: true, stroke: AXIS_LINE, width: 1 },
                  size: 44,
                  gap: 4,
                  ...axisLab(labelY2),
                  ...logAxis,
                  values: (_u: uPlot, sp: (number | null)[]) => tickLabels(sp, axisNum),
                } as uPlot.Axis,
              ]
            : []),
        ],
        series: [
          {},
          ...drawOrder.map((s) => {
            const gaps = s.gaps?.length ? s.gaps : null;
            // a point between two gaps has no neighbour to be joined to: it is drawn as a dot
            const alone = new Set<number>();
            if (gaps) for (let g = 1; g < gaps.length; g++) if (gaps[g][0] === gaps[g - 1][1]) alone.add(gaps[g][0]);
            return {
              label: s.label,
              scale: s.scale ?? 'y',
              stroke: s.color,
              width: bars ? 0 : 1.5,
              ...(s.dash ? { dash: s.dash } : {}),
              fill: bars ? s.color + 'cc' : stacked ? s.color + '55' : undefined,
              points: gaps && alone.size
                ? {
                    show: true,
                    size: 3,
                    fill: s.color,
                    width: 0,
                    filter: (u: uPlot) => {
                      const xs = u.data[0];
                      const out: number[] = [];
                      for (let i = 0; i < xs.length; i++) if (alone.has(xs[i] as number)) out.push(i);
                      return out;
                    },
                  }
                : { show: false },
              spanGaps: !gaps,
              ...(gaps
                ? { gaps: (u: uPlot) => gaps.map(([a, b]) => [u.valToPos(a, 'x', true), u.valToPos(b, 'x', true)] as [number, number]) }
                : {}),
              paths: bars ? uPlot.paths.bars!({ size: [0.72, 60], radius: 0.15 }) : s.step ? uPlot.paths.stepped!({ align: 1 }) : undefined,
            };
          }),
        ],
        hooks: {
          setCursor: [
            (u) => {
              const i = u.cursor.idx;
              setIdx(i == null ? null : i);
              cbRef.current.onCursor?.(i == null ? null : i);
              const left = u.cursor.left;
              const top = u.cursor.top;
              const hits = left != null && left >= 0 ? markersAt(u, markersRef.current, left) : [];
              setMk((prev) => (prev.length === hits.length && prev.every((m, k) => m === hits[k]) ? prev : hits));
              const hot = cbRef.current.onMarker && left != null && left >= 0 && top != null ? clickTarget(u, markersRef.current, left, top) : null;
              setMkHot(hot);
              u.over.style.cursor = hot ? 'pointer' : '';
            },
          ],
          setScale: [
            (u, key) => {
              if (key !== 'x') return;
              cbRef.current.onRange?.(u.scales.x.min ?? xMin, u.scales.x.max ?? xMax);
              const wmin = u.scales.x.min ?? xMin;
              const wmax = u.scales.x.max ?? xMax;
              setWin((p) => (p && p.x === x && Math.abs(p.w[0] - wmin) < 1 && Math.abs(p.w[1] - wmax) < 1 ? p : { x, w: [wmin, wmax] }));
              const e = expected.current;
              if (e && Math.abs((u.scales.x.min ?? 0) - e[0]) < 1 && Math.abs((u.scales.x.max ?? 0) - e[1]) < 1) return;
              setActive(null);
            },
          ],
          // between the axes and the series: the series are cut where the caller has drawn them to, and `draw` takes the cut away
          drawAxes: [
            (u) => {
              const share = cbRef.current.drawn?.peek() ?? 1;
              cut = share < 1;
              if (!cut) return;
              u.ctx.save();
              u.ctx.beginPath();
              u.ctx.rect(0, 0, u.bbox.left + u.bbox.width * share, u.ctx.canvas.height);
              u.ctx.clip();
            },
          ],
          draw: [
            (u) => {
              const ctx = u.ctx;
              if (cut) ctx.restore();
              const { left, top, width, height: h } = u.bbox;
              const dpr = devicePixelRatio || 1;
              ctx.save();
              ctx.beginPath();
              ctx.rect(left, top, width, h);
              ctx.clip();
              // subtle periods: ribbons along the bottom, so that a long one covers no point marker
              for (const b of layoutBands(u, markersRef.current)) {
                ctx.fillStyle = (b.m.color ?? HUES.red) + 'd9';
                ctx.fillRect(left + b.x1 * dpr, top + ribbonTop(h / dpr, b.row) * dpr, Math.max(2 * dpr, (b.x2 - b.x1) * dpr), RIBBON.h * dpr);
              }
              for (const m of markersRef.current) {
                if (m.subtle && m.end != null) continue;
                const c = m.color ?? HUES.red;
                const x1 = u.valToPos(m.t, 'x', true);
                if (m.shade && m.end != null) {
                  ctx.fillStyle = c + (m.shadeAlpha ?? '26');
                  ctx.fillRect(x1, top, Math.max(1, u.valToPos(m.end, 'x', true) - x1), h);
                  continue;
                }
                if (m.end != null) {
                  const x2 = u.valToPos(m.end, 'x', true);
                  ctx.fillStyle = c + '1f';
                  ctx.fillRect(x1, top, Math.max(1, x2 - x1), h);
                }
                ctx.strokeStyle = c + (m.subtle ? '8c' : 'cc');
                ctx.lineWidth = dpr;
                ctx.setLineDash([3 * dpr, 3 * dpr]);
                ctx.beginPath();
                ctx.moveTo(x1, top);
                ctx.lineTo(x1, top + h);
                ctx.stroke();
                ctx.setLineDash([]);
                ctx.fillStyle = c;
                if (m.subtle) ctx.fillRect(x1 - 2 * dpr, top, 4 * dpr, 4 * dpr);
                else {
                  ctx.beginPath();
                  ctx.moveTo(x1 - 4 * dpr, top);
                  ctx.lineTo(x1 + 4 * dpr, top);
                  ctx.lineTo(x1, top + 7 * dpr);
                  ctx.fill();
                }
              }
              ctx.restore();
            },
          ],
        },
      };
      const u = new uPlot(opts, data, el);
      uref.current = u;
      u.over.addEventListener('dblclick', () => {
        setActive(initial ?? null);
        window_(u, ranges?.find((r) => r.label === initial)?.seconds ?? null);
      });
      // touch: a tap or a drag on the chart moves the cursor and shows the readout
      const touchRead = (ev: TouchEvent) => {
        const t = ev.touches[0];
        if (!t) return;
        const r = u.over.getBoundingClientRect();
        u.setCursor({ left: Math.max(0, Math.min(r.width, t.clientX - r.left)), top: Math.max(0, Math.min(r.height, t.clientY - r.top)) });
      };
      u.over.addEventListener('touchstart', touchRead, { passive: true });
      u.over.addEventListener('touchmove', touchRead, { passive: true });
      u.over.addEventListener('mouseleave', () => {
        cbRef.current.onCursor?.(null);
        setIdx(null);
        setMk([]);
        setMkHot(null);
      });
      // a click (not the end of a drag-zoom) on a marker opens it
      let downX = 0;
      u.over.addEventListener('mousedown', (ev) => {
        downX = ev.clientX;
      });
      u.over.addEventListener('click', (ev) => {
        const cb = cbRef.current.onMarker;
        if (!cb || Math.abs(ev.clientX - downX) > 3) return;
        const r = u.over.getBoundingClientRect();
        const hit = clickTarget(u, markersRef.current, ev.clientX - r.left, ev.clientY - r.top);
        if (hit) cb(hit);
      });
      const v0 = cbRef.current.view;
      if (v0) {
        expected.current = [v0.min, v0.max];
        u.setScale('x', { min: v0.min, max: v0.max });
      } else if (initial) {
        const r = ranges?.find((r) => r.label === initial);
        if (r) window_(u, r.seconds);
      }
      cbRef.current.onBuilt?.(x);
      const ro = new ResizeObserver(() => {
        const w = el.clientWidth;
        if (w > 0 && Math.abs(w - u.width) > 1) u.setSize({ width: w, height });
      });
      ro.observe(el);
      // the axes are canvas text: if the sans was not loaded at the first draw, draw once more when it is
      let gone = false;
      if (typeof document !== 'undefined' && document.fonts?.ready) {
        document.fonts.ready.then(() => {
          if (!gone && uref.current === u) u.redraw(true, true);
        });
      }
      cleanup = () => {
        gone = true;
        ro.disconnect();
        u.destroy();
        if (uref.current === u) uref.current = null;
      };
    });
    return () => {
      cancelled = true;
      cleanup?.();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data, height, bars, stacked, zoom, xf, yZero, hasY2, logY, labelY, labelY2]);

  // controlled window
  const vmin = props.view?.min;
  const vmax = props.view?.max;
  useEffect(() => {
    const u = uref.current;
    if (!u || vmin == null || vmax == null) return;
    if (Math.abs((u.scales.x.min ?? 0) - vmin) < 1 && Math.abs((u.scales.x.max ?? 0) - vmax) < 1) return;
    expected.current = [vmin, vmax];
    u.setScale('x', { min: vmin, max: vmax });
    setActive(null);
  }, [vmin, vmax]);

  // the caller draws the series further: the same lines, drawn again up to another place
  useEffect(() => props.drawn?.subscribe(() => uref.current?.redraw(false)), [props.drawn]);

  // redraw when markers change (e.g. loaded after the chart)
  useEffect(() => {
    uref.current?.redraw(false);
  }, [markers]);

  const jumpTo = (v: string) => {
    const u = uref.current;
    if (!u || !v) return;
    const c = parseDate(v) + 15 * DAY;
    const cur = (u.scales.x.max ?? xMax) - (u.scales.x.min ?? xMin);
    const extent = xMax - xMin;
    const w = cur >= extent * 0.8 ? Math.max(extent * 0.15, 90 * DAY) : cur;
    let mn = c - w / 2;
    let mx = c + w / 2;
    if (mn < xMin) [mn, mx] = [xMin, xMin + w];
    if (mx > xMax) [mn, mx] = [xMax - w, xMax];
    mn = Math.max(xMin, mn);
    mx = Math.min(xMax, mx);
    expected.current = [mn, mx];
    u.setScale('x', { min: mn, max: mx });
    setActive(null);
  };

  const i = idx ?? (x.length ? x.length - 1 : null);
  const live = idx != null;
  const unit = props.unit ? ` ${props.unit}` : '';
  const total = stacked && props.showTotal !== false && i != null ? series.reduce((a, s) => a + (s.values[i] ?? 0), 0) : null;
  const jumpMin = x.length ? new Date(xMin * 1000).toISOString().slice(0, 7) : undefined;
  const jumpMax = x.length ? new Date(xMax * 1000).toISOString().slice(0, 7) : undefined;
  const hasTools = (ranges && ranges.length > 0) || jump;
  const name = props.ariaLabel ?? [...series.map((s) => s.label), props.unit].filter(Boolean).join(', ');
  const wantText = props.summary !== false && x.length > 0 && (series.length === 1 || (!!stacked && props.showTotal !== false) || !!props.summaryEach);
  const text = useMemo(() => {
    if (!wantText) return '';
    // before uPlot has loaded the window is the one the props ask for
    let w: [number, number] = win && win.x === x ? win.w : [xMin, xMax];
    if (!(win && win.x === x)) {
      const r = ranges?.find((r) => r.label === initial);
      if (props.view) w = [props.view.min, props.view.max];
      else if (r && r.seconds != null) w = [Math.max(xMin, xMax - r.seconds), xMax];
    }
    const ix = windowOf(x, w[0], w[1]);
    const input: TextInput = {
      x,
      series,
      from: ix ? ix[0] : 0,
      to: ix ? ix[1] : -1,
      total: !!stacked && props.showTotal !== false,
      est: props.estimated,
      unit: props.unit,
      datePrefix: props.datePrefix,
      num: (v, i) => (props.readoutFormat ? props.readoutFormat(v) : fmtEst(v, !!props.estimated?.[i])),
      numTotal: (v) => (props.readoutFormat ? props.readoutFormat(v) : fmt(v)),
      date: (t) => fmtTime(t, xf),
    };
    return props.summaryEach && series.length > 1 ? summaryEach(input) : summary(input);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [wantText, win, x, series, stacked, props.showTotal, props.estimated, props.unit, props.datePrefix, props.readoutFormat, props.summaryEach, props.view?.min, props.view?.max, initial, xf]);

  const tab = useMemo(
    () =>
      props.table
        ? tableOf({
            x,
            series: series.map((s) => ({ label: props.unit ? `${s.label}, ${props.unit}` : s.label, values: s.values })),
            total: !!stacked && props.showTotal !== false,
            notes: props.notes,
            head: xf === 'year' ? 'Year' : 'Date',
            num: (v, i) => (props.readoutFormat ? props.readoutFormat(v) : fmtEst(v, !!props.estimated?.[i])),
            numTotal: (v) => (props.readoutFormat ? props.readoutFormat(v) : fmt(v)),
            date: (t) => fmtTime(t, xf),
          })
        : null,
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [props.table, x, series, stacked, props.showTotal, props.notes, props.estimated, props.unit, props.readoutFormat, xf],
  );

  return (
    <div class="tc">
      {hasTools && (
        <div class="tc-tools">
          {ranges && ranges.length > 0 && (
            <div class="tc-ranges" role="group" aria-label="Time range">
              {ranges.map((r) => (
                <button
                  key={r.label}
                  class="tc-btn"
                  aria-pressed={active === r.label}
                  onClick={() => {
                    setActive(r.label);
                    applyRange(r.label);
                  }}
                >
                  {r.label}
                </button>
              ))}
            </div>
          )}
          {jump && (
            <label class="tc-jump" title="Jump to a month">
              <span>Go to</span>
              <input type="month" min={jumpMin} max={jumpMax} onChange={(e) => jumpTo((e.target as HTMLInputElement).value)} />
            </label>
          )}
        </div>
      )}
      {props.readout !== false && (
      <div class="tc-readout" aria-live="off">
        {i != null && x[i] != null ? (
          <>
            <span class="tc-date num">{fmtTime(x[i], xf)}</span>
            {series.map((s) => (
              <span class="tc-item" key={s.label}>
                {s.dash ? (
                  <svg class="tc-dash" viewBox="0 0 12 4" aria-hidden="true">
                    <line x1="0" y1="2" x2="12" y2="2" stroke={s.color} stroke-width="1.5" stroke-dasharray={s.dash.join(' ')} />
                  </svg>
                ) : (
                  <i style={{ background: s.color }} />
                )}
                <span class="tc-lab">{s.label}</span>
                <b class="num">{s.values[i] == null ? '—' : props.readoutFormat ? props.readoutFormat(s.values[i]) : fmtEst(s.values[i], !!props.estimated?.[i])}</b>
              </span>
            ))}
            {total != null && (
              <span class="tc-item tc-total">
                <span class="tc-lab">Total</span>
                <b class="num">{props.readoutFormat ? (series.some((s) => s.values[i] != null) ? props.readoutFormat(total) : '—') : fmt(total)}</b>
              </span>
            )}
            {unit && <span class="tc-unit">{props.unit}</span>}
            {props.estimated?.[i] && <span class="tc-hint">Atlas estimate</span>}
            {!live && series.length > 0 && <span class="tc-hint">latest</span>}
          </>
        ) : null}
      </div>
      )}
      <div class="tc-mk" style={{ visibility: mk.length ? 'visible' : 'hidden' }}>
        {mk.length ? (
          <div class="tc-mk-list">
            {mk.slice(0, MK_ROWS).map((m, k) => (
              <div class="tc-mk-row" key={k}>
                <i style={{ background: m.color ?? HUES.red }} />
                <span>
                  {m.title}
                  {m.tag && <small> · {m.tag}</small>}
                  {m === mkHot && <small> · click to open</small>}
                </span>
              </div>
            ))}
            {mk.length > MK_ROWS && <div class="tc-mk-row tc-mk-more">+ {mk.length - MK_ROWS} more: zoom in to separate them</div>}
          </div>
        ) : (
          ' '
        )}
      </div>
      <div ref={host} class="tc-plot" style={{ height: `${height}px` }} role="img" aria-label={name} />
      {text && <p class="sr-only">{text}</p>}
      {tab && <ChartTable caption={name} table={tab} />}
      {zoom && props.foot !== false && (
        <div class="tc-foot">{TOUCH ? 'Touch the chart to read values · the range buttons zoom' : 'Drag to zoom · double-click to reset'}</div>
      )}
    </div>
  );
}
