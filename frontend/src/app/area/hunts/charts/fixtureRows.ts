// Test helper: the hunt fixture rows that carry chart series.
import { readdirSync, readFileSync } from 'node:fs';
import type { HuntId, HuntSeries } from '@/contract';

const ROOT = `${process.cwd()}/../shared/fixtures/hunts`;

export interface FixtureRow {
  file: string;
  hunt: HuntId;
  series: HuntSeries[];
}

export function fixtureRows(): FixtureRow[] {
  const out: FixtureRow[] = [];
  for (const dir of readdirSync(ROOT, { withFileTypes: true })) {
    if (!dir.isDirectory()) continue;
    let files: string[];
    try {
      files = readdirSync(`${ROOT}/${dir.name}/rows`);
    } catch {
      continue;
    }
    for (const f of files) {
      const row = JSON.parse(readFileSync(`${ROOT}/${dir.name}/rows/${f}`, 'utf8')) as {
        hunt: HuntId;
        series: HuntSeries[];
      };
      if (row.series.length > 0)
        out.push({ file: `${dir.name}/${f}`, hunt: row.hunt, series: row.series });
    }
  }
  return out;
}
