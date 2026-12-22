/** A row whose figure leaves something out is a floor, and says so before the figure: the sign for the eye, the words for a screen reader. */
export function floorMark(row: { floor?: boolean }): { sign: string; words: string } | null {
  return row.floor ? { sign: '≥', words: 'at least' } : null;
}
