---
description: Take a Ka0s addon as far toward a release as Claude can, then hand the owner one list of the rest. An orchestrator, it runs the update steps, the standards audit, accepted fixes, the settings panel review, seed lists, debug coverage, test and sim data, docs, README, the release test battery for the proposed version and the releasing checklist, each in its own subagent, on a work branch. Fixes the routine without asking, stops at most once for rulings, and ends with "Ready" and a proposed version, or with what only the owner can clear. Safe to run again; finished steps are skipped. Never marks a smoke check passed, and never pushes, merges, bumps or tags.
argument-hint: [all | <Addon>...] [perf=<file>]
---

Get the addons named in `$ARGUMENTS` ready to release. With no name, the addon at the cwd.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`**: print exactly this and stop: "`/dev-copilot:wow-pre-release` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`**: continue. `<root>` below is the `root=` it printed.

Read `<root>/orchestration/CONTRACT.md` and follow it. Call the Workflow tool as its section 4 says.

## Chain

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `update` | `wow-update` | its rows, without `tests` | subagents | as in `wow-update` |
| 2 `audit` | `wow-standards-audit` (agent) | | subagent | the standard cannot be fetched |
| 3 `fixes` | `wow-apply-fixes` | | subagent | a red gate it cannot clear |
| 4 `settings` | `wow-settings` | `review` | subagent | a red gate |
| 5 `seeds` | `wow-validate-seeds` | `all-flavors` | subagent | a source or coverage failure |
| 6 `debug` | `wow-debug-coverage` | `check` | subagent | a red gate |
| 7 `sim` | `wow-test-sim-mode-data` | `release` | subagent | a red gate |
| 8 `docs` | `sync-docs` | `no-readme` | subagent | a red gate |
| 9 `readme` | `wow-readme` | `apply commit` | subagent | a red gate |
| 10 `version` | `wow-release-checklist` | `propose` | subagent | never |
| 11 `tests` | `wow-automated-tests` | `release={version}` | subagent, exclusive | the runner cannot run at all |
| 12 `checklist` | `wow-release-checklist` | `commit retail={retail} forever={forever}` | subagent, always | never |

**The order matters.** A new or moved setting changes code that `debug`, `sim` and `docs` read, so `settings` comes
before them. Sample ids are checked against the seed lists, so `seeds` comes before `sim`. An approved
debug line changes code that `sim` and `docs` read, so `debug` comes before both. Docs come after
everything that changes code, test counts or smoke rows. The battery carries the version it is for, so `version`
comes before `tests`. The battery refuses a dirty tree, so the checklist writes its record last.

**A capture the owner took.** With `perf=<file>`, run `wow-perf-analysis` on it in the main session before the chain
starts, and commit its bundle: it measured the addon as it was then. `perf=` takes one addon. Without it, the
checklist says whether a capture is owed. The offline perf suite never stands in for one.

## Questions

**One stop per run**, after the first pass (contract, section 7). Everything in the first column is done
without asking.

| Without asking | In the one list |
|---|---|
| Re-vendoring LibKa0s and the standard | New library features to adopt |
| Interface numbers it is sure of | An Interface number it is not sure of |
| Seeds that earlier rulings already decide | Seeds nobody has ruled on |
| Test and sim data | Sim gaps that would change drawing, storage or settings |
| Docs and README drift with one right answer | Claims it cannot confirm, comment citations, missing sections |
| | Settings to add, move or word better |
| | Debug lines and report sections to add, merge or remove |
| | Code changes: from the audit, a failing suite, a function that is too complex, a missing upgrade test |
| | The version, when the addon has no release tag yet |

Show functions over the complexity limit as one group with one answer. The answers are committed, and the chain
runs once more. What that second pass finds goes in the end report, not in a second stop. Findings that do not block
the release never hold the battery back.

Settings never block the release by themselves, and one question covers a whole tab's wording. A `leave` keeps a tab as
it is for this release.

Smoke checks are never marked passed here, only listed. New settings, seeds, debug lines, sim data or library changes can add smoke
rows with a blank Result, and those block, so expect a second run after the owner has tested in game.

## Ends

- "Ready. Proposed version X.Y.Z." With the reason for the number, the warnings, and "Next: `/dev-copilot:wow-release`".
- "Here is what only you can clear." Smoke rows with `file:line`, the capture, unanswered questions that block, open
  high bugs, and apart from them the small leftovers, which a `leave` closes. Then: "Run `/dev-copilot:wow-pre-release` again when they are done."
- "Stopped at `<step>`", with the real output and what is already committed. The battery ends here only when it is
  still red after the second pass.
