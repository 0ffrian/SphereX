// Shared helpers for the tooling tests (node:test, no dependencies). Every test works in fresh
// temp folders with its own Claude config folder, so no real memory is ever read.

import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
export const CHECK_MJS = path.join(REPO, 'scripts', 'check-memory.mjs');
export const CHECK_SH = path.join(REPO, 'scripts', 'check-memory.sh');
export const CHECK_PS1 = path.join(REPO, 'scripts', 'check-memory.ps1');
export const HOOK = path.join(REPO, '.claude', 'hooks', 'memory-budget.mjs');

// No inherited GIT_* variable (GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE, ...) may point a test's git,
// or the library's git under test, at the real repo. Runs before any test does.
for (const key of Object.keys(process.env)) {
  if (key.startsWith('GIT_')) delete process.env[key];
}

const ROOT = fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), 'sx-mem-')));
process.on('exit', () => fs.rmSync(ROOT, { recursive: true, force: true }));
const EMPTY_GIT_CONFIG = path.join(ROOT, 'empty-gitconfig');
fs.writeFileSync(EMPTY_GIT_CONFIG, '');
// In-process git (the library under test, the consistency checks) gets no user or system config either.
process.env.GIT_CONFIG_GLOBAL = EMPTY_GIT_CONFIG;
process.env.GIT_CONFIG_NOSYSTEM = '1';

let counter = 0;

/** A new empty folder (real path, so 8.3 short names never show up). */
export function tempDir(name = 'd') {
  counter += 1;
  const dir = path.join(ROOT, `${name}-${counter}`);
  fs.mkdirSync(dir, { recursive: true });
  return fs.realpathSync.native(dir);
}

/** process.env without any GIT_* variable, plus only the ones the tests set. */
export function gitEnv(base = process.env) {
  const env = { ...base };
  for (const key of Object.keys(env)) {
    if (key.startsWith('GIT_')) delete env[key];
  }
  env.GIT_CEILING_DIRECTORIES = ROOT;
  env.GIT_CONFIG_GLOBAL = EMPTY_GIT_CONFIG;
  env.GIT_CONFIG_NOSYSTEM = '1';
  return env;
}

/** Git with a fixed identity and none of the user's or system config. */
export function git(cwd, ...args) {
  return execFileSync(
    'git',
    [
      '-c', 'user.name=sx-test',
      '-c', 'user.email=sx-test@example.invalid',
      '-c', 'commit.gpgsign=false',
      '-c', 'init.defaultBranch=main',
      '-c', 'core.hooksPath=',
      ...args,
    ],
    {
      cwd,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
      env: gitEnv(),
      windowsHide: true,
    },
  );
}

/** A temp git repo with one empty commit. */
export function tempRepo(name = 'repo') {
  const dir = tempDir(name);
  git(dir, 'init', '-q');
  git(dir, 'commit', '-q', '--allow-empty', '-m', 'init');
  return dir;
}

/** The main checkout path the way git reports it (parent of the git common dir). */
export function mainPathOf(repo) {
  const common = git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir').trim();
  return path.resolve(path.dirname(common));
}

/** A fake home with its own Claude config folder. */
export function fakeHome() {
  const home = tempDir('home');
  const configDir = path.join(home, '.claude');
  fs.mkdirSync(configDir);
  return { home, configDir };
}

/** Process env for a child: fake home and config, auto memory on, git kept inside the temp root. */
export function childEnv({ home, configDir }) {
  const env = gitEnv();
  delete env.CLAUDE_CODE_DISABLE_AUTO_MEMORY;
  env.CLAUDE_CONFIG_DIR = configDir;
  env.HOME = home;
  env.USERPROFILE = home;
  return env;
}

/** Text with exactly `lines` LF-terminated lines and exactly `bytes` bytes (needs bytes >= 2 * lines). */
export function textOf(lines, bytes) {
  if (bytes < 2 * lines) throw new Error('each line needs at least one character and a newline');
  const width = Math.floor(bytes / lines) - 1;
  const extra = bytes - lines * (width + 1);
  const rows = [];
  for (let i = 0; i < lines; i += 1) rows.push('x'.repeat(width + (i === 0 ? extra : 0)));
  const text = `${rows.join('\n')}\n`;
  if (Buffer.byteLength(text) !== bytes) throw new Error('textOf miscounted');
  return text;
}

export function writeFile(file, text) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text);
}

export function agentMemory(root, agent) {
  return path.join(root, '.claude', 'agent-memory-local', agent, 'MEMORY.md');
}

function spawnResult(r) {
  if (r.error) throw r.error;
  return { status: r.status, stdout: r.stdout, stderr: r.stderr };
}

function works(cmd, args) {
  try {
    const r = spawnSync(cmd, args, { encoding: 'utf8', windowsHide: true, timeout: 30000 });
    return !r.error && r.status === 0;
  } catch {
    return false;
  }
}

/** Git Bash on Windows, found from git's own install (never the System32 WSL bash). */
function gitBash() {
  let exec;
  try {
    exec = execFileSync('git', ['--exec-path'], { encoding: 'utf8', windowsHide: true }).trim();
  } catch {
    return null;
  }
  for (const rel of ['../../../bin/bash.exe', '../../../usr/bin/bash.exe']) {
    const candidate = path.resolve(exec, rel);
    if (fs.existsSync(candidate)) return candidate;
  }
  return null;
}

function shellRunner() {
  const shell = process.platform === 'win32' ? gitBash() : 'sh';
  if (!shell) return { name: 'sh', skip: 'Git Bash not found next to git' };
  if (!works(shell, ['-c', 'exit 0'])) return { name: 'sh', skip: `${shell} does not run` };
  const script = CHECK_SH.replace(/\\/g, '/');
  return {
    name: 'sh',
    run: (args, opts) =>
      spawnResult(spawnSync(shell, [script, ...args], { ...opts, encoding: 'utf8', windowsHide: true })),
  };
}

function powershellRunner() {
  const names = process.platform === 'win32' ? ['pwsh', 'powershell'] : ['pwsh'];
  for (const name of names) {
    if (!works(name, ['-NoProfile', '-Command', 'exit 0'])) continue;
    return {
      name: `ps1 (${name})`,
      run: (args, opts) =>
        spawnResult(
          spawnSync(name, ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', CHECK_PS1, ...args], {
            ...opts,
            encoding: 'utf8',
            windowsHide: true,
          }),
        ),
    };
  }
  return { name: 'ps1', skip: 'neither pwsh nor powershell found' };
}

let cachedRunners = null;

/** The three entry points of the check. A runner that can't start here has `skip` set instead of `run`. */
export function runners() {
  cachedRunners ??= [
    {
      name: 'mjs',
      run: (args, opts) =>
        spawnResult(spawnSync(process.execPath, [CHECK_MJS, ...args], { ...opts, encoding: 'utf8', windowsHide: true })),
    },
    shellRunner(),
    powershellRunner(),
  ];
  return cachedRunners;
}
