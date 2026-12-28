---
description: Make the code changes the owner ruled in for a Ka0s addon, and nothing else. Takes the accepted code questions from the addon's attempt file (a standards-audit or review row, a failing test, a function above CCN 15, a missing SavedVariables upgrade test), or by hand an audit or review bundle and the ids to fix. For each item it writes the test first, then the fix, then runs the addon's commit gate, then makes one local commit whose subject starts with the item's id. Never picks work itself, never edits a frozen bundle, libs/ or tests/_kit/, and never pushes. A fix that turns out bigger than its row is left undone and handed back as a question.
argument-hint: <bundle> <id>... | rulings=<file>
allowed-tools: [Bash, Read, Edit, Write, Glob, Grep, WebFetch]
---

Fix what the owner accepted in the addon at the cwd, one item at a time.

An audit or a review only reports. This command turns the rows the owner picked into code. The owner picks;
this command never does.

`$ARGUMENTS` is one of:

- **`<bundle> <id>...`** (by hand): an audit or review folder (`docs/audits/<date>`, `docs/reviews/<date>`) and
  the ids to fix, as that bundle writes them. The owner naming an id is the ruling, and it is their ask for one
  local commit per id. A bundle with no id: list its open ids with one line each and stop. There is no "all".
- **`rulings=<file>`**: the addon's attempt file, `docs/pre-release-checklist/attempt.json`. It takes every
  accepted item filed under the step `fixes` that is not applied yet.

Neither, or an id the bundle does not hold: say so and stop. Run the ids you did find only when the owner says so.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`** — print exactly this and stop: "`/dev-copilot:wow-apply-fixes` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`, `kind=addon`** — continue.
- **`profile=wow`, any other kind** — say that this command fixes addons, and stop. A LibKa0s fix also needs its file minors and its own release steps (LibKa0s `docs/releasing.md`).

Then:

1. **The tree must be clean.** `git status --porcelain` must print nothing. Otherwise list the files and stop:
   each item is one commit, and it must not sweep up other work. Never stash or discard.
2. **The branch.** Stay on the current one. By hand on the default branch, say so before the first commit and
   create `feat/<YYYY-MM-DD>-fixes`.
3. **Read the addon's `CLAUDE.md` whole**: its commit gate, its rules and its conventions bind every item.
4. **Run the gate once before changing anything.** Red already: report what fails. Go on only when each failure
   is itself an accepted item; otherwise stop, because a fix cannot be proved on a tree that was red before it.

## Step 1 — Gather the items

Read each item from its source, and read the source in full before the code:

| Item | Id | Where its detail is |
|---|---|---|
| A standards-audit row | the full deviation id (`KICKCD-E-01`) | its row in `02_DEVIATIONS.md`, its evidence in `03_EVIDENCE.md`, its design in `04_TECHNICAL_DESIGN.md`, its step in `05_EXECUTION_PLAN.md` (which may use the short form, `E-01`) |
| A review finding | the bundle's id | `docs/reviews/<date>/01_FINDINGS.md` to `04_EXECUTION_PLAN.md` |
| A failing test or lint finding | `TEST:<suite>:<case>`, `LINT:<file>:<code>` | the question's evidence, then the case itself |
| A function above CCN 15 | `CCN:<file>:<function>` | the function |
| A file `lizard` misread or raised on | `BLIND:<file>`, `CRASH:<file>` | the file; the usual fix hoists a keyed function literal out of a multi-line `for`/`while` header table into a local |
| A missing upgrade test | `B10` | the schema change since the last release tag |
| A test or sim data row | `SIM:<bundle date>:<TS-n>` | that row in `docs/test-sim/<date>/03_FIX_LIST.md` |
| A dead export | `DEAD:<file>:<symbol>` | the question's evidence. Search for uses by name and by string once more before you remove it |

With `rulings=`, list them with `python3 "<root>/scripts/prerelease.py" questions list --repo . --step fixes`
(`<root>` is the detector's `root=`) and take the accepted ones filed under `fixes`. An answer of `no`,
`leave`, `not now` or `never` is not an acceptance. Free text is: build what it says, and when it asks for something
the item does not cover, hand the item back.

Order them so that a fix another one rests on comes first; follow the bundle's own order where it gives one. Then
**re-read each cited `file:line` at HEAD.** When the finding is already gone, change nothing for it and say so with
the line that shows it.

## Step 2 — Fix one item

For each item, in order, finish it before starting the next:

1. **The test first.** Write the case that shows the problem, run it, and see it fail for the reason the row gives.
   - *A failing test:* it is already red. Find out whether the code or the test is wrong. Never weaken, skip or
     delete a case to get to green; when the test itself is wrong, the reason goes in the commit body.
   - *A function above CCN 15:* first pin what it does today with a characterization test that passes before and after.
     Then split it. The behavior does not change, and neither does the threshold: never move code only to hide it from
     `lizard`.
   - *A missing upgrade test (`B10`):* the test is the work. It seeds a store stamped with the last release tag's schema
     version and shaped like that tag's defaults (`git show <tag>:<defaults file>`), runs the migration runner and
     asserts that the player's values arrive at their new paths (`savedvariables-§1`). When it shows a value lost, the
     migration is broken: that fix is a new question, not part of this item.
   - *A dead export:* the suite passing before and after is the test. Remove the symbol and any case that exists only
     to call it.
   - *A documentation-only row:* there may be nothing to test. Say so in the commit body.
2. **The fix.** The smallest change that meets the row, in the addon's own style. When the row cites the standard,
   read that section as it reads now (fetch it from the WowAddonStandards `master`; the session scratchpad holds
   the copy, never the repo), because a bundle can be older than the rule.
3. **What moves with it, in the same commit:** the docs that describe the changed behavior, regenerated inventories
   (`docs/test-cases.md`) and test counts, as the addon's `CLAUDE.md` asks. A change a player can see or feel gets a
   row in `docs/smoke-tests.md` with a **blank Result**. Never write a Result.
4. **The gate**, exactly as the addon's `CLAUDE.md` writes it, through the bounded runner, both client profiles for a
   dual-client addon (typically `~/.claude/dev-copilot/bin/ka0s-bounded lua tests/run.lua`, the same with
   `KA0S_KIT_CLIENT=forever`, and `~/.claude/dev-copilot/bin/ka0s-bounded luacheck .`). A `CCN:` item also needs the function back at
   15 or below, measured by the vendored runner
   (`~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh --suite complexity --no-bundle`), never by
   a bare `lizard`, which is blind in Lua. An exit of 124 or 137 is a run that was cut off, never a pass.
5. **One commit for the item**, its own files staged by name, never `git add -A`. The subject **starts with the
   item's id**: `KICKCD-E-01: stop the notice timer when disabled`. The release checklist finds the fix by that id
   and then reads the cited lines again, so the commit has to leave the rule met there. The session's attribution
   trailers end the message. With `rulings=`, mark the item applied (`prerelease.py questions applied --repo . --id <id>`) and put the
   attempt file in the same commit.

**Hand an item back instead of building it** when:

- the fix turns out **bigger than its row**: it needs a stored-settings change, a new setting, a visible change the
  row did not mention, or files the row never named;
- the cause is in `libs/` or `tests/_kit/`. Those are vendored, and a local patch is reverted by the next copy. The
  fix belongs in LibKa0s;
- the row and the code disagree about what is wrong, or two readings of the row lead to different code.

Undo your own unfinished edits for that item with `Edit` (the tree was clean when it began, so `git diff` shows only
yours), leave nothing of it behind, and return it as a question that says what was found and what you recommend.

**A red gate you cannot clear stops the run.** Leave the edits where they are, list the files, show the real output,
and do not start the next item. The items already committed stand.

## Step 3 — Report

Per item: its id, `fixed` with the commit, `already met` with the line that shows it, or `handed back` with the
question. Then every smoke row added, for the owner to run, and the branch, not pushed. A fixed audit row stays in its
frozen bundle as it was written; `/dev-copilot:wow-release-checklist` closes it (`releasing-§2.B17`) from the commit
and the code.

## Orchestrated mode

With `orchestrated` in the arguments, `/dev-copilot:wow-pre-release` runs this command as its `fixes` step in a
subagent. Read *Orchestrated mode* in `<root>/orchestration/CONTRACT.md` and follow it, and return the result
block. What is particular to this command:

- With no accepted item waiting, return `unchanged`. The first pass of a run usually does.
- Stay on the branch the chain chose.
- A handed-back item is a **new** question with its own stable id (`<ID>:followup`), kind `code`, saved with
  `questions add --step fixes` and committed. When it belongs in LibKa0s it is kind `other` with `changes_files` false,
  and the question says that a yes means reporting it on LibKa0s, which the main session does. The accepted one stays
  open, because its work is not done: say so in both, so an item that blocks a release goes on blocking it.
- An item whose finding is already gone is marked applied, with the line that shows it in `summary`.
- `failed` is for a red gate it cannot clear. List the edited files in `changes`.
- Smoke rows added go in `owner_only`.

## Hard rules

- **Never pick work.** Not another row of the same bundle, not a nearby bug, not a cleanup. Report what you saw.
- **Never edit a frozen bundle** under `docs/audits/` or `docs/reviews/`, not even to tick a box.
- **Never edit `libs/` or `tests/_kit/`.**
- **No new library features.** `/dev-copilot:wow-revendor-libka0s` adopts those.
- **Never mark a smoke check**, and never write an answer for the owner.
- **Never push, merge, tag, bump a version or write to GitHub.**
