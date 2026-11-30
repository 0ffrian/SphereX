// Golden frames drawn by the D-37 world engine itself (issue #185). golden.spec.ts covers the three.js
// viewer; at + Artistic the engine draws on its own canvas, which no golden there sees. Each case loads
// through the dev-only parity hook (?parity=1, src/engine/parity/hook.ts): the spin-up runs on a virtual
// clock and the world is paused, so the frame does not depend on timing. A `search` case goes through
// the object card and cardToWorld, as the app does; a `preset` case takes one of the engine's own
// presets. Not covered: the React stage around the engine, the fly view, and the star and rock engines.
//   SX_UPDATE_GOLDENS=1 npx playwright test engineGolden   writes the goldens (review them, then commit).
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { expect, test, type Page } from '@playwright/test';
import {
  BACKGROUND_TOLERANCE,
  GOLDEN_MAX_COLOUR_DELTA,
  GOLDEN_MIN_CHANNEL_SSIM,
  GOLDEN_MIN_SSIM,
} from './golden';
import { scoreFrames, type Rgb } from './ssim';

const CASES = [
  { name: 'water', search: 'Aqua Prime' },
  { name: 'kepler186f', search: 'Kepler-186 f' },
  { name: 'gas', preset: 'jup' },
] as const;
const SIZE = 440;
const GOLDEN_DIR = fileURLToPath(new URL('./__goldens__/', import.meta.url));
const UPDATE = process.env.SX_UPDATE_GOLDENS === '1';

// The parity hook's canvas has a fixed CSS size; the engine's pixel size follows the pixel ratio.
test.use({ viewport: { width: 1200, height: 900 }, deviceScaleFactor: 1 });

/** Decodes a PNG in the page (no Node image library). */
async function decode(page: Page, png: Buffer): Promise<Rgb> {
  const out = (await page.evaluate(`(async () => {
    const img = new Image();
    img.src = 'data:image/png;base64,${png.toString('base64')}';
    await img.decode();
    const c = document.createElement('canvas');
    c.width = img.naturalWidth;
    c.height = img.naturalHeight;
    const ctx = c.getContext('2d');
    ctx.drawImage(img, 0, 0);
    const d = ctx.getImageData(0, 0, c.width, c.height).data;
    let s = '';
    for (let i = 0; i < d.length; i += 0x8000) s += String.fromCharCode(...d.subarray(i, i + 0x8000));
    return { w: c.width, h: c.height, rgba: btoa(s) };
  })()`)) as { w: number; h: number; rgba: string };
  return { width: out.w, height: out.h, rgba: Uint8Array.from(Buffer.from(out.rgba, 'base64')) };
}

for (const c of CASES) {
  test(`world engine golden: ${c.name}`, async ({ page }) => {
    // A software GPU compiles the shaders and runs the spin-up: about 12 s on a 22-thread laptop.
    test.setTimeout(180_000);
    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto('/?parity=1');
    await page.waitForFunction('!!globalThis.__sxEngine', undefined, { timeout: 60_000 });
    const request =
      'search' in c ? { kind: 'world', search: c.search } : { kind: 'world', id: c.preset };
    await page.evaluate(`globalThis.__sxEngine.parity(${JSON.stringify(request)})`);
    const url = (await page.evaluate(`globalThis.__sxEngine.capture(${SIZE})`)) as string;
    const shot = Buffer.from(url.split(',')[1]!, 'base64');
    expect(errors).toEqual([]);

    // A blank canvas must never become a golden.
    const got = await decode(page, shot);
    let lit = 0;
    for (let i = 0; i < got.rgba.length; i += 4)
      if (got.rgba[i]! + got.rgba[i + 1]! + got.rgba[i + 2]! > 30) lit++;
    expect(lit / (SIZE * SIZE), 'share of lit pixels').toBeGreaterThan(0.2);
    await test.info().attach(`${c.name}.png`, { body: shot, contentType: 'image/png' });

    const path = `${GOLDEN_DIR}engine_world_${c.name}.png`;
    if (UPDATE) {
      writeFileSync(path, shot);
      return;
    }
    expect(existsSync(path), `missing golden ${path}: run with SX_UPDATE_GOLDENS=1`).toBe(true);
    const want = await decode(page, readFileSync(path));
    const sc = scoreFrames(want, got);
    const line = `luma ${sc.luma.toFixed(5)} channelMin ${sc.channelMin.toFixed(5)} colourDelta ${sc.colourDelta.toFixed(4)}`;
    // On every run, so the margin to the limits shows in the CI log.
    console.log(`engine golden ${c.name}: ${line}`);
    expect(sc.luma, line).toBeGreaterThanOrEqual(GOLDEN_MIN_SSIM);
    expect(sc.channelMin, line).toBeGreaterThanOrEqual(GOLDEN_MIN_CHANNEL_SSIM);
    expect(sc.colourDelta, line).toBeLessThanOrEqual(GOLDEN_MAX_COLOUR_DELTA);
    // SSIM and the colour term both ignore dark flat regions, so the background needs its own check
    // (Q-69): the four corners against the golden's.
    for (const at of [0, SIZE - 1, SIZE * (SIZE - 1), SIZE * SIZE - 1])
      for (let k = 0; k < 3; k++)
        expect(
          Math.abs(got.rgba[at * 4 + k]! - want.rgba[at * 4 + k]!),
          `background at pixel ${at}`,
        ).toBeLessThanOrEqual(BACKGROUND_TOLERANCE);
  });
}
