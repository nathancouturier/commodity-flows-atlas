/**
 * What the tab is called. The brand is the page's `og:site_name`; the document's own title (the long one `index.html`
 * gives the home view) is never used as the brand. No import: tests load this file as it is.
 */

/** The brand when the page has no `og:site_name`; a test keeps it equal to the one `index.html` gives. */
export const FALLBACK_BRAND = 'Commodity Flows Atlas';

/** The content of the page's `og:site_name`, trimmed, else the fallback. */
export function brandOf(meta: string | null | undefined): string {
  return meta?.trim() || FALLBACK_BRAND;
}

/** "Copper · Commodity Flows Atlas" for a view that has a name, the home title for the others. */
export function tabTitle(name: string | null | undefined, brand: string, home: string): string {
  return name ? `${name} · ${brand}` : home;
}

/**
 * The name of the page shown: the title the view gave, else the tab's title without its brand suffix. A title with no such
 * suffix (the home title) names the atlas itself. A name that holds " · " is kept whole.
 */
export function pageName(detail: string | null | undefined, title: string, brand: string): string {
  if (detail) return detail;
  const suffix = ` · ${brand}`;
  return title.endsWith(suffix) && title.length > suffix.length ? title.slice(0, -suffix.length) : brand;
}
