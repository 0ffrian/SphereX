// A hunt code in words (A22.7.4, A22.3.6, Q-477): the card never shows a raw code. The words are
// `shared/hunt-codes.json` (issue #222); this reads them, fills the `{placeholders}` with readable
// values and falls back to generic plain text when a value is missing. A code with no words, or
// one whose placeholder cannot be filled, reads as GENERIC: a segment of a code is never a value.
import table from '../../../../../shared/hunt-codes.json';

export const GENERIC_WORDS = 'This hunt is not available for this patch.';

/** What a reason can be worded with (the register's releases, the plan's coverage). */
export interface WordContext {
  /** Readable release names (the register's `releases`), to turn `gaia_dr4` into "Gaia DR4". */
  releases?: string[];
  /** Share of the patch not covered, in whole percent. */
  percent?: number;
}

const WORDS = new Map<string, string | null>(table.codes.map((c) => [c.code, c.words]));

// ASSUMPTION: A22.7.4 gives no words for these two reasons (Q-531 point 3: "the cards must word
// them"). Plain statements of the reason, in the shape of the other not_covered lines.
const UNWORDED: Record<string, { square: string; patch: string }> = {
  no_sector: {
    square: 'Square {square} not covered. No observing sector.',
    patch: '{percent}% of the patch not covered: no observing sector.',
  },
  outside_footprint: {
    square: 'Square {square} not covered. Outside the survey footprint.',
    patch: '{percent}% of the patch not covered: outside the survey footprint.',
  },
};

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '_');

/** The template for a code, or null when the code has none. */
function template(code: string): string | null {
  const [ns, , kind, ...rest] = code.split(':');
  if (ns !== 'hunt' || !kind) return null;
  const key = (tail: string) => `hunt:<id>:${tail}`;
  switch (kind) {
    case 'not_covered': {
      const [where, reason] = rest;
      if (!where || !reason) return null;
      const known = WORDS.get(key(`not_covered:<where>:${reason}`));
      if (known) return known;
      const un = UNWORDED[reason];
      return un ? (where === 'patch' ? un.patch : un.square) : null;
    }
    case 'needs_release':
      return WORDS.get(key('needs_release:<release>')) ?? null;
    case 'not_built':
    case 'gate_not_passed':
      return WORDS.get(key(kind)) ?? null;
    case 'calibration':
      return WORDS.get(key(`calibration:${rest[0] ?? ''}`)) ?? null;
    case 'archive':
    case 'known_check':
    case 'sample_limited':
      return null; // their values ({service}, {catalogue}, {criterion}) are not in a register or a plan
    default:
      return null;
  }
}

/** The value of one placeholder, or null when there is no readable one. */
function value(name: string, code: string, ctx: WordContext): string | null {
  const [, , kind, ...rest] = code.split(':');
  if (name === 'release' && kind === 'needs_release') {
    const seg = rest[0] ?? '';
    return ctx.releases?.find((r) => slug(r) === seg) ?? null;
  }
  if (name === 'percent') return ctx.percent === undefined ? null : String(ctx.percent);
  if (name === 'square' && kind === 'not_covered') {
    const m = /^square_(\d+)$/.exec(rest[0] ?? '');
    return m ? m[1]! : null;
  }
  return null;
}

/** A hunt code in plain words (never the code itself). */
export function huntWords(code: string, ctx: WordContext = {}): string {
  const t = template(code);
  if (t === null) return GENERIC_WORDS;
  let ok = true;
  const out = t.replace(/\{(\w+)\}/g, (_, name: string) => {
    const v = value(name, code, ctx);
    if (v === null) ok = false;
    return v ?? '';
  });
  return ok ? out : GENERIC_WORDS;
}

/**
 * The status line of a row that can be ticked (A22.3.2 point 4). Its reason is a note, never "not
 * available": worded when the table has words, a neutral line for a kind whose values the plan does
 * not carry, and no line when there is nothing honest to say.
 */
export function tickableStatus(
  code: string,
  ctx: WordContext = {},
): { text: string; tone: 'plain' | 'warn' } | null {
  const kind = code.split(':')[2];
  if (kind === 'sample_limited')
    return { text: 'The sample is limited in this patch.', tone: 'warn' };
  const words = huntWords(code, ctx);
  return words === GENERIC_WORDS ? null : { text: words, tone: 'plain' };
}
