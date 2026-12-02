/**
 * Whether a page that asked for a code chunk that no longer exists may reload itself. `nav` is the page's own navigation
 * entry (`performance.getEntriesByType('navigation')[0]`). A page that is itself the result of a reload does not reload
 * again, so a chunk that stays missing cannot loop; with no entry the answer is no. Nothing is stored. No import.
 */
export function shouldReload(nav: { type?: string } | null | undefined): boolean {
  if (!nav) return false;
  return nav.type !== 'reload';
}
