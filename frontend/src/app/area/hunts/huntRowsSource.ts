// Fixture-only data access for the Discovery results UI (issue #226, A22.7.3, A22.7.6): the
// synthetic hunts run in shared/fixtures/hunts/, typed with the contract. No network and no real
// endpoint: the live reader comes with the backend tickets. Row files are keyed by hunt and row_id.
import type { HuntEntry, HuntId, HuntRegister, HuntRow, HuntRows } from '@/contract';

const files = import.meta.glob<unknown>('../../../../../shared/fixtures/hunts/**/*.json', {
  eager: true,
  import: 'default',
});
const ROOT = '../../../../../shared/fixtures/hunts/';

const register = files[`${ROOT}register.json`] as HuntRegister;
const replies = new Map<HuntId, HuntRows>();
const rows = new Map<string, HuntRow>(); // "hunt/row_id"
for (const [path, data] of Object.entries(files)) {
  const parts = path.slice(ROOT.length).split('/');
  const hunt = parts[0] as HuntId;
  if (parts.length === 2 && parts[1] === 'rows.json') replies.set(hunt, data as HuntRows);
  if (parts.length === 3 && parts[1] === 'rows')
    rows.set(`${hunt}/${parts[2]!.replace(/\.json$/, '')}`, data as HuntRow);
}

/** The register of every hunt, in register order. */
export function huntFixtureRegister(): HuntRegister {
  return register;
}

/** The register entry of one hunt. */
export function huntFixtureEntry(hunt: HuntId): HuntEntry | undefined {
  return register.find((e) => e.id === hunt);
}

/** The list reply of one hunt, or undefined when the fixture run has none (register-only hunts). */
export function huntFixtureReply(hunt: HuntId): HuntRows | undefined {
  return replies.get(hunt);
}

/** Every hunt that has a reply (done, failed or not covered), in register order. */
export function huntFixtureReplies(): HuntRows[] {
  return register.flatMap((e) => {
    const reply = replies.get(e.id);
    return reply ? [reply] : [];
  });
}

/** One row in full by hunt and row id, or undefined. */
export function huntFixtureRow(hunt: HuntId, rowId: string): HuntRow | undefined {
  return rows.get(`${hunt}/${rowId}`);
}

/** Every row of one hunt in full, in the order of its list reply. */
export function huntFixtureRows(hunt: HuntId): HuntRow[] {
  const reply = replies.get(hunt);
  return (reply?.rows ?? []).flatMap((s) => {
    const row = rows.get(`${hunt}/${s.row_id}`);
    return row ? [row] : [];
  });
}
