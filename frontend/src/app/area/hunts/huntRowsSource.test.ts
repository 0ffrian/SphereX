import { describe, expect, it } from 'vitest';
import {
  huntFixtureEntry,
  huntFixtureRegister,
  huntFixtureReplies,
  huntFixtureReply,
  huntFixtureRow,
  huntFixtureRows,
} from './huntRowsSource';

describe('huntRowsSource (fixtures only)', () => {
  it('lists the hunts that have a reply in register order', () => {
    const order = huntFixtureRegister().map((e) => e.id);
    const got = huntFixtureReplies().map((r) => r.hunt);
    expect(got.length).toBe(8);
    expect(got).toEqual(order.filter((id) => got.includes(id)));
    expect(huntFixtureReply('dark_companions')).toBeUndefined();
    expect(huntFixtureEntry('variables')?.id).toBe('variables');
  });

  it('returns every listed row in full, by hunt and row id', () => {
    for (const reply of huntFixtureReplies()) {
      const rows = huntFixtureRows(reply.hunt);
      expect(rows.map((r) => r.row_id)).toEqual(reply.rows.map((s) => s.row_id));
      for (const s of reply.rows) {
        const row = huntFixtureRow(reply.hunt, s.row_id);
        expect(row?.hunt).toBe(reply.hunt);
        expect(row?.status).toBe(s.status);
      }
    }
    expect(huntFixtureRow('variables', 'nope')).toBeUndefined();
  });

  it('serves no rows for a failed or not covered hunt', () => {
    expect(huntFixtureReply('slow_movers')?.state).toBe('failed');
    expect(huntFixtureRows('slow_movers')).toEqual([]);
    expect(huntFixtureReply('active_asteroids')?.state).toBe('not_covered');
  });
});
