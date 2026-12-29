/**
 * Freight routes layer: Baltic benchmark and other heavy-traffic routes drawn from
 * data/freight/routes.geo.json, coloured by vessel segment.
 * Which routes: every one on the Freight tab, and with a commodity chosen only those that carry it (lib/routeCargo.ts), unless "Show all
 * routes" is on.
 */
import { effect, signal } from '@preact/signals';
import type { Feature, LineString } from 'geojson';
import type { Route, Segment } from '../../types';
import { registerLayerModule } from '../layers';
import { flyToBounds, setLineSet, flyToLine, type LineFeatureProps } from '../controller';
import { linesGrow, routesWait } from '../laneDrawRules';
import { allRoutes, commodity, layers, routeVia, selection, vesselClasses } from '../../lib/store';
import { commodities, commodityMeta, sourceLabel, sources } from '../../lib/data';
import { GROUP_LABEL, LANE_GROUPS, SEGMENT_COLOR, loadLaneFile, loadRoutes, loadRouteGeo, routeMatches, routeTouches, knownSegmentOf, segmentOf, vesselClassList, vesselName } from '../../lib/freight';
import { escapeHtml as esc, fmt, pctText } from '../../lib/format';
import { lowerName } from '../../lib/prices';
import { routeCarries } from '../../lib/routeCargo';
import { editionText, editionYear } from '../../lib/provenance';

/**
 * Route line widths, as a fraction of the lane width range: fixed, they do not show a volume
 * (benchmark routes are drawn thicker than the other routes, the generated corridors thinner: there are many of them).
 * The legend draws the same widths.
 */
export const ROUTE_W = { selected: 0.85, benchmark: 0.45, other: 0.3, generated: 0.12 };

/** The vessel segments of the routes now drawn, for the legend. */
export const routeSegments = signal<ReadonlySet<Segment>>(new Set());

function routeLabel(r: Route): string {
  const share = r.shares?.[0];
  // the distance is the atlas's, routed on the SeaRoute network whoever defines the route; no registry yet or no date in it, no suffix
  const ed = sources.value['eurostat-searoute'];
  const edition = editionYear(ed) != null && !r.standIn ? ` · ${editionText(ed)}` : '';
  const what = share ? lowerName((share.g && GROUP_LABEL[share.g]) || (commodityMeta(share.k)?.name ?? share.k)) : '';
  return (
    `<div>${r.benchmark ? `<b>${esc(r.id)}</b> ` : '<b>'}${esc(r.name)}${r.benchmark ? '' : '</b>'}</div>` +
    `<div class="muted">${esc(vesselName(r.vclass))}${r.benchmark ? '' : ' (typical)'}${r.standIn ? ' · stand-in trace, no distance of its own' : ` · ${fmt(r.distanceNm)} nm · ${fmt(r.days)} days`}</div>` +
    (share ? `<div class="num">${pctText(share.f.v)} of seaborne ${esc(what)} (${esc(String(share.f.y))})</div>` : '') +
    `<div class="src-line">${esc(r.generated ? 'Atlas corridor, generated from customs pairs' : r.s === 'atlas' ? 'Atlas estimate' : sourceLabel(r.s))}${esc(edition)}${r.discontinued ? ` · discontinued ${esc(r.discontinued)}` : ''}</div>`
  );
}

registerLayerModule(() => {
  let seq = 0;
  let flown: string | null = null;
  let framed = '';
  // the commodity that was chosen when routes were last put on the map (null: none); undefined until routes have been on the map
  let drawnFor: string | null | undefined;

  effect(() => {
    const vc = vesselClasses.value;
    // the Freight routes switch decides (Freight and a vessel-class pick switch it on)
    const on = layers.value.routes;
    // with a commodity chosen, only the routes that carry it, unless the visitor asked for all of them
    const chosen = commodity.value;
    const k = allRoutes.value ? null : chosen;
    const sel = selection.value;
    const selId = sel?.kind === 'route' ? sel.id : null;
    const iso = sel?.kind === 'country' ? sel.id : null;
    // a selected lane stands out from every route, as it does from the other lanes
    const onLane = sel?.kind === 'lane';
    void [vesselClassList.value, commodities.value, sources.value];
    if (!iso) routeVia.value = null;

    const my = ++seq;
    if (!on && !selId) {
      setLineSet('routes', []);
      routeSegments.value = new Set();
      if (iso) routeVia.value = new Set();
      return;
    }
    // the routes of a commodity are drawn with its lanes, where these are about to be drawn
    const lanesFirst = routesWait({ commodity: k, flows: layers.value.flows, page: sel?.kind ?? null }) ? (LANE_GROUPS[k!] ?? []) : [];
    Promise.all([loadRoutes(), loadRouteGeo(), ...lanesFirst.map((g) => loadLaneFile(g).catch(() => null))])
      .then(([routes, geo]) => {
        if (my !== seq) return;
        const byId = new Map(routes.map((r) => [r.id, r]));
        const features: Feature<LineString, LineFeatureProps>[] = [];
        for (const f of geo.features) {
          const id = f.properties.id.replace(/:alt$/, '');
          const r = byId.get(id);
          if (!r) continue;
          const isAlt = f.properties.kind === 'alt';
          const isSel = id === selId;
          const pat = isSel ? null : knownSegmentOf(r.vclass);
          // alternatives are only drawn for the selected route
          if (isAlt && !isSel) continue;
          if (!isSel) {
            if (!on || r.discontinued) continue;
            if (!routeMatches(r, vc)) continue;
            if (k && !routeCarries(r, k)) continue;
            // a selected country is isolated: only routes that load or discharge there
            if (iso && !routeTouches(r, iso)) continue;
          }
          features.push({
            type: 'Feature',
            geometry: f.geometry,
            properties: {
              id: f.properties.id,
              kind: isAlt ? 'alt' : 'route',
              color: SEGMENT_COLOR[segmentOf(r.vclass)],
              w: isSel ? ROUTE_W.selected : r.benchmark ? ROUTE_W.benchmark : r.generated ? ROUTE_W.generated : ROUTE_W.other,
              dim: onLane || (!!selId && !isSel),
              hl: isSel && !isAlt,
              dash: isAlt,
              // the selected route and a route of an unknown class stay solid; the others carry the dash pattern of their vessel segment
              ...(pat ? { pat } : {}),
              label: isAlt && r.alt ? `<div><b>${esc(id)} alternative</b></div><div class="muted">${esc(r.alt.label)}</div>` : routeLabel(r),
            },
          });
        }
        // "Show all routes" keeps the routes that are there when a commodity is chosen: none of them is drawn again
        setLineSet('routes', features, linesGrow({ before: drawnFor, commodity: k, page: sel?.kind ?? null }));
        if (features.length || drawnFor !== undefined) drawnFor = chosen;
        routeSegments.value = new Set(features.map((f) => segmentOf(byId.get(f.properties.id.replace(/:alt$/, ''))!.vclass)));
        if (iso) routeVia.value = new Set(features.flatMap((f) => byId.get(f.properties.id.replace(/:alt$/, ''))?.via ?? []));
        // a new vessel-class selection frames all its routes
        const key = [...vc].sort().join(',');
        if (key && key !== framed && !selId && features.length) {
          let w = Infinity, so = Infinity, e = -Infinity, n = -Infinity;
          for (const f of features) for (const [x, y] of f.geometry.coordinates) {
            w = Math.min(w, x); e = Math.max(e, x); so = Math.min(so, y); n = Math.max(n, y);
          }
          if (e - w < 340) flyToBounds([[w, so], [e, n]], 4);
        }
        framed = key;
        const main = features.find((f) => f.properties.hl);
        if (selId && main && flown !== selId) flyToLine(main.geometry.coordinates as [number, number][]);
        flown = selId;
      })
      .catch((e) => console.error('routes failed to load', e));
  });
});
