/**
 * Map layer switches (side panel "Map layers" dropdown; explanations as hover tooltips) and the
 * infrastructure type chips (side panel "Infrastructure types" dropdown).
 */
import { Fragment } from 'preact';
import { commodities } from '../lib/data';
import { allRoutes, commodity, family, infraAvailable, infraHidden, layers, setAllRoutes, toggleInSet, toggleLayer } from '../lib/store';
import { FAMILY_LABEL } from '../lib/format';
import { ON_NAVY } from '../lib/palette';
import { InfraIcon, INFRA_META, INFRA_ORDER, Switch } from './ui';
import type { Family } from '../types';

export const LAYERS = [
  { id: 'flows', label: 'Physical flows', desc: 'What is traded: country-to-country volumes (customs data; metallurgical coal from official statistics); width = tonnage' },
  { id: 'routes', label: 'Freight routes', desc: "How it ships: Baltic benchmark routes, main routes and the atlas's generated corridors, by vessel class. Drawn once a commodity, a country or a vessel class is chosen; with a commodity, the routes that carry it" },
  { id: 'chokepoints', label: 'Chokepoints', desc: 'Straits, canals and passages, with the ships IMF PortWatch sees on AIS' },
  { id: 'infrastructure', label: 'Infrastructure', desc: 'Mines, fields, refineries, LNG terminals, pipelines, ports. Drawn once a commodity or a country is chosen, or when the map is close' },
] as const;

/** The switch under Freight routes. */
export const ALL_ROUTES = { label: 'Show all routes', desc: 'Every freight route, whatever the commodity chosen' } as const;

/** Full switches with explanations (side panel on small screens). */
export function LayerSwitches() {
  return (
    <>
      {LAYERS.map((l) => (
        <Fragment key={l.id}>
          <Switch label={l.label} hint={l.desc} checked={layers.value[l.id]} onChange={(v) => toggleLayer(l.id, v)} />
          {l.id === 'routes' && (
            <div class="toggle-sub">
              <Switch label={ALL_ROUTES.label} hint={ALL_ROUTES.desc} checked={allRoutes.value} onChange={setAllRoutes} />
            </div>
          )}
        </Fragment>
      ))}
    </>
  );
}

/** A type's plural in the middle of a sentence: "Refineries" becomes "refineries", and "LNG export" keeps its acronym. */
const inSentence = (s: string) => (/^[A-Z]{2}/.test(s) ? s : s.charAt(0).toLowerCase() + s.slice(1));

export function InfraTypeChips() {
  const hidden = infraHidden.value;
  const avail = infraAvailable.value;
  const shown = INFRA_ORDER.filter((t) => !avail || avail.has(t));
  const nHidden = shown.filter((t) => hidden.has(t)).length;
  const cur = commodities.value.find((c) => c.id === commodity.value);
  const scope = cur ? cur.name : family.value !== 'all' ? (family.value === 'freight' ? 'Freight' : FAMILY_LABEL[family.value as Family]) : null;
  // a commodity with no asset in the files: say so instead of "all types shown"
  const none = !!avail && shown.length === 0;
  return (
    <div class="infra-filter">
      {scope && !none && <div class="infra-scope">Showing assets for {scope}</div>}
      <div class="chips">
        {/* every type is on by default; a click hides or shows that type */}
        {shown.map((t) => {
          const on = !hidden.has(t);
          return (
            <button
              class="chip chip-infra"
              key={t}
              aria-pressed={on}
              onClick={() => toggleInSet(infraHidden, t)}
              title={`${on ? 'Hide' : 'Show'} ${inSentence(INFRA_META[t].plural)}`}
            >
              <InfraIcon type={t} size={18} color={on ? ON_NAVY.freight : ON_NAVY.off} />
              {INFRA_META[t].plural}
            </button>
          );
        })}
      </div>
      <div class="infra-hint">
        {none ? (
          <span>No infrastructure asset is recorded for {scope ?? 'this view'} yet.</span>
        ) : nHidden ? (
          <button class="link-btn" onClick={() => (infraHidden.value = new Set())}>Show all types</button>
        ) : (
          <span>All types shown. Click a type to hide it.</span>
        )}
      </div>
    </div>
  );
}

