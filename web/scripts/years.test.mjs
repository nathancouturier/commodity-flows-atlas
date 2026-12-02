/** Tests of the years a citation names for a source line (src/lib/years.ts): `node web/scripts/years.test.mjs`. */
import assert from 'node:assert/strict';
import { yearsOf } from '../src/lib/years.ts';

assert.deepEqual(yearsOf('2024'), ['2024']);
assert.deepEqual(yearsOf('2005–2024'), ['2005–2024'], 'a period with an en dash is one period');
assert.deepEqual(yearsOf('2005-2024'), ['2005–2024']);
assert.deepEqual(yearsOf('2023 and 2024'), ['2023', '2024']);
assert.deepEqual(yearsOf('2024/25'), ['2024/25']);
assert.deepEqual(yearsOf('2Q26'), ['2Q26']);
assert.deepEqual(yearsOf('data to 2026-11-15'), ['2026-11-15'], 'a date is not a year and a month');
assert.deepEqual(yearsOf('data to 2026-11'), ['2026-11']);
assert.deepEqual(yearsOf('read 2026'), ['read 2026'], 'the year a page was read keeps its word: it is not the year of a figure');
assert.deepEqual(yearsOf('read 2026-11'), ['read 2026-11'], 'the month a page was read keeps its word and its month: a bare 2026-11 reads as a version');
assert.deepEqual(yearsOf('read 2026-11 and 2024'), ['read 2026-11', '2024']);
assert.deepEqual(yearsOf('2024 and read 2026'), ['read 2026', '2024']);
assert.deepEqual(yearsOf('last revised'), ['last revised']);
assert.deepEqual(yearsOf(''), []);
console.log('years: all checks passed');
