// Issue #185: fails when the world engine got clearly slower than in a base checkout. A time limit cannot
// do this on CI, where one runner is up to twice as slow as another, so both engines are timed on the same
// machine, in turn, and only their ratio counts.
//
//   node scripts/check-engine-speed.js --base <base checkout>/frontend [--rounds N] [--max-ratio R]
//
// The base needs its own `npm ci`. Both run their fixtures dev server, and each sample is a fresh headless
// Chromium on SwiftShader (no GPU needed) driving the parity hook (?parity=1): `form` is shader compile,
// terrain and the whole spin-up on a virtual clock (a fixed amount of work), `frame` one drawn frame. It
// says nothing about speed on a real GPU, nor about the star and rock engines (see R11.3, forming.js).
// A world over the limit is measured a second time, and fails only if it is over both times.
// This script drives the base too, so a PR that renames a preset below or changes the parity hook fails
// on the base side. Linux and macOS only (it stops each server by its process group).
import { chromium } from '@playwright/test';
import { spawn } from 'node:child_process';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const opt = (name, dflt) => {
  const i = args.indexOf(name);
  return i < 0 ? dflt : args[i + 1];
};
const baseDir = opt('--base', null);
const rounds = Number(opt('--rounds', '3'));
const maxRatio = Number(opt('--max-ratio', '1.5'));
if (!baseDir || !(rounds >= 1) || !(maxRatio > 1)) {
  console.error(
    'usage: node scripts/check-engine-speed.js --base DIR [--rounds N] [--max-ratio R]',
  );
  process.exit(2);
}

// The engine's own presets: a rocky world and a gas giant run different shaders.
const WORLDS = ['earth', 'jup'];
const METRICS = ['form', 'frame'];
const FRAMES = 5;

const sides = {
  base: { dir: resolve(baseDir), port: 5281 },
  head: { dir: fileURLToPath(new URL('..', import.meta.url)), port: 5282 },
};

async function serve(side) {
  // Its own process group, so that stopping it also stops Vite under npm.
  side.server = spawn(
    'npm',
    ['run', 'dev:fixtures', '--', '--port', String(side.port), '--strictPort'],
    { cwd: side.dir, stdio: 'ignore', detached: true },
  );
  side.url = `http://localhost:${side.port}/?parity=1`;
  for (let i = 0; i < 120; i++) {
    if (side.server.exitCode !== null) break;
    if (
      await fetch(side.url).then(
        (r) => r.ok,
        () => false,
      )
    )
      return;
    await new Promise((r) => setTimeout(r, 500));
  }
  throw new Error(`no dev server for ${side.dir} on port ${side.port}`);
}

async function sample(side, world) {
  const browser = await chromium.launch({
    args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader'],
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1200, height: 900 },
      deviceScaleFactor: 1,
    });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(side.url);
    await page.waitForFunction('!!globalThis.__sxEngine', null, { timeout: 120_000 });
    // Timed here: the spin-up replaces the page's performance.now with its virtual clock.
    const t0 = performance.now();
    await page.evaluate(`globalThis.__sxEngine.parity({ kind: 'world', id: '${world}' })`);
    const form = performance.now() - t0;
    // capture(1) draws the world and reads it back, which waits for the drawing to finish.
    const frame = await page.evaluate(`(() => {
      const t = performance.now();
      for (let i = 0; i < ${FRAMES}; i++) globalThis.__sxEngine.capture(1);
      return (performance.now() - t) / ${FRAMES};
    })()`);
    if (errors.length) throw new Error(`${world}: ${errors.join('; ')}`);
    return { form, frame };
  } finally {
    await browser.close();
  }
}

const median = (xs) => {
  const s = [...xs].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

/** One world, `rounds` samples a side. Returns the lines to print and whether a metric is over. */
async function compare(world) {
  const got = { base: [], head: [] };
  for (let i = 0; i < rounds; i++) {
    // Swapped each round, so that neither side always goes first.
    for (const name of i % 2 ? ['head', 'base'] : ['base', 'head'])
      got[name].push(await sampleSide(name, world));
  }
  let over = false;
  const lines = METRICS.map((m) => {
    const base = median(got.base.map((s) => s[m]));
    const head = median(got.head.map((s) => s[m]));
    const ratio = head / base;
    const bad = ratio > maxRatio;
    over ||= bad;
    return `${world.padEnd(6)} ${m.padEnd(6)} base ${base.toFixed(0).padStart(6)} ms  head ${head.toFixed(0).padStart(6)} ms  ratio ${ratio.toFixed(2)}${bad ? '  TOO SLOW' : ''}`;
  });
  return { lines, over };
}

/** `sample`, with an error that says which side failed. */
async function sampleSide(name, world) {
  try {
    return await sample(sides[name], world);
  } catch (err) {
    const hint =
      name === 'base'
        ? ' (was a preset or the parity hook changed in this PR? see the header)'
        : '';
    throw new Error(`the ${name} engine failed on '${world}'${hint}: ${err.message}`, {
      cause: err,
    });
  }
}

let slower = false;
try {
  for (const [name, side] of Object.entries(sides)) {
    await serve(side);
    await sampleSide(name, WORLDS[0]); // Not counted: the dev server transforms modules on first use.
  }
  for (const world of WORLDS) {
    let result = await compare(world);
    console.log(result.lines.join('\n'));
    if (result.over) {
      console.log(`${world}: over the limit, measuring again`);
      result = await compare(world);
      console.log(result.lines.join('\n'));
    }
    slower ||= result.over;
  }
} finally {
  for (const side of Object.values(sides)) {
    if (side.server?.pid && side.server.exitCode === null) process.kill(-side.server.pid);
  }
}
if (slower) {
  console.error(`The world engine is more than ${maxRatio}x slower than in the base.`);
  process.exit(1);
}
