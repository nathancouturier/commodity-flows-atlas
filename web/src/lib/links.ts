/** The repository's address, written once: the About window and the "Report an error" links build theirs from it. */
export const REPO = 'https://github.com/nathancouturier/commodity-flows-atlas';
/** Files of the repository, as GitHub shows them. */
export const DOC = `${REPO}/blob/main/`;
/**
 * Who built the atlas, written once: the About window and the Controls panel (components/BuiltBy.tsx), the static pages, the root page read without scripts
 * and the page for a missing address print it, and the structured data of index.html names the same person (page-metadata.test.mjs compares them).
 */
export const AUTHOR = {
  name: 'Nathan Couturier',
  links: [
    { name: 'LinkedIn', href: 'https://www.linkedin.com/in/nathancouturier' },
    { name: 'GitHub', href: 'https://github.com/nathancouturier' },
  ],
} as const;
