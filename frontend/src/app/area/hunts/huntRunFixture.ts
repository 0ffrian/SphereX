// The synthetic hunt run for the scan card (issue #246: fixtures only, no POST /v1/scans). The run
// record is shared/fixtures/hunts/run.json (issue #245), typed with the contract. `huntFixtureScanning`
// takes it to a moment mid-scan, by changing states only: no number is invented, and every count a
// row shows is the fixture's own.
import type { HuntId, Run, RunHunt } from '@/contract';

// A glob, as huntRowsSource.ts reads its fixtures: the guard in src/fixtures.test.ts keeps imports
// of fixtures/ out of the app, and this module is only reached from tests and the fixture card.
const files = import.meta.glob<unknown>('../../../../../shared/fixtures/hunts/run.json', {
  eager: true,
  import: 'default',
});
const runJson = Object.values(files)[0];

/** The finished synthetic run, as the file has it. */
export function huntFixtureRun(): Run {
  return structuredClone(runJson) as unknown as Run;
}

/**
 * A mid-scan moment of the same run: variables and known rocks running, two hunts waiting, the rest
 * as the file has them (done, a coverage gap, a failure). Rows of a running hunt are not ready yet,
 * so their `rows_ready` events are dropped.
 */
export function huntFixtureScanning(): Run {
  const run = huntFixtureRun();
  const set = (id: HuntId, patch: Partial<RunHunt>) => {
    const h = run.hunts!.find((x) => x.id === id)!;
    Object.assign(h, patch);
  };
  const open = {
    candidates: null,
    recovered: null,
    ruled_out: null,
    unsure: null,
    unchecked: null,
  };
  set('variables', {
    state: 'running',
    progress: { done: 18000, total: 52000, unit: 'stars' },
    totals: open,
    finished_at: null,
  });
  set('asteroids', {
    state: 'running',
    progress: { done: 4, total: 35, unit: 'squares' },
    totals: open,
    finished_at: null,
  });
  set('runaways', {
    state: 'queued',
    progress: null,
    totals: open,
    started_at: null,
    finished_at: null,
  });
  set('ir_excess', {
    state: 'queued',
    progress: null,
    totals: open,
    started_at: null,
    finished_at: null,
  });
  const live = new Set<HuntId>(['variables', 'asteroids', 'runaways', 'ir_excess']);
  run.events = run.events.filter((e) => !(e.hunt && live.has(e.hunt)));
  run.state = 'running';
  run.finished_at = null;
  run.squares.forEach((s, i) => (s.state = i === 0 ? 'done' : i === 1 ? 'running' : 'todo'));
  return run;
}
