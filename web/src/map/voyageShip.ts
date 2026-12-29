/**
 * One voyage: a small ship that runs a lane once, from its loading port to its discharge port, after the lane was selected and the camera
 * has arrived, with a label that names the voyage, counts the days at sea and ends on the figures of the lane's page. It is a drawing: no
 * position of a ship is known here, and the label says so the whole time. It takes no pointer and no focus, assistive technology is not told
 * of it (the page beside the map holds the same figures), and it leaves nothing behind. What it shows when is in `voyageRules.ts`.
 */
import { canPlay, onInterruption, playOnce } from '../lib/playOnce';
import { getMap, viewPadding } from './controller';
import { pathCopies, screenPath } from './copies';
import { lngRange } from './overlayRules';
import { DRAWING_WORDS, TAG_ROOM, VOYAGE_MS, clearOf, pathFits, shipAt, tagAt, voyageAt, voyageLabel, type Area, type VoyageText } from './voyageRules';

/** The camera is at rest when nothing has moved it for this long, ms: the page of a lane sends it to the lane a second time while it flies. */
const REST_MS = 150;
/** How far a point of the lane may lie outside the free part of the map, px (the camera of a small screen cannot always go far enough out). */
const SLACK = 12;

const SHIP = '<svg class="voyage-ship" viewBox="-20 -8 40 16"><path d="M-13 -5.5H5C10 -5.5 14 -2.5 17 0C14 2.5 10 5.5 5 5.5H-13Z"/></svg>';

let end: (() => void) | null = null;

/** Ends the voyage that waits or runs, if there is one. */
export function endVoyage() {
  end?.();
  end = null;
}

/** What the elements of `selector`, which are drawn over the map, leave free of an area of it now. */
const without = (area: Area, selector: string): Area =>
  [...document.querySelectorAll(selector)].reduce((free, el) => clearOf(free, el.getBoundingClientRect()), area);

/** Draws the voyage along `coords`, one copy of the lane, with the label whole in `area`: returns the function that ends it. */
function run(m: NonNullable<ReturnType<typeof getMap>>, coords: [number, number][], text: VoyageText, area: Area): () => void {
  const box = document.createElement('div');
  box.className = 'voyage';
  box.setAttribute('aria-hidden', 'true');
  box.innerHTML = `${SHIP}<div class="voyage-tag"><b></b><small>${DRAWING_WORDS}</small></div>`;
  // the first frame puts both in their place
  box.style.opacity = '0';
  // a label is never wider than the free part of the map: a long name takes two lines
  box.style.setProperty('--voyage-w', `${area.right - area.left - 16}px`);
  // over the markers and under the zoom buttons, which have one level: the place in the document decides
  const root = m.getContainer();
  root.insertBefore(box, root.querySelector('.maplibregl-control-container'));
  const [ship, tag] = [box.querySelector('svg')!, box.querySelector<HTMLElement>('.voyage-tag')!];
  const line = tag.querySelector('b')!;
  const buttons = root.querySelector('.maplibregl-ctrl-top-right')?.getBoundingClientRect();
  let size = { w: 0, h: 0 };
  // the free part of the map is read once: in a window of another size it is another one, and the voyage ends
  const onResize = () => stop();
  m.on('resize', onResize);
  const stop = playOnce({
    ms: VOYAGE_MS,
    draw: (at) => {
      const { share, opacity } = voyageAt(at);
      const words = voyageLabel(text, at);
      if (line.textContent !== words) {
        const kind = (t: string | null) => /^Day \d+$/.test(t ?? '');
        const measured = kind(line.textContent) && kind(words) && size.w > 0;
        line.textContent = words;
        // the second line is the wider one while the days are counted: the size is read when the words change their kind
        if (!measured) size = { w: tag.offsetWidth, h: tag.offsetHeight };
      }
      // projected at each frame: the lane stays under the ship if something moves the map
      const place = shipAt(screenPath(coords, (c) => m.project(c)), share, 8);
      const label = tagAt(place, size, area, buttons);
      box.style.opacity = String(opacity);
      ship.style.transform = `translate(${place.x}px, ${place.y}px) translate(-50%, -50%) rotate(${place.turn}deg)`;
      tag.style.transform = `translate(${Math.round(label.x)}px, ${Math.round(label.y)}px)`;
    },
    end: () => {
      m.off('resize', onResize);
      box.remove();
    },
  });
  return stop;
}

/**
 * Sends a ship along a lane once, when the camera has come to rest on it. `text` is asked for at that moment, when the catalogues have had
 * the time of the flight to load; null, a lane that does not lie whole in the free part of the map, or no room for the label sends none. An
 * act of the visitor before the ship has left ends the voyage as one during it does.
 */
export function sailLane(coords: [number, number][], text: () => VoyageText | null) {
  endVoyage();
  const m = getMap();
  if (!m || coords.length < 2 || !canPlay()) return;
  let timer = 0;
  const wait = () => {
    clearTimeout(timer);
    timer = window.setTimeout(leave, REST_MS);
  };
  const hold = () => clearTimeout(timer);
  const cancel = () => {
    hold();
    m.off('moveend', wait);
    m.off('movestart', hold);
    unwatch();
  };
  const leave = () => {
    if (m.isMoving()) return; // the end of the flight asks again
    cancel();
    end = null;
    const words = text();
    if (!words) return;
    const pad = viewPadding({ detail: true });
    const { clientWidth: w, clientHeight: h } = m.getContainer();
    // the camera keeps a lane clear of its page and of the Controls; the price window and the History bar, if one is open, lie over the map
    const area = without({ left: pad.left, top: pad.top, right: w - pad.right, bottom: h - pad.bottom }, '.pd.open, .tl.open');
    const { west, east } = lngRange((x, y) => m.unproject([x, y]).lng, w, h, 0);
    // the world is drawn again on each side: the copy of the lane that is in the free part of the map
    const copy = pathCopies(coords, west, east).find((c) => pathFits(screenPath(c, (p) => m.project(p)), area, SLACK));
    // the lane may pass under the edge of the Legend, as its line does at rest; the words of the label never do
    const clear = without(area, '.legend-dock > *');
    if (copy && clear.bottom - clear.top >= TAG_ROOM) end = run(m, copy, words, clear);
  };
  const unwatch = onInterruption(() => {
    cancel();
    end = null;
  });
  m.on('moveend', wait);
  m.on('movestart', hold);
  wait();
  end = cancel;
}
