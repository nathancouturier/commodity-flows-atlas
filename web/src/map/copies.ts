/**
 * The copies of a path that the screen shows. MapLibre draws the world again on each side, so a path lives at
 * every longitude + k * 360; this gives the k * 360 whose copy has a point between `west` and `east`.
 */
export function copyShifts(coords: readonly (readonly number[])[], west: number, east: number): number[] {
  if (!coords.length) return [];
  let lo = Infinity;
  let hi = -Infinity;
  for (const c of coords) {
    if (c[0] < lo) lo = c[0];
    if (c[0] > hi) hi = c[0];
  }
  const out: number[] = [];
  // `+ 0` turns the -0 that `ceil` gives for a small negative fraction into 0
  for (let k = Math.ceil((west - hi) / 360) + 0; k <= Math.floor((east - lo) / 360); k++) out.push(k * 360);
  return out;
}

/**
 * The copies of a path that the screen shows, as coordinate lists: one for each shift of `copyShifts`, every longitude moved by it and every
 * latitude as it was. None when no copy has a point in view.
 */
export function pathCopies(coords: readonly (readonly number[])[], west: number, east: number): [number, number][][] {
  return copyShifts(coords, west, east).map((shift) => coords.map((c): [number, number] => [c[0] + shift, c[1]]));
}

/** A list of places as the screen shows it: the projected points, the length up to each and the whole length. */
export interface ScreenPath {
  xs: Float32Array;
  ys: Float32Array;
  cum: Float32Array;
  len: number;
}

/** A path as the screen shows it, on one copy of the world. */
export interface Projected<P> extends ScreenPath {
  path: P;
}

type Project = (point: [number, number]) => { x: number; y: number };

/** The places of `coords` on the screen, as `project` gives the pixel of each. */
export function screenPath(coords: readonly [number, number][], project: Project): ScreenPath {
  const n = coords.length;
  const xs = new Float32Array(n);
  const ys = new Float32Array(n);
  const cum = new Float32Array(n);
  let len = 0;
  for (let i = 0; i < n; i++) {
    const p = project(coords[i]);
    xs[i] = p.x;
    ys[i] = p.y;
    if (i > 0) len += Math.hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1]);
    cum[i] = len;
  }
  return { xs, ys, cum, len };
}

/**
 * Every path with at least two points, projected once for each copy of it that the view shows (`pathCopies`), in the order of the paths and,
 * within a path, of the copies. `project` takes one point of the copy and gives its pixel.
 */
export function projectPaths<P extends { coords: readonly (readonly number[])[] }>(
  paths: readonly P[],
  project: Project,
  west: number,
  east: number,
): Projected<P>[] {
  const out: Projected<P>[] = [];
  for (const path of paths) {
    if (path.coords.length < 2) continue;
    for (const copy of pathCopies(path.coords, west, east)) out.push({ path, ...screenPath(copy, project) });
  }
  return out;
}

/**
 * The longitude of the copy of a point that is nearest to a centre: `lng + 360 * k` with the smallest distance to `centreLng`. A tie (the point
 * is exactly 180 degrees from the centre) goes to the copy east of the centre, the greater longitude. The markers that stand on a copy of the
 * world other than the one in view are made again at this longitude (see the chokepoint markers).
 */
export function nearestCopyLng(lng: number, centreLng: number): number {
  return lng + 360 * Math.round((centreLng - lng) / 360) + 0;
}
