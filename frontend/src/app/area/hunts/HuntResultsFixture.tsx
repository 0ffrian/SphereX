// The results card fed by the synthetic hunt fixtures (issue #226: fixtures only). It holds the
// selected hunt and row and nothing else; it is not wired into the Discovery flow, a store or an
// endpoint. Used by the tests and to take the PR screenshots.
import { useState } from 'react';
import type { HuntId, HuntRow } from '@/contract';
import { HuntResults } from './HuntResults';
import { huntFixtureReplies, huntFixtureRow } from './huntRowsSource';

export function HuntResultsFixture({
  initialHunt = 'variables',
  initialRow = null,
  onExport,
  onRoute,
  rowOverride,
}: {
  initialHunt?: HuntId;
  initialRow?: string | null;
  onExport?: (row: HuntRow) => void;
  onRoute?: (routeId: string, row: HuntRow) => void;
  /** Replaces the fixture row in full (a test adds routes, which no fixture row has). */
  rowOverride?: (row: HuntRow) => HuntRow;
}) {
  const replies = huntFixtureReplies();
  const [hunt, setHunt] = useState<HuntId>(initialHunt);
  const [rowId, setRowId] = useState<string | null>(initialRow);
  const found = rowId ? huntFixtureRow(hunt, rowId) : undefined;
  const row = found ? (rowOverride ? rowOverride(found) : found) : null;
  return (
    <HuntResults
      replies={replies}
      hunt={hunt}
      rowId={rowId}
      row={row}
      subtitle="Scan · 12.0° × 7.2° · 6 hunts"
      onSelectHunt={(h) => {
        setHunt(h);
        setRowId(null);
      }}
      onSelectRow={setRowId}
      onExport={onExport}
      onRoute={onRoute}
    />
  );
}
