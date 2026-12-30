/**
 * Data freshness: a cleaned view of data/_status/updates.json, the file the scheduled jobs write
 * (pipeline/common/status.py). Only dates and a health flag leave this module: the raw error
 * messages of the status file are never copied.
 */
import { load, loadOptional } from './data';

// The file is machine-written, but nothing here may break on a value of the wrong type: each field is
// checked where it is read.
interface RawEntry {
  last_success?: unknown;
  data_to?: unknown;
  consecutive_failures?: unknown;
  discards?: unknown;
  alert_after?: unknown;
  state?: unknown;
}
interface RawStatus {
  updated?: unknown;
  sources?: unknown;
}

const str = (v: unknown): string | null => (typeof v === 'string' && v ? v : null);
const count = (v: unknown, d: number): number => (typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : d);
const obj = (v: unknown): Record<string, unknown> => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {});

/**
 * ok, stale, failing: from the dates and the failure count. retrying: no check has succeeded yet and the runs of its own that
 * failed (those whose data were dropped left out) are fewer than the alert threshold. manual: the source is fetched by hand on
 * purpose, so a failed scheduled check is not a fault. unconfigured: an optional series that needs a key nobody set.
 */
export type Health = 'ok' | 'retrying' | 'stale' | 'failing' | 'manual' | 'unconfigured';

/** The badge text of each health in the freshness table. */
export const HEALTH_LABEL: Record<Health, string> = {
  ok: 'On time',
  retrying: 'Retrying',
  stale: 'Stale',
  failing: 'Check failing',
  manual: 'Checked by hand',
  unconfigured: 'Not configured',
};

export interface Freshness {
  /** key in updates.json */
  key: string;
  /** ids in sources.json this job feeds (the first one names the row) */
  sources: string[];
  /** end of the data, ready to display; null when the status file does not date it (annual sources) */
  dataTo: string | null;
  /** release of the source in use ("2026 edition", "Version 202601"), when the status file gives one */
  release: string | null;
  /** date of the last successful check (ISO), null when there never was one */
  checked: string | null;
  health: Health;
  /** why the row is stale or failing, in plain words */
  why?: string;
  /** the last scheduled check did not complete, and the runs of its own that failed (those whose data were dropped left out) are below the alert threshold */
  retrying: boolean;
}


export interface StatusView {
  /** last write of the status file (ISO) */
  updated: string | null;
  rows: Freshness[];
  /** last rebuild of the commodity pages and country profiles (ISO) */
  rebuilt: string | null;
  /** BACI release in use, e.g. "202601" */
  baciVersion: string | null;
  /** date of the last successful FAOSTAT check (ISO) */
  faoChecked: string | null;
  /** last successful rebuild of the disruption banners (ISO) */
  alertsBuilt: string | null;
}

/** How the job dates its source: an end of data (day, month) or a release (the annual sources). */
type Kind = 'day' | 'month' | 'month-lag3' | 'month-lag4' | 'edition' | 'publisher-update' | 'marketing-year' | 'year' | 'none';

interface Tracked {
  key: string;
  sources: string[];
  kind: Kind;
  /** days without a successful check before the row is late: two scheduled runs missed, plus a margin */
  maxAge: number;
  /** fetched by hand: CEPII refuses the cloud runners, so the scheduled check is expected to fail */
  manual?: boolean;
  /** only fetched when a key is set: nothing is recorded without one */
  optional?: boolean;
}

// The price job runs every Wednesday evening (and Thursday morning) and the PortWatch job every Wednesday; the annual job runs on the 15th of
// each month, and checks FAOSTAT and WNA, each by itself, only when its last check is 80 days old, or when its record carries a failure (.github/workflows).
const WEEKLY = 16;
const MONTHLY = 64;
const TRACKED: Tracked[] = [
  { key: 'eia-spot', sources: ['eia-spot'], kind: 'day', maxAge: WEEKLY },
  { key: 'wb-pink', sources: ['wb-pink'], kind: 'month', maxAge: WEEKLY },
  { key: 'bls', sources: ['bls'], kind: 'month', maxAge: WEEKLY },
  { key: 'dallasfed', sources: ['dallasfed'], kind: 'month', maxAge: WEEKLY },
  { key: 'nyfed', sources: ['nyfed'], kind: 'month', maxAge: WEEKLY },
  { key: 'ecb-fx', sources: ['ecb-fx'], kind: 'month', maxAge: WEEKLY },
  { key: 'usda-fgis', sources: ['usda-fgis'], kind: 'day', maxAge: WEEKLY },
  { key: 'portwatch', sources: ['portwatch'], kind: 'day', maxAge: WEEKLY },
  { key: 'portwatch-port-traffic', sources: ['portwatch-port-traffic'], kind: 'day', maxAge: WEEKLY },
  { key: 'baci', sources: ['baci'], kind: 'year', maxAge: MONTHLY, manual: true },
  { key: 'usgs-mcs', sources: ['usgs-mcs'], kind: 'edition', maxAge: MONTHLY },
  { key: 'usda-psd', sources: ['usda-psd'], kind: 'marketing-year', maxAge: MONTHLY },
  { key: 'eia-intl', sources: ['eia-intl'], kind: 'publisher-update', maxAge: MONTHLY },
  // the same reading takes the FAO's fertiliser file (SOURCES_OF in pipeline/common/changes.py). The row names the crop file alone: the year it gives is that of
  // the figures of its sources, and the urea table made from the other file can stand on an earlier year (fertilizer_year in build_commodities.py)
  { key: 'faostat', sources: ['faostat'], kind: 'none', maxAge: 80 + MONTHLY },
  { key: 'wna', sources: ['wna'], kind: 'none', maxAge: 80 + MONTHLY },
  // Eurostat publishes a month about 46 days after it ends and the job reads on the 15th: month M is on the site from the run of the 15th of M+2
  // or M+3, so the row is late only from the 18th of M+4 (the 15th is the day of the reading, and the site is republished after the job's commit)
  { key: 'customs-comext', sources: ['eurostat-comext'], kind: 'month-lag4', maxAge: MONTHLY },
  // the US Census Bureau posts a month about 35 days after it ends: late only from the 18th of M+3
  { key: 'customs-census', sources: ['census-trade-monthly'], kind: 'month-lag3', maxAge: MONTHLY },
];

/** Daily series are fetched weekly: more than three weeks behind means the publisher or the job is late. */
const DAY_LAG = 21;
const DAY_MS = 86400000;

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** "2026-11-17" or "2026-11-17T13:57:11Z" -> "17 Nov 2026"; "2026-10" -> "Oct 2026"; anything else unchanged. */
export function fmtDate(s: string | null | undefined): string {
  if (!s) return '';
  const m = /^(\d{4})-(\d{2})(?:-(\d{2}))?/.exec(s);
  if (!m) return s;
  const mon = MON[Number(m[2]) - 1] ?? m[2];
  return m[3] ? `${Number(m[3])} ${mon} ${m[1]}` : `${mon} ${m[1]}`;
}

/** How the "What changed" list says what a source's data reach: "data to 17 Nov 2026" for a day, "data to Oct 2026" for a month. A year alone is not a
 *  date that the data reach (the largest marketing year of the PSD file is a forecast year, the USGS year is the edition): a source kept by edition says
 *  "the 2026 edition", any other value that is neither a day nor a month, or none, "new release". Mirrors data_to_words in pipeline/common/changes.py. */
export function dataToWords(source: string, dataTo: string | null | undefined): string {
  const s = dataTo ?? '';
  if (/^\d{4}-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?$/.test(s.slice(0, 10))) return `data to ${fmtDate(s)}`;
  if (/^\d{4}$/.test(s) && TRACKED.find((t) => t.key === source)?.kind === 'edition') return `the ${s} edition`;
  return 'new release';
}

function ageDays(iso: string, now: number): number {
  const t = Date.parse(iso);
  return Number.isFinite(t) ? (now - t) / DAY_MS : Infinity;
}

/** The months after the latest one, to the 15th, that a monthly series may wait before it is late. */
export const MONTH_LAG: Partial<Record<Kind, number>> = { month: 2, 'month-lag3': 3, 'month-lag4': 4 };

/** The kinds of the sources that the annual job reads on the evening of the 15th (22:17 UTC; GitHub has started scheduled jobs up to 24 hours 53 minutes late): such a source is
 *  on time through the 15th, the 16th and the 17th and late from 00:00 UTC of the 18th (``READ_MARGIN_DAYS``). Mirrored by READ_ON_THE_15TH in pipeline/common/staleness.py. */
const READ_ON_THE_15TH: Kind[] = ['month-lag3', 'month-lag4'];

/** Atlas assumption: the days, from 00:00 UTC of the 15th, that the job has to read a source of those kinds and republish the site (it may start hours
 *  late, and the new month is on the site after its commit and the publication that follows). In the week of 30 November 2026 GitHub started the five
 *  scheduled runs of this repository 14 hours 35 minutes to 24 hours 53 minutes late: a job that late ends close to 00:00 UTC of the 17th, where two
 *  days would have called a source late that was read in time. Three days make 00:00 UTC of the 18th the first moment of the lateness. Mirrored by
 *  READ_MARGIN_DAYS in pipeline/common/staleness.py. */
export const READ_MARGIN_DAYS = 3;

/** The kind `month` is read by the weekly prices job (Wednesday evening and Thursday morning UTC): a month that the publisher posts between the last weekly
 *  read and the 15th reaches the site only with the next one, up to this many days later (the longest wait for the next weekly run). Added, with
 *  READ_MARGIN_DAYS, to the 15th of M+2: late from 00:00 UTC of the 25th. Mirrored by WEEKLY_READ_DAYS in pipeline/common/staleness.py. */
export const WEEKLY_READ_DAYS = 7;

/** The first instant at which a monthly series of ``kind`` ending in month M is late, as a time (ms), or null when ``ym`` or ``kind`` is not one of a
 *  monthly source: from 00:00 UTC of the 25th of M+2 for the kind `month` (read every week: the 15th, one more weekly read, the margin), from the 18th of
 *  M+``MONTH_LAG[kind]`` for a source that the job reads on the 15th and that is read a month late by design. */
function lateFrom(ym: string, kind: Kind): number | null {
  const m = /^(\d{4})-(\d{2})$/.exec(ym);
  const lag = MONTH_LAG[kind];
  if (!m || lag === undefined) return null;
  const mid = Date.UTC(Number(m[1]), Number(m[2]) - 1 + lag, 15);
  return mid + (READ_ON_THE_15TH.includes(kind) ? READ_MARGIN_DAYS : WEEKLY_READ_DAYS + READ_MARGIN_DAYS) * DAY_MS;
}

/** A monthly series of ``kind`` ending in month M is late once month M+1 should have been published and read (see ``lateFrom``). */
export function monthLate(ym: string, now: number, kind: Kind = 'month'): boolean {
  const from = lateFrom(ym, kind);
  return from !== null && now >= from;
}

/** The words of the row of a monthly source that is late: for the kind `month` the same rule as the issue of the weekly check
 *  (reason in pipeline/common/staleness.py): published by the 15th of M+2 and read by the 25th. */
function monthLateWhy(ym: string, kind: Kind): string {
  if (kind !== 'month') return 'A newer month should have been published by now.';
  const m = /^(\d{4})-(\d{2})$/.exec(ym);
  const lag = MONTH_LAG[kind];
  if (!m || lag === undefined) return 'A newer month should have been published by now.';
  const due = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1 + lag, 15));
  const limit = new Date(due.getTime() + (WEEKLY_READ_DAYS + READ_MARGIN_DAYS) * DAY_MS);
  const ym2 = `${due.getUTCFullYear()}-${String(due.getUTCMonth() + 1).padStart(2, '0')}`;
  return `A newer month should have been published by the 15th of ${ym2} and read by the ${limit.getUTCDate()}th.`;
}

/** End of the data, for the series the status file dates itself (daily and monthly series). */
function dataToText(t: Tracked, e: RawEntry): string | null {
  const d = str(e.data_to);
  return d && (t.kind === 'day' || t.kind in MONTH_LAG) ? fmtDate(d) : null;
}

/** Which release of an annual source is in use, in plain words. */
function releaseText(t: Tracked, e: RawEntry): string | null {
  const d = str(e.data_to);
  const st = obj(e.state);
  switch (t.kind) {
    case 'edition': {
      if (!d) return null;
      const to = typeof st.values_to === 'string' || typeof st.values_to === 'number' ? `, figures to ${st.values_to}` : '';
      return `${d} edition${to}`;
    }
    case 'publisher-update':
      // the bulk file carries the date the publisher last revised a series, not an end of period
      return d ? `Publisher revision of ${fmtDate(d)}` : null;
    case 'marketing-year':
      return d ? `File includes projections to marketing year ${d}` : null;
    case 'year':
      return typeof st.version === 'string' ? `Version ${st.version.replace(/^V/, '')}` : null;
    default:
      return null;
  }
}

function clean(raw: RawStatus, now: number): StatusView {
  const all = obj(raw.sources);
  // the FAO's files and the uranium page had one record between them: it stands for each until a job has written theirs (DIVIDED in pipeline/common/status.py)
  const src: Record<string, unknown> = { faostat: all['faostat-wna'], wna: all['faostat-wna'], ...all };
  const rows: Freshness[] = [];
  for (const t of TRACKED) {
    const e = obj(src[t.key]) as RawEntry;
    if (!src[t.key] || typeof src[t.key] !== 'object') continue;
    const checked = str(e.last_success);
    const dataTo = str(e.data_to);
    const fails = count(e.consecutive_failures, 0);
    // the failures of the source itself: the runs whose new data were dropped (`discards`: refused by the data checks, or not pushed) do not count
    // towards the threshold
    const own = fails - count(e.discards, 0);
    const limit = count(e.alert_after, 3);
    let health: Health = 'ok';
    let why: string | undefined;
    if (t.manual) {
      health = 'manual';
      why = 'New versions are fetched by hand, because the publisher can refuse automated downloads. The site keeps the last good data.';
    } else if (own >= limit) {
      health = 'failing';
      why = `The last ${fails === 1 ? 'scheduled check' : `${fails} scheduled checks`} did not complete. The site keeps the last good data.`;
    } else if (!checked && fails > 0) {
      health = 'retrying';
    } else if ((!checked && fails === 0) || (checked && ageDays(checked, now) > t.maxAge)) {
      if (t.optional && fails === 0) {
        health = 'unconfigured';
        why = 'This optional series is fetched only when its key is set. The site keeps the last values fetched.';
      } else {
        health = 'stale';
        why = checked ? `No successful check for more than ${t.maxAge} days.` : 'No successful check recorded.';
      }
    } else if (dataTo && t.kind === 'day' && ageDays(dataTo, now) > DAY_LAG) {
      health = 'stale';
      why = `The latest data are more than ${DAY_LAG} days old.`;
    } else if (dataTo && t.kind in MONTH_LAG && monthLate(dataTo, now, t.kind)) {
      health = 'stale';
      why = monthLateWhy(dataTo, t.kind);
    }
    rows.push({
      key: t.key,
      sources: t.sources,
      dataTo: dataToText(t, e),
      release: releaseText(t, e),
      checked,
      health,
      why,
      retrying: !t.manual && fails > 0 && own < limit,
    });
  }
  const rebuilt = [obj(src['build-commodities']).last_success, obj(src['build-profiles']).last_success]
    .map(str)
    .filter((x): x is string => !!x)
    .sort()[0];
  const ver = obj(obj(src.baci).state).version;
  return {
    updated: str(raw.updated),
    rows,
    rebuilt: rebuilt ?? null,
    baciVersion: typeof ver === 'string' ? ver.replace(/^V/, '') : null,
    faoChecked: str(obj(src.faostat).last_success),
    alertsBuilt: str(obj(src['build-alerts']).last_success),
  };
}

/** Load the status file and reduce it to what the site shows. Throws when the file cannot be read. */
export async function loadStatus(now = Date.now()): Promise<StatusView> {
  const raw = await load<unknown>('_status/updates.json');
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw new Error('status file is not an object');
  return clean(raw as RawStatus, now);
}

// ---------------------------------------------------------------- vintages

// One small commodity file per annual source is enough to read the year its figures carry on the site.
const SAMPLES = ['crude-oil', 'copper', 'wheat', 'cocoa', 'uranium', 'natural-gas', 'lng'];

/** A period label as a number that sorts by year, then month: a year ("2025"), a marketing year ("2025/26", after every month of the year it starts in)
 *  or a month of a year ("Oct 2026"). Null for any other label ("1H25", "FY2025"): it does not compare and is left to the figure itself. */
function periodKey(label: string): number | null {
  const year = /^(\d{4})(\/\d{2})?$/.exec(label);
  if (year) return Number(year[1]) * 100 + (year[2] ? 13 : 0);
  const month = /^([A-Z][a-z]{2}) (\d{4})$/.exec(label);
  const i = month ? MON.indexOf(month[1]) : -1;
  return month && i >= 0 ? Number(month[2]) * 100 + i + 1 : null;
}

/**
 * The latest period (a year, a marketing year "2025/26" or a month "Oct 2026") the published figures of each source refer to, read
 * from the figures themselves in a few commodity files: source id -> period. Price series give the last
 * period they reach instead ("2026-10", "2026-11-17").
 */
export async function loadVintages(): Promise<Record<string, string>> {
  const out: Record<string, string> = {};
  const walk = (o: unknown) => {
    if (Array.isArray(o)) return o.forEach(walk);
    if (!o || typeof o !== 'object') return;
    const r = o as Record<string, unknown>;
    if (typeof r.s === 'string' && (typeof r.y === 'number' || typeof r.y === 'string')) {
      const y = String(r.y);
      const key = periodKey(y);
      if (key !== null && (!out[r.s] || key > (periodKey(out[r.s]) ?? 0))) out[r.s] = y;
    }
    Object.values(r).forEach(walk);
  };
  const [files, prices] = await Promise.all([
    Promise.all(SAMPLES.map((id) => loadOptional<unknown>(`commodities/${id}.json`))),
    loadOptional<{ s?: string; end?: string }[]>('prices/index.json'),
  ]);
  files.forEach(walk);
  for (const p of prices ?? []) {
    if (!p.s || !p.end) continue;
    const cur = out[p.s];
    if (!cur || !/^\d{4}-\d{2}/.test(cur) || p.end > cur) out[p.s] = p.end;
  }
  return out;
}

// ---------------------------------------------------------------- build

declare const __BUILD_COMMIT__: string | undefined;
declare const __BUILD_DATE__: string | undefined;
declare const __RELEASE_NUMBER__: string | undefined;
declare const __RELEASE_DATE__: string | undefined;

/** Commit and date of the site build (set by vite.config.ts; empty when unknown). */
export const BUILD = {
  commit: typeof __BUILD_COMMIT__ === 'string' ? __BUILD_COMMIT__ : '',
  date: typeof __BUILD_DATE__ === 'string' ? __BUILD_DATE__ : '',
};

/** Number and date (YYYY-MM-DD) of the published release (release.json, read by vite.config.ts; empty when unknown). */
export const RELEASE = {
  number: typeof __RELEASE_NUMBER__ === 'string' ? __RELEASE_NUMBER__ : '',
  date: typeof __RELEASE_DATE__ === 'string' ? __RELEASE_DATE__ : '',
};

// ---------------------------------------------------------------- what changed and the calendar

/** One move of a price series: the last quote against the one a week (or a month) before. */
export interface PriceMove {
  id: string;
  name: string;
  unit: string;
  s: string;
  from: string;
  to: string;
  v0: number;
  v1: number;
  pct: number;
}
/** A passage's last 7 days against the 28 and the 365 days before them (IMF PortWatch). */
export interface PassageMove {
  id: string;
  name: string;
  to: string;
  week: number;
  gap28: number;
  gap365: number;
  /** what the count misses at this passage, one sentence (chokepoints.json) */
  ais?: string;
}
export interface SourceNews {
  id: string;
  name: string;
  data_to: string | null;
  t: string;
}
export interface JobRun {
  min: number;
  hour: number;
  /** weekday 0 (Sunday) to 6, or null */
  dow: number | null;
  /** day of the month, or null */
  dom: number | null;
  text: string;
}
export interface Job {
  id: string;
  name: string;
  runs: JobRun[];
  sources: string[];
}
export interface FeedEntry {
  id: string;
  kind: string;
  t: string;
  title: string;
  lines: string[];
}
/** data/_status/changes.json, written by pipeline/common/changes.py, read field by field. */
export interface Changes {
  generated: string | null;
  weekly: { to: string | null; moves: PriceMove[] };
  monthly: { to: string | null; moves: PriceMove[] };
  passages: { to: string | null; moves: PassageMove[] };
  sources: SourceNews[];
  jobs: Job[];
  entries: FeedEntry[];
}

const num = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const arr = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);

function moves(v: unknown): PriceMove[] {
  return arr(v).flatMap((x) => {
    const o = obj(x);
    const [pct, v0, v1] = [num(o.pct), num(o.v0), num(o.v1)];
    const [id, name, to] = [str(o.id), str(o.name), str(o.to)];
    return id && name && to && pct != null && v0 != null && v1 != null
      ? [{ id, name, unit: str(o.unit) ?? '', s: str(o.s) ?? '', from: str(o.from) ?? '', to, v0, v1, pct }]
      : [];
  });
}

/** Load the digest of the update jobs; null when there is none yet (a fresh clone) or the file is not what is expected. */
export async function loadChanges(): Promise<Changes | null> {
  const raw = await loadOptional<unknown>('_status/changes.json');
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
  const r = obj(raw);
  const block = (k: string) => obj(r[k]);
  return {
    generated: str(r.generated),
    weekly: { to: str(block('weekly').to), moves: moves(block('weekly').moves) },
    monthly: { to: str(block('monthly').to), moves: moves(block('monthly').moves) },
    passages: {
      to: str(block('passages').to),
      moves: arr(block('passages').moves).flatMap((x) => {
        const o = obj(x);
        const [id, name, to, week, gap28, gap365] = [str(o.id), str(o.name), str(o.to), num(o.week), num(o.gap28), num(o.gap365)];
        return id && name && to && week != null && gap28 != null && gap365 != null ? [{ id, name, to, week, gap28, gap365 }] : [];
      }),
    },
    sources: arr(r.sources).flatMap((x) => {
      const o = obj(x);
      const [id, name, t] = [str(o.id), str(o.name), str(o.t)];
      return id && name && t ? [{ id, name, t, data_to: str(o.data_to) }] : [];
    }),
    jobs: arr(r.jobs).flatMap((x) => {
      const o = obj(x);
      const [id, name] = [str(o.id), str(o.name)];
      const runs = arr(o.runs).flatMap((y) => {
        const q = obj(y);
        const [min, hour, text] = [num(q.min), num(q.hour), str(q.text)];
        return min != null && hour != null && text ? [{ min, hour, dow: num(q.dow), dom: num(q.dom), text }] : [];
      });
      return id && name && runs.length ? [{ id, name, runs, sources: arr(o.sources).filter((z): z is string => typeof z === 'string') }] : [];
    }),
    entries: arr(r.entries).flatMap((x) => {
      const o = obj(x);
      const [id, kind, t, title] = [str(o.id), str(o.kind), str(o.t), str(o.title)];
      return id && kind && t && title ? [{ id, kind, t, title, lines: arr(o.lines).filter((z): z is string => typeof z === 'string') }] : [];
    }),
  };
}

/** The next time one of ``runs`` fires after ``now`` (UTC), as a Date. */
export function nextRun(runs: JobRun[], now = Date.now()): Date | null {
  let best: number | null = null;
  const d0 = new Date(now);
  for (const r of runs) {
    for (let add = 0; add < 62; add++) {
      const t = Date.UTC(d0.getUTCFullYear(), d0.getUTCMonth(), d0.getUTCDate() + add, r.hour, r.min);
      const d = new Date(t);
      const ok = (r.dow != null && d.getUTCDay() === r.dow) || (r.dom != null && d.getUTCDate() === r.dom);
      if (ok && t > now) {
        if (best == null || t < best) best = t;
        break;
      }
    }
  }
  return best == null ? null : new Date(best);
}

/** The job that reads a registry source, or undefined for a source entered by hand. */
export function jobOf(jobs: Job[], sourceId: string): Job | undefined {
  return jobs.find((j) => j.sources.includes(sourceId));
}
