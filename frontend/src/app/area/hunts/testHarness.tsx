// Test helper for the hunt result cards: renders into a real, attached node (so focus works) and
// sets the Measured-only toggle the way scanHonesty.test.tsx does.
import { act, type ReactNode } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach } from 'vitest';
import { useAppStore } from '@/state/store';

declare global {
  var IS_REACT_ACT_ENVIRONMENT: boolean;
}

export interface Harness {
  host: () => HTMLDivElement;
  render: (node: ReactNode) => void;
  q: (sel: string) => HTMLElement | null;
  qa: (sel: string) => HTMLElement[];
  text: () => string;
}

/** Mounts a host before each test and removes it after; the honesty toggle starts at Estimated. */
export function useHarness(): Harness {
  let host: HTMLDivElement;
  let root: Root;
  beforeEach(() => {
    globalThis.IS_REACT_ACT_ENVIRONMENT = true;
    useAppStore.setState({ honesty: 'derived' });
    host = document.createElement('div');
    document.body.appendChild(host);
    root = createRoot(host);
  });
  afterEach(() => {
    act(() => root.unmount());
    host.remove();
    useAppStore.setState({ honesty: 'derived' });
  });
  return {
    host: () => host,
    render: (node) => act(() => root.render(node)),
    q: (sel) => host.querySelector<HTMLElement>(sel),
    qa: (sel) => [...host.querySelectorAll<HTMLElement>(sel)],
    // Everything on the page, as the claim-word and raw-code checks read it.
    text: () => document.body.textContent ?? '',
  };
}

/** Sets the honesty toggle (D-21). */
export function setMeasuredOnly(on: boolean): void {
  act(() => useAppStore.setState({ honesty: on ? 'measured' : 'derived' }));
}
