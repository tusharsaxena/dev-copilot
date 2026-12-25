# bump-version — WoW overlay

Applies when `dev-copilot-profile` prints `profile=wow`. A Ka0s release bumps the TOC and the
addon's constants, rolls the release history into the README's `## Version History` table for an
addon (or `CHANGELOG.md` in a Ka0s-owned library repo, the only place `documentation-§1` permits
one), and is gated on the full four-suite battery with zero functions above CCN 15, no file
`lizard` was blind in (`blindFiles` 0) and no file `lizard` raised on (`crashedFiles` 0, kit 41+).
In an addon, the first gate of all is the pre-release check (`releasing-§2`, `releasing-§4` step 4;
Step 0b, under `extra`): any blocker refuses the bump before a version is even asked for, its warnings
are shown, and its proposed version is the default when the owner names none (`current-version`).
Before the battery it also asks whether the addon's test-mode data and simulator scenarios are still
current (`preview-mode`, *Kept current at every release*) and records the answer (Step 1b, under
`extra`), then prints how many UI commits landed since the showcase captures (Step 1c,
informational). Each section below attaches to the `<!-- overlay: <id> -->`
marker of the same id in `commands/bump-version.md`.

**Repo kind** comes from the detector's `kind`: `addon` (a root `.toc` with `## Interface:`) or
`library` (LibKa0s and its kin — `library-stack-§7`'s applicability list). Where a section below
says "addon" or "library", that is the switch. **`kind=standards` / `kind=tooling`**
(WowAddonStandards, the dev-copilot plugin repo, Ka0sAddonsCommonTasks) are documentation-and-tooling repos
with no TOC and no vendored runner: this overlay does not apply to them — follow the generic spec.

Step numbers below are the base spec's: 1 version, 2 gate, 3 references, 3b summary, 4 update,
5 report. The overlay adds 0b (the pre-release check, between Step 0 and Step 1), 1b and 1c. Step 6 (commit/tag/push) does not run in a WoW repo (see `no-commit`).

## current-version — replaces

Replaces items 1 and 2 (where to find the current version, and where the proposal comes from);
items 3–4 stand as written, so the owner still confirms or names another version.

1. Find the current version. Check, in this order: the `.toc` file's `## Version:` line, then any
   `local VERSION = "..."` / `MAJOR_VERSION` constant in the code, then the README's "Version"
   mention.
2. **The proposal is the pre-release check's** (`releasing-§3`). In an addon, take Step 0b's
   `Proposed version` line as it stands: the version, its level and the commits that set it, and put
   those in item 3's `[reason]`. Never derive a second proposal from the commits here; two proposals
   for one release is one too many. When the check proposed nothing (the addon has no
   `<X.Y.Z>-release` tag yet, so the first version is the owner's), say so and ask the owner to name
   the version, with no default. In a library (`kind=library`, where Step 0b does not run), the base
   spec's item 2 stands as written.

## gate — replaces

### Step 2 — The release gate (all four suites; STOP on any failure)

A release is gated on **all four** suites plus **zero functions above CCN 15**, measured sighted
(`blindFiles` at 0) and no file `lizard` raised on (`crashedFiles` 0, kit 41+) (`automated-tests-§3`,
*The release gate*). This runs **before any file is
edited**, so a failed gate leaves the repo exactly as it was found.

In an addon this battery is the second gate, not the first: Step 0b's pre-release check has already
passed by the time it runs. It is also where `releasing-§2.B4` is decided, **both halves**. Step 0b
leaves B4 to this step rather than running the addon's commit gate itself, because this battery is a
superset of that gate (the same `luacheck` and the same headless suite under each client profile,
plus perf and complexity). That is how lint and the tests run **once** per release, not twice. A
failure here is a B4 block, and it is reported in the table below.

This is **not** the commit gate and **MUST NOT** become one. Commits stay gated on lint + the harness
only (`testing-§4`), the runner's own exit code is unchanged, and `perf`/`complexity` still never fail
a run — the threshold lives here, in the release command, read off the manifest the run already
writes. A release has no `--no-verify`, which is exactly why a threshold is safe at this checkpoint
and corrosive at the other one.

1. **Run the full battery**, tagged with the version from Step 1:

   ```sh
   ~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh --release X.Y.Z
   ```

   **Every run goes through the bounded runner.** Prefix each command with `~/.claude/dev-copilot/bin/ka0s-bounded` (e.g. `~/.claude/dev-copilot/bin/ka0s-bounded lua tests/run.lua`). It caps process memory, process-tree memory and wall-clock time, and queues on a machine-wide slot pool, so running several repos' suites **in parallel** is fine — the pool, not you, decides how many run at once. The plugin's `PreToolUse` hook refuses an unbounded `lua tests/run.lua` / `tests/perf.lua`, `run-automated-tests.sh`, `luacheck` or `lizard` (a repo whose `tests/_kit` is kit revision 23+ self-bounds its Lua runs and is let through). A run that exits **124** hit the time limit and **137** was killed, most likely by the memory limit — report either as exactly that, never as a test failure or a pass.

   Use the **vendored** runner — never the four tools invoked separately, and never a hand-assembled
   equivalent. If the runner is **missing**, the addon has not adopted `automated-tests`: stop, say so,
   and tell the user adoption is its own change. Do not improvise a gate from loose tool invocations
   (and do not fall back to the generic `/dev-copilot:run-tests` battery).

   **A `retail+forever` addon runs the battery under both client profiles** (`clients-§6`). Resolve the
   addon's Clients value first with `python3 "<root>/scripts/roster_clients.py" <AddonFolder>` (`<root>` is
   the detector's `root=`). On `retail+forever`, the run above is the **Retail** profile (the kit's default,
   `KA0S_KIT_CLIENT=retail`) and is the one release bundle. Then run the headless suite again under the
   other profile, bounded:

   ```sh
   KA0S_KIT_CLIENT=forever ~/.claude/dev-copilot/bin/ka0s-bounded lua tests/run.lua
   ```

   Both profiles must be green (0 failed) or the release stops. This second run writes no bundle, so the
   trend line is not forked. The gate table below is read from the Retail run's manifest, plus a
   **Forever tests** row (`0 failed` from the second run). For `retail` and `retail-pending` addons, and
   when the roster resolve exits non-zero, behaviour is unchanged: one run, no Forever row (say which
   when the resolve failed). On `forever` the one run above carries `KA0S_KIT_CLIENT=forever` and is
   the release bundle; no Retail run is made and the gate table has no separate Forever row.

   **The Interface line was already checked**, in an addon, by Step 0b's `releasing-§2.B5`, which
   refused the bump if a slot was stale or could not be determined. Carry its evidence forward and **do not resolve the Live
   numbers a second time**. The rule it applied, kept here for a library and as the reference:

   **Check the Interface line against the Live numbers** for a `retail+forever` addon: the TOC must read
   `## Interface: <retail>, <forever>`, Retail first, and each slot must equal the current Live value
   (resolve them as `/dev-copilot:wow-bump-interface` Step 2 does; ask the owner when not certain, never
   guess). A one-number line is a finding for a `retail+forever` addon, and a stale slot is reported but is not
   this command's to fix: it is `/dev-copilot:wow-bump-interface`'s. A `forever` addon's TOC reads one
   number, the Forever one, equal to the current Live Forever value, with the Forever load-gating lines
   the roster names; a Retail number there is a finding.

2. **Evaluate the gate from `docs/automated-tests/<stamp>/manifest.json`** — read the file, do not
   infer from console text. All six conditions must hold:

   | Gate | Condition |
   |---|---|
   | Lint | `suites.lint.status == "pass"` — which already means **0 warnings and 0 errors**, since `luacheck` exits non-zero on either |
   | Tests | `suites.tests.status == "pass"` **and** `suites.tests.failed == 0` |
   | Perf | `suites.perf.status == "pass"` |
   | Complexity | `suites.complexity.status == "pass"` |
   | CCN | `suites.complexity.warnings == 0` — no function above CCN 15 (from kit revision 35 the runner passes `lizard` `-L 1500`, so a warning is a CCN finding and never a length one: `automated-tests-§3`, *What a complexity warning means*) |
   | Sighted | `suites.complexity.blindFiles == 0` and, where present, `suites.complexity.crashedFiles == 0` — `lizard` saw every function and did not raise (`automated-tests-§3`, *The complexity gate is sighted*) |

   **Print `blindFiles` whatever it is**, in the gate table's Detail column, on a pass as well as a
   refusal: it is the one figure that says the CCN row measured every function. On kit revision 35 or
   later a mismatch already makes `suites.complexity.status` a `fail`, so both rows fail together;
   above 0, name every blind file the run listed (its console line `lizard blind in N file(s): …`, and
   the **Not sighted** line at the top of `RESULTS.md`'s watch list), since the manifest holds only the
   count. A manifest with **no** `blindFiles` field was written by a kit older than revision 35: its
   complexity figures are **unsighted** and undercount whatever `lizard` dropped, so the Sighted row is
   **NOT EVALUATED** and the remedy is `/dev-copilot:wow-revendor-libka0s`, never a local scanner.

   **A crashed run** (kit revision 41+: `lizard` raised, or was bounded) already fails the Complexity
   row on `suites.complexity.status`. On that run the **CCN** row and the **Sighted** row both read
   **NOT EVALUATED**, never PASS: the runner zeroes every CCN figure and skips the parity check, so
   `warnings` 0 and `blindFiles` 0 are zeroed or skipped, not measured. Print `crashedFiles N` with
   the file names from the console line `lizard raised on N file(s): …` and from the
   `Not measured — lizard raised` line that leads `RESULTS.md`'s watch list. A whole-tree crash no
   single file reproduces leaves `crashedFiles` 0 with the status still `fail`; it is equally NOT
   EVALUATED. A manifest without the `crashedFiles` field predates kit 41: print `crashedFiles —`,
   and the remedy for a stale kit is `/dev-copilot:wow-revendor-libka0s`. The usual fix for a crash is
   to hoist a keyed function literal out of a multi-line `for`/`while` header table into a local
   first (the `automated-tests-§3` hazard row), never a local scanner.

3. **A `skip` is not a pass.** A suite that did not run cannot satisfy its gate: a release claiming
   zero CCN > 15 on a run where `lizard` never executed is an unmeasured claim. Report it as
   **NOT EVALUATED** — visibly distinct from FAILED — name the tool and the install command from
   `DEPENDENCIES.md` (`pipx install lizard`, `sudo luarocks install luacheck`, a Lua 5.1 interpreter),
   and stop.

   **One narrow exception:** `perf` skipped because the addon ships no `tests/perf.lua` — nothing was
   there to run. That passes the gate and **MUST** be stated as such in the Step 5 report and the
   release notes. A perf skip for any *other* reason (no interpreter) is NOT EVALUATED and stops.

4. **On any failure or non-evaluation: STOP.** Change nothing — no version string, no README, no
   CHANGELOG, no `RESULTS.md` beyond the row the run itself wrote. Do not tag, do not commit, do not
   push. A partial bump is worse than a clean refusal, because the next attempt starts from a state
   nobody chose.

5. **Report every failed gate, not the first.** Evaluate all six and print the full picture, so a
   release blocked for a lint error that also has four failing tests and a CCN 62 function is
   understood once rather than across three rounds. Use this shape:

   ```
   RELEASE GATE FAILED — version NOT bumped (still X.Y.Z)

   | Gate       | Result       | Detail                                          |
   |------------|--------------|-------------------------------------------------|
   | Lint       | PASS         | 0 warnings / 0 errors in 24 files                |
   | Tests      | FAIL         | 3 failed of 689                                  |
   | Perf       | PASS         | 6 scenarios                                      |
   | Complexity | PASS         | ran; lizard 1.17.31                              |
   | CCN <= 15  | FAIL         | 14 functions over 15, max CCN 33                 |
   | Sighted    | PASS         | blindFiles 0, crashedFiles 0                     |

   Failing tests:
     - <case name>  (tests/test_ledger.lua:212)
     ...
   Functions over CCN 15 (worst first):
     - Database:QueryList  CCN 33  core/Database.lua:90
     ...
   Bundle: docs/automated-tests/<stamp>/  (written; it is the evidence for this refusal)

   Nothing was modified. Fix the above and re-run /dev-copilot:bump-version.
   ```

   Name **every** failing test case and **every** function over CCN 15 with its file:line and CCN,
   worst first — a count alone sends the user back to the bundle to find out what to do, and the
   command has already read it.

6. **Only when all six pass**, print a one-line `RELEASE GATE PASSED` with the same table and
   continue to Step 3. The bundle is written either way: it is the evidence for the decision, and a
   refusal with no record is not reviewable. There is no "release ungated" option in a WoW repo.

## targets — replaces

Search the addon root recursively (skip `libs/`, `Libs/`, `.git/`, `node_modules/`) for the
**current** version string. Targets to check explicitly (don't rely on the regex search alone for
these — verify each):

**Code & TOC**
- `## Version:` line(s) in every `.toc` (including per-flavor variants: `*_Mainline.toc`, `*_Cata.toc`, etc.)
- `VERSION =`, `ADDON_VERSION =`, `MAJOR_VERSION =`, `MINOR_VERSION =`, `version = ` in `.lua`
- Any string literal matching the current semver in `.lua` and `.xml`

**README**

The README's shape is `/dev-copilot:wow-readme`'s (`<root>/commands/wow-readme.md`), the one home for the README rules; this command edits only the parts below, in that shape, and checks nothing else in the README.

- The "Version" heading or text mention near the top
- **Shields.io badge URLs** that include the version. Common shapes:
  - `https://img.shields.io/badge/version-X.Y.Z-...`
  - `https://img.shields.io/curseforge/v/<id>` (auto-derived — leave alone)
  - `https://img.shields.io/github/v/release/<owner>/<repo>` (auto-derived — leave alone)
  - Manually-pinned badges with the version in the path or `?label=` parameter
- **A `## What's new in X.Y.Z` section — DO NOT create one, and do not roll one forward.** `documentation-§1` dropped it at standard v2.42.0: its content was defined as a copy of the top `## Version History` row, so it could only ever be in sync or in breach. If a README still carries one (or a `## What's New` / `## Latest release` variant), leave it byte-for-byte alone and report it for Step 5 as a `documentation-§1` violation whose fix is deletion — removing it is `/dev-copilot:wow-readme`'s job (run on its own or through `/dev-copilot:sync-docs`), not a release edit.
- **"Version History" table** at the bottom of the README — this lists OLD versions as facts, not "the current version". Add a NEW row for the new version with an auto-generated summary of changes since the last version bump (see Step 3b). Do NOT rewrite existing rows. **The new row's Highlights cell is BULLETED**: every highlight carries a `- ` prefix and highlights are separated by `<br>` (`documentation-§1` item 11, standard v2.55.0), including when there is only one. Markdown renders no `<ul>` inside a table cell, so the literal hyphen is the mechanism. Writing the row unbulleted re-introduces the shape the whole table was just re-punctuated out of, and the next audit reads the new shape as the deviation.
- **Two things in the README this command MUST NOT touch while it is in the badge row.** The **standard badge is not a link** (`documentation-§1`) — it is the bare `![Standard](https://img.shields.io/badge/Ka0s-WoW_Addon_Standard-yellow)`, it carries no version, and it must be left exactly as found: never re-wrapped in `[…](https://github.com/tusharsaxena/WowAddonStandards)` as a tidy-up. And the README carries **no bundled-library inventory** — no `## Libraries`, `## Bundled libraries`, `## Libraries and credits`, `## Credits and libraries`, no library list in the intro prose, and no `Bundles [LibKa0s] …` sentence — so a release never adds one, and never "refreshes" a vendored-library version there. If one exists in the repo, leave it and report it (anti-pattern #58); removing it is `/dev-copilot:wow-readme`'s job (run on its own or through `/dev-copilot:sync-docs`), not a release edit.

**Other docs**
- `CLAUDE*.md` mentions of the version — with one **explicit exception**: the root `CLAUDE.md`'s `LibKa0s` provenance line, `Bundles [LibKa0s](https://github.com/tusharsaxena/LibKa0s) vX.Y.Z (MIT).`. That `vX.Y.Z` is the **vendored library's** tag, not the addon's, and it is the input the consumer-side vendored-payload gate reads (`testing-§11`; it lives in `CLAUDE.md` rather than `README.md` since LibKa0s v1.8.1 / kit revision 9). Rolling it to the addon's new version silently makes the gate compare against a tag the repo never vendored. Leave it alone and report it as "skipped — LibKa0s vendored tag, not the addon's version". It only moves on a re-vendor, in the same commit as the bytes.
- `ARCHITECTURE*.md` mentions
- `CHANGELOG.md` — **only in a Ka0s-owned library repo**, where it gets a full entry for the new release (see Steps 3b and 4). In an **addon** repo `documentation-§1` forbids it at root and this command never writes one; a `CHANGELOG.md` found at an addon root is **reported, not filled** (Step 4). Do NOT rewrite past entries.
- `.pkgmeta` if it pins a version explicitly

**Generated docs (do NOT hand-edit — one gets regenerated by the release run)**
- `docs/automated-tests/RESULTS.md` and every `docs/automated-tests/<run>/` bundle — produced by the vendored runner. Never hand-edit a number in either; a fresh record is produced by re-running the tool (the Step 2 run, written up in the `extra` *Write up the release run* step), and a bundle is frozen once written.
- `docs/test-cases.md` — the generated inventory. Regenerated by the runner, never edited.

**Auto-substituted (do NOT touch)**
- `## Version: @project-version@` (BigWigsMods packager substitution) — leave alone, version comes from git tag at build time
- Auto-derived shields badges (CurseForge, GitHub release) — leave alone
- Note any of these to the user as "skipped because auto-derived"

Report the full list of matches **before** editing.

## since — adds

- Item 3's `<files-from-Step-3>` are the TOC / `.lua` / README files the `targets` search found.
- **In an addon**, item 4's fallback date is instead **the date in the row above the new one in the
  README's Version History table** (`git log --since=<date>`); in a library it stays the newest
  CHANGELOG entry's date.
- In item 5 (no `since` found), also leave the existing README section and the new row's summary
  alone.

## material — adds

On item 3 (a populated `## [Unreleased]`): reading it is always allowed; whether anything is
written **back** to it is Step 4's repo-kind question (`history`), and in an addon repo the answer
is no.

## release-notes — replaces

One pass over the release's changes, written up at **two granularities**:

- **Full list** — every user-relevant change since the last release. Feeds a library repo's
  CHANGELOG entry (Step 4); in an addon repo it is still collected, because it is what the
  highlights are drawn from, but it is not written anywhere on its own.
- **Highlights** — the 3–5 changes a user actually cares about. Feeds the README's Version History
  row (Step 4), where each one is written with a `- ` prefix and joined to the next with `<br>`.

**Write the full list** (a library repo's CHANGELOG entry; in an addon, the pool the highlights come
from):
- Group by category in this order: **Added**, **Changed**, **Fixed**, **Removed**, **Deprecated**,
  **Docs**, **Internals**. Skip empty categories.
- Cover every user-relevant change — this list is exhaustive where the highlights are selective.
- Past tense, user-visible language ("Added /foo command", "Fixed taint regression on
  PLAYER_REGEN_DISABLED") — not commit-message phrasing.
- Roll up genuine trivia (whitespace, lint, formatting, dependency bumps) into a single "Internals"
  bullet.
- No commit hashes, PR numbers, or author names.

**Write the highlights** (for the README):
- 3–5 bullets, drawn from the full list — the headline features and the fixes users were waiting on.
  Not a second derivation from git.
- Same past-tense, user-visible voice. One line each, no sub-bullets.
- If the release is purely internal (no user-visible change), say so in one line rather than padding
  with trivia.
- For the Version History table cell, join the highlight bullets with `<br>` so the cell stays one
  row. Example: `Added /foo command<br>Fixed taint on combat exit<br>Updated deDE locale` (each
  carrying its `- ` prefix per the `targets` rule).

## update — adds

The classic false matches in an addon are an Interface number, a library version, or a Lua version
requirement — don't replace `1.0.0` in any of those.

**Then run the de-AI pass over what you just wrote.** `documentation-§1` MUSTs a **de-AI writing
pass** on every `README.md` edit (anti-pattern #77): run the `/humanize` skill, or audit against a
published AI-writing pattern catalog, and fix what it finds **before** the change is committed.

It binds the README alone — the `CHANGELOG.md` entry in a library repo is a contributor-facing file
and is exempt — and here it binds the text **this command authored**: the new Version History row's
highlights cell, and the perf-skip sentence when Step 2 recorded one. Release-notes bullets are where
the tells cluster hardest, because they are generated from a git log: `**Bold lead.**` openers on
every bullet, three-item rhythm whether or not the release had three parts, and "significantly
improved" where a number belongs. Fix them before the commit, and say in the Step 5 report that the
pass ran.

## history — replaces

For the README **"Version History" table** (addon): insert a NEW row at the top (or wherever the
table is ordered to put the latest), with the new version, today's date if the table has a date
column, and the `<br>`-joined highlights in the release-notes cell. Do NOT modify existing rows.

### Where the release history goes: `CHANGELOG.md` is a library file, not an addon file

`documentation-§1` settles this in both directions, and the answer differs by repo kind. **Establish
which kind you are in before writing any history** — the detector's `kind` (`addon` / `library`),
which is the same test the rest of the plugin uses.

**In an addon repo — a root `CHANGELOG.md` is FORBIDDEN.** The player-facing history already has one
mandated home, and it is the one this command rolls: the README's `## Version History` table
(`documentation-§1`, item 11). A second history is exactly the drift the never-a-fourth-root-doc rule
exists to prevent. So:

- **Never create one**, as before. (The generic "offer to create `CHANGELOG.md`" does not apply.)
- **Never fill one that exists**, which is the change. If a root `CHANGELOG.md` is present, leave it
  byte-for-byte alone and record it for the Step 5 report as a `documentation-§1` violation, naming
  the fix: fold anything user-facing into `## Version History` and delete the file. Filling it every
  release is what kept the contradiction alive and invisible — the file stayed current, so nothing
  ever read as broken.
- **`docs/CHANGELOG.md` is not a compliant relocation** (`documentation-§3`) — it is the same second
  history one directory down. Report it the same way.
- Do **not** delete it here. This command bumps a version; deleting a root doc is a change the user
  makes deliberately, and it needs the fold-forward first.

**In a Ka0s-owned library repo — a root `CHANGELOG.md` is REQUIRED**, and this step writes it.
`testing-§10`'s versioning suite MUSTs that the changelog account for the version every file is at,
and it has nowhere else to look: a library ships no player-facing README with a `## Version History`
table to carry the history instead. Write a full entry for this release — `## [X.Y.Z] — YYYY-MM-DD`
with today's date, followed by the Step 3b **full list** grouped by category. If an "Unreleased" or
`## [Unreleased]` header exists, that entry becomes this one (retitle it and merge its existing
bullets in — see Step 3b). Follow the file's established formatting (Keep a Changelog style, link
refs at the bottom, etc.) rather than imposing a new one; if the file maintains comparison links, add
one for the new version. It stays at **root**, where the versioning suite reads it. Do NOT rewrite
past entries. The entry ends with the Step 1b answer, directly after the release-gate line (LibKa0s
`docs/releasing.md` step 7):

```text
Preview and simulation re-look: <answer> — <files, commits or reason>.
```

In an addon, nothing about Step 1b goes into the README Version History row; its answer lives in the
release bundle's `ANALYSIS.md`.

## extra — adds

### The pre-release check (Step 0b)

*Runs after Step 0, before Step 1. Addons only (`kind=addon`).*

The standard's release order puts the check before the bump (`releasing-§4`, steps 2 and 4: the check
precedes the bump, and the bump runs it first), and every blocker it lists means no version bump
(`releasing-§2`). So this is the bump's **first gate**: it runs
before the version is asked for, before Step 1b's question and before the Step 2 battery, and a
blocked check leaves the repo exactly as it was found, apart from the check's own record.

**In a library (`kind=library`)**, skip this step and say so in one line: LibKa0s releases by its own
`docs/releasing.md` (`releasing-§7`), and the check refuses a library.

**The `interface=<retail>` argument.** In an addon, Step 1's argument parse also accepts one token
`interface=<retail>` (e.g. `interface=120107`; matched case-insensitively, the value a 6-digit number,
anything else is the error Step 1 names) and does not take it for a version. It is the owner's confirmed
Live Retail interface number for `releasing-§2.B5`: the check reports B5 `not evaluated` (which blocks)
and names the number to confirm when it cannot determine the Live number itself, and the confirmed
number passed here is then B5's evidence. Pass it on to the check unchanged. In a library the token is
refused as Step 1 refuses any unknown word.

**Run it.** Read `<root>/commands/wow-pre-release-check.md` and follow its Step 0 to Step 3, its
report and its *The record* for the repo at the cwd only (no other scope applies here), with
`interface=<retail>` as its argument when this run was given one, and never `commit`. Its rules hold
unchanged: it is read-only apart from the day's `docs/pre-release-checklist/<YYYY-MM-DD>/` record, it
files no GitHub issue, the checklist is the fetched `releasing-§2`, every `pass` carries evidence, and a blocker
that is `not evaluated` blocks. Three ids are owed to later steps of this command, and one to a step
after it, rather than evaluated now; the report says which step owns each, and none of them blocks the bump:

- **`releasing-§2.B4` (the four-suite battery):** `owed — Step 2`. Do **not** run the addon's commit
  gate here. Step 2's battery runs the same `luacheck` and the same headless suite, under each client
  profile, plus perf and complexity, so running the commit gate here as well would run lint and the
  tests twice for one release. Step 2 decides both halves of B4.
- **`releasing-§2.B12` (the version named everywhere):** `owed — Step 4`, as the check reports it before
  any bump.
- **`releasing-§2.B15` (the test and sim re-look):** `owed — Step 1b`, which asks it and records the
  answer in the release bundle's `ANALYSIS.md`.
- **`releasing-§2.B14` (the CurseForge page matches the repo):** `owed — after the bump
  (wow-update-curseforge-project apply)`. The description is a copy of the merged README and Step 4
  adds its Version History row, so B14 can only pass once the bump commit is on the default branch and
  pushed and `/dev-copilot:wow-update-curseforge-project apply` has synced it (`releasing-§4`, owner
  ruling of 2026-12-26). An addon not published on CurseForge keeps the check's `n/a`.

**Reuse a report from this conversation** only when all of these hold: `/dev-copilot:wow-pre-release-check`
ran earlier in this conversation against this addon, `git rev-parse HEAD` is the commit that report
names, `git status --porcelain -- . ':!docs/pre-release-checklist/'` is empty, today's record folder
exists, and the standard version it names is still the current one.
Then print that report again, say it was reused and from which HEAD, and skip the re-run. Anything
else re-runs the check. A report the check ran with B4's commit gate included is still reusable; B4
is decided in Step 2 either way.

**Blocked: refuse the bump.** When the verdict is *blocked*, print the check's report, then:

```
PRE-RELEASE CHECK BLOCKED — version NOT bumped (still X.Y.Z)

Blocking: releasing-§2.B<n> <check> — <fix>
          ...
Next: <the check's Next line>

Nothing was modified but the check's record, docs/pre-release-checklist/<YYYY-MM-DD>/ (02_OWED.md lists
what blocks). Clear the blockers and re-run /dev-copilot:bump-version.
```

and stop. Name **every** blocking id with its fix, not the first. Do not ask for a version, do not
ask Step 1b's question, and do not run the battery: nothing is written but the check's record, not even a bundle. There is no
*bump anyway*: a blocker is cleared by its fix, and smoke rows (B7, B8) only by the owner running or
ruling them.

**Ready: show the warnings and go on.** When the verdict is *ready*, print every `releasing-§2.W<n>`
row with its state and evidence, under the heading `Warnings (the owner decides; the bump goes on)`.
Warnings never stop the bump and are never answered for the owner. Then carry three things forward:

- the **proposed version** line, which is Step 1's default when `$ARGUMENTS` named no version
  (`current-version`, item 2);
- the **B5 evidence** (the owner's `interface=<retail>` when it was the evidence), which answers Step 2's
  Interface check;
- the **verdict line and the warnings**, which the Step 5 report repeats.

**When `$ARGUMENTS` named a version**, the check still runs in full. The owner's number stands; when it
differs from the proposal, print both in one line (`Named A.B.C; the check proposed D.E.F (<level>,
<commit>)`) and go on. The proposal is advice and the owner decides (`releasing-§3`).

### The preview and simulation re-look (Step 1b)

*Runs after Step 1, before the Step 2 gate.*

`preview-mode`, *Kept current at every release*, wants a release to look again at the data an addon
draws when nothing real is happening: its test-mode placeholders and its simulator scenarios. This
step asks the owner that question and records the answer.

**Why before the gate.** A "stop" answer must leave the repo untouched, and the Step 2 battery writes
a release bundle whatever its verdict. A release bundle frozen without `ANALYSIS.md` breaches
`automated-tests-§5`, so the question comes first, while nothing has been written yet.

**In an addon (`kind=addon`), discover first.** Work over tracked files (`git ls-files`) outside
`libs/`, `Libs/`, `tests/_kit/` and `docs/`, and list the paths found in three groups:

- **Test-mode data:** files whose names match `(?i)(preview|testmode|test_mode|sample|placeholder|demo)`,
  plus files outside `tests/` that hold a placeholder table
  (`grep -lE '^\s*(local\s+)?[A-Z_]*(SAMPLE|PLACEHOLDER|PREVIEW|FAKE|DEMO)[A-Z_]*\s*='`).
- **Simulator:** files whose names match `(?i)sim`, and any file containing
  `LibStub("LibKa0s-Sim-1.0"`.
- **Suites:** `tests/test_*preview*.lua`, `tests/test_*testmode*.lua`, `tests/test_*sim*.lua` and
  `tests/sim_support.lua`.

For context, take `<since>` from `git describe --tags --abbrev=0`, or, with no tag, the date of the top
row of the README's `## Version History`. Then give two counts: commits since `<since>` that touched
`core/`, `modules/` or `settings/`, and commits since `<since>` that touched the listed files. A wide
gap between them is the thing the owner is being asked to judge.

**Ask the owner** with `AskUserQuestion`. Name `preview-mode`, *Kept current at every release*, and
its three checks, one line each:

- **coverage:** every display element the release adds or changes is in the placeholder data, and
  every new event-driven feature is in a scenario step (or the scenario list says why not);
- **currency:** data naming game content (ids, names, the season's dungeons, level and item-level
  ranges) matches the season and patch the TOC `## Interface:` targets;
- **fidelity:** the data and scenarios still drive the current render path, verbs and UI, with no
  dead field, removed option or vanished control.

Show the discovery list with it. The options:

- **Current:** proceed.
- **Refreshed:** proceed. The owner confirms or names the commits that refreshed the data; offer the
  ones since `<since>` that touched the listed files.
- **Stale, stop now:** stop here and modify nothing. Print the files to refresh, then
  `Nothing was modified; refresh, then re-run /dev-copilot:bump-version`. Name
  `/dev-copilot:wow-test-sim-mode-data` as the command that inventories the gaps and refreshes the data;
  this step only asks, and never runs that inventory itself.
- **Release anyway (Deferred):** proceed. Ask for the reason and an optional issue number.
- **Not applicable:** offered only when discovery found nothing, and taken only after the owner
  confirms the addon has no positionable display and no simulator. If the owner does not confirm, they
  name the files the heuristic missed, those join the list, and the question is asked again.

An empty list is never silently Not applicable: the question is always asked. The owner may also
correct the list (add a missed file, drop a false match), and the corrected list is the one recorded.

**In a library (`kind=library`)**, ask only when `git diff --name-only <last tag>..HEAD` touches
`LibKa0s/Sim*.lua` or a file defining `TestStrip` (`grep -l TestStrip LibKa0s/*.lua`). Then list those
files plus the fixtures, suites and `docs/api/` folders LibKa0s `docs/releasing.md` step 5 names, and
ask with the same options minus Not applicable. Otherwise record *Not applicable — this release did
not change Sim or the strip* without asking, and say so in the Step 5 report.

**When the run cannot ask** (non-interactive, no `AskUserQuestion`), stop before Step 2 and say why.
Never assume an answer.

Where the answer goes: an addon's goes into the release bundle's `ANALYSIS.md` (*Write up the release
run*, item 1); a library's goes into this release's `CHANGELOG.md` entry (`history`). Nothing goes
into an addon's README Version History row.

### The showcase staleness line (Step 1c)

*Runs after Step 1b, before the Step 2 gate. Addons only (`kind=addon`).*

This step only informs. It is **never a gate**: whatever it finds, the release goes on, and it never
asks the owner anything. It tells the owner how far the addon's UI has moved since the showcase
captures were taken.

Run `ka0s-showcase staleness <root>` (Bash; if the bare name is not found,
`"${CLAUDE_PLUGIN_ROOT}/bin/ka0s-showcase"`). It reads `media/screenshots/showcase.json` from the working
tree and prints JSON `{present, commit, date, ui_commits}`, where `ui_commits` counts the commits from
`capture.commit` to `HEAD` that touched `core/`, `modules/`, `settings/`, `ui/` or any `*.xml`, excluding
`libs/` and `tests/`.

- **`present` is false** (the addon has no showcase): skip this step silently. Print nothing and record
  nothing.
- **Otherwise print** `Showcase: captured at <commit> (<date>), N UI commits since`.
  - **N > 0:** add a nudge: `Re-run /dev-copilot:wow-screenshot-showcase to refresh the screenshots.`
  - **N = 0:** print the line alone.
- **The script exits non-zero** (unreadable `showcase.json`, a `capture.commit` that does not resolve,
  no script): print `Showcase: staleness unknown (<first error>)` and go on.

Record the printed line, and the nudge when there is one, in the release bundle's `ANALYSIS.md` under a
`## Showcase` heading (*Write up the release run*, item 1), and repeat it in the Step 5 report. It never
goes into the README Version History row or the release notes.

### The perf-skip exception goes into the release notes, not just the chat

*Runs in Step 4, right after `history`.*

Step 2 item 3 makes it a **MUST** that a `perf` gate satisfied by the no-scenarios exception "be
stated as such in the Step 5 report and the release notes" (`automated-tests-§3`). Step 5 is the chat
report and it scrolls away; **Step 4** is the one that authors the release notes, so this is where
the obligation is discharged. Do not leave it to Step 5 alone.

When Step 2 recorded the perf gate as passing because **the addon ships no `tests/perf.lua`**, the
release notes carry **one sentence** saying so — in whichever release-notes home this repo kind has
(see `history`, *Where the release history goes*):

- in an **addon** repo, the new **`## Version History`** row's highlights cell;
- in a **library** repo, this release's **`CHANGELOG.md`** entry.

Use this substance, adapted to the file's voice:

> Verified against lint, tests and complexity. This addon ships no `tests/perf.lua`, so the perf suite was skipped rather than measured — the release gate covered three suites, not four.

Rules for that sentence:

- **It is a note, not a highlight.** Put it on its own line at the end of whichever body Step 4
  wrote — not as one of the 3–5 highlight bullets, and not in the Version History row's
  `<br>`-joined cell. It describes how the release was *verified*, not what changed since the last
  one, and Step 3b's rule that every bullet trace to a real commit does not apply to it.
- **Write it only when the exception actually fired.** A release where `perf` ran gets no such
  sentence; a release where `perf` was NOT EVALUATED never reaches Step 4 at all (Step 2 item 4
  stopped it).
- **Only this release's notes.** Past CHANGELOG entries and existing Version History rows are never
  retro-fitted, per the hard rules — an addon without `tests/perf.lua` or `PerfSetup.lua` records
  perf as a skip with its reason on every release, and its history stays as written.

### Write up the release run

*Runs after Step 4, before the Step 5 report.*

The bundle already exists: Step 2 produced it, and the gate passed on it. Nothing is re-run here —
re-running would produce a *second* bundle whose numbers are the ones nobody gated on, and two release
bundles for one version is a trend line with a fork in it.

1. **Read the diff against the previous run** — the row above this one in `RESULTS.md` — and write
   the bundle's **`ANALYSIS.md`** to the uniform prompt in the standards repo's `AUTOMATED_TESTS.md`.
   A release run **MUST** carry one (`automated-tests-§5`).

   In an addon, that `ANALYSIS.md` carries the template's `## Preview and simulation data` section,
   written from the Step 1b answer:
   - **Answer:** Current, Refreshed, Deferred or Not applicable;
   - **Asked:** today's date, by `/dev-copilot:bump-version`;
   - **Files reviewed:** the recorded list (the owner's correction, if any);
   - **Commits since `<since>` touching them:** the count;
   - **Note:** the commits for Refreshed, the reason and issue for Deferred, the owner's confirmation
     for Not applicable.

   When Step 1c printed a showcase line, the `ANALYSIS.md` also carries a `## Showcase` section with
   that line and its nudge, if any. With no `showcase.json` there is no such section.

2. **Refresh the `RESULTS.md` watch list**: every function `lizard` warned on and every file in the
   1000–1500 LOC on-notice band, each with a one-line disposition, and anything that **newly** crossed
   marked as such. A regeneration that yields no disposition for what newly crossed has performed the
   ritual and skipped the point (anti-pattern #51).

   **The first sighted run is not a regression report.** On the first release after the re-vendor to
   kit revision 35, any function the sighted suite lists that the old record never did was there all
   along, unseen: mark it **newly measured**, not *newly crossed*. Method names change once, from `a`
   to `a.b`, and a disposition carried under the old name does not follow it: re-rule it
   (`automated-tests-§3`).

   After a passing gate the **functions** table reads **"None."** by construction — zero CCN > 15 is
   what the gate enforced. That is a result, not an empty section: write "None." rather than dropping
   the heading. The **files** table is unaffected; the LOC band is not part of the gate, so a file in
   the 1000–1500 band still needs its disposition, and an entry carried as *Accepted* across three
   consecutive release runs is owed a fix or a tracked deviation ID (anti-pattern #53).

3. **Surface the gate result in both places it is owed**, including a `perf` gate satisfied by the
   no-scenarios exception — a release whose perf gate passed because there was nothing to run must say
   so while the user is deciding whether to tag, **and** must say so in the artifact the user still has
   a year later:

   - **Step 4 — the release notes.** This repo kind's release-notes body carries the one-sentence note
     (see *The perf-skip exception goes into the release notes*, above) — the new README `## Version
     History` row in an addon, the `CHANGELOG.md` entry in a library. This is the half
     `automated-tests-§3` MUSTs and the half that is easy to skip, because the chat report feels like
     it discharged the obligation.
   - **Step 5 — the chat report.** Printed beside the gate table while the tag decision is live.

   Neither substitutes for the other.

## report — replaces

Print:
- **The pre-release check (Step 0b)**, in an addon: its verdict line, the standard version it read, whether the report was fresh or reused (and from which HEAD), every warning with its state, the proposed version beside the one this run wrote, and its record's path (`docs/pre-release-checklist/<YYYY-MM-DD>/`); in a library, the one line saying the check does not apply
- **`RELEASE GATE PASSED`** with the Step 2 table — lint, tests, perf, complexity, CCN ≤ 15, sighted (`blindFiles`, `crashedFiles`) — and, where the perf gate passed because the addon ships no `tests/perf.lua`, say so plainly rather than letting it read as measured
- The Step 1b answer (preview and simulation re-look), the files reviewed (count and paths), and where it was written: the `## Preview and simulation data` section of `docs/automated-tests/<stamp>/ANALYSIS.md` in an addon, or the `Preview and simulation re-look:` line of the `CHANGELOG.md` entry in a library (including an unasked *Not applicable* there). On a Stale stop this report is the only output: the answer, the files to refresh, and that nothing was modified
- The Step 1c showcase line (`Showcase: captured at <commit> (<date>), N UI commits since`, with the nudge when N > 0, or `staleness unknown` with its reason), when the addon has a `media/screenshots/showcase.json`; nothing when it has none
- Old version → New version
- The `<since>` reference used and the commit count it spanned
- Every file changed (path + the line that was updated)
- Whether a fresh automated-test bundle was produced (with the command run), plus anything that **newly** crossed a threshold and its disposition — or, if `lizard` was absent, that the complexity suite is recorded as a **skip with its reason** and that the release notes should say so. Also report any watch-list entry that has now carried an **Accepted** disposition across three consecutive release runs: it is owed a fix or a tracked deviation ID (`anti-pattern #53`)
- Every version-shaped string found but DID NOT change (with reason — e.g. "looks like a library version, not the addon's version", "auto-derived CurseForge badge", "BigWigsMods @project-version@ substitution")
- **Which repo kind this run treated the repo as** — addon (root `.toc` found, named) or Ka0s-owned library — and, therefore, where this release's history was written: the README's `## Version History` for an addon, `CHANGELOG.md` for a library. One line. It is the premise every history edit above rests on, and getting it wrong is silent.
- **When a root (or `docs/`) `CHANGELOG.md` was found in an addon repo**: state that it was left **untouched**, that it is a `documentation-§1` violation — an addon root ships `README.md`, the `CLAUDE.md` stub, `DEPENDENCIES.md` and `LICENSE`, and the history lives in the README's `## Version History` — and that the fix is to fold anything user-facing into `## Version History` and delete the file. Say it once, plainly, with the path. This command deliberately no longer maintains that file: filling it every release is what let one addon carry a second history for years without anything reading as broken.
- That the de-AI pass ran over the README text this command authored (see `update`)
- **Next steps, in an addon, in `releasing-§4`'s order:** (1) commit the version edits, the release bundle `docs/automated-tests/<run>/` and its `RESULTS.md` row, and the pre-release record `docs/pre-release-checklist/<YYYY-MM-DD>/` of the run that cleared the bump, as **one** bump-and-record commit (releasing-§4 step 4, releasing-§2 *The record*); (2) on the owner's ask, merge the bump (`--no-ff` from a feature branch) and push the default branch, without a tag (step 5); (3) run `/dev-copilot:wow-update-curseforge-project apply` for the addon, so the description is the merged README with this release's Version History row, which clears B14 (step 6); (4) re-run `/dev-copilot:wow-pre-release-check commit` so the bump half of B4, B12, B14 and B15 evaluate and the day's record is rewritten and committed (step 7); (5) tag only on the owner's ask (step 8)
- Reminder, tag only on the owner's ask: in an addon, `<X.Y.Z>-release` on the default branch's head once the re-run check is clean (the bump commit, its `--no-ff` merge or the record commit that follows; releasing-§4 step 8); in a library, `vX.Y.Z` per its own `docs/releasing.md` (releasing-§7). The packager picks the version up from the tag

## no-commit — replaces

Step 6 does not run in a WoW repo. **Don't commit** — the user reviews the diffs first. **Don't
tag** — tagging is a deliberate user action. Don't push. If `$ARGUMENTS` carried `commit`, `tag` or
`push`, say in the report that they are not honored here and stop after Step 5.

## hard-rules — replaces

- **Don't commit.** The user reviews the diffs first.
- **Don't tag.** Tagging is a deliberate user action.
- **Don't create a `CHANGELOG.md` that doesn't already exist, and in an addon repo don't fill one that does.** `documentation-§1` forbids the file at an addon root — the history lives in the README's `## Version History`, which this command rolls. Leave an existing one untouched and report it (Step 5). In a **Ka0s-owned library repo** the file is **required** and this release's entry is written in full (Step 3b's full list). Don't delete an addon's `CHANGELOG.md` here either — the fold-forward comes first and the deletion is the user's.
- **Don't modify existing Version History rows or past CHANGELOG entries** — only add the new version's row/entry.
- **Don't let the generated text outrun the commits.** Every bullet in the CHANGELOG entry and the Version History row must trace to a real change between `<since>` and HEAD. No aspirational or filler entries; if there's nothing since the last tag, say so and bump the version only.
- **Don't let the release notes omit a skipped suite.** When the gate passed because the addon ships no `tests/perf.lua`, Step 4 writes the one-sentence note into this repo kind's release-notes body — the new README `## Version History` row in an addon, the CHANGELOG entry in a library. Printing it in the Step 5 chat report is not enough — the chat is gone by the time anyone reads the release, and notes that say only "verified" over a three-suite gate read as four. This is the mirror of the rule above: that one stops the notes claiming changes that did not happen, this one stops them claiming verification that did not happen.
- **Don't commit a README edit without the de-AI pass.** `documentation-§1` MUSTs it on every `README.md` change (anti-pattern #77), and this command changes one on every run. The release-notes cell it writes is the part to audit; the badges are mechanical.
- **Don't skip or pre-answer the preview and simulation re-look (Step 1b)**, and never write Not applicable for an addon whose discovery list was empty without the owner's confirmation. A Stale answer stops before Step 2, with nothing modified.
- **Don't bump the Interface version.** That's `/dev-copilot:wow-bump-interface`.
- **Don't hand-edit an automated-test record.** Produce it with the vendored runner. Never write a number into a bundle and never edit a bundle once written — the bundle is the evidence the gate was decided on, including when it refused.
- **Don't bump past a pre-release blocker.** In an addon, Step 0b's check runs first and a *blocked* verdict stops the run before Step 1: no version asked, no Step 1b question, no battery, no bundle, nothing written but the check's own record, whose `02_OWED.md` lists what blocks. A blocker that is `not evaluated` blocks. Warnings are shown and never stop the bump.
- **Don't run the battery twice.** Step 0b leaves `releasing-§2.B4` to Step 2 and never runs the commit gate itself; Step 2's four-suite battery is the one run that decides it.
- **Don't bump anything when the Step 2 gate fails.** No version string, no README, no CHANGELOG, no tag, no commit, no push. Report every failed gate with its detail and stop. Never "bump anyway and note it" — a release the gate refused is not a release with a caveat.
- **Don't move the gate to commit time, and don't edit the vendored runner to implement it.** The runner is shared with the commit gate; a threshold inside it would fire on every commit, which is the `--no-verify` failure the standard refuses (`automated-tests-§3`). Read the manifest here instead.
- **Don't re-run the battery in the release write-up.** Step 2's bundle is the release bundle. A second run for one version forks the trend line.
