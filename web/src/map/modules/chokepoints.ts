/**
 * Chokepoints layer: HTML markers (a coral ring that stands still, and a short label). The passages under alert pulse twice, once, when the
 * passages first stand on the opening map.
 * Labels are HTML on purpose: the base map has no glyph server, so symbol layers cannot draw text.
 *
 * Visible when the layer is on or the Freight tab is active; when a route / lane /
 * chokepoint is selected, only the chokepoints it crosses (plus the selected one) are shown,
 * even when the layer itself is on (keeps the map uncluttered). A selected lane also shows, dimmed and
 * dashed, the passages it may cross (parallel straits, passages of one coast option only) and, for a trade
 * of the United States, those of its other coast.
 */
import { effect, signal } from '@preact/signals';
import maplibregl, { type Map as MLMap } from 'maplibre-gl';
import type { Alert, Chokepoint } from '../../types';
import { setMarkerHover } from '../controller';
import { nearestCopyLng } from '../copies';
import { linesDrawing } from '../laneDrawing';
import { PULSE, PULSE_WAIT_MS, nearestIndex, passagesUnderAlert, pulseMs, tapReach } from '../markerRules';
import { registerLayerModule } from '../layers';
import { canPlay, playOnce } from '../../lib/playOnce';
import { hovered, laneVia, layers, routeVia, select, selection } from '../../lib/store';
import { load, sourceLabel, sources } from '../../lib/data';
import { SEEN_ON_AIS, chokepointDescription } from '../../lib/announce';
import { drawnVoyage } from '../../lib/coasts';
import { MAJOR_CHOKEPOINTS, chokepointList, laneGroup, loadLaneFile, loadRoutes } from '../../lib/freight';
import { escapeHtml as esc, fmt } from '../../lib/format';
import '../../styles/lane-engine.css';

interface Entry {
  el: HTMLElement;
  marker: maplibregl.Marker;
  /** the chokepoint as the catalogue last gave it */
  c: Chokepoint;
  /** the visually hidden text the marker's aria-describedby points to */
  desc: HTMLElement;
}

/** Passages that the selected lane may cross, but not on every option (set while a lane is selected). */
let mayCross = new Set<string>();

function tooltip(c: Chokepoint): string {
  const t = c.traffic;
  return (
    `<div><b>${esc(c.name)}</b></div>` +
    (mayCross.has(c.id) ? `<div class="muted">A passage the selected lane may use, not on every option</div>` : '') +
    // a counter that covers only part of the chokepoint is named next to its figure
    (t && c.portwatchLabel ? `<div class="src-line">${esc(c.portwatchLabel)}</div>` : '') +
    (t ? `<div class="num">${fmt(t.v)} ${esc(t.u)} ${SEEN_ON_AIS}</div>${c.ais ? `<div>${esc(c.ais.text)}</div>` : ''}<div class="src-line">${esc(sourceLabel(t.s))} · ${esc(String(t.y))}</div>` : '')
  );
}

/**
 * What the hover card says besides the name, as the text a marker is described by. The same pieces as `tooltip`. A figure is
 * written only once the registry has the name of its source (the raw id is never read), and again when it arrives.
 */
function describeMarker({ c, desc }: Entry) {
  const t = c.traffic;
  // peek: the effect that calls this must not depend on the registry
  const source = t ? (t.s === 'atlas' ? sourceLabel(t.s) : sources.peek()[t.s]?.name) : undefined;
  desc.textContent = chokepointDescription({
    may: mayCross.has(c.id),
    // the card names a partial counter only next to its figure
    label: t ? c.portwatchLabel : undefined,
    value: t ? fmt(t.v) : undefined,
    unit: t ? `${t.u} ${SEEN_ON_AIS}` : undefined,
    ais: t ? c.ais?.text : undefined,
    source,
    year: t ? String(t.y) : undefined,
  });
}

registerLayerModule((m: MLMap) => {
  const entries = new Map<string, Entry>();
  const container = m.getContainer();

  // labels appear from zoom 2 (always on hover); below zoom 2 the minor chokepoints are drawn smaller
  const world = signal(m.getZoom() < 2);
  const syncZoom = () => {
    container.classList.toggle('cp-labels', m.getZoom() >= 2);
    world.value = m.getZoom() < 2;
  };
  m.on('zoom', syncZoom);
  syncZoom();

  const visible = () => [...entries.values()].filter(({ el }) => !el.classList.contains('cp-hidden'));

  // touch: a marker is tapped through its transparent ring (see .cp::before), 24 px across and up to 32 where the nearest visible
  // marker leaves room. --cp-tap is how far the ring reaches past the marker's box.
  const syncTap = () => {
    const shown = visible();
    const pts = shown.map(({ marker }) => m.project(marker.getLngLat()));
    shown.forEach(({ el }, i) => {
      let nn = Infinity;
      pts.forEach((q, j) => {
        if (j !== i) nn = Math.min(nn, Math.hypot(q.x - pts[i].x, q.y - pts[i].y));
      });
      el.style.setProperty('--cp-tap', `${tapReach(nn)}px`);
    });
  };

  // The areas of two passages overlap where they are close (Malacca and Singapore are 10 px apart at world zoom): the pointer means the one
  // whose centre is nearest, whichever box is on top. `hot` is the marker under the pointer.
  let hot: Entry | null = null;
  const setHot = (next: Entry | null) => {
    if (hot === next) return;
    hot?.el.classList.remove('cp-hover');
    next?.el.classList.add('cp-hover');
    hot = next;
  };
  const meant = (own: Entry, ev: MouseEvent): Entry => {
    const shown = visible();
    const centres = shown.map(({ el }) => {
      const r = el.getBoundingClientRect();
      return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
    });
    return shown[nearestIndex(centres, ev.clientX, ev.clientY)] ?? own;
  };

  // A marker keeps the screen position it had last and, on a map wider than the world (a tablet at the lowest zoom), moves to the copy of
  // the world nearest to it: after the camera has been over the Pacific it stays on that copy for good. When the camera comes to rest a
  // marker that is not where a fresh load puts it is replaced by a new one, which has no past position. A new marker stays on the longitude
  // it is given while that is on the screen (the first view is centred west of the Pacific, where both copies of a strait are in view and the
  // given one is the one shown), and otherwise goes to the copy nearest to the centre.
  const syncCopies = () => {
    const centre = m.getCenter().lng;
    const canvas = m.getCanvas();
    for (const entry of entries.values()) {
      const [lng, lat] = entry.c.at;
      const at = m.project([lng, lat]);
      const onScreen = at.x >= 0 && at.y >= 0 && at.x <= canvas.clientWidth && at.y <= canvas.clientHeight;
      const want = onScreen ? lng : nearestCopyLng(lng, centre);
      if (Math.abs(entry.marker.getLngLat().lng - want) < 1e-6) continue;
      const focused = document.activeElement === entry.el;
      // the old marker goes first: it takes the element out of the page, which the new one puts back
      entry.marker.remove();
      entry.marker = new maplibregl.Marker({ element: entry.el, anchor: 'center' }).setLngLat([want, lat]).addTo(m);
      if (focused) entry.el.focus({ preventScroll: true });
    }
  };
  m.on('moveend', () => {
    syncCopies();
    syncTap();
  });

  /** (Re)create markers when the chokepoint catalogue arrives. */
  effect(() => {
    void sources.value;
    for (const c of chokepointList.value) {
      const known = entries.get(c.id);
      if (known) {
        // the registry or the catalogue may have changed what the marker is described by
        known.c = c;
        describeMarker(known);
        continue;
      }
      const el = document.createElement('div');
      el.className = 'cp cp-hidden';
      el.setAttribute('role', 'button');
      el.setAttribute('aria-label', c.name);
      el.setAttribute('aria-describedby', `cp-desc-${c.id}`);
      el.tabIndex = 0;
      el.innerHTML = `<span class="cp-ring"></span><span class="cp-label">${esc(c.name.replace(/\s*\(.*\)$/, ''))}</span><span class="sr-only" id="cp-desc-${esc(c.id)}"></span>`;
      const open = (ev: Event) => {
        ev.stopPropagation();
        // a click of the keyboard or of assistive technology has no place: it is this marker's own
        const to = ev instanceof MouseEvent && ev.detail > 0 ? meant(entry, ev) : entry;
        if (to !== entry) to.el.focus({ preventScroll: true });
        select({ kind: 'chokepoint', id: to.c.id });
      };
      el.addEventListener('click', open);
      // role=button: Enter and Space both activate (Space must not scroll the page or pan the map)
      el.addEventListener('keydown', (ev) => {
        const key = (ev as KeyboardEvent).key;
        if (key !== 'Enter' && key !== ' ') return;
        ev.preventDefault();
        open(ev);
      });
      // the marker owns the tooltip while the pointer is on it (the layers underneath stay quiet)
      const over = (ev: MouseEvent) => {
        setMarkerHover(true);
        setHot(meant(entry, ev));
        hovered.value = { x: ev.clientX, y: ev.clientY, html: tooltip(hot!.c) };
      };
      el.addEventListener('mouseenter', over);
      el.addEventListener('mousemove', over);
      el.addEventListener('mouseleave', () => {
        setMarkerHover(false);
        setHot(null);
        hovered.value = null;
      });
      const marker = new maplibregl.Marker({ element: el, anchor: 'center' }).setLngLat(c.at).addTo(m);
      const entry: Entry = { el, marker, c, desc: el.querySelector('.sr-only') as HTMLElement };
      // the description is read when the marker takes the focus: it is made again then
      el.addEventListener('focus', () => describeMarker(entry));
      describeMarker(entry);
      entries.set(c.id, entry);
    }
  });

  // The passages under alert pulse the first time that the passages stand on the opening map or beside a commodity's page. Where the movement
  // may not start at that moment (a hidden tab, less motion) it does not come later. The alerts are no request of their own: the page has asked
  // for the file at its first render, and the loader keeps the answer.
  let pulsed = false;
  const onOpeningMap = () => ['commodity', undefined].includes(selection.peek()?.kind);
  const pulse = () => {
    if (pulsed || !onOpeningMap() || !visible().length) return;
    pulsed = true;
    if (!canPlay()) return;
    load<Alert[]>('freight/alerts.json')
      .then((alerts) => {
        const named = passagesUnderAlert(alerts);
        // a page opened in the meantime narrows the passages to its own
        if (!onOpeningMap()) return;
        const under = visible().filter(({ c }) => named.has(c.id)).sort((a, b) => a.c.at[0] - b.c.at[0]); // from west to east
        if (!under.length) return;
        under.forEach(({ el }, i) => el.style.setProperty('--cp-wait', `${i * PULSE.step}ms`));
        const ring = (on: boolean) => under.forEach(({ el }) => el.classList.toggle('cp-alert', on));
        playOnce({
          ms: pulseMs(under.length),
          // the markers are there before the land: a ring that opens over an empty sea says nothing. And one movement after the other: the lanes
          // and the routes first, which may still be on their way when their drawing was ended before its time
          inSight: () => m.isSourceLoaded('countries') && !linesDrawing() && (!m.getSource('ls-routes') || m.isSourceLoaded('ls-routes')),
          wait: PULSE_WAIT_MS,
          draw: () => ring(true),
          end: () => ring(false),
        });
      })
      .catch(() => undefined);
  };

  // which chokepoints are crossed by the current selection
  let seq = 0;
  effect(() => {
    const on = layers.value.chokepoints;
    const sel = selection.value;
    const lowZoom = world.value;
    void chokepointList.value;
    const my = ++seq;

    const apply = (crossed: Set<string> | null, selectedId: string | null, maybe: Set<string> = new Set()) => {
      mayCross = maybe;
      for (const [id, entry] of entries) {
        const { el } = entry;
        describeMarker(entry);
        const hit = crossed?.has(id) ?? false;
        const may = !hit && maybe.has(id);
        // a selection narrows the set to the chokepoints it crosses (and, dimmed, those it may cross)
        const visible = crossed ? hit || may : on;
        el.classList.toggle('cp-hidden', !visible);
        el.classList.toggle('cp-minor', lowZoom && !MAJOR_CHOKEPOINTS.has(id));
        el.classList.toggle('cp-on', hit);
        el.classList.toggle('cp-alt', may);
        el.classList.toggle('cp-sel', id === selectedId);
      }
      syncTap();
    };

    if (sel?.kind === 'country') {
      const lv = laneVia.value;
      const rv = routeVia.value;
      apply(new Set([...(lv ?? []), ...(rv ?? [])]), null);
    } else if (sel?.kind === 'chokepoint') {
      apply(new Set([sel.id]), sel.id);
    } else if (sel?.kind === 'route') {
      apply(null, null); // provisional, avoids a flash of the wrong set
      loadRoutes().then((routes) => {
        if (my === seq) apply(new Set(routes.find((r) => r.id === sel.id)?.via ?? []), null);
      });
    } else if (sel?.kind === 'lane') {
      apply(null, null);
      loadLaneFile(laneGroup(sel.id))
        .then((f) => {
          if (my !== seq) return;
          const lane = f.lanes.find((l) => l.id === sel.id);
          if (!lane) return apply(new Set(), null);
          // lit: the passages of the line drawn; dimmed: those that it may cross, that another port of the lane crosses, or the part of the trade on the other coast
          const { via, viaAlt } = drawnVoyage(lane);
          apply(new Set(via), null, new Set([...viaAlt.flat(), ...(lane.viaAlt ?? []).flat(), ...(lane.coasts ?? []).flatMap((p) => [...p.via, ...p.alt])]));
        })
        .catch(() => undefined);
    } else {
      apply(null, null);
      pulse();
    }
  });
});
