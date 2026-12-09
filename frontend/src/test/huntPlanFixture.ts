// SYNTHETIC test values for the picker (issue #225): the shared register fixture (issue #221) and
// a plan for it. The plan's numbers are the example numbers of the mock-up's step 2, NOT measured
// costs, and no backend produces this plan yet (HN-1). Imported by tests only (src/test/ is test-only),
// never by the app, so it stays out of a build.
import registerJson from '../../../shared/fixtures/hunts/register.json';
import type { HuntPlan, HuntPlanEntry, HuntRegister } from '@/app/area/hunts/huntsApi';

export const FIXTURE_REGISTER = registerJson as HuntRegister;

const GB = 1e9;
const entry = (
  id: HuntPlanEntry['id'],
  version: string,
  estimate_s: number | null,
  gb: number | null,
  sources: string[],
  more: Partial<HuntPlanEntry> = {},
): HuntPlanEntry => ({
  id,
  version,
  state: 'ready',
  estimate_s,
  download_bytes: gb === null ? null : gb * GB,
  sources,
  ...more,
});

/** A patch of 7 × 5 squares (12.0° × 7.2°), the mock-up's. */
export const FIXTURE_PLAN: HuntPlan = {
  region: { width_deg: 12, height_deg: 7.2 },
  cols: 7,
  rows: 5,
  hunts: [
    entry('variables', '1.0.0', 2 * 3600, 8, ['ZTF DR24', 'TESS']),
    entry('cold_worlds', '1.0.0', 40 * 60, 0.1, ['CatWISE2020', 'SPHEREx QR3']),
    entry('asteroids', '1.0.0', 23 * 3600, 25, ['SPHEREx QR3']),
    entry('runaways', '1.0.0', 15 * 60, 0.1, ['Gaia DR3']),
    entry('ir_excess', '1.0.0', 30 * 60, 0.5, ['AllWISE', 'SPHEREx QR3']),
    entry('dimmers', '0.1.0', 20 * 60, 2, ['TESS'], { reason: 'hunt:dimmers:gate_not_passed' }),
    entry('active_asteroids', '0.1.0', null, null, [], {
      state: 'disabled',
      reason: 'hunt:active_asteroids:not_built',
    }),
    entry('slow_movers', '0.1.0', null, null, [], {
      state: 'not_covered',
      reason: 'hunt:slow_movers:not_covered:patch:outside_footprint',
      coverage: {
        squares_covered: 0,
        squares_total: 35,
        not_covered: [{ square: 1, code: 'hunt:slow_movers:not_covered:patch:outside_footprint' }],
      },
    }),
    entry('transients', '1.0.0', 10 * 60, 0.01, ['ALeRCE', 'Lasair', 'TNS'], {
      state: 'partial',
      coverage: {
        squares_covered: 25,
        squares_total: 35,
        not_covered: [{ square: 1, code: 'hunt:transients:not_covered:patch:south_of_ztf' }],
      },
    }),
    entry('dark_companions', '0.0.0', null, null, [], {
      state: 'disabled',
      reason: 'hunt:dark_companions:needs_release:gaia_dr4',
    }),
  ],
};
