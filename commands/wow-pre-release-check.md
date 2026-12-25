---
description: Check whether a Ka0s addon is ready to release, against the fetched standard's releasing checklist (releasing-§2, read at runtime, never copied). Read-only apart from its record. For each addon it answers every blocker and warning id with pass, block, warn, owed, n/a or not evaluated, each with its evidence: a clean current default branch, the vendored LibKa0s at the newest tag, the standard reference and quirks catalogs current, the commit gate green, Interface numbers current, each client loaded clean, no blank smoke rows since the last release tag, no open critical or high bug, an upgrade test for a changed SavedVariables schema, a fresh in-game perf capture when hot paths changed, no doc drift outside the README, the CurseForge page matching the repo, the README passing the wow-readme check; then older smoke debt, lesser bugs, stale screenshots and a release with nothing for players as warnings. Ends with the verdict and a proposed version from the commits since the last tag (releasing-§3). A tested helper (scripts/prerelease.py) computes the mechanical facts as JSON. Scope is the repo at the cwd, named addons, or all. Prints its report and records it, with everything still owed, in a dated bundle in the addon, docs/pre-release-checklist/<YYYY-MM-DD>/ (00_SUMMARY, 01_CHECKLIST, 02_OWED, 03_VERSION, facts.json); never files a GitHub issue, and commits only with commit. bump-version runs it as its first gate.
argument-hint: [all | <Addon>...] [interface=<retail>] [commit]
allowed-tools: [Bash, Read, Write, Glob, Grep, WebFetch, AskUserQuestion, mcp__plugin_playwright_playwright__browser_navigate, mcp__plugin_playwright_playwright__browser_navigate_back, mcp__plugin_playwright_playwright__browser_snapshot, mcp__plugin_playwright_playwright__browser_take_screenshot, mcp__plugin_playwright_playwright__browser_click, mcp__plugin_playwright_playwright__browser_evaluate, mcp__plugin_playwright_playwright__browser_wait_for, mcp__plugin_playwright_playwright__browser_tabs]
---

Say whether the addon at the cwd can be released today, and what stands in the way if it cannot. The
checklist is the standard's, read fresh on every run: releasing-§2 lists each **blocker** (a release with
one unmet gets no version bump and no tag) and each **warning** (reported; the owner decides). This command
answers every id on that list with its evidence, then proposes the next version (releasing-§3).

**Read-only apart from its record** (releasing-§2, *The report* and *The record*; owner ruling 9 of
2026-12-24, amended by the owner's ruling of 2026-12-25). The one thing it writes into an addon's tree is
that addon's record, the dated bundle `docs/pre-release-checklist/<YYYY-MM-DD>/` (see *The record*, below).
It changes nothing on GitHub or CurseForge, and never bumps, stashes, tags or pushes, nor commits unless
passed `commit`. **It never files a GitHub issue**: not for a blocker, not for an item the owner owes, not
for anything deferred to later, even when the invocation asks for one. What is owed goes in the record's
`02_OWED.md` and nowhere else; when an invocation asks for issues, say that the record holds them instead.
(The 2026-12-24 run filed one "Owed before the next release" issue per addon; the owner closed all
twenty-one and ruled that the record replaces them.) Besides the record it may change only git's
remote-tracking refs (`git fetch`, for B1) and files in the session scratchpad. The record is not dirt:
releasing-§2.B1 reads the tree without it.

`$ARGUMENTS` (free text, every part optional, in any order; matching ignores case):
- **Scope.** Nothing means the repo at the cwd. **Addon folder names** (as the roster writes them, e.g.
  `KickCD`) mean those sibling checkouts. **`all`** means every addon in the roster's *In-scope addons*
  table.
- **`interface=<retail>`** (e.g. `interface=120107`): the current Live Retail interface number as the owner
  confirmed it, after a run whose releasing-§2.B5 was `not evaluated` named the number to confirm. It is
  then B5's evidence for the Retail slot, for every target of this run, and the report says it came from the
  owner. A value that is not a 6-digit number is refused by name.
- **`commit`**: after writing each addon's record, commit that record alone (*The record*, below). Without
  it the record is left uncommitted and listed.

Any other word: say which one and stop.

## Keep it apart from its neighbors

| Command | Owns |
|---|---|
| `/dev-copilot:bump-version` | **The bump.** It runs this check first (its WoW Step 0b, passing on its `interface=<retail>` argument), refuses on any blocker, shows the warnings and takes the proposed version as its default, then runs the test and sim re-look (B15), the four-suite battery (both halves of releasing-§2.B4, so it skips B4's `check` half here) and writes the version (B12). This command never bumps; it reports those rows as `owed` until the bump has run. |
| `/dev-copilot:wow-revendor-libka0s`, `/dev-copilot:wow-revendor-standards` | **The re-vendors** that clear B2, B3 and B6 (releasing-§4, step 1). This command names the fix and never runs it. |
| `/dev-copilot:wow-bump-interface` | **The Interface numbers** (B5). This command reads them and names the fix. |
| `/dev-copilot:sync-docs` | **Doc drift outside the README.** B13 runs its analysis in report-only form, its README step left to B16; any change it would make blocks until the owner runs the real command and commits. |
| `/dev-copilot:wow-readme` | **The README.** B16 runs its `check` (Steps 0 to 2, read-only); the fix is its `apply` (or `sync-docs`, which runs it). |
| `/dev-copilot:wow-update-curseforge-project` | **The CurseForge page.** B14 is `after bump`: before the bump commit is on the default branch and pushed it is `owed`, because the description is a copy of the merged README and the bump adds its Version History row. Once it is, B14 runs its `check`, which writes nothing to CurseForge; its `apply` is the release step that clears B14 (releasing-§4, after the merge and push). |
| `/dev-copilot:wow-screenshot-showcase` | **The gallery.** W3 names it when the screenshots are older than the look. |
| `/dev-copilot:wow-curseforge-releases` | **After the tag** (releasing-§5): confirming CurseForge built the file. Out of this command's reach, because it runs before the tag. |
| `/dev-copilot:wow-settings-coverage`, `/dev-copilot:wow-settings-review`, `/dev-copilot:wow-test-sim-mode-data` | **The work whose smoke rows this check counts.** Each adds rows with blank Results; B8 blocks on them until they are passed or ruled. |

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no target** (no addon, no `all`) — print exactly this and stop: "`/dev-copilot:wow-pre-release-check` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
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
**`savedvariables`**, **`performance`** and **`audit-review-history`**. Hard-code only the entry point and
discover each section file by **following the Sections list**. Never hard-code an individual section
filename.

The parts this command leans on, as numbered in standard v2.138.0 (re-check each number in the version you
fetched, because numbering can move):

- **releasing-§2:** the checklist, its terms (`<tag>`, the newest LibKa0s tag, the current standard version,
  the repo slug, *A smoke check, and new since `<tag>`* and *A `Result:` line's state*), the *Evaluated by*
  moments (`check`, `bump`, `after bump`), the report's six states and the rule that a blocker that is
  `not evaluated` blocks. Blockers releasing-§2.B1 to B16 (B16, the README check, from v2.141.0), warnings releasing-§2.W1 to W4.
- **releasing-§3:** the version proposal. **releasing-§4:** the order of operations this report's *Next*
  line follows. **releasing-§1:** one addon, its own version, the `<X.Y.Z>-release` tag.
- **The rules the evidence cites:** the release gate (automated-tests-§3), the payload byte-identity test
  (testing-§11), the three-place standard reference (documentation-§6), the TOC Interface shape
  (toc-file-§3), the clients table and the per-client Result lines (clients-§1, clients-§6), the migration
  runner (savedvariables-§1), the perf capture and its bundle (performance-§7, performance-§8, the
  exemption in performance-§12) and the issue labels (audit-review-history, *Pending-audit decisions live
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

A key that carries `error`, `newest_error` or `current_error` could not be computed: its checks are
`not evaluated`, never passed. A helper exit of 2 (not a git checkout, no root TOC) skips the addon with the
reason.

## Step 2 — Evaluate every id

Walk the run's checklist in order. For each id, give one state and its evidence: the command run and what
it printed, or the `file:line` read. The states are releasing-§2's: `pass`, `block`, `warn`, `owed`,
`n/a` (with the reason) and `not evaluated` (with what failed). **A blocker that is `not evaluated` is
reported as blocking.**

**Which side of the bump.** The bump has run when the helper's `version.toc` differs from `version.at_tag`
(with no tag, when the owner says it has). Before it, B4's bump half, B12, B14 and B15 are `owed`. After it,
they evaluate: B12 checks `version.toc` against `version.readme_top` (and every other place below), and
B4's bump half and B15 read the newest `docs/automated-tests/<run>/` bundle committed after the tag. B14
has a later moment still: it stays `owed` until the bump commit is on the default branch and pushed
(`branch.current` is `branch.default`, the bump is in it, `branch.ahead` and `branch.behind` are `0`),
and only then runs its check.

### The blockers

- **releasing-§2.B1 — clean, current default branch.** `branch.current` equals `branch.default`,
  `branch.dirty` is empty and `branch.behind` is `0`. Name each dirty path; never stash or clean it. An
  uncommitted record from an earlier run (`branch.record`) is not dirt and does not block: this run
  rewrites it if it is today's.
- **releasing-§2.B2 — vendored LibKa0s is the newest tag.** `libka0s.current` is `true`. The byte-identity
  half is proved by B4's commit gate. *Fix:* `/dev-copilot:wow-revendor-libka0s`.
- **releasing-§2.B3 — the standard reference is current.** All three `standard.places` are `true` and
  `standard.stamps_current` is `true`. *Fix:* `/dev-copilot:wow-revendor-standards`.
- **releasing-§2.B4 — the four-suite battery.** Two moments. (Run from `bump-version`, B4 is `owed —
  Step 2` and neither half runs here: its battery is a superset of the commit gate, so lint and the tests
  run once.) **Check:** run the commit gate exactly as the
  addon's `CLAUDE.md` writes it, through the bounded runner (for example
  `~/.claude/dev-copilot/bin/ka0s-bounded lua tests/run.lua`, the same with `KA0S_KIT_CLIENT=forever` for a
  dual-client addon, and `~/.claude/dev-copilot/bin/ka0s-bounded luacheck .`); `pass` when it is green, with
  the totals. **Never** run `tests/_kit/run-automated-tests.sh`: it writes a bundle into the tree. **Bump:**
  the battery's half is `owed` until `/dev-copilot:bump-version` has written its
  `docs/automated-tests/<run>/` bundle; once it is committed, read its `manifest.json` (all four suites
  `pass`, `suites.complexity.warnings` and `blindFiles` at `0`).
- **releasing-§2.B5 — each Interface number is current.** The TOC line's shape matches the roster's Clients
  value (`interface.tocs[].clients` against `roster.clients`); the Forever number equals clients-§1's table
  in the fetched standard; the Retail number is the current Live Retail interface, determined the way
  `/dev-copilot:wow-bump-interface` determines it. When it cannot be determined for certain, never guess
  and never stop to ask: the row is `not evaluated`, which blocks, and names the number to confirm (the
  TOC's, and the one you believe is Live when they differ). The owner's confirmed number, passed as
  `interface=<retail>` on a re-run (or to `/dev-copilot:bump-version`), is then the evidence: say so in
  the Evidence cell. `interface.badges_match` is `true`. *Fix:* `/dev-copilot:wow-bump-interface`.
- **releasing-§2.B6 — each client's quirks catalog is current.** Each `standard.quirks` row with
  `expected: true` is `present` with the current stamp; a present file with `expected: false` is a retired
  name and is reported here. The files are `docs/midnight-quirks.md` (Retail) and `docs/forever-quirks.md`
  (Forever). *Fix:* `/dev-copilot:wow-revendor-standards`.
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
  values at their new paths; name it with its `file:line`, and it must pass in B4. None: `block`.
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
  `/dev-copilot:wow-perf-analysis`.
- **releasing-§2.B12 — the version is named everywhere.** `owed` before the bump. After it, the TOC
  `## Version:`, the README Version History's top row (`version.readme_top`, with its date) and any code
  constant or README badge carrying the version all name the new one.
- **releasing-§2.B13 — no doc drift outside the README.** Read the plugin's own `sync-docs` spec and its WoW
  overlay (both under `<root>`, the overlay named after its command) and run their analysis over the addon **in report-only form**:
  every finding it would act on (a stale count, a slash table out of parity, a dead export, a broken
  comment citation, a doc that misdescribes the code) is listed with its `file:line` and nothing is edited.
  The overlay's README step (`/dev-copilot:wow-readme`) is not part of B13; B16 runs it, so a README
  finding is named there and never counted twice.
  Any finding: `block`, with the fix: run `/dev-copilot:sync-docs` and commit.
- **releasing-§2.B14 — the CurseForge page matches the repo.** Evaluated `after bump` (owner ruling of
  2026-12-26): the description is a copy of the merged README and the bump adds its Version History row,
  so before the bump commit is on the default branch and pushed the row is `owed — after the bump
  (/dev-copilot:wow-update-curseforge-project apply)`, even when the page matches today's README, and an
  `owed` B14 never blocks the bump. Its `n/a` case still applies at any moment. `n/a` when the addon is not published on
  CurseForge: `curseforge.published` is `false`, because no TOC carries the `## X-Curse-Project-ID:` field
  (toc-file-§1: published means the project exists, and the field goes in when it is created). Cite the TOC
  and its `# X-Curse-Project-ID:` comment (Ka0s Skin Tester's says "never published on CurseForge"); a TOC
  with no field and no comment is still `n/a`. Otherwise `docs/curseforge.json` must exist at HEAD
  (when it is missing, `block`; do not seed it, because seeding writes into the tree). Then run the `check`
  of `/dev-copilot:wow-update-curseforge-project` for the addon (once the bump is merged and pushed), reading its spec from `<root>/commands/`:
  it reads the live project through the browser and writes nothing to CurseForge. Any difference in the
  description or the settings: `block`, with the fix: that command's `apply`. No browser, or the owner not
  logged in: `not evaluated`, which blocks.
- **releasing-§2.B15 — the test and sim data were re-looked at.** `owed` before the bump; after it, the
  release run's `docs/automated-tests/<run>/ANALYSIS.md` records the re-look.
- **releasing-§2.B16 — the README passes `/dev-copilot:wow-readme check`.** Evaluated at `check`. Read
  `<root>/commands/wow-readme.md` and run its `check` mode for the addon, Steps 0 to 2, **read-only**,
  against the documentation-§1 of the standard this run already fetched (never a second fetch): every rule
  it runs, with the Usage shapes that fail named in full by documentation-§1 item 5 and anti-pattern #148,
  not by a list kept here. List each finding with its `file:line` (the counter's table rows included). No
  finding: `pass`, naming the README's line count and the counter's rows. Any finding: `block`, with the
  fix: `/dev-copilot:wow-readme apply` (or `/dev-copilot:sync-docs`, which runs it), then commit. A missing
  README.md at HEAD is a finding. When the skill cannot run at all: `not evaluated`, which blocks.

### The warnings

- **releasing-§2.W1 — older smoke debt.** `smoke.older_open`: the count, then the ids with their states,
  grouped by theme.
- **releasing-§2.W2 — open lesser bugs and enhancements.** `gh issue list --repo <slug> --state open` with
  `--label bug --label severity:medium`, the same with `severity:low`, and with `--label enhancement`:
  counts and titles. `gh` unreachable: `not evaluated` (a warning never blocks).
- **releasing-§2.W3 — screenshots older than the look.** From `screenshots.visual_candidates`, name the
  commits that change what a player sees (draw code, skin tokens, a layout, a settings page), judged from
  each commit's diff. None: `pass`. *Fix:* `/dev-copilot:wow-screenshot-showcase`.
- **releasing-§2.W4 — nothing for players changed.** `pkgmeta.nothing_for_players` is `true`: every commit
  since the tag touches only paths `.pkgmeta` ignores.

## Step 3 — The version proposal

Start from the helper's `proposal` and confirm it against the diffs, by releasing-§3: **major** for a
breaking change (a stored setting removed or renamed with no migration step carrying the value, a slash verb
or option removed or renamed with no alias, a changed `NS.API.v1` member), **minor** for anything new a
player can use, **patch** for fixes only; the highest level found wins. The helper reads commit words and
the defaults diff, so read the commits it ranked and each entry in `proposal.flags`, and raise or lower the
level when the diff says otherwise, naming the commit and the reason. With no tag, the first version is the
owner's: say so and propose nothing. When W4 holds, say a release would ship the same package under a new
number. The proposal is the owner's to confirm (releasing-§4, step 3); nobody picks a number to match
another addon's (releasing-§1).

## The report

Print one report per addon, in this shape:

```
## <Addon> — pre-release check (<YYYY-MM-DD>, standard vX.Y.Z)

Last release: <tag> (<date>), <n> commits since. HEAD <short sha> on <branch>.

| Id | Check | State | Evidence |
|---|---|---|---|
| releasing-§2.B1 | Clean, current default branch | pass | `git status --porcelain` empty (record left out); 0 behind origin/master |
| ... every blocker, then every warning, in the fetched order ... |

Verdict: ready | blocked by B<n>, B<n>, ...
Proposed version: X.Y.Z (<level>, set by <short sha> "<subject>", ...)   — the owner confirms it
Next: <the first step of releasing-§4 still open, with the command that clears it>
```

Keep each Evidence cell to the command and what it printed, or the `file:line` read, cut to what proves
the state; put long lists (smoke ids, files, commits) in a short block under the table instead. The verdict
is *ready* only when every blocker is `pass`, `n/a` or `owed`; a `bump` or `after bump` row is `owed`, not a
blocker, until its moment, so before the bump the verdict is *ready* with B4's battery, B12, B14 and B15
owed. The *Next* line follows releasing-§4's order: this check (B14 owed), `/dev-copilot:bump-version`,
the merge and push of the bump to the default branch on the owner's ask,
`/dev-copilot:wow-update-curseforge-project apply` (clears B14), a re-run of this check, then the tag on
the owner's ask. After the bump but before the push, *Next* names the merge and push; after the push with
B14 still open, it names the CurseForge `apply`. End each report with `Record: docs/pre-release-checklist/<YYYY-MM-DD>/` and
whether it is committed. Then stop: the next step is the owner's.

## The record

After the report is settled, write it to the addon's own repo, `<addon>/docs/pre-release-checklist/<YYYY-MM-DD>/`,
named for today's local date (`date +%F`), with the Write tool. One folder per addon per day:

| File | What it holds |
|---|---|
| `00_SUMMARY.md` | `# <Addon>: pre-release check, <YYYY-MM-DD>`, then the standard version, HEAD (short sha) and its branch, the last tag with its date and the commits since, `Verdict:`, `Proposed version:` (with "the owner confirms it"), `Next:` (the first open step of releasing-§4 and its command), and a count line: blockers passed / blocking / owed / n/a / not evaluated, warnings raised. |
| `01_CHECKLIST.md` | The report's table, every id in the fetched order with its state and evidence, and under it the long lists (smoke ids with `file:line` and `why`, hot-path files and handlers, commits). Ids and a few words naming each check; never the standard's text. |
| `02_OWED.md` | Everything between this tree and the release, grouped by who owes it. **The owner, in game:** each blocking smoke row (B7, B8) with its id, `file:line`, state and why it counts; a load check per client; an in-game capture (B11) with the files and handlers that need it. **The owner, a decision:** the version to confirm, each warning (W1 to W4) to read, a `not evaluated` row to settle (for B5, the number to confirm). **A command:** each repo-side fix with the command that clears it (a re-vendor, `/dev-copilot:sync-docs`, each B16 README finding with its `file:line` and `/dev-copilot:wow-readme apply`, `/dev-copilot:wow-screenshot-showcase`). **The bump:** the `owed` rows (B4's bump half, B12, B15) and the command, `/dev-copilot:bump-version <X.Y.Z>`. **After the bump is merged and pushed:** B14, owed with its command, `/dev-copilot:wow-update-curseforge-project apply`, run once the bump commit is on the default branch and pushed (releasing-§4), then a re-run of this check. A group with nothing in it is left out; with nothing owed at all the file says `Nothing owed.` |
| `03_VERSION.md` | The releasing-§3 proposal: the base version, the level and the version, each commit from `proposal` with its level and reason, each `proposal.flags` entry and what the diff showed, and any level raised or lowered from the commit words, naming the commit. With no tag: "The first version is the owner's." When W4 holds, say a release would ship the same package under a new number. |
| `facts.json` | The helper's JSON for this addon, copied verbatim from the scratchpad file. |

- **A same-day re-run rewrites the day's folder whole**, committed or not: write all five files again, so
  nothing from the earlier run survives beside the new one. The record is of the tree as it stands now.
- **A later day writes a new folder** and never touches an older one. A folder is frozen once a release tag
  sits on a commit that carries it (`git tag --contains $(git log -1 --format=%H -- <folder>)` lists a
  `*-release` tag): never rewrite a frozen folder; if today's would be one (a re-run on the day of a
  release, after the tag), write `<YYYY-MM-DD>-2/` instead.
- **Files the record writes are LF**, as the plugin writes them; in a CRLF addon working copy, after a
  commit, `rm` each file and `git checkout -- <file>` so the working copy matches the attributes
  (the addon's eol test reads the working tree).
- **`commit`:** stage the record's files by name (`git add docs/pre-release-checklist/<date>/<file>`, all
  five) and commit them alone, on the current branch, subject `Record pre-release check <YYYY-MM-DD>`, with
  the session's attribution trailers. Never stage anything else, never push. Without `commit`, list the
  five paths as uncommitted. `/dev-copilot:bump-version` carries the record of the run that cleared the
  release in its bump commit (releasing-§4, step 4).
- The record is dev-only: `docs/` is in every addon's `.pkgmeta` ignore list, and documentation-§3's
  *Documentation map* names the store once as a directory, never bundle by bundle.

## Rules

- **Read-only apart from the record.** The only write into an addon's tree is its
  `docs/pre-release-checklist/<YYYY-MM-DD>/` record; no other file, no stash, no tag, no push, no
  CurseForge write, no version bump, and no commit except the record's own with `commit`. The other writes
  are the scratchpad files and `git fetch`'s refs.
- **No GitHub issues, ever.** Findings, owed items and deferrals go in the record's `02_OWED.md`. Reading
  issues (B9, W2) is fine; creating, editing or closing one is not this command's job.
- **Evidence or it did not pass.** Every `pass` cites the command and its output, or the `file:line` read.
  A check you could not run is `not evaluated`, and for a blocker that blocks.
- **The standard's list, the standard's words.** The checklist comes from the fetched releasing-§2 each
  run; cite ids, never paste its text into the addon.
- **Never clear a row for the owner.** Smoke rows (B7, B8) are run or ruled by the owner; this command reads
  them.
