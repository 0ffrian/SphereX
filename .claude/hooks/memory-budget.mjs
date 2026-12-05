#!/usr/bin/env node
// SessionStart hook (issue #241, docs/agent-memory.md). Says so only when a local memory is over
// budget or holds a likely secret or instruction-like text; silent otherwise. It never blocks a
// session: every error is swallowed and the exit code is always 0.

import fs from 'node:fs';

const STDIN_TIMEOUT_MS = 2000;

function readStdin() {
  return new Promise((resolve) => {
    if (process.stdin.isTTY) {
      resolve('');
      return;
    }
    let data = '';
    const done = () => {
      clearTimeout(timer);
      process.stdin.removeAllListeners();
      process.stdin.pause();
      resolve(data);
    };
    const timer = setTimeout(done, STDIN_TIMEOUT_MS);
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', (chunk) => {
      data += chunk;
    });
    process.stdin.on('end', done);
    process.stdin.on('error', done);
  });
}

function startDir(raw) {
  try {
    const input = JSON.parse(raw);
    if (input && typeof input.cwd === 'string' && fs.statSync(input.cwd).isDirectory()) return input.cwd;
  } catch {
    // Bad or empty input: fall back to the process folder.
  }
  return process.cwd();
}

async function run() {
  try {
    const raw = await readStdin();
    const lib = await import(new URL('../../scripts/lib/agent-memory.mjs', import.meta.url).href);
    const message = lib.hookMessage(lib.collect({ cwd: startDir(raw) }));
    if (!message) return '';
    return `${JSON.stringify({
      systemMessage: message,
      hookSpecificOutput: { hookEventName: 'SessionStart', additionalContext: message },
    })}\n`;
  } catch {
    return '';
  }
}

run().then(
  (out) => {
    if (out) process.stdout.write(out, () => process.exit(0));
    else process.exit(0);
  },
  () => process.exit(0),
);
