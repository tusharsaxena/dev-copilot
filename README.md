# dev-copilot

A Claude Code plugin for day-to-day development: git diff and commit helpers, documentation drift sync, a principal-engineer review, test and release helpers, a GitHub-issue workflow, and progress reporting. It works in any repository.

It is also the home of the World of Warcraft addon tooling that used to ship as the separate [`wow-addon`](https://github.com/tusharsaxena/wow-addon) plugin. Every command checks what kind of repository it is running in. In a WoW addon repo (or `LibKa0s`, `WowAddonStandards` or a tooling repo) it applies the full Ka0s WoW Addon Standard behavior; everywhere else it stays generic and never loads the WoW instructions. Its WoW specs are written against the Ka0s WoW Addon Standard v2.151.0; the commands that fetch the standard at runtime follow whichever version is current.

## Repo profiles

Each command starts by running `dev-copilot-profile`, a small detector the plugin puts on your `PATH`. It prints the repo's **profile** (`wow` or `generic`) and **kind**:

| Kind | Detected when | Profile |
|---|---|---|
| `standards` | the repo (directory or `origin`) is `WowAddonStandards` | wow |
| `tooling` | the repo is the `Ka0sAddonsCommonTasks` workspace, or opts in (this repo does) | wow |
| `library` | the repo is `LibKa0s`, or has a root `LibKa0s.toc` | wow |
| `addon` | a root `*.toc` has an `## Interface:` line | wow |
| `generic` | anything else | generic |

Shared commands carry their WoW behavior in an **overlay** (`profiles/wow/<command>.md`) that is read only when the profile is `wow`. WoW-only commands (`wow-*`) refuse to run in a generic repo, except `wow-new-addon` and `wow-scaffold`, which create the repo they would otherwise classify.

**Override.** If detection gets a repo wrong, add a `.dev-copilot` file at its root:

```
profile=wow        # or: generic
kind=addon         # optional with profile=wow: addon | library | standards | tooling
```

## Commands

### Shared — every repo

| Command | What it does | Extra in a WoW repo |
|---|---|---|
| `/dev-copilot:diff` | Read-only summary of uncommitted changes: what changed, the likely intent, and the risks (dead exports, broken references, undeclared dependencies, lockfile drift, debug leftovers, suspicious untracked files). Never dumps the raw diff. | Events registered but never unregistered, libraries missing from the TOC, an `## Interface:` that needs a bump. |
| `/dev-copilot:commit [push] [ask\|<message>]` | Stage and commit with a generated message that matches the repo's style. `ask` confirms the message first; any other text is used verbatim. **Does not push unless `push` is the leading token.** Never amends, never force-pushes, never `git add -A`, and pauses on secret-looking or unusual files. | Lua/TOC-specific untracked-file checks. |
| `/dev-copilot:sync-docs` | Rewrite `README.md`, `CLAUDE*`/`AGENTS*.md`, `ARCHITECTURE*.md`, `TODO.md`, `DEPENDENCIES.md` (when present) and, conservatively, `CHANGELOG.md` to match the code. Verifies count claims, command/script parity, config and dependency drift, dead exports, and comments that cite paths, lines or symbols that do not exist (comment fixes only on confirmation). Shows a drift inventory before writing. | The Ka0s root doc set and `docs/` trio, slash/COMMANDS parity, the `LibKa0s` provenance line, no bundled-library inventory, the README part run through `/dev-copilot:wow-readme` (its rules, its Usage restructure, its de-AI pass), README Version History instead of a changelog. `no-readme` leaves the README out. |
| `/dev-copilot:review [path\|all\|branch]` | Runs the `review` subagent (below). | The WoW review. |
| `/dev-copilot:run-tests [suite\|path]` | Detect and run every lint, type-check and test suite the repo declares (npm/pnpm/yarn scripts, pytest/ruff/mypy, go, cargo, make, gradle/maven, dotnet, and more), report a combined pass/fail table, and offer to fix failures. | `luacheck`, the headless `tests/` harness and any Makefile `test` target, all through the bounded runner. |
| `/dev-copilot:bump-version [X.Y.Z] [commit] [tag] [push]` | Bump the version everywhere it appears and roll the history since the last tag into `CHANGELOG.md`. Refuses to bump unless the test battery passes. Never commits, tags or pushes unless you pass `commit`, `tag` or `push`. | In an addon it only bumps: the TOC, the README's Version History and the version constants, and only when `/dev-copilot:wow-pre-release` has left a ready record for this commit. In a library repo it writes `CHANGELOG.md` and runs the four-suite release gate itself, with zero functions above CCN 15. |
| `/dev-copilot:finalize [repos\|here] [no-sync]` | Finish a changeset: sync docs, commit, merge the feature branch into the default branch, push, delete the branch. Works on one repo or several, establishes the scope from evidence and asks when unsure. `no-sync` skips the docs step. The only command that pushes on its own. | Collection dependency order (`LibKa0s` and the standard before their consumers), vendored folders as evidence. |
| `/dev-copilot:execution-status [plan-path] [brief]` | One-screen status of the work planned in this conversation: done, running, left, percent complete and a time to finish. Reads a plan ledger when one exists and reconciles it with git and live background work. Read-only. | — |
| `/dev-copilot:progress-update [time] [anyway\|stop]` | Keep you posted during a long run: a few lines every 15 minutes (or the time you give) on what finished, what is running and what comes next. Ends by itself when the work is done or only you can move it on. Declines work under about an hour unless you add `anyway`. Read-only. | — |
| `/dev-copilot:issue-audit [here\|all\|<repo>] [scope]` | Discovery: sweep TODO/FIXME/stub markers, doc open questions, an `Unreleased` changelog section, stashes, follow-up commits, review bundles and unacted Claude memory, and file anything new as a GitHub issue labeled `state:untriaged` plus a `severity:`. Never interviews, never changes code. | Also sweeps the newest `docs/audits/` and `docs/reviews/` execution plans (revendor bundles are not swept; their declines are already issues). `plans` lists what those plans would add and files nothing; `file=<list>` files a list you accepted. Collection labels and severity ladder; `all` = the Ka0s roster from `ADDONS.md`, upstreams included, with the Lua sweep on addon rows only. |
| `/dev-copilot:issue-triage [here\|all\|<repo>]` | Decision: walk every `state:untriaged` issue, most severe first, and record your call as `state:triaged` (not now), `state:will-not-do` or `state:done`. Changes the issue store only. | The collection's severity ladder and resolutions; `all` = the Ka0s roster from `ADDONS.md`, upstreams included. |
| `/dev-copilot:issue-add [seed text]` | File one well-formed issue with `state:` and `severity:` labels, shown for approval first. | The collection's severity ladder; environment facts from the TOC. |
| `/dev-copilot:issue-fetch-all [filter]` | List the repo's issues, filterable by status, severity, any label, or `closed`/`all`. Read-only. | The collection's severity ladder. |
| `/dev-copilot:issue-details [here\|all\|<repo>] [states] [severities]` | Issues grouped by status, most severe first, one line each. Defaults to the live store (untriaged + triaged). | `all` = the Ka0s roster from `ADDONS.md`, upstreams included. |
| `/dev-copilot:issue-summary [here\|all\|<repo>]` | Counts only: status × repo, severity × repo over open issues, and status × severity, with a short read of what they imply. Defaults to the current repo. | Defaults to the whole Ka0s collection: the roster from `ADDONS.md`, upstreams included. |

`all` in the issue commands means the repos you name, or else the sibling git checkouts next to this one (you confirm the list before anything is written). In a WoW repo it means the Ka0s collection instead, and means it identically in all four commands that take it (`issue-audit`, `issue-triage`, `issue-details`, `issue-summary`): every row of `WowAddonStandards/standards/ADDONS.md`, which is the addon table plus its library table (`LibKa0s`) and its documentation-and-tooling table (`WowAddonStandards` and this plugin), each repo tagged with its kind. In `issue-audit` and `issue-triage` the upstream rows get the generic sweep, and the addon-only checks, such as the Lua marker sweep, run on addon rows only. All issue work goes through the `gh` CLI.

## WoW skills

Six commands cover the common jobs on a Ka0s addon. Each one runs a chain of smaller skills, asks what it needs in one place, and picks up where it stopped if you run it again.

| Skill | Run it when | Chain |
|---|---|---|
| `/dev-copilot:wow-new-addon` | you are starting a new addon | files, README check, first tests, audit, roster row |
| `/dev-copilot:wow-update` | LibKa0s, the standard or the game client moved on | LibKa0s, standard, Interface numbers, tests |
| `/dev-copilot:wow-pre-release` | you want to release soon | update, audit, your accepted fixes, settings, seeds, debug output, sample data, docs, README, version, full tests, checklist |
| `/dev-copilot:wow-release` | the addon is ready | one question, then bump, merge and push, CurseForge page, second check, tag |
| `/dev-copilot:wow-health` | you want to know what is wrong with it | review, audit, issues for the findings you accept |
| `/dev-copilot:wow-curseforge-journal` | you want new downloads and comments | release files, then comments |

Twenty specialists do the work, and you can run any of them on its own. Every other `wow-*` command, with its arguments, is listed in [`docs/wow-skills.md`](docs/wow-skills.md) and not here. So are the steps of each chain, a table for picking the right one, and what they need on your machine.

## Subagents

| Agent | When to invoke |
|---|---|
| `review` (`/dev-copilot:review`) | A principal-engineer review, scoped by argument: no argument reviews the current changes (working tree, or branch vs. base when clean), a path reviews that subtree, `all` the whole repo, `branch` the branch vs. its base. It **measures first**, running the repo's own lint and tests so findings rest on today's numbers, then covers design and structure, correctness, error handling, security, concurrency, performance, API and dependency hygiene, tests, naming and dead code. Writes `01_FINDINGS.md` … `05_FINAL_SUMMARY.md` under `reviews/<YYYY-MM-DD>/` and prints a summary. **In a WoW repo** it becomes the WoW review: every out-of-game suite re-run (`luacheck`, the headless harness and its inventory, `tests/perf.lua`, the sighted complexity suite, vendored-copy sync, the cross-addon pass), the WoW-specific checks (taint and combat lockdown, events, frames, frame layering, key bindings, deprecated APIs, localization, AceConfig), a guardrail against the living standard, and a bundle under `docs/reviews/<YYYY-MM-DD>/` with `03_SMOKE_TESTS.md`. |
| `wow-standards-audit` (`/dev-copilot:wow-standards-audit`) | A read-only compliance audit against the Ka0s WoW Addon Standard. It fetches the living `AUDIT.md` playbook and `standards/STANDARDS.md` (the standard's index) at runtime, follows the index's Sections list to fetch every section file, and measures the repository section by section and against the `anti-patterns` list. The result is a frozen `docs/audits/<YYYY-MM-DD>/` bundle: current state, deviations with stable IDs, evidence, remediation design and an execution plan. Before anything else it settles which rule set binds the repository, because the rotation holds three kinds of repo, not one. Every addon in the standard's roster (`standards/ADDONS.md`) takes the whole standard. `LibKa0s` takes `library-stack-§7`'s applicability list. The two documentation-and-tooling repos, `WowAddonStandards` and `dev-copilot`, take the documentation lane. That lane has the same steps and the same artifacts, but it measures internal consistency between rules, cross-references that resolve, worked examples against the trees they cite, and inventories against the trees they count, and it grades on how far a defect reproduces rather than on who can reach it. Those two repos hold `AUDIT.md` and `agents/review.md`, the documents every other pass runs on. A defect in either was reproduced across twenty passes and reviewed by none until they entered the rotation. `Ka0sAddonsCommonTasks` is deliberately left out, since it is frozen planning bundles with nothing for a checklist to bind to. Deviations are graded by impact, not rule strength. High is reserved for what a user, their SavedVariables or their session can hit today, so a doc-only MUST failure is Low or Info and still names its MUST. Where several observations follow from a single unadopted subsystem, the audit files one root with `derived from <ID>` dependents and reports both the roots-only headline tally and the total. Before filing any MUST as open, it reads the recorded-deviation register: `docs/ARCHITECTURE.md` § Documented deviations, the repo's issue-audit GitHub issue store (read via `gh issue list` and keyed on the `state:` label), the root `CLAUDE.md` and `docs/scope.md`. A ratified row makes the gap a recorded deviation outside the MUST tally. A decline recorded only as a closed `state:will-not-do` issue, with no register row, is itself a `documentation-§3` deviation to file. It re-reads and quotes every `file:line` it cites before writing, reconciles figures across artifacts, and states each count's exact command and scope. The mechanical checks are run, not reasoned about. They are lint, the headless suite, a `diff -r` of every vendored Ka0s-owned library against its sibling source repo, and the complexity run, through the vendored runner's sighted suite. The `diff -r` uses the tag the addon's root `CLAUDE.md` provenance line names, not the sibling's `HEAD`: diffing against `HEAD` measures scheduling rather than compliance, and that drift is invisible to both repos' test suites. The provenance line's own placement is audited too. It has lived in `CLAUDE.md` and not `README.md` since LibKa0s v1.8.1 / test-kit revision 9, and a missing line is a failing gate rather than a skip. The complexity run is compared against the addon's latest automated-test bundle (`docs/automated-tests/<run>/complexity.txt`) and the `RESULTS.md` watch list, and the audit records the drift and how stale that run is by its stamp. An absent tool or sibling repo means the check is not run. It is reported that way, never inferred. The audit never modifies addon code. Run it with `/dev-copilot:wow-standards-audit`. |

## Hooks

- The line-ending hook normalizes files on Write, Edit and MultiEdit. When a file is written or edited inside a git repo, the plugin asks git what that file's `.gitattributes` declares and normalizes to it: CRLF in a client-bound Ka0s repo (the addons and `LibKa0s`), LF in one that ships nothing to the WoW client (the standards repo and this one). Every Ka0s repo declares one or the other (`line-endings`). The hook asks for `text` as well as `eol`, so a file marked `binary` is left alone even though the pin still answers `eol: crlf` for it (`line-endings-§7`). It is silent on files with no declared `eol` as well, and it never blocks a write. It lives at `hooks/hooks.json` + `scripts/normalize-eol.sh`.
- The bounded-runs hook keeps heavy runs on Bash in check. It is a `PreToolUse` hook that refuses an unbounded `lua tests/run.lua` / `lua tests/perf.lua`, `run-automated-tests.sh`, `luacheck` or `lizard`, and names the bounded runner to prefix instead: `~/.claude/dev-copilot/bin/ka0s-bounded <command>`. That path is a symlink the hook keeps pointed at the installed `scripts/ka0s-bounded`. The plugin also ships `bin/ka0s-bounded`, a POSIX `sh` wrapper that `exec`s the runner, and Claude Code puts the plugin's `bin/` on PATH, so the bare `ka0s-bounded <command>` works too. The runner caps process memory (`ulimit -v`, `KA0S_KIT_PROC_MB`, default 2048), the process tree's memory and task count (a `systemd-run --user --scope`, `KA0S_KIT_TREE_MB` default half of RAM, `KA0S_KIT_TASKS` 256) and wall-clock time (`KA0S_KIT_TIMEOUT_S`, 900; off a terminal a timeout stops the whole process group, children included, and on a terminal `--foreground` keeps Ctrl-C working). It queues on a machine-wide `flock` slot pool (`~/.cache/ka0s-kit/slots`, `max(1, MemAvailable×0.6 / KA0S_KIT_SLOT_MB)` slots, `KA0S_KIT_SLOT_MB` default 2048, recomputed while it waits so a run queued under memory pressure takes a freed slot, or exactly `KA0S_KIT_SLOTS`), so several repos' suites can run in parallel without exhausting memory. `KA0S_KIT_CGROUP=off` skips the tree cap, and `KA0S_KIT_GUARD=off` drops every bound (for a debugger, never for a gate). Exit codes pass through, and 124 (timeout) and 137 (killed) get a one-line explanation. Only a command in command position counts. The same words inside quotes or a heredoc body, such as a commit message or an `ANALYSIS.md` written with `cat <<'EOF'`, are prose and pass. Lua runs in a repo whose `tests/_kit` is LibKa0s kit revision 23+ are let through, because that kit bounds itself with the same variables. The hook exists because an unbounded runaway suite once OOM-killed a whole WSL2 VM and the session driving it. To opt out for one command, add an inline `KA0S_BOUNDED_HOOK=off` assignment.

## Migrating from wow-addon

The `wow-addon` plugin is retired; everything it did lives here.

1. `/plugin uninstall wow-addon` (both plugins installed together would run every hook twice).
2. Install or update dev-copilot (below).
3. Rename as you type: `/wow-addon:<x>` becomes `/dev-copilot:<x>` for `diff`, `commit`, `sync-docs`, `review`, `run-tests`, `bump-version`, `finalize`, `execution-status` and the `issue-*` commands, and `/dev-copilot:wow-<x>` for `new-addon`, `bump-interface`, `automated-tests`, `perf-analysis`, `revendor-libka0s`, `revendor-standards`, `harvest-standards` and `standards-audit`.

Plugin state moved from `~/.claude/wow-addon/` to `~/.claude/dev-copilot/`, and the bounded runner's stable path is now `~/.claude/dev-copilot/bin/ka0s-bounded`. Nothing reads the old folder: finish any interrupted `issue-triage` run with wow-addon before switching, then delete `~/.claude/wow-addon/`.

## Renamed in 3.0.0

The old names are gone, with no aliases.

| Old name | New name |
|---|---|
| `/dev-copilot:validate-seeds` | `/dev-copilot:wow-validate-seeds` |
| `/dev-copilot:wow-pre-release-check` | `/dev-copilot:wow-release-checklist` to check only, `/dev-copilot:wow-pre-release` to fix as well |
| `/dev-copilot:wow-settings-coverage` | `/dev-copilot:wow-settings coverage` |
| `/dev-copilot:wow-settings-rework` | `/dev-copilot:wow-settings layout` |
| `/dev-copilot:wow-settings-review` | `/dev-copilot:wow-settings words` |

`/dev-copilot:wow-new-addon` keeps its name and now runs the whole chain; the part that only writes the files is `/dev-copilot:wow-scaffold`.

## Install

The repo is its own Claude Code marketplace. Inside any Claude Code session:

1. `/plugin marketplace add tusharsaxena/dev-copilot`
2. `/plugin install dev-copilot@dev-copilot`, choosing **user** scope to enable it everywhere or **project** for the current project only.
3. `/reload-plugins`

## Updating

```
/plugin marketplace update dev-copilot
/reload-plugins
```

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): the doc hub. It holds the file-and-path map (including which names and paths are breaking to rename), the known limitations, the register of every doc in the repo and the documented-deviations register.
- [`docs/wow-skills.md`](docs/wow-skills.md): every WoW skill, each chain, and which one to run.
- [`CLAUDE.md`](CLAUDE.md): the agent brief, with the overlay contract and the conventions for changing the plugin.
- [`DEPENDENCIES.md`](DEPENDENCIES.md): what the hooks, the detector and the commands need on the machine.

## License

MIT © 2026 Tushar Saxena
