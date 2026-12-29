/**
 * The Guide tab of the About window: a reference for the screen, the Controls panel, the legend, the units, the map, the pages, Prices and History,
 * the phone and tablet layouts and the keyboard. The hand-written sentences are in
 * lib/guide.ts; everything the interface already holds (the layers, the infrastructure types, the colour options, the families, the legend's own
 * words and swatches) is printed here from the constants themselves, so that no list is typed twice.
 */
import type { ComponentChildren } from 'preact';
import { FAMILY_COLOR, FAMILY_LABEL } from '../lib/format';
import { SEGMENT_LABEL } from '../lib/freight';
import { GUIDE, KEY_CAP, PRICE_PER, UNIT_BASE, UNIT_SYMBOL, type GuideEntry, type GuideSection } from '../lib/guide';
import type { StatusClass } from '../lib/infra';
import { LEGEND, mixedTitle, rampCaption } from '../lib/legendText';
import { statusRingSvg } from '../lib/palette';
import type { Family, Segment } from '../types';
import { ALL_ROUTES, LAYERS } from './LayerSwitches';
import { RouteSwatch } from './RouteSwatch';
import { METRICS } from './SidePanel';
import { INFRA_META, INFRA_ORDER, InfraIcon } from './ui';

/** The segments the legend draws, and the side of its status keys: the legend's own values (a test compares them with Legend.tsx). */
const SEGMENTS: Segment[] = ['dry', 'tanker', 'gas'];
const STATUS_KEY_PX = 20;
const STATUS_KEYS: { st: StatusClass; label: string }[] = [
  { st: 'damaged', label: LEGEND.statusDamaged },
  { st: 'idle', label: LEGEND.statusIdle },
  { st: 'planned', label: LEGEND.statusPlanned },
  { st: 'construction', label: LEGEND.statusConstruction },
  { st: 'closed', label: LEGEND.statusClosed },
];
/** The three families of commodities; Freight is the fourth label of FAMILY_LABEL and has its own list. */
const FAMILIES = (Object.keys(FAMILY_LABEL) as Family[]).filter((f) => f !== 'freight');

function Row(props: { term: ComponentChildren; children: ComponentChildren }) {
  return (
    <div class="guide-row">
      <dt>{props.term}</dt>
      <dd>{props.children}</dd>
    </div>
  );
}

const Q = (props: { children: ComponentChildren }) => <>“{props.children}”</>;

/** What an entry holds that the interface's own constants say: printed under the entry's sentences. */
const EXTRA: Record<string, () => ComponentChildren> = {
  'dropdown:All commodities': () => (
    <ul class="guide-keys">
      {FAMILIES.map((f) => (
        <li class="legend-item" key={f}>
          <span class="legend-swatch" style={{ background: FAMILY_COLOR[f] }} />
          {FAMILY_LABEL[f]}
        </li>
      ))}
    </ul>
  ),
  'dropdown:Map layers': () => (
    <ul class="guide-list">
      {LAYERS.flatMap((l): { label: string; desc: string }[] => (l.id === 'routes' ? [l, ALL_ROUTES] : [l])).map((l) => (
        <li key={l.label}>
          <b>{l.label}</b>
          <span>{l.desc}</span>
        </li>
      ))}
    </ul>
  ),
  'dropdown:Infrastructure types': () => (
    <ul class="guide-keys">
      {INFRA_ORDER.map((t) => (
        <li class="legend-item" key={t}>
          <InfraIcon type={t} size={18} />
          {INFRA_META[t].plural}
        </li>
      ))}
    </ul>
  ),
  'dropdown:Colour countries by': () => (
    <ul class="guide-keys">
      {METRICS.map((m) => (
        <li class="legend-item" key={m.id}>
          {m.label}
        </li>
      ))}
    </ul>
  ),
};

function PlainSection(props: { section: GuideSection }) {
  return (
    <section class="guide-section">
      <h3>{props.section.title}</h3>
      <dl class="guide-dl">
        {props.section.entries.map((e) => (
          <Row key={e.id} term={e.term}>
            {e.keys && (
              <span class="guide-kbds">
                {e.keys.map((k) => (
                  <kbd key={k}>{KEY_CAP[k] ?? k}</kbd>
                ))}
              </span>
            )}
            {e.text}
            {e.steps && (
              <ol class="guide-steps">
                {e.steps.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ol>
            )}
            {e.covers && EXTRA[e.covers]?.()}
          </Row>
        ))}
      </dl>
    </section>
  );
}

function LegendSection(props: { section: GuideSection }) {
  const entry = (id: string): GuideEntry => props.section.entries.find((e) => e.id === id) ?? { id, term: '', text: '' };
  const gap = entry('legend-gap');
  const ramp = entry('legend-ramp');
  const rings = entry('legend-rings');
  const history = entry('legend-history');
  return (
    <section class="guide-section">
      <h3>{props.section.title}</h3>
      <dl class="guide-dl">
        <Row term={LEGEND.lanes}>
          The seaborne flows between countries, one colour for each family. {LEGEND.widthRule}.
          <ul class="guide-keys">
            {FAMILIES.map((f) => (
              <li class="legend-item" key={f}>
                <span class="legend-swatch" style={{ background: FAMILY_COLOR[f] }} />
                {FAMILY_LABEL[f]}
              </li>
            ))}
          </ul>
        </Row>
        <Row term={LEGEND.width}>
          Reference volumes, each drawn at its own width, with their unit and <Q>{LEGEND.perYear}</Q>, so that the width of a lane can be read as a volume.
        </Row>
        <Row term={LEGEND.seaAndOverland}>{mixedTitle(true, true)}</Row>
        <Row term={LEGEND.overland}>{LEGEND.overlandTitle}.</Row>
        <Row term={LEGEND.seaOrLand}>{LEGEND.seaOrLandTitle}</Row>
        <Row term={gap.term}>
          {gap.text} The reason is <Q>{LEGEND.gapTitle}</Q>.
        </Row>
        <Row term={LEGEND.routes}>
          The colour and the dashes of a route show the segment of its vessel class. {LEGEND.routesWidthTitle}
          <ul class="guide-keys">
            {SEGMENTS.map((s) => (
              <li class="legend-item" key={s}>
                <RouteSwatch segment={s} />
                {SEGMENT_LABEL[s]}
              </li>
            ))}
          </ul>
          <ul class="guide-keys">
            <li class="legend-item">{LEGEND.benchmark}</li>
            <li class="legend-item">{LEGEND.other}</li>
            <li class="legend-item">{LEGEND.generated}</li>
            <li class="legend-item muted">{LEGEND.fixedWidth}</li>
          </ul>
        </Row>
        <Row term={LEGEND.chokepoint}>
          <span class="legend-cp guide-mark" aria-hidden="true" />A strait, canal or passage that freight goes through. It is shown while the Chokepoints layer is on and while a route, a lane or a
          chokepoint is open.
        </Row>
        <Row term={ramp.term}>
          {ramp.text}
          <span class="guide-example">{rampCaption('measure', 'unit', 'source', 'year')}</span>
          Where some countries are below the floor of the ramp, a swatch marked <Q>{LEGEND.under}</Q> gives their one tint.
        </Row>
        <Row term={rings.term}>
          {rings.text}
          <ul class="guide-keys">
            {STATUS_KEYS.map((k) => (
              <li class="legend-item" key={k.st}>
                <span class="infra-ic" aria-hidden="true" dangerouslySetInnerHTML={{ __html: statusRingSvg(k.st, { size: STATUS_KEY_PX }) }} />
                {k.label}
              </li>
            ))}
            <li class="legend-item muted">{LEGEND.dashedPipeline}</li>
          </ul>
        </Row>
        <Row term={history.term}>
          {history.text} The line reads <Q>{LEGEND.historyNote}</Q>. Its hover text reads <Q>{LEGEND.historyTitle}</Q>
        </Row>
      </dl>
    </section>
  );
}

function UnitList(props: { label: string; units: Record<string, string> }) {
  return (
    <>
      <h4 class="guide-sub">{props.label}</h4>
      <dl class="guide-units">
        {Object.entries(props.units).map(([u, words]) => (
          <div key={u}>
            <dt>{u}</dt>
            <dd>{words}</dd>
          </div>
        ))}
      </dl>
    </>
  );
}

function UnitsSection(props: { section: GuideSection }) {
  return (
    <section class="guide-section">
      <h3>{props.section.title}</h3>
      <dl class="guide-dl">
        {props.section.entries.map((e) => (
          <Row key={e.id} term={e.term}>
            {e.text}
          </Row>
        ))}
      </dl>
      <UnitList label="Bases" units={UNIT_BASE} />
      <UnitList label="Symbols and words" units={UNIT_SYMBOL} />
      <UnitList label="Prices per" units={PRICE_PER} />
    </section>
  );
}

export function AboutGuide() {
  return (
    <>
      {GUIDE.map((s) => (s.id === 'legend' ? <LegendSection key={s.id} section={s} /> : s.id === 'units' ? <UnitsSection key={s.id} section={s} /> : <PlainSection key={s.id} section={s} />))}
    </>
  );
}
