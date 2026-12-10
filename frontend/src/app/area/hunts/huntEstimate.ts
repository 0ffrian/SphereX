// The picker's time, download and data lines for the ticked hunts (A22.3.2). The plan was fetched
// once; ticking only re-adds its per-hunt numbers, with no new request.
import { aboutTime } from '../scanGrid';
import type { HuntEntry, HuntPlanEntry } from './huntsApi';

// [verify] The R-9 rule (A22.3.2) is the heavy lane's total, plus the light lane's work that does
// not overlap it, plus a contention factor for shared archives. The spec gives no numbers and says
// the backend computes it; the plan has per-hunt `estimate_s` only, so the picker applies the
// mock-up's two factors (`mockup/discovery-hunts.html`, `upd()`). Replace with the backend's own
// run-level estimate for the ticked set when HN-1 provides one.
// null is the "[verify] constant unset" switch: the estimate then refuses (returns null).
/** Light-lane slowdown from sharing archives with the heavy lane. [verify] */
export const LIGHT_CONTENTION: number | null = 1.1;
/** The share of the shorter lane that always adds to the heavy one. [verify] */
export const LIGHT_FLOOR: number | null = 0.1;

export interface Ticked {
  hunt: HuntEntry;
  plan: HuntPlanEntry;
}

/**
 * Seconds for the ticked hunts, or null when one of them has no estimate (size not known offline)
 * or a [verify] constant is null. Never the largest single hunt (R-9).
 */
export function totalEstimateS(ticked: Ticked[]): number | null {
  if (ticked.some((t) => t.plan.estimate_s === null)) return null;
  const sum = (w: 'heavy' | 'light') =>
    ticked
      .filter((t) => t.hunt.weight === w)
      .reduce((a, t) => a + (t.plan.estimate_s as number), 0);
  const heavy = sum('heavy');
  const light = sum('light');
  if (heavy === 0) return light;
  if (LIGHT_CONTENTION === null || LIGHT_FLOOR === null) return null;
  return Math.round(
    heavy + Math.max(LIGHT_FLOOR * Math.min(light, heavy), light * LIGHT_CONTENTION - heavy),
  );
}

/** Bytes for the ticked hunts, or null when one is not known. */
export function totalBytes(ticked: Ticked[]): number | null {
  if (ticked.some((t) => t.plan.download_bytes === null)) return null;
  return ticked.reduce((a, t) => a + (t.plan.download_bytes as number), 0);
}

/** The distinct data sources of the ticked hunts, in tick order. */
export function distinctSources(ticked: Ticked[]): string[] {
  return [...new Set(ticked.flatMap((t) => t.plan.sources))];
}

/** "about 40 GB", "about 120 MB". */
export function aboutBytes(bytes: number): string {
  const gb = bytes / 1e9;
  return gb >= 1 ? `about ${Math.round(gb)} GB` : `about ${Math.max(1, Math.round(gb * 1000))} MB`;
}

export const timeText = (s: number) => aboutTime(s, true);
