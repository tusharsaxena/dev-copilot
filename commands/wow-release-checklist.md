---
description: Evaluate the Ka0s WoW Addon Standard's releasing checklist (releasing-§2, read from the standard at runtime, never copied) for an addon, and record the answer. Read-only apart from its record. Every blocker and warning id gets pass, block, warn, owed, n/a or not evaluated, each with its evidence; then the verdict, everything still owed, and a proposed version with drafted release notes from the commits since the last tag (releasing-§3). A tested helper (scripts/prerelease.py) computes the mechanical facts. propose only works out the version and the notes; after-bump evaluates the rows that wait for the bump. Writes a dated bundle in the addon, docs/pre-release-checklist/<YYYY-MM-DD>/ (00_SUMMARY, 01_CHECKLIST, 02_OWED, 03_VERSION, facts.json, result.json), which bump-version, wow-release and wow-tag-release read through the helper's ready test. Fixes nothing (wow-pre-release does that), never files a GitHub issue, and commits only its own files, only with commit. Scope is the repo at the cwd, named addons, or all.
argument-hint: [propose | after-bump] [commit] [version=X.Y.Z] [retail=<n>] [forever=<n>] [curseforge=<file>] [rulings=<file>] [all | <Addon>...]
allowed-tools: [Bash, Read, Write, Glob, Grep, WebFetch, mcp__plugin_playwright_playwright__browser_navigate, mcp__plugin_playwright_playwright__browser_navigate_back, mcp__plugin_playwright_playwright__browser_snapshot, mcp__plugin_playwright_playwright__browser_take_screenshot, mcp__plugin_playwright_playwright__browser_click, mcp__plugin_playwright_playwright__browser_evaluate, mcp__plugin_playwright_playwright__browser_wait_for, mcp__plugin_playwright_playwright__browser_tabs]
---

Say whether an addon can be released, and what stands in the way if it cannot. The checklist is the
standard's, read fresh on every run: releasing-§2 lists each **blocker** (a release with one unmet gets no
version bump and no tag) and each **warning** (reported; the owner decides). This command answers every id
on that list with its evidence, proposes the next version (releasing-§3), and records both.

**Read-only apart from its record** (releasing-§2, *The report* and *The record*). It writes two things in
an addon's tree: the dated bundle `docs/pre-release-checklist/<YYYY-MM-DD>/` (*The record*, below) and,
through the helper only, the attempt file `docs/pre-release-checklist/attempt.json`. It changes nothing on
GitHub or CurseForge, and never fixes, bumps, stashes, tags or pushes, nor commits unless passed `commit`.
**It never files a GitHub issue**: not for a blocker, not for an item the owner owes, not for anything
deferred to later, even when the invocation asks for one. What is owed goes in the record's `02_OWED.md`
and nowhere else; when an invocation asks for issues, say that the record holds them instead. (The
2026-12-24 run filed one "Owed before the next release" issue per addon; the owner closed all twenty-one
and ruled that the record replaces them.) Besides these it may change only git's remote-tracking refs
(`git fetch`, for B1) and files in the session scratchpad. The record is not dirt: releasing-§2.B1 reads
the tree without it.

`$ARGUMENTS` (free text, every part optional, in any order; matching ignores case):
- **Scope.** Nothing means the repo at the cwd. **Addon folder names** (as the roster writes them, e.g.
  `KickCD`) mean those sibling checkouts. **`all`** means every addon in the roster's *In-scope addons*
  table.
- **`propose`**: only work out the version and draft its release notes (Step 3). Writes nothing.
- **`after-bump`**: evaluate the rows whose moment is `after bump` as well. It is **said, never guessed**:
  a TOC version that differs from the last tag does not prove a release is under way, because an addon can
  be bumped and never tagged. Without it the moment is `check`, whatever the TOC says.
- **`version=X.Y.Z`**: the owner's own number for this release. It goes in the attempt file
  (`prerelease.py set-version`) and beats the proposal until the release tag. Only the owner's word goes
  there: never pass a number you worked out. One addon in scope only.
- **`retail=<n>`** (e.g. `retail=120107`) and **`forever=<n>`** (e.g. `forever=16001`): the current Live
  interface numbers, as the owner or `/dev-copilot:wow-bump-interface` confirmed them. They are B5's
  evidence for every target of this run, and the report says who confirmed them. The value `unsure` is
  allowed and means nobody has. Any value that is neither a number of the right length (six digits for
  Retail, five for Forever) nor `unsure` is refused by name.
- **`curseforge=<file>`**: the `check.json` that `/dev-copilot:wow-update-curseforge-project check` just wrote for
  this addon. It is B14's evidence with `after-bump`. `curseforge=none` says there is no such file, because
  the addon is not published there; B14 then has to read `n/a` from the TOC, or it is `not evaluated`.
- **`rulings=<file>`**: the addon's attempt file, passed by a chain (*Orchestrated mode*).
- **`commit`**: after writing each addon's record, commit it alone (*The record*, below). Without it the
  record is left uncommitted and listed, and an uncommitted record does not count as ready.

`propose` and `after-bump` do not go together, and `propose` takes neither `commit` nor `version=`: refuse
the pair by name. Any other word but `orchestrated`: say which one and stop.

## Keep it apart from its neighbors

| Command | Owns |
|---|---|
| `/dev-copilot:wow-pre-release` | **Getting an addon ready.** It runs the specialists that clear these rows, in order, and this command last. This command fixes nothing: it names the fix. |
| `/dev-copilot:bump-version` | **The bump** (B12). For an addon it refuses unless the helper's `ready` test accepts this command's committed record. It runs no part of this checklist. |
| `/dev-copilot:wow-automated-tests` | **The four-suite battery** (B4) and the write-up that records the test and sim re-look (B15), with `release=X.Y.Z`, before the bump. This command reads that bundle and never makes one. |
| `/dev-copilot:wow-release`, `/dev-copilot:wow-tag-release` | **The release and its tag.** `wow-release` re-runs this command with `after-bump`; the tag needs that record to be ready. |
| `/dev-copilot:wow-revendor-libka0s`, `/dev-copilot:wow-revendor-standards` | **The re-vendors** that clear B2, B3 and B6 (`/dev-copilot:wow-update` runs both). |
| `/dev-copilot:wow-bump-interface` | **The Interface numbers** (B5). This command reads them and names the fix. |
| `/dev-copilot:wow-standards-audit`, `/dev-copilot:wow-apply-fixes` | **The audit** that B17 and W6 read, and the code fixes that close its rows. |
| `/dev-copilot:wow-validate-seeds`, `/dev-copilot:wow-debug-coverage` | **The seed lists** (W5), and **the debug check** that B18 and W7 read. |
| `/dev-copilot:sync-docs` | **Doc drift outside the README.** B13 runs its analysis in report-only form, its README step left to B16; any change it would make blocks until it is run and committed. |
| `/dev-copilot:wow-readme` | **The README.** B16 runs its `check` (Steps 0 to 2, read-only); the fix is its `apply` (or `sync-docs`, which runs it). |
| `/dev-copilot:wow-update-curseforge-project` | **The CurseForge page.** B14 is `after bump`: the description is a copy of the merged README and the bump adds its Version History row. After the bump B14 reads its `check`, which writes nothing to CurseForge; its `apply` is the release step that clears B14 (releasing-§4, after the merge and push). |
| `/dev-copilot:wow-screenshot-showcase` | **The gallery.** W3 names it when the screenshots are older than the look. |
| `/dev-copilot:wow-curseforge-releases` | **After the tag** (releasing-§5): confirming CurseForge built the file. Out of this command's reach, because it runs before the tag. |
| `/dev-copilot:wow-settings`, `/dev-copilot:wow-test-sim-mode-data` | **The work whose smoke rows this command counts.** Each adds rows with blank Results; B8 blocks on them until they are passed or ruled. |

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no target** (no addon, no `all`) — print exactly this and stop: "`/dev-copilot:wow-release-checklist` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`, `kind=addon`** — Continue. With no target named, the target is this repo.
- **`profile=wow`, `kind=library`** — say that LibKa0s releases by its own `docs/releasing.md` (releasing-§7) and that this command checks addons, then stop.
- **`profile=wow`, any other kind** (`standards`, `tooling`) — with a target named, continue against the named sibling checkouts; with none, say that this command checks an addon, that a `<kind>` repo is not one, and that it takes addon names or `all`, then stop.

## Scope

With targets named, resolve each as a sibling checkout `../<Folder>` of the repo the command runs in. For
`all`, read the folders from the roster, never from a list you remember:

```sh
roster=../WowAddonStandards/standards/ADDONS.md
sed -n '/^## In-scope addons/,/^## Ka0s-owned/p' "$roster" |
  sed -nE 's/^\| [^|]+ \| `\.\.\/\.\.\/([A-Za-z0-9]+)\/` \|.*/\1/p'
```

A named folder that is not in the roster is refused by name; the rest still run. Run the profile check
above against each target, and skip a target that is not an addon checkout. **More than one target:** check
each in roster order and print one report per addon, each under its own heading, then a one-line-per-addon
summary table (addon, verdict, blockers left, proposed version, record path). Each addon gets its own record
in its own repo.

## Step 0 — Fetch the standard

The checklist is **living** and it lives in the standards repo. Fetch it rather than working from memory,
and **never write its text into the addon** or into this command's report beyond the id and a few words
naming each check.

- **`standards/STANDARDS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/standards/STANDARDS.md>

Follow its Sections list and fetch these sections whole: **`releasing`** (the subject), **`versioning-git`**,
**`packaging`**, **`automated-tests`**, **`testing`**, **`clients`**, **`toc-file`**, **`documentation`**,
**`savedvariables`**, **`performance`**, **`preview-mode`**, **`debug-logging`** and **`audit-review-history`**. Hard-code only the entry point and
discover each section file by **following the Sections list**. Never hard-code an individual section
filename.

The parts this command leans on, as numbered in standard v2.151.0 (re-check each number in the version you
fetched, because numbering can move):

- **releasing-§2:** the checklist, its terms (`<tag>`, the newest LibKa0s tag, the current standard version,
  the repo slug, *A smoke check, and new since `<tag>`* and *A `Result:` line's state*), the *Evaluated by*
  moments (`check`, `after bump`), the report's six states and the rule that a blocker that is
  `not evaluated` blocks, and *Waivers* (which ids the owner may waive). Blockers releasing-§2.B1 to B18,
  warnings releasing-§2.W1 to W7.
- **releasing-§3:** the version proposal. **releasing-§4:** the order of operations this report's *Next*
  line follows. **releasing-§1:** one addon, its own version, the `<X.Y.Z>-release` tag.
- **The rules the evidence cites:** the release gate (automated-tests-§3), the payload byte-identity test
  (testing-§11), the three-place standard reference (documentation-§6), the TOC Interface shape
  (toc-file-§3), the clients table and the per-client Result lines (clients-§1, clients-§6), the migration
  runner (savedvariables-§1), the perf capture and its bundle (performance-§7, performance-§8, the
  exemption in performance-§12), the release-time re-look at sample data (preview-mode, *Kept current at
  every release*), the seed lists (clients-§10) and the issue labels (audit-review-history, *Pending-audit decisions live
  in GitHub issues*).

**Fetch faithfully.** Use
`curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>` via Bash, saving to
the session scratchpad (never the repo), and `Read` the saved file.
- A sibling `../WowAddonStandards` checkout may stand in only if it is clean and its HEAD equals
  `git ls-remote origin master`. A checkout with local commits describes a standard nobody else is held to.
- WebFetch is a last-resort fallback, and its output is lossy.
- **If the standard cannot be resolved, stop.** A release checked against a remembered checklist is worse
  than none.
- **If the fetched standard has no `releasing` section** (a standard older than v2.138.0), stop and say so.

**The fetched list is the list.** Build the run's checklist from the fetched releasing-§2: every
`releasing-§2.B<n>` and `releasing-§2.W<n>` id in it, in order, with its *Evidence*, *Fix* and *Evaluated by*
text. An id this command describes below that the fetched list no longer carries is retired: skip it and
say so once. An id the fetched list carries that this command does not describe is evaluated from its own
*Evidence* text, exactly as written: a check added to the standard is a check this command runs on its next
invocation. Where the fetched *Evidence*, *Fix* or *Evaluated by* text of an id differs from this command's
description of it below, the fetched text wins: evaluate by it, and say once in the report which id's
description here is stale. Record the version the fetched `STANDARDS.md` names; every citation in the report must exist in
the fetched files.

## Step 1 — The mechanical facts

Per addon, run the helper from inside the addon's checkout (`<root>` is the detector's `root=`):

```sh
git fetch --quiet
python3 "<root>/scripts/prerelease.py" > "<scratch>/prerelease-<Addon>.json"
```

Read the addon's own `CLAUDE.md` first when the session started elsewhere: it holds the commit gate B4 runs.

The `git fetch` updates the remote-tracking refs only, so B1's behind count is current; if it fails, B1 is
`not evaluated`. The helper reads git and HEAD only (never the working tree), runs one `git ls-remote` for
the newest LibKa0s tag and one HTTP GET for the standard's current version, and writes nothing. It prints
JSON with these keys; read the file and take each fact from it rather than recomputing it by hand:

| Key | What it holds | Feeds |
|---|---|---|
| `branch` | current and default branch, `dirty` (porcelain lines, without the record folder), `record` (porcelain lines under `docs/pre-release-checklist/`, listed apart and never dirt), `ahead`/`behind` against the upstream | B1 |
| `tag` | the newest `<X.Y.Z>-release` tag by version order, its commit and date; `null` when there is none | every `<tag>` term |
| `libka0s` | the provenance line's version and `file:line`, the newest tag at the remote, `current` | B2 |
| `standard` | the three places present, each quirks file (present, expected for the roster's Clients, its stamp), the current standard version, `stamps_current` | B3, B6 |
| `interface` | each TOC's `## Interface:` numbers per client, the README Interface badges, `badges_match` | B5 |
| `smoke` | every check in `docs/smoke-tests.md` at HEAD; `since_tag` (each with `why`: new since the tag, its opening line changed since the tag other than in its Result text, or no tag at all), `blocking` (those not cleared or retired) and `older_open`. Each Result has releasing-§2's state (`cleared`, `failed`, `retired` or `blank`, from the line's opening words after optional markdown and a `Retail:`/`Forever:` label), its `date` (the first `YYYY-MM-DD`) and, for one line holding a part per client, `clients` (each part's state and date); a check's state is `cleared` only when every Result is cleared or retired, and `no-result-line` when it has none (`retired_mark` flags one whose id line says retired, which counts only once a `Result: retired` line records it). A Result wrapped onto the next line and each per-client result column of a matrix table are read | B7, B8, W1 |
| `roster` | the roster's Clients value and the repo slug | B5, B6, B7, B9 |
| `schema` | `NS.SCHEMA_VERSION` at the tag and at HEAD, the migration and database files changed, the added migration steps; `changed` is `true`, `false` or `null` (files changed, no clear step: read the diff) | B10 |
| `hot_paths` | the newest `docs/perf-analysis/<stamp>/` bundle and its commit, the base (the tag or that bundle, whichever is later), each Lua file changed since the base (vendored `libs/` files included, flagged `vendored`; `tests/` and `tools/` left out) with the hot-path markers in its diff and in the file, and `debug_named` when the file's name names a debug or diagnostic mode (a debug log or its timing watch, a probe, a perf run's panel, sampler or verbs), a hint only | B11 |
| `version` | the TOC `## Version:` at HEAD and at the tag, the README Version History's top row and date | B12, releasing-§3 |
| `proposal` | the base version, the level and version proposed, the commits that set it, each commit's level and reason, and `flags` (default keys removed over the range) | releasing-§3 |
| `screenshots` | the newest commit date under `media/screenshots/`, and the player-file commits since the tag newer than it | W3 |
| `pkgmeta` | `.pkgmeta`'s `ignore:` list, the player files changed since the tag, `nothing_for_players` | W4 |
| `curseforge` | each TOC's `## X-Curse-Project-ID:` value (`null` when the field is absent), the `# X-Curse-Project-ID:` comment standing where it would go, and `published` (any TOC carries the field) | B14 |
| `audit` | the newest `docs/audits/` bundle, its commit and standard version, and `claimed`: the commits after it whose subject starts with one of its deviation ids. A claim alone never closes a row | B17, W6 |
| `attempt` | what the attempt file holds: the owner's `version`, the confirmed `interface`, `waivers` and `open_questions` | B5, B11, B17, releasing-§3, the verdict |

A key that carries `error`, `newest_error` or `current_error` could not be computed: its checks are
`not evaluated`, never passed. A helper exit of 2 (not a git checkout, no root TOC) skips the addon with the
reason.

## Step 2 — Evaluate every id

Walk the run's checklist in order. For each id, give one state and its evidence: the command run and what
it printed, or the `file:line` read. The states are releasing-§2's: `pass`, `block`, `warn`, `owed`,
`n/a` (with the reason) and `not evaluated` (with what failed). **A blocker that is `not evaluated` is
reported as blocking.**

**Waivers.** The fetched *Waivers* part lets the owner waive two things, each with a waiver in the attempt file
(`prerelease.py waive`, dated, with the owner's reason). A waived B11 keeps its evaluated state and does not
block: write `block (waived by the owner <date>: <reason>)` in the report. In B17 only single deviations are waived,
each by its own id: such a row counts as closed, and B17 is `pass` once no other row is open. There is no waiver
for B17 as a whole. Never add a waiver yourself, and
never read one from anywhere but the attempt file. Smoke rows are never waived; they are run or ruled.

**Which moment.** At `check` (the default), B12 and B14 are `owed`: they read what the bump writes. Every
other blocker is evaluated now, B4's battery and B15 included, because the battery runs before the bump
(automated-tests-§3). With `after-bump`, **no blocker may stay `owed`**: a row that
cannot be evaluated then is `not evaluated`, which blocks. When the TOC version differs from the last tag's
and `after-bump` was not said, note in one line that the addon was bumped and not tagged, and evaluate at
`check`.

**After the bump, rows evaluated only at `check` are carried over**, B2, B3, B5 and B6 among them: a LibKa0s tag or a
standard version that lands between the bump and the tag waits for the next release. The **ready record** is the newest
one in the tree just before the newest `Release X.Y.Z` commit for the TOC's version (a same-day run may have
rewritten its folder since, so read it from git):

```sh
bump=$(git log -1 --format=%H --grep='^Release X\.Y\.Z$')
git ls-tree --name-only "$bump^" docs/pre-release-checklist/      # the newest dated folder
git show "$bump^:docs/pre-release-checklist/<YYYY-MM-DD>/result.json"
```

Copy each such row's state, with the evidence `carried from the ready record of <date>`, and its `closed_deviations`.
This is sound only while nothing but the bump, the record folder and `docs/curseforge.json` changed since, which the
helper's `state` checks: when it prints `stale` for another reason than an earlier re-check's own rows, evaluate every
row. Evaluate B1, B4, B9, B12, B13 and B14 again.

**A dirty tree.** Evaluate HEAD and go on; do not stop. B1 is `block` with each path, and B4's quick gate is
`not evaluated`, because a gate run over uncommitted files says nothing about HEAD. This command may have to
write its record after an earlier step failed and left edits behind.

### The blockers

- **releasing-§2.B1 — clean, current branch.** *At `check`:* `branch.dirty` is empty, and the branch
  contains all of origin's default branch (after the `git fetch`,
  `git rev-list --count HEAD..origin/<default>` prints `0`). A release may be prepared on a feature branch.
  *After the bump:* `branch.current` is also `branch.default`, and `git rev-parse HEAD` equals
  `git rev-parse origin/<default>`: the bump is merged and pushed. Name each dirty path; never stash or
  clean it. An uncommitted record from an earlier run (`branch.record`) is not dirt and does not block: this
  run rewrites it if it is today's. An uncommitted `docs/smoke-tests.md` whose only edits are `Result:` text
  is the owner's own work: name it as such, and never commit it here.
- **releasing-§2.B2 — vendored LibKa0s is the newest tag.** `libka0s.current` is `true`. The byte-identity
  half is proved by B4's commit gate. *Fix:* `/dev-copilot:wow-update`.
- **releasing-§2.B3 — the standard reference is current.** All three `standard.places` are `true` and
  `standard.stamps_current` is `true`. *Fix:* `/dev-copilot:wow-update`.
- **releasing-§2.B4 — the four-suite battery.** Two halves, both read at `check` and again after the bump;
  `pass` needs both.
  **The quick gate, at HEAD, every time:** run the commit gate exactly as the addon's `CLAUDE.md` writes it,
  through the bounded runner (for example `~/.claude/dev-copilot/bin/ka0s-bounded lua tests/run.lua`, the
  same with `KA0S_KIT_CLIENT=forever` for a dual-client addon, and
  `~/.claude/dev-copilot/bin/ka0s-bounded luacheck .`); green, with the totals. A run that exits 124 hit the
  time limit and 137 was most likely killed by the memory limit: say exactly that, never a pass. The suites read docs, so this
  half runs even when only documents changed since the battery.
  **The battery:** the newest `docs/automated-tests/<run>/` bundle whose `manifest.json` names the release
  version (the version of Step 3; after the bump, the TOC's). Read the manifest, never console text: all
  four suites `pass`, `suites.tests.failed` `0`, `suites.complexity.warnings`, `blindFiles` and, where
  present, `crashedFiles` at `0` (a suite at `skip` is not a pass, except `perf` where the addon ships no
  `tests/perf.lua`, or holds the performance-§12 exemption). It must also still cover the tree:
  `python3 "<root>/scripts/prerelease.py" holds --repo <path> --step tests --version X.Y.Z` prints `holds` and exits 0, else
  quote its reason. For a dual-client addon, its `ANALYSIS.md` records the Forever pass at 0 failed.
  No such bundle: `block`, with the fix `/dev-copilot:wow-automated-tests release=X.Y.Z commit`
  (`/dev-copilot:wow-pre-release` runs it). When the battery was held back because a question that blocks
  the release is open, accepted work is not done, or its trial was red, say what it is waiting for and name the
  question ids.
  **Never** run `tests/_kit/run-automated-tests.sh` here: it writes a bundle into the tree.
- **releasing-§2.B5 — each Interface number is current.** The TOC line's shape matches the roster's Clients
  value (`interface.tocs[].clients` against `roster.clients`); the Forever number equals clients-§1's table
  in the fetched standard; the Retail number is the current Live Retail interface. Take the Live numbers from
  `retail=` and `forever=`, else from the attempt file's `interface`, else, by hand only, determine them the
  way `/dev-copilot:wow-bump-interface` does. When one is `unsure` or cannot be determined for certain, never
  guess and never stop to ask: the row is `not evaluated`, which blocks, and names the number to confirm (the
  TOC's, and the one you believe is Live when they differ). The owner's confirmed number, passed as
  `retail=<n>` or `forever=<n>` on a re-run, is then the evidence: say so in the Evidence cell.
  `interface.badges_match` is `true`. *Fix:* `/dev-copilot:wow-bump-interface`.
- **releasing-§2.B6 — each client's quirks catalog is current.** Each `standard.quirks` row with
  `expected: true` is `present` with the current stamp; a present file with `expected: false` is a retired
  name and is reported here. The files are `docs/midnight-quirks.md` (Retail) and `docs/forever-quirks.md`
  (Forever). *Fix:* `/dev-copilot:wow-update`.
- **releasing-§2.B7 — a dual-client addon loads clean on each client.** `n/a` unless `roster.clients` is
  `retail+forever`. Find the load check in `docs/smoke-tests.md` (no Lua error at login and after
  `/reload`, naming its clients) and its result per client in either of the standard's two shapes: one
  `Result:` line holding a part per client (the helper's `clients` on that result), or one
  `Result (Retail):` and one `Result (Forever):` line (the result's `label`). Each client's result must be
  `cleared` with a `date` on or after `tag.date`; a cleared result with no date does not meet B7. Quote
  the line or lines with their `file:line`.
- **releasing-§2.B8 — no smoke debt since the last release.** `smoke.blocking` is empty. The checks are those
  new since `<tag>` and the states are releasing-§2's terms, which the helper applies: *A smoke check, and
  new since `<tag>`* (the id absent from `git show <tag>:docs/smoke-tests.md`, or the line that opens it an
  added line of the diff; an edit to its `Result:` text alone is not new) and *A `Result:` line's state*
  (`cleared`, `failed`, `retired` or `blank`, read from the line's opening words). A check is cleared only
  when every Result line is cleared or retired; a blank or failed line, or no Result line, blocks. List each
  blocking id with its `why`, its state and its `file:line`; for a `no-result-line` check with
  `retired_mark`, say that a `Result: retired` line would clear it. Never mark a smoke row yourself.
- **releasing-§2.B9 — no open critical or high bug.** With the slug from `roster.slug`:
  `timeout 30 gh issue list --repo <slug> --state open --label bug --label severity:critical`, then the same
  with `severity:high`. Both empty: `pass`. `gh` unreachable or unauthenticated: `not evaluated`, which blocks.
- **releasing-§2.B10 — a changed schema has an upgrade test.** `n/a` when `schema.changed` is `false` or
  there is no tag. When it is `null`, read the diff of `schema.files_changed` and decide, saying why. When the
  schema changed, look in `tests/` for a test that seeds a store stamped with `<tag>`'s schema version, shaped
  like `<tag>`'s defaults (`git show <tag>:<defaults file>`), runs the migration runner and asserts the stored
  values at their new paths; name it with its `file:line`, and it must pass in B4. None: `block`, and with
  `rulings=` also a `code` question with the id `B10`, for `/dev-copilot:wow-apply-fixes` to build.
- **releasing-§2.B11 — changed hot paths have a fresh capture.** Read the diff of each `hot_paths.files`
  entry from `hot_paths.base` (`git diff <base>..HEAD -- <file>`) and judge whether it changes hot-path code:
  an `OnUpdate` handler, a combat event handler or a tooltip fill. The markers are hints, not the verdict: a
  marker in an untouched part of the file is not a change to it, and a hot handler can change with no marker
  on the changed lines. Entries with `vendored: true` (a re-vendored library under `libs/`) ship in the
  package and run on the addon's frames, and releasing-§2.B11 has no exclusion for them: judge them the same
  way (for example a new `OnUpdate` in `libs/LibKa0s/`). A handler that runs only while a debug or diagnostic
  mode is on (a debug log's long-frame watch, a probe, a perf run's panel or sampler) is not a hot path,
  vendored or not: read the diff for the gate (the handler set only while the mode is on and cleared when it
  goes off) and judge that change `n/a`, naming the gate's `file:line`. `debug_named` points at the likely
  files; it is a hint, not the verdict, and a debug-named file can still change a handler that runs in
  normal play. Name the files and the handlers. `n/a` when none changed (say so) or the addon holds
  the performance-§12 exemption; `pass` when `hot_paths.base` is a perf bundle committed after the last such
  change; otherwise `block`, with the fix: an in-game capture by performance-§7, recorded with
  `/dev-copilot:wow-perf-analysis`. The offline perf suite never stands in for that capture.
- **releasing-§2.B12 — the version is named everywhere.** `owed` at `check`. With `after-bump`, the TOC
  `## Version:`, the README Version History's top row (`version.readme_top`, with its date) and any code
  constant or README badge carrying the version all name the new one.
- **releasing-§2.B13 — no doc drift outside the README.** Read the plugin's own `sync-docs` spec and its WoW
  overlay (both under `<root>`, the overlay named after its command) and run their analysis over the addon **in report-only form**:
  every finding it would act on (a stale count, a slash table out of parity, a dead export, a broken
  comment citation, a doc that misdescribes the code) is listed with its `file:line` and nothing is edited.
  The overlay's README step (`/dev-copilot:wow-readme`) is not part of B13; B16 runs it, so a README
  finding is named there and never counted twice.
  **A finding the owner ruled on does not block.** When the attempt file holds its question (`DOCS:` or `DEAD:`, the
  same finding on the same evidence) with the answer `no`, `never`, `not now` or `leave`, list it as `ruled by the owner
  <date>: <answer>` and go on. An unanswered one blocks, and so does an accepted one whose work is not done.
  Any other finding: `block`, with the fix: run `/dev-copilot:sync-docs` and commit. After the bump, look only at
  the files changed since the last record whose B13 was `pass` (`git diff --name-only <its evaluated_head>..HEAD`);
  with no such record, look at everything.
- **releasing-§2.B14 — the CurseForge page matches the repo.** Evaluated `after bump` (owner ruling of
  2026-12-26): the description is a copy of the merged README and the bump adds its Version History row.
  *At `check`,* only one half is read: `docs/curseforge.json` exists at HEAD (when it is missing, `block`; do
  not seed it, because seeding writes into the tree). With the file there the row is `owed — after the bump
  (/dev-copilot:wow-update-curseforge-project apply)`, even when the page matches today's README, and an
  `owed` B14 never blocks the bump. `n/a`, at any moment, when the addon is not published on
  CurseForge: `curseforge.published` is `false`, because no TOC carries the `## X-Curse-Project-ID:` field
  (toc-file-§1: published means the project exists, and the field goes in when it is created). Cite the TOC
  and its `# X-Curse-Project-ID:` comment (Ka0s Skin Tester's says "never published on CurseForge"); a TOC
  with no field and no comment is still `n/a`. *With `after-bump`,* the bump must be on the default branch and
  pushed (`branch.current` is `branch.default`, `branch.ahead` and `branch.behind` are `0`); when it is not,
  the row is `not evaluated`, which blocks. Then read `curseforge=<file>` when it was given. It must be this
  addon's (`addon`), of the merged page (`preview` is `false`, and `commit` is on the default branch and holds the
  bump), taken after the last CurseForge save. Any row whose `action` is `update` is a difference. A row that
  is `unread`, or a file that fails one of these tests, makes B14 `not evaluated`. A `refused` row is reported and
  read on its reason: a repo value that cannot be written is a difference, a live slug off the usual form is not. Without the file, by hand, run
  the `check` of `/dev-copilot:wow-update-curseforge-project` for the addon, reading its spec from
  `<root>/commands/`: it reads the live project through the browser and writes nothing to CurseForge. Any
  difference in the description or the settings: `block`, with the fix: that command's `apply`. No browser, the
  owner not logged in, or no file when orchestrated: `not evaluated`, which blocks.
- **releasing-§2.B15 — the test and sim data were re-looked at.** Evaluated at `check`: the `ANALYSIS.md`
  of B4's release bundle carries a `## Preview and simulation data` section with one of preview-mode's four
  answers (Current, Refreshed, Deferred, Not applicable) and its evidence. **A P1 row left open blocks**,
  whatever the answer: wrong or unsafe sample data does not ship. Read the newest `docs/test-sim/<date>/` fix
  list for one. *Fix:* `/dev-copilot:wow-test-sim-mode-data release`, then the battery again.
- **releasing-§2.B16 — the README passes `/dev-copilot:wow-readme check`.** Read
  `<root>/commands/wow-readme.md` and run its `check` mode for the addon, Steps 0 to 2, **read-only**,
  against the documentation-§1 of the standard this run already fetched (never a second fetch): every rule
  it runs, with the Usage shapes that fail named in full by documentation-§1 item 5 and anti-pattern #148,
  not by a list kept here. List each finding with its `file:line` (the counter's table rows included). No
  finding: `pass`, naming the README's line count and the counter's rows. A finding whose `README:` question the owner
  answered `no`, `never`, `not now` or `leave` is listed as ruled and does not block, exactly as in B13. Any other finding: `block`, with the
  fix: `/dev-copilot:wow-readme apply` (or `/dev-copilot:sync-docs`, which runs it), then commit. A missing
  README.md at HEAD is a finding. When the skill cannot run at all: `not evaluated`, which blocks.
- **releasing-§2.B17 — no open MUST deviation in the newest audit, at Medium or above.** Read the newest
  `docs/audits/<date>/` (`audit.bundle`; a `-2` folder is newer than its date), and in it every MUST row with its grade, read
  from each row, because audits lay the grade out differently. The bundle is frozen, so its rows never say
  *closed*. A row is closed only when both hold: a commit after the audit starts with its id
  (`audit.claimed`; a subject opening `<ID>: `, or `<ID> + <ID>: `), **and** you read the cited lines at HEAD and find the rule met. A commit that names the
  id while the rule is still broken leaves the row open. A row in the addon's documented deviations, or the
  owner's waiver of that deviation id, closes it too. List each row a commit closed, and only those, in
  `result.json`'s `closed_deviations`, with the commit and the `file:line` you read: the helper checks both. Any open row at Medium or above: `block`, with the fix `/dev-copilot:wow-apply-fixes`
  for the ids the owner accepts. No audit bundle at all: `not evaluated`, which blocks, with the fix
  `/dev-copilot:wow-standards-audit`.
- **releasing-§2.B18 — the log can explain a bug, and no debug line is unsafe.** Read the newest
  `docs/debug-coverage/<date>/` (a `-2` folder is newer than its date): the rows of `03_FIX_LIST.md` that block,
  and the ledger in `04_PLAN.md`. The bundle must still cover the tree:
  `python3 "<root>/scripts/prerelease.py" holds --repo <path> --step debug` prints `holds`. A reason that names
  waiting answers is `block`. Any other reason, or no bundle at all, is `not evaluated`, which blocks. A row is closed by the same two halves as B17: a commit, and the cited code read at HEAD, or, for a
  flow the owner ruled out, its row under `## Not traced on purpose` in `docs/debug.md`. Any blocking row open: `block`,
  naming the question ids and each `file:line`. *Fix:* `/dev-copilot:wow-debug-coverage`. This command never runs that check itself.

### The warnings

- **releasing-§2.W1 — older smoke debt.** `smoke.older_open`: the count, then the ids with their states,
  grouped by theme.
- **releasing-§2.W2 — open lesser bugs and enhancements.** `gh issue list --repo <slug> --state open` with
  `--label bug --label severity:medium`, the same with `severity:low`, and with `--label enhancement`:
  counts and titles. `gh` unreachable: `not evaluated` (a warning never blocks).
- **releasing-§2.W3 — screenshots older than the look.** From `screenshots.visual_candidates`, name the
  commits that change what a player sees (draw code, skin tokens, a layout, a settings page), judged from
  each commit's diff. None: `pass`. *Fix:* `/dev-copilot:wow-screenshot-showcase`.
  Then the **showcase staleness line**: run `ka0s-showcase staleness <addon path>` (if the bare name is not
  found, `"${CLAUDE_PLUGIN_ROOT}/bin/ka0s-showcase"`). It prints JSON `{present, commit, date, ui_commits}`, where
  `ui_commits` counts the commits since the captures that touched `core/`, `modules/`, `settings/`, `ui/` or
  any `*.xml`, outside `libs/` and `tests/`. `present` false: print and record nothing. Otherwise add
  `Showcase: captured at <commit> (<date>), N UI commits since` to the Evidence cell and, when N is above 0,
  `Re-run /dev-copilot:wow-screenshot-showcase to refresh the screenshots.` A non-zero exit reads
  `Showcase: staleness unknown (<first error>)`. The line only informs: it never blocks, never asks, and never goes into the README
  or the release notes.
- **releasing-§2.W4 — nothing for players changed.** `pkgmeta.nothing_for_players` is `true`: every commit
  since the tag touches only paths `.pkgmeta` ignores.
- **releasing-§2.W5 — the seed lists are checked against the current game build.** `n/a` with no
  `docs/validate-seeds.md`. Otherwise run each flavor's `### Status` commands from that contract, read-only
  (or take the `seeds` step's result when the chain passed one): every flavor current is `pass`; a flavor
  that is behind is `warn`, naming the build. A source that cannot be read: `not evaluated` (a warning never
  blocks). *Fix:* `/dev-copilot:wow-validate-seeds`.
- **releasing-§2.W6 — open MUST deviations graded Low.** The MUST rows B17's test finds open at Low or Info:
  their count, ids and a few words each.
- **releasing-§2.W7 — noisy debug output, and small gaps in it.** The rows of B18's bundle that do not block and are
  still open: their count by kind, and each with its `file:line`; then the bundle's counts (lines in a normal session, in
  a steady state, in the report). *Fix:* `/dev-copilot:wow-debug-coverage fix`, for the rows the owner wants.

## Step 3 — The version proposal and the release notes

**With `after-bump`, propose nothing and draft nothing.** The version is the TOC's. Copy the whole `version` object
(`value`, `chosen_by`, `level`, `why`, `notes`, `perf_note`) unchanged from the ready record before the
`Release X.Y.Z` commit (Step 2, *Which moment*). That number and those words are public already. A ready record that names
another version than the TOC is a finding: say so, and give B12 `block`.

**The owner's word first.** When the attempt file holds a chosen version, or notes the owner edited, use them as
they stand and say they are the owner's; print the proposal you would have made beside a number that
differs, in one line. The rest of this step fills in what the attempt file does not hold.

Start from the helper's `proposal` and confirm it against the diffs, by releasing-§3: **major** for a
breaking change (a stored setting removed or renamed with no migration step carrying the value, a slash verb
or option removed or renamed with no alias, a changed `NS.API.v1` member), **minor** for anything new a
player can use, **patch** for fixes only; the highest level found wins. The helper reads commit words and
the defaults diff, so read the commits it ranked and each entry in `proposal.flags`, and raise or lower the
level when the diff says otherwise, naming the commit and the reason. With no tag, the first version is the
owner's: say so and propose nothing. When W4 holds, say a release would ship the same package under a new
number. The proposal is the owner's to confirm (releasing-§4); nobody picks a number to match another
addon's, the first release excepted (releasing-§1).

**Draft the release notes**, the highlights cell of the README's Version History row, exactly as it will be
written (documentation-§1 item 11):

- Read `git log <tag>..HEAD`, subjects and bodies (the bodies carry the why), and check it against
  `git diff --stat <tag>..HEAD` so nothing sizeable is missing. With no tag, the range starts at the date of
  the README's top Version History row, or at the first commit when there is none. Say which was used and how
  many commits it spans. For an addon bumped and never tagged, the range still starts at the last tag, not at
  the untagged bump.
- **3 to 5 highlights**, the changes a player cares about: headline features, and the fixes players were
  waiting on. Past tense, in a player's words ("Added /foo command"), one line each, no sub-bullets, no
  commit hashes, issue or PR numbers, or author names. Trivia is left out. A purely internal release says so
  in one line instead of padding.
- **Every highlight traces to a real commit in the range.** No aspirational or filler entry. With nothing in the
  range, say so and draft nothing.
- Each highlight carries a `- ` prefix, one included, and they are joined with `<br>`, so the cell stays one row.
- **Run the de-AI pass over the cell** before it is stored (documentation-§1, anti-pattern #77): the
  `/humanize` skill, or an audit against a published catalog of AI-writing patterns. Bold lead-ins on every
  bullet, a three-item rhythm the release did not have, and "significantly improved" where a number belongs
  are the usual tells. Say in the report that it ran.

**The perf sentence.** When the battery's manifest shows `perf` skipped for one of the two sanctioned reasons
(no `tests/perf.lua`, or the performance-§12 exemption), automated-tests-§3 wants the release notes to say that
three suites, not four, covered the release, and why. Read the reason from the manifest and write one sentence
into `result.json` as `version.perf_note`, kept apart from the highlights because it says how the release was
checked, not what changed. For example: "Verified against lint, tests and complexity. This addon ships no
`tests/perf.lua`, so the perf suite was skipped, not measured: three suites covered this release, not four."
The bump puts it last in the cell. When `perf` ran, `perf_note` is `null`. A perf skip for any other reason
fails B4.

**`propose` ends here.** Print the version, its level, the commits that set it, the drafted notes, and whose they
are (the owner's or this command's). Write nothing in the tree, and evaluate nothing else.

## The report

Print one report per addon, in this shape:

```
## <Addon> — release checklist (<YYYY-MM-DD>, <check | after the bump>, standard vX.Y.Z)

Last release: <tag> (<date>), <n> commits since. HEAD <short sha> on <branch>.

| Id | Check | State | Evidence |
|---|---|---|---|
| releasing-§2.B1 | Clean, current branch | pass | `git status --porcelain` empty (record left out); 0 behind origin/master |
| ... every blocker, then every warning, in the fetched order ... |

Verdict: ready | blocked by B<n>, B<n>, ...
Proposed version: X.Y.Z (<level>, set by <short sha> "<subject>", ...)   — the owner confirms it
Release notes: <the highlights cell, and the perf sentence when there is one>
Next: <the first step of releasing-§4 still open, with the command that clears it>
```

Keep each Evidence cell to the command and what it printed, or the `file:line` read, cut to what proves
the state; put long lists (smoke ids, files, commits) in a short block under the table instead.

**The verdict.** It is *ready* only when all of these hold:

- every blocker is `pass`, `n/a` or waived; at `check`, B12 and B14 may also be `owed`, and after the bump
  none may;
- **no question in the attempt file that changes files or blocks the release is still open**
  (`prerelease.py questions list --repo <path>`), whatever the rows say. An accepted answer whose work is not
  done is still open. An open P1 sample-data row is such a question. Name each one in the *Verdict* line.

Otherwise it is `blocked`, naming **every** blocking id and question, not the first.

The *Next* line follows releasing-§4's order. *Blocked:* `/dev-copilot:wow-pre-release` for what a command can
clear, and the owner's rows for what only the owner can. *Ready at `check`:* `/dev-copilot:wow-release`. *Ready
after the bump:* the push of this record, then the tag, `/dev-copilot:wow-tag-release X.Y.Z`, on the owner's
ask. *After the bump with B14 blocking:* `/dev-copilot:wow-update-curseforge-project apply`, then this command
again with `after-bump`. End each report with `Record: docs/pre-release-checklist/<YYYY-MM-DD>/` and
whether it is committed. Then stop: the next step is the owner's.

## The record

After the report is settled, write it to the addon's own repo, `<addon>/docs/pre-release-checklist/<YYYY-MM-DD>/`,
named for today's local date (`date +%F`), with the Write tool. One folder per addon per day:

| File | What it holds |
|---|---|
| `00_SUMMARY.md` | `# <Addon>: release checklist, <YYYY-MM-DD>`, then the moment (`check` or `after-bump`), the standard version, HEAD (short sha) and its branch, the last tag with its date and the commits since, `Verdict:`, `Proposed version:` (with "the owner confirms it"), `Next:` (the first open step of releasing-§4 and its command), and a count line: blockers passed / blocking / owed / n/a / not evaluated, warnings raised. |
| `01_CHECKLIST.md` | The report's table, every id in the fetched order with its state and evidence, and under it the long lists (smoke ids with `file:line` and `why`, hot-path files and handlers, commits). Ids and a few words naming each check; never the standard's text. |
| `02_OWED.md` | Everything between this tree and the release, grouped by who owes it. **The owner, in game:** each blocking smoke row (B7, B8) with its id, `file:line`, state and why it counts; a load check per client; an in-game capture (B11) with the files and handlers that need it. **The owner, a decision:** each open question from the attempt file with its id, evidence and recommendation, the version to confirm, each warning to read, a `not evaluated` row to settle (for B5, the number to confirm). **A command:** each repo-side fix with the command that clears it (`/dev-copilot:wow-update`, `/dev-copilot:sync-docs`, each B16 README finding with its `file:line` and `/dev-copilot:wow-readme apply`, `/dev-copilot:wow-apply-fixes` with the B17 ids, `/dev-copilot:wow-debug-coverage fix` with the approved B18 rows, `/dev-copilot:wow-screenshot-showcase`). **The bump:** B12 and its command, `/dev-copilot:bump-version <X.Y.Z>`. **After the bump is merged and pushed:** B14, owed with its command, `/dev-copilot:wow-update-curseforge-project apply` (releasing-§4), then a re-run of this command with `after-bump`. A group with nothing in it is left out; with nothing owed at all the file says `Nothing owed.` |
| `03_VERSION.md` | The releasing-§3 proposal: the base version, the level and the version, each commit from `proposal` with its level and reason, each `proposal.flags` entry and what the diff showed, and any level raised or lowered from the commit words, naming the commit; then the drafted release notes and the perf sentence, and whose words they are. With no tag: "The first version is the owner's." When W4 holds, say a release would ship the same package under a new number. |
| `facts.json` | The helper's JSON for this addon, copied verbatim from the scratchpad file. |
| `result.json` | The answer in the shape `scripts/prerelease.py` reads (below). |

**`result.json`** is what `bump-version`, `wow-release` and `wow-tag-release` act on, through the helper. It
never says more than the other files do:

```json
{
  "schema": 1,
  "addon": "KickCD", "date": "2026-12-28",
  "moment": "check | after-bump",
  "verdict": "ready | blocked",
  "evaluated_head": "<full sha of HEAD when the rows were read, before this record's commit>",
  "standard_version": "2.151.0", "libka0s": "v1.147.0",
  "interface": {"retail": "120107", "forever": "16001", "confirmed_by": "owner | command", "date": "..."},
  "states": {"B1": "pass", "B12": "owed", "W4": "n/a"},
  "version": {"value": "2.3.0", "chosen_by": "checklist | owner", "level": "minor",
              "why": ["<sha> <subject>"], "notes": "- Added ...<br>- Fixed ...", "perf_note": null},
  "battery": {"bundle": "docs/automated-tests/<run>", "sha": "<sha>", "release": "2.3.0"},
  "closed_deviations": [{"id": "KICKCD-E-01", "commit": "<sha>", "read_at": "path:line"}],
  "waivers": [], "questions": [],
  "steps": [{"id": "docs", "status": "done", "head": "<sha>", "commits": ["<sha>"]}]
}
```

- `states` holds every id of the fetched list, each exactly one of `pass`, `block`, `warn`, `owed`, `n/a` or
  `not evaluated`. A waived blocker stays `block` there; the waiver is in `waivers`.
- `waivers` and `questions` are copies of the attempt file's, so the frozen record shows what the verdict rested
  on. The attempt file stays the one place they are kept.
- `steps` lists the chain's earlier steps from the results it passed, each with that result's own `head`; by hand
  it is `[]`. The next run's docs step measures from the `docs` row's `head`, so copy it and never fill in another.
- A value nobody could read is `null`, never a guess. After writing the file, parse it
  (`python3 -m json.tool`): a record the helper cannot read is no record.

- **A same-day re-run rewrites the day's folder whole**, committed or not: write all six files again, so
  nothing from the earlier run survives beside the new one. The record is of the tree as it stands now.
- **A later day writes a new folder** and never touches an older one. A folder is frozen once a release tag
  sits on a commit that carries it (`git tag --contains $(git log -1 --format=%H -- <folder>)` lists a
  `*-release` tag): never rewrite a frozen folder; if today's would be one (a re-run on the day of a
  release, after the tag), write `<YYYY-MM-DD>-2/` instead.
- **Files the record writes are LF**, as the plugin writes them; in a CRLF addon working copy, after a
  commit, `rm` each file and `git checkout -- <file>` so the working copy matches the attributes
  (the addon's eol test reads the working tree).
- **`commit`:** stage the record's files by name (`git add docs/pre-release-checklist/<date>/<file>`, all
  six), and `docs/pre-release-checklist/attempt.json` when this run changed it, and commit those paths alone
  (`git commit -m ... -- <paths>`) on the current branch, subject `Record release checklist <YYYY-MM-DD>`, with
  the session's attribution trailers. Never stage anything else, never push. Without `commit`, list the
  paths as uncommitted. The commit is always its own: the battery's bundle is committed before it and the
  bump after it (releasing-§4).
- The record is dev-only: `docs/` is in every addon's `.pkgmeta` ignore list, and documentation-§3's
  *Documentation map* names the store once as a directory, never bundle by bundle.

## Orchestrated mode

With `orchestrated` in the arguments, a chain (`/dev-copilot:wow-pre-release`, `/dev-copilot:wow-release`) runs
this command in a subagent. Read *Orchestrated mode* in `<root>/orchestration/CONTRACT.md` and follow it, and
return the result block the chain asks for. What is particular to this command:

- **It always runs**, last, even after another step failed, so it does not need a clean start. It evaluates
  HEAD as *A dirty tree* above says, leaves other steps' edits exactly as they are, and commits only its own
  files, by name. The record may be committed on a red gate: it is how a red gate is reported.
- **It is never skipped** by the helper's `holds` test, in either form.
- **`commit` is the owner's ask for this one local commit.** It is never an ask to push.
- **With `after-bump`** the attempt file is read and never changed. Waivers, the owner's version and notes, the
  confirmed Interface numbers and the open questions still come from it.
- **It never opens the browser.** B14 reads `curseforge=<file>` or is `not evaluated`.
- **It raises two kinds of question of its own**, saved with `prerelease.py questions add --step checklist`
  (with `after-bump` it returns them and saves nothing): `B10` (kind
  `code`, a missing upgrade test, `changes_files` and `blocks_release` true) and `VERSION` (an addon with no release
  tag and no number from the owner; `changes_files` false, `blocks_release` true). When the finding behind one is
  gone, remove it (`questions applied --id <id> --gone`). Commit the attempt file with the record. Blockers another
  step already asked about are named by that step's ids and never asked twice.
- **`propose`** returns the version in `version` and the notes cell in `notes`. It writes nothing, so with no
  release tag and no number from the owner it returns the `VERSION` question and no `version`; the
  checklist step saves that question. Take `notes` from the version step's result when it is in the earlier
  results; do not draft a second set.
- **`owner_only`** lists every smoke row (B7, B8), capture (B11), open bug (B9) and login only the owner can
  clear, each with its `file:line` or link.
- Status is `done` when the record is written, whatever the verdict; the summary carries the verdict.
  `failed` means there is no record: the standard could not be fetched, or the commit was refused.

## Rules

- **Read-only apart from the record.** The only writes into an addon's tree are its
  `docs/pre-release-checklist/<YYYY-MM-DD>/` record and the attempt file, the latter only through
  `prerelease.py`; no other file, no fix, no stash, no tag, no push, no CurseForge write, no version bump, and
  no commit except the record's own with `commit`. The other writes are the scratchpad files and
  `git fetch`'s refs.
- **No GitHub issues, ever.** Findings, owed items and deferrals go in the record's `02_OWED.md`. Reading
  issues (B9, W2) is fine; creating, editing or closing one is not this command's job.
- **Evidence or it did not pass.** Every `pass` cites the command and its output, or the `file:line` read.
  A check you could not run is `not evaluated`, and for a blocker that blocks.
- **The standard's list, the standard's words.** The checklist comes from the fetched releasing-§2 each
  run; cite ids, never paste its text into the addon.
- **Never clear a row for the owner.** Smoke rows (B7, B8) are run or ruled by the owner; this command reads
  them. It never writes a `Result:`, an answer or a waiver.
- **Said ready is not ready.** Callers use `prerelease.py ready`, which reads the committed record and checks
  the tree again. A verdict quoted from a chat clears nothing.
