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
