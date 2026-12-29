/**
 * The lanes and the freight routes drawn from port to port: for two seconds a layer of the map draws the lines of a set itself, each from its
 * loading port to its discharge port, in the place of the set in the order of the layers (names and icons stay over it, and the routes over
 * the lanes) and with the look of the map's own lines, which wait hidden under it (the feature state `away`, see `ensureLineSet`) and can be
 * pointed at and clicked from the first moment. At the end the drawing leaves and they show, in one frame. The lines follow a camera that
 * moves, as they are places on the map. Each set has its own drawing: the two start in one frame, or each when its file is there.
 *
 * One buffer holds every line of a set and does not change: the program works out where each line ends from the time alone, so a frame costs
 * one more layer. What is drawn when, and the shape of the lines, are the rules of `laneDrawRules.ts`.
 */
import type { Feature, LineString } from 'geojson';
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MLMap } from 'maplibre-gl';
import type { LineFeatureProps } from './controller';
import { canPlay, playOnce } from '../lib/playOnce';
import { ALT_DASH, ROUTE_DASH, UI } from '../lib/palette';
import { copyShifts } from './copies';
import { lngRange } from './overlayRules';
import { LANE_LOOK, LANE_MS, MESH, MESH_STRIDE, PACE_GLSL, dashStretch, laneMesh, laneShare, lanesMs, routesEdge } from './laneDrawRules';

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
uniform float u_dash;
attribute vec2 a_place;
attribute vec2 a_out;
attribute vec3 a_line;
attribute vec3 a_color;
attribute vec3 a_lane;
attribute vec4 a_dash;
varying vec3 v_color;
varying vec4 v_px;
varying vec4 v_dash;
float pace(float x) { return ${PACE_GLSL}; }
void main() {
  float x = clamp((u_at - a_lane.y) / ${LANE_MS.toFixed(1)}, 0.0, 1.0);
  float width = mix(u_width.x, u_width.y, a_lane.x);
  float reach = width * 0.5 + u_edge;
  v_color = a_color;
  v_dash = a_dash * width * u_dash;
  v_px = vec4(a_line.x * u_world + a_line.z * reach, pace(x) * a_lane.z * u_world, a_line.y * reach, reach);
  gl_Position = x > 0.0 ? u_matrix * vec4(a_place + vec2(u_copy, 0.0) + a_out * reach / u_world, 0.0, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
}`;

// v_px, all in px: how far along the line, where the line ends now, how far from its middle, where its edge is. The edge fades as in the
// map's own program: over one pixel of the screen, and over the blur of the layer. v_dash, in px: drawn, empty, drawn, empty (zeros: no dash)
const FRAGMENT = `
precision highp float;
uniform vec4 u_color;
uniform float u_opacity;
uniform float u_fade;
varying vec3 v_color;
varying vec4 v_px;
varying vec4 v_dash;
void main() {
  float past = max(v_px.x - v_px.y, -v_px.x);
  float away = abs(v_px.z);
  float alpha = u_opacity;
  if (v_dash.x > 0.0) {
    if (past > 0.0) discard;
    float second = v_dash.x + v_dash.y;
    float at = mod(v_px.x, second + v_dash.z + v_dash.w);
    float inside = max(min(at, v_dash.x - at), min(at - second, second + v_dash.z - at));
    alpha *= clamp(inside / u_fade + 0.5, 0.0, 1.0);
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
  /** the lines with dashes are drawn with them, this many times as long as in their pattern; without it every line is drawn whole */
  dash?: number;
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

  /** `edge`: how much of the white edge shows at a zoom */
  constructor(readonly id: string, lines: readonly Line[], private edge: (zoom: number) => number) {
    this.mesh = laneMesh(
      lines.map(({ geometry, properties: p }) => ({ coords: geometry.coordinates, color: p.color, w: p.w, dash: p.dash ? ALT_DASH : p.pat && ROUTE_DASH[p.pat], soft: p.dash })),
    );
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
      gl.uniform1f(u.u_dash, look.dash ?? 0);
      for (const shift of copies) {
        gl.uniform1f(u.u_copy, shift / 360);
        gl.drawArrays(gl.TRIANGLE_STRIP, from, count);
      }
    };
    const { casing, line, dashed } = LANE_LOOK;
    const dash = dashStretch(zoom);
    pass(0, mesh.edged, { ...casing, opacity: casing.opacity * this.edge(zoom), color: rgb(UI.white) });
    pass(0, mesh.edged, { ...line, dash });
    pass(mesh.edged, mesh.soft, { width: dashed.width.map((v) => v * dashed.soft), dash });
  }
}

/** The drawing of a set of lines. */
interface Drawing {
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
/** The drawings that are on the map, each by the source of its set. */
const drawings = new Map<string, Drawing>();
/** Whether lanes or routes are being drawn or wait to be: another movement of the map comes after them. */
export const linesDrawing = (): boolean => drawings.size > 0;

/** At the end the map's own lines may still be on their way (they are cut in tiles aside): the drawing stands in for them this long at most, ms. */
const STAND_IN_MS = 4000;

/** Puts the first `n` lines of a source out of sight (1) or shows them again (0): a state that the next frame reads, so that nothing is laid out again. */
function setAway(m: MLMap, src: string, n: number, away: 0 | 1) {
  for (let id = 1; id <= n; id++) m.setFeatureState({ source: src, id }, { away });
}

function startDrawing(m: MLMap, src: string, lines: readonly Line[], key: string, hidden: number): Drawing {
  const layer = new LinesLayer(`${src}-draw`, lines, src === 'ls-routes' ? routesEdge : () => 1);
  const casing = `${src}-casing`;
  // another set of lines, the icons or the names may move the set in the order of the layers: the drawing goes with it
  const place = () => {
    const order = m.getLayersOrder();
    if (order[order.indexOf(layer.id) + 1] !== casing) m.moveLayer(layer.id, casing);
  };
  // a lost graphics context is heard here on its way to the canvas, before the map library hears of it and lets go of every layer
  const stage = m.getCanvasContainer();
  let gone = false;
  let timer = 0;
  const leave = () => {
    gone = true;
    clearTimeout(timer);
    m.off('render', handOver);
    stage.removeEventListener('webglcontextlost', onLost, { capture: true });
    m.removeLayer(layer.id);
    if (drawings.get(src) === self) drawings.delete(src);
  };
  const show = () => {
    if (gone) return;
    setAway(m, src, hidden, 0);
    leave();
  };
  const handOver = () => {
    if (m.isSourceLoaded(src)) show();
    else place();
  };
  // the library puts its own layers back when the graphics card answers again, and never this one
  const onLost = () => {
    show();
    self.stop();
  };
  const self: Drawing = {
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
  self.stop = playOnce({
    ms: lanesMs(lines.length),
    // on a map that opens, the lines leave ports of a land that is there
    inSight: () => m.isSourceLoaded('countries'),
    draw: (at) => {
      layer.at = at;
      place();
      m.triggerRepaint();
    },
    end: () => {
      if (gone) return;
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
  const running = drawings.get(src);
  if (running?.lines === key) return running.reach;
  if (!grow || !lines.length || !canPlay()) {
    running?.stop();
    return undefined;
  }
  const hidden = Math.max(before, lines.length, running?.hidden ?? 0);
  try {
    running?.drop();
    const drawing = startDrawing(m, src, lines, key, hidden);
    drawings.set(src, drawing);
    return drawing.reach;
  } catch (e) {
    // a graphics card that does not take the program: the map's own lines stand
    console.warn('the lines are not drawn from port to port', e);
    if (m.getLayer(`${src}-draw`)) m.removeLayer(`${src}-draw`);
    setAway(m, src, hidden, 0);
    drawings.delete(src);
    return undefined;
  }
}
