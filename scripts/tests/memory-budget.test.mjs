// Consistency checks for the local agent memory setup (issue #241, docs/agent-memory.md):
// the budget is written once, the agent list, reviewer independence, CI and hook wiring.

import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';

import { BUDGET, BUDGET_DOC, BUDGET_SENTENCE } from '../lib/agent-memory.mjs';
import { REPO, git, tempRepo, writeFile } from './helpers.mjs';

const read = (rel) => fs.readFileSync(path.join(REPO, rel), 'utf8').replace(/\r\n/g, '\n');
const exists = (rel) => fs.existsSync(path.join(REPO, rel));

const IMPLEMENTERS = [
  'auto-implementer',
  'backend-developer',
  'data-engineer',
  'fastapi-developer',
  'frontend-developer',
  'game-developer',
  'python-pro',
  'react-specialist',
  'typescript-pro',
];
const REVIEWERS = [
  'code-reviewer',
  'pr-reviewer',
  'design-reviewer',
  'accessibility-tester',
  'qa-expert',
  'security-auditor',
  'ux-microcopy-reviewer',
  'architect-reviewer',
  'spec-keeper',
  // Memory-free for now: also a reviewer in /sx-design-review (docs/agent-memory.md).
  'sound-engineer',
];

// Skills that launch reviewers of an implementer's work. spec-keeper is left out on purpose: it
// edits docs (sx-spec-sync, sx-verify) and never judges an implementer's diff.
const REVIEWER_SKILLS = ['sx-code-review', 'sx-pr-review', 'sx-design-review', 'sx-implement', 'sx-ticket-run'];
const INDEPENDENCE = "Never pass an implementer's memory";

const TEST_FILES = ['agent-memory-lib.test.mjs', 'check-memory.test.mjs', 'memory-budget.test.mjs', 'memory-hook.test.mjs'];

// A number followed by a size unit. In memory-tooling files only the budget sentence and the one
// Claude Code limit line may carry one, so the budget can't drift into a second copy.
const NUMBER_UNIT = /\d[\d,]*\s*(?:lines?\b|bytes?\b|KB\b|-line\b)/i;
const CLAUDE_CODE_LIMIT = 'Claude Code itself loads the first 200 lines or 25KB of a `MEMORY.md`.';

function numberHits(text) {
  return text
    .split('\n')
    .map((line, i) => ({ line, n: i + 1 }))
    .filter(({ line }) => NUMBER_UNIT.test(line) && !BUDGET_SENTENCE.test(line) && line.trim() !== CLAUDE_CODE_LIMIT);
}

// The BUDGET values themselves, in any form (6144 or 6,144), not part of a longer number.
function literalPattern(n) {
  const forms = new Set([String(n), n.toLocaleString('en-US')]);
  return new RegExp(`(?<![\\d.,])(?:${[...forms].join('|')})(?!\\d|[.,]\\d)`);
}
const BUDGET_LITERALS = [literalPattern(BUDGET.maxLines), literalPattern(BUDGET.maxBytes)];
const LIB_BUDGET_LINE = /^export const BUDGET = Object\.freeze\(/;

function literalHits(text) {
  return text
    .split('\n')
    .map((line, i) => ({ line, n: i + 1 }))
    .filter(
      ({ line }) =>
        BUDGET_LITERALS.some((re) => re.test(line)) && !BUDGET_SENTENCE.test(line) && !LIB_BUDGET_LINE.test(line),
    );
}

function frontmatter(text) {
  const m = /^---\n([\s\S]*?)\n---\n/.exec(text);
  assert.ok(m, 'no frontmatter');
  return m[1];
}

function agentFiles() {
  return fs
    .readdirSync(path.join(REPO, '.claude', 'agents'))
    .filter((f) => f.endsWith('.md'))
    .map((f) => ({ name: f.slice(0, -3), text: read(`.claude/agents/${f}`) }));
}

function memoryBlock(text) {
  const i = text.indexOf('\n## Memory\n');
  return i < 0 ? null : text.slice(i + 1).replace(/\s+$/, '');
}

function section(text, heading) {
  const start = text.indexOf(`\n${heading}\n`);
  assert.ok(start >= 0, `no "${heading}" section`);
  const rest = text.slice(start + 1);
  const end = rest.indexOf('\n## ', heading.length);
  return end < 0 ? rest : rest.slice(0, end);
}

function walk(rel) {
  const abs = path.join(REPO, rel);
  if (!fs.existsSync(abs)) return [];
  return fs.readdirSync(abs, { withFileTypes: true }).flatMap((d) => {
    const child = `${rel}/${d.name}`;
    return d.isDirectory() ? walk(child) : [child];
  });
}

test('the budget doc has exactly one budget sentence and it equals BUDGET', () => {
  const doc = read(BUDGET_DOC);
  const all = doc.match(new RegExp(BUDGET_SENTENCE.source, 'gm')) ?? [];
  assert.equal(all.length, 1, 'expected exactly one budget sentence');
  const m = BUDGET_SENTENCE.exec(doc);
  assert.equal(Number(m[1]), BUDGET.maxLines, `doc says ${m[1]} lines, lib says ${BUDGET.maxLines}`);
  assert.equal(Number(m[2].replace(/,/g, '')), BUDGET.maxBytes, `doc says ${m[2]} bytes, lib says ${BUDGET.maxBytes}`);
  assert.ok(!CLAUDE_CODE_LIMIT.toLowerCase().includes('budget'));
  assert.ok(doc.includes(CLAUDE_CODE_LIMIT));
});

test('the number scan ignores only the budget sentence and the Claude Code limit line', () => {
  const sentence = BUDGET_SENTENCE.exec(read(BUDGET_DOC))[0];
  const hits = numberHits([sentence, CLAUDE_CODE_LIMIT, 'Keep it under 80 lines.', 'a 61-line file', 'max 9,000 bytes'].join('\n'));
  assert.deepEqual(hits.map((h) => h.n), [3, 4, 5]);
});

test('the literal scan finds the BUDGET values in any form, outside the two allowed lines', () => {
  const sentence = BUDGET_SENTENCE.exec(read(BUDGET_DOC))[0];
  const libLine = read('scripts/lib/agent-memory.mjs').split('\n').find((l) => LIB_BUDGET_LINE.test(l));
  assert.ok(libLine, 'no BUDGET line in the lib');
  const { maxLines, maxBytes } = BUDGET;
  const text = [
    sentence,
    libLine,
    `const MAX = ${maxLines};`,
    `limit ${maxBytes.toLocaleString('en-US')}`,
    `limit ${maxBytes}`,
    `version 1${maxLines}0 and 2.${maxLines} are other numbers`,
  ].join('\n');
  assert.deepEqual(literalHits(text).map((h) => h.n), [3, 4, 5]);
});

test('memory-tooling files repeat no size numbers', () => {
  const files = [
    BUDGET_DOC,
    ...walk('scripts').filter((f) => !f.startsWith('scripts/tests/')),
    ...walk('.claude/hooks'),
    '.claude/skills/memory-compact/SKILL.md',
  ];
  const texts = files.map((f) => ({ f, text: read(f) }));
  for (const name of IMPLEMENTERS) texts.push({ f: `.claude/agents/${name}.md ## Memory`, text: memoryBlock(read(`.claude/agents/${name}.md`)) ?? '' });
  texts.push({ f: 'CLAUDE.md ## Local agent memory', text: section(read('CLAUDE.md'), '## Local agent memory') });
  for (const { f, text } of texts) {
    const hits = numberHits(text);
    assert.deepEqual(hits, [], `${f} repeats a size number:\n${hits.map((h) => `  ${h.n}: ${h.line}`).join('\n')}`);
    const literals = literalHits(text);
    assert.deepEqual(literals, [], `${f} repeats a BUDGET value:\n${literals.map((h) => `  ${h.n}: ${h.line}`).join('\n')}`);
  }
});

test('other docs that mention the memory budget use the same numbers', () => {
  for (const f of ['CLAUDE.md', 'README.md', 'CONTRIBUTING.md']) {
    for (const line of read(f).split('\n')) {
      if (!/budget/i.test(line) || !/memory/i.test(line)) continue;
      for (const [, n, unit] of line.matchAll(/(\d[\d,]*)\s*(lines?|bytes?)\b/gi)) {
        const want = unit.toLowerCase().startsWith('line') ? BUDGET.maxLines : BUDGET.maxBytes;
        assert.equal(Number(n.replace(/,/g, '')), want, `${f}: ${line}`);
      }
    }
  }
});

test('exactly the implementers have memory: local and the same ## Memory block', () => {
  const agents = agentFiles();
  const withKey = agents.filter((a) => /^memory:/m.test(frontmatter(a.text))).map((a) => a.name).sort();
  assert.deepEqual(withKey, IMPLEMENTERS);
  const blocks = new Set();
  for (const a of agents.filter((x) => IMPLEMENTERS.includes(x.name))) {
    assert.match(frontmatter(a.text), /^memory: local$/m, a.name);
    assert.equal(a.text.split('\n## Memory\n').length, 2, `${a.name}: one ## Memory section`);
    blocks.add(memoryBlock(a.text));
  }
  assert.equal(blocks.size, 1, 'the ## Memory blocks differ');
  for (const a of agents.filter((x) => !IMPLEMENTERS.includes(x.name))) {
    assert.equal(memoryBlock(a.text), null, `${a.name} must not have a ## Memory section`);
  }
  for (const r of REVIEWERS) assert.ok(agents.some((a) => a.name === r), `reviewer ${r} not found`);
});

test('every skill that launches reviewers keeps them independent', () => {
  for (const s of REVIEWER_SKILLS) {
    assert.ok(read(`.claude/skills/${s}/SKILL.md`).includes(INDEPENDENCE), `${s} lacks the reviewer-independence paragraph`);
  }
});

test('ci.yml runs the tooling job for the tooling paths and the gate waits for it', () => {
  const ci = read('.github/workflows/ci.yml');
  const m = /echo "tooling=\$\(has '([^']+)'\)"/.exec(ci);
  assert.ok(m, 'no tooling filter in ci.yml');
  const re = new RegExp(m[1]);
  for (const p of [
    'scripts/check-memory.mjs',
    'scripts/tests/helpers.mjs',
    '.claude/hooks/memory-budget.mjs',
    '.claude/agents/python-pro.md',
    '.claude/skills/memory-compact/SKILL.md',
    '.claude/settings.json',
    'docs/agent-memory.md',
    '.gitignore',
    '.gitattributes',
    '.github/workflows/ci.yml',
    'package.json',
    'CLAUDE.md',
    'README.md',
    'CONTRIBUTING.md',
    'frontend/.nvmrc',
  ]) {
    assert.ok(re.test(p), `tooling filter misses ${p}`);
  }
  for (const p of ['frontend/src/x.ts', 'backend/scripts/x.py', 'docs/README.md', 'frontend/package.json']) {
    assert.ok(!re.test(p), `tooling filter should not match ${p}`);
  }
  assert.match(ci, /echo "tooling=true"/, 'the fail-safe branch must run the tooling job');
  assert.match(ci, /needs: \[[^\]]*\btooling\b[^\]]*\]\n\s+if: always\(\)/, 'ci-gate must need tooling');
  assert.match(ci, /- run: ls scripts\/tests\/\*\.test\.mjs\n\s+- run: npm run test:tooling/);
});

test('the four test files exist', () => {
  for (const f of TEST_FILES) assert.ok(exists(`scripts/tests/${f}`), f);
});

test('package.json runs the tooling tests, also from npm run check', () => {
  const { scripts } = JSON.parse(read('package.json'));
  assert.equal(scripts['test:tooling'], 'node --test "scripts/tests/*.test.mjs"');
  assert.equal(scripts['check:memory'], 'node scripts/check-memory.mjs');
  assert.match(scripts.check, /npm run test:tooling/);
});

test('CONTRIBUTING step 5 tells contributors to run the tooling tests', () => {
  assert.match(read('CONTRIBUTING.md'), /^5\. .*npm run test:tooling/m);
});

test('.claude/settings.json runs the hook in exec form at session start', () => {
  const settings = JSON.parse(read('.claude/settings.json'));
  assert.deepEqual(settings.hooks.SessionStart, [
    {
      matcher: 'startup|resume|clear',
      hooks: [
        {
          type: 'command',
          command: 'node',
          args: ['${CLAUDE_PROJECT_DIR}/.claude/hooks/memory-budget.mjs'],
          timeout: 10,
        },
      ],
    },
  ]);
  assert.ok(exists('.claude/hooks/memory-budget.mjs'));
});

test('memory files and CLAUDE.local.md are gitignored', () => {
  for (const p of ['.claude/agent-memory-local/python-pro/MEMORY.md', '.claude/agent-memory-local/x/archive/2026-12-01.md', 'CLAUDE.local.md']) {
    const out = execFileSync('git', ['check-ignore', '--no-index', p], { cwd: REPO, encoding: 'utf8' });
    assert.equal(out.trim(), p);
  }
});

test('a memory write and CLAUDE.local.md leave git status clean (this repo .gitignore)', () => {
  const repo = tempRepo();
  fs.copyFileSync(path.join(REPO, '.gitignore'), path.join(repo, '.gitignore'));
  git(repo, 'add', '.gitignore');
  git(repo, 'commit', '-q', '-m', 'gitignore');
  writeFile(path.join(repo, '.claude', 'agent-memory-local', 'x', 'MEMORY.md'), '2026-12-01: a. Why: b.\n');
  writeFile(path.join(repo, 'CLAUDE.local.md'), 'local\n');
  assert.equal(git(repo, 'status', '--porcelain', '--untracked-files=all'), '');
});

test('check-memory.sh is executable and stored with LF', () => {
  const stage = execFileSync('git', ['ls-files', '-s', 'scripts/check-memory.sh'], { cwd: REPO, encoding: 'utf8' }).trim();
  assert.ok(stage, 'scripts/check-memory.sh is not tracked: git add it and run git update-index --chmod=+x on it');
  assert.match(stage, /^100755 /);
  const eol = execFileSync('git', ['ls-files', '--eol', 'scripts/check-memory.sh'], { cwd: REPO, encoding: 'utf8' });
  assert.match(eol, /^i\/lf\s/);
  assert.match(eol, /eol=lf/);
});
