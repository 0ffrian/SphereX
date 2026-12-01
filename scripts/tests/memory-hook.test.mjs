// Tests for the SessionStart hook .claude/hooks/memory-budget.mjs (issue #241).
// It names what is over budget, is silent otherwise, and always exits 0.

import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';

import { BUDGET, slugify } from '../lib/agent-memory.mjs';
import { HOOK, agentMemory, childEnv, fakeHome, mainPathOf, tempDir, tempRepo, textOf, writeFile } from './helpers.mjs';

const over = () => textOf(BUDGET.maxLines + 1, 2 * (BUDGET.maxLines + 1));

function setup() {
  const repo = tempRepo();
  const fake = fakeHome();
  const mainMemory = path.join(fake.configDir, 'projects', slugify(mainPathOf(repo)), 'memory', 'MEMORY.md');
  return { repo, env: childEnv(fake), mainMemory };
}

function hook(input, { cwd, env }) {
  const r = spawnSync(process.execPath, [HOOK], { cwd, env, input, encoding: 'utf8', windowsHide: true, timeout: 15000 });
  if (r.error) throw r.error;
  assert.equal(r.status, 0, r.stderr);
  return r.stdout;
}

const startInput = (cwd) => JSON.stringify({ hook_event_name: 'SessionStart', source: 'startup', cwd });

test('silent when everything is within budget', () => {
  const s = setup();
  writeFile(agentMemory(s.repo, 'python-pro'), 'a\n');
  writeFile(s.mainMemory, 'b\n');
  assert.equal(hook(startInput(s.repo), { cwd: s.repo, env: s.env }), '');
});

test('names every memory that is over budget, in one JSON object', () => {
  const s = setup();
  writeFile(agentMemory(s.repo, 'python-pro'), over());
  writeFile(s.mainMemory, over());
  const out = hook(startInput(s.repo), { cwd: tempDir('elsewhere'), env: s.env });
  assert.equal(out.trim().split('\n').length, 1);
  const msg =
    'Local memory over budget: agent python-pro, main auto memory. Between tasks, run the memory-compact skill.';
  assert.deepEqual(JSON.parse(out), {
    systemMessage: msg,
    hookSpecificOutput: { hookEventName: 'SessionStart', additionalContext: msg },
  });
});

test('names a likely secret by line, never its value', () => {
  const s = setup();
  writeFile(agentMemory(s.repo, 'python-pro'), 'x\nkey sk-LEAKEDVALUE0123456789abc\n');
  const out = JSON.parse(hook(startInput(s.repo), { cwd: s.repo, env: s.env }));
  assert.equal(out.systemMessage, 'Local memory: possible secret in agent python-pro MEMORY.md line 2; remove it.');
  assert.ok(!JSON.stringify(out).includes('LEAKEDVALUE'));
});

test('silent with no memory folder', () => {
  const s = setup();
  assert.equal(hook(startInput(s.repo), { cwd: s.repo, env: s.env }), '');
});

test('silent when MEMORY.md is a folder', () => {
  const s = setup();
  fs.mkdirSync(agentMemory(s.repo, 'python-pro'), { recursive: true });
  fs.mkdirSync(s.mainMemory, { recursive: true });
  assert.equal(hook(startInput(s.repo), { cwd: s.repo, env: s.env }), '');
});

test('silent on bad input and outside a git checkout', () => {
  const s = setup();
  const plain = tempDir('plain');
  for (const input of ['not json', '', '[]', 'null', JSON.stringify({ cwd: 42 }), startInput(path.join(plain, 'nope'))]) {
    assert.equal(hook(input, { cwd: plain, env: s.env }), '', `input ${JSON.stringify(input)}`);
  }
  assert.equal(hook(startInput(plain), { cwd: plain, env: s.env }), '');
});

test('bad input falls back to the process folder', () => {
  const s = setup();
  writeFile(agentMemory(s.repo, 'python-pro'), over());
  const out = JSON.parse(hook('not json', { cwd: s.repo, env: s.env }));
  assert.match(out.systemMessage, /^Local memory over budget: agent python-pro\./);
});

test('does not hang when stdin never closes', async () => {
  const s = setup();
  const child = spawn(process.execPath, [HOOK], { cwd: s.repo, env: s.env, stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
  const code = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      child.kill();
      reject(new Error('hook still running after 10 s'));
    }, 10000);
    child.on('exit', (c) => {
      clearTimeout(timer);
      resolve(c);
    });
  });
  assert.equal(code, 0);
});
