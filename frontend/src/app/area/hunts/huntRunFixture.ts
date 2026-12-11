// The synthetic hunt run for the scan card (issue #246: fixtures only, no POST /v1/scans). The run
// record is shared/fixtures/hunts/run.json (issue #245), typed with the contract. `huntFixtureScanning`
// takes it to a moment mid-scan: it changes states, and every count a row shows is the fixture's
// own or follows from it. The moment is one square of four done, so a running hunt's count is that
// share of its own total (variables: 13,000 of the file's 52,000 stars; rocks: square 2 of 4).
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
  // The moment: square 1 done, square 2 running, squares 3 and 4 to do (set at the end).
  const squaresDone = 1;
  const squaresTotal = run.squares.length;
  const share = (total: number) => Math.round((total * squaresDone) / squaresTotal);
  const h = (id: HuntId) => run.hunts!.find((x) => x.id === id)!;
  const set = (id: HuntId, patch: Partial<RunHunt>) => Object.assign(h(id), patch);
  const open = {
    candidates: null,
    recovered: null,
    ruled_out: null,
    unsure: null,
    unchecked: null,
  };
  set('variables', {
    state: 'running',
    progress: { ...h('variables').progress!, done: share(h('variables').progress!.total) },
    totals: open,
    finished_at: null,
  });
  set('asteroids', {
    state: 'running',
    progress: { done: squaresDone, total: squaresTotal, unit: 'squares' },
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
  run.squares.forEach(
    (s, i) => (s.state = i < squaresDone ? 'done' : i === squaresDone ? 'running' : 'todo'),
  );
  return run;
}
