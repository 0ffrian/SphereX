// Issue #185: forming time and frame rate of the world engine inside the app, on the real GPU, with and
// without the matte-glass backdrop-filter (Q-418). Opens a window; leave it in front. Start the fixtures
// server first (from frontend/: npm run dev:fixtures -- --port 5199 --strictPort).
//
//   node scripts/engine-bench/forming.js [--base URL] [--angle gl|vulkan|d3d11] [--runs N] [--seconds S]
//
// Prints one JSON line for the machine's GPU, then one per run. `cold` runs use a fresh profile with the
// Mesa shader cache off; `warm` runs reuse one profile after a priming run. Times are from the click on
// "Build it": `ready_s` the shaders are linked, `formed_s` the spin-up is over, `built_s` the build ends.
// `fps` counts the globe engine's ticks (the host caps them at 60 a second); `gpu_ms` is per tick.
/* global document, requestAnimationFrame, devicePixelRatio, getComputedStyle */
import { chromium } from '@playwright/test';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const args = process.argv.slice(2);
const opt = (name, dflt) => {
  const i = args.indexOf(name);
  return i < 0 ? dflt : args[i + 1];
};
const base = opt('--base', 'http://127.0.0.1:5199');
const angle = opt('--angle', 'gl');
const runs = +opt('--runs', '3');
const seconds = +opt('--seconds', '15');

async function open(profile, cold) {
  return chromium.launchPersistentContext(profile, {
    headless: false,
    viewport: { width: 1440, height: 800 },
    args: [`--use-angle=${angle}`, '--ignore-gpu-blocklist', '--enable-gpu'],
    env: cold ? { ...process.env, MESA_SHADER_CACHE_DISABLE: 'true' } : process.env,
  });
}

/** Frames of the globe engine and of the page over `s` seconds. */
const sample = (page, s) =>
  page.evaluate(async (s) => {
    const en = globalThis.__sxWorld_globe;
    let ticks = 0;
    const tick = en.tick;
    en.tick = function (dt) {
      ticks++;
      return tick.call(this, dt);
    };
    const gaps = [];
    const t0 = performance.now();
    let last = t0;
    await new Promise((done) => {
      const f = (now) => {
        gaps.push(now - last);
        last = now;
        if (now - t0 < s * 1000) requestAnimationFrame(f);
        else done();
      };
      requestAnimationFrame(f);
    });
    delete en.tick;
    const dur = (last - t0) / 1000;
    gaps.sort((a, b) => a - b);
    const at = (p) => +gaps[Math.floor(p * (gaps.length - 1))].toFixed(1);
    return {
      fps: +(ticks / dur).toFixed(1),
      page_fps: +(gaps.length / dur).toFixed(1),
      p50_ms: at(0.5),
      p95_ms: at(0.95),
      gpu_ms: en.gpuMs?.() ?? null,
      canvas: [
        document.querySelector('[data-testid="world-engine-globe"] canvas')?.width ?? null,
        document.querySelector('[data-testid="world-engine-globe"] canvas')?.height ?? null,
      ],
      playing: en.playing,
      visible: !document.hidden,
    };
  }, s);

async function run(profile, cold, frames) {
  const ctx = await open(profile, cold);
  const page = ctx.pages()[0] ?? (await ctx.newPage());
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  try {
    await page.goto(`${base}/?gputime=1`);
    await page.waitForSelector(
      '[data-testid="sky-pane"][data-sky-state="ready"], [data-testid="sky-pane"][data-sky-state="no-image"]',
    );
    await page.waitForFunction(() => '__sxSky' in globalThis);
    await page.evaluate(() => globalThis.__sxSky.setView({ ra: 38, dec: -12, fovDeg: 30 }));
    await page.click('[data-testid="sky-cached-marker"][data-object-id="aqua-prime"]', {
      button: 'right',
    });
    await page.waitForSelector('[data-testid="build-it"]');
    const t0 = Date.now();
    const since = () => +((Date.now() - t0) / 1000).toFixed(2);
    await page.click('[data-testid="build-it"]');
    const wait = (fn) => page.waitForFunction(fn, null, { timeout: 300_000, polling: 100 });
    await wait(
      () => !!document.querySelector('[data-testid="world-engine-globe"]')?.dataset.spinup,
    );
    const out = { ready_s: since() };
    await wait(
      () => document.querySelector('[data-testid="world-engine-globe"]')?.dataset.spinup === '0',
    );
    out.formed_s = since();
    await wait(
      () => document.querySelector('[data-testid="build-pane"]')?.dataset.phase === 'done',
    );
    out.built_s = since();
    out.failed = await page.getAttribute('[data-testid="world-engine-globe"]', 'data-failed');
    out.fly_view = await page.evaluate(() => !!globalThis.__sxWorld_fly);
    if (frames) {
      await page.mouse.move(0, 0);
      await page.waitForTimeout(10_000);
      // The comparison means nothing unless blurred surfaces are on screen.
      out.blurred_surfaces = await page.evaluate(
        () =>
          [...document.querySelectorAll('body *')].filter((e) => {
            const f = getComputedStyle(e).backdropFilter;
            const r = e.getBoundingClientRect();
            return f && f !== 'none' && r.width > 0 && r.height > 0 && e.checkVisibility();
          }).length,
      );
      out.blur_on = await sample(page, seconds);
      const off = await page.addStyleTag({
        content:
          '*,*::before,*::after{backdrop-filter:none!important;-webkit-backdrop-filter:none!important}',
      });
      await page.waitForTimeout(2000);
      out.blur_off = await sample(page, seconds);
      await off.evaluate((n) => n.remove());
      await page.waitForTimeout(2000);
      out.blur_on_again = await sample(page, seconds);
      // Both world engines: Explore opens the close-up (fly) view beside the globe (R12 #43).
      await off.dispose();
      const t1 = Date.now();
      await page.click('button[title^="Explore"]');
      await wait(() => globalThis.__sxWorld_fly?.spinup === 0);
      out.fly_formed_s = +((Date.now() - t1) / 1000).toFixed(2);
      await page.mouse.move(0, 0);
      await page.waitForTimeout(10_000);
      out.globe_and_fly = await sample(page, seconds);
      out.fly_gpu_ms = await page.evaluate(() => globalThis.__sxWorld_fly.gpuMs?.() ?? null);
    }
    out.errors = errors;
    return out;
  } finally {
    await ctx.close();
  }
}

const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'sx-forming-'));

const probeDir = tmp();
const probe = await open(probeDir, false);
const p = await probe.newPage();
const gpu = await p.evaluate(() => {
  const gl = document.createElement('canvas').getContext('webgl2');
  const dbg = gl?.getExtension('WEBGL_debug_renderer_info');
  return {
    renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : null,
    timerQuery: !!gl?.getExtension('EXT_disjoint_timer_query_webgl2'),
    userAgent: navigator.userAgent,
    dpr: devicePixelRatio,
  };
});
console.log(JSON.stringify({ angle, ...gpu }));
await probe.close();
fs.rmSync(probeDir, { recursive: true, force: true });
if (!gpu.renderer || /swiftshader|llvmpipe/i.test(gpu.renderer)) {
  console.error('not a real GPU: nothing measured');
  process.exit(1);
}

for (let i = 0; i < runs; i++) {
  const dir = tmp();
  console.log(
    JSON.stringify({
      kind: 'cold',
      i,
      load: +os.loadavg()[0].toFixed(2),
      ...(await run(dir, true, false)),
    }),
  );
  fs.rmSync(dir, { recursive: true, force: true });
}
const warm = tmp();
await run(warm, false, false);
for (let i = 0; i < runs; i++)
  console.log(
    JSON.stringify({
      kind: 'warm',
      i,
      load: +os.loadavg()[0].toFixed(2),
      ...(await run(warm, false, true)),
    }),
  );
fs.rmSync(warm, { recursive: true, force: true });
