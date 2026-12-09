// Issue #251: the dev fixture server's calibration route (synthetic, Q-32).
import { describe, expect, it } from 'vitest';
import { handleFixtureRequest } from '../fixtures/handler';

const get = (hunt: string) => handleFixtureRequest('GET', `/v1/hunts/${hunt}/calibration`)!;

describe('fixture calibration route', () => {
  it('serves the synthetic table, marked synthetic', () => {
    const reply = get('variables');
    expect(reply.status).toBe(200);
    expect(reply.headers['x-sx-fixture']).toBe('synthetic');
    expect(JSON.parse(String(reply.body)).calibration_id).toBe('variables-1.0.0-fixture');
  });

  it('refuses a hunt without a table, and an unknown hunt', () => {
    const none = get('runaways');
    expect(none.status).toBe(404);
    expect(JSON.parse(String(none.body)).error).toBe('hunt:runaways:calibration:none');
    expect(get('planets').status).toBe(422);
  });
});
