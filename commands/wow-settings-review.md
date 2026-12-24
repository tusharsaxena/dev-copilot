---
description: Review a Ka0s addon's settings panel as a player sees it in the client, from the owner's screenshots, against the fetched standard (options-ui's panel review parts and their neighbors, cited, never copied). identify reads the panel code, runs every check that needs no picture (missing tooltips, units, the default sentence, tail order, dependent rows with no parent or no Needs tail, glossary drift, code-named and catch-all tabs, density) and prints the capture checklist (every tab of every page, under Ka0s Default and one other skin, on each client the roster names, each state that shows hidden or dependent rows, the panel at its minimum size); review matches the owner's captures to the checklist and writes findings per tab, each citing a rule, with a proposed fix list to docs/settings-review/<YYYY-MM-DD>/, then stops for rulings; fix applies the wording and definition fixes the owner ruled in, with tests, docs and smoke rows with blank Results, and hands page and tab moves to wow-settings-rework. A LibKa0s mode covers the library's own tabs and composed rows. Scope is the repo at the cwd, named addons, or all. Commits only when passed `commit`.
argument-hint: [identify | review | fix] [all | <Addon>... | LibKa0s] [commit]
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, WebFetch, AskUserQuestion]
---

Review the settings panel of the addon at the cwd the way a player meets it: in the client, tab by tab,
under more than one skin and on every client it ships for. Find what is badly grouped, incomplete,
badly defined or badly laid out, decide each finding with the owner, and fix the ones the owner rules in.

Claude cannot drive the client, so the review is driven by the owner's screenshots, the way
`/dev-copilot:wow-screenshot-showcase` is. The command runs in three steps, with a stop for the owner
after each:

1. **`identify`** reads the panel code, runs every check that needs no picture, writes the capture
   checklist into a new dated bundle, and prints the checklist. Then it stops: the owner takes the
   screenshots.
2. **`review`** matches the owner's captures to the checklist, looks at every one, and writes the findings
   per tab, each citing the rule it breaks, with a proposed fix. Then it stops for the owner's rulings.
3. **`fix`** runs only once each finding has its ruling. It applies the wording, tooltip and definition
   fixes the owner ruled in, each with its test, docs and a smoke row with a blank Result, and hands every
   move between tabs or pages to `/dev-copilot:wow-settings-rework`.

**Why the stops matter.** A tab with no screenshot has not been reviewed (options-ui-§35), and a code read
cannot see clipped text, a misaligned widget or a tab that only overflows under one skin's font. And
which findings are worth a change is the owner's call: a finding ruled *keep, with a reason* is as much a
result as one ruled *fix*. A review that edits first turns each call into a revert.

`$ARGUMENTS` (free text, every part optional, in any order; matching ignores case):
- **Step.** `identify`, `review` or `fix`, each runnable alone. No step means the next one the newest
  bundle is waiting for: `identify` when there is no open bundle, `review` once its captures are in, `fix`
  once every finding is ruled. Say which step you chose and why.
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
| `/dev-copilot:wow-settings-rework` | **Where rows sit**: moving a row between sections, tabs or pages, splitting a tab, folding one. This command reviews wording, definitions and layout as drawn; a finding whose fix is a move (an orphan row, a tab past the density ceilings, a tab below the two-line floor) is ruled here and handed to that command with its finding id, never moved here. Stored paths never change under either. |
| `/dev-copilot:wow-screenshot-showcase` | **The CurseForge gallery.** Its captures are staged for players and live under `media/screenshots/`. This command's captures are evidence for one review and live in the review's bundle. Neither command reuses the other's files. |
| `/dev-copilot:wow-standards-audit` | **Grading.** The audit reads the newest review bundle (its settings check for options-ui-§31 to §35) and grades anti-patterns #145 to #147 from the addon's first bundle with its fixes applied. This command finds and fixes; it does not grade. |
| `/dev-copilot:wow-revendor-libka0s` | **What the library draws and says.** A composed row (options-ui-§15, §16, §17, §24) keeps the library's words; a part of a row definition missing from one is a `LibKa0s` finding, filed there, never patched in the host. An addon picks up the library's fix at its next re-vendor through that command. |
| `/dev-copilot:review` | **Code defects.** A Lua error, a taint or a row that does nothing, seen in a capture or in the code, is reported, not fixed under a review finding. |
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
its own repo. `identify` prints one checklist per addon in roster order, each under its own heading.
`review` reviews the addons whose captures are all in and names the rest; the owner rules each addon's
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

The parts this command leans on, as numbered in standard v2.138.0 (re-check each number in the version you
fetched, because numbering can move):

- **options-ui's panel review parts, options-ui-§31 to options-ui-§35:** grouping by player intent (§31),
  a complete row definition (§32), the glossary of setting names (§33), the density limits (§34) and the
  review bundle with its captures, checks, rulings and fixes (§35).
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

Record the version the fetched `STANDARDS.md` names. Every section reference this command writes must exist
in the fetched file; a section number past a file's last section is an error, not a citation. The glossary
(options-ui-§33) is read from the fetched table every run, its *Not* column included; never from a list
kept here.

Also read, before `identify`:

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
  provenance line (`Bundles [LibKa0s](…) vX.Y.Z (MIT).`). Read the skin list from the vendored
  `libs/LibKa0s/SkinDefs.lua` and `libs/LibKa0s/SkinDefsOthers.lua` (the keys, the labels, which is the
  default), and the Options composers' rows from the vendored `libs/LibKa0s/OptionsCompose*.lua`, so a
  composed row is told apart from a host row.
- **The addon's Clients value:** `python3 "<root>/scripts/roster_clients.py" <AddonFolder>` (`<root>` is
  the detector's `root=`). It decides which clients the checklist names.

## LibKa0s mode

The library's tabs are measured too (options-ui-§34): *Master controls* (options-ui-§15), *Skin*
(skinning-§3), *Keybindings* (options-ui-§20) and *Window* (options-ui-§24), the composed control groups
(options-ui-§16, §17), the page header and banner (options-ui-§5, §14) and the navigation rail. In LibKa0s
mode the subject is those, read from `LibKa0s/` in the working tree. What changes:

- **The host the captures come from.** The library has no panel of its own, so the owner captures its
  tabs in one host: **Ka0s Skin Tester** (`LibKa0sSkinTester`) by default, since it carries the library's
  tabs with the fewest host rows around them. A composed row that draws differently in another host (a
  composer option that host passes) gets one extra capture in that host, named on its checklist line.
- **Findings are library findings.** Each is fixed in `LibKa0s` under its own rules: its CLAUDE.md gate, the
  per-file LibStub minor and the API-document rules in `docs/releasing.md`, and its `CHANGELOG.md`. The
  glossary follows a composed label the library changes in the same standard release (options-ui-§33), so a
  composed-label fix also names the standard change it owes, for the owner to carry there.
- **Consumers.** For each fix that changes composed words or layout, list the consumers that draw the row
  (`docs/api/CONSUMERS.md`), because each picks the fix up only at its next re-vendor.
- **The bundle** is `docs/settings-review/<YYYY-MM-DD>/` in `LibKa0s`. The command never tags; a library
  release is the owner's ask, through `docs/releasing.md`.

Everywhere below, read "addon" as "library" in this mode, and "the addon's panel" as the library's tabs as
drawn in the host.

## Step 1 — `identify`

Do all of this before printing the checklist. Work from the code, never from `docs/settings-panel.md`
alone: it can lag the code.

### 1.1 The row inventory

Build one table of **every** row the panel draws, page by page and tab by tab in draw order, from the
schema and row files under `settings/` and the composers they call. Resolve every label and tooltip
through `locales/enUS.lua` to the words a player reads:

| Page | Tab (`group`) | Section (`subgroup`) | Path | Type | Label | Tooltip | Default (AceDB) | min / max / step | disabledIf / shownWhen | Composed by |
|---|---|---|---|---|---|---|---|---|---|---|

- **Draw order** is the renderer's, read from the vendored library: how it partitions rows into tabs (by
  `group`, in declaration order across every row registered for the page, so the TOC load order of the
  settings files decides the first tab), and when it draws a section heading.
- **Host tabs** (*Master controls*, *Skin*, *Keybindings*, *Window*, the *Profiles* page) and every
  `afterGroup` or `afterSubgroup` hook's widget (a reorder list) are rows too, marked *library* or *host
  widget*.
- **Composed by** names the composer (`OptionsCompose*.lua`) for a composed row, so its words are judged
  as the library's (options-ui-§21, §32).
- **Per client.** For a `retail+forever` addon, a row a client gate hides (`Compat`, a client check in
  the schema) says on which client it draws.

### 1.2 The checks that need no picture

Run each against the inventory and record each hit as a **draft finding** with a stable ID (`PF-1`,
`PF-2`, …), the tab, the row, what is wrong, the rule it breaks in `filename-§N` form and the fix you
propose. A composed row's hit is a `LibKa0s` finding (options-ui-§32), never a host fix.

| Check | What it looks for | Rule |
|---|---|---|
| **Tooltip** | A row with no tooltip, or one that says only what the label says. | options-ui-§32, #146 |
| **Units and range** | A number whose label has no unit, a unit in a form options-ui-§21 forbids (*(in px)*, *(sec)*, *(s)*), a slider with no `min`, `max` or `step`, a step too fine to land on a round value, a range that cannot reach a value a player would want, a sentinel outside the label's parenthesis. The *Window* tab's two composed fade sliders are the recorded exception to the *(s)* rule and are never filed (options-ui-§21, §24). | options-ui-§21, §32 |
| **Default sentence** | A tooltip with no *Default: <value>.* where options-ui-§32 asks for one, or one whose value differs from the AceDB default and the row's own default. A mismatch is a defect for `/dev-copilot:review` as well as a wording finding. | options-ui-§32, #146 |
| **Tail order** | The fixed tails (*Needs …*, the Multiplied tail, *Applies after a /reload.*) out of options-ui-§32's order, or text after the last tail. | options-ui-§32, §21 |
| **Dependent rows** | A row that does nothing unless another is on, with no `disabledIf` or `shownWhen`, or with one but no *Needs <exact row label>.* tail (and the location when the parent is on another tab or page). A dimmed group describing a value no selector picks. A group hidden by a selector out of sight with no note row naming the choice. A `<key>FromSkin` companion whose tooltip does not name the row it overrides. | options-ui-§21, §22, §32, #146 |
| **Glossary** | A label or tooltip in a form the fetched glossary's *Not* column lists, or a synonym for a concept the table names; a tooltip that departs from the concept's pattern. Build the search from the fetched table, never from memory. A concept the table lacks, named two ways across the collection, is noted for the next standard release (options-ui-§33). | options-ui-§33, #147 |
| **Names** | A tab or section named for a module, file, table key or stored path, or by a catch-all (*Misc*, *Other*, *Miscellaneous*, *Extra*, *More*, *Settings*, *Options*); a section that repeats its tab's name. | options-ui-§31, §7, #145 |
| **Orphans and order** | A row whose section's name does not describe it; tabs, sections or rows not running from most to least used; *Advanced* not last among the addon's own schema-drawn tabs (on the General page it sits directly before *Window*, then *Skin* and *Keybindings*: options-ui-§30, §24). | options-ui-§31, §30 |
| **Density** | Rows per section (composed rows counted, `shownWhen` rows counted in the state that shows the most at once) against 12, and sections per tab against 6; a tab below options-ui-§13's two-line floor. Report every count, not only the breaches. | options-ui-§34, §13 |
| **Words** | Case, *&* for *and*, *+* as a word, a confirmation button with no closing *…* (U+2026), location strings not in the *<Page> > <Tab>[ > <Subsection>]* form, a bare *Test* or a *Preview* that draws nothing. | options-ui-§21 |
| **Complete** | A setting the coverage ledger records as built that no row reaches; a feature no row or host tab reaches; a page with no Defaults route, or a reset worded other than options-ui-§12's. | options-ui-§35, §25, §12 |
| **Live and safe** | A row whose `onChange` does not refresh the page in place, or rebuilds it; a row that can be changed in combat where options-ui-§2 forbids it. A taint or error path is a defect for `/dev-copilot:review`. | options-ui-§11, §2 |

What these checks cannot see (clipped or overlapping text, misaligned widgets, a tab that overflows under
one skin's font, a dependent row's state as drawn, contrast under a skin) is left to `review`, from the
captures.

### 1.3 The capture checklist

The captures are the minimum options-ui-§35 asks for. Give each a number in the order the owner will take
them, and a file name `NN-<page>-<tab>[-<state>]-<skin>-<client>.png` in lower-case kebab words. Group them:

1. **Every tab of every page under *Ka0s Default*, on the first client** (Retail for a `retail+forever`
   addon). One capture per tab, the whole tab in frame; a tab taller than the panel takes one capture per
   scroll position (`-a`, `-b`). *Profiles* included.
2. **Every tab again under one other skin, on the same client.** Pick the shipped skin whose font face,
   size or outline differs most from *Ka0s Default* (read from the vendored skin definitions), because a
   wider font is what makes a tab clip or wrap. Name the skin and the reason on the checklist.
3. **Every tab under *Ka0s Default* on each other client the Clients value names** (WoW Forever for a
   `retail+forever` addon). A tab the client never draws is listed as *not drawn on <client>*, not
   captured.
4. **Each state that shows hidden or dependent rows:** per selector that hides groups
   (options-ui-§22), one capture per value whose group differs from the one already captured; per parent
   whose children gray out, one capture with the parent off. Say exactly which row to set to what.
5. **The panel at its minimum size,** on the tab with the widest rows: the settings window dragged to its
   smallest where the client lets it be resized, otherwise at the largest UI scale the owner plays at,
   said on the line.

Each line says how to reach the tab (`/<slash>` opens the panel, then the page and the tab), the skin to
select under *the General page > Skin* (and Apply), and any row to set first. Every capture is taken
**full-screen and uncropped**.

**No personal data.** The captures are committed to a public repo. Each checklist ends with: hide the chat
frame before the first shot, and switch to a profile with no character name in it (the *Profiles* page
shows the active profile's name, which is often *Name - Realm*). `review` refuses a capture that shows a
character name, realm, guild, chat or whisper and asks for a new one.

### 1.4 Write the bundle and print the checklist

1. Create `docs/settings-review/<YYYY-MM-DD>/` and its `captures/` folder. If today's folder exists and
   belongs to a finished review, append `-2`, `-3` and so on; never edit a finished bundle. An open bundle
   from an earlier `identify` that has no captures yet is replaced only after the owner says so
   (AskUserQuestion: replace, or keep it and its checklist).
2. Write `findings.md` with these sections, in this order:
   - a header: the addon, its version, the vendored LibKa0s tag, the standard version fetched, the clients,
     the coverage bundle the review follows, and `Status: awaiting captures`;
   - `## Capture checklist`: every capture from 1.3, numbered, with its file name and setup;
   - `## Row inventory`: 1.1's table, and the density counts per tab and section;
   - `## Picture-free findings`: 1.2's draft findings by tab;
   - `## Findings`, `## Taste notes`, `## Rulings` and `## Fix ledger`, each empty, for the later steps;
   - `## Carried forward`: the earlier bundle's *keep* rulings, each with its reason.
3. Register `docs/settings-review/` once in `docs/ARCHITECTURE.md`'s `## Documentation map` as a repo-own
   frozen store, named as a directory, never per bundle (`documentation`), if it is not there yet.
4. **Commit** only with `commit`: the bundle and the map line, on the current branch.
5. **Print the checklist: the last thing `identify` prints.** As Markdown: a heading,
   `## Capture checklist for <addon>`; **Run once first:** `/console screenshotFormat png` and
   `/console screenshotQuality 10`; **Before every shot:** the shared setup (chat hidden, the neutral
   profile, the panel open); then the captures, numbered, each as its file name in bold code, a colon and
   its setup as one sentence; then **Where they go:** WoW saves screenshots in its `Screenshots` folder;
   drop each in `<path>/docs/settings-review/<date>/captures/`, renamed to its file name, or keeping WoW's
   name with its checklist number in front (`04-WoWScrnShot_122426_201511.png` is capture 4); then
   **Then run:** `/dev-copilot:wow-settings-review review <Folder>`. Nothing comes after it but the
   picture-free findings' count by rule and the report's one-line commit.

## Step 2 — `review`

1. **Find the bundle.** The newest `docs/settings-review/<date>/` whose `findings.md` says
   `Status: awaiting captures`. With none, say that `identify` comes first and stop.
2. **Match the captures.** Map each file in `captures/` to a checklist line: by file name, ignoring case
   and extension; then by a leading checklist number (`NN-`). Never rename, re-save, crop or delete a
   capture: the owner's files are read-only, and a wrong one goes back to the owner.
   - A checklist line with no capture: list it. Its tab has not been reviewed (options-ui-§35). Ask
     (AskUserQuestion) whether to wait for the missing captures or review what is there, recommending
     waiting; a review that goes ahead names every unreviewed tab in its findings and cannot close them.
   - A file that matches no line, or two files for one line: list them and ask which is meant.
3. **Look at every capture** with `Read`, against its checklist line. First confirm it shows what the line
   asks (the right tab, skin, client, state). Refuse a capture that shows a character name, realm, guild,
   chat or whisper: name it, ask for a new one, and leave its tab unreviewed until it comes.
4. **Check each tab** against options-ui-§35's checks, each citing its rule:
   - **structure:** the tab and section names, the order, orphans, the fixed places (options-ui-§31, §3,
     §13, §15, §20, §24);
   - **complete:** every feature reachable, every built coverage item placed, the reset route
     (options-ui-§25, §12);
   - **well defined:** what the captures show of labels, units, dependent rows grayed or hidden, the note row
     for a group hidden out of sight (options-ui-§32, §33, §21, §22). Tooltips do not show in a capture; the
     picture-free findings cover them;
   - **laid out:** the two-column grid, section headers, the layout constants, the scroll container,
     control groups, media pickers and density, with no clipped, wrapped-mid-word or overlapping text and no
     misaligned widget, at the minimum size and under every skin captured (options-ui-§6, §7, §8, §10, §16,
     §23, §34);
   - **live and safe:** a visible error frame, a blank tab, a widget left over from another tab
     (options-ui-§19, §11, §2).
   Confirm or drop each picture-free finding against what the captures show, and add what only the
   pictures show.
5. **Write the findings** into the bundle's `findings.md`, under `## Findings`, by tab in draw order. Each
   finding has a stable ID (`SR-1`, `SR-2`, …; a confirmed picture-free finding keeps its `PF-` ID beside
   its new one), the tab, the capture file it is seen in (or `code` for a picture-free one), what is
   wrong, the rule in `filename-§N` form, the fix you propose, and the kind of fix:
   - **wording** (a label, tooltip, section name, unit, tail; never a migration, options-ui-§21);
   - **definition** (a missing `disabledIf` or `shownWhen`, a range, a step, a note row);
   - **move** (an orphan row, a split, a fold, a reorder of tabs: handed to `/dev-copilot:wow-settings-rework`);
   - **library** (a composed row or a library tab: filed on `LibKa0s`);
   - **coverage** (a setting that should exist: for `/dev-copilot:wow-settings-coverage`);
   - **defect** (a Lua error, taint, a row that does nothing: for `/dev-copilot:review`).
   A tab over a density ceiling is a finding unless a reason is recorded and the owner rules it kept
   (options-ui-§34). A note that cites no rule goes under `## Taste notes`, never under `## Findings`, and
   is fixed only if the owner rules it in (options-ui-§35).
6. **The proposed fix list,** at the end of `## Findings`: every *wording* and *definition* fix this
   command would apply, grouped by file, and every *move* grouped as one rework hand-off.
7. **Set** `Status: awaiting rulings`, and commit the captures and `findings.md` only with `commit`.
8. **Show it in chat:** per tab, the findings in one line each (ID, what, rule, proposed fix); the taste
   notes; the unreviewed tabs; then ask for **rulings** through AskUserQuestion, a tab at a time and at most
   four questions per call, each finding's choices **fix**, **keep, with the reason**, or **file** (a
   GitHub issue for later), your recommendation first. The owner may rule a whole tab or the whole list
   "as recommended" in one answer. Decide everything else (exact wording within the glossary, test names)
   yourself.
9. **Record each ruling** under `## Rulings` as it is given, with the date. A *keep* carries its reason. Once
   every finding is ruled, set `Status: ruled`. **Then stop.** Do not edit addon code in `identify` or
   `review`.

## Step 3 — `fix` (after the rulings)

Runs only from a bundle at `Status: ruled`. A finding with no recorded ruling is never fixed
(options-ui-§35).

1. **Branch.** Create `feat/<date>-settings-review` (an existing branch the run was started on for this
   work takes precedence, and so does a repo-local plan convention). Fill `## Fix ledger`: one row per
   finding ruled *fix* (ID, kind, files, test, smoke row, Status, Commit). From here only the ledger moves;
   the findings and rulings are frozen.
2. **Test first, per wording or definition fix.** Before the change, write the case that pins it: the label
   or tooltip as the locale resolves it (the default sentence, the unit, the tail order), the
   `disabledIf` or `shownWhen` that grays or hides the row in the parent's state, the slider's bounds. Give
   it a `-- red under:` comment and see it fail before the change (`testing`'s sections on
   characterization and on a test that cannot fail).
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
   record the issue number under `## Rulings`. Space the calls out. Without `gh`, list them for the owner
   to file.
7. **Gate after each fix.** `luacheck` and `lua tests/run.lua` through
   `~/.claude/dev-copilot/bin/ka0s-bounded`, under both client profiles for a `retail+forever` addon
   (`KA0S_KIT_CLIENT=forever` for the second) and Forever only for a `forever` addon. It must reach
   0 failed and 0 warnings before the ledger row is marked done.
   - Keep each file's line endings (`git check-attr eol <path>`). An edit from a script or `sed` on a CRLF
     file is the usual way a bare LF slips in.
   - **Never edit `libs/` or `tests/_kit/`** in addon mode. A defect there is an upstream finding.
8. **Smoke rows.** Add a row for every fix, in `docs/smoke-tests.md`'s own format and ID scheme, with the
   client column filled and the **Results blank**: nobody has run it yet. Say which tab to open and what it
   should now read or do. The owner runs them; this command never marks one passed (options-ui-§35).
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

- **Reviewing from the code alone.** A label that reads well in the locale can clip at the minimum size or
  under a wider skin font. The picture-free checks are a start, never the review.
- **One skin only.** *Ka0s Default* hides what a skin with a larger or outlined font shows. The second skin
  pass is the one that finds overflow.
- **Patching a composed row in the host.** A host that rewrites a library row's words drifts from every
  other addon on the next re-vendor. File it on `LibKa0s`.
- **A move folded into a wording fix.** Renaming a section and moving its rows look like one change, and the
  move shifts the page's Defaults and the tests that pin the layout. Rename here; move through the rework.
- **A fix with no ruling.** Every fix in the ledger traces to a ruling in the same bundle. An "obvious" fix
  made without one is a finding against options-ui-§35.
- **A taste note fixed as a finding.** "Reads better" is not a rule. It waits in `## Taste notes` for the
  owner.
- **A capture with personal data.** The *Profiles* page shows the active profile's name, and a chat frame
  left open shows names. Ask for a new capture; never crop the owner's file.
