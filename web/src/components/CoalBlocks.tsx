/**
 * The coal blocks of the two coal pages (data/commodities/coal/blocks.json, loaded on demand, pipeline/commodities/coal_blocks.py): coal
 * exports by type, thermal and metallurgical coal by pair, coal exported by port and, on the Thermal coal page, production by rank. Each block
 * is folded to its title. Nothing is printed while the file loads, when it is absent, or for a block it does not hold.
 *
 * The three groups of the pair block are three sources and are never added to one another; the page prints no total across them.
 */
import { useState } from 'preact/hooks';
import type { CoalPairGroup, CoalPortGroup, CoalRank, CoalBlocksFile, CoalRankBlock, CoalTypesBlock } from '../types';
import { countryName, isCountry, loadOptional } from '../lib/data';
import { fmt } from '../lib/format';
import { select } from '../lib/store';
import { FoldWait, Section, SourceLine } from './ui';
import { useLoaded } from './views/shared';
import { COAL_PAGES, RANK_HEAD, RANK_NAME, blocksFor, cutRows, figureText, kindOrder, pairsTitle, portsTitle, rankTitle, shareText, showAllLabel, typesTitle, worldShare } from '../lib/coalBlocks';
import '../styles/coal-blocks.css';

const MISSING = 'The source gives no figure of this kind for this row (no row, or zero)';

/** A country name that opens the country's page, or plain text for a code that is not a country of the index. */
function Name({ c }: { c: string }) {
  const name = countryName(c);
  if (!isCountry(c)) return <span class="cnl-name" title={name}>{name}</span>;
  return (
    <button class="cnl-name" title={name} onClick={() => select({ kind: 'country', id: c })}>
      {name}
    </button>
  );
}

function Cell(props: { v: number | null | undefined; strong?: boolean }) {
  const none = props.v == null;
  return (
    <span role="cell" class={`cnl-cell${none ? ' cnl-none' : ''}${props.strong ? ' cnl-strong' : ''}`} title={none ? MISSING : undefined}>
      {figureText(props.v, fmt)}
    </span>
  );
}

function Head(props: { cols: { text: string; title: string }[]; unit: string }) {
  return (
    <div class="cnl-row cnl-head" role="row">
      <span role="columnheader">{props.unit}</span>
      {props.cols.map((c) => (
        <span role="columnheader" key={c.text} title={c.title} aria-label={c.title}>
          {c.text}
        </span>
      ))}
    </div>
  );
}

function TypesBlock({ b }: { b: CoalTypesBlock }) {
  const ws = worldShare(b);
  return (
    <Section fold title={typesTitle(b)}>
      <div class="cnl-table cnl-types" role="table" aria-label={`Coal exports by type, ${b.u}, ${b.y}`}>
        <Head
          unit={b.u}
          cols={[
            { text: 'All', title: 'All coal exported' },
            { text: 'Thermal', title: "Thermal coal: EIA's all coal minus its metallurgical coal (Atlas calc)" },
            { text: 'Met.', title: 'Metallurgical coal' },
            { text: 'Met. share', title: "Metallurgical coal as a share of the exporter's own coal" },
          ]}
        />
        <div class="cnl-row cnl-world" role="row">
          <span class="cnl-name" role="rowheader">World</span>
          <Cell v={b.world.all} strong />
          <Cell v={null} />
          <Cell v={b.world.met} />
          <span role="cell" class="cnl-cell">{shareText(ws)}</span>
        </div>
        {b.rows.map((r) => (
          <div class="cnl-row" role="row" key={r.c}>
            <span role="rowheader" class="cnl-rh"><Name c={r.c} /></span>
            <Cell v={r.all} strong />
            <Cell v={r.thermal} />
            <Cell v={r.met} />
            <span role="cell" class="cnl-cell">{shareText(r.share)}</span>
          </div>
        ))}
      </div>
      <SourceLine s={b.s} y={b.y} n={b.n} />
    </Section>
  );
}

function PairGroup({ id, g }: { id: string; g: CoalPairGroup }) {
  const [all, setAll] = useState(false);
  const [k1, k2] = kindOrder(id);
  const label = (k: 'thermal' | 'met') => g.labels[k];
  const rows = cutRows(g.rows, all);
  const more = showAllLabel(g.rows.length, all);
  return (
    <div class="cnl-group">
      <h4 class="route-sub">{g.title}</h4>
      <div class="cnl-table cnl-pair" role="table" aria-label={`${g.title}, ${g.u}, ${g.y}`}>
        <Head
          unit={g.u}
          cols={[
            { text: label(k1), title: `${label(k1)} coal` },
            { text: label(k2), title: `${label(k2)} coal` },
          ]}
        />
        {rows.map((r) => (
          <div class="cnl-row" role="row" key={r.d}>
            <span role="rowheader" class="cnl-rh"><Name c={r.d} /></span>
            <Cell v={r[k1]} />
            <Cell v={r[k2]} />
          </div>
        ))}
      </div>
      {more && (
        <div class="lt-foot">
          <button class="act-btn" onClick={() => setAll(!all)} aria-expanded={all}>
            {more}
          </button>
        </div>
      )}
      {g.check && <div class="muted small cnl-note">{g.check.text}</div>}
      {g.compare && <div class="muted small cnl-note">{g.compare}</div>}
      <SourceLine s={g.s} y={g.y} n={g.def} />
      {g.n && <div class="muted small cnl-note">{g.n}</div>}
    </div>
  );
}

function PortGroup({ id, g }: { id: string; g: CoalPortGroup }) {
  const [k1, k2] = kindOrder(id);
  const label = (k: 'thermal' | 'met') => g.labels[k];
  return (
    <div class="cnl-group">
      <h4 class="route-sub">{g.title}</h4>
      <div class="cnl-table cnl-port" role="table" aria-label={`${g.title}, ${g.u}, ${g.y}`}>
        <Head
          unit={g.u}
          cols={[
            { text: label(k1), title: `${label(k1)} coal` },
            { text: label(k2), title: `${label(k2)} coal` },
            { text: 'All', title: 'The two kinds added' },
          ]}
        />
        {g.rows.map((r) => (
          <div class="cnl-row" role="row" key={r.p}>
            <span role="rowheader" class="cnl-rh">
              <span class="cnl-name" title={r.other && r.count ? `${r.count} other districts` : r.p}>
                {r.p}
                {r.other && r.count ? ` (${r.count})` : ''}
              </span>
            </span>
            <Cell v={r[k1]} />
            <Cell v={r[k2]} />
            <Cell v={r.all} strong />
          </div>
        ))}
      </div>
      <SourceLine s={g.s} y={g.y} n={g.def} />
      {g.n && <div class="muted small cnl-note">{g.n}</div>}
    </div>
  );
}

function RankBlock({ b, grades }: { b: CoalRankBlock; grades?: CoalBlocksFile['grades'] }) {
  const ranks: CoalRank[] = b.ranks;
  return (
    <Section fold title={rankTitle(b)}>
      <div class="cnl-table cnl-rank" role="table" aria-label={`Coal production by rank, ${b.u}, ${b.y}`}>
        <Head unit={b.u} cols={[{ text: 'All', title: 'Production of all coal' }, ...ranks.map((k) => ({ text: RANK_HEAD[k], title: RANK_NAME[k] }))]} />
        <div class="cnl-row cnl-world" role="row">
          <span class="cnl-name" role="rowheader">World</span>
          <Cell v={b.world.all} strong />
          {ranks.map((k) => (
            <Cell v={b.world[k]} key={k} />
          ))}
        </div>
        {b.rows.map((r) => (
          <div class="cnl-row" role="row" key={r.c} title={r.n}>
            <span role="rowheader" class="cnl-rh"><Name c={r.c} /></span>
            <Cell v={r.all} strong />
            {ranks.map((k) => (
              <Cell v={r[k]} key={k} />
            ))}
          </div>
        ))}
      </div>
      {b.rows.some((r) => r.n) && <div class="muted small cnl-note">{b.rows.filter((r) => r.n).map((r) => `${countryName(r.c)}: ${r.n}`).join(' ')}</div>}
      <SourceLine s={b.s} y={b.y} n={b.n} />
      {grades && (
        <>
          <div class="muted small cnl-note">{grades.text}</div>
          <SourceLine s={grades.s} y={grades.y} n={grades.credit} />
        </>
      )}
    </Section>
  );
}

/** The coal blocks of one commodity page: nothing for a page that is not a coal page, nothing while the file loads or when it is absent. */
export function CoalBlocks({ id }: { id: string }) {
  const f = useLoaded<CoalBlocksFile>(() => (COAL_PAGES.has(id) ? loadOptional<CoalBlocksFile>('commodities/coal/blocks.json') : Promise.resolve(null)), [id]);
  if (f === undefined && COAL_PAGES.has(id)) return <FoldWait lines={id === 'thermal-coal' ? 4 : 3} />;
  const shown = blocksFor(id, f);
  return (
    <>
      {shown.types && <TypesBlock b={shown.types} />}
      {shown.pairs && (
        <Section fold title={pairsTitle(shown.pairs)}>
          {shown.pairs.map((g) => (
            <PairGroup id={id} g={g} key={g.id} />
          ))}
        </Section>
      )}
      {shown.ports && (
        <Section fold title={portsTitle(shown.ports)}>
          {shown.ports.map((g) => (
            <PortGroup id={id} g={g} key={g.id} />
          ))}
          {f?.ports?.nsw && (
            <div class="muted small cnl-note">
              {f.ports.nsw.text}{' '}
              <a href={f.ports.nsw.url} target="_blank" rel="noopener">
                {f.ports.nsw.label}
              </a>
            </div>
          )}
        </Section>
      )}
      {shown.rank && <RankBlock b={shown.rank} grades={f?.grades} />}
    </>
  );
}
