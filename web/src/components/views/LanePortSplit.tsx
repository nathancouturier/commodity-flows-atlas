/**
 * The block "Customs districts of export" of a lane page of the United States: the shares of the places of the source's file (customs districts, or
 * terminals) in the group's exports to the lane's destination, beside the gateway port the lane is drawn through. The block "Customs districts of arrival" of a
 * lane into the United States is the same for the imports from the lane's seller (`country` is then the seller); with no row, only its sentence is printed. The
 * shares are the atlas's own sums of the source's values (the original data are the Census Bureau's and the EIA's); no row of the source and no tonnage is
 * printed, and nothing is offered for download. A district groups several ports: it is not linked to a port.
 */
import type { PortSplitFile } from '../../types';
import { shortSource, Section, SourceLine } from '../ui';
import { arrivalUnitLine, title, topRows, unitLine, type SplitEntry } from '../../lib/portSplit';
import '../../styles/port-split.css';

export default function LanePortSplit({ split, entry, groupName, country, note }: { split: PortSplitFile; entry: SplitEntry; groupName: string; country: string; note: string | null }) {
  const g = split.groups[entry.group];
  if (!g) return null;
  const arrivals = split.side === 'discharge';
  const rows = topRows(entry, split.places);
  if (!rows.length && !(arrivals && note)) return null;
  const original = g.inputs.map(shortSource).join(' and ');
  return (
    <Section title={title(g.kind, split.side)} latest>
      {rows.length > 0 && (
        <>
          <div class="psp-parts">
            {rows.map((r, i) => (
              <span key={r.key}>
                {i > 0 && ' · '}
                {r.name} <span class="num">{r.pct}%</span>
              </span>
            ))}
          </div>
          <div class="muted small psp-note">
            {arrivals
              ? arrivalUnitLine({ basis: g.basis, y: g.y, group: entry.group, name: groupName, country })
              : unitLine({ kind: g.kind, basis: g.basis, y: g.y, group: entry.group, name: groupName, country, scope: entry.scope })}
          </div>
        </>
      )}
      {note && <div class="muted small psp-note">{note}</div>}
      <SourceLine s="atlas" y={g.y} n={`${original ? `${original} (original data), ` : ''}${g.kind} of ${arrivals ? 'arrival' : 'export'}${rows.length ? '; shares computed by the atlas' : ''}`} />
    </Section>
  );
}
