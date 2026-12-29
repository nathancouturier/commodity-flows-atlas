/**
 * Tests of the mark of the atlas, "The dividers", and of the files that carry it:
 * `node --test web/scripts/brand-mark.test.mjs`.
 *
 * The mark is drawn once, in src/lib/brandMark.ts. Held here:
 *  1. the drawing: two legs that mirror each other, the arc between them and the head, in the middle of the box and in the colours of the palette, with no id;
 *  2. the movement: every piece ends on its place in the drawing, the legs turn about the hinge and in step, the arc is drawn by the dash of its line;
 *  3. one drawing: the top bar, the waiting sign, the opening and the icon script take it from the module, no other file types it, and the two
 *     files that cannot import it (public/404.html, public/favicon.svg) hold the module's own text;
 *  4. the icons, read pixel by pixel: the tab icon stands bare with a light edge, the icons that a system cuts itself have a full ground, and the
 *     maskable one keeps the whole mark inside the circle that every mask leaves.
 *
 * What a browser makes of the drawing is not run in this file.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { EASE_OUT, EASE_SAME, HINGE, MARK_BOX, MARK_EVERY_MS, MARK_MOVES, MARK_MS, MARK_SIZE, markEdge, markSvg } from '../src/lib/brandMark.ts';
import { OPENING } from '../src/lib/markRules.ts';
import { BRAND, BRAND_ON_NAVY, UI } from '../src/lib/palette.ts';
import { coverStyle } from './opening.mjs';

const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (...p) => fs.readFileSync(path.join(WEB, ...p), 'utf8');

// ---------------------------------------------------------------- 1. the drawing

/** The corners of a path made of straight lines (`M`, `L`, `H`, `Z` in capitals). */
function corners(d) {
  const at = [0, 0];
  return [...d.matchAll(/([MLH])([-\d. ]+)/g)].map(([, c, n]) => {
    const v = n.trim().split(' ').map(Number);
    at[0] = v[0];
    if (c !== 'H') at[1] = v[1];
    return [...at];
  });
}
const pathOf = (part) => new RegExp(`<path class="${part}" d="([^"]+)"`).exec(markSvg())[1];
const LEGS = [pathOf('mark-west'), pathOf('mark-east')];
const ARC = pathOf('mark-arc');

test('the drawing stands in the middle of its box: the two legs mirror each other, the arc runs from one to the other and the head is over them', () => {
  assert.equal(MARK_BOX, `0 0 ${MARK_SIZE} ${MARK_SIZE}`);
  const mid = MARK_SIZE / 2;
  const [west, east] = LEGS.map(corners);
  assert.deepEqual(west.map(([x, y]) => [2 * mid - x, y]), east);
  assert.equal(HINGE.x, mid);
  const [head, pin] = [...markSvg().matchAll(/<circle[^>]*cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"/g)].map((m) => m.slice(1).map(Number));
  assert.deepEqual([head.slice(0, 2), pin.slice(0, 2)], [[HINGE.x, HINGE.y], [HINGE.x, HINGE.y]]);
  assert.ok(pin[2] < head[2] / 2);
  // the room above the head and under the points is the same to within a unit, and nothing of the open dividers leaves the box
  const [top, bottom] = [HINGE.y - head[2], MARK_SIZE - Math.max(...west.map(([, y]) => y))];
  assert.ok(top > 0 && bottom > 0 && Math.abs(top - bottom) <= 1, `${top} above, ${bottom} below`);
  // the arc begins and ends in the legs: between the two edges of a leg at its height
  const [, x0, y0, x1, y1] = /^M([\d.]+) ([\d.]+)C.* ([\d.]+) ([\d.]+)$/.exec(ARC).map(Number);
  assert.deepEqual([2 * mid - x0, y0], [x1, y1]);
  const edge = ([ax, ay], [bx, by]) => ax + ((bx - ax) * (y0 - ay)) / (by - ay);
  assert.ok(x0 > edge(west[4], west[0]) && x0 < edge(west[1], west[2]), 'the arc starts on the west leg');
});

test('the drawing takes its colours from the palette: the legs, the arc, the head and the pin', () => {
  const colours = (svg) => [...svg.matchAll(/(?:fill|stroke)="(#[^"]+)"/g)].map((m) => m[1]);
  for (const c of [BRAND, BRAND_ON_NAVY]) assert.deepEqual(colours(markSvg(c)), [c.leg, c.leg, c.arc, c.leg, c.pin]);
  assert.equal(markSvg(), markSvg(BRAND), 'the colours of the day unless others are asked for');
  assert.doesNotMatch(read('src', 'lib', 'brandMark.ts'), /#[0-9a-fA-F]{3,8}\b(?!\w)/, 'the module types no colour');
});

test('one page can hold the mark more than once: nothing in the drawing has an id or points to one', () => {
  assert.doesNotMatch(markSvg() + markEdge(UI.panel, 4), /\bid=|url\(|href/);
  const mark = read('src', 'components', 'ui.tsx').match(/export function BrandMark\(\) \{[\s\S]*?\n\}/)?.[0] ?? '';
  assert.match(mark, /viewBox=\{MARK_BOX\} aria-hidden="true" dangerouslySetInnerHTML=\{\{ __html: markSvg\(\) \}\}/);
});

test('the edge under the mark has the same shapes, wider by the same width on every side, and fills the room between the legs', () => {
  const edge = markEdge(UI.panel, 3);
  assert.match(edge, new RegExp(`^<g fill="${UI.panel}" stroke="${UI.panel}" stroke-width="6" stroke-linejoin="round">`));
  for (const d of LEGS) assert.ok(edge.includes(`<path d="${d}"/>`));
  assert.ok(edge.includes(`<path d="${ARC}" fill="none" stroke-width="${Number(/stroke-width="([\d.]+)"/.exec(markSvg())[1]) + 6}"/>`));
  assert.ok(edge.includes(`<path d="M${HINGE.x} ${HINGE.y}L${ARC.slice(1)}Z" stroke="none"/>`));
});

// ---------------------------------------------------------------- 2. the movement

/** What a list of `translate`, `rotate` and `scale` does to the point (x, y). */
function moved(transform, [x, y]) {
  const steps = [...transform.matchAll(/(translate|rotate|scale)\(([^)]+)\)/g)].map(([, f, v]) => [f, v.split(',').map(parseFloat)]);
  assert.ok(steps.length > 0, transform);
  return steps.reduceRight(([px, py], [f, v]) => {
    if (f === 'translate') return [px + v[0], py + v[1]];
    if (f === 'scale') return [px * v[0], py * v[0]];
    const a = (v[0] * Math.PI) / 180;
    return [px * Math.cos(a) - py * Math.sin(a), px * Math.sin(a) + py * Math.cos(a)];
  }, [x, y]);
}
const same = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < 1e-9);
const POINTS = [[0, 0], [10, 62], [54, 62], [32, 40]];

test('each piece of the movement is one piece of the drawing, and it changes the transform and the opacity, the arc the dash of its line', () => {
  assert.deepEqual(MARK_MOVES.map((m) => m.part), ['mark-pin', 'mark-west', 'mark-east', 'mark-arc']);
  for (const m of MARK_MOVES) {
    assert.equal(markSvg().split(`class="${m.part}"`).length, 2, `${m.part} stands once in the drawing`);
    const may = m.part === 'mark-arc' ? ['strokeDasharray', 'strokeDashoffset', 'opacity', 'offset'] : ['transform', 'opacity', 'offset'];
    for (const f of m.frames) assert.deepEqual(Object.keys(f).filter((k) => !may.includes(k)), [], m.part);
  }
});

test('every piece ends on its place in the drawing, so a mark at rest and a mark that never moved are the same picture', () => {
  for (const m of MARK_MOVES) {
    const last = m.frames.at(-1);
    assert.equal(last.opacity ?? 1, 1, m.part);
    if (last.transform) for (const p of POINTS) assert.ok(same(moved(last.transform, p), p), `${m.part}: ${last.transform}`);
  }
  // the arc is measured as one unit long: a dash of one unit without an offset is the whole line
  const arc = MARK_MOVES.at(-1);
  assert.match(markSvg(), /class="mark-arc" d="[^"]+" pathLength="1"/);
  assert.equal(arc.frames.at(-1).strokeDashoffset, 0);
  for (const f of arc.frames) {
    const [dash, gap] = f.strokeDasharray.split(' ').map(Number);
    assert.ok(dash === 1 && gap > 1, 'and the gap is longer than the line');
  }
  assert.deepEqual([arc.frames[0].strokeDashoffset, arc.frames[0].opacity], [1, 0], 'before its time nothing of the arc is seen');
});

test('the pieces turn and grow about the hinge, and the legs keep in step', () => {
  const hinge = [HINGE.x, HINGE.y];
  for (const m of MARK_MOVES) for (const f of m.frames) if (f.transform) assert.ok(same(moved(f.transform, hinge), hinge), `${m.part}: ${f.transform}`);
  const [west, east] = ['mark-west', 'mark-east'].map((p) => MARK_MOVES.find((m) => m.part === p));
  assert.deepEqual([west.ms, west.delay, west.easing, west.frames.map((f) => f.offset)], [east.ms, east.delay, east.easing, east.frames.map((f) => f.offset)]);
  west.frames.forEach((f, i) => {
    const [a, b] = [moved(f.transform, [10, 62]), moved(east.frames[i].transform, [54, 62])];
    assert.ok(same([MARK_SIZE - a[0], a[1]], b), `frame ${i}: the two points mirror each other`);
  });
  // closed, the two points stand together; open too far, they stand wider than at rest
  const gap = (f) => MARK_SIZE - 2 * moved(f.transform, [10, 62])[0];
  assert.ok(gap(west.frames[0]) < 0.3 * gap(west.frames.at(-1)) && gap(west.frames[1]) > gap(west.frames.at(-1)));
  assert.doesNotMatch(read('src', 'styles', 'app.css') + markSvg(), /\.mark-(pin|west|east|arc)|transform-origin="/, 'no style sheet moves a piece of the mark');
});

test('the movement is the one that was chosen: the pin comes, the closed legs open a little too far and back, the arc is drawn from one to the other', () => {
  assert.deepEqual(
    MARK_MOVES.map((m) => [m.part, m.delay, m.ms, m.easing]),
    [
      ['mark-pin', 0, 320, EASE_OUT],
      ['mark-west', 100, 620, EASE_SAME],
      ['mark-east', 100, 620, EASE_SAME],
      ['mark-arc', 620, 300, EASE_SAME],
    ],
  );
  assert.deepEqual(MARK_MOVES[0].frames.map((f) => [/scale\(([\d.]+)\)/.exec(f.transform)[1], f.offset]), [['0', undefined], ['1.25', 0.6], ['1', undefined]]);
  assert.deepEqual(MARK_MOVES[1].frames.map((f) => [/rotate\(([-\d.]+)deg\)/.exec(f.transform)[1], f.offset]), [['-17', undefined], ['4', 0.7], ['0', undefined]]);
  assert.deepEqual(MARK_MOVES[3].frames.map((f) => [f.strokeDashoffset, f.opacity, f.offset]), [[1, 0, undefined], [0.985, 1, 0.015], [0, 1, undefined]]);
  assert.deepEqual([EASE_OUT, EASE_SAME], ['cubic-bezier(.2,.75,.25,1)', 'cubic-bezier(.65,0,.35,1)']);
});

test('the movement takes about a second, the arc ends it, and a mark that waits rests before it begins again', () => {
  assert.equal(MARK_MS, Math.max(...MARK_MOVES.map((m) => m.delay + m.ms)));
  assert.equal(MARK_MS, MARK_MOVES.at(-1).delay + MARK_MOVES.at(-1).ms, 'the last piece of the list is the one that ends last');
  assert.ok(MARK_MS >= 900 && MARK_MS <= 1100, `${MARK_MS} ms`);
  assert.ok(MARK_EVERY_MS - MARK_MS >= 300, 'at least 0.3 s of rest');
});

test('closed, the legs reach a little below the box: the opening and the waiting sign do not cut them, and the words stand lower than they reach', () => {
  const legs = MARK_MOVES.filter((m) => /west|east/.test(m.part));
  const low = Math.max(...legs.flatMap((m) => m.frames.flatMap((f) => corners(pathOf(m.part)).map((p) => moved(f.transform, p)[1]))));
  const below = low / MARK_SIZE - 1; // as a part of the size of the mark
  assert.ok(below > 0 && below < 0.05, `${below}`);
  const css = read('src', 'styles', 'app.css');
  const px = (name, rule) => Number(new RegExp(`${name}: ?(\\d+)px`).exec(rule)[1]);
  const sign = css.match(/\n\.waiting \.brand-mark \{[\s\S]*?\}/)[0];
  for (const [where, size, own, room] of [
    ['the opening', OPENING.markPx, /#opening svg\{[^}]*\}/.exec(coverStyle({}))[0], px('gap', coverStyle({}))],
    ['the waiting sign', px('width', sign), sign, px('gap', css.match(/\n\.waiting \{[\s\S]*?\}/)[0])],
  ]) {
    assert.match(own, /overflow: ?visible;/, where);
    assert.ok(room >= 2 * below * size, `${where}: ${room} px under the mark, whose legs reach ${below * size} px below it`);
  }
});

// ---------------------------------------------------------------- 3. one drawing

/** The files of the site that hold the text of one of the shapes. */
function holders(files, shapes) {
  return Object.entries(files).filter(([, text]) => shapes.some((d) => text.includes(d))).map(([f]) => f);
}
const SHAPES = [...LEGS, ARC];

test('the shape of the mark is typed in its module and in the two files that cannot import it, and nowhere else', () => {
  assert.deepEqual(holders({ 'a.ts': `x ${SHAPES[1]} y`, 'b.ts': 'M0 0H1' }, SHAPES), ['a.ts'], 'the rule finds a copy');
  const files = {};
  const walk = (dir) => {
    for (const e of fs.readdirSync(path.join(WEB, dir), { withFileTypes: true })) {
      const p = `${dir}/${e.name}`;
      if (e.isDirectory()) walk(p);
      else if (/\.(tsx?|mjs|cjs|css|html|svg|webmanifest)$/.test(e.name)) files[p] = read(p);
    }
  };
  for (const d of ['src', 'scripts']) walk(d);
  // public/data is a link to the data of the site: only the files of the folder itself are read
  for (const f of fs.readdirSync(path.join(WEB, 'public'))) if (/\.(html|svg|webmanifest)$/.test(f)) files[`public/${f}`] = read('public', f);
  files['index.html'] = read('index.html');
  assert.ok(Object.keys(files).length > 200, `${Object.keys(files).length} files read`);
  assert.deepEqual(holders(files, SHAPES).sort(), ['public/404.html', 'public/favicon.svg', 'src/lib/brandMark.ts']);
});

test('the page for a missing address holds the mark as the module draws it, hidden from screen readers', () => {
  const svg = /<svg[\s\S]*?<\/svg>/.exec(read('public', '404.html'))?.[0];
  assert.equal(svg, `<svg viewBox="${MARK_BOX}" aria-hidden="true">${markSvg()}</svg>`);
  assert.match(read('public', '404.html'), /\n\s*svg \{\s*width: 64px;\s*height: 64px;\s*\}/, 'and at a size of its own');
});

test('the tab icon is the mark on its light edge and nothing else', () => {
  const m = new RegExp(`^<svg xmlns="http://www\\.w3\\.org/2000/svg" viewBox="${MARK_BOX}"><g transform="translate\\(32 32\\) scale\\(([\\d.]+)\\) translate\\(-32 -([\\d.]+)\\)">([\\s\\S]*)</g></svg>\\n$`).exec(read('public', 'favicon.svg'));
  assert.ok(m, 'one group, made smaller');
  const wide = Number(/ stroke-width="([\d.]+)"/.exec(m[3])[1]) / 2;
  assert.equal(m[3], markEdge(UI.panel, wide) + markSvg());
  assert.ok(wide >= 3, 'an edge that is seen at 16 pixels');
  const [k, y] = [Number(m[1]), Number(m[2])];
  const [top, bottom] = [HINGE.y - 9 - wide, 62 + wide].map((v) => 32 + (v - y) * k);
  assert.ok(top >= 0 && bottom <= MARK_SIZE && bottom - top > 0.95 * MARK_SIZE, `the whole edge is in the box, and fills it: ${top} to ${bottom}`);
});

test('the bar, the waiting sign, the opening and the icon script take the drawing from the module', () => {
  const ui = read('src', 'components', 'ui.tsx');
  assert.match(ui, /import \{ MARK_BOX, markSvg \} from '\.\.\/lib\/brandMark';/);
  assert.match(ui.match(/function WaitingSign[\s\S]*?\n\}/)[0], /<BrandMark \/>/);
  assert.match(read('src', 'components', 'TopBar.tsx'), /<BrandMark \/>/);
  for (const f of ['opening.mjs', 'make-icons.mjs']) assert.match(read('scripts', f), /import \{[^}]*\bmarkSvg\b[^}]*\} from '\.\.\/src\/lib\/brandMark\.ts';/, f);
});

test('the mark is square wherever it stands, and a long name beside it does not squeeze it', () => {
  const rules = [...read('src', 'styles', 'app.css').matchAll(/\.brand-mark \{([^}]*)\}/g)].map((m) => m[1]);
  assert.equal(rules.length, 3, 'the bar, the waiting sign and the bar of a wide screen');
  for (const r of rules) {
    const [, w, h] = /width: (\d+)px;\s*height: (\d+)px;/.exec(r);
    assert.equal(w, h, r);
  }
  assert.match(rules[0], /flex: none;/);
});

// ---------------------------------------------------------------- 4. the icons

/** The pixels of a PNG file of 8 bits a channel, with or without an alpha channel: its width, its height and `at(x, y)`, four numbers. */
function pixels(buf) {
  const w = buf.readUInt32BE(16);
  const h = buf.readUInt32BE(20);
  assert.equal(buf[24], 8, 'eight bits a channel');
  const n = { 2: 3, 6: 4 }[buf[25]];
  assert.ok(n && buf[28] === 0, 'true colour, not interlaced');
  const parts = [];
  for (let i = 8; i < buf.length; ) {
    const size = buf.readUInt32BE(i);
    if (buf.toString('latin1', i + 4, i + 8) === 'IDAT') parts.push(buf.subarray(i + 8, i + 8 + size));
    i += size + 12;
  }
  const raw = zlib.inflateSync(Buffer.concat(parts));
  const row = w * n;
  const out = Buffer.alloc(row * h);
  for (let y = 0; y < h; y++) {
    const filter = raw[y * (row + 1)];
    for (let x = 0; x < row; x++) {
      const left = x >= n ? out[y * row + x - n] : 0;
      const up = y ? out[(y - 1) * row + x] : 0;
      const corner = x >= n && y ? out[(y - 1) * row + x - n] : 0;
      const p = left + up - corner;
      const [a, b, c] = [Math.abs(p - left), Math.abs(p - up), Math.abs(p - corner)];
      const guess = [0, left, up, (left + up) >> 1, a <= b && a <= c ? left : b <= c ? up : corner][filter];
      out[y * row + x] = raw[y * (row + 1) + 1 + x] + guess;
    }
  }
  return { w, h, at: (x, y) => [0, 1, 2, 3].map((i) => (i < n ? out[(y * w + x) * n + i] : 255)) };
}

const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const near = (px, hex, by = 6) => px[3] > 250 && rgb(hex).every((v, i) => Math.abs(v - px[i]) <= by);
const each = function* (img) {
  for (let y = 0; y < img.h; y++) for (let x = 0; x < img.w; x++) yield [x, y, Math.hypot(x + 0.5 - img.w / 2, y + 0.5 - img.h / 2) / img.w];
};

/** The pixels that are not wholly opaque. */
const openings = (img) => [...each(img)].filter(([x, y]) => img.at(x, y)[3] < 255).length;
/** The pixels that are not the ground's outside a circle of `share` of the width about the centre. */
const outside = (img, ground, share) => [...each(img)].filter(([x, y, r]) => r > share / 2 && !near(img.at(x, y), ground)).length;
/** A picture made of a rule, for the two directions of the rules above. */
const draw = (w, f) => ({ w, h: w, at: (x, y) => [...rgb(f(Math.hypot(x + 0.5 - w / 2, y + 0.5 - w / 2) / w)), 255] });

/** A mask leaves at least the circle of 80% of the width: whatever stands outside it can be cut. */
const SAFE = 0.8;

/** The dark pixels of the mark that touch a pixel the ground of the system shows through. */
function bare(img) {
  const clear = (x, y) => x < 0 || y < 0 || x >= img.w || y >= img.h || img.at(x, y)[3] < 100;
  return [...each(img)].filter(([x, y]) => {
    const p = img.at(x, y);
    return p[3] > 200 && Math.max(p[0], p[1], p[2]) < 110 && [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => clear(x + a, y + b));
  }).length;
}

test('the rules of the icons see a mark that a mask would cut, a ground with holes and a dark shape without its edge', () => {
  assert.equal(outside(draw(64, (r) => (r < 0.3 ? BRAND_ON_NAVY.arc : UI.navy)), UI.navy, SAFE), 0);
  assert.ok(outside(draw(64, (r) => (r < 0.45 ? BRAND_ON_NAVY.arc : UI.navy)), UI.navy, SAFE) > 0);
  assert.equal(openings(draw(16, () => UI.navy)), 0);
  assert.equal(openings({ w: 2, h: 2, at: (x) => [0, 0, 0, x ? 255 : 0] }), 2);
  const ring = (inner) => ({ w: 16, h: 16, at: (x, y) => { const r = Math.hypot(x - 7.5, y - 7.5); return [...rgb(r < inner ? BRAND.leg : UI.panel), r < 6 ? 255 : 0]; } });
  assert.equal(bare(ring(4)), 0);
  assert.ok(bare(ring(6)) > 0);
});

test('the Apple icon and the maskable icon have a full ground, and the whole mark of the maskable one is inside the circle that every mask leaves', () => {
  for (const name of ['apple-touch-icon.png', 'icon-maskable-512.png']) {
    const img = pixels(fs.readFileSync(path.join(WEB, 'public', name)));
    assert.equal(openings(img), 0, `${name}: no pixel lets the ground of the system through`);
    assert.equal(outside(img, UI.navy, SAFE), 0, `${name}: the mark is inside the safe circle`);
    assert.ok(outside(img, UI.navy, 0.6) > 0, `${name}: the mark is higher than half of the icon`);
  }
});

test('the tab icon stands bare: no tile in its corners, and a light edge all around, which keeps its shape on a dark tab bar', () => {
  const img = pixels(fs.readFileSync(path.join(WEB, 'public', 'favicon-32.png')));
  for (const [x, y] of [[0, 0], [31, 0], [0, 31], [31, 31]]) assert.equal(img.at(x, y)[3], 0, `corner ${x},${y}`);
  assert.equal(bare(img), 0, 'no dark pixel of the mark touches the ground of the system');
  assert.ok([...each(img)].filter(([x, y]) => near(img.at(x, y), UI.panel, 12)).length >= 60, 'the edge is there');
});

test('the installed icons are rounded tiles, and every icon carries the mark: its one pin is where the drawing puts it', () => {
  for (const [name, colours] of [['favicon-32.png', BRAND], ['apple-touch-icon.png', BRAND_ON_NAVY], ['icon-192.png', BRAND_ON_NAVY], ['icon-512.png', BRAND_ON_NAVY], ['icon-maskable-512.png', BRAND_ON_NAVY]]) {
    const img = pixels(fs.readFileSync(path.join(WEB, 'public', name)));
    if (/^icon-\d/.test(name)) assert.equal(img.at(0, 0)[3], 0, `${name}: rounded`);
    const pin = [...each(img)].filter(([x, y]) => near(img.at(x, y), colours.pin)).map(([x, y]) => [(x + 0.5) / img.w, (y + 0.5) / img.h]);
    assert.ok(pin.length > 0, `${name}: the pin is there`);
    const mid = (i) => (Math.min(...pin.map((p) => p[i])) + Math.max(...pin.map((p) => p[i]))) / 2;
    const size = (i) => Math.max(...pin.map((p) => p[i])) - Math.min(...pin.map((p) => p[i]));
    assert.ok(Math.abs(mid(0) - 0.5) < 0.02 && mid(1) > 0.15 && mid(1) < 0.3, `${name}: on the axis and near the top, ${mid(0)} ${mid(1)}`);
    assert.ok(size(0) < 0.15 && size(1) < 0.15, `${name}: one pin`);
    // two legs stand on the line of the feet, one on each side of the axis
    const feet = [...each(img)].filter(([x, y]) => near(img.at(x, y), colours.leg) && y > img.h * 0.68).map(([x]) => (x + 0.5) / img.w);
    assert.ok(feet.some((x) => x < 0.45) && feet.some((x) => x > 0.55) && !feet.some((x) => Math.abs(x - 0.5) < 0.04), `${name}: two feet`);
    // the arc runs from one to the other, between the pin and the feet, in the colour of the palette
    const arc = [...each(img)].filter(([x, y]) => near(img.at(x, y), colours.arc)).map(([x, y]) => [(x + 0.5) / img.w, (y + 0.5) / img.h]);
    assert.ok(arc.some(([x]) => x < 0.47) && arc.some(([x]) => x > 0.53) && arc.every(([, y]) => y > 0.5 && y < 0.75), `${name}: the arc is there`);
  }
});
