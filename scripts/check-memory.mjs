#!/usr/bin/env node
// Checks each local agent memory and the main session's auto memory against the budget in
// docs/agent-memory.md (issue #241). Run it from the main checkout or any worktree:
//   npm run check:memory    or    sh scripts/check-memory.sh    or    scripts/check-memory.ps1
// Exit codes: 0 all within budget (also when no memory exists yet), 1 something over budget or
// a likely secret, 2 the check cannot run (not a git checkout, unknown option).

import {
  BUDGET,
  BUDGET_DOC,
  NotARepoError,
  collect,
  failing,
  instructionMessage,
  overBudget,
  overBudgetMessage,
  secretMessage,
  WORKTREE_HINT,
} from './lib/agent-memory.mjs';

const HELP = `Usage: node scripts/check-memory.mjs [--help]

Reports the size of each local agent memory (.claude/agent-memory-local/<agent>/MEMORY.md)
and of the main session's auto memory, and marks those over the budget in ${BUDGET_DOC}.
Exit codes: 0 within budget, 1 over budget or a likely secret, 2 cannot run.
`;

function row(status, entry) {
  const size = entry.size;
  const lines = String(size.lines).padStart(5);
  const bytes = String(size.bytes).padStart(6);
  const why = entry.over.length ? ` (${entry.over.join(', ')})` : '';
  const copy = entry.worktree ? ` [${WORKTREE_HINT}]` : '';
  return `${status.padEnd(5)}${lines} lines ${bytes} bytes  ${entry.label}${why}${copy}  ${entry.path}`;
}

function main(argv) {
  for (const arg of argv) {
    if (arg === '--help' || arg === '-h') {
      process.stdout.write(HELP);
      return 0;
    }
    process.stderr.write(`check-memory: unknown option ${arg} (try --help).\n`);
    return 2;
  }

  let result;
  try {
    result = collect({ cwd: process.cwd() });
  } catch (err) {
    if (!(err instanceof NotARepoError)) throw err;
    process.stderr.write(`check-memory: ${err.message}.\n`);
    return 2;
  }

  const out = [];
  out.push(`Local memory check. Budget per MEMORY.md: ${BUDGET.maxLines} lines, ${BUDGET.maxBytes} bytes (${BUDGET_DOC}).`);
  for (const entry of result.entries) {
    if (entry.size) out.push(row(entry.over.length ? 'OVER' : 'OK', entry));
    else out.push(`-     not found          ${entry.label}  ${entry.path}`);
    for (const h of entry.secrets) out.push(`SECRET  possible secret in ${entry.label} ${h.file} line ${h.line}`);
    for (const h of entry.instructions) out.push(`CHECK   instruction-like text in ${entry.label} ${h.file} line ${h.line}`);
  }
  for (const m of result.missing) out.push(`-     not found          ${m.label}  ${m.path}`);
  for (const note of result.notes) out.push(`Note: ${note}`);
  for (const warning of result.warnings) out.push(`Warning: ${warning}`);

  const over = overBudget(result);
  const secrets = secretMessage(result);
  const instructions = instructionMessage(result);
  if (instructions) out.push(`Warning: ${instructions}`);
  if (over.length) {
    out.push(`Result: ${over.length} over budget. ${overBudgetMessage(over.map((e) => e.label))}`);
  }
  if (secrets) out.push(`Result: ${secrets}`);
  if (!failing(result)) out.push('Result: all within budget.');
  process.stdout.write(`${out.join('\n')}\n`);
  return failing(result) ? 1 : 0;
}

try {
  process.exitCode = main(process.argv.slice(2));
} catch (err) {
  process.stderr.write(`check-memory: cannot run: ${err instanceof Error ? err.message : String(err)}\n`);
  process.exitCode = 2;
}
