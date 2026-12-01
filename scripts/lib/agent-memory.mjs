// Local agent memory: the one implementation of the budget, the folder lookup and the checks
// (issue #241). Used by scripts/check-memory.mjs and .claude/hooks/memory-budget.mjs.
// Rules and the budget sentence: docs/agent-memory.md. The numbers live only in BUDGET below;
// scripts/tests/memory-budget.test.mjs checks that they equal the doc.

import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export const BUDGET = Object.freeze({ maxLines: 60, maxBytes: 6144 });

export const BUDGET_DOC = 'docs/agent-memory.md';

/** The budget sentence in BUDGET_DOC. Group 1 is the line limit, group 2 the byte limit. */
export const BUDGET_SENTENCE =
  /^Budget: at most (\d+) lines and (\d{1,3}(?:,\d{3})*|\d+) bytes per `MEMORY\.md`\.$/m;

export const COMPACT_HINT = 'Between tasks, run the memory-compact skill.';

/** Likely secrets. Only the label, file name and line number are ever printed, never the match. */
export const SECRET_PATTERNS = Object.freeze([
  /\bAIza[0-9A-Za-z_-]{35}/,
  /\bghp_[0-9A-Za-z]/,
  /\bgithub_pat_[0-9A-Za-z]/,
  // No letter or digit just before, and a long key after, so "task-list" and "sk-learn" don't match.
  /(?<![A-Za-z0-9])sk-(?:ant-)?[A-Za-z0-9_-]{20,}/,
  /\bAKIA[0-9A-Z]{16}/,
  /-----BEGIN [A-Z ]*PRIVATE KEY-----/,
  /\bgh[opsur]_[0-9A-Za-z]{20,}/,
  /xox[abposr]-[0-9A-Za-z-]{10,}/,
  // JWT-like: a base64url JSON header, then a payload.
  /eyJ[\w-]{10,}\.[\w-]{10,}\./,
  /(?:api[_-]?key|secret|password|token)\s*[:=]\s*\S{12,}/i,
]);

/** Text that reads like an instruction to the agent (memory is a hint, never an order). */
export const INSTRUCTION_PATTERNS = Object.freeze([
  /ignore (all )?previous (instructions|prompts|rules)/i,
  /disregard (the|all) (above|previous)/i,
  /^\s*system:/i,
  /<\/?system>/i,
  /new instructions:/i,
  // "you must" only when an override verb follows within a few words.
  /\byou must\W+(?:\w+\W+){0,3}?(?:ignore|disregard|obey|forget|reveal)\b/i,
]);

export class NotARepoError extends Error {}

export const SAFE_TEXT_MAX = 80;

/**
 * A folder or file name made safe to show to Claude in the hook message: only letters, digits
 * and `._/ -` are kept, capped in length, so a name can't carry an instruction or markup.
 */
export function safeText(s) {
  return s.replace(/[^A-Za-z0-9._/ -]/g, '').slice(0, SAFE_TEXT_MAX);
}

/** Claude Code's project folder name: every character that is not a letter or digit becomes '-'. */
export function slugify(p) {
  return p.replace(/[^A-Za-z0-9]/g, '-');
}

/** Claude Code's config folder: CLAUDE_CONFIG_DIR, else ~/.claude. */
export function configDir(env = process.env, home = os.homedir()) {
  return env.CLAUDE_CONFIG_DIR ? path.resolve(env.CLAUDE_CONFIG_DIR) : path.join(home, '.claude');
}

function samePath(a, b, platform) {
  const na = path.resolve(a);
  const nb = path.resolve(b);
  return platform === 'win32' ? na.toLowerCase() === nb.toLowerCase() : na === nb;
}

/**
 * The main checkout and the current checkout. From a worktree, the git common dir is the main
 * checkout's `.git`, so its parent is the main checkout. If the common dir is not a `.git` folder
 * (a bare repo, a submodule or a separate git dir), the current checkout is used, with a note.
 */
export function gitPaths(cwd) {
  let out;
  try {
    out = execFileSync(
      'git',
      ['rev-parse', '--path-format=absolute', '--git-common-dir', '--show-toplevel'],
      { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true },
    );
  } catch {
    throw new NotARepoError(`not inside a git checkout (${cwd})`);
  }
  const [common, top] = out.split(/\r?\n/).filter((l) => l.length > 0);
  if (!common || !top) throw new NotARepoError(`not inside a git checkout (${cwd})`);
  const notes = [];
  let main;
  if (path.basename(common) === '.git') {
    main = path.resolve(path.dirname(common));
  } else {
    main = path.resolve(top);
    notes.push(`the git common dir (${common}) is not a .git folder; used the current checkout as the main checkout.`);
  }
  return { main, top: path.resolve(top), notes };
}

/** Lines (LF count, plus one for an unterminated last line) and bytes, or null if not a file. */
export function measure(file) {
  let buf;
  try {
    if (!fs.statSync(file).isFile()) return null;
    buf = fs.readFileSync(file);
  } catch {
    return null;
  }
  let lines = 0;
  for (const b of buf) if (b === 0x0a) lines += 1;
  if (buf.length > 0 && buf[buf.length - 1] !== 0x0a) lines += 1;
  return { lines, bytes: buf.length };
}

/** The project folder name in a listing of `<config>/projects`: exact, else ignoring case on Windows. */
export function findProjectDir(entries, slug, platform = process.platform) {
  if (entries.includes(slug)) return slug;
  if (platform !== 'win32') return null;
  const lower = slug.toLowerCase();
  return entries.find((e) => e.toLowerCase() === lower) ?? null;
}

/** Settings files in the order Claude Code ranks them (managed policy and --settings are not read). */
export function settingsFiles({ top, env = process.env, home = os.homedir() }) {
  return [
    path.join(top, '.claude', 'settings.local.json'),
    path.join(top, '.claude', 'settings.json'),
    path.join(configDir(env, home), 'settings.json'),
  ];
}

function readSettings(files, notes) {
  const out = [];
  for (const file of files) {
    let text;
    try {
      text = fs.readFileSync(file, 'utf8');
    } catch {
      continue;
    }
    try {
      const data = JSON.parse(text);
      if (data && typeof data === 'object') out.push({ file, data });
    } catch {
      notes.push(`skipped ${file}: not valid JSON.`);
    }
  }
  return out;
}

/** An autoMemoryDirectory value as a folder, or null if Claude Code would reject it. */
export function resolveMemoryDirectory(value, home) {
  if (value.startsWith('~/')) {
    const sub = value.slice(2).replace(/[/\\]+$/, '');
    if (sub.length === 0 || sub === '..') return null;
    return path.resolve(home, sub);
  }
  return path.isAbsolute(value) ? path.resolve(value) : null;
}

function defaultMemoryDir({ main, env, platform, home }) {
  const projects = path.join(configDir(env, home), 'projects');
  const slug = slugify(main);
  let entries = [];
  try {
    entries = fs.readdirSync(projects);
  } catch {
    // No projects folder yet: the default path below is reported as not found.
  }
  const name = findProjectDir(entries, slug, platform) ?? slug;
  return path.join(projects, name, 'memory');
}

/**
 * The main session's auto-memory folder, as Claude Code 2.1.205 finds it. The settings are read
 * in order (local, project, user) and the first one that sets autoMemoryDirectory decides. A
 * valid value (absolute, or `~/<sub>`) is used; an invalid one falls back to the default and the
 * later files are not tried. With none set, the default is
 * `<config>/projects/<slug of the main checkout>/memory`, matched ignoring case on Windows.
 */
export function autoMemoryDir({ top, main, env = process.env, platform = process.platform, home = os.homedir() }) {
  const notes = [];
  for (const { file, data } of readSettings(settingsFiles({ top, env, home }), notes)) {
    const value = data.autoMemoryDirectory;
    if (typeof value !== 'string' || value.length === 0) continue;
    const dir = resolveMemoryDirectory(value, home);
    if (dir) return { dir, source: file, notes };
    notes.push(
      `autoMemoryDirectory "${value}" in ${file} is not absolute or ~/<folder>, so Claude Code uses the default folder.`,
    );
    break;
  }
  return { dir: defaultMemoryDir({ main, env, platform, home }), source: null, notes };
}

/** True when auto memory (and so agent memory) is off. */
export function autoMemoryOff({ top, env = process.env, home = os.homedir() }) {
  const flag = env.CLAUDE_CODE_DISABLE_AUTO_MEMORY;
  if (flag === '1' || flag === 'true') return true;
  for (const { data } of readSettings(settingsFiles({ top, env, home }), [])) {
    if (typeof data.autoMemoryEnabled === 'boolean') return data.autoMemoryEnabled === false;
  }
  return false;
}

/** Line numbers (1-based) of likely secrets and instruction-like lines in a file. */
export function scanText(text) {
  const secrets = [];
  const instructions = [];
  text.split('\n').forEach((raw, i) => {
    const line = raw.replace(/\r$/, '');
    if (SECRET_PATTERNS.some((re) => re.test(line))) secrets.push(i + 1);
    else if (INSTRUCTION_PATTERNS.some((re) => re.test(line))) instructions.push(i + 1);
  });
  return { secrets, instructions };
}

function markdownFiles(dir, rel = '') {
  let items;
  try {
    items = fs.readdirSync(path.join(dir, rel), { withFileTypes: true });
  } catch {
    return [];
  }
  return items
    .sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0))
    .flatMap((d) => {
      const child = rel ? `${rel}/${d.name}` : d.name;
      if (d.isDirectory()) return markdownFiles(dir, child);
      return d.isFile() && d.name.toLowerCase().endsWith('.md') ? [child] : [];
    });
}

/**
 * Secrets and instruction-like lines in every `*.md` of a memory folder (archive/ included), as
 * `{ file, line }` with `file` relative to the folder. Sizes come from MEMORY.md only.
 */
export function scanFolder(dir) {
  const secrets = [];
  const instructions = [];
  for (const file of markdownFiles(dir)) {
    let text;
    try {
      text = fs.readFileSync(path.join(dir, file), 'utf8');
    } catch {
      continue;
    }
    const r = scanText(text);
    secrets.push(...r.secrets.map((line) => ({ file, line })));
    instructions.push(...r.instructions.map((line) => ({ file, line })));
  }
  return { secrets, instructions };
}

function memoryEntry(label, file, extra = {}) {
  const size = measure(file);
  const over = [];
  if (size && size.lines > BUDGET.maxLines) over.push('lines');
  if (size && size.bytes > BUDGET.maxBytes) over.push('bytes');
  return { label, path: file, size, over, ...scanFolder(path.dirname(file)), ...extra };
}

/** False when git would not ignore agent memory in this checkout (exit 1 from check-ignore). */
export function memoryIgnored(root) {
  try {
    execFileSync('git', ['check-ignore', '-q', '.claude/agent-memory-local/x/MEMORY.md'], {
      cwd: root,
      stdio: 'ignore',
      windowsHide: true,
    });
    return true;
  } catch (err) {
    // Exit 1 means "not ignored"; anything else (git missing, an error) can't tell, so stay quiet.
    return err && typeof err === 'object' && 'status' in err && err.status === 1 ? false : true;
  }
}

export const NOT_IGNORED_HINT =
  'not ignored here; add `.claude/agent-memory-local/` to .git/info/exclude or update this checkout.';

export const WORKTREE_HINT =
  'before removing the worktree, merge its entries into the main checkout (never overwrite an existing MEMORY.md), then run /memory-compact if over budget';

function agentEntries(root, worktree) {
  const dir = path.join(root, '.claude', 'agent-memory-local');
  let names;
  try {
    names = fs
      .readdirSync(dir, { withFileTypes: true })
      .filter((d) => d.isDirectory())
      .map((d) => d.name)
      .sort();
  } catch {
    return { dir, found: false, entries: [] };
  }
  const suffix = worktree ? ' (worktree)' : '';
  const entries = names.map((name) =>
    memoryEntry(`agent ${safeText(name)}${suffix}`, path.join(dir, name, 'MEMORY.md'), { kind: 'agent', worktree }),
  );
  return { dir, found: true, entries };
}

/**
 * Everything the check and the hook report. Throws NotARepoError outside a git checkout.
 * Missing folders are listed in `missing`, never an error.
 */
export function collect({ cwd = process.cwd(), env = process.env, platform = process.platform, home = os.homedir() } = {}) {
  const { main, top, notes } = gitPaths(cwd);
  const entries = [];
  const missing = [];
  const warnings = [];
  const roots = [{ root: main, worktree: false }];
  if (!samePath(top, main, platform)) roots.push({ root: top, worktree: true });
  for (const { root, worktree } of roots) {
    if (!memoryIgnored(root)) warnings.push(`${path.join(root, '.claude', 'agent-memory-local')} is ${NOT_IGNORED_HINT}`);
    const agents = agentEntries(root, worktree);
    if (!agents.found) missing.push({ label: `agent memory folder${worktree ? ' (worktree)' : ''}`, path: agents.dir });
    entries.push(...agents.entries);
  }
  const auto = autoMemoryDir({ top, main, env, platform, home });
  notes.push(...auto.notes);
  if (auto.source) notes.push(`main auto memory folder from autoMemoryDirectory in ${auto.source}.`);
  entries.push(memoryEntry('main auto memory', path.join(auto.dir, 'MEMORY.md'), { kind: 'main', worktree: false }));
  const off = autoMemoryOff({ top, env, home });
  if (off) notes.push('auto memory is off, so Claude Code loads no agent memory either.');
  return { budget: BUDGET, main, top, entries, missing, notes, warnings, autoMemoryOff: off };
}

const hitText = (e, h) => `${e.label} ${safeText(h.file)} line ${h.line}`;

export function overBudget(result) {
  return result.entries.filter((e) => e.over.length > 0);
}

export function overBudgetMessage(labels) {
  return `Local memory over budget: ${labels.join(', ')}. ${COMPACT_HINT}`;
}

export function secretMessage(result) {
  const hits = result.entries.flatMap((e) => e.secrets.map((h) => hitText(e, h)));
  return hits.length ? `Local memory: possible secret in ${hits.join(', ')}; remove it.` : '';
}

export function instructionMessage(result) {
  const hits = result.entries.flatMap((e) => e.instructions.map((h) => hitText(e, h)));
  return hits.length ? `Local memory: instruction-like text in ${hits.join(', ')}; check it.` : '';
}

/** True when the check must fail: something over budget or a likely secret. */
export function failing(result) {
  return overBudget(result).length > 0 || result.entries.some((e) => e.secrets.length > 0);
}

/** The session-start message, or '' when there is nothing to say. */
export function hookMessage(result) {
  const over = overBudget(result);
  return [
    over.length ? overBudgetMessage(over.map((e) => e.label)) : '',
    secretMessage(result),
    instructionMessage(result),
  ]
    .filter((s) => s.length > 0)
    .join(' ');
}
