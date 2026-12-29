/**
 * The lanes drawn from port to port: for two seconds a layer of the map draws them itself, each from its loading port to its discharge
 * port, in the place of the lanes in the order of the layers (names, icons and routes stay over them) and with the look of the map's own
 * lines, which wait hidden under it (the feature state `away`, see `ensureLineSet`) and can be pointed at and clicked from the first moment.
 * At the end the drawing leaves and they show, in one frame. The lines follow a camera that moves, as they are places on the map.
 *
 * One buffer holds every line and does not change: the program works out where each line ends from the time alone, so a frame costs one
 * more layer. What is drawn when, and the shape of the lines, are the rules of `laneDrawRules.ts`.
 *
 * The freight routes follow the same seas and lie over the lanes: they are out of sight while the lanes are drawn, then come in (`comeAfter`).
 */
import type { Feature, LineString } from 'geojson';
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MLMap } from 'maplibre-gl';
import type { LineFeatureProps } from './controller';
import { canPlay, covered, playOnce } from '../lib/playOnce';
import { ALT_DASH, UI } from '../lib/palette';
import { copyShifts } from './copies';
import { lngRange } from './overlayRules';
import { LANE_LOOK, LANE_MS, MESH, MESH_STRIDE, PACE_GLSL, ROUTES_IN_MS, laneMesh, laneShare, lanesMs, routesShare } from './laneDrawRules';

type GL = WebGLRenderingContext | WebGL2RenderingContext;
type Line = Feature<LineString, LineFeatureProps>;

const VERTEX = `
precision highp float;
uniform mat4 u_matrix;
uniform float u_world;
uniform float u_copy;
uniform float u_at;
uniform vec2 u_width;
uniform float u_edge;
attribute vec2 a_place;
attribute vec2 a_out;
attribute vec3 a_line;
attribute vec3 a_color;
attribute vec3 a_lane;
varying vec3 v_color;
varying vec4 v_px;
varying float v_width;
float pace(float x) { return ${PACE_GLSL}; }
void main() {
  float x = clamp((u_at - a_lane.y) / ${LANE_MS.toFixed(1)}, 0.0, 1.0);
  v_width = mix(u_width.x, u_width.y, a_lane.x);
  float reach = v_width * 0.5 + u_edge;
  v_color = a_color;
  v_px = vec4(a_line.x * u_world + a_line.z * reach, pace(x) * a_lane.z * u_world, a_line.y * reach, reach);
  gl_Position = x > 0.0 ? u_matrix * vec4(a_place + vec2(u_copy, 0.0) + a_out * reach / u_world, 0.0, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
}`;

// v_px, all in px: how far along the line, where the line ends now, how far from its middle, where its edge is. The edge fades as in the
// map's own program: over one pixel of the screen, and over the blur of the layer
const FRAGMENT = `
precision highp float;
uniform vec4 u_color;
uniform float u_opacity;
uniform float u_fade;
uniform vec2 u_dash;
varying vec3 v_color;
varying vec4 v_px;
varying float v_width;
void main() {
  float past = max(v_px.x - v_px.y, -v_px.x);
  float away = abs(v_px.z);
  float alpha = u_opacity;
  if (u_dash.y > 0.0) {
    if (past > 0.0) discard;
    float at = mod(v_px.x, u_dash.y * v_width);
    alpha *= clamp(min(at, u_dash.x * v_width - at) / u_fade + 0.5, 0.0, 1.0);
  } else {
    away = length(vec2(max(past, 0.0), away));
  }
  alpha *= clamp((v_px.w - away) / u_fade, 0.0, 1.0);
  gl_FragColor = vec4(mix(v_color, u_color.rgb, u_color.a), 1.0) * alpha;
}`;

const UNIFORMS = ['u_matrix', 'u_world', 'u_copy', 'u_at', 'u_width', 'u_edge', 'u_color', 'u_opacity', 'u_fade', 'u_dash'] as const;
type Uniforms = Record<(typeof UNIFORMS)[number], WebGLUniformLocation | null>;

function programOf(gl: GL): WebGLProgram {
  const program = gl.createProgram()!;
  for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]] as const) {
    const shader = gl.createShader(type)!;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  MESH.forEach(([name], i) => gl.bindAttribLocation(program, i, name));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) ?? 'no program');
  return program;
}

const rgb = (hex: string): number[] => [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16) / 255);

/** One drawing of the lines over the others: its width at the weight 0 and 1, and what sets it apart. */
interface Look {
  width: readonly number[];
  opacity?: number;
  blur?: number;
  /** a colour for every line (r, g, b), in place of their own */
  color?: number[];
  /** the length that is drawn and the length after which it starts again, in widths of the line */
  dash?: number[];
}

/** The layer that draws the lines as they are `at` ms after their start (Infinity: all of them, whole). */
class LinesLayer implements CustomLayerInterface {
  readonly type = 'custom' as const;
  readonly renderingMode = '2d' as const;
  at = 0;
  private map: MLMap | null = null;
  private program: WebGLProgram | null = null;
  private buffer: WebGLBuffer | null = null;
  private uniforms: Uniforms | null = null;
  private mesh: ReturnType<typeof laneMesh>;

  constructor(readonly id: string, lines: readonly Line[]) {
    this.mesh = laneMesh(lines.map(({ geometry, properties: p }) => ({ coords: geometry.coordinates, color: p.color, w: p.w, dash: p.dash })));
  }

  onAdd(map: MLMap, gl: GL) {
    const program = programOf(gl);
    this.map = map;
    this.program = program;
    this.uniforms = Object.fromEntries(UNIFORMS.map((u) => [u, gl.getUniformLocation(program, u)])) as Uniforms;
    this.buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer);
    gl.bufferData(gl.ARRAY_BUFFER, this.mesh.data, gl.STATIC_DRAW);
  }

  onRemove(_map: MLMap, gl: GL) {
    gl.deleteBuffer(this.buffer);
    gl.deleteProgram(this.program);
    this.program = null;
  }

  render(gl: GL, args: CustomRenderMethodInput) {
    const { map, program, uniforms: u, mesh } = this;
    if (!map || !program || !u) return;
    gl.useProgram(program);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer);
    let offset = 0;
    MESH.forEach(([, size], i) => {
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, size, gl.FLOAT, false, MESH_STRIDE * 4, offset * 4);
      offset += size;
    });
    const zoom = map.getZoom();
    const pixel = 1 / map.getPixelRatio();
    gl.uniformMatrix4fv(u.u_matrix, false, new Float32Array(args.defaultProjectionData.mainMatrix));
    // the world is 512 px wide at zoom 0
    gl.uniform1f(u.u_world, 512 * 2 ** zoom);
    gl.uniform1f(u.u_at, Math.min(this.at, 1e6));
    gl.uniform1f(u.u_edge, pixel / 2);
    // the world is drawn again on each side, and the lines with it: on each copy that the view shows
    const { clientWidth: w, clientHeight: h } = map.getContainer();
    const view = lngRange((x, y) => map.unproject([x, y]).lng, w, h, 20);
    const copies = copyShifts([[mesh.west], [mesh.east]], view.west, view.east);
    const pass = (from: number, count: number, look: Look) => {
      if (!count) return;
      gl.uniform2f(u.u_width, look.width[0], look.width[1]);
      gl.uniform1f(u.u_opacity, look.opacity ?? 1);
      gl.uniform1f(u.u_fade, (look.blur ?? 0) + pixel);
      gl.uniform4fv(u.u_color, look.color ? [...look.color, 1] : [0, 0, 0, 0]);
      gl.uniform2fv(u.u_dash, look.dash ?? [0, 0]);
      for (const shift of copies) {
        gl.uniform1f(u.u_copy, shift / 360);
        gl.drawArrays(gl.TRIANGLE_STRIP, from, count);
      }
    };
    const { casing, line, dashed } = LANE_LOOK;
    pass(0, mesh.solid, { ...casing, color: rgb(UI.white) });
    pass(0, mesh.solid, line);
    // the map draws the dashes of a zoom level longer as the camera comes closer, until the next level
    const longer = 2 ** (zoom - Math.floor(zoom));
    pass(mesh.solid, mesh.dashed, { width: dashed.width.map((v) => v * dashed.soft), dash: [ALT_DASH[0] * longer, (ALT_DASH[0] + ALT_DASH[1]) * longer] });
  }
}

/** The drawing that is on the map, if there is one. */
interface Drawing {
  src: string;
  /** what tells its lines from others: everything about them but their labels */
  lines: string;
  /** the map's own lines that it hides: the first so many of the source */
  hidden: number;
  /** the share of line `i` that is drawn at the moment */
  reach: (i: number) => number;
  /** every line whole, at once; the map's own take over as soon as they are there */
  stop: () => void;
  /** out of the way of another drawing: the map's own lines stay hidden */
  drop: () => void;
}
let drawing: Drawing | null = null;
/** Whether lanes are being drawn or wait to be, or the lines that come after them are coming in: another movement of the map comes after both. */
export const lanesDrawing = (): boolean => drawing !== null || (above?.shown ?? 1) < 1;

/** At the end the map's own lines may still be on their way (they are cut in tiles aside): the drawing stands in for them this long at most, ms. */
const STAND_IN_MS = 4000;

/** Puts the first `n` lines of a source out of sight (1), shows them again (0) or anything between: a state that the next frame reads, so that nothing is laid out again. */
function setAway(m: MLMap, src: string, n: number, away: number) {
  for (let id = 1; id <= n; id++) m.setFeatureState({ source: src, id }, { away });
}

/** The lines that lie over the lanes: how many the set has had since it was last whole on the map (each of them keeps its state), and how much of them shows. */
let above: { m: MLMap; src: string; n: number; shown: number } | null = null;
let stopComing = () => {};
/** Whether lanes have been drawn since the atlas opened: only before that can the routes have been on the map alone because the lanes were slow to come. */
let begun = false;

/** Whether the lines above the lanes are out of sight: the pointer does not find them then. */
export const aboveAway = (): boolean => above?.shown === 0;

function showAbove(shown: number) {
  if (!above || above.shown === shown) return;
  above.shown = shown;
  setAway(above.m, above.src, above.n, 1 - shown);
}

/**
 * The lines that come after the lanes, each time they are put on the map: `n` of them. While lanes are drawn they are out of sight, and the
 * pointer does not find them. Returns how much of a line is drawn at the moment, for the dots that move on it: they come back with the whole line.
 */
export function comeAfter(m: MLMap, src: string, n: number): () => number {
  const shown = above?.shown ?? (drawing ? 0 : 1);
  above = { m, src, n: shown < 1 ? Math.max(n, above?.n ?? 0) : n, shown };
  if (shown < 1) setAway(m, src, above.n, 1 - shown);
  return () => (above?.shown === 1 ? 1 : 0);
}

/** The lanes are drawn: the lines above them come in, or stand at once when the drawing was ended before its time. */
function comeIn(whole: boolean) {
  // routes that stood while the lanes were drawn (see `first`) have nowhere to come in from
  if (!whole || above?.shown !== 0) return showAbove(1);
  // as in `startDrawing`: a lost graphics context is heard before the map library lets go of the lines
  const stage = above.m.getCanvasContainer();
  const onLost = () => stopComing();
  stage.addEventListener('webglcontextlost', onLost, { capture: true });
  stopComing = playOnce({
    ms: ROUTES_IN_MS,
    draw: (at) => showAbove(routesShare(at)),
    end: () => {
      stage.removeEventListener('webglcontextlost', onLost, { capture: true });
      showAbove(1);
    },
  });
}

/** `first`: no lane is on the map and none has been drawn before these. */
function startDrawing(m: MLMap, src: string, lines: readonly Line[], key: string, hidden: number, first: boolean): Drawing {
  const layer = new LinesLayer(`${src}-draw`, lines);
  const casing = `${src}-casing`;
  // another set of lines, the icons or the names may move the lanes in the order of the layers: the drawing goes with them
  const place = () => {
    const order = m.getLayersOrder();
    if (order[order.indexOf(layer.id) + 1] !== casing) m.moveLayer(layer.id, casing);
  };
  // a lost graphics context is heard here on its way to the canvas, before the map library hears of it and lets go of every layer
  const stage = m.getCanvasContainer();
  let gone = false;
  let whole = false;
  let timer = 0;
  const leave = () => {
    gone = true;
    clearTimeout(timer);
    m.off('render', handOver);
    stage.removeEventListener('webglcontextlost', onLost, { capture: true });
    m.removeLayer(layer.id);
    if (drawing === self) drawing = null;
  };
  const show = () => {
    if (gone) return;
    setAway(m, src, hidden, 0);
    leave();
    comeIn(whole);
  };
  const handOver = () => {
    if (m.isSourceLoaded(src)) show();
    else place();
  };
  // the library puts its own layers back when the graphics card answers again, and never this one
  const onLost = () => {
    whole = false;
    show();
    self.stop();
  };
  const self: Drawing = {
    src,
    lines: key,
    hidden,
    reach: (i) => laneShare(i, lines.length, layer.at),
    stop: () => {},
    drop: () => {
      if (!gone) leave();
      self.stop();
    },
  };
  m.addLayer(layer, casing);
  stage.addEventListener('webglcontextlost', onLost, { capture: true });
  setAway(m, src, hidden, 1);
  stopComing();
  // on a slow connection the routes may come before the first lanes: what the visitor has seen is not taken away
  if (!first || covered() || !above?.n) showAbove(0);
  begun = true;
  self.stop = playOnce({
    ms: lanesMs(lines.length),
    // on a map that opens, the lanes leave ports of a land that is there
    inSight: () => m.isSourceLoaded('countries'),
    draw: (at) => {
      layer.at = at;
      place();
      m.triggerRepaint();
    },
    end: (all) => {
      if (gone) return;
      whole = all;
      layer.at = Infinity;
      m.triggerRepaint();
      timer = window.setTimeout(show, STAND_IN_MS);
      m.on('render', handOver);
      handOver();
    },
  });
  return self;
}

/**
 * What a new set of lines does to the drawing. `grow`: these lines are drawn from their first point to their last, unless a movement may not
 * start (the map's own lines then simply stand). Without it, the same lines put again (their labels changed) leave a drawing that runs as
 * it is, and other lines end it. `before` is the number of lines that the set had until now: they are out of sight from the first moment.
 * Returns how much of line `i` is drawn at the moment, for the dots that move on the lines; nothing when no line is being drawn.
 */
export function growLines(m: MLMap, src: string, lines: readonly Line[], before: number, grow: boolean): ((i: number) => number) | undefined {
  const key = JSON.stringify(lines.map(({ properties: { label: _label, ...look } }) => look));
  if (drawing?.src === src && drawing.lines === key) return drawing.reach;
  const starts = grow && lines.length > 0 && canPlay();
  if (!starts) {
    if (drawing?.src === src) drawing.stop();
    return undefined;
  }
  const hidden = Math.max(before, lines.length, drawing?.hidden ?? 0);
  try {
    drawing?.drop();
    drawing = startDrawing(m, src, lines, key, hidden, before === 0 && !begun);
    return drawing.reach;
  } catch (e) {
    // a graphics card that does not take the program: the map's own lines stand
    console.warn('the lanes are not drawn from port to port', e);
    if (m.getLayer(`${src}-draw`)) m.removeLayer(`${src}-draw`);
    setAway(m, src, hidden, 0);
    drawing = null;
    showAbove(1);
    return undefined;
  }
}
