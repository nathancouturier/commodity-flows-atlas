/**
 * The one switch between a failure and a warning for the checks of the static pages that depend on the data (a page that lost its
 * description, a description out of bounds, a figure the rule left out where a page expected it). A scheduled data update runs
 * with `PAGES_CHECKS=warn`: the data may change under the pages, and the update is then published with a `::warning::` line for
 * each such case. A failure of the code's own logic (a rule that no longer holds on a made input) is never routed through here:
 * it is an `assert` and always fails.
 *
 * Not a test file: the tests of the pages import it.
 */
import assert from 'node:assert/strict';

export const warnOnly = process.env.PAGES_CHECKS === 'warn';

/** True when `ok`; otherwise throws an AssertionError with `message`, or, with `PAGES_CHECKS=warn`, prints `::warning::<message>` and returns false. */
export function dataCheck(ok, message) {
  if (ok) return true;
  if (warnOnly) {
    console.log(`::warning::${message}`);
    return false;
  }
  throw new assert.AssertionError({ message, actual: false, expected: true, operator: 'dataCheck' });
}
