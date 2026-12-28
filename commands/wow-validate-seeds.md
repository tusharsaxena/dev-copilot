---
description: Re-validate a Ka0s repo's seed data (hand-curated or generated id lists) against the game data it comes from, by the procedure the repo itself declares in docs/validate-seeds.md. For one flavor, or for every flavor in turn with all-flavors, it checks for a newer source build, freezes it, derives candidates, rules only what is new (rulings recorded as data), applies, regenerates and gates. Each repo brings its own scripts and nuances; this command supplies the loop and its rules, checks the flavor's client against the roster, and reads ForeverDB as second evidence where the contract names it. Commits only when passed `commit`, or inside an orchestrator's chain.
argument-hint: <repo name> <flavor | all-flavors> [commit] [--build <version>] [--foreverdb <tag>]
allowed-tools: [Read, Glob, Grep, Bash, Edit, Write]
---

Re-validate one repo's seed data against the upstream it is derived from. Seed data here means an id
list a repo ships that mirrors a source it does not own: spell, item, zone or recipe ids taken from a
game client's data tables, a client's list of API names, and so on. Such a list drifts one game build
at a time, and nothing in the repo turns red when it does.

**This command owns the loop. The repo owns the procedure.** Every repo that supports it carries a
**seed-validation contract** at `docs/validate-seeds.md` (the file keeps that name). The contract
names the flavors, the scripts, the files they write, the precedent a ruling must follow and the gate.
This command reads that contract and runs it under the rules below, so two repos with different tools,
sources and nuances get the same discipline. A repo without a contract is not guessed at.

In the Ka0s collection a seed list is per client (Ka0s WoW Addon Standard `clients-§5`), and it is
derived from, or re-validated against, that client's own data (`clients-§10`). So a flavor belongs to
one game client.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no repo** — print exactly this and stop: "`/dev-copilot:wow-validate-seeds` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **Otherwise** — the profile that decides is the **target repo's**, not the cwd's. Resolve the target (Step 1), then run the detector on it (`dev-copilot-profile <target path>`). If the target is `generic`, print the line above with the target's reason and stop.

The target's `kind` refines the run:

- **`kind=addon`** — everything below applies.
- **`kind=library`** (LibKa0s) — everything below applies, apart from the roster check in Step 1: the
  roster does not list a library's clients, so its contract alone says which flavors exist.
- **`kind=standards` / `kind=tooling`** — these repos ship no seed data. If one carries a contract
  anyway, run it without Step 1's roster check and product check.

## Step 1 — Resolve the target and the flavor

Parse `$ARGUMENTS` as words: the first is the **repo name**, the second the **flavor**. `commit`
anywhere turns on the commit in Step 8. `--build <version>` pins a source build instead of the
newest one, and `--foreverdb <tag>` pins a ForeverDB tag (below). Any other pin means stop, with the
usage line. Missing either of the first two words means stop: print the usage line
(`/dev-copilot:wow-validate-seeds <repo name> <flavor | all-flavors> [commit] [--build <version>] [--foreverdb <tag>]`).
Then list the repos that offer validation and their flavors, read from each contract's `## Flavors`
table, using the search below.

**`all-flavors`** in the flavor's place runs every row of the contract's `## Flavors` table, top to
bottom, one after another and never side by side: Steps 1 to 8 for the first, then for the next.

- With no repo name beside it, the target is the repo at the cwd.
- A pin belongs to one flavor's source, so `all-flavors` with a pin means stop, with the usage line.
- Each flavor needs the clean tree of Step 2. Without `commit` (or a chain), a flavor that changed
  files is therefore the last one of the run: hand it back, and name the flavors not reached.
- A flavor that stops on a failure stops the run. Name the flavors not reached.
- The hand-back has one section per flavor.

Resolve the repo name to a checkout, and never guess:

1. If the cwd's git top-level is named exactly that (case-insensitive), that is the target.
2. Else look for a sibling directory of that name next to the cwd's git top-level, then next to
   its parent (a workspace repo such as `Ka0sAddonsCommonTasks` sits beside the repos it serves).
3. Else stop, and say where you looked.

The target must hold `docs/validate-seeds.md`. If it does not, stop and say that this repo declares
no seed validation, naming the contract path it would need. Do not improvise one from the repo's
tools: the contract is where the repo's own rules live, and a run without them is a run without its
precedent.

### The flavor

Read the contract whole. Its `## Flavors` table lists the flavors it supports. The flavor argument
must match one row exactly, case-insensitively. Otherwise stop and print the supported flavors. Read
that flavor's section, `## Flavor: <flavor>`, and the contract's shared sections (`## Rules`,
`## Gate`, and any `## Notes`).

**A flavor names its client first**: `<client>` or `<client>-<suffix>`, where `<client>` is a token of
`clients-§1`, `retail` or `forever` (so `forever` and `forever-matcats` are both Forever flavors). A
flavor of any other shape means stop and say so. After the contract's flavor check passes,
cross-check the client against the roster (`kind=addon` only):

```sh
python3 "<root>/scripts/roster_clients.py" "<target folder name>"
```

`<root>` is the detector's `root=`. The helper ships in the plugin but finds the roster from the working directory, not from where it is installed: run it with the cwd inside the addon repo (any sibling collection checkout works too) and it reads `../WowAddonStandards/standards/ADDONS.md` beside that repo's git top-level; `KA0S_GIT=<GIT dir>` or `--roster <path>` overrides it. The script prints the addon's Clients value from
`WowAddonStandards/standards/ADDONS.md`:

| Clients value | Clients whose flavors may run |
| --- | --- |
| `retail+forever` | `retail`, `forever` |
| `retail` | `retail` |
| `retail-pending` | `retail` (a Forever port is pending, so there is nothing to validate on Forever yet) |
| `forever` | `forever` |

- **The flavor's client is outside the addon's client set:** stop. Say which clients the roster declares.
  The contract and the roster disagree, so fix one of them first.
- **Exit 2** (the addon is not in the roster) **or 3** (the roster has no Clients column): say so
  in one line and continue on the contract alone.

**The source follows the client:** wago.tools product `wow` for a `retail` flavor, `wowf` for a
`forever` one (`clients-§10`). If the contract's `## Flavors` row names the other client's product,
stop and say so. A row whose source is not wago.tools (LibKa0s's name sets read one branch per client
of a resource mirror) must likewise name that client's own branch. A list derived from another client's
data is a filtered list in disguise, which `clients-§5` forbids.

**A Forever row may add `Evidence: ForeverDB`** beside product `wowf` (`clients-§10`).
[ForeverDB](https://github.com/foreverfraddons/forever-db) is the second evidence source for the
facts DB2 cannot hold because the server supplies them: creatures, their spawns, trainers, vendors,
quest givers and objects. The product rule above still holds, since DB2 stays the primary source.
When the row names it:

- **Resolve the tag once**, at Step 3, with `python3 "<root>/scripts/foreverdb.py" status`. It
  prints the newest `vYYYY.MM.DD.N` tag and its commit, from the GitHub tags API or, failing that,
  `git ls-remote`. Beside `--build <version>`, which pins the wago.tools build, **`--foreverdb <tag>`
  pins the tag**. Fill the contract's `<foreverdb>` placeholder with it. The newest bundle is
  current only when its build **and** its tag are both the newest. Either one moving means a run.
- **The contract's tools read ForeverDB only through the helper:**
  `python3 "<root>/scripts/foreverdb.py" fetch --tag <foreverdb> --date <date>`. It refuses a TOC
  whose `## Version` is not the tag, parses the files, checks the row counts against `meta.counts`,
  and prints the cache folder that holds `foreverdb.json` and `SOURCES.json`.
  `--from-install <AddOns/ForeverDB folder>` reads an installed copy read-only instead, under the
  same checks. An install read and a fetch from GitHub confirm each other in either order, and
  `SOURCES.json` then records the install's version.
- **ForeverDB is evidence, not truth.** It never overrides a DB2 answer, and where the two disagree
  the result is a flag. Every ForeverDB mismatch is a candidate that needs a ruling. None is applied
  automatically.
- **Its data is GPL-3.0.** Never copy its rows into the repo, test fixtures included. The bundle
  keeps the tag, its commit, every file's sha256 and the URLs from `SOURCES.json`, the date and the
  install's version if one was read, plus the per-id verdicts and `ANALYSIS.md`. It keeps no raw
  rows. A replay re-fetches the pinned tag, which is immutable.
- **A Retail row that names ForeverDB is a stop.** A Retail flavor never reads ForeverDB.
- **`--foreverdb <tag>` on a run whose flavor row does not name ForeverDB is a stop**, with the
  usage line. That covers every Retail run and a Forever row without `Evidence: ForeverDB`.

### The contract's shape

A contract is ordinary Markdown with these headings. This command reads them by name, so the names
are the interface:

| Heading | Holds |
| --- | --- |
| `## Flavors` | A table, one row per flavor: the flavor name, the upstream source and product, the seed files it governs and the tools that do the work. |
| `## Rules` | The repo's standing rules for every flavor: which files only the tools may write, where its rulings live and who writes them, the precedent a ruling must follow, the privacy rules. |
| `## Flavor: <name>`, one per flavor | Subsections in this order: `### Status`, `### Freeze and derive`, `### Rule`, `### Apply`, `### After`, `### Stage`. Each holds the exact commands, with `<date>`, `<build>` and `<bundle>` placeholders, plus that flavor's nuances. |
| `## Gate` | The commands that must all be green before the hand-back. |
| `## Notes` (optional) | Anything else a run must know: known gaps, issues that track them, sizes, timings. |

A contract may add sections; it may not drop one this table names. A missing section means stop and
say which one. A contract that runs on assumptions is how a list goes stale without anyone noticing.

## Step 2 — Rules that hold for every run

These hold whatever the contract says. Where a contract is stricter, the stricter rule wins:

- **Clean tree first.** In the target, `git status --porcelain` must print nothing. Otherwise show
  it and stop: the run writes a bundle and a commit, and must not sweep up unrelated work.
- **One date.** Take `date +%F` once and use that `<date>` everywhere. Never let a tool read the
  clock.
- **A candidate is a proposal, never a conclusion.** Upstream data says what is possible, not what
  belongs. Every candidate gets a ruling with a one-line reason, recorded through the contract's
  ruling tool, which is the only writer of the rulings file. Never hand-edit a rulings file, and
  never hand-edit a file the contract says only its tools write.
- **Precedent is never re-litigated.** A ruling already recorded stands, and so does every source
  of precedent the contract's `## Rules` names (earlier reviews, curation notes, owner rulings).
  When a candidate looks like something precedent already decided, follow the precedent and cite it
  in the reason.
- **Rule by evidence.** Read each candidate's own data, plus any evidence store the contract names
  (usage logs, telemetry, an earlier review), before ruling. When the evidence is thin, say so in
  the reason. Never invent a citation.
- **Stop on a failed gate inside the tools.** If a coverage gate, sentinel check or refusal in the
  contract's commands fails, show its output and stop. The fix is in the pipeline, not the
  rulings.

## Step 3 — Status

Run the flavor's `### Status` commands. If they report the newest bundle **current** for the source's
newest build, and no `--build` or `--foreverdb` was given, say so and **stop**: there is nothing
to do. Otherwise note the build this run is for, either the new one or the pinned one.

## Step 4 — Freeze and derive

Run the `### Freeze and derive` commands with `<date>` and `<build>` filled in. Report what they print
that the contract says to report: candidate counts by group, flag counts, the unruled count.

## Step 5 — Rule what is new

Run the `### Rule` section's listing command, which prints every unruled key. Rule each one under
Step 2 and the flavor's own guidance. Write every ruling to a TSV in the session's scratchpad (not
the repo), then record them with the contract's recording command, and re-run the listing: it must
report nothing unruled. When a candidate belongs somewhere other than where it was proposed, do
what the contract says (typically: reject it here and add a hand candidate with its reason).

## Step 6 — Apply and regenerate

Run the `### Apply` commands in the order written. Run its report or summary command before its
apply command when the contract says so. Then do every duty the `### After` section lists: rolled
test snapshots, regenerated derived files, a hand-written analysis in the bundle, new manual checks.

## Step 7 — Gate

Run every command in the contract's `## Gate`. All must be green. **If any is red, show the output
and stop without committing**; the owner decides what happens next.

**Every Lua and lint run goes through the bounded runner**, `~/.claude/dev-copilot/bin/ka0s-bounded`,
exactly as the contract's `## Gate` writes it. The plugin's hook refuses an unbounded `luacheck`,
`lua tests/run.lua` or `lizard`. A run that exits **124** hit the time limit and one that exits
**137** was killed, most likely by the memory limit. Report either as exactly that, never as a test
failure or a pass.

**A `retail+forever` addon runs its headless suite under both kit profiles**,
`lua tests/run.lua` and `KA0S_KIT_CLIENT=forever lua tests/run.lua` (`clients-§6`), whichever
flavor this run validated. A seed file is picked per client at load, and a change to one
client's list can still break the other client's load path. If the contract's `## Gate` lists only
one profile, run both anyway and say so.

## Step 8 — Hand back, and commit only if asked

Summarize:

- the repo, the flavor and the build pair (previous to new);
- what was accepted, grouped as the contract groups it, with ids;
- how many were rejected, and why, in broad strokes;
- the flags and their rulings;
- any regenerated file's delta.

Then:

- **Without `commit`:** stop. List the paths to stage, taken from the flavor's `### Stage`, plus any
  test, doc or citation edits the run made.
- **With `commit`:** stage exactly those paths (never `-A` or `.`). Commit with the message form the
  contract's `### Stage` gives, or `Seeds (<flavor>): re-validated against <build> (<date>)`, with the
  summary as the body. **Never push.**

## Orchestrated mode

`orchestrated` in the arguments means an orchestrator's chain runs this command in a subagent. Read
*Orchestrated mode* in `<root>/orchestration/CONTRACT.md` and follow it; this section says what it
means here. Running the orchestrator is the owner's ask for local commits on the work branch, so
Step 8 commits as if `commit` were given. It is never an ask to push. Without the word, nothing in this
section applies.

- **The arguments** are `all-flavors orchestrated rulings=<the attempt file>`, for the repo at the cwd.
- **No `docs/validate-seeds.md`:** return `n/a` with that reason. By hand it stays a stop.
- **Does the last run still hold?** `prerelease.py holds --step seeds` can only say whether an answer
  is waiting. The contract's own `### Status` decides the rest. A flavor holds only when Status says
  current **and** the `### Rule` listing reports nothing unruled beyond what the attempt file already
  holds, open or answered `leave`. When every flavor holds and no answer is waiting, return
  `unchanged`. A current bundle with new unruled keys is not derived again: go straight to Step 5.
- **Apply only what a stored ruling decides.** `clients-§10` gives every new candidate to a person, so
  Step 5 changes: make no new ruling yourself. Only a candidate that a precedent named in the
  contract's `## Rules` already decides, for that same id, is recorded, citing the precedent. Every
  other unruled candidate is a question. So is each row marked
  `needs owner review`, unless the attempt file already holds its answer.
  - `kind: seed`; `id: SEED:<flavor>:<the contract's key>`, so the next run finds it again.
  - Give the candidate's own data and evidence, your recommendation (accept or reject, with the
    one-line reason) and any precedent it resembles. `changes_files` is true. `blocks_release` is
    false: stale seeds only warn.
- **While anything is unruled, stop that flavor after Step 4.** Do not run its `### Apply` commands,
  which refuse unruled keys, and never force them. Commit the frozen bundle with the questions, then
  go on to the next flavor.
- **Answers.** Record each one through the contract's own ruling command, never by hand, with the
  owner as the source of the reason. When the listing then reports nothing unruled, run Steps 6 to 8
  from the bundle already frozen, without deriving again, and mark the answers applied in the same
  commit, the rejections too. An item answered `leave` gets no ruling. It stays unruled, so its flavor's apply waits; say
  so in `summary`.
- **A source, coverage, sentinel or profile failure** returns `failed` with the real output. So do the
  stops of Step 1 (a flavor outside the client set, the wrong product) and a red gate.
- **New manual checks** the contract's `### After` asks for get a blank Result. Never mark one. List
  each under `owner_only`.
