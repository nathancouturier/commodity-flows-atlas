/**
 * The words of an event that the app's page and the static pages print the same way: the label of its kind, its dates and the line that says
 * when its text was last checked against its source. Pure (a type import only), so that a node test and the page generator load it as it is.
 */
import type { FreightEvent } from '../types';

export const EVENT_KIND_LABEL: Record<FreightEvent['kind'], string> = {
  conflict: 'Conflict',
  canal: 'Canal',
  weather: 'Weather',
  policy: 'Policy',
  accident: 'Accident',
  market: 'Market',
  infrastructure: 'Infrastructure',
};

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export function fmtEventDate(s: string): string {
  const [y, m, d] = s.split('-');
  if (!m) return y;
  return `${d ? `${Number(d)} ` : ''}${MON[Number(m) - 1]} ${y}`;
}

/**
 * "Text checked against its source on 23 Nov 2026". It holds no clock: a page written at a date says the same at any other. The app adds to it
 * the clause "(more than 90 days ago)" (`checkedLabel` of lib/events.ts), which depends on today's date; a static page never does.
 */
export function checkedText(checked: string, fmtDay: (iso: string) => string): string {
  return `Text checked against its source on ${fmtDay(checked)}`;
}
