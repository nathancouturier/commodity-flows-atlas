/** The row of a ranked table that holds what the table's total has beyond the rows listed (page, tooltip and CSV). */
type GapTable = { shareOf?: string; partial?: boolean; norank?: boolean; scope?: string };

/**
 * A table that lists a part of its source's rows, because its total is its own (`shareOf`: "Australia's exports") or because the atlas cites the first rows only
 * (`partial`: GIIGNL's ten largest exporters): one name for the row on the page and in the CSV. A world table keeps the two it had.
 */
const listsAPart = (data: GapTable) => !!data.shareOf || !!data.partial;
export const gapLabel = (data: GapTable, csv = false): string =>
  listsAPart(data) ? 'Countries not listed' : !csv && data.norank && data.scope !== 'EU' ? 'Countries not listed' : 'Not given by country';

const OWN_TOTAL_REASON = 'the part of it that the table does not list by country, and rounding';

/** The note of the row in the CSV. */
export const gapNote = (data: GapTable): string =>
  listsAPart(data) ? `the ${data.shareOf ? 'total' : 'world total'} minus the rows listed: ${OWN_TOTAL_REASON}` : 'the world total minus the countries listed';

/** The tooltip of the row: the reason of a world table is places and regions the source does not give as a country; a table that lists a part has rows only. */
export const gapTitle = (data: GapTable, totalWord: string, other: boolean): string => {
  const minus = `${other ? ' and the source\'s "Other countries" line' : ''}`;
  return listsAPart(data)
    ? `The ${totalWord} minus the rows listed${minus}: ${OWN_TOTAL_REASON}`
    : `The ${totalWord} minus the countries listed${minus}: places and regions the source does not give as a country of the atlas, and rounding`;
};
