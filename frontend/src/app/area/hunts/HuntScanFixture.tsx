// The scan card fed by the synthetic hunt run (issue #246: fixtures only). It puts a run record into
// the scan store and renders the card; nothing is requested. Used by the tests and for the PR
// screenshots, in the way HuntResultsFixture is for the results card. A real run with no hunts never
// reaches this file.
import { useLayoutEffect } from 'react';
import type { HuntId, Run } from '@/contract';
import { ScanCard } from '../ScanCard';
import { resetScans, useScanStore } from '../scanStore';
import { huntFixtureScanning } from './huntRunFixture';

export function HuntScanFixture({
  run,
  onOpenResults,
}: {
  run?: Run;
  onOpenResults?: (hunt: HuntId) => void;
}) {
  useLayoutEffect(() => {
    const record = run ?? huntFixtureScanning();
    useScanStore.setState({
      view: {
        kind: 'run',
        flow: 'discovery',
        runId: record.run_id,
        region: record.region,
        record,
        square: null,
        results: null,
        stale: false,
        stopping: false,
      },
    });
    return () => resetScans();
  }, [run]);
  return <ScanCard onOpenHuntResults={onOpenResults} />;
}
