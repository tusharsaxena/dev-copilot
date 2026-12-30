# The WoW skills

Which `wow-*` command to run, what each chain does, and every specialist with its arguments. Type each one as
`/dev-copilot:<name>`. They run in the Ka0s addons, `LibKa0s`, `WowAddonStandards` and the tooling repos, and refuse
anywhere else. The two that create an addon are the exception, because the addon has no repo yet.

There are two kinds:

- **Orchestrators** are the six commands for the common jobs. Each runs a chain of other skills, asks what it has to
  ask in one place, and prints how it ended. It does no work of its own.
- **Specialists** are the twenty commands that each do one thing. Run one by hand when that one thing is all you want.

Names in a scope are folder names from the standard's roster (`ADDONS.md`). No name means the addon you are in, and
`all` means every addon in the roster.

## Which one do I run?

| I want to... | Run |
|---|---|
| Start a new addon | `wow-new-addon` |
| Take in a new LibKa0s, standard or game patch | `wow-update` |
| Get an addon ready to release | `wow-pre-release` |
| Ship it | `wow-release` |
| See what is wrong with an addon | `wow-health` |
| See new downloads and comments | `wow-curseforge-journal` |
| Improve the settings panel | `wow-settings` |
| Record a perf capture I just took | `wow-perf-analysis`, or `wow-pre-release perf=<file>` when a release needs it |
| Make new screenshots | `wow-screenshot-showcase` |
| Fix only the README, the seeds or the sample data | `wow-readme`, `wow-validate-seeds` or `wow-test-sim-mode-data` |
| Make the debug log and the diagnostics report explain a bug | `wow-debug-coverage` |
| Fix findings of an audit or a review | `wow-apply-fixes <bundle> <id>...` |
| Bring what the addons learned into the standard | `wow-harvest-standards` |

## The six chains

How the main session runs a chain is in [`orchestration/CONTRACT.md`](../orchestration/CONTRACT.md). Most steps run in
an agent of their own, one at a time inside an addon and side by side across addons. A step that asks you something,
pushes, writes to GitHub or opens the browser runs in the main session. Nothing is pushed unless the chain says so
below. Every chain picks up where it stopped when you type the same command again. None of them ever marks a smoke
check as passed: that is yours to do, in the game.

### `wow-new-addon <AddonName> [one-line description]`

Creates an addon and checks it.

1. `wow-scaffold` writes the files and makes the first local commit
2. `wow-readme` checks the README and removes machine-sounding prose
3. `wow-automated-tests` records the first test bundle
4. `wow-standards-audit` audits it; the findings are listed, not fixed
5. `wow-scaffold` adds the roster row in `WowAddonStandards`

**Asks** once at the start: the name and purpose, the clients, the Interface numbers if it is not sure of them, and
whether it may create a git repo and commit. **Ends** with the addon created and committed locally, the audit
findings, and the roster row on a branch that is not pushed.

### `wow-update [all | <Addon>...]`

Brings an addon up to date with LibKa0s, the standard and the game patch.

1. `wow-revendor-libka0s` copies in the newest tag
2. `wow-revendor-standards` refreshes the references and the quirks catalogs
3. `wow-bump-interface` sets the Interface numbers it is sure of
4. `wow-automated-tests` proves lint and tests on the result

**Asks** once, after the chain: which new library features to adopt, an Interface number it is not sure of, and
wording it could not settle. The answers go back through the same chain. **Ends** "up to date" on a branch, not pushed,
or "already up to date".

### `wow-pre-release [all | <Addon>...] [perf=<file>]`

Fixes everything it can, asks at most once, and says whether the addon can be released.

1. `wow-update` runs first, without its tests
2. `wow-standards-audit` measures the addon against the standard
3. `wow-apply-fixes` makes the code changes you accepted
4. `wow-settings` reviews the settings: what is missing, misplaced or badly worded
5. `wow-validate-seeds` checks the seed lists, for every client
6. `wow-debug-coverage` checks the debug trace and the diagnostics report
7. `wow-test-sim-mode-data` refreshes the test mode and simulator data
8. `sync-docs` reconciles the docs, apart from the README
9. `wow-readme` fixes the README
10. `wow-release-checklist` proposes the version and drafts the release notes
11. `wow-automated-tests` runs the release battery for that version
12. `wow-release-checklist` answers every blocker and warning, and records the result

**Asks** once, after the first pass, for everything that needs your word: code changes, settings, debug lines, library features,
seeds nobody has ruled on, claims it cannot confirm. It shows them with a recommendation each, and "take all recommendations" is
the first choice. The chain then runs once more. **Ends** "ready", with a proposed version, or with the list of what
only you can clear: smoke rows, an in-game capture, a decision. Do those and run it again.

### `wow-release [all | <Addon>...]`

Takes a ready addon from the version bump to the tag. It runs `wow-pre-release` first when the addon is not ready.

1. `bump-version` writes the version and the Version History row, and commits
2. `finalize` merges the branch and pushes
3. `wow-update-curseforge-project` updates the CurseForge page
4. `finalize` pushes the logo record, when the logo changed
5. `wow-release-checklist` checks again, now that the version is public
6. `finalize` pushes that record
7. `wow-tag-release` creates the tag and pushes it, which makes CurseForge build the file

**Asks** one question before anything changes: the version, the release notes, the CurseForge rows that will change,
every step, the tag and the tag push. You can say yes to all of it, yes without pushing the tag, change the version or
the notes, or no. A yes covers one run. **Ends** "released", "tag created, not pushed", or stopped at a named step,
saying whether the version is already public.

### `wow-health [all | <Addon>...]`

Finds what is wrong and files what you accept as GitHub issues. It changes no code.

1. `review` reviews the whole addon
2. `wow-standards-audit` audits it against the standard
3. `issue-audit` lists the findings that are not issues yet
4. `issue-audit` files the ones you accept

**Asks** one question: "File these N issues?" **Ends** with the number filed, "nothing new", or "nothing filed".

### `wow-curseforge-journal [all | <Addon>...] [push] [--no-issues]`

Records downloads and comments in the CurseForge journal.

1. `wow-curseforge-releases` records the released files and their download counts
2. `wow-curseforge-comments` records and sorts the comments, and offers each bug report and feature request as an issue

**Asks** before it files each issue; `--no-issues` skips that. **Ends** with the two reports. `push` pushes the
journal's commits.

## Every specialist

"Used by" names the chains that run it. A dash means it is only ever run by hand.

### Libraries and the standard

| Skill | What it does | Used by |
|---|---|---|
| `wow-scaffold <AddonName> [clients=<value>] [<retail> <forever>] [git] [description]` | Creates the files of a new addon from the standard's playbook, on the shared library. `roster <AddonName>` adds its roster row. | `wow-new-addon` |
| `wow-revendor-libka0s [path \| repo names \| all] [--tag vX.Y.Z]` | Copies the newest LibKa0s tag in, in one commit with the version line, reports what changed, and builds the new features you accept. A decline becomes a public issue. | `wow-update`, `wow-pre-release` |
| `wow-revendor-standards [path \| repo names \| all]` | Refreshes the references to the standard, sweeps out retired names, and copies in the quirks catalogs. Docs only. | `wow-update`, `wow-pre-release` |
| `wow-harvest-standards [repo names \| quirks \| deviations \| decisions \| patterns \| all]` | Collects what the addons learned and proposes it for the standard, one proposal at a time. Runs in `WowAddonStandards`. | - |

### Game data

| Skill | What it does | Used by |
|---|---|---|
| `wow-bump-interface [retail-number] [forever-number]` | Sets the TOC's `## Interface:` numbers and the README badges, per client. | `wow-update`, `wow-pre-release` |
| `wow-validate-seeds <repo name> <flavor \| all-flavors> [commit] [--build <version>] [--foreverdb <tag>]` | Checks seed lists of ids against the game data they come from, by the procedure in the repo's `docs/validate-seeds.md`. Asks only about ids nobody has ruled on. | `wow-pre-release` |
| `wow-test-sim-mode-data [focus area] [execute] [release] [commit]` | Compares the test mode and simulator data with everything the addon draws, and closes the gaps. | `wow-pre-release` |

### Docs

| Skill | What it does | Used by |
|---|---|---|
| `wow-readme [check \| apply] [all \| <Addon>...] [commit]` | Checks an addon README against every README rule of the standard, and rewrites it with `apply`. `sync-docs` uses it for the README. | `wow-new-addon`, `wow-pre-release` |

### Tests and audits

| Skill | What it does | Used by |
|---|---|---|
| `wow-automated-tests [trial \| release=X.Y.Z] [commit] [suite or label]` | Runs lint, tests, offline perf and complexity, and records the run. `trial` proves lint and tests; `release=` is the release gate: all four suites and no function above CCN 15. | `wow-new-addon`, `wow-update`, `wow-pre-release` |
| `wow-standards-audit` | Audits the repo against the standard, in an agent, and writes a dated bundle. Reports only. | `wow-new-addon`, `wow-pre-release`, `wow-health` |
| `wow-apply-fixes <bundle> <id>... \| rulings=<file>` | Makes the code changes you ruled in, test first, one commit each, and nothing else. | `wow-pre-release` |
| `wow-debug-coverage [check \| fix] [DC-<n>...] [all \| <Addon>... \| LibKa0s] [focus] [commit]` | Checks that the debug trace and the diagnostics report can explain a bug and are short enough to read, and counts their lines. `check` writes a bundle and stops for your rulings; `fix` builds what you ruled in, test first. | `wow-pre-release` |
| `wow-perf-analysis [paste]` | Records an in-game perf capture you paste in, and writes it up. Never invents one. | - |

### Settings

| Skill | What it does | Used by |
|---|---|---|
| `wow-settings [review \| apply] [coverage \| layout \| words]... [all \| <Addon>... \| LibKa0s] [focus] [commit]` | Finds what a player cannot change, what is in the wrong place and what is badly worded, in one inventory. `review` proposes one panel and stops for your rulings; `apply` builds what you ruled in. Read from the code, never from screenshots. | `wow-pre-release` |

### CurseForge

| Skill | What it does | Used by |
|---|---|---|
| `wow-update-curseforge-project [check \| apply] [all \| <Addon>...] [--logo] [ref=<branch>] [readme=<file>] [approved=<file>] [commit]` | Makes the CurseForge page match the repo: name, summary, description, logo, categories, links. `check` shows the differences and writes nothing there. | `wow-release` |
| `wow-curseforge-releases [all \| <Addon>...] [push] [--dry-run]` | Records every released file and its download count in the journal. | `wow-curseforge-journal` |
| `wow-curseforge-comments [all \| <Addon>...] [push] [--dry-run] [--no-issues]` | Records every comment, sorts the new ones, and files the ones you accept as issues. | `wow-curseforge-journal` |
| `wow-screenshot-showcase [identify \| build \| upload] [all \| <Addon>...] [dry-run] [no-review]` | Turns your captures into slides and an animation, and publishes them to the gallery and the README. `upload` merges and pushes its own branch. | - |

### Release

| Skill | What it does | Used by |
|---|---|---|
| `wow-release-checklist [propose \| after-bump] [commit] [version=X.Y.Z] [retail=<n>] [forever=<n>] [curseforge=<file>] [rulings=<file>] [all \| <Addon>...]` | Answers every blocker and warning of the standard's release checklist with evidence, proposes the version and drafts the notes. Fixes nothing and files no issue. | `wow-pre-release`, `wow-release` |
| `wow-tag-release X.Y.Z [push]` | Creates the release tag, once the checklist is clear after the bump. `push` publishes it. Never moves or deletes a tag. | `wow-release` |

The chains also use five commands that work in any repo: `sync-docs`, `review`, `issue-audit`, `bump-version` and
`finalize`. The [README](../README.md) lists those.

## What you need

- **Network.** Every skill that checks against the standard reads it live from
  [WowAddonStandards](https://github.com/tusharsaxena/WowAddonStandards) and stops when it cannot: `wow-scaffold`,
  `wow-standards-audit`, `wow-revendor-standards`, `wow-automated-tests`, `wow-perf-analysis`, `wow-settings`,
  `wow-release-checklist`, `wow-test-sim-mode-data`, `wow-debug-coverage`, `wow-readme` and `wow-apply-fixes`, for an item that cites a rule.
  The seed check reads its own data sources, such as wago.tools and, for Forever,
  [ForeverDB](https://github.com/foreverfraddons/forever-db). ForeverDB's data is GPL and is never copied into a repo.
- **Sibling checkouts.** The repos sit side by side in one folder. `wow-revendor-libka0s` copies from a tag of the
  `LibKa0s` checkout, never from its working tree, because every addon's own tests compare its copy with that tag. The
  roster is read from the `WowAddonStandards` checkout.
- **The `gh` CLI**, signed in: to file declined library features, comments and findings as issues, and to look for
  open bugs before a release.
- **A CurseForge Core API key** for the journal, from console.curseforge.com, as `CURSEFORGE_API_KEY` or in
  `~/.claude/dev-copilot/curseforge.env`. The journal is in the sibling `Ka0sAddonsCommonTasks/journal/curseforge`, or
  wherever `$KA0S_CF_JOURNAL` points, and never in an addon or this plugin.
- **A browser you are logged in to** for `wow-update-curseforge-project`, `wow-screenshot-showcase` and so for
  `wow-release`. They drive `authors.curseforge.com` through the Playwright plugin, and hold no password or token.
  `wow-release` checks the login before it asks its question.
- **Pillow and Playwright with Chromium** for the showcase only. `ka0s-showcase venv-ensure --yes` puts them in
  `~/.claude/dev-copilot/showcase/venv/`, outside every repo, once you agree to it.

[`DEPENDENCIES.md`](../DEPENDENCIES.md) has the full list, with the evidence for each.
