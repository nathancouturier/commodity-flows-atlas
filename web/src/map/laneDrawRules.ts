/**
 * The rules of the lanes and the freight routes that are drawn from port to port, as values and pure functions: when the movement plays, how
 * much of each line is drawn at a time, the look of the lines (the one of the map's own line layers) and their shape as the triangles that a
 * program of the graphics card draws. A set is the lanes or the routes: both follow the same rules, each on its own. `laneDrawing.ts` carries
 * them out on the map. No import from the browser, so that a node test runs this file.
 */
import { paceInOut, unit } from '../lib/playRules.ts';

/** How long one line takes from its loading port to its discharge port, ms. */
export const LANE_MS = 900;
/** The time between the start of one line and the start of the next one, ms, when there are few of them. */
export const LANE_STEP_MS = 18;
/** The longest a whole set takes, ms: in a larger set the starts are closer to each other. */
export const LANES_MS = 2000;

/** The time between two starts in a set of `n` lines, ms: `LANE_STEP_MS`, or less so that the last line is drawn by `LANES_MS`. */
export function laneStep(n: number): number {
  return n > 1 ? Math.min(LANE_STEP_MS, (LANES_MS - LANE_MS) / (n - 1)) : 0;
}

/** How long a set of `n` lines takes, ms: never more than `LANES_MS`. */
export function lanesMs(n: number): number {
  return LANE_MS + Math.max(0, n - 1) * laneStep(n);
}

/** The share of line `i` of `n` that is drawn `at` ms after the start, from its loading port (0) to its discharge port (1). Line 0 starts first: the largest lane, or a Baltic route. */
export function laneShare(i: number, n: number, at: number): number {
  return paceInOut(unit((at - i * laneStep(n)) / LANE_MS));
}

/** `paceInOut` in the language of the graphics card, which works out the end of each line itself: the test runs both. */
export const PACE_GLSL = 'x < 0.5 ? 4.0 * x * x * x : 1.0 - 4.0 * (1.0 - x) * (1.0 - x) * (1.0 - x)';

/** The pages beside which lines are drawn: none, or a commodity's. */
const drawnBeside = (page: string | null): boolean => page === null || page === 'commodity';

/**
 * Whether the lines about to be put on the map, the lanes or the freight routes, are drawn from port to port: the first time that lines of
 * their set are on the map (`before` is undefined until then), and when a commodity was chosen whose lines replace the ones drawn before
 * (`before`: the commodity they were for, null for the opening view). Only on the opening view and with a commodity's page: every other page
 * keeps some lines and fades the rest. A year, a vessel class, a family tab, a number of lanes, "Show all routes" or a page that closes leaves
 * the commodity as it was, so nothing is drawn again.
 */
export function linesGrow(s: { before: string | null | undefined; commodity: string | null; page: string | null }): boolean {
  if (!drawnBeside(s.page)) return false;
  return s.before === undefined || (s.commodity !== null && s.commodity !== s.before);
}

/**
 * Whether the freight routes of a commodity wait for the files of its lanes: where these lanes are about to be drawn, the lanes and the routes
 * are drawn together. Beside every other page no line is drawn, and the routes come as soon as their own files are there.
 */
export function routesWait(s: { commodity: string | null; flows: boolean; page: string | null }): boolean {
  return s.commodity !== null && s.flows && drawnBeside(s.page);
}

/**
 * The look of a line at rest, as the line layers of the map draw it (`ensureLineSet` in controller.ts): the width in px at the weight 0 and at
 * the weight 1, and the opacity and the blur of the white edge. A mixed lane at rest is a soft one. scripts/lane-drawing.test.mjs compares
 * these numbers with the layers.
 */
export const LANE_LOOK = {
  casing: { width: [3.8, 7.5], opacity: 0.55, blur: 0.5 },
  line: { width: [0.8, 4.5] },
  dashed: { width: [1.2, 3], soft: 0.8 },
} as const;

/** The white edge of the freight routes, which lie on one another at world zoom: this share of it shows up to the zoom `from`, all of it at the zoom `to`. */
export const ROUTES_EDGE = { share: 0.2, from: 2, to: 3 } as const;

/** How much of the white edge of the freight routes shows at a zoom. The edge of a lane is whole at every zoom. */
export function routesEdge(zoom: number): number {
  const { share, from, to } = ROUTES_EDGE;
  return share + (1 - share) * unit((zoom - from) / (to - from));
}

/** A place on the web Mercator plane: the world is 1 wide and 1 high, x grows to the east and y to the south. A longitude beyond 180 lies beyond 1. */
export function mercator([lng, lat]: readonly number[]): [number, number] {
  return [(lng + 180) / 360, 0.5 - Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) / (2 * Math.PI)];
}

/** A corner whose sharp point is at most this many times the half width is drawn as one point, as the map does (`line-round-limit`). */
const ROUND_LIMIT = 1.05;
/** The most a corner is turned in one step of its round side, in radians (20 degrees, as the map). */
const TURN_STEP = Math.PI / 9;

/** One point of the edge of a ribbon: its place on the line, where the edge lies from it (in half widths), how far along the line, the side (1 or -1) and the end it closes (-1 the first, 1 the last, 0 none). */
export interface EdgePoint {
  x: number;
  y: number;
  ex: number;
  ey: number;
  along: number;
  side: 1 | -1;
  cap: -1 | 0 | 1;
}

/**
 * The ribbon of a line as pairs of edge points, one on each side, in the order of a triangle strip, and the length of the line. The inner side
 * of a corner is one point and its outer side is rounded, as the map's round joins are. `round` adds half a width at both ends, on which
 * the round ends are drawn. A line without length gives nothing.
 */
export function ribbon(points: readonly (readonly [number, number])[], round: boolean): { edge: EdgePoint[]; length: number } {
  const pts = points.filter((p, i) => i === 0 || p[0] !== points[i - 1][0] || p[1] !== points[i - 1][1]);
  if (pts.length < 2) return { edge: [], length: 0 };
  const edge: EdgePoint[] = [];
  // the direction of each stretch; its left side is (dy, -dx), as y grows to the south
  const dir = pts.slice(1).map((p, i): [number, number] => {
    const [dx, dy] = [p[0] - pts[i][0], p[1] - pts[i][1]];
    const l = Math.hypot(dx, dy);
    return [dx / l, dy / l];
  });
  let along = 0;
  const pair = (i: number, left: readonly number[], right: readonly number[], cap: -1 | 0 | 1 = 0) => {
    const [x, y] = pts[i];
    edge.push({ x, y, ex: left[0], ey: left[1], along, side: 1, cap }, { x, y, ex: right[0], ey: right[1], along, side: -1, cap });
  };
  const end = (i: number, [dx, dy]: readonly [number, number], cap: -1 | 1) => {
    const out = round ? cap : 0;
    pair(i, [dy + dx * out, -dx + dy * out], [-dy + dx * out, dx + dy * out], round ? cap : 0);
  };
  end(0, dir[0], -1);
  for (let i = 1; i < pts.length - 1; i++) {
    along += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    const [a, b] = [dir[i - 1], dir[i]];
    const turn = Math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1]);
    // the point of the corner: on the line that halves the turn, this many half widths out
    const point = 1 / Math.cos(turn / 2);
    const left = (t: number): [number, number] => {
      const at = Math.atan2(-a[0], a[1]) + turn * t;
      return [Math.cos(at), Math.sin(at)];
    };
    const [mx, my] = left(0.5);
    if (point < ROUND_LIMIT) {
      pair(i, [mx * point, my * point], [-mx * point, -my * point]);
      continue;
    }
    const steps = Math.max(1, Math.round(Math.abs(turn) / TURN_STEP));
    for (let k = 0; k <= steps; k++) {
      const [lx, ly] = left(k / steps);
      // a turn sharper than 120 degrees has no inner point near the line: both sides turn
      if (point > 2) pair(i, [lx, ly], [-lx, -ly]);
      else if (turn > 0) pair(i, [lx, ly], [-mx * point, -my * point]);
      else pair(i, [mx * point, my * point], [-lx, -ly]);
    }
  }
  const last = pts.length - 1;
  along += Math.hypot(pts[last][0] - pts[last - 1][0], pts[last][1] - pts[last - 1][1]);
  end(last, dir[last - 1], 1);
  return { edge, length: along };
}

/** How many times as long as in its pattern a dash is at a zoom: the map library lays dashes out for whole zoom levels, 0 or more, and between two of them they grow with the camera. */
export function dashStretch(zoom: number): number {
  return 2 ** (zoom - Math.max(0, Math.floor(zoom)));
}

/** A line to draw: its points as longitudes and latitudes, its colour `#rrggbb` and its weight (0 to 1). */
export interface DrawnLine {
  coords: readonly (readonly number[])[];
  color: string;
  w: number;
  /** its dashes, in widths of the line: drawn, empty, and once more or not. A line without them is solid. */
  dash?: readonly number[];
  /** a mixed lane: no white edge and no round ends */
  soft?: boolean;
}

/** The numbers of one point in the buffer, in this order and with this many of each. */
export const MESH = [
  ['a_place', 2],
  ['a_out', 2],
  ['a_line', 3], // how far along, the side, the end it closes
  ['a_color', 3],
  ['a_lane', 3], // the weight, the start in ms, the length
  ['a_dash', 4], // drawn, empty, drawn, empty: zeros for a solid line
] as const;
export const MESH_STRIDE = MESH.reduce((n, [, size]) => n + size, 0);

/**
 * Every line of a set as one triangle strip after the other, in the order in which the layers of the map lie on one another: the solid lines,
 * the ones with a pattern (`edged` points in both, the lines with a white edge), then the soft ones (`soft` points). The place of a line in the
 * list is its place in time (`laneShare`), whatever part it is in. `west` and `east` are the longitudes that the set covers.
 */
export function laneMesh(lines: readonly DrawnLine[]): { data: Float32Array; edged: number; soft: number; west: number; east: number } {
  const parts: [number[], number[], number[]] = [[], [], []];
  let west = Infinity;
  let east = -Infinity;
  lines.forEach((line, i) => {
    const out = parts[line.soft ? 2 : line.dash ? 1 : 0];
    const [a = 0, b = 0, c = a, d = b] = line.dash ?? [];
    for (const [lng] of line.coords) {
      west = Math.min(west, lng);
      east = Math.max(east, lng);
    }
    const { edge, length } = ribbon(line.coords.map(mercator), !line.soft);
    const rgb = [1, 3, 5].map((k) => parseInt(line.color.slice(k, k + 2), 16) / 255);
    const push = (p: EdgePoint) => out.push(p.x, p.y, p.ex, p.ey, p.along, p.side, p.cap, ...rgb, line.w, i * laneStep(lines.length), length, a, b, c, d);
    if (!edge.length) return;
    // the first and the last point twice: the triangles between two lines have no area
    push(edge[0]);
    edge.forEach(push);
    push(edge[edge.length - 1]);
  });
  const edged = parts[0].length + parts[1].length;
  const data = new Float32Array(edged + parts[2].length);
  data.set(parts[0]);
  data.set(parts[1], parts[0].length);
  data.set(parts[2], edged);
  return { data, edged: edged / MESH_STRIDE, soft: parts[2].length / MESH_STRIDE, west, east };
}
