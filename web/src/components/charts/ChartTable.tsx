import type { TextTable } from '../../lib/chartText';

/**
 * The points of a chart as a plain table, for assistive technology: it is clipped to one pixel and paints nothing. The wrapper
 * clips (a bare .sr-only table could still widen the page). Nothing in it can be operated. The cells carry no class: `.num` would make
 * the page load the mono face before the chart's canvas draws its axis labels, which paints them differently.
 */
export function ChartTable(props: { caption: string; table: TextTable }) {
  const { head, rows } = props.table;
  return (
    <div class="sr-only">
      <table>
        <caption>{props.caption}</caption>
        <thead>
          <tr>
            {head.map((h, k) => (
              <th scope="col" key={k}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, n) => (
            <tr key={n}>
              {r.map((c, k) =>
                k === 0 ? (
                  <th scope="row" key={k}>
                    {c}
                  </th>
                ) : (
                  <td key={k}>{c}</td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
