/**
 * The words under a line of a country's lists, joined: each text follows the one before with a full stop between them, except that a text that
 * already ends with a full stop, an exclamation mark or a question mark is followed by a space only. An empty text is left out.
 */
export function joinRowNotes(texts: readonly (string | null | undefined)[]): string {
  return texts.filter((t): t is string => !!t).reduce((all, t) => (all ? `${all}${/[.!?]$/.test(all) ? ' ' : '. '}${t}` : t), '');
}
