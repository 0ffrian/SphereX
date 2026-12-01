---
name: sx-ticket-run
description: Take one GitHub issue on 0ffrian/SphereX from Ready to Done with the per-ticket pipeline. Plan, independent red and blue reviews of the plan, rebuilt plan, implement in a worktree on a branch linked to the issue, red and blue code review, PR into dev, second review, merge when GitHub allows, close. Moves the project board itself. Runs only when the user types /sx-ticket-run <n>, because it pushes and opens a PR.
argument-hint: "<issue number> [--no-merge]"
disable-model-invocation: true
---

# /sx-ticket-run

Take issue `$ARGUMENTS` from **Ready** to **Done**. Use subagents for every analysis, implementation and review step. Don't stop to ask; make the smallest reasonable choice and report it.

- Run this skill in the **main session**. Subagents cannot launch subagents.
- Start the session from a checkout of `dev` or from the ticket's worktree. The skill exists only in checkouts that contain this file.
- The user typing `/sx-ticket-run <n>` is the go-ahead to push the branch, open the PR and merge it once GitHub allows. `--no-merge` stops before the merge (step 9).

Repo `0ffrian/SphereX`. Every `gh` command below takes `-R 0ffrian/SphereX` where it accepts it.

## Hard rules

- **The ticket must exist.** Never create issues. If there is no issue, stop and point to `/sx-ticket`. Problems found along the way become follow-up drafts (must-fix or good-to-have, with a "by when") in the report and the PR body, never issues.
- **Assignment belongs to the lead**, the person who assigns tickets and moves them to Ready. Never assign, unassign or move a ticket to Ready.
- **Start only from Ready**, or resume existing work (step 0). Otherwise stop.
- **`dev` only.** Branch from `dev`, open the PR against `dev`. Never touch `main`. Never use `--admin`, the bypass checkbox, or any way around the ruleset.
- **Literal paths.** Shell state does not carry over between Bash calls, and `git -C ""` silently runs in the current directory. Resolve the repo root once (step 0), then write the literal absolute paths into every later command and every brief. Below, `<ROOT>` is the main checkout's absolute path, `<WT>` is `<ROOT>/.worktrees/<n>-<slug>` and `<scratchpad>` is the session's scratchpad directory; replace all three with the real absolute paths. Never rely on a variable set in an earlier call; if a block needs one, set it at the top of that same block.
- **One worktree per ticket**, made in step 1 and used by every agent after that.
- **Heavy agents run one at a time.** Red and blue are launched in the same message, but any agent that runs tests, a browser, a bench or a dev server runs alone, with `--workers=1` (Playwright) or `--maxWorkers=2` (Vitest).
- **Checks are local and real.** Report the numbers the commands printed, never a guess.
- **Stop on failure.** If tests, lint or type check still fail after one fix round, commit locally, don't push, report the output and stop.

## Board

Project "SphereX and PlanetX - NASA COMPETITION 2026": number `2`, owner `0ffrian`, project id `PVT_kwDOEZQGBc4BqRit`. Status field `PVTSSF_lADOEZQGBc4BqRitzhopYz0` (refresh with `gh project field-list 2 --owner 0ffrian --format json` if a call fails):

| Status | Option id | Set by |
|---|---|---|
| Backlog | `f75ad846` | `/sx-ticket` |
| Ready | `61e4505c` | the lead |
| In progress | `47fc9ee4` | this skill, step 1 |
| In review | `df73e18b` | this skill, step 7 |
| Done | `98236657` | the "Item closed" workflow after step 9 (this skill sets it if that did not happen) |

**Why the skill sets status itself.** `dev` was the default branch until about 30 Nov 2026; now `main` is. Closing keywords (`Closes #n`) and the board's "Pull request linked to issue" workflow act only on PRs into the default branch. So a PR into `dev` does not close its issue or move the board, and a non-empty `closingIssuesReferences` does not mean the issue will close. Nothing moves a ticket to In progress either.

**Read the status and the item id** (read-only; run before every set):

```bash
gh api graphql -F n=<n> -f query='query($n:Int!){repository(owner:"0ffrian",name:"SphereX"){issue(number:$n){state projectItems(first:10){nodes{id project{number} fieldValueByName(name:"Status"){... on ProjectV2ItemFieldSingleSelectValue{name}}}}}}}' --jq '.data.repository.issue | {state, item: ([.projectItems.nodes[] | select(.project.number==2)][0] | {id, status: .fieldValueByName.name})}'
```

Stop and report when:

- the response has an `errors` field or `gh` exits non-zero. That is an error, not "no item";
- `item.id` is null: "#<n> is not on the board; ask the lead." Never `gh project item-add`;
- the status is not one of the five columns above;
- in step 0 only, when no merged PR for this run was found: the issue is `CLOSED` and its status is not Done. (In step 9.6, `CLOSED` with In review is expected right after the close.)

**Set it.** First read the status and check it is the one this step expects (named in the step). If it is already the target, skip the set. If it is anything else, a person has moved the ticket: stop and report. Then set it on that item id and read it back with the query above:

```bash
gh project item-edit --project-id PVT_kwDOEZQGBc4BqRit --id <item id> --field-id PVTSSF_lADOEZQGBc4BqRitzhopYz0 --single-select-option-id <option id>
```

## The record

Working copy in `<scratchpad>/ticket-<n>/`:

- `plan-v1.md`, `red-plan.md`, `blue-plan.md`, `adjudication-plan.md`, `plan-v2.md`
- `notes.md` (implementer reports, check output)
- `red-code.md`, `blue-code.md`, `adjudication-code.md`, `pr-review.md`
- `pr-body.md` (always used as `<scratchpad>/ticket-<n>/pr-body.md`)

Experiments go outside the record folder: `<scratchpad>/ticket-<n>-exp/red/` and `<scratchpad>/ticket-<n>-exp/blue/`.

The main session saves every agent's output; agents don't write the record. The **durable copy** is the "Review record" in the PR body, added after the second review (step 8). Never commit the record. If the session dies early, the record so far is lost; resume rebuilds what it needs from the branch and the PR.

**Adjudication** (main session, after both sides return), as a table: id | finding | verdict (accept, partly, reject, follow-up) | evidence | plan change.

- Decisions and specs win (CLAUDE.md precedence).
- Accept a red finding when its evidence holds when you re-check it.
- Blue can reject a red finding only with evidence that answers it.
- If neither side has evidence, check it yourself. No voting.
- A doc conflict you can't settle becomes a `Q-` entry (topic file and index row).
- A problem outside the ticket's scope becomes a follow-up draft.

**Briefs** to red and blue contain only: the ticket, the plan (or plan v2 and the diff), the fragment list, the literal `<WT>` path and their role. Never the conversation, `notes.md`, the implementer's report or the other side's output. Tell each not to read the record folder or the other side's experiments folder.

**Reviewer independence (#241)** (steps 3, 6 and 8). Give each reviewer only what the Briefs rule above lists. Never pass an implementer's memory (`.claude/agent-memory-local/`), an implementer's report or this conversation to a reviewer, and don't explain why the change was made beyond what the diff, PR body or ticket says. Subagents may see the main auto-memory index (seen in Claude Code 2.1.205, although the docs say they don't), and can Read it, so never save in it why a change was made, what is under review, or a verdict.

## 0. Pick up

1. Check that `gh auth status` lists the `project` scope. If not, ask the user to run `gh auth refresh -s project` and stop.
2. Resolve the root once and note the printed path as `<ROOT>`:

   ```bash
   dirname "$(git rev-parse --path-format=absolute --git-common-dir)"
   ```
3. Read the ticket: `gh issue view <n> -R 0ffrian/SphereX`, and the status with the Board query (its stop rules apply).
4. Check who owns it: `gh issue view <n> -R 0ffrian/SphereX --json assignees --jq '[.assignees[].login]'` and `gh api user --jq .login`. If the ticket is assigned to someone else, stop.
5. Open blockers: `gh api repos/0ffrian/SphereX/issues/<n>/dependencies/blocked_by --jq '[.[]|select(.state=="open").number]'`. Report them; they don't stop the run (Ready is the lead's call).
6. Find existing work, so you never make a second branch or PR:
   - `gh issue develop --list <n> -R 0ffrian/SphereX`
   - `git -C "<ROOT>" ls-remote origin '*/<n>-*'`
   - `gh pr list -R 0ffrian/SphereX --state all --search "Issue-<n> in:title" --json number,state,headRefName,createdAt`

   The ticket's branch is the one branch found here. More than one candidate branch and no way to tell which is current: stop and report. Closed, unmerged PRs: report them and ignore them. More than one **open** PR for the ticket: stop.
7. A reused branch must be yours: after `git -C "<ROOT>" fetch origin dev <branch>`, `git -C "<ROOT>" log --format=%ae origin/dev..origin/<branch>` must print only `git -C "<ROOT>" config user.email`. Commits by another author: stop and report.
8. Decide:
   - Issue OPEN, status In review, and the newest PR whose head branch is the ticket's branch is merged: go straight to step 9.6 (close). Skip the gate and the merge.
   - Issue CLOSED, status not Done, and that newest PR is merged: go to step 9.6 (the close is skipped; it sets Done).
   - An open PR, or a branch with no merged PR: **resume** (below), whatever the status.
   - Issue OPEN in Ready and only an older merged PR exists (the ticket was reopened): treat it as new work on a new branch `<prefix>/<n>-<slug>-2` (next free suffix) and go to step 1. If it is unclear whether this is new work, stop and report. Never close a reopened ticket because of an old PR.
   - Nothing exists and the status is Ready: go to step 1.
   - Otherwise: stop.
9. Branch name `<prefix>/<n>-<slug>`. The prefix comes from the ticket's Kind: feature `feat`, fix `fix`, docs `docs`, chore `chore`; `feat` if none is given. Slug: 2 to 5 words from the title, lowercase, hyphens.

**Resume** from durable state only (not the scratchpad). Only an **open** PR is resumed.

- the branch and its worktree (`git -C "<ROOT>" worktree list`; make the worktree as in step 1 if it is missing),
- `git -C "<WT>" status --porcelain` and `git -C "<WT>" log --oneline origin/dev..HEAD`,
- the open PR, and whether its body has a Review record.

| Found | Go to |
|---|---|
| branch, no commits | step 2 |
| commits, no PR | step 6: review the existing diff against the ticket. There is no `plan-v2.md`; say so in the briefs and the PR body. |
| open PR without a Review record | step 8 |
| open PR with a Review record | step 9 |

The status checks before each set still apply. Worktree dirty, but no commits and no PR: stop and report; don't guess what the changes were.

## 1. Branch, worktree, In progress

With the literal paths:

```bash
gh issue develop <n> -R 0ffrian/SphereX --base dev --name <branch>
git -C "<ROOT>" fetch origin <branch>
git -C "<ROOT>" check-ignore -q .worktrees/x || echo '.worktrees/' >> "$(git -C "<ROOT>" rev-parse --path-format=absolute --git-common-dir)/info/exclude"
git -C "<ROOT>" worktree add "<ROOT>/.worktrees/<n>-<slug>" <branch>
```

- `gh issue develop` links the branch to the issue. Never make the branch with `git worktree add -b` or `git switch -c`: that branch is not linked.
- Agent memory loads from the session's checkout (#241, `docs/agent-memory.md`), so start the session in `<ROOT>` (the main checkout), not in `<WT>`. Before removing the worktree, merge the entries of `<WT>/.claude/agent-memory-local/` into `<ROOT>`'s (never overwrite an existing `MEMORY.md`), then run `/memory-compact` if over budget.
- If step 0 found a linked branch, reuse it (skip `gh issue develop`). A remote branch that is not linked: reuse it and report that it is not linked.
- Set **In progress** (`47fc9ee4`); expected status: Ready. Read it back. Do this now, not at step 5: planning is work, and a ticket left in Ready invites a second session.

## 2. Plan

Launch the `Plan` agent with the ticket text and `<WT>`. It loads `docs/decisions/README.md`, then only the topic files and fragments named by the ticket's row in the routing table of `docs/README.md`, plus the ticket's Refs. It returns:

- approach, files to create or change, tests (one or more per "Done when" line),
- spec-gap choices (`[verify]`, `// ASSUMPTION:`),
- new decision IDs, checked against open PRs (`gh pr list -R 0ffrian/SphereX --state open`) so they don't collide,
- risks.

Save it as `plan-v1.md`.

## 3. Red and blue review of the plan

Launch two `general-purpose` agents **in the same message**, with independent briefs. Both are read-only on `<WT>`; red experiments go in `<scratchpad>/ticket-<n>-exp/red/`, blue's in `<scratchpad>/ticket-<n>-exp/blue/`. Read neither result until both have returned.

- **Red** attacks the plan: decision or spec violations (cite the ID), missing cases, wrong assumptions, determinism or provenance breaks, inventing where the spec says refuse, test gaps, scope creep, clashes with open PRs. Findings `R1`, `R2`, … each with claim, evidence, severity (blocking, should, nit) and fix.
- **Blue** defends and strengthens it: what is sound (with evidence), weak points and their fixes, and what the tests must prove for each "Done when" line. Findings `B1`, `B2`, ….

Save `red-plan.md` and `blue-plan.md`, then write `adjudication-plan.md` (rules in "The record").

## 4. Rebuild the plan

Write `plan-v2.md`: plan v1 with every accepted and partly accepted finding applied, a "Changes from v1" list, and the rejected findings with their reasons.

## 5. Implement

Follow steps 1, 2, 4 and 5 of `.claude/skills/sx-implement/SKILL.md` with `plan-v2.md` as the task, inside `<WT>`:

- `auto-implementer`, plus the specialist that fits (the list is in sx-implement step 2),
- `spec-keeper` if a contract, type, endpoint, file layout or decision changed,
- the local tests, type check and lint, run by you.

Skip sx-implement's review and commit steps. Save the reports and check output in `notes.md`. If checks still fail after one fix round, follow "Stop on failure".

Then **commit locally** (no push): stage the files by name with `git -C "<WT>" add <files>` and commit with a clear message ending with the attribution line the session gives. Reviewers read `git -C "<WT>" diff origin/dev...HEAD`, so new files are included. Every later fix is a new commit.

## 6. Red and blue review of the code

Launch both **in the same message**, with the same independence rules as step 3:

- **Red:** `code-reviewer`, report only (no `--fix`), on `git -C "<WT>" diff origin/dev...HEAD` against `plan-v2.md`. Its brief says: "do not run tests, a browser or a dev server." If the change touches UI, the viewer or sound, add `design-reviewer` as a second red, also report only, with the same line.
- **Blue:** `qa-expert` checks the diff against `plan-v2.md` and every "Done when" line on its own, runs the tests (it is the only one that does), and maps each test to the line it proves. It does not see or verify red's findings; the main session cross-checks.

Save `red-code.md` and `blue-code.md`, write `adjudication-code.md`. Launch `auto-implementer` with only the accepted findings, rerun the checks ("Stop on failure" applies), commit.

## 7. Push, PR, In review, link check

1. `git -C "<WT>" push -u origin <branch>`
2. Write `<scratchpad>/ticket-<n>/pr-body.md` **without** the Review record, so the second review is not anchored on it:
   - `Closes #<n>`
   - Summary
   - Spec-gap choices and assumptions
   - Test evidence (commands and the numbers they printed)
   - Follow-up drafts
   - The line: "After merge: `/sx-ticket-run <n>` or `gh issue close <n> -R 0ffrian/SphereX`. PRs into `dev` do not close issues."
   - The attribution line the session gives
3. No PR yet: `gh pr create -R 0ffrian/SphereX --base dev --head <branch> --title "Issue-<n>: <title>" --body-file <scratchpad>/ticket-<n>/pr-body.md`. A PR already exists (step 0): `gh pr edit <pr> -R 0ffrian/SphereX --body-file <scratchpad>/ticket-<n>/pr-body.md` instead. Confirm `gh pr view <pr> -R 0ffrian/SphereX --json baseRefName` says `dev`.
4. Set **In review** (`df73e18b`); expected status: In progress. Read it back.
5. Link check. Record the raw output of both:
   - `gh pr view <pr> -R 0ffrian/SphereX --json closingIssuesReferences`
   - `gh api graphql -F n=<n> -f query='query($n:Int!){repository(owner:"0ffrian",name:"SphereX"){issue(number:$n){closedByPullRequestsReferences(first:10,includeClosedPrs:true){nodes{number state baseRefName}}}}}'`

   If the PR is missing from either, don't retry and don't work around it (the API has no mutation for it). Add "Not linked: link by hand in the issue sidebar → Development" to `<scratchpad>/ticket-<n>/pr-body.md` (pushed with `gh pr edit`) and the report, and go on. The board stays right because step 9 closes the issue itself.

## 8. Second review

Run `/sx-pr-review <pr> --deep` (without `--deep` for a docs-only PR). Tell it to review the existing worktree `<WT>` or `gh pr diff <pr> -R 0ffrian/SphereX`, not to check the branch out again, and to judge the diff and the ticket on their own. Don't pass `--comment` unless the user asked. Never approve your own PR.

Save `pr-review.md`, adjudicate it the same way, apply the accepted findings, rerun the checks ("Stop on failure" applies), commit and push.

Then add the **Review record** to `<scratchpad>/ticket-<n>/pr-body.md`: plan v1 summary, red and blue findings (R- and B-ids), the plan and code adjudication tables, "Changes from v1" and the second review's adjudication, each in a `<details>` block. Check the size with `wc -m <scratchpad>/ticket-<n>/pr-body.md`: over 60,000 characters, keep summaries in the body and post the full tables as a PR comment (`gh pr comment <pr> -R 0ffrian/SphereX --body-file <file>`); GitHub's limit is 65,536. Update the PR: `gh pr edit <pr> -R 0ffrian/SphereX --body-file <scratchpad>/ticket-<n>/pr-body.md`.

## 9. Merge, close, clean up

`--no-merge`: stop here and report.

1. Read the gate from GitHub only:
   - `gh pr view <pr> -R 0ffrian/SphereX --json state,reviewDecision,mergeStateStatus,headRefOid`
   - unresolved threads: `gh api graphql -F n=<pr> -f query='query($n:Int!){repository(owner:"0ffrian",name:"SphereX"){pullRequest(number:$n){reviewThreads(first:100){nodes{isResolved}}}}}' --jq '[.data.repository.pullRequest.reviewThreads.nodes[]|select(.isResolved|not)]|length'`
   - the latest approval is on the head commit (prints `true`): `gh pr view <pr> -R 0ffrian/SphereX --json headRefOid,reviews --jq '.headRefOid as $h | ([.reviews[]|select(.state=="APPROVED")]|sort_by(.submittedAt)|last|.commit.oid)==$h'`
2. Merge only when all hold:
   - `reviewDecision` is `APPROVED`,
   - `mergeStateStatus` is `CLEAN` or `HAS_HOOKS`,
   - 0 unresolved review threads,
   - the approval check prints `true`. This is stricter than the ruleset, which does not dismiss stale approvals; that is on purpose.
3. If any fails (including any other `mergeStateStatus`: `BLOCKED`, `BEHIND`, `DIRTY`, `UNSTABLE`, `UNKNOWN`, …): stop. The ticket stays In review. Report what is missing and who can approve (the owners in `.github/CODEOWNERS` for the changed paths, other than the author). If the approval is on an older commit, re-request review (`gh pr edit <pr> -R 0ffrian/SphereX --add-reviewer <login>`). Add "After merge, rerun `/sx-ticket-run <n>` or run `gh issue close <n> -R 0ffrian/SphereX`."
4. Merge: `gh pr merge <pr> -R 0ffrian/SphereX --match-head-commit <headRefOid>`. No strategy flag (`dev` uses a merge queue), never `--admin`.
5. Read `gh pr view <pr> -R 0ffrian/SphereX --json state`. Not `MERGED` (queued, or auto-merge on): report "queued; rerun `/sx-ticket-run <n>` after it merges, or `gh issue close <n> -R 0ffrian/SphereX`" and stop. Don't wait in a loop.
6. `MERGED`:
   - `gh issue close <n> -R 0ffrian/SphereX --reason completed --comment "Merged in #<pr>"` (skip if already closed)
   - Read the status once more (the "Item closed" workflow may lag). `CLOSED` with In review is expected here. If it is not Done, set **Done** (`98236657`); expected status: In review. Read it back.
   - From the main checkout: `git -C "<ROOT>" worktree remove "<WT>"`. If that is refused (permission prompt, dirty tree), leave it and tell the user.
   - Don't delete branches.

## Report

- Issue and PR URLs.
- Every status read-back (step 1, step 7, step 9).
- The link check: raw output of both queries, and "linked" or "not linked".
- The Review record in brief: finding counts, accepted, rejected, plan changes.
- Tests, type check and lint, as numbers.
- Follow-up drafts (never created here; the lead uses `/sx-ticket`).
- Anything that failed or stopped the run, with the command's output, and what the lead has to do next.

Keep it short.
