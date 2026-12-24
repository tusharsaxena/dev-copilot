---
description: Find what a Ka0s addon draws and does that a player cannot change, and close the gaps the owner rules in. Phase 1 (the default, read-only on addon code) inventories every player-visible element (color, font, texture, border, size, position, scale, opacity, what shows) and every behavior knob (threshold, timing, count, filter, sound, output target), maps each to its control (a skin token, a settings row, a slash option, the fixed-by-design register, or nothing), checks it against the fetched standard (options-ui's settings coverage parts and their neighbors, cited, never copied), and writes the coverage matrix, a gap list with a proposed control per gap (control, default = today, range, units, placement, skin token or row) and a fixed-by-design register draft to docs/settings-coverage/<YYYY-MM-DD>/, then stops for rulings. Phase 2 builds the approved settings test-first, with migrations where a stored key moves, docs and smoke rows with blank Results, and hands layout questions to wow-settings-rework. A LibKa0s mode covers the library's own widgets. Scope is the repo at the cwd, named addons, or all. Commits only when passed `commit`.
argument-hint: [all | <Addon>... | LibKa0s] [focus area] [execute] [commit]
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, WebFetch, AskUserQuestion]
---

Find everything the addon at the cwd draws and decides that a player cannot change, and decide with the
owner, gap by gap, whether it becomes a setting or is recorded as fixed by design. Then build the ones the
owner rules in.

The command runs in two phases with a hard stop between them:

1. **Research and propose.** This is the default, and it is read-only on addon code. It inventories every
   player-visible element and every behavior knob, maps each to the control that reaches it, checks the
   map against the standard, and writes the coverage matrix, the gap list (one proposed control per gap)
   and a fixed-by-design register draft to a dated bundle. It then shows the gap list and stops.
2. **Execute.** This runs only after the owner has ruled the gap list (in this conversation, or by passing
   `execute` once a bundle's rulings are recorded; a run lead acting on the owner's recorded rulings
   counts). It builds each approved setting with its test first, writes the register rows the owner
   ruled fixed, adds smoke rows with blank Results, updates the docs, and runs the gate.

**Why the stop matters.** Which knobs are worth a row is a judgment about what players want to change,
and every row is a cost: a page a player cannot scan is a page they do not use. The owner makes those
calls by reading the gap list, and a gap ruled *fixed* is as much a result as one ruled *build*. A run
that adds settings first turns each call into a revert, and a revert of a shipped setting is a
SavedVariables problem.

`$ARGUMENTS` (free text, every part optional, in any order):
- **Scope.** Nothing means the repo at the cwd. **Addon folder names** (as the roster writes them, e.g.
  `KickCD`) mean those sibling checkouts. **`all`** means every addon in the roster's *In-scope addons*
  table. **`LibKa0s`** means the library itself, in LibKa0s mode (below); `all` never includes it.
- **A focus area** (a display, a window, a tooltip block, a tab, `look`, `size`, `behavior`) narrows the
  matrix to that part. The inventory and the standards check still cover the whole addon, because a
  token or a shared spec field usually reaches more than one surface.
- **`execute`** runs Phase 2 from the newest bundle's recorded rulings.
- **`commit`** commits at the end. Without it nothing is staged or committed: Ka0s addon CLAUDE.md files
  forbid committing unasked.

## Keep it apart from its neighbors

| Command | Owns |
|---|---|
| `/dev-copilot:wow-settings-rework` | **Where rows sit**: moving rows between pages, tabs and subsections, splitting a tab, renaming one. This command decides **which settings exist**. It places a new row in an existing tab and subsection; a gap whose placement needs a new tab, a moved existing row or a split is marked `rework` in the gap list and handed to that command after Phase 2, never reorganized here. |
| `/dev-copilot:wow-settings-review` | **How the panel reads to a player** (options-ui's panel review parts), read from the code and never from screenshots: tab and section names, every row's definition, the glossary, density, label length. It runs **after** this command's Phase 2, so it sees the final set of rows. This command writes each new row to those rules, but it does not re-word existing rows; a stale label or tooltip it notices is a side finding for the review. |
| `/dev-copilot:wow-test-sim-mode-data` | **Whether test mode and the simulator show what the settings can produce.** A new *what shows* row, or a size whose extremes test mode cannot draw, is noted in the gap list as a test-sim follow-up, never built into the test-mode data here. |
| `/dev-copilot:wow-standards-audit` | **Grading.** From an addon's first ruled coverage bundle, an element neither covered nor registered is an anti-pattern the audit files. This command finds and closes gaps; it does not grade. |
| `/dev-copilot:review` | **Code defects.** A hard-coded value that is really a bug (a wrong color, a size that clips) is reported, not fixed under a coverage gap. |
| `/dev-copilot:wow-revendor-libka0s` | **What the library draws, and picking it up.** In addon mode, an element the library draws and the addon cannot reach is a LibKa0s gap, filed upstream, never patched under `libs/`. A LibKa0s-mode run builds library tokens and spec fields; each addon adopts them at its next re-vendor through that command. |
| `/dev-copilot:wow-pre-release-check` | **The release.** The smoke rows this command adds with blank Results are smoke debt that blocks the addon's next release until they are passed or ruled (releasing-§2.B8). A setting read on a hot path may also owe a fresh in-game capture there (releasing-§2.B11). This command never runs that check or bumps a version. |

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no target** (no addon, `all` or `LibKa0s`) — print exactly this and stop: "`/dev-copilot:wow-settings-coverage` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`, `kind=addon`** — Continue. With no target named, the target is this repo.
- **`profile=wow`, `kind=library`, `name=LibKa0s`** — Continue in **LibKa0s mode** (below). With no target named, the target is this repo.
- **`profile=wow`, any other kind** (`standards`, `tooling`) — with a target named, continue against the named sibling checkouts; with none, say that this command covers an addon's or the library's settings, that a `<kind>` repo has none, and that it takes addon names, `all` or `LibKa0s`, then stop.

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

**More than one target.** Phase 1 runs per target, one after another, each writing its own bundle in its
own repo. The gap lists are then shown together, addon by addon, and the owner rules each addon's list on
its own. Phase 2 runs per target too, each on its own branch, and a commit never spans two repos. A
multi-target run never starts Phase 2 for any target before that target's rulings are recorded.

## Step 0 — Fetch the standard

The rules are **living** and they live in the standards repo. Fetch them rather than working from memory,
and **never write their text into the addon**. Cite them as `filename-§N`, or by heading in words for a
section with no numbered subsections.

- **`standards/STANDARDS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/standards/STANDARDS.md>

Follow its Sections list and fetch these sections whole: **`options-ui`** (the subject), **`skinning`**,
**`savedvariables`**, **`performance`**, **`preview-mode`**, **`localization`**, **`testing`**,
**`documentation`**, **`library-stack`**, **`clients`**, **`releasing`** and **`anti-patterns`**. Hard-code
only the entry point and discover each section file by **following the Sections list**. Never hard-code an
individual section filename.

The parts this command leans on, as numbered in standard v2.138.0 (re-check each number in the version you
fetched, because numbering can move):

- **options-ui's settings coverage parts, options-ui-§25 to options-ui-§30:** what a player can change and
  where coverage stops (§25), defaults keep today (§26), the fixed-by-design register (§27), a complete
  setting (§28), cost bounded on hot paths (§29), *Advanced* and where a setting is stored (§30).
- **options-ui's panel review parts that bind every new row:** grouping by player intent (options-ui-§31),
  a complete row definition (options-ui-§32), the glossary (options-ui-§33), the density limits
  (options-ui-§34) and the review's 40-character label budget (options-ui-§35, read from code since
  v2.139.0); and the older label conventions (options-ui-§21), control groups (options-ui-§16), the
  class-color companion (options-ui-§17), hidden sections (options-ui-§22) and media pickers
  (options-ui-§23).
- **skinning:** owner tokens (skinning-§1), the shipped skins and the library's tokens (skinning-§4), HUD
  style following the skin (skinning-§6) and every surface following the skin with its
  `Kit.skinValues` allow list (skinning-§9).
- **savedvariables-§1** (a stored key that moves is a migration step) and **savedvariables-§2** (defaults).
- **performance-§9** (the offline scenarios) and **performance-§13** (frame budgets).
- **releasing-§2**, whose checks a Phase 2 run creates work for: no smoke debt since the last release
  (releasing-§2.B8), an upgrade test for a changed SavedVariables schema (releasing-§2.B10) and a fresh
  in-game capture for changed hot paths (releasing-§2.B11). Check ids never change meaning, but re-check
  each in the version you fetched.
- **anti-patterns #141 to #144** (uncovered, a default that changes today, an uncached hot-path read, an
  incomplete setting).

**Fetch faithfully.** Use
`curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>` via Bash, saving to
the session scratchpad (never the repo), and `Read` the saved file.
- A sibling `../WowAddonStandards` checkout may stand in only if it is clean and its HEAD equals
  `git ls-remote origin master`. A checkout with local commits describes a standard nobody else is held to.
- WebFetch is a last-resort fallback, and its output is lossy.
- **If the standard cannot be resolved, stop.** A gap list checked against a remembered standard is worse
  than none.
- **If the fetched standard has no settings coverage part** (a standard older than v2.138.0), stop and say
  so: this command has nothing to check against.

Record the version the fetched `STANDARDS.md` names. Every section reference this command writes must exist
in the fetched file; a section number past a file's last section is an error, not a citation.

Also read, before Phase 1:

- **The register as it stands:** the `## Fixed by design` section at the end of the addon's
  `docs/settings-panel.md` (LibKa0s: `docs/fixed-by-design.md`), if it exists. A row whose *Re-open when*
  trigger has fired goes back on the gap list (options-ui-§27); every other row counts as covered.
- **The newest `docs/settings-coverage/<date>/` bundle**, if there is one. A gap it recorded as *later* is
  carried forward with its ruling and reason, not rediscovered as new.
- **Re-open triggers in the issue store:** `gh issue list --repo <slug> --state open --limit 200 --json number,title,labels`
  (the slug from the roster row's repository URL), and the addon's comments in the CurseForge journal
  (`../Ka0sAddonsCommonTasks/journal/curseforge/`) where the checkout exists. Read-only: never comment,
  label or close. An issue or comment asking to change an element is evidence for its gap's priority.
  Without `gh`, say the sweep was skipped.
- **The addon's own `docs/ARCHITECTURE.md` → `## Documented deviations`.** A ratified row may already
  allow a shape that otherwise looks like a gap.
- **The vendored library's surfaces, at the vendored version.** Take the tag from the addon's root
  `CLAUDE.md` provenance line (`Bundles [LibKa0s](…) vX.Y.Z (MIT).`) and read, at that tag
  (`git -C ../LibKa0s show <tag>:docs/api/<Major>/<file>`, never the working tree), the API documents of
  the majors the addon draws through: `Skin` (the token list and owner tokens), `Options` (the composers
  and their rows), and every drawing major it uses (`Widgets`, `Toast`, `Callout`, `Glow`, `Charts`,
  `Feed`, `TooltipBlock`, `WaypointArrow`). These say which look and size a host can already reach
  through a token or a spec field.
- **The addon's Clients value:** `python3 "<root>/scripts/roster_clients.py" <AddonFolder>` (`<root>` is
  the detector's `root=`). A feature on one client only has its gaps on that client only.

## LibKa0s mode

The library first (options-ui-§25): a hard-coded visual in `LibKa0s` is hard-coded in every addon. In
LibKa0s mode the subject is the library's own widgets, HUD pieces, tooltip blocks, toasts, callouts, glow,
charts, windows and options chrome, read from `LibKa0s/` in the working tree. What changes:

- **The controls are different.** A look is reached through a **library token** in the Skin major
  (skinning-§4); a size, position or what-shows choice through a **spec field** the host passes when it
  creates the element, or a **composed row** the library's Options composers draw. There is no settings
  panel of the library's own.
- **The register** is the living `docs/fixed-by-design.md`, under the heading and table options-ui-§27
  gives it.
- **Defaults keep today in every skin.** A new token's value in each shipped skin is what that skin draws
  today; a new spec field's default is today's literal, so no consumer changes until it passes the field.
- **Consumers.** For each gap, list the consumers that draw the element (`docs/api/CONSUMERS.md`, plus
  `grep` over the sibling checkouts' `libs/LibKa0s/` call sites) and whether each would need a host change
  to expose the new field as a row.
- **Phase 2 follows the library's own rules:** its CLAUDE.md gate, the per-file LibStub minor and the
  API-document rules in `docs/releasing.md` (a new surface is a new minor with its own version document;
  a superseded document is never edited), and its `CHANGELOG.md`. The command never tags; a library
  release is the owner's ask, through `docs/releasing.md`.
- **The bundle** is `docs/settings-coverage/<YYYY-MM-DD>/` in `LibKa0s`.

Everywhere below, read "addon" as "library" in this mode, "row" as "token, spec field or composed row",
and `docs/settings-panel.md`'s register as `docs/fixed-by-design.md`.

## Phase 1 — Research

Do all of this before proposing anything. Work from the code, never from `docs/settings-panel.md`,
`docs/schema.md` or `docs/scope.md` alone: each can lag it.

### 1.1 What the player sees

Build the **element inventory**, one row per player-visible element. Surfaces first: each window and its
tabs and views, each HUD display (bar, icon, grid, container, text), each tooltip block the addon adds,
each toast, popup, callout and chat line it prints, each nameplate or other-frame widget, the launcher
tooltip. Sources: `docs/module-map.md`, the README's feature list, and the render code under `core/` and
`modules/` (LibKa0s: `LibKa0s/`).

Then, per surface, every **look** and **size** the code sets. Discover by code, over tracked files outside
`libs/`, `Libs/`, `tests/` and `docs/` (LibKa0s: over `LibKa0s/`):

```sh
git ls-files -- ':!libs' ':!Libs' ':!tests' ':!docs' | grep -E '\.lua$' |
  xargs grep -nE 'SetTextColor|SetVertexColor|SetColorTexture|SetGradient|SetBackdrop|SetFont\(|SetFontObject|SetShadow|SetTexture\(|SetStatusBarTexture|SetAtlas'
git ls-files -- ':!libs' ':!Libs' ':!tests' ':!docs' | grep -E '\.lua$' |
  xargs grep -nE 'SetSize\(|SetWidth\(|SetHeight\(|SetPoint\(|SetScale\(|SetAlpha\(|SetSpacing|SetJustify'
```

For each hit, record what it sets and where the value comes from: a **literal** in the call or a file-level
constant, a **profile read**, a **skin read** (the skin facade, a token, a `<key>FromSkin` companion), or a
**library spec** default. Group hits that draw one element (a bar's fill, background and border are one
element with three looks). Keep these kinds apart, because options-ui-§25 routes them differently:

- **Look:** color, font face, font flags and shadow, texture, border, background.
- **Size and position:** a frame's width and height, an icon, a bar, a font size, a spacing the player
  sees as part of the display, offsets and anchors, scale, opacity.
- **What shows:** which elements a display draws, which fields a tooltip block, chat line or toast
  carries, which counters a readout lists, the text and its format.
- **Internal geometry of a complex window:** a list's column widths, a tooltip's padding, the spacing
  inside a multi-pane layout, a chart's axis margins. Mark these; options-ui-§25 lets them stay fixed.

### 1.2 What the addon decides

Build the **knob inventory**, one row per behavior with a number or a choice in it: every threshold,
duration, interval, count limit, trigger condition, filter, sound and output target (a chat channel, a
frame, a toast). Discover by code as well as by name:

```sh
git ls-files -- ':!libs' ':!Libs' ':!tests' ':!docs' | grep -E '\.lua$' |
  xargs grep -nE 'C_Timer\.(After|NewTimer|NewTicker)|ScheduleTimer|ScheduleRepeatingTimer|PlaySound|PlaySoundFile|SendChatMessage|[<>]=? *[0-9]+(\.[0-9]+)?\b|MAX_|LIMIT|THRESHOLD|INTERVAL|DURATION|DELAY'
```

The comparison pattern is noisy on purpose; read each hit and keep only a value a player could reasonably
want different (options-ui-§25's test). A loop bound, an API constant or an index is not a knob. For each
knob record its value today, its unit, the event or path that uses it, and its current control.

A focus area narrows the rows; it never drops a whole kind (look, size, what shows, behavior) from the rows
it keeps.

### 1.3 The coverage matrix

One table per surface (or one for the whole addon when it is small), rows from 1.1 and 1.2. Each row
carries the element or knob in the player's words, `file:line`, the value today, the kind, and its control:

| Mark | Meaning |
|---|---|
| `R:<path>` | A settings row at that schema path reaches it. |
| `T:<token>` | A skin token reaches it (name the token, and the `<key>FromSkin` companion where there is one). |
| `L:<major>.<field>` | A library spec field or composed row reaches it (the host passes it, or the library draws the row). |
| `K:<row>` | A `Kit.skinValues` allow-list row covers the literal with its `why` and `cause` (skinning-§9). Covered for options-ui-§27: the register does not repeat it. |
| `F` | A `## Fixed by design` row lists it, and its trigger has not fired. |
| `/:<verb>` | Only a slash option reaches it. Recorded as covered-by-slash; the gap list proposes the row the panel lacks. |
| `—` | **Not covered and not registered.** This is a gap. |
| `n/a` | Cannot apply, with the reason (a client that lacks the feature, a value the client owns). |

Mark each row that is read on a **hot path** (an `OnUpdate`, a combat event handler, a tooltip fill, a unit
or aura event, a per-row paint in a scrolling list) with `hot`, because its setting owes a cache
(options-ui-§29). For a `retail+forever` addon, a row that exists on one client only says so, and a row
that draws differently per client carries both values.

### 1.4 The settings already there

For every existing row the matrix reaches, note anything options-ui-§26 to §30 would catch if the row were
new: a numeric row with no range or unit, a row with no smoke row, a value that waits for a `/reload`
without saying so, a hot-path read walked out of `self.db.profile` per call, a setting stored outside the
profile with no scope opening. These bind only settings added after v2.138.0, so for older rows they are
**side findings**, reported and left alone unless the owner rules them in.

### 1.5 The standards check

Walk the inventory against the fetched text and name each rule as `filename-§N`, never restating it:

- **Look goes through the skin** (options-ui-§25): every look literal outside a `K` row is a gap whose
  control is a token, never a per-addon row duplicating a token's job. An existing per-addon look row
  with no `<key>FromSkin` companion is a finding (options-ui-§16, options-ui-§17).
- **Size, position and what shows are rows; behavior knobs are settings** (options-ui-§25).
- **The carve-out** (options-ui-§25): geometry inside a complex window may stay fixed, and the window's own
  size, position, scale, opacity and fonts are not geometry.
- **The register** (options-ui-§27): exists where it must, has the columns, has no empty *Why* or *Re-open
  when*, holds no `K` literal, and lists no element that no longer exists.
- **The library first** (options-ui-§25): an element drawn by LibKa0s that the addon cannot reach through a
  token or spec field is an upstream item, not an addon gap.
- **Anti-patterns #141 to #144**, each checked against its commencement: #141 binds an addon only from its
  first ruled coverage bundle, so before that an uncovered element is a coverage item, not a finding.

### 1.6 The baseline

Run the addon's gate once as its CLAUDE.md lists it, through `~/.claude/dev-copilot/bin/ka0s-bounded`
(`luacheck` and `lua tests/run.lua`), and for a `retail+forever` addon the suite again under
`KA0S_KIT_CLIENT=forever`; a `forever` addon runs under Forever only. Record the pass and fail counts and
the perf scenarios' results against their ceilings. Output goes to the scratchpad, never into the repo. A
red baseline is reported and Phase 2 waits on it.

Write 1.1, 1.2, 1.4 and 1.6 to `docs/settings-coverage/<YYYY-MM-DD>/01_INVENTORY.md` and the matrix (1.3),
its totals and the standards check (1.5) to `02_COVERAGE.md`. If today's folder exists, append `-2`, `-3`
and so on; never edit an earlier bundle.

## Phase 2a — Propose

### The gap list

Write `docs/settings-coverage/<date>/03_GAP_LIST.md`. One row per `—` cell, per `/` cell and per register
row whose trigger fired, each with a stable ID (`SC-1`, `SC-2`, …) and the outcome you recommend:
**build** (a setting or a token), **fixed** (a register row) or **later** (with the reason). Rank by priority:

| Priority | What it covers |
|---|---|
| **P1 — asked for** | An element or knob an open issue or a CurseForge comment asks to change, or a register row whose *Re-open when* trigger has fired. |
| **P2 — what players see and meet** | A main display's look, size, position or opacity; what a display, tooltip block, chat line or toast shows; a threshold, timing, sound or output target a player meets in ordinary play. |
| **P3 — fine knobs** | A fine timing, an internal limit or a rarely changed choice. Proposed for *Advanced* (options-ui-§30) or for the register. |

Each **build** row carries the proposed control, with every field filled:

| Field | Holds |
|---|---|
| Element | What it is, in the player's words, and `file:line`. |
| Kind | `token` (look, options-ui-§25 ruling 4), `row` (size, position, what shows, behavior), `spec` or `composed row` (LibKa0s mode), or `upstream` (the library owns it). |
| Control | A token name (an existing token to read, a new owner token per skinning-§1, or a library token per skinning-§4); or the widget: checkbox, slider, dropdown, font block, color swatch with its class-color companion, a `Ka0sMedia_*` picker (options-ui-§16, §17, §23), text input. |
| Label | In the glossary's words (options-ui-§33), worded per options-ui-§21, units in the label. |
| Default | **Today's value**, exactly (options-ui-§26): the literal the draw uses now, or for a look already on the skin, the skin's value through a `<key>FromSkin` companion defaulting on. Never an "improved" value. |
| Range and units | `min`, `max`, `step` and the unit for a number; a sentinel in the label's parenthesis where one exists; the entries for a dropdown. |
| Scope | `profile` (the default, options-ui-§30); `char` or `global` only with the reason and the tooltip opening the part names. |
| Placement | page → tab → subsection, or *Advanced*; and the section's row count and the tab's section count after the change against options-ui-§34. A placement that needs a new tab, a moved existing row or a split is marked **`rework`**. |
| Hot path | `no`, or `hot` with the cache plan: where the value is resolved once, and the routes that refresh it (options-ui-§29). |
| Apply | `live`, or `reload` with the reason the client reads it only at load. |
| Stored key | `new` (additive, no schema step), or `moves <old path>` (a migration step, savedvariables-§1, with the upgrade test releasing-§2.B10 asks for). |
| Test | The headless case that pins it, named, with the assertion that goes red without it: the default reproduces today, the bounds hold on `/<slash> set`, the value reaches the draw or decision. |
| Smoke | The smoke row it owes: what to change in game and what should happen. |
| Clients | The clients it applies to. |
| Follow-ups | A test-sim gap it opens (`/dev-copilot:wow-test-sim-mode-data`), a consumer that must expose it (LibKa0s mode). |

Also in the file:

- **Upstream items:** elements the library draws and the addon cannot reach, each as an issue to file on
  LibKa0s with the token or spec field it needs, never a local patch.
- **Side findings:** 1.4's notes on existing rows, and defects noticed along the way, reported and left
  alone.
- **Carry-overs:** gaps an earlier bundle ruled *later*, with their reasons.

### The register draft

Write `docs/settings-coverage/<date>/04_FIXED_BY_DESIGN.md`: one draft row per gap you recommend **fixed**,
in the register's own columns (options-ui-§27): *Element*, *Where*, *Fixed value*, *Why*, *Re-open when*,
*Ruled*. *Why* names the real reason (complex window geometry, a client limit, a value with no player
meaning, a value a setting would break); "it looks better this way" and "nobody asked" are not reasons. Every
*Re-open when* is a trigger someone could notice. *Ruled* stays `pending` until the owner rules.

### Mockups for what a player sees

For each tab that would gain rows, and each element whose look or size choice the owner must picture,
write a mockup to `docs/settings-coverage/<date>/05_MOCKUPS.md`: the tab as it would draw (its rows in
order on the two-column grid, new rows marked) and, for a visual knob, the element at its default and at
each end of the proposed range. Text sketches are enough; the owner rules from them.

### Trade-offs to weigh and state

- **A row against the register.** Every row is a cost on the page. Prefer the register for a value
  almost no player would touch, with a trigger that would bring it back.
- **A token against a row.** A look a player changes collection-wide belongs to the skin; a per-addon look
  row duplicates a token's job and is not allowed (options-ui-§25).
- **One row against several.** A single *Size* for a square beats separate width and height; a single
  scale on a display beats a size on each of its parts when the parts scale together.
- **Advanced.** Fine knobs go there first; moving rows there is how a tab stays under the density ceilings.
- **Hot-path cost.** A setting read per frame or per event needs its cache and must leave the perf
  scenarios inside their ceilings; say which scenario covers it.
- **Library first.** When several addons draw the same element through the library, a library token or
  spec field once beats a row in each addon. Say so and file it upstream.

### The proposal

Show it in chat in this order:

1. **Coverage now,** in one paragraph and the matrix's totals: elements and knobs, covered by `R`, `T`,
   `L`, `K`, `F` and `/`, the `—` gaps, `n/a`, per client.
2. **The gap list,** P1 first, each with its evidence (`file:line`, today's value) and the proposed control
   in one line (control, default, range and units, placement, token or row).
3. **The register draft,** each row with its reason and trigger.
4. **The standards check,** each rule cited, compliant or not.
5. **The trade-offs,** each with the choice you made and why.
6. **Upstream items and side findings.**
7. **Rulings.** The owner rules each gap: **build**, **fixed** or **later**. Ask through AskUserQuestion, a
   surface at a time and at most four questions per call, each with your recommendation first; the owner
   may also rule a whole surface or the whole list "as recommended" in one answer. Decide everything else
   (widget choice within the ruling, wording within the glossary, test names) yourself.

Record the rulings in `docs/settings-coverage/<date>/06_PLAN.md` (below) as they are given. **Then stop.**
Do not edit addon code in Phase 1 or 2a.

## Phase 2b — Execute (after the rulings)

1. **Branch and plan.** Create a branch `feat/<date>-settings-coverage` (an existing branch the run was
   started on for this work takes precedence, and so does a repo-local plan convention). Finish
   `docs/settings-coverage/<date>/06_PLAN.md`: the owner's ruling per gap, Claude's calls, the rows
   ruled *later* with their reasons, the `rework` items handed on, and a ledger with one row per approved
   item (Status, Commit). Files 01 to 05 are frozen from the rulings on; only the ledger moves.
2. **Test first, per item.** Before touching the draw or the schema, write the characterization case:
   the default draws or acts exactly as today (options-ui-§26), the bounds hold on a `/<slash> set`, the
   value reaches the draw or the decision, and for a `hot` item that every route (profile switch, copy,
   *Reset all settings*, page Defaults, `/<slash> set`) refreshes the cache. For a token item, a case that
   a skin change reaches the element. Give it a `-- red under:` comment and see the reach assertion fail
   before the change (`testing`'s sections on characterization and on a test that cannot fail).
3. **Build each approved setting complete** (options-ui-§28), in the same change:
   - The default in the AceDB defaults and on the row with the same value, recorded in `docs/schema.md`.
     The literal leaves the draw code for the setting's read.
   - The label and tooltip in the glossary's words and the row definition's order, ending with the
     default sentence and the fixed tails (options-ui-§32, §33, §21). New locale keys go in the file's own
     key order.
   - `min`, `max` and `step` and the unit for a number.
   - Live apply through the single write seam and the row's `onChange`; a value that cannot apply live
     carries the reload tail and prints it once (options-ui-§28).
   - A hot-path read cached as the plan says, refreshed by every route (options-ui-§29).
   - Stored in the profile unless the ruling says otherwise, with the scope opening when it does
     (options-ui-§30).
   - Placed where the ruling says; *Advanced* last among the addon's own schema-drawn tabs; on the General page directly before
     *Window*, then *Skin* and *Keybindings* (options-ui-§30, §24).
4. **Tokens.** Read an existing token where one describes the element; declare an owner token per
   skinning-§1 with today's value as its default where none does. A library token is an upstream item in
   addon mode, built only in LibKa0s mode (skinning-§4, every shipped skin given today's value).
5. **Migrations.** A setting that replaces a stored key moves the player's value to the new path in one
   migration step (savedvariables-§1), with a test that upgrades a settings table shaped like the last
   release's (releasing-§2.B10). A setting at a new path with its default is additive
   and needs no step.
6. **Layout questions go to the rework.** A `rework` item is not reorganized here. Build the setting in
   the nearest place the ruling allows when it can stand there, record the hand-off in the ledger, and
   name `/dev-copilot:wow-settings-rework` with the item ids at the finish. Never move an existing row,
   add a tab or split one under this command.
7. **The register.** Write the rows the owner ruled **fixed** into `## Fixed by design` at the end of
   `docs/settings-panel.md` (create the section, with its table, if it is missing; LibKa0s:
   `docs/fixed-by-design.md`), *Ruled* filled with the date and `settings-coverage/<date>` (options-ui-§27).
   Delete a register row whose element no longer exists, and a row the owner re-ruled to **build**.
8. **Gate after each item.** `luacheck` and `lua tests/run.lua` through
   `~/.claude/dev-copilot/bin/ka0s-bounded`, under both client profiles for a `retail+forever` addon
   (`KA0S_KIT_CLIENT=forever` for the second) and Forever only for a `forever` addon. It must reach
   0 failed and 0 warnings, with the perf scenarios inside their existing ceilings (options-ui-§29: a wider
   ceiling is a `## Documented deviations` row the owner ratifies, never a quiet edit), before the ledger
   row is marked done.
   - Keep each file's line endings (`git check-attr eol <path>`). An edit from a script or `sed` on a CRLF
     file is the usual way a bare LF slips in.
   - **Never edit `libs/` or `tests/_kit/`** in addon mode. A defect there is an upstream finding.
9. **Smoke rows.** Add a row for every setting and token built, in `docs/smoke-tests.md`'s own format and
   ID scheme, with the client column filled and the **Results blank**: nobody has run it yet. Say what to
   change in game and what should happen, including that the default looks exactly as before.
10. **Docs.**
    - `docs/settings-panel.md`'s page → tab → row tree for every new row (options-ui-§28), and the
      register section.
    - `docs/schema.md`, `docs/testing.md`'s suite rows, the generated `docs/test-cases.md` and the README
      badge when case names or counts changed (`testing`).
    - The README's settings or usage lines where they list what a player can change.
    - Register `docs/settings-coverage/` once in `docs/ARCHITECTURE.md`'s `## Documentation map` as a
      repo-own frozen store, named as a directory, never per bundle (`documentation`).
    - Each touched file's header comment.
    - LibKa0s mode: the new minor's API document, the members manifest regenerated with the tool the
      library names, `docs/api/CONSUMERS.md` where a surface was added, and `CHANGELOG.md`, per its
      `docs/releasing.md`.
11. **Finish.** Report the items built, the register rows written, the gate's numbers per client, the
    matrix totals before and after, the items ruled *later*, the `rework` hand-offs for
    `/dev-copilot:wow-settings-rework`, the test-sim follow-ups for `/dev-copilot:wow-test-sim-mode-data`,
    the upstream issues to file, the side findings left alone, and the smoke rows owed. Remind the owner
    that `/dev-copilot:wow-settings-review` comes next, and that the blank smoke rows block the addon's
    next release until they are passed or ruled (releasing-§2.B8).
    - Commit only with `commit`: one commit per approved item, each updating the ledger, or one commit
      per surface when the items are small and touch the same files. Never push or merge without the
      owner's word.
    - The bundle is frozen once the last `06_PLAN.md` ledger row is done or handed off; a later
      coverage pass is a new bundle (options-ui-§25).

## Pitfalls seen in practice

- **An "improved" default.** A setting added at a rounder or nicer value than the literal it replaced
  changes every player's game on update. The default is today's value, exactly, and the test proves it.
- **A typed copy of the skin's value.** A look that followed the skin, given a typed default equal to what
  the skin drew on the day, stops following the skin. Use the `<key>FromSkin` companion defaulting on.
- **A per-addon color row.** A color picker on one addon's page for something every addon draws
  duplicates a token's job. Route it through the skin.
- **A hot-path read walked per call.** A size read out of `self.db.profile` in an `OnUpdate` passes every
  functional case and costs every frame. Cache it, and test that a profile switch refreshes the cache.
- **Discovery by name misses values.** A literal set through a local constant at the top of a file, or
  passed into a library constructor's spec, never matches a `SetSize(` grep on its own line. Read the
  constants and the spec tables too.
- **A setting that silently waits for a reload.** If the value is read only at load, say so in the
  tooltip's tail and print it once.
- **A layout change folded into coverage.** A new tab or a moved row looks like a small part of adding
  settings, and it moves the page's Defaults and the tests that pin the layout. Hand it to the rework.
- **A register row with no trigger.** "Fixed" without a way back is an omission with a label. Every row
  names what would reopen it.
