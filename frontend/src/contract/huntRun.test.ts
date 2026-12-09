// The run record and the scan plan with hunts (issue #245, A22.7.1, A22.7.2) with ajv: the
// synthetic run and plan validate, rows_ready names the rows of the rows fixtures, and a record
// without hunts is still valid. The backend runs the same checks (tests/test_hunt_run.py).
import Ajv from 'ajv';
import { describe, expect, it } from 'vitest';
import type { HuntRows, Run, ScanPlan } from '@/contract';
import { expectNoClaimWords } from '@/test/claimWords';
import runJson from '../../../shared/fixtures/hunts/run.json';
import planJson from '../../../shared/fixtures/hunts/plan.json';

const ajv = new Ajv({ allErrors: true, strict: true });
for (const schema of Object.values(
  import.meta.glob<{ $id: string }>('../../../shared/schemas/*.schema.json', {
    eager: true,
    import: 'default',
  }),
))
  ajv.addSchema(schema);
const errors = (id: string, data: unknown) => {
  const v = ajv.getSchema(`${id}.schema.json`)!;
  return v(data) ? [] : v.errors;
};

const replies = Object.values(
  import.meta.glob<HuntRows>('../../../shared/fixtures/hunts/*/rows.json', {
    eager: true,
    import: 'default',
  }),
);
const run = runJson as unknown as Run;
const plan = planJson as unknown as ScanPlan;

describe('run and scan plan with hunts (A22.7)', () => {
  it('validate against their schemas', () => {
    expect(errors('run', run)).toEqual([]);
    expect(errors('scan-plan', plan)).toEqual([]);
  });

  it('stay valid without hunts', () => {
    const without = (node: object, ...keys: string[]) =>
      Object.fromEntries(Object.entries(node).filter(([k]) => !keys.includes(k)));
    const old = {
      ...without(run, 'hunts', 'seed', 'software'),
      totals: without(run.totals, 'hunts_done', 'hunts_failed', 'candidates'),
      events: run.events.filter((e) => !e.hunt),
    };
    expect(errors('run', old)).toEqual([]);
    expect(errors('scan-plan', without(plan, 'hunts'))).toEqual([]);
  });

  it('name in rows_ready the rows of the rows fixtures', () => {
    const ready = run.events.filter((e) => e.type === 'rows_ready');
    const done = replies.filter((r) => r.state === 'done');
    expect(ready.map((e) => e.hunt).sort()).toEqual(done.map((r) => r.hunt).sort());
    for (const reply of done) {
      const event = ready.find((e) => e.hunt === reply.hunt)!;
      expect(event.rows!.map((r) => r.row_id)).toEqual(reply.rows.map((r) => r.row_id));
    }
  });

  it('refuse hunts on a Known objects run or plan', () => {
    expect(errors('run', { ...run, kind: 'known' })).not.toEqual([]);
    expect(errors('scan-plan', { ...plan, kind: 'known' })).not.toEqual([]);
  });

  it('say nothing a hunt must never claim (A22.3.6)', () => {
    const strings = (node: unknown): string[] =>
      typeof node === 'string'
        ? [node]
        : node && typeof node === 'object'
          ? Object.values(node).flatMap(strings)
          : [];
    for (const text of strings([run, plan])) expectNoClaimWords(text);
  });
});
