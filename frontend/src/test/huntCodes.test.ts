// Issue #222: the proposed card words of every hunt code and API error (shared/hunt-codes.json,
// A22.7.4) make none of the A22.3.6 claims.
import { describe, it } from 'vitest';
import table from '../../../shared/hunt-codes.json';
import { expectNoClaimWords } from './claimWords';

const worded = table.codes.flatMap(({ code, words }) => (words === null ? [] : [{ code, words }]));

describe('hunt code words (A22.7.4)', () => {
  it.each(worded)('$code', ({ words }) => {
    expectNoClaimWords(words);
  });
});
