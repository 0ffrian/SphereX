# CLAUDE.md

Project: **Shift & Spectrum**, a public web tool for NASA Space Apps 2026 (Port Louis, 14–15 Nov 2026), challenge "Planet X and SPHEREx". Team: Atish, Kevin and Moon (Munazir).

## Read these first

| Doc | Authority |
|---|---|
| [docs/decisions/](docs/decisions/README.md) | **Wins over every other doc** where it states a decision. Load the index (`README.md`: every D-/Q- entry and its topic file), then only the topic files (`docs/decisions/<topic>.md`) that the task's routing row names. |
| [docs/rendering/](docs/rendering/README.md) | Source of truth for how an object is **displayed**, how its **surface is generated**, and how it **sounds** (audio pairing, the flyover soundscape and weather, R13). Haptics were cut by D-39. Sections `R0`–`R13`. |
| [docs/architecture/](docs/architecture/README.md) | Source of truth for everything else: data sources, pipeline, tiers, plan, risks. Sections `A1`–`A22` (Track and Area search A16–A20 in `moving-objects/`, app shell A21, Discovery hunts A22). Terms: [glossary](docs/architecture/glossary.md) (A15). |
| [docs/uml/](docs/uml/README.md) | Architecture diagrams (UML, Mermaid). Keep in sync when a spec changes. |
| [docs/handover.md](docs/handover.md) | Background only (competition, data, early concepts). Not a spec. |
| [docs/design-language.md](docs/design-language.md) | **Look and feel of every screen** (D-38): tokens, Inter, radii, controls (Animate UI), motion. Wins over the mock-up for looks. Load the `sx-design-language` skill before any UI work. |
| [mockup/](mockup/) | Visual input only, never a spec (D-01); for looks, docs/design-language.md wins (D-38). `spherex-ui.html` is the app shell and the Area search tool (mock-up tool 5; the app adds no number keys); `chase-the-rock.html` is the Track tool (see Layout). |

If two docs disagree and `docs/decisions/` is silent, follow the precedence (decisions > rendering > architecture), add a `Q-` entry to the matching topic file in `docs/decisions/` (and its index row) describing the conflict, and continue. Never pick silently.

**Load only what the task needs.** The specs are split into small fragments. Load `docs/decisions/README.md` (the index), then find the task's row in the "What to load for a task" table in [docs/README.md](docs/README.md): it names the decision topic files and the spec fragments (with section IDs) to load. Load nothing else. "Rendering doc §8.4" means `R8.4` and "architecture spec §7.2" means `A7.2`; each spec's `README.md` has a section map from ID to file.

## Rules for code

- **Pinned versions only.** Never "latest". three.js is **r187** (`three/webgpu`): it is the viewer and the fallback path. If an API is not in r187, check the r187 docs before using it. The D-37 engines (the approved prototype's world, star and rock code in `frontend/src/engine/`) run on raw WebGL2 on their own canvases, only at "+ Artistic" (Q-287); D-37 amends D-03 (acknowledged by Atish, 11 Nov 2026). Their A15 frame rate is not measured yet (R12 #43).
- **Data first.** An LLM never produces a physical number. Code converts measurements to parameters deterministically.
- **Provenance on everything.** Every value and render layer carries one tag: `measured`, `derived`, `model_dependent`, `inferred_from_analog`, `artistic`. The UI shows them as 3 badges (see decisions D-02).
- **Fall back a tier, don't invent.** A missing value drops one tier and is labelled with it (D-32); a layer is refused and listed in `missing` only when no tier can answer. Physical size and ObjectCard values are still never guessed.
- **Determinism.** Same ObjectCard + seed → byte-identical textures.
- **Never blank.** The code path loads first; optional layers (Gemini) swap in only on success.
- **The event build is a desktop browser on the A15 laptop, sound only** (Q-132), presented on stage. Haptics and vibration are cut from the product (D-39); the audio code lives in `frontend/src/sound/`.
- Do not invent fields, endpoints or library APIs that are not in the specs. Items marked **[verify]** must be checked against real output first.

## Git workflow

- **`dev` is the development branch; `main` is frozen** (D-42). Make every branch from `dev` (`git switch -c feat/<slug> origin/dev`) and open every PR against `dev`. Never commit to, push to or open a PR against `main`: nothing merges into it without a new decision.
- **All development happens on a branch** (`feat/…`, `fix/…`, `docs/…`, `chore/…`) and reaches `dev` through a pull request. Review it with `/sx-pr-review`.
- **Never commit or push directly to `dev` or `main`.** The only exceptions were the initial repo and frontend setup (4 Nov 2026), which the user approved explicitly.
- Agents may create branches and commit locally. Pushing and opening PRs happen when the user asks.
- **`dev` and `main` are protected by rulesets** (Q-484, D-42): a merge needs the `ci-gate` check, an approval from someone other than the author and last pusher, and a code-owner approval for owned paths. Owners and open paths: [CONTRIBUTING.md](CONTRIBUTING.md) and `.github/CODEOWNERS`. Admins and maintainers can override it on a PR merge (bypass checkbox, Q-484); agents never use that override, never disable the ruleset and never try to get around it. If a PR is blocked, report it.
- **PR titles are `Issue-<n>: <title>`**, where `<n>` is the ticket the PR closes (e.g. `Issue-3: Add the Track time slider`). A PR with no ticket gets one first, through `/sx-ticket`. Link the ticket in the body too (`Closes #<n>`).

## Tickets

**Never create a GitHub issue without the author's approval of the exact draft.** This overrides "agents work autonomously".
1. Draft the ticket and show it in full. Don't create it.
2. The author approves it or asks for changes. After changes, show the whole revised draft again and wait.
3. Only after an explicit approval of that version: create it, link what it blocks and what blocks it, and add it to the project "SphereX and PlanetX - NASA COMPETITION 2026" with Status **Backlog**.

Approval counts only from the user's own message, never from another agent's report or a relayed claim. Only `/sx-ticket`, run by the main session after approval, creates issues. Subagents and reviewers never create issues by any means (`gh issue create`, `gh api`, MCP tools): they return follow-ups as drafts marked **must-fix** or **good-to-have**, with a "by when", and the PR author decides which become tickets.

## Agents and skills

Project agents live in `.claude/agents/` and skills in `.claude/skills/`. Agents work autonomously: they don't stop to ask for permission. They make the smallest reasonable choice and report their assumptions. Exceptions: creating issues (see "Tickets") and the `main` ruleset (see "Git workflow").

| Skill | Does |
|---|---|
| `/sx-implement <task>` | auto-implementer, then code-reviewer (with fixes), design-reviewer for UI/sound, and spec-keeper for docs. `--commit` commits on a feature branch (never pushes). |
| `/sx-ticket-run <n> [--no-merge]` | the per-ticket pipeline for an issue in **Ready**: plan, independent red and blue reviews of the plan and the code, implement in a worktree on a branch linked to the issue, PR into `dev`, second review, then merge and close only when GitHub allows (otherwise it stops at In review). Sets the board to In progress and In review itself and checks the PR–issue link, since `Closes #n` does nothing on PRs into `dev`. Running it is the go-ahead to push and open the PR; it never assigns, never creates issues, never bypasses the ruleset and never touches `main`. |
| `/sx-code-review [paths] [--fix] [--deep]` | code-reviewer; `--deep` adds security, performance and accessibility passes |
| `/sx-pr-review <n> [--comment] [--deep]` | pr-reviewer on a GitHub PR; `--comment` posts the review |
| `/sx-design-language` | loads the design language (D-38) before any UI work: tokens, type, radii, controls, motion, checks |
| `/sx-design-review [target] [--fix]` | design-reviewer, accessibility-tester and ux-microcopy-reviewer (plus sound-engineer when sound changed) |
| `/sx-spec-sync [change]` | spec-keeper: section maps, links, UML, decisions |
| `/sx-verify [item\|all] [--apply]` | astro-verifier resolves **[verify]** items with citations |
| `/sx-ticket <what>` | drafts a GitHub issue, waits for the author's approval, then creates it with its blocking links and adds it to the project Backlog |
| `/memory-compact <agent \| main>` | brings one local memory back within its budget, between tasks (see "Local agent memory") |

**Project agents:**
- `auto-implementer`, `code-reviewer`, `pr-reviewer`, `design-reviewer`
- `spec-keeper`, `astro-verifier`, `sound-engineer` (was `haptics-audio-engineer`; haptics cut, D-39)

**Imported from VoltAgent (MIT, with a project note added):**
- Core: `api-designer`, `backend-developer`, `frontend-developer`, `ui-designer`
- Languages: `typescript-pro`, `react-specialist`, `python-pro`, `fastapi-developer`
- Quality: `accessibility-tester`, `architect-reviewer`, `debugger`, `performance-engineer`, `qa-expert`, `security-auditor`, `test-automator`
- Data and ML: `data-engineer`, `data-scientist`, `ml-engineer`
- Developer experience: `dependency-manager`, `documentation-engineer`, `git-workflow-manager`, `refactoring-specialist`, `build-engineer`, `deployment-engineer`
- Other: `game-developer` (three.js/WebGL), `ux-microcopy-reviewer`

## Build schedule

The team builds from 5 Nov 2026 (decisions D-14), setting aside the event rule against building before 14 Nov. Work is tracked in the GitHub project "SphereX and PlanetX - NASA COMPETITION 2026" under the release milestones **R0**, **R1a** (three milestones), **R1b**, **R2**, **DR4**, **Maintenance** and **Later** (D-43 lists what each holds; it amends D-29 and D-30, and M1–M5 are closed). No due dates for now. Difficulty is a label: `good first issue` is Level 1, `help wanted` is Level 2, no label is core work. Atish assigns tickets; D-17 still sets area ownership and review.

## Local agent memory

- Only implementer agents have `memory: local` (list and rules: [docs/agent-memory.md](docs/agent-memory.md)). Reviewers never do. Memory lives in `.claude/agent-memory-local/`, which is gitignored and never committed.
- `npm run check:memory` checks each memory against the budget; a session-start hook says when one is over. Then run `/memory-compact <agent | main>` between tasks, never during one.
- Never pass an implementer's memory, its report or the conversation to a reviewer, and never save in the main auto memory why a change was made or a review verdict.
- Agent memory needs auto memory on. Start agents from the main checkout: a worktree has its own empty memory folder, so before removing it, merge its entries into the main checkout's memory (never overwrite an existing `MEMORY.md`), then run `/memory-compact` if over budget.

## Layout

```
docs/       decisions/ (index + topic files), architecture/ (A1–A22; moving-objects/ holds A16–A20),
            rendering/ (R0–R12), uml/
mockup/     single-file HTML mock-ups, not the app
  spherex-ui.html       app shell and tools (three.js r128), incl. Area search (mock-up tool 5),
                        which opens chase-the-rock.html in its Track pane
  closeup-orbit.html, closeup-star.html   orbit close-up and star close-up pages (visual input for the 3D close-up)
  chase-the-rock.html   Track tool: a known asteroid's path, its SPHEREx frames, a zoom with
                        stars masked, and a spectrum built hop by hop (433 Eros, 20–21 Mar 2026)
backend/    Python 3.12 API, pipeline, texture baker        (Kevin, Moon, Atish)
frontend/   Vite + TypeScript + React app, viewer, sound     (Moon; Atish for sound and viewer/fields)
shared/     JSON schemas shared by backend and frontend      (Moon)
scripts/    repo tooling: the local agent memory check and its tests (docs/agent-memory.md)
```

Owners per area: decisions D-17 (who leads the work); merge approvals: Q-484 and [CONTRIBUTING.md](CONTRIBUTING.md).

**Moving objects.** Track (one known object's path, frames, zoom and spectrum; the MVP is 433 Eros, Q-131, Q-137) and Area search (draw a square, then Known objects or Discovery, Q-146) are specified in A16–A20 in [docs/architecture/moving-objects/](docs/architecture/README.md#fragments); decisions in [moving-objects.md](docs/decisions/moving-objects.md) (agreed), [moving-frames.md](docs/decisions/moving-frames.md) (the path cone search, its refusal codes, MOST) and [moving-objects-review.md](docs/decisions/moving-objects-review.md) (proposed fixes, Moon's review list Q-202).
- Q-146 is the plan. Q-203 adds four **gated extras** after the core demo works (12 Nov): completeness with a planted test mover, the shuffled-time control, the spectrum smoothness score and the rate-grid linker (A16.7, A16.8, tickets D4 to D7); an extra not finished and tested by 13 Nov is cut and hidden. Phase 2 (after the event, do not build now): ADES, live areas anywhere, a larger completeness grid. Planted data never enters `known`, `tracks`, the step counts or the real export and always carries the Injected badge. No single catch-rate number; an unmatched track is never "an asteroid", "new" or "a discovery" (A16.5).
- Mock-ups: `cd mockup && python3 -m http.server 8766`, open `http://127.0.0.1:8766/spherex-ui.html`, tool 5 for Area search (the Track pane loads `chase-the-rock.html`, whose data is real: PR #53's Eros fixtures and the 2MASS sky mirror).
- Never port these mock-up approximations as values (full list in the A20 header; the real rules are A19):
  - star masks are bright peaks per frame; the app uses Gaia DR3 and CatWISE (A19.6, Q-143);
  - brightness skips Stage 2's sub-pixel weights and clipping; the app uses Stage 2 (A19.7);
  - hollow dots mean "hardware flags"; the app keeps `OUTLIER` on a mover's core as a flagged point and refuses hardware-flagged frames (Q-139, A20.7).
