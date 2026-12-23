/**
 * The world total of a table that takes it from a source (`worldSrc`: the apparent-consumption tables of the metals pages, whose world is USGS's
 * world production or the sum of USGS's lines), in the words of the line under the table and of the World row of its CSV file. The figure is
 * printed as the file holds it: it is not an estimate of the atlas and is not rounded a second time.
 */
import type { Ranked } from '../types';
import { fmt } from './figureText';

type World = Pick<Ranked, 'u' | 'world' | 'worldSrc' | 'worldSum' | 'worldPublished'>;

/** What the words call a source. */
const WHO: Record<string, string> = { 'usgs-mcs': 'USGS' };
const who = (t: World) => WHO[t.worldSrc ?? ''] ?? t.worldSrc;
const figure = (t: World, v: number) => `${fmt(v)} ${t.u}`;

/** The line under the table: "world 1,820 Mt, the sum of USGS's lines (USGS publishes 1,880 Mt)". */
export function worldWords(t: World): string {
  const published = t.worldPublished != null ? ` (${who(t)} publishes ${figure(t, t.worldPublished)})` : '';
  return `world ${figure(t, t.world!)}${t.worldSum ? `, the sum of ${who(t)}'s lines` : ` (${who(t)}'s world total)`}${published}`;
}

/** The note of the World row of the CSV file. */
export function worldNote(t: World): string {
  const published = t.worldPublished != null ? ` (${who(t)} publishes ${figure(t, t.worldPublished)})` : '';
  return `${t.worldSum ? `sum of ${who(t)}'s lines` : `${who(t)}'s world total`}, the base of the shares${published}`;
}
