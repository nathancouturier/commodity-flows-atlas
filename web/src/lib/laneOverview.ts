import type { Lane, LaneFile } from '../types';

/** Groups shown in the default "global flows" overview, with how many lanes of each. */
export const OVERVIEW: { group: string; top: number }[] = [
  { group: 'crude-oil', top: 10 },
  { group: 'iron-ore', top: 5 },
  { group: 'coal', top: 8 },
  { group: 'lng', top: 8 },
  { group: 'soybeans', top: 4 },
  { group: 'refined-products', top: 6 },
  { group: 'bauxite', top: 2 },
  { group: 'corn', top: 4 },
  { group: 'wheat', top: 4 },
  { group: 'lpg', top: 4 },
];

/** A lane figure in Mt, whatever the unit of its file: a group under 1 Mt a year is published in kt (build_lanes.py SMALL_MT),
 * so figures of several files are compared, summed or scaled in Mt. */
export const laneMt = (v: number, unit: string | undefined): number => (unit === 'kt' ? v / 1e3 : v);

/**
 * The lanes of a lane file that the layer draws in the default view, in the order it draws them: the main set (not `history`) with a
 * flow above zero, the largest first (a stable sort, so lanes of equal value keep the order of the file), the first `top`. The lanes are
 * returned whole and unchanged. The layer (map/modules/lanes.ts) and the build (scripts/site-build.mjs, through `buildOverview`) both
 * call this, so the lanes of the overview file are the lanes the layer would pick from the full file.
 */
export function overviewItems(file: LaneFile, top: number): Lane[] {
  return file.lanes
    .filter((l) => l.set !== 'history' && l.flow.v > 0)
    .sort((a, b) => b.flow.v - a.flow.v)
    .slice(0, top);
}

/** The width scale of a lane file, in Mt: its largest figure, in any year (a lane's flow and every point of its history). */
export function scaleMaxMt(file: LaneFile): number {
  let max = 0;
  for (const lane of file.lanes) max = Math.max(max, laneMt(lane.flow.v, file.unit), ...(lane.hist ?? []).map((h) => laneMt(h ?? 0, file.unit)));
  return max;
}

/** One group of the overview file: the header the layer reads, the lanes it draws in the default view, the scale, the ports those lanes name. */
export type OverviewEntry = Pick<LaneFile, 'group' | 'k' | 'label' | 'unit' | 'y' | 's' | 'years' | 'seaborne' | 'ports' | 'lanes'> & { scaleMaxMt: number };

/** The port ids a lane names: the ones the layer reads (the tooltip's "Sea via"), and the loading and discharging ports. */
const lanePorts = (l: Lane): string[] => [...(l.load ?? []), ...(l.discharge ?? []), ...(l.transit ? [l.transit.port] : []), ...(l.transit2 ? [l.transit2.port] : [])];

/**
 * The overview file: for each group of `OVERVIEW`, in its order, what the layer needs to draw the default view. `files` maps a group to its
 * lane file. A group with no file is left out of the array, and `onMissing` is told its name.
 */
export function buildOverview(files: Record<string, LaneFile | null | undefined>, onMissing?: (group: string) => void): OverviewEntry[] {
  const entries: OverviewEntry[] = [];
  for (const { group, top } of OVERVIEW) {
    const file = files[group];
    if (!file) {
      onMissing?.(group);
      continue;
    }
    const lanes = overviewItems(file, top);
    const named = new Set(lanes.flatMap(lanePorts));
    entries.push({
      group: file.group,
      k: file.k,
      label: file.label,
      unit: file.unit,
      y: file.y,
      s: file.s,
      years: file.years,
      seaborne: file.seaborne,
      scaleMaxMt: scaleMaxMt(file),
      ports: Object.fromEntries(Object.entries(file.ports).filter(([id]) => named.has(id))),
      lanes,
    });
  }
  return entries;
}

/** A past year of the timeline: not the latest year, which is the default view. */
export function isPastYear(file: Pick<LaneFile, 'y' | 'years'>, yr: number | null): yr is number {
  return yr != null && yr !== file.y && file.years.includes(yr);
}

/**
 * Whether the layer may draw the default view from the overview file, in this state. The conditions are the layer's own, none added: the default plan (no
 * commodity, country or freight tab), the "all" family tab, no vessel filter, no selected lane, and the file not known to be down (a request that failed
 * once is not repeated). The chosen year is not a condition of the state: it is judged on the answer (`overviewAnswer`).
 */
export function overviewUsable(state: { plan: unknown; fam: string; vesselCount: number; selLane: string | null; down: boolean }): boolean {
  return state.plan === OVERVIEW && state.fam === 'all' && state.vesselCount === 0 && !state.selLane && !state.down;
}

const isObj = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);
const isStr = (x: unknown): boolean => typeof x === 'string';
const isNum = (x: unknown): boolean => typeof x === 'number' && Number.isFinite(x);
const strList = (x: unknown): boolean => Array.isArray(x) && x.every(isStr);
/** A point of a line: longitude and latitude. */
const isPoint = (p: unknown): boolean => Array.isArray(p) && p.length === 2 && p.every(isNum);
/** `transit` / `transit2` of a lane: absent (only a landlocked end has one), or with the id of its port, which the tooltip looks up in `ports`. */
const transitComplete = (t: unknown): boolean => t === undefined || (isObj(t) && isStr(t.port));

/**
 * The first field of a lane that the layer cannot draw from, or null for a lane that holds every field the layer reads when it draws it from the overview (map/modules/lanes.ts, `laneLabel` and the loop of `draw`): the ids and
 * ends (`id`, `k`, `o`, `d`), the line (`g`), the passages and vessel classes (`via`, `vclass`), the days, the share and the latest figure with its unit, year
 * and source (`flow.v`, `flow.u`, `flow.y`, `flow.s`). Absent is accepted where the layer itself treats the field as optional: `set` (no set is the main
 * set), `mode` (no mode is sea), `transit` and `transit2` (only a landlocked end has one, and then `port`), `flow.est` and `flow.n` (read with a default
 * by `atlasKind`). `hist` and the fields of a past year are read only for a past year, which takes the full lane files, and the rest of the lane (ports of
 * the ends, distance, options, notes) is not read by the layer.
 */
function laneIssue(l: unknown): string | null {
  if (!isObj(l)) return 'not an object';
  for (const k of ['id', 'k', 'o', 'd']) if (!isStr(l[k])) return k;
  if (!isObj(l.flow)) return 'flow';
  for (const k of ['u', 's']) if (!isStr(l.flow[k])) return `flow.${k}`;
  if (!isNum(l.flow.v)) return 'flow.v';
  if (!isNum(l.flow.y) && !isStr(l.flow.y)) return 'flow.y'; // `Fig.y` is a year or a period label, and the tooltip prints it as it is
  if (l.flow.est !== undefined && typeof l.flow.est !== 'boolean') return 'flow.est';
  if (l.flow.n !== undefined && !isStr(l.flow.n)) return 'flow.n';
  if (!isNum(l.days)) return 'days';
  if (!(l.share === null || isNum(l.share))) return 'share';
  for (const k of ['via', 'vclass']) if (!strList(l[k])) return k;
  if (!Array.isArray(l.g) || l.g.length < 2 || !l.g.every(isPoint)) return 'g';
  for (const k of ['set', 'mode']) if (l[k] !== undefined && !isStr(l[k])) return k;
  for (const k of ['transit', 'transit2']) if (!transitComplete(l[k])) return `${k}.port`;
  return null;
}

/** The ports a lane names as `transit` / `transit2`, whose names the tooltip prints ("Sea via"). */
const transitPortIds = (l: unknown): string[] => [(l as Lane).transit, (l as Lane).transit2].filter((t) => t !== undefined).map((t) => t!.port);

/**
 * The first thing an entry lacks of what the layer reads from a lane file (a field, or a lane with its field), or null for an entry that holds every field, complete lanes,
 * and, for each transit port a lane names, that port with its name (the tooltip would print the port's id otherwise).
 */
function entryIssue(e: unknown): string | null {
  if (!isObj(e)) return 'not an object';
  for (const k of ['group', 'k', 'unit', 's']) if (!isStr(e[k])) return k;
  if (e.label != null && !isStr(e.label)) return 'label';
  if (typeof e.y !== 'number') return 'y';
  if (!Number.isFinite(e.scaleMaxMt)) return 'scaleMaxMt';
  for (const k of ['years', 'seaborne', 'lanes']) if (!Array.isArray(e[k])) return k;
  if (!isObj(e.ports)) return 'ports';
  const ports = e.ports;
  for (const [i, l] of (e.lanes as unknown[]).entries()) {
    const of = (what: string): string => `${isObj(l) && isStr(l.id) ? l.id : `lane ${i}`}: ${what}`;
    const why = laneIssue(l);
    if (why) return of(why);
    for (const id of transitPortIds(l)) if (!Object.hasOwn(ports, id) || !isObj(ports[id]) || !isStr(ports[id].name)) return of(`transit port ${id} is not in ports with a name`);
  }
  return null;
}

/** What is wrong with the answer of the overview file, naming the group, the lane and the field, or null when it is the overview: a list that holds, once, a complete entry for every group of `OVERVIEW`. */
export function overviewIssue(ov: unknown): string | null {
  if (!Array.isArray(ov)) return 'not a list';
  for (const { group } of OVERVIEW) {
    const hits = ov.filter((f) => isObj(f) && f.group === group);
    if (hits.length !== 1) return `${group}: ${hits.length} entries`;
    const why = entryIssue(hits[0]);
    if (why) return `${group}: ${why}`;
  }
  return null;
}

/** The answer of the overview file is the overview: a list that holds, once, an entry for every group of `OVERVIEW`, each of them complete. */
export function overviewComplete(ov: unknown): ov is OverviewEntry[] {
  return overviewIssue(ov) === null;
}

/**
 * What the layer does with the answer of the overview file: `overview` (draw from it), `full` (the file is good, but a group is at a past year for the
 * year shown, so the full lane files are needed) or `invalid` (not the overview: the file is not used and not asked for again).
 */
export function overviewAnswer(ov: unknown, yr: number | null): 'overview' | 'full' | 'invalid' {
  if (!overviewComplete(ov)) return 'invalid';
  return ov.some((f) => isPastYear(f, yr)) ? 'full' : 'overview';
}

/**
 * The overview path of the layer, in one place: asks for the file, and draws from it (`draw`) when the answer is the overview for the year shown. Resolves to
 * `true` when the full lane files are needed instead: the file is good but a group is at a past year, or any step failed (the request, the shape of the
 * answer, the drawing), in which case `onDown` is told first so that the file is not asked for again.
 */
export function drawFromOverview(ask: () => Promise<unknown>, yr: number | null, draw: (entries: OverviewEntry[]) => void, onDown: () => void): Promise<boolean> {
  return ask()
    .then((ov) => {
      const answer = overviewAnswer(ov, yr);
      if (answer === 'invalid') throw new Error('lanes-overview.json is not the overview');
      if (answer === 'full') return true;
      draw(ov as OverviewEntry[]);
      return false;
    })
    .catch(() => {
      onDown();
      return true;
    });
}
