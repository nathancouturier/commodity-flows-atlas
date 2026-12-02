/**
 * The body of the price drawer's "Seasonal pattern" fold: twelve points (January first) of the index of each calendar month against the
 * year's level, with a line at 100, for the focused series over the window in view. The drawer holds the fold itself (a closed
 * <details>, its state local to the drawer) and loads this file with import() the first time it opens. The series colour comes in as a
 * prop and goes through the CSS variable --c (styles/drawers.css); the rest is currentColor and the page's variables. Nothing is stored.
 */
import { useMemo, useState } from 'preact/hooks';
import { SEASON_MEASURE, SEASON_NONE, seasonalReading } from '../lib/priceAnalysis';

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const LETTER = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'];

// the drawing: a box of W x H units, the points inside the margins (the letters of the months below)
const W = 240;
const H = 52;
const PAD_X = 12;
const TOP = 5;
const BASE = 38;
/** the line at 100 stays in view: the scale spans the pattern and 100, and never less than this many points */
const MIN_SPAN = 4;

export interface SeasonalProps {
  name: string;
  /** the series colour, as the drawer gives it to its other lines */
  color: string;
  x: number[];
  v: (number | null)[];
  freq: 'D' | 'M' | 'A';
  /** the runs of calendar years of twelve identical monthly values */
  annual?: [number, number][];
  /** the window in view, in seconds */
  win: { min: number; max: number };
  /** the source of the series, as the drawer words it */
  source: string;
}

const one = (q: number) => q.toFixed(1);

export default function SeasonalFold(p: SeasonalProps) {
  const read = useMemo(() => seasonalReading(p.x, p.v, p.freq, p.annual, p.win), [p.x, p.v, p.freq, p.annual, p.win.min, p.win.max]);
  const [at, setAt] = useState<number | null>(null);
  const pat = read.pattern;
  if (!pat) return <div class="pdf-none">{SEASON_NONE[read.none]}</div>;

  const lo = Math.min(100, ...pat.index);
  const hi = Math.max(100, ...pat.index);
  const mid = (lo + hi) / 2;
  const span = Math.max(hi - lo, MIN_SPAN);
  const px = (m: number) => PAD_X + (m * (W - 2 * PAD_X)) / 11;
  const py = (q: number) => BASE - ((q - (mid - span / 2)) / span) * (BASE - TOP);
  const pts = pat.index.map((q, m) => `${px(m).toFixed(1)},${py(q).toFixed(1)}`).join(' ');
  let top = 0;
  let bottom = 0;
  pat.index.forEach((q, m) => {
    if (q > pat.index[top]) top = m;
    if (q < pat.index[bottom]) bottom = m;
  });
  const label = `${p.name}, index of each month against the year's level: highest ${MON[top]} ${one(pat.index[top])}, lowest ${MON[bottom]} ${one(pat.index[bottom])}, 100 being no seasonal effect`;
  // a pointer or a touch gives the nearest month
  const point = (e: PointerEvent) => {
    const r = (e.currentTarget as SVGElement).getBoundingClientRect();
    const u = ((e.clientX - r.left) / r.width) * W;
    setAt(Math.max(0, Math.min(11, Math.round(((u - PAD_X) * 11) / (W - 2 * PAD_X)))));
  };

  return (
    <div class="pdf" style={{ '--c': p.color }}>
      <svg class="pdf-svg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} onPointerMove={point} onPointerDown={point} onPointerLeave={(e) => e.pointerType === 'mouse' && setAt(null)}>
        <line class="pdf-100" x1={PAD_X} x2={W - PAD_X} y1={py(100)} y2={py(100)} />
        {at != null && <line class="pdf-guide" x1={px(at)} x2={px(at)} y1={TOP - 2} y2={BASE + 2} />}
        <polyline class="pdf-line" points={pts} />
        {pat.index.map((q, m) => (
          <circle key={m} class={at === m ? 'pdf-dot on' : 'pdf-dot'} cx={px(m)} cy={py(q)} r={at === m ? 3 : 2} />
        ))}
        {LETTER.map((c, m) => (
          <text key={m} class="pdf-mon" x={px(m)} y={H - 3} text-anchor="middle">
            {c}
          </text>
        ))}
      </svg>
      <p class="sr-only">{pat.index.map((q, m) => `${MON[m]} ${one(q)}`).join(', ')}</p>
      <div class="pdf-at num">{at != null ? `${MON[at]} ${one(pat.index[at])}` : ' '}</div>
      <div class="pdf-cap">
        {p.name} · {SEASON_MEASURE} · {pat.years} years, {pat.first} to {pat.last} · computed by the Atlas from {p.source}
      </div>
    </div>
  );
}
