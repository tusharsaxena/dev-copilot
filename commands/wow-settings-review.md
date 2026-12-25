---
description: Review a Ka0s addon's settings panel as a player will read it, from the addon's code only and never from screenshots, against the fetched standard (options-ui's panel review parts and their neighbors, cited, never copied). review (identify is a deprecated alias for it; with no step, the step the newest bundle is waiting for) reads the schema, the locale strings and the library's composed rows, runs every check (missing tooltips, units, the default sentence, tail order, dependent rows with no parent or no Needs tail, glossary drift, code-named and catch-all tabs, orphans and order, density, label length, completeness, defaults agreement, live and safe) and writes findings per tab, each citing a rule, with a proposed fix list to docs/settings-review/<YYYY-MM-DD>/findings.md, then stops for rulings; fix applies the wording and definition fixes the owner ruled in, with tests, docs and smoke rows with blank Results, and hands page and tab moves to wow-settings-rework. No capture checklist and no captures folder, never: the visual layout is left to the owner's ordinary in-game use and to smoke rows. A LibKa0s mode covers the library's own tabs and composed rows. Scope is the repo at the cwd, named addons, or all. Commits only when passed `commit`.
argument-hint: [review | fix] [all | <Addon>... | LibKa0s] [commit]
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, WebFetch, AskUserQuestion]
---

Review the settings panel of the addon at the cwd the way a player will meet it: page by page, tab by tab,
row by row. Find what is badly grouped, incomplete or badly defined, decide each finding with the owner,
and fix the ones the owner rules in.

**The review is read from the code, and never from screenshots** (options-ui-§35, owner ruling of
2026-12-25: "no screenshots, and remove the screenshot step from the skill altogether"). It reads the
settings schema, the locale strings and the library's composed rows the way the renderer draws them. It
never asks the owner for a picture, never prints a capture checklist and never makes a captures folder.
What only a picture could show is never reviewed here (clipped, wrapped or overlapping text, a misaligned
widget, a skin or a client drawing a row differently): it is left to the owner's ordinary in-game use and
to the addon's smoke rows. The one layout proxy kept is the label length, because the schema gives it for
free (options-ui-§35).

The command runs in two steps, with a stop for the owner between them:

1. **`review`** reads the panel code, runs every check, writes the findings per tab into a new dated
   bundle, each citing the rule it breaks, with a proposed fix list. Then it stops for the owner's rulings
   and records them.
2. **`fix`** runs only once each finding has its ruling. It applies the wording, tooltip and definition
   fixes the owner ruled in, each with its test, docs and a smoke row with a blank Result, and hands every
   move between tabs or pages to `/dev-copilot:wow-settings-rework`.

**Why the stop matters.** Which findings are worth a change is the owner's call: a finding ruled *keep,
with a reason* is as much a result as one ruled *fix*. A review that edits first turns each call into a
revert.

`$ARGUMENTS` (free text, every part optional, in any order; matching ignores case):
- **Step.** `review` or `fix`, each runnable alone. **`identify`** is a deprecated alias for `review` from
  plugin 2.34.0: it behaves exactly the same, and the command says once, at the start, that `identify` is
  deprecated and now means `review`. No step means the next one the newest bundle is waiting for:
  `review` when there is no open bundle or the newest one reads `Status: awaiting rulings` (the rulings
  interview resumes), `fix` once it reads `Status: fixing`. A bundle left by plugin 2.33.0 carries an older
  status line, mapped to one of these under *An open v2.138.0 bundle* below. Say which step you chose and
  why.
- **Scope.** Nothing means the repo at the cwd. **Addon folder names** (as the roster writes them, e.g.
  `KickCD`) mean those sibling checkouts. **`all`** means every addon in the roster's *In-scope addons*
  table. **`LibKa0s`** means the library's own tabs and composed rows, in LibKa0s mode (below); `all`
  never includes it.
- **`commit`** commits at the end of the step. Without it nothing is staged or committed: Ka0s addon
  CLAUDE.md files forbid committing unasked.

Any other word: say which one and stop.

## Keep it apart from its neighbors

| Command | Owns |
|---|---|
| `/dev-copilot:wow-settings-coverage` | **Which settings exist**: the gap list of what a player cannot change yet, the settings built from the owner's rulings and the fixed-by-design register. It runs **before** this command, so the review sees the final set of rows (options-ui-§35). A missing setting this review notices is a coverage item for that command's next run, never added here. |
| `/dev-copilot:wow-settings-rework` | **Where rows sit**: moving a row between sections, tabs or pages, splitting a tab, folding one. This command reviews wording and definitions; a finding whose fix is a move (an orphan row, a tab past the density ceilings, a tab below the two-line floor) is ruled here and handed to that command with its finding id, never moved here. Stored paths never change under either. |
| `/dev-copilot:wow-screenshot-showcase` | **The CurseForge gallery** and its staged pictures under `media/screenshots/`. This command takes no pictures and never reads the showcase's. |
| `/dev-copilot:wow-standards-audit` | **Grading.** The audit reads the newest review bundle (its settings check for options-ui-§31 to §35) and grades anti-patterns #145 to #147 from the addon's first bundle with its fixes applied. This command finds and fixes; it does not grade. |
| `/dev-copilot:wow-revendor-libka0s` | **What the library draws and says.** A composed row (options-ui-§15, §16, §17, §24) keeps the library's words; a part of a row definition missing from one is a `LibKa0s` finding, filed there, never patched in the host. An addon picks up the library's fix at its next re-vendor through that command. |
| `/dev-copilot:review` | **Code defects.** A Lua error, a taint or a row that does nothing, found in the code, is reported, not fixed under a review finding. |
| `/dev-copilot:wow-pre-release-check` | **The release.** The smoke rows the fix step adds with blank Results are smoke debt that blocks the addon's next release until they are passed or ruled (releasing-§2.B8). This command never runs that check or bumps a version. |

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no target** (no addon, `all` or `LibKa0s`) — print exactly this and stop: "`/dev-copilot:wow-settings-review` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`, `kind=addon`** — Continue. With no target named, the target is this repo.
- **`profile=wow`, `kind=library`, `name=LibKa0s`** — Continue in **LibKa0s mode** (below). With no target named, the target is this repo.
- **`profile=wow`, any other kind** (`standards`, `tooling`) — with a target named, continue against the named sibling checkouts; with none, say that this command reviews an addon's or the library's settings panel, that a `<kind>` repo has none, and that it takes addon names, `all` or `LibKa0s`, then stop.

## Scope

With targets named, resolve each as a sibling checkout `../<Folder>` of the repo the command runs in. For
`all`, read the folders from the roster, never from a list you remember:

```sh
roster=../WowAddonStandards/standards/ADDONS.md
sed -n '/^## In-scope addons/,/^## Ka0s-owned/p' "$roster" |
  sed -nE 's/^\| [^|]+ \| `\.\.\/\.\.\/([A-Za-z0-9]+)\/` \|.*/\1/p'
```

A named folder that is not in the roster (and is not `LibKa0s`) is refused by name; the rest still run.
Run every profile check above against each target, and skip a target that is not an addon checkout.

**More than one target.** Each step runs per target, one after another, each writing its own bundle in
its own repo. `review` writes every addon's findings in roster order and the owner rules each addon's
findings on its own. `fix` runs per target, each on its own branch, and a commit never spans two repos.

## Step 0 — Fetch the standard

The rules are **living** and they live in the standards repo. Fetch them rather than working from memory,
and **never write their text into the addon**. Cite them as `filename-§N`, or by heading in words for a
section with no numbered subsections.

- **`standards/STANDARDS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/standards/STANDARDS.md>

Follow its Sections list and fetch these sections whole: **`options-ui`** (the subject), **`skinning`**,
**`localization`**, **`launcher`**, **`preview-mode`**, **`clients`**, **`testing`**, **`documentation`**,
**`releasing`** and **`anti-patterns`**. Hard-code only the entry point and discover each section file by
**following the Sections list**. Never hard-code an individual section filename.

The parts this command leans on, as numbered in standard v2.139.0 (re-check each number in the version you
fetched, because numbering can move):

- **options-ui's panel review parts, options-ui-§31 to options-ui-§35:** grouping by player intent (§31),
  a complete row definition (§32), the glossary of setting names (§33), the density limits (§34) and the
  review bundle read from code, with its checks, the 40-character label budget, rulings and fixes (§35).
- **The rules §35's checks cite:** the panel's pages and tabs (options-ui-§3, §5, §13), the grid and its
  constants (options-ui-§6, §7, §8, §10), the in-place refresh (options-ui-§11), the global reset
  (options-ui-§12), *Master controls* (options-ui-§15), the composed control groups and the class-color
  companion (options-ui-§16, §17), the *Keybindings* tab (options-ui-§20), the label and tooltip
  conventions (options-ui-§21), hidden sections (options-ui-§22), the media pickers (options-ui-§23), the
  *Window* tab (options-ui-§24), combat lockdown (options-ui-§2), and the coverage parts whose settings the
  review expects to find placed (options-ui-§25 to §30).
- **skinning:** the *Skin* tab and its words (skinning-§3) and the shipped skins (skinning-§4).
- **releasing-§2.B8:** the smoke rows the fix step adds block the next release until passed or ruled.
- **anti-patterns #145 to #147** (a tab or section named for the code or by a catch-all, an incomplete row
  definition, glossary drift), each binding an existing row only from the addon's first review bundle with
  its approved fixes applied, and every row added after v2.138.0 from the start.

**Fetch faithfully.** Use
`curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>` via Bash, saving to
the session scratchpad (never the repo), and `Read` the saved file.
- A sibling `../WowAddonStandards` checkout may stand in only if it is clean and its HEAD equals
  `git ls-remote origin master`. A checkout with local commits describes a standard nobody else is held to.
- WebFetch is a last-resort fallback, and its output is lossy.
- **If the standard cannot be resolved, stop.** A review checked against a remembered standard is worse
  than none.
- **If the fetched standard has no panel review part** (a standard older than v2.138.0), stop and say so:
  this command has nothing to check against.
- **A v2.138.0 standard** still describes a review from pictures; never ask for them. Say so in one line
  and review from the code anyway: the owner's ruling of 2026-12-25 stands, and v2.139.0 records it.

Record the version the fetched `STANDARDS.md` names. Every section reference this command writes must exist
in the fetched file; a section number past a file's last section is an error, not a citation. The glossary
(options-ui-§33) is read from the fetched table every run, its *Not* column included; never from a list
kept here. The label budget is read from the fetched options-ui-§35 (40 characters in v2.139.0), never
from this file.

Also read, before `review`:

- **The coverage pass.** The newest `docs/settings-coverage/<date>/` bundle (LibKa0s: the same path in
  the library) and its `06_PLAN.md` ledger. The review comes after the coverage pass (options-ui-§35), so
  with no coverage bundle, or one whose approved items are not all done, say so and ask (AskUserQuestion)
  whether to review now or run `/dev-copilot:wow-settings-coverage` first, recommending the coverage pass.
  Every item the ledger records as built is a row the review expects to find placed.
- **The newest earlier review bundle**, if there is one. A finding it recorded as *keep, with a reason* is
  carried forward with its ruling and not raised again unless what it describes has changed.
- **The addon's own `docs/ARCHITECTURE.md` → `## Documented deviations`.** A ratified row may already
  allow something that otherwise looks like a finding.
- **The vendored library, at the vendored version.** Take the tag from the addon's root `CLAUDE.md`
  provenance line (`Bundles [LibKa0s](…) vX.Y.Z (MIT).`). Read the Options composers' rows from the
  vendored `libs/LibKa0s/OptionsCompose*.lua`, so a composed row is told apart from a host row, and the
  renderer's draw order from the vendored Options files.
- **The addon's Clients value:** `python3 "<root>/scripts/roster_clients.py" <AddonFolder>` (`<root>` is
  the detector's `root=`). It decides which client profiles the gate runs under, and which rows the
  inventory marks as drawn on one client only.

### An open v2.138.0 bundle

A bundle written under v2.138.0 reads `Status: awaiting captures` and has a checklist section and a
folder of the owner's files. It is not redone (options-ui-§35). `review` takes it as the open bundle: it
re-runs the checks below against today's code into that bundle's `findings.md`, keeping each draft
finding's `PF-` id beside its new `SR-` id, marks the old checklist section *dropped under v2.139.0, owner
ruling of 2026-12-25* without deleting it, leaves the owner's files untouched as history, and moves the
status to `Status: awaiting rulings`. It never asks for the pictures that checklist listed. With no step
given, `Status: awaiting captures` therefore picks `review`. A bundle plugin 2.33.0 left at
`Status: ruled` has every ruling recorded: it is read as `Status: fixing` (no step picks `fix`, and `fix`
runs from it), and `fix` sets `Status: fixing` on it when it starts.

## LibKa0s mode

The library's tabs are measured too (options-ui-§34): *Master controls* (options-ui-§15), *Skin*
(skinning-§3), *Keybindings* (options-ui-§20) and *Window* (options-ui-§24), the composed control groups
(options-ui-§16, §17), the page header and banner (options-ui-§5, §14) and the navigation rail. In LibKa0s
mode the subject is those, read from `LibKa0s/` in the working tree. What changes:

- **The reference host.** The composers' rows are resolved as **Ka0s Skin Tester** (`LibKa0sSkinTester`)
  calls them, since it carries the library's tabs with the fewest host rows around them. A composer option
  another host passes that changes the rows drawn (a hidden row, a different label) is inventoried once
  more for that host, named in the row's *Composed by* cell.
- **Findings are library findings.** Each is fixed in `LibKa0s` under its own rules: its CLAUDE.md gate, the
  per-file LibStub minor and the API-document rules in `docs/releasing.md`, and its `CHANGELOG.md`. The
  glossary follows a composed label the library changes in the same standard release (options-ui-§33), so a
  composed-label fix also names the standard change it owes, for the owner to carry there.
- **Consumers.** For each fix that changes composed words or rows, list the consumers that draw the row
  (`docs/api/CONSUMERS.md`), because each picks the fix up only at its next re-vendor.
- **The bundle** is `docs/settings-review/<YYYY-MM-DD>/findings.md` in `LibKa0s`. The command never tags; a
  library release is the owner's ask, through `docs/releasing.md`.

Everywhere below, read "addon" as "library" in this mode, and "the addon's panel" as the library's tabs as
the reference host draws them.

## Step 1 — `review`

Work from the code, never from `docs/settings-panel.md` alone: it can lag the code.

### 1.1 The row inventory

Build one table of **every** row the panel draws, page by page and tab by tab in draw order, from the
schema and row files under `settings/` and the composers they call. Resolve every label and tooltip
through `locales/enUS.lua` to the words a player reads:

| Page | Tab (`group`) | Section (`subgroup`) | Path | Type | Label | Label chars | Tooltip | Default (AceDB) | min / max / step | disabledIf / shownWhen | Composed by |
|---|---|---|---|---|---|---|---|---|---|---|---|

- **Draw order** is the renderer's, read from the vendored library: how it partitions rows into tabs (by
  `group`, in declaration order across every row registered for the page, so the TOC load order of the
  settings files decides the first tab), and when it draws a section heading.
- **Host tabs** (*Master controls*, *Skin*, *Keybindings*, *Window*, the *Profiles* page) and every
  `afterGroup` or `afterSubgroup` hook's widget (a reorder list) are rows too, marked *library* or *host
  widget*.
- **Composed by** names the composer (`OptionsCompose*.lua`) for a composed row, so its words are judged
  as the library's (options-ui-§21, §32).
- **Label chars** is the resolved enUS label's length in characters (not bytes), its parenthesis
  included, as options-ui-§35 counts it.
- **Per client.** For a `retail+forever` addon, a row a client gate hides (`Compat`, a client check in
  the schema) says on which client it draws.

### 1.2 The checks

Run each against the inventory and the code, and record each hit as a **finding** with a stable ID
(`SR-1`, `SR-2`, …), the page, the tab, the row (its label and schema path), what is wrong, the rule it
breaks in `filename-§N` form and the fix you propose. A composed row's hit is a `LibKa0s` finding
(options-ui-§32), never a host fix.

| Check | What it looks for | Rule |
|---|---|---|
| **Tooltip** | A row with no tooltip, or one that says only what the label says. | options-ui-§32, #146 |
| **Units and range** | A number whose label has no unit, a unit in a form options-ui-§21 forbids (*(in px)*, *(sec)*, *(s)*), a slider with no `min`, `max` or `step`, a step too fine to land on a round value, a range that cannot reach a value a player would want, a sentinel outside the label's parenthesis. The *Window* tab's two composed fade sliders are the recorded exception to the *(s)* rule and are never filed (options-ui-§21, §24). | options-ui-§21, §32 |
| **Default sentence** | A tooltip with no *Default: <value>.* where options-ui-§32 asks for one, or one whose value differs from the AceDB default and the row's own default. A mismatch is a defect for `/dev-copilot:review` as well as a wording finding. | options-ui-§32, #146 |
| **Defaults agree** | A row's schema default that differs from the addon's defaults table (AceDB `defaults`), or a defaults-table key no row reaches. | options-ui-§35, §26 |
| **Tail order** | The fixed tails (*Needs …*, the Multiplied tail, *Applies after a /reload.*) out of options-ui-§32's order, or text after the last tail. | options-ui-§32, §21 |
| **Dependent rows** | A row that does nothing unless another is on, with no `disabledIf` or `shownWhen`, or with one but no *Needs <exact row label>.* tail (and the location when the parent is on another tab or page). A dimmed group describing a value no selector picks. A group hidden by a selector out of sight with no note row naming the choice. A `<key>FromSkin` companion whose tooltip does not name the row it overrides. | options-ui-§21, §22, §32, #146 |
| **Glossary** | A label or tooltip in a form the fetched glossary's *Not* column lists, or a synonym for a concept the table names; a tooltip that departs from the concept's pattern. Build the search from the fetched table, never from memory. A concept the table lacks, named two ways across the collection, is noted for the next standard release (options-ui-§33). | options-ui-§33, #147 |
| **Names** | A tab or section named for a module, file, table key or stored path, or by a catch-all (*Misc*, *Other*, *Miscellaneous*, *Extra*, *More*, *Settings*, *Options*); a section that repeats its tab's name. | options-ui-§31, §7, #145 |
| **Orphans and order** | A row whose section's name does not describe it; tabs, sections or rows not running from most to least used; the fixed places out of order (*Master controls* first on the General page; *Advanced* last among the addon's own schema-drawn tabs, directly before *Window*, then *Skin* and *Keybindings*: options-ui-§15, §30, §24). | options-ui-§31, §3, §13, §15, §20, §24, §30 |
| **Density** | Rows per section (composed rows counted, `shownWhen` rows counted in the state that shows the most at once) against 12, and sections per tab against 6; a tab below options-ui-§13's two-line floor. Report every count, not only the breaches. | options-ui-§34, §13 |
| **Label length** | A row label over options-ui-§35's budget (40 characters in v2.139.0), counted on the resolved enUS string with its parenthesis. A SHOULD finding: the fix is shorter words, with the detail moved into the tooltip. | options-ui-§35, §6 |
| **Words** | Case, *&* for *and*, *+* as a word, a confirmation button with no closing *…* (U+2026), location strings not in the *<Page> > <Tab>[ > <Subsection>]* form, a bare *Test* or a *Preview* that draws nothing. | options-ui-§21 |
| **Complete** | A setting the coverage ledger records as built that no row reaches; a feature no row or host tab reaches; a page with no Defaults route, or a reset worded other than options-ui-§12's. | options-ui-§35, §25, §12 |
| **Live and safe** | A row whose `onChange` does not refresh the page in place, or rebuilds it; a write that can happen in combat where options-ui-§2 forbids it. A taint or error path is a defect for `/dev-copilot:review`; an error a player would only see in the client is a smoke row's result, not a finding here. | options-ui-§11, §2 |

Sort each finding into its kind of fix:

- **wording** (a label, tooltip, section name, unit, tail; never a migration, options-ui-§21);
- **definition** (a missing `disabledIf` or `shownWhen`, a range, a step, a note row, a default);
- **move** (an orphan row, a split, a fold, a reorder of tabs: handed to `/dev-copilot:wow-settings-rework`);
- **library** (a composed row or a library tab: filed on `LibKa0s`);
- **coverage** (a setting that should exist: for `/dev-copilot:wow-settings-coverage`);
- **defect** (a Lua error, taint, a row that does nothing: for `/dev-copilot:review`).

A tab over a density ceiling is a finding unless a reason is recorded and the owner rules it kept
(options-ui-§34). A note that cites no rule goes under `## Taste notes`, never under `## Findings`, and is
fixed only if the owner rules it in (options-ui-§35). Never guess at clipping, wrapping or overlap beyond
the label budget: no finding rests on how a row might look.

### 1.3 Write the bundle

1. Create `docs/settings-review/<YYYY-MM-DD>/findings.md`. If today's folder exists and belongs to a
   finished review, append `-2`, `-3` and so on; never edit a finished bundle. An open bundle from an
   earlier run is resumed, not replaced, unless the owner says so (AskUserQuestion: resume it, or start a
   new one). The bundle is the one file: no other folder or file goes in it.
2. Write `findings.md` with these sections, in this order:
   - a header: the addon, its version, the vendored LibKa0s tag, the standard version fetched, the clients,
     the coverage bundle the review follows, and `Status: awaiting rulings`;
   - `## Row inventory`: 1.1's table, and the density counts per tab and section;
   - `## Findings`: 1.2's findings by tab in draw order, then **the proposed fix list**: every *wording*
     and *definition* fix the fix step would apply, grouped by file, and every *move* grouped as one
     rework hand-off;
   - `## Taste notes`;
   - `## Rulings` and `## Fix ledger`, each empty, for the later steps;
   - `## Carried forward`: the earlier bundle's *keep* rulings, each with its reason.
3. Register `docs/settings-review/` once in `docs/ARCHITECTURE.md`'s `## Documentation map` as a repo-own
   frozen store, named as a directory, never per bundle (`documentation`), if it is not there yet.
4. **Commit** only with `commit`: the bundle and the map line, on the current branch.

### 1.4 Rulings

1. **Show it in chat:** per tab, the findings in one line each (ID, what, rule, proposed fix); the taste
   notes; the density counts' breaches; then ask for **rulings** through AskUserQuestion, a tab at a time
   and at most four questions per call, each finding's choices **fix**, **keep, with the reason**, or
   **file** (a GitHub issue for later), your recommendation first. The owner may rule a whole tab or the
   whole list "as recommended" in one answer. Decide everything else (exact wording within the glossary,
   test names) yourself.
2. **Record each ruling** under `## Rulings` as it is given, with the date. A *keep* carries its reason.
   Once every finding is ruled, set `Status: fixing`; from then only `## Fix ledger` moves. **Then stop.**
   Do not edit addon code in `review`.

## Step 2 — `fix` (after the rulings)

Runs only from a bundle at `Status: fixing`, or a 2.33.0 bundle read as one (*An open v2.138.0 bundle*).
A finding with no recorded ruling is never fixed (options-ui-§35).

1. **Branch.** Create `feat/<date>-settings-review` (an existing branch the run was started on for this
   work takes precedence, and so does a repo-local plan convention). Fill `## Fix ledger`: one row per
   finding ruled *fix* (ID, kind, files, test, smoke row, Status, Commit) and one per finding ruled *file*
   (its issue number, step 6). From here only the ledger moves; the findings and rulings are frozen.
2. **Test first, per wording or definition fix.** Before the change, write the case that pins it: the label
   or tooltip as the locale resolves it (the default sentence, the unit, the tail order, the label's
   length), the `disabledIf` or `shownWhen` that grays or hides the row in the parent's state, the
   slider's bounds, the default. Give it a `-- red under:` comment and see it fail before the change
   (`testing`'s sections on characterization and on a test that cannot fail).
3. **Apply it.** Locale strings in the file's own key order, every locale that carries the key; schema
   fields in the row's own file. A label change is never a migration and moves no stored path
   (options-ui-§21). A location string that names a renamed tab or section is updated everywhere it lives
   (`core/`, `modules/`, `locales/`, `settings/`: drag-handle tooltips and chat route lines carry them).
4. **Moves go to the rework.** A finding ruled *fix* whose kind is *move* is not done here: record the
   hand-off in the ledger, and name `/dev-copilot:wow-settings-rework` with the finding ids at the finish.
5. **Library findings** are never patched under `libs/`. List each as an issue to file on `LibKa0s` with
   the composed row, the rule and the proposed words; in LibKa0s mode they are fixed in the library.
   **Coverage** findings go to `/dev-copilot:wow-settings-coverage` and **defects** to
   `/dev-copilot:review`, each named at the finish.
6. **Findings ruled *file*:** file each as a GitHub issue on the addon's repo with
   `gh issue create --repo <slug>` (the slug from the roster row's repository URL), labelled
   `state:untriaged` and the severity it deserves, its body naming the bundle and the finding ID, and
   record the issue number in `## Fix ledger`, one row per finding ruled *file* (the rulings stay
   frozen). Space the calls out. Without `gh`, list them for the owner to file.
7. **Gate after each fix.** `luacheck` and `lua tests/run.lua` through
   `~/.claude/dev-copilot/bin/ka0s-bounded`, under both client profiles for a `retail+forever` addon
   (`KA0S_KIT_CLIENT=forever` for the second) and Forever only for a `forever` addon. It must reach
   0 failed and 0 warnings before the ledger row is marked done.
   - Keep each file's line endings (`git check-attr eol <path>`). An edit from a script or `sed` on a CRLF
     file is the usual way a bare LF slips in.
   - **Never edit `libs/` or `tests/_kit/`** in addon mode. A defect there is an upstream finding.
8. **Smoke rows.** Add a row for every fix, in `docs/smoke-tests.md`'s own format and ID scheme, with the
   client column filled and the **Results blank**: nobody has run it yet. Say which tab to open and what it
   should now read or do; a row whose label changed also says to check it reads on one line. The owner runs
   them in the client; this command never marks one passed (options-ui-§35).
9. **Docs.** `docs/settings-panel.md`'s page → tab → row tree for every changed label or section name;
   `docs/testing.md`'s suite rows, the generated `docs/test-cases.md` and the README badge when case
   names or counts changed (`testing`); each touched file's header comment. LibKa0s mode: the API
   documents, `docs/api/CONSUMERS.md` where a composed surface changed, and `CHANGELOG.md`, per its
   `docs/releasing.md`.
10. **Finish.** Set `Status: fixed` once every ledger row is done or handed off; the bundle is frozen from
    then. Report the fixes made, the gate's numbers per client, the rework hand-offs for
    `/dev-copilot:wow-settings-rework`, the `LibKa0s` issues to file, the coverage items, the defects, the
    issues filed, the findings kept with their reasons, and the smoke rows owed. Remind the owner that the
    blank smoke rows block the addon's next release until they are passed or ruled (releasing-§2.B8), and
    that a later change adding a tab or moving sections calls for a new review (options-ui-§35).
    - Commit only with `commit`: one commit per tab's fixes, each updating the ledger. Never push or merge
      without the owner's word.

## Pitfalls seen in practice

- **Asking the owner for pictures.** The review never does (owner ruling of 2026-12-25). How the panel
  looks in the client is the owner's to notice in ordinary play and in the smoke rows.
- **Findings about how a row might look.** A guess at clipping or overlap from the code is not a finding.
  The label budget is the one layout proxy, because it is counted, not guessed.
- **Patching a composed row in the host.** A host that rewrites a library row's words drifts from every
  other addon on the next re-vendor. File it on `LibKa0s`.
- **A move folded into a wording fix.** Renaming a section and moving its rows look like one change, and the
  move shifts the page's Defaults and the tests that pin the layout. Rename here; move through the rework.
- **A fix with no ruling.** Every fix in the ledger traces to a ruling in the same bundle. An "obvious" fix
  made without one is a finding against options-ui-§35.
- **A taste note fixed as a finding.** "Reads better" is not a rule. It waits in `## Taste notes` for the
  owner.
- **Trusting `docs/settings-panel.md`.** It can lag the code; the inventory is built from the schema and
  the locale.
