# WoW Orchestrators Implementation Plan

> **For agentic workers:** each task has one owner. Execution is a Workflow run by the lead session; the lead
> owns the shared documents, the gates and any later merge. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Six thin orchestrator skills over one-task specialists, replacing the hand-run release chain.

**Architecture:** An orchestrator is a chain table plus its questions and end states. `orchestration/CONTRACT.md`
says how the main session runs any chain, `orchestration/wow-chain.js` runs it with one subagent per step, and
`scripts/prerelease.py` answers the exact questions (`ready`, `holds`, `state`).

**Tech stack:** Markdown command specs, stdlib Python with `unittest`, one plain JavaScript Workflow script.

**Spec:** `docs/superpowers/specs/2026-12-28-wow-orchestrators-design.md` (called "the design" below). Every
recommendation and proposal in its section 16 is adopted.

## Global constraints

- Repos: `dev-copilot` and `../WowAddonStandards`, both on `feat/2026-12-28-wow-orchestrators`. No push, merge,
  tag, GitHub write, CurseForge write, or addon or LibKa0s edit in this build.
- Shared commands behave exactly as before outside WoW repos, and `bump-version` as before for LibKa0s.
- LF line endings. No positional `$1`-style parameter in any `commands/*.md`. Overlays hold WoW deltas only.
- An orchestrator file is at most 150 lines and holds nothing the design's 4.1 forbids.
- Claude never marks a smoke check. Every spec that touches smoke rows says so.
- They/them for the owner. Plain, short sentences. The de-AI pass covers README text.
- Commit subjects: terse, capitalized, imperative, no prefix.
- Dated records (`docs/audits`, `docs/reviews`, `docs/superpowers`, `harvests/`, changelog history) are not edited.
- Version bumps: the plugin goes to 3.0.0 and the standard to the next free minor (v2.151.0), written on the
  branch as each repo's own rules demand. Tags and releases wait for the owner.

## Plumbing facts (stage 0)

- Workflow refuses a `scriptPath` in the plugin folder ("must be a script path this tool returned, or a file you
  can already read"). A copy in the session's scratchpad is accepted, as the live trial showed. So the contract
  says: `cp` the script there and launch the copy with `scriptPath`, with the chain as `args`.
- A command's `allowed-tools` naming `Workflow` is not verified. Orchestrators leave `allowed-tools` out.

## Review focus

1. `bump-version` run in LibKa0s or a generic repo: still runs its own full gate. Pinned in task 3.
2. A battery passed, then `libs/` changed: `ready` says no. Pinned in task 1.
3. A run cut off before the owner answered: the questions are still there and still block. Pinned in task 1.
4. A bumped but untagged addon released again: no second Version History row. Pinned in task 1.
5. A re-check with B14 `owed`: no tag. Pinned in task 1.

## Tasks

### Task 1: `scripts/prerelease.py` and its tests

**Files:** modify `scripts/prerelease.py`, `scripts/test_prerelease.py`.

**Produces** (subcommands; today's no-subcommand facts call keeps working unchanged):

- `ready --repo P [--version X.Y.Z] [--after-bump]`: exit 0 prints `ready`; exit 1 prints `not ready`, then one reason per line.
- `holds --repo P --step ID`: exit 0 prints `holds`; exit 1 prints the reason it does not. Steps as in 6.4.
- `state --repo P`: prints one word, `unbumped|bump-uncommitted|publish|curseforge|record|tag|tag-unpushed|stale`, then a reason line.
- `readme-after-bump --repo P --version X.Y.Z [--date D]`: prints the whole README.
- `questions add|answer|applied|list --repo P`, `waive`, `set-version`, `set-interface`: the only writers of
  `docs/pre-release-checklist/attempt.json`, shape in 4.10.

- [x] Write the failing cases of design 13.3, all of them, over throwaway repos.
- [x] Implement until `python3 scripts/test_prerelease.py` passes, with the old cases still passing.
- [x] Commit.

### Task 2: the frame

**Files:** create `orchestration/CONTRACT.md`, `orchestration/wow-chain.js`, `scripts/test_wow_chain.py`;
create `commands/wow-update.md`, `wow-pre-release.md`, `wow-release.md`, `wow-health.md`,
`wow-curseforge-journal.md`; rewrite `commands/wow-new-addon.md` as a chain; create `commands/wow-scaffold.md`
from its old text.

**Consumes:** task 1's subcommands. **Produces:** the result block (4.5) and orchestrated-mode rules (4.4), named
"Orchestrated mode" in `CONTRACT.md`, which every specialist's section points to.

- [x] Write `scripts/test_wow_chain.py` (13.2), running the script in `node` with stand-in agents.
- [x] Write the script (4.6), then the contract (4.2 to 4.10), then the six orchestrators (5 to 8) and the scaffold (9.4).
- [x] Commit.

### Task 3: release specialists

**Files:** rename `commands/wow-pre-release-check.md` to `wow-release-checklist.md` and rework it (9.1); create
`wow-tag-release.md` (9.7) and `wow-apply-fixes.md` (9.3); modify `profiles/wow/bump-version.md` (9.5),
`commands/finalize.md` and `profiles/wow/finalize.md` (9.6), `commands/wow-automated-tests.md` (6.5).

- [x] Rework each; no gate of today's release path is lost without a named new home.
- [x] Commit.

### Task 4: routine specialists

**Files:** rename `commands/validate-seeds.md` to `wow-validate-seeds.md` and fold its overlay in (9.8); modify
`wow-revendor-libka0s`, `wow-revendor-standards`, `wow-bump-interface`, `wow-test-sim-mode-data`, `wow-readme`,
`profiles/wow/sync-docs.md`, `profiles/wow/issue-audit.md`, `profiles/wow/agent-review.md`,
`agents/wow-standards-audit.md` (9.10); drop `validate-seeds` from `SHARED` in `scripts/check_overlays.py`.

- [x] Add each `## Orchestrated mode` section and argument; the by-hand behavior stays.
- [x] Commit.

### Task 5: `wow-settings`

**Files:** create `commands/wow-settings.md`; delete the three old settings specs (9.9).

- [x] Merge them; walk each old spec section by section and account for every unique instruction.
- [x] Commit.

### Task 6: CurseForge page

**Files:** modify `commands/wow-update-curseforge-project.md`, `scripts/showcase/cfproject.py`,
`scripts/showcase/cli.py`, `scripts/showcase/repo.py` and their tests (7.1, 13.4).

- [x] Failing tests for `ref=`, `readme=` and `approved=`, then the code, then the spec.
- [x] Commit.

### Task 7: the standard

**Files:** every file in design 10.1, in `../WowAddonStandards`, with changelog and version ripple.

- [x] Edit by section id; no id changes meaning; name the replaced rulings (10.2). `scripts/check-standard.sh` passes.
- [x] Commit.

### Task 8: integration (after 1 to 7)

**Files:** create `scripts/test_wow_skills.py` (13.1) and `docs/wow-skills.md` (12); modify `README.md`,
`CLAUDE.md`, `DEPENDENCIES.md`, `docs/ARCHITECTURE.md`, both manifests, `scripts/test_command_specs.py` (13.4),
and leftover references (11).

- [x] Write the registry test, port the old spec tests, then the docs until everything passes.
- [x] Commit.

### Task 10: `wow-debug-coverage` (added 2026-12-28 on the owner's ask, LibKa0s#173)

Runs after task 8 and before the review in task 9. It has its own builder; the integrator does not do it.

**Files:** create `commands/wow-debug-coverage.md`; modify `commands/wow-pre-release.md`, `wow-release-checklist.md`,
`scripts/prerelease.py` and its tests, the registry test and the docs; `releasing-§2` in the standard.

- [x] The specialist, as the issue describes it: `check` (default, read-only on addon code, dated bundle
  `docs/debug-coverage/<YYYY-MM-DD>/`) and `fix` (approved rows only, test first), for one addon, several, `all`
  or LibKa0s, on both clients.
- [x] Pre-release step `debug`, between `seeds` and `sim`, because its fixes touch code the sim and docs steps
  read. It checks and returns gaps as questions; approved ones go back to the same step.
- [x] The next free blocker: a main flow with no trace, or an unsafe line. The next free warning: noise.
- [x] One end-to-end run on BetterWho, the issue's own example, on a branch in that repo, with line counts before
  and after. Not merged. Smoke rows stay blank.

### Task 11: linked README badges (added 2026-12-28 on the owner's ask, LibKa0s#174)

**11a, after task 8 and before the review.** The rule, in both repos, exactly as the issue lists it: License, Standard
and Tests badges are links; Interface and CurseForge Version badges, order, colors and the `<br>` stay. It joins the
same unreleased standard version as task 7, so addons refresh once. The changelog records the owner's ruling.

- [x] Failing tests first: a linked row in `scripts/prerelease.py` and `scripts/showcase/readme.py`, relative
  targets inside a linked image made absolute in the CurseForge description, and the reversed spec assertion.
- [x] The standard, then every spec that repeats the old rule, `wow-scaffold` included. No live text still says
  the badge is not a link.

**11b, after the review and after both upstream branches are merged and pushed**, because addons read the standard
from GitHub. All 22 addons, on branch `feat/2026-12-28-badge-links`:

- [x] Refresh to the new standard (`wow-revendor-standards`, which also fixes retired skill names) and link the
  three badges. No other README change. Fix an addon's own doc test only where it matches the bare badge form.
- [x] The addon's own gate is green, then commit. The addon branches are not merged or pushed, and no CurseForge
  description is synced, without the owner's go-ahead.

### Task 9: review

- [x] Fresh reviewers on both branches: lost behavior, release safety, command and argument agreement, standard against plugin.
- [x] Fix what holds up, rerun every gate, commit.

## Execution record

Every task is done as of 2026-12-28. Both upstream branches are merged and pushed (dev-copilot 3.0.0, standard v2.151.0),
and so are the 22 addon badge branches and BetterWho's debug branch, each on the owner's go-ahead.

- **Task 11b** was applied with one script over all 22 addons, for the parts that had changed: the badge links, the
  retired skill names and the quirks stamps. The full `wow-revendor-standards` sweep was not run in each addon.
- **CurseForge descriptions** are synced for 20 addons. Search Master's waits for its next release, because its README
  describes changes that are not released yet.
