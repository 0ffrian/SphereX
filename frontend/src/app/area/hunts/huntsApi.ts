// The hunt register and the plan's hunt list, as the picker (issue #225, A22.3.2) reads them.
//
//   GET /v1/hunts -> HuntRegister (A22.7.1, issue #221; `shared/schemas/hunt-register.schema.json`)
//
// Register only. The plan's `hunts[]` (A22.7.1: POST /v1/scans with `start: false`) is NOT called
// here: that is HN-1 / HN-3 wiring. The picker takes its plan as a prop, and its tests use
// `src/test/huntPlanFixture.ts`. Nothing in this file posts a scan.
import { API_BASE } from '@/app/api/config';
import type { HuntEntry, HuntId, HuntRegister } from '@/contract';

export type { HuntEntry, HuntId, HuntRegister };

export type HuntRegisterAnswer =
  | { kind: 'register'; register: HuntRegister }
  /** No register on this server, or a reply that is not one: HN-3 will word it. */
  | { kind: 'unavailable' };

/** `GET /v1/hunts`. A server without the route (or an odd reply) answers `unavailable`. */
export async function loadHuntRegister(
  fetchImpl: typeof fetch = (i, init) => globalThis.fetch(i, init),
): Promise<HuntRegisterAnswer> {
  try {
    const res = await fetchImpl(`${API_BASE}/hunts`, { headers: { accept: 'application/json' } });
    if (!res.ok) return { kind: 'unavailable' };
    const body: unknown = await res.json();
    return isRegister(body) ? { kind: 'register', register: body } : { kind: 'unavailable' };
  } catch {
    return { kind: 'unavailable' };
  }
}

/** A light shape check (the schema is the contract; this keeps a stray reply out of the picker). */
function isRegister(x: unknown): x is HuntRegister {
  return (
    Array.isArray(x) &&
    x.every(
      (h) =>
        typeof h === 'object' &&
        h !== null &&
        typeof (h as HuntEntry).id === 'string' &&
        typeof (h as HuntEntry).title === 'string' &&
        typeof (h as HuntEntry).level === 'string' &&
        typeof (h as HuntEntry).kind === 'string' &&
        Array.isArray((h as HuntEntry).releases) &&
        typeof (h as HuntEntry).availability === 'object',
    )
  );
}

// ---- The plan's hunts[] (A22.7.1) ----------------------------------------------------------
// These types are hand-written until the follow-up in Q-535 point 6 (`ScanPlan`/`ScanHunt` are in
// `@/contract`). They follow the A22.7.1 text:
// `hunts[{id, version, state, coverage, sample, reason?, estimate_s, download_bytes, sources[]}]`.
// `estimate_s` and `download_bytes` are null when the size is not known offline (R-17).

export type HuntPlanState = 'ready' | 'partial' | 'not_covered' | 'disabled';

/** Both shapes the backend sends: squares (`ScanSquareCoverage`) or a catalogue MOC (`ScanMocCoverage`). */
export interface HuntPlanCoverage {
  squares_covered?: number;
  squares_total?: number;
  not_covered?: { square: number; code: string }[];
  moc_url?: string;
  /** Catalogue hunts: the share of the patch the catalogue covers, 0 to 1. */
  covered_fraction?: number;
}

export interface HuntPlanEntry {
  id: HuntId;
  version: string;
  state: HuntPlanState;
  coverage?: HuntPlanCoverage;
  /** A `hunt:<id>:...` code (A22.7.4); the picker words it, it never shows it. */
  reason?: string;
  estimate_s: number | null;
  download_bytes: number | null;
  sources: string[];
}

/** What the picker reads of the plan: the grid it shows and `hunts[]`. */
export interface HuntPlan {
  region: { width_deg: number; height_deg: number };
  cols: number;
  rows: number;
  hunts: HuntPlanEntry[];
}
