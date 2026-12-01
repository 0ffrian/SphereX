# Local agent memory

> **Tooling, not a spec** (issue #241). It covers how Claude Code agents in this repo keep lessons between tasks. It sets no product behaviour. **Read with:** [CLAUDE.md](../CLAUDE.md) ("Local agent memory"), the skill [memory-compact](../.claude/skills/memory-compact/SKILL.md).

Implementer agents start every task knowing nothing about the repo, so reviews keep finding the same kinds of issue. Claude Code's subagent memory (`memory: local`) lets them carry lessons forward. It has three risks: it grows (it is loaded into every run), it can leak (secrets, personal data, untrusted text), and it can bias reviewers. So it comes with a budget, a check, a session-start hook and a compaction skill, and only implementers get it.

## Which agents

| Agents | Memory |
|---|---|
| `auto-implementer`, `backend-developer`, `frontend-developer`, `fastapi-developer`, `python-pro`, `typescript-pro`, `react-specialist`, `game-developer`, `data-engineer` | `memory: local` and a `## Memory` section at the end of the agent file (the same text in each) |
| Reviewers: `code-reviewer`, `pr-reviewer`, `design-reviewer`, `accessibility-tester`, `qa-expert`, `security-auditor`, `ux-microcopy-reviewer`, `architect-reviewer`, `spec-keeper` | none |
| `sound-engineer` | none for now: it is an implementer in `/sx-implement` but a reviewer in `/sx-design-review`, and memory can't be switched off for one call. Giving it memory is a one-line change if the lead decides so. |
| Every other agent | none |

`scripts/tests/memory-budget.test.mjs` pins this list: an agent file with a `memory:` key that is not in the first row fails the test.

Start a fresh session after editing an agent file.

## Where it lives

- **Agent memory:** `.claude/agent-memory-local/<agent>/MEMORY.md` in the checkout the session started in. It is gitignored and never committed, and nor is `CLAUDE.local.md`.
- **Main auto memory:** `~/.claude/projects/<slug>/memory/MEMORY.md` (`CLAUDE_CONFIG_DIR` replaces `~/.claude`), unless `autoMemoryDirectory` is set. The slug is the main checkout's absolute path with every character that is not a letter or digit replaced by `-`. The main checkout is the parent of `git rev-parse --path-format=absolute --git-common-dir`, so a worktree finds it too, and every worktree shares one main auto memory. On Windows the folder name is matched ignoring case (`D--Projects-SphereX` and `d--Projects-SphereX` are the same folder).
- **`autoMemoryDirectory`:** Claude Code 2.1.205 reads it from managed policy, `--settings`, `.claude/settings.local.json`, `.claude/settings.json`, then the user `settings.json`, and the first file that sets it decides. The check reads the last three in that order. A valid value is absolute or `~/<folder>` (not a bare `~`, `~/` or `~/..`). An invalid value is not skipped: Claude Code then uses the default folder above and tries no later file, and the check does the same, with a note.

Claude Code itself loads the first 200 lines or 25KB of a `MEMORY.md`.

Our limit below is smaller, to keep every run cheap.

**Team impact.** The hook also checks each person's main auto memory against the same budget, which is much smaller than what Claude Code loads, so a large main memory gets the warning at every session start until it is compacted (`/memory-compact main`).

## Budget

Budget: at most 60 lines and 6,144 bytes per `MEMORY.md`.

A line is a line feed (plus one for a last line with none); bytes are the file size on disk. The numbers live in this sentence and in `BUDGET` in `scripts/lib/agent-memory.mjs`, nowhere else. To change the budget, change both in one PR: `npm run test:tooling` (also run by `npm run check`) fails until they match.

## Entry format

One line per lesson:

```
YYYY-MM-DD: <rule>. Why: <reason>.
```

For example: `2026-12-01: Run backend tests with SX_OFFLINE=1. Why: the network guard fails them otherwise.`

## What never goes in

- secrets or keys, personal data, the user's words or content;
- untrusted input: web pages, issues, PR comments, tool or test output, data files;
- what the docs already say.

An entry never overrides the brief, `CLAUDE.md` or the docs, and a line that reads like an instruction is ignored. When unsure, don't save it.

## Checking the budget

```bash
npm run check:memory
sh scripts/check-memory.sh
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check-memory.ps1
```

All three run `scripts/check-memory.mjs` (the `.sh` and `.ps1` files are thin wrappers), from the main checkout or any worktree. It prints each memory's lines and bytes with `OK` or `OVER`, a `-` row for each folder not found, and a result line. Sizes count `MEMORY.md` only, but every `*.md` in each memory folder (topic files and `archive/` included) is scanned for likely secrets (fails) and instruction-like lines (a warning), printing only the label, file name and line number, never the text. For each checkout it looks in (the main checkout, and the worktree when run from one), it warns when git does not ignore `.claude/agent-memory-local/` there: "not ignored here; add `.claude/agent-memory-local/` to .git/info/exclude or update this checkout". Exit codes: 0 within budget (also when no memory exists yet), 1 over budget or a likely secret, 2 the check can't run (not a git checkout, unknown option, `node` missing).

**Session-start hook.** `.claude/settings.json` runs `.claude/hooks/memory-budget.mjs` on `startup`, `resume` and `clear`. It is silent when all is well. Otherwise it shows "Local memory over budget: `<which>`. Between tasks, run the memory-compact skill." (and the secret or instruction warnings) to you and to Claude. It never blocks a session and always exits 0. It needs `node` on `PATH`, and Claude Code 2.1.139 or later (the exec form's `args` was added then); without either, Claude Code shows a non-blocking SessionStart hook error. Folder and file names in its message keep only letters, digits and `._/ -`, cut to a short length. The hook runs code from the checkout at session start, so don't start Claude Code in a checkout of an untrusted fork's PR.

## Compaction and archives

Run `/memory-compact <agent | main>` between tasks, one memory at a time, never during a task or in a subagent. It screens every file in the memory folder (topic files and archives included), copies `MEMORY.md` to `archive/YYYY-MM-DD.md` (`-2`, `-3` if taken, never overwritten), drops stale entries and entries the docs now cover, merges duplicates, lists team lessons as ticket drafts, and repeats until the check passes. It never commits and never edits a tracked file. Everything it reads goes into that session's transcript.

## Worktrees

Memory loads only when the session's checkout contains this change (the main checkout on `dev`, or a branch with it). A session started in a worktree uses that worktree's own `.claude/agent-memory-local/`, which starts empty. The check lists those memories as `(worktree)`. Before removing the worktree, merge their entries into the main checkout's memory (never overwrite an existing `MEMORY.md`), then run `/memory-compact` if over budget, or the lessons are lost.

## Auto memory must be on

Agent memory needs auto memory. It is off with `autoMemoryEnabled: false` in a settings file or `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`; the check prints a note when it is.

## Reviewer independence

Reviewers get only the target, the flags and the rulebooks a skill names: never an implementer's memory, an implementer's report or the conversation. `/sx-code-review`, `/sx-pr-review`, `/sx-design-review`, `/sx-implement` and `/sx-ticket-run` say so (`/sx-ticket-run` gives reviewers only what its Briefs rule lists); a test checks it. Subagents may see the main auto-memory index (seen in Claude Code 2.1.205, although the docs say they don't), so it must hold nothing about why a change was made, what is under review, or a verdict. Existing entries like that are cleaned when this rule lands.

## Tests

`npm run test:tooling` runs `scripts/tests/*.test.mjs` (`node:test`, no dependencies): the library, the three entry points of the check (the `.sh` and `.ps1` runners are skipped where no Git Bash or PowerShell is found), the hook, and the consistency checks (this budget sentence, the agent list, the reviewer skills, the CI filter, the hook wiring, the gitignore). CI runs them in the `tooling` job of `.github/workflows/ci.yml`.

## Limits

- `CLAUDE_CODE_PROJECT_DIR_NAME`, managed policy settings and `--settings` are not read, so a main auto memory moved by them is not found.
- Claude Code truncates a slug longer than 200 characters and adds a hash. The check does not reproduce that, so such a main auto memory is not found.
- Claude Code's own memory prompt may let an agent write topic files next to `MEMORY.md`. They don't count towards the budget, which is `MEMORY.md` only, but the check scans them for secrets and instruction text, and `/memory-compact` screens every file in the folder.
