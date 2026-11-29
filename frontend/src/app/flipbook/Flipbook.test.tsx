// The Flipbook's error state (#184): "Build it" stays on offer when only the frames request failed.
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { createApiClient } from '@/app/api/client';
import { ApiError } from '@/app/api/errors';
import { initialAppData, setSkyApi, useAppStore } from '@/state/store';
import { fixtureFetch } from '@/test/fixtureFetch';
import { Flipbook } from './Flipbook';

declare global {
  var IS_REACT_ACT_ENVIRONMENT: boolean;
}

const fixtureApi = createApiClient({ fetchImpl: fixtureFetch });
const offline = async (): Promise<never> => {
  throw new ApiError('server', 'Not cached; offline.', 503, 'offline_cache_miss');
};
let host: HTMLDivElement;
let root: Root;

const q = (id: string) => host.querySelector<HTMLElement>(`[data-testid="${id}"]`);

async function search(onBuild?: () => void) {
  await useAppStore.getState().skySearch({ q: 'eps Ind B', kind: 'name', origin: 'input' });
  act(() => root.render(<Flipbook onClose={() => undefined} onBuild={onBuild} />));
}

beforeEach(() => {
  globalThis.IS_REACT_ACT_ENVIRONMENT = true;
  useAppStore.setState(initialAppData);
  host = document.createElement('div');
  document.body.append(host);
  root = createRoot(host);
});

afterEach(() => {
  act(() => root.unmount());
  host.remove();
});

describe('Flipbook error state', () => {
  it('offers Build it under the error when the object resolved but its frames failed', async () => {
    setSkyApi({ ...fixtureApi, frames: offline });
    const onBuild = vi.fn();
    await search(onBuild);
    expect(useAppStore.getState().sky.status).toBe('error');
    expect(q('error')).not.toBeNull();
    act(() => q('panel-build-it')!.click());
    expect(onBuild).toHaveBeenCalledTimes(1);
  });

  it('offers no Build it when the object did not resolve', async () => {
    setSkyApi({ ...fixtureApi, resolve: offline });
    await search(() => undefined);
    expect(q('error')).not.toBeNull();
    expect(q('panel-build-it')).toBeNull();
  });

  it('offers no Build it when there is nothing to build', async () => {
    setSkyApi({ ...fixtureApi, frames: offline });
    await search();
    expect(q('error')).not.toBeNull();
    expect(q('panel-build-it')).toBeNull();
  });
});
