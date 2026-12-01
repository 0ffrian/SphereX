---
name: sx-ticket-run
description: Take one GitHub issue on 0ffrian/SphereX from Ready to Done with the per-ticket pipeline. Plan, independent red and blue reviews of the plan, rebuilt plan, implement in a worktree on a branch linked to the issue, red and blue code review, PR into dev, second review, merge when GitHub allows, close. Moves the project board itself. Use when told to implement, build or do a ticket by its number.
argument-hint: "<issue number> [--no-merge]"
---

# /sx-ticket-run

Take issue `$ARGUMENTS` from **Ready** to **Done**. Use subagents for every analysis, implementation and review step. Don't stop to ask; make the smallest reasonable choice and report it.

- Run this skill in the **main session**. Subagents cannot launch subagents.
- Start the session from a checkout of `dev` or from the ticket's worktree. The skill exists only in checkouts that contain this file.
- Running the skill is the go-ahead to push the branch, open the PR and merge it once GitHub allows. `--no-merge` stops before the merge (step 9).

Repo `0ffrian/SphereX`. Every `gh` command below takes `-R 0ffrian/SphereX` where it accepts it.

## Hard rules

- **The ticket must exist.** Never create issues. If there is no issue, stop and point to `/sx-ticket`. Problems found along the way become follow-up drafts (must-fix or good-to-have, with a "by when") in the report and the PR body, never issues.
- **Assignment belongs to the lead**, the person who assigns tickets and moves them to Ready. Never assign, unassign or move a ticket to Ready.
- **Start only from Ready**, or resume a ticket that is In progress or In review. Backlog or Done: stop.
- **`dev` only.** Branch from `dev`, open the PR against `dev`. Never touch `main`. Never use `--admin`, the bypass checkbox, or any way around the ruleset.
- **One worktree per ticket**, made in step 1 and used by every agent after that. Every brief gives the worktree's **absolute** path.
- **Heavy agents run one at a time.** Red and blue are launched in the same message, but any agent that runs tests, a browser, a bench or a dev server runs alone, with `--workers=1` (Playwright) or `--maxWorkers=2` (Vitest).
- **Checks are local and real.** Report the numbers the commands printed, never a guess.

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

- No item on project 2: stop. Report "#<n> is not on the board; ask the lead." Never `gh project item-add`.
- If a person moved it back to Backlog or Ready, or closed it, since your last set: stop and report.

**Set it** on that item id, then read it back with the query above and record the result:

```bash
gh project item-edit --project-id PVT_kwDOEZQGBc4BqRit --id <item id> --field-id PVTSSF_lADOEZQGBc4BqRitzhopYz0 --single-select-option-id <option id>
```

## The record

Working copy in `<scratchpad>/ticket-<n>/`:

- `plan-v1.md`, `red-plan.md`, `blue-plan.md`, `adjudication-plan.md`, `plan-v2.md`
- `notes.md` (implementer reports, check output)
- `red-code.md`, `blue-code.md`, `adjudication-code.md`, `pr-review.md`
- `pr-body.md`
- `experiments/red/`, `experiments/blue/`

The main session saves every agent's output there; agents don't write the record. The **durable copy** is the "Review record" in the PR body. Never commit the record. If the session dies before step 7, the plan-stage record is lost; resume rebuilds what it needs from the branch.

**Adjudication** (main session, after both sides return), as a table: id | finding | verdict (accept, partly, reject, follow-up) | evidence | plan change.

- Decisions and specs win (CLAUDE.md precedence).
- Accept a red finding when its evidence holds when you re-check it.
- Blue can reject a red finding only with evidence that answers it.
- If neither side has evidence, check it yourself. No voting.
- A doc conflict you can't settle becomes a `Q-` entry (topic file and index row).
- A problem outside the ticket's scope becomes a follow-up draft.

**Briefs** to red and blue contain only: the ticket, the plan (or plan v2 and the diff), the fragment list, the worktree path and their role. Never the conversation, `notes.md`, the implementer's report or the other side's output. Tell each not to read the record folder or the other side's experiments folder.

## 0. Pick up

1. Read the ticket: `gh issue view <n> -R 0ffrian/SphereX`, and the status with the Board query.
2. Open blockers: `gh api repos/0ffrian/SphereX/issues/<n>/dependencies/blocked_by --jq '[.[]|select(.state=="open").number]'`. Report them; they don't stop the run (Ready is the lead's call).
3. Find existing work, so you never make a second branch or PR:
   - `gh issue develop --list <n> -R 0ffrian/SphereX`
   - `git ls-remote origin '*/<n>-*'`
   - `gh pr list -R 0ffrian/SphereX --state all --search "Issue-<n> in:title"`
4. Decide by status:
   - closed, Done or Backlog: stop.
   - Ready: go to step 1.
   - In progress or In review: **resume** (below).
5. Branch name `<prefix>/<n>-<slug>`. The prefix comes from the ticket's Kind: feature `feat`, fix `fix`, docs `docs`, chore `chore`; `feat` if none is given. Slug: 2 to 5 words from the title, lowercase, hyphens.

**Resume** from durable state only (not the scratchpad):

- the branch and its worktree (`git worktree list`),
- `git -C <worktree> status --porcelain` and `git -C <worktree> log --oneline origin/dev..HEAD`,
- the PR and the Review record in its body.

Continue at the first step whose output is missing. PR merged: go to step 9. Worktree dirty, but no commits and no PR: stop and report; don't guess what the changes were.

## 1. Branch, worktree, In progress

```bash
ROOT=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
gh issue develop <n> -R 0ffrian/SphereX --base dev --name <branch>
git -C "$ROOT" fetch origin <branch>
git -C "$ROOT" worktree add "$ROOT/.worktrees/<n>-<slug>" <branch>
```

- `gh issue develop` links the branch to the issue. Never make the branch with `git worktree add -b` or `git switch -c`: that branch is not linked.
- If step 0 found a linked branch, reuse it (skip `gh issue develop`). A remote branch that is not linked: reuse it and report that it is not linked.
- If `git check-ignore -q "$ROOT/.worktrees/x"` fails, add `.worktrees/` to `$(git rev-parse --path-format=absolute --git-common-dir)/info/exclude`.
- Set **In progress** (`47fc9ee4`) and read it back. Do this now, not at step 5: planning is work, and a ticket left in Ready invites a second session.

From here on `WT` means `$ROOT/.worktrees/<n>-<slug>`, as an absolute path.

## 2. Plan

Launch the `Plan` agent with the ticket text and `WT`. It loads `docs/decisions/README.md`, then only the topic files and fragments named by the ticket's row in the routing table of `docs/README.md`, plus the ticket's Refs. It returns:

- approach, files to create or change, tests (one or more per "Done when" line),
- spec-gap choices (`[verify]`, `// ASSUMPTION:`),
- new decision IDs, checked against open PRs (`gh pr list -R 0ffrian/SphereX --state open`) so they don't collide,
- risks.

Save it as `plan-v1.md`.

## 3. Red and blue review of the plan

Launch two `general-purpose` agents **in the same message**, with independent briefs. Both are read-only on `WT`; red experiments go in `experiments/red/`, blue's in `experiments/blue/`. Read neither result until both have returned.

- **Red** attacks the plan: decision or spec violations (cite the ID), missing cases, wrong assumptions, determinism or provenance breaks, inventing where the spec says refuse, test gaps, scope creep, clashes with open PRs. Findings `R1`, `R2`, … each with claim, evidence, severity (blocking, should, nit) and fix.
- **Blue** defends and strengthens it: what is sound (with evidence), weak points and their fixes, and what the tests must prove for each "Done when" line. Findings `B1`, `B2`, ….

Save `red-plan.md` and `blue-plan.md`, then write `adjudication-plan.md` (rules in "The record").

## 4. Rebuild the plan

Write `plan-v2.md`: plan v1 with every accepted and partly accepted finding applied, a "Changes from v1" list, and the rejected findings with their reasons.

## 5. Implement

Follow steps 1, 2, 4 and 5 of `.claude/skills/sx-implement/SKILL.md` with `plan-v2.md` as the task, inside `WT`:

- `auto-implementer`, plus the specialist that fits (the list is in sx-implement step 2),
- `spec-keeper` if a contract, type, endpoint, file layout or decision changed,
- the local tests, type check and lint, run by you.

Skip sx-implement's review and commit steps. Save the reports and check output in `notes.md`.

Then **commit locally** (no push): stage the files by name and commit with a clear message ending with the attribution line the session gives. Reviewers read `git -C "$WT" diff origin/dev...HEAD`, so new files are included. Every later fix is a new commit.

## 6. Red and blue review of the code

Launch both **in the same message**, with the same independence rules as step 3:

- **Red:** `code-reviewer`, report only (no `--fix`), on `git -C "$WT" diff origin/dev...HEAD` against `plan-v2.md`. If the change touches UI, the viewer or sound, add `design-reviewer` as a second red, also report only.
- **Blue:** `qa-expert` checks the diff against `plan-v2.md` and every "Done when" line on its own, runs the tests, and maps each test to the line it proves. It does not see or verify red's findings; the main session cross-checks.

Only one of them runs tests or a browser at a time (Hard rules). Save `red-code.md` and `blue-code.md`, write `adjudication-code.md`. Launch `auto-implementer` with only the accepted findings, rerun the checks, commit.

## 7. Push, PR, In review, link check

1. `git -C "$WT" push -u origin <branch>`
2. Write `pr-body.md`:
   - `Closes #<n>`
   - Summary
   - Spec-gap choices and assumptions
   - Test evidence (commands and the numbers they printed)
   - **Review record**: plan v1 summary, red and blue findings (R- and B-ids), both adjudication tables, "Changes from v1", each in a `<details>` block
   - Follow-up drafts
   - The line: "After merge: `/sx-ticket-run <n>` or `gh issue close <n>`. PRs into `dev` do not close issues."
   - The attribution line the session gives
3. Check the size: `wc -m pr-body.md`. Over 60,000 characters: keep summaries in the body and post the full tables as a PR comment (`gh pr comment <pr> --body-file <file>`). GitHub's limit is 65,536.
4. `gh pr create -R 0ffrian/SphereX --base dev --head <branch> --title "Issue-<n>: <title>" --body-file pr-body.md`. Confirm `gh pr view <pr> --json baseRefName` says `dev`.
5. Set **In review** (`df73e18b`) and read it back.
6. Link check. Record the raw output of both:
   - `gh pr view <pr> -R 0ffrian/SphereX --json closingIssuesReferences`
   - `gh api graphql -F n=<n> -f query='query($n:Int!){repository(owner:"0ffrian",name:"SphereX"){issue(number:$n){closedByPullRequestsReferences(first:10,includeClosedPrs:true){nodes{number state baseRefName}}}}}'`

   If the PR is missing from either, don't retry and don't work around it (the API has no mutation for it). Add "Not linked: link by hand in the issue sidebar → Development" to the PR body and the report, and go on. The board stays right because step 9 closes the issue itself.

## 8. Second review

Run `/sx-pr-review <pr> --deep` (without `--deep` for a docs-only PR). Tell it to review the existing worktree `WT` or `gh pr diff <pr>`, not to check the branch out again. Don't pass `--comment` unless the user asked. Never approve your own PR.

Save `pr-review.md`, adjudicate it the same way, apply the accepted findings, rerun the checks, commit, push, and update the Review record in the PR body (`gh pr edit <pr> --body-file pr-body.md`).

## 9. Merge, close, clean up

`--no-merge`: stop here and report.

1. Read the gate from GitHub only:
   - `gh pr view <pr> -R 0ffrian/SphereX --json state,reviewDecision,mergeStateStatus,headRefOid,reviews`
   - unresolved threads: `gh api graphql -F n=<pr> -f query='query($n:Int!){repository(owner:"0ffrian",name:"SphereX"){pullRequest(number:$n){reviewThreads(first:100){nodes{isResolved}}}}}' --jq '[.data.repository.pullRequest.reviewThreads.nodes[]|select(.isResolved|not)]|length'`
2. Merge only when all hold:
   - `reviewDecision` is `APPROVED`,
   - `mergeStateStatus` is `CLEAN` (or the PR is eligible for the merge queue),
   - no unresolved review threads,
   - the latest `APPROVED` review's `commit.oid` equals `headRefOid`. If not, re-request review (`gh pr edit <pr> --add-reviewer <login>`) and stop.
3. If any fails: stop. The ticket stays In review. Report what is missing and who can approve (the owners in `.github/CODEOWNERS` for the changed paths, other than the author), plus "After merge, rerun `/sx-ticket-run <n>` or run `gh issue close <n>`."
4. Merge: `gh pr merge <pr> -R 0ffrian/SphereX --match-head-commit <headRefOid>`. No strategy flag (`dev` uses a merge queue), never `--admin`.
5. Read `gh pr view <pr> --json state`. Not `MERGED` (queued, or auto-merge on): report "queued; rerun `/sx-ticket-run <n>` after it merges, or `gh issue close <n>`" and stop. Don't wait in a loop.
6. `MERGED`:
   - `gh issue close <n> -R 0ffrian/SphereX --reason completed --comment "Merged in #<pr>"`
   - Read the status. If it is not Done, set **Done** (`98236657`) and read it back.
   - From the main checkout: `git -C "$ROOT" worktree remove "$WT"`. If that is refused (permission prompt, dirty tree), leave it and tell the user.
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
