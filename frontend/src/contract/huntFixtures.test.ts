// The hunt row schemas and the synthetic hunts fixture (issue #224, A22.7.3, A22.7.6) with ajv:
// every fixture file validates, row ids are unique per hunt, the list reply agrees with its rows,
// and no fixture string makes an A22.3.6 claim. The backend runs the same checks with jsonschema
// (tests/test_hunt_fixtures.py), which also keeps the if/then rules.
import Ajv, { type ValidateFunction } from 'ajv';
import { describe, expect, it } from 'vitest';
import type { HuntCalibration, HuntRegister, HuntRow, HuntRows } from '@/contract';
import { expectNoClaimWords } from '@/test/claimWords';

const schemas = Object.values(
  import.meta.glob<{ $id: string }>('../../../shared/schemas/*.schema.json', {
    eager: true,
    import: 'default',
  }),
);
const ajv = new Ajv({ allErrors: true, strict: true });
for (const schema of schemas) ajv.addSchema(schema);
const validator = (id: string): ValidateFunction => ajv.getSchema(`${id}.schema.json`)!;

const files = import.meta.glob<unknown>('../../../shared/fixtures/hunts/**/*.json', {
  eager: true,
  import: 'default',
});
const ROOT = '../../../shared/fixtures/hunts/';
const rel = (path: string) => path.slice(ROOT.length);

const register = files[`${ROOT}register.json`] as HuntRegister;
const replies = new Map<string, HuntRows>();
const rows = new Map<string, HuntRow>(); // "hunt/row_id"
for (const [path, data] of Object.entries(files)) {
  const parts = rel(path).split('/');
  if (parts.length === 2 && parts[1] === 'rows.json') replies.set(parts[0]!, data as HuntRows);
  if (parts.length === 3 && parts[1] === 'rows')
    rows.set(`${parts[0]}/${parts[2]!.replace('.json', '')}`, data as HuntRow);
}
const rowsOf = (hunt: string) => [...rows.values()].filter((r) => r.hunt === hunt);

const strings = (node: unknown): string[] =>
  typeof node === 'string'
    ? [node]
    : Array.isArray(node)
      ? node.flatMap(strings)
      : node && typeof node === 'object'
        ? Object.entries(node).flatMap(([k, v]) => [k, ...strings(v)])
        : [];

describe('hunts fixtures (A22.7.6)', () => {
  it('hold a register, a list reply per hunt and a row file per listed row', () => {
    expect(register).toHaveLength(10);
    expect(replies.size).toBeGreaterThanOrEqual(8);
    for (const reply of replies.values())
      for (const s of reply.rows) expect(rows.has(`${reply.hunt}/${s.row_id}`)).toBe(true);
    expect(rows.size).toBe([...replies.values()].reduce((n, r) => n + r.rows.length, 0));
  });

  it('validate against their schemas', () => {
    expect(
      validator('hunt-register')(register),
      JSON.stringify(validator('hunt-register').errors),
    ).toBe(true);
    for (const [hunt, reply] of replies) {
      const v = validator('hunt-rows');
      expect(v(reply), `${hunt}: ${JSON.stringify(v.errors)}`).toBe(true);
    }
    for (const [key, row] of rows) {
      const v = validator('hunt-row');
      expect(v(row), `${key}: ${JSON.stringify(v.errors)}`).toBe(true);
    }
  });

  it('hold a calibration table that validates and is the one the register names', () => {
    const table = files[`${ROOT}variables/calibration.json`] as HuntCalibration;
    const v = validator('hunt-calibration');
    expect(v(table), JSON.stringify(v.errors)).toBe(true);
    expect(register.find((h) => h.id === table.hunt)?.calibration).toEqual({
      id: table.calibration_id,
      measured_at: table.measured_at,
    });
    for (const text of strings(table)) expectNoClaimWords(text);
  });

  it('cover every hunt state and every row status', () => {
    const states = new Set([...replies.values()].map((r) => r.state));
    for (const state of ['done', 'failed', 'not_covered'])
      expect(states.has(state as never), state).toBe(true);
    const statuses = new Set([...rows.values()].map((r) => r.status));
    for (const s of [
      'candidate',
      'recovery',
      'measurement',
      'unsure',
      'ruled_out',
      'unchecked',
      'possible',
    ])
      expect(statuses.has(s as HuntRow['status']), s).toBe(true);
    expect(register.some((h) => h.availability.state === 'disabled')).toBe(true);
    expect(register.some((h) => h.level === 'experimental')).toBe(true);
    expect(
      [...replies.values()].some((r) => r.state === 'done' && r.coverage.not_covered.length > 0),
    ).toBe(true);
  });

  it('give row ids that are unique per hunt and agree with the list reply', () => {
    for (const [hunt, reply] of replies) {
      const ids = reply.rows.map((r) => r.row_id);
      expect(new Set(ids).size, hunt).toBe(ids.length);
      for (const s of reply.rows) {
        const row = rows.get(`${hunt}/${s.row_id}`)!;
        expect({ ...s }).toEqual(
          Object.fromEntries(Object.keys(s).map((k) => [k, row[k as keyof HuntRow]])),
        );
      }
      const count = (status: string) => rowsOf(hunt).filter((r) => r.status === status).length;
      if (reply.state === 'done')
        expect(reply.totals).toEqual({
          candidates: count('candidate'),
          recovered: count('recovery'),
          ruled_out: count('ruled_out'),
          unsure: count('unsure'),
          unchecked: count('unchecked'),
        });
      else expect(reply.rows).toEqual([]);
    }
  });

  it('list every not covered part in missing, with a where that names its square', () => {
    for (const [hunt, reply] of replies) {
      for (const part of reply.coverage.not_covered) {
        expect(reply.missing, hunt).toContain(part.code);
        const where = part.code.split(':')[3];
        expect(where === 'patch' || where === `square_${part.square}`, `${hunt} ${part.code}`).toBe(
          true,
        );
        expect(part.code, 'a failed service is not searched, not not covered').not.toContain(
          ':archive:',
        );
      }
    }
  });

  it('keep a completeness value inside its band (the schema cannot compare two values)', () => {
    for (const [key, row] of rows) {
      const c = row.rates?.completeness;
      if (c) expect(c.band[0] <= c.value && c.value <= c.band[1], key).toBe(true);
    }
  });

  it('say nothing a hunt must never claim (A22.3.6)', () => {
    const texts = strings([register, ...replies.values(), ...rows.values()]);
    expect(texts.length).toBeGreaterThan(500);
    for (const text of texts) expectNoClaimWords(text);
  });
});
