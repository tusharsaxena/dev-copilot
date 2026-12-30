---
description: Make a Ka0s addon's settings panel complete, well arranged and clearly worded, in one inventory and one round of rulings. Three parts, all by default. coverage finds what the addon draws and does that a player cannot change, and proposes a setting, a skin token or a fixed-by-design row for each. layout arranges pages, tabs and sections so players can find things, without moving a stored path. words checks every row's label, tooltip, units, default sentence, tails, glossary and density. review (the default, read-only on addon code, read from the code and never from screenshots) writes docs/settings/<YYYY-MM-DD>/ (01_INVENTORY, 02_FINDINGS, 03_PROPOSAL, 04_PLAN), shows one target panel and stops for the owner's rulings. apply builds only what was ruled in, test-first, with docs and smoke rows with blank Results. Checks against the fetched standard (options-ui and its neighbors, cited, never copied). A LibKa0s mode covers the library's own widgets, tabs and composed rows. Scope is the repo at the cwd, named addons, or all. Commits only when passed `commit`. wow-pre-release runs the review as one of its steps.
argument-hint: [review | apply] [coverage | layout | words]... [all | <Addon>... | LibKa0s] [focus] [commit]
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, WebFetch, AskUserQuestion]
---

Make the settings panel of the addon at the cwd **complete, well arranged and clearly worded**. One
inventory, one target panel, one round of rulings, then the changes the owner ruled in.

It runs in two steps, with a hard stop between them:

1. **`review`** is read-only on addon code. It inventories every element, knob and row, finds what is
   missing, misplaced or badly worded, writes one proposed panel, shows it, records the owner's rulings and
   stops.
2. **`apply`** builds what the owner ruled in, each change with its test, docs and a smoke row with a blank
   Result, and runs the gate.

**Why the stop matters.** Which knobs are worth a row, and where a player looks for them, are judgment calls,
and the owner makes them by reading the proposal. Every row costs space on a page a player has to scan. A
ruling of *fixed*, *keep* or *later* is as much a result as *build*. Editing first turns each call into a
revert, and reverting a shipped setting is a SavedVariables problem.

**The review is read from the code, and never from screenshots** (options-ui-§35, owner ruling of
2026-12-25: "no screenshots, and remove the screenshot step from the skill altogether"). It reads the
schema, the locale strings and the library's composed rows the way the renderer draws them. It never asks
the owner for a picture and never makes a checklist or a folder for pictures. Clipped, wrapped or overlapping
text, a misaligned widget, or a skin or client drawing a row differently is left to the owner's ordinary
in-game use and to the smoke rows.

## The three parts

| Part | Asks | Finding id |
|---|---|---|
| `coverage` | **Which settings exist.** What does the addon draw or decide that a player cannot change? | `SC-n` (missing) |
| `layout` | **Where rows sit.** Would a player find each row on the page, tab and section it is on? | `SL-n` (misplaced) |
| `words` | **How each row reads.** Is its label, tooltip and definition right? | `SR-n` (badly worded) |

They always run in that order, and each works on the result of the one before it: layout arranges the panel
**as it would be with the proposed settings**, and words checks existing and proposed rows alike.

**A part that was not named does not get its work done.** What another part would have fixed is noted under
`## For another part` in `02_FINDINGS.md`, with the evidence, and named at the finish:

- without `coverage`, a missing setting is noted, never added;
- without `layout`, no existing row moves and no tab is added, split, folded or reordered. A new setting goes
  in an existing tab and section, in the nearest place that fits;
- without `words`, an existing label or tooltip is not re-worded, beyond a location text that a move makes
  wrong. New rows are still worded to the rules.

## Arguments

`$ARGUMENTS` is free text. Every part is optional, in any order, and case does not matter.

- **Step.** `review` or `apply`. With no step, continue the newest open bundle: `Status: awaiting rulings`
  resumes the rulings, `Status: building` picks `apply`. With no open bundle, start a `review`. Say which you
  chose and why. `apply` on a bundle that still awaits rulings says so and resumes the rulings; it never
  builds an unruled item. `apply` with no open bundle says so and stops.
- **Parts.** Any of `coverage`, `layout`, `words`. None named means all three. On a bundle that is already
  open, its own `Lenses:` line decides; if the parts named differ from it, say so and ask.
- **Scope.** Nothing means the repo at the cwd. **Addon folder names** as the roster writes them (`KickCD`)
  mean those sibling checkouts. **`all`** means every addon in the roster's *In-scope addons* table.
  **`LibKa0s`** means the library itself, in LibKa0s mode (below); `all` never includes LibKa0s.
- **Focus.** A page, a tab, a display, a window, a tooltip block, or a kind (`look`, `size`, `behavior`)
  narrows the findings and the proposal to that part. It never drops a whole kind from what it keeps. The
  inventory and the standards check still cover the whole panel, because a token or a shared field usually
  reaches more than one surface. A word that is both a part and a page name means the part; quote the page name
  to mean the page (`"Layout"`).
- **`orchestrated`** and **`rulings=<file>`** mean a chain runs this command; see *Orchestrated mode*. They are not a
  focus.
- **`commit`** commits as each step says. Without it nothing is staged or committed: Ka0s addon `CLAUDE.md`
  files forbid committing unasked.

Any other word: say which one and stop.

## Keep it apart from its neighbors

| Command | Owns |
|---|---|
| `/dev-copilot:wow-test-sim-mode-data` | **Whether test mode and the simulator show what the settings can produce.** A new *what shows* row, or a size whose extremes test mode cannot draw, is noted here as a follow-up, never built here. |
| `/dev-copilot:wow-standards-audit` | **Grading.** It reads the newest settings bundle and files the anti-patterns. This command finds and fixes; it does not grade. |
| `/dev-copilot:review` | **Code defects.** A Lua error, a taint, a wrong color, a size that clips, a row that does nothing: reported, never fixed under a settings finding. |
| `/dev-copilot:wow-revendor-libka0s` | **Picking up what the library draws and says.** A composed row keeps the library's words. A gap in one is filed on `LibKa0s`, never patched under `libs/` or overridden through the locale table. Each addon gets the fix at its next re-vendor. |
| `/dev-copilot:wow-scaffold` | **A new addon's first panel.** |
| `/dev-copilot:wow-screenshot-showcase` | **The CurseForge gallery.** This command never takes or reads its pictures. |
| `/dev-copilot:wow-pre-release` | **When the review runs before a release.** Its `settings` step runs `review` over all three parts, or reuses the newest bundle when nothing has outdated it. |
| `/dev-copilot:wow-release-checklist` | **The release check.** The blank smoke rows added here block the next release until they are passed or ruled (releasing-§2.B8), and a setting read on a hot path may owe a fresh perf run in game (releasing-§2.B11). This command never runs that check and never bumps a version. |

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no target** (no addon, `all` or `LibKa0s`) — print exactly this and stop: "`/dev-copilot:wow-settings` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`, `kind=addon`** — Continue. With no target named, the target is this repo.
- **`profile=wow`, `kind=library`, `name=LibKa0s`** — Continue in **LibKa0s mode** (below). With no target named, the target is this repo.
- **`profile=wow`, any other kind** (`standards`, `tooling`) — with a target named, continue against the named sibling checkouts. With none, say that this command covers an addon's or the library's settings, that a `<kind>` repo has none, and that it takes addon names, `all` or `LibKa0s`. Then stop.

## Scope

Resolve each named target as a sibling checkout `../<Folder>` of the repo the command runs in. For `all`,
read the folders from the roster, never from a list you remember:

```sh
roster=../WowAddonStandards/standards/ADDONS.md
sed -n '/^## In-scope addons/,/^## Ka0s-owned/p' "$roster" |
  sed -nE 's/^\| [^|]+ \| `\.\.\/\.\.\/([A-Za-z0-9]+)\/` \|.*/\1/p'
```

A named folder that is not in the roster (and is not `LibKa0s`) is refused by name; the rest still run. Run
the profile check against each target, and skip one that is not an addon checkout.

**More than one target.** `review` runs one target after another, each writing its own bundle in its own repo.
The proposals are then shown together in roster order, and the owner rules each addon's on its own. `apply`
never starts on a target before that target's rulings are recorded. Each target has its own branch, and a
commit never spans two repos.

## Step 0 — Read what the review needs

### The standard

The rules are **living** and they live in the standards repo. Fetch them rather than working from memory, and
**never write their text into the addon**. Cite them as `filename-§N`, or by heading in words for a section
with no numbered subsections.

- **`standards/STANDARDS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/standards/STANDARDS.md>

Follow its Sections list and fetch these sections whole: **`options-ui`** (the subject), **`skinning`**,
**`savedvariables`**, **`performance`**, **`preview-mode`**, **`localization`**, **`launcher`**,
**`testing`**, **`documentation`**, **`library-stack`**, **`clients`**, **`releasing`** and
**`anti-patterns`**. Hard-code only the entry point and discover each section file by **following the Sections
list**. Never hard-code an individual section filename.

**Fetch faithfully.** Use
`curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>` via Bash,
saving to the session scratchpad (never the repo), and `Read` the saved file.

- A sibling `../WowAddonStandards` checkout may stand in only if it is clean and its HEAD equals
  `git ls-remote origin master`. A checkout with local commits describes a standard nobody else is held to.
- WebFetch is a last-resort fallback, and its output is lossy.
- **If the standard cannot be resolved, stop.** A proposal checked against a remembered standard is worse
  than none.
- **If the fetched standard has no settings coverage or panel review part** (older than v2.138.0), stop and
  say so: there is nothing to check against.
- A standard older than v2.151.0 still names three commands and three bundle folders. Say so in one line and
  write the one bundle below anyway. v2.138.0 also describes a review from pictures; never ask for them.

Record the version the fetched `STANDARDS.md` names. Every section reference this command writes must exist
in the fetched file. A section number past a file's last section is an error, not a citation. The glossary
(options-ui-§33), its *Not* column included, the density ceilings (options-ui-§34) and the label budget
(options-ui-§35) are read from the fetched text every run, never from this file.

The parts this command leans on. Re-check each number in the version you fetched, because numbering can move:

| Part | Rules |
|---|---|
| coverage | options-ui-§25 to §30 (what a player can change and where that stops, defaults keep today, the fixed-by-design register, a complete setting, cost on hot paths, *Advanced* and where a setting is stored); skinning-§1, §4, §6, §9; savedvariables-§1, §2; performance-§9, §13; releasing-§2.B8, §2.B10, §2.B11; anti-patterns #141 to #144 |
| layout | options-ui-§3, §4, §5, §7, §13, §15, §16, §17, §18, §20, §22, §24, §30, §31, §34; anti-patterns #68, #69, #71, #75, #98 |
| words | options-ui-§2, §6, §7, §8, §10, §11, §12, §21, §22, §23, §32, §33, §35; skinning-§3; anti-patterns #145 to #147 |

### The repo

Read these before the inventory:

- **The newest `docs/settings/<date>/` bundle.** An open one is resumed, not replaced, unless the owner says so
  (AskUserQuestion: resume it, or start a new one).
- **The old bundles**, `docs/settings-coverage/`, `docs/settings-rework/` and `docs/settings-review/`, are
  history. They stay where they are and are never edited. If one still has a ruled item its ledger never
  closed, carry that item and its ruling into the new bundle, with its old id.
  An old finding that was never ruled is checked again against today's code. Never ask for the pictures an old bundle
  listed.
- **Earlier rulings carry forward**, from both kinds of bundle. An item ruled *later* comes back with its
  reason, not as a new discovery. A finding ruled *keep* is not raised again unless what it describes has
  changed.
- **The register as it stands:** the `## Fixed by design` section at the end of `docs/settings-panel.md`
  (LibKa0s: `docs/fixed-by-design.md`). A row whose *Re-open when* trigger has fired is a finding again
  (options-ui-§27); every other row counts as covered.
- **`docs/ARCHITECTURE.md` → `## Documented deviations`.** A ratified row may allow what looks like a violation.
- **A fresh audit's settings findings**, if there is one.
- **What players asked for** (coverage only):
  `gh issue list --repo <slug> --state open --limit 200 --json number,title,labels` (the slug from the roster
  row's repository URL), and the addon's comments in `../Ka0sAddonsCommonTasks/journal/curseforge/` where that
  checkout exists. Read-only: never comment, label or close. A request to change an element is evidence for
  its priority. Without `gh`, say the sweep was skipped.
- **The vendored library, at the vendored version.** Take the tag from the addon's root `CLAUDE.md` provenance
  line (`Bundles [LibKa0s](…) vX.Y.Z (MIT).`).
  - Read at that tag (`git -C ../LibKa0s show <tag>:docs/api/<Major>/<file>`, never the working tree) the API
    documents of the majors the addon draws through: `Skin` (tokens and owner tokens), `Options` (the composers
    and their rows) and every drawing major it uses (`Widgets`, `Toast`, `Callout`, `Glow`, `Charts`, `Feed`,
    `TooltipBlock`, `WaypointArrow`). They say what a host can already reach.
  - Read the composers' rows from the vendored `libs/LibKa0s/OptionsCompose*.lua`, so a composed row is told
    apart from a host row.
- **The addon's Clients value:** `python3 "<root>/scripts/roster_clients.py" <AddonFolder>` (`<root>` is the
  detector's `root=`). It decides which client profiles the gate runs under. A feature on one client only has
  its gaps on that client only.

**`words` without `coverage`.** The words are checked after the coverage pass, so they see the final set of
rows (options-ui-§35). If no bundle has done a coverage pass, or the newest one still has approved settings not
built, say so and ask (AskUserQuestion) whether to add `coverage` now or go on without it. Recommend adding
it. A setting an old ledger records as built is a row the review expects to find.

### The renderer's rules

Read these out of the vendored Options files, never from memory. The proposal depends on each, and they can
change between library tags:

- **The order of the tabs.** How the renderer partitions rows into tabs. In LibKa0s it is by `group`, in
  declaration order across every row registered for the page, so the TOC load order of the settings files
  decides the first tab.
- **Section headings.** When one is drawn. If it is per contiguous run of one `subgroup`, a subgroup that comes
  back after another draws its heading twice.
- **Rows with no `subgroup`.** Whether such a row draws a heading. If not, that is how a master switch leads a
  tab unheaded.
- **The hooks.** When `afterGroup` and `afterSubgroup` fire, and whether a `skipRender` last row still triggers
  one. A host-drawn widget (a reorder list) moves with its hook.
- **Host tabs.** Where they land in the strip.

### The baseline

Run the addon's gate once, as its `CLAUDE.md` lists it, through `~/.claude/dev-copilot/bin/ka0s-bounded`
(`luacheck` and `lua tests/run.lua`). A `retail+forever` addon runs the suite again under
`KA0S_KIT_CLIENT=forever`; a `forever` addon runs under Forever only. Record the pass and fail counts and the
perf scenarios' results against their ceilings. Output goes to the scratchpad, never into the repo. A red
baseline is reported, and `apply` waits on it.

## LibKa0s mode

A hard-coded visual in `LibKa0s` is hard-coded in every addon (options-ui-§25), and the library's tabs are
measured too (options-ui-§34). The subject is the library's own widgets, HUD pieces, tooltip blocks, toasts,
callouts, glow, charts, windows and options chrome, its host tabs (*Master controls*, *Skin*, *Keybindings*,
*Window*), its composed control groups, the page header and banner, and the navigation rail, all read from
`LibKa0s/` in the working tree. Everywhere else, read "addon" as "library" and "row" as "token, spec field or
composed row". What changes:

- **The controls.** A look is reached through a **library token** in the Skin major (skinning-§4). A size, a
  position or what shows is reached through a **spec field** the host passes, or a **composed row**. The library
  has no settings panel of its own.
- **The reference host.** Composers' rows are resolved as **Ka0s Skin Tester** (`LibKa0sSkinTester`) calls them,
  since it carries the library's tabs with the fewest host rows around them. A composer option another host
  passes that changes the rows drawn is inventoried once more for that host, named in its *Composed by* cell.
- **The register** is the living `docs/fixed-by-design.md`, under the heading and table options-ui-§27 gives it.
- **Defaults keep today in every skin.** A new token's value in each shipped skin is what that skin draws today.
  A new spec field's default is today's literal, so no consumer changes until it passes the field.
- **Consumers.** For each finding, list the consumers that draw the element (`docs/api/CONSUMERS.md`, plus the
  sibling checkouts' call sites), and say whether each needs a host change. Each picks the change up only at its
  next re-vendor. A moved composed row moves in every one of them, so its decision says so.
- **The glossary follows a composed label** the library changes in the same standard release (options-ui-§33).
  Such a fix names the standard change it owes, for the owner to carry there.
- **`apply` follows the library's own rules:** its `CLAUDE.md` gate, the per-file LibStub minor and the
  API-document rules in `docs/releasing.md` (a new surface is a new minor with its own version document, and a
  superseded document is never edited), the members manifest regenerated with the tool the library names,
  `CONSUMERS.md`, and `CHANGELOG.md`. This command never tags. A library release is the owner's ask.

## Step 1 — `review`

Do all of the reading before proposing anything. Work from the code, never from `docs/settings-panel.md`,
`docs/schema.md` or `docs/scope.md` alone: each can lag it.

### 1.1 The inventory

Everything goes in `01_INVENTORY.md` **once**, marked per client. `layout` or `words` alone needs only the row
table; `coverage` needs all three tables, because its marks point at the rows.

**Every settings row**, page by page and tab by tab in draw order, from the schema and row files under
`settings/` and the composers they call. Resolve each label and tooltip through `locales/enUS.lua` to the words
a player reads.

| Page | Tab (`group`) | Section (`subgroup`) | Path | Type | Label | Label chars | Tooltip | Default (AceDB) | min / max / step | solo / skipRender / disabledIf / shownWhen | Composed by | Read by | Surface it changes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

- **Label chars** is the resolved enUS label's length in characters, not bytes, its parenthesis included.
- **Composed by** names the composer for a composed row, so its words are judged as the library's.
- **Read by:** grep the path under `core/`, `modules/` and `settings/`.
- **Surface it changes:** the tooltip, a window, a frame's look, a decision (a verdict, a filter) or a data
  source. **This column is where misfiled rows show up.** A row read by two surfaces belongs to neither surface's
  tab alone.
- **Host tabs and hooks' widgets** are rows too, marked *library* or *host widget*: *Master controls*, *Skin*,
  *Keybindings*, *Window*, the *Profiles* page, and every `opts.tabs`, `afterGroup` and `afterSubgroup` widget.
  Note `beforeClear`, each page's Defaults tooltip, and any page whose builder skips registration when an
  optional library is missing.
- **Library drop-ins:** note where each takes its `page`, `group` and words from.
- **Duplicates:** any control drawn on two pages (a second Keybindings tab is the usual one). Run `git log -S` on
  its helper to find the ruling that put it there. A port carry-over is not a ruling.
- **Location texts:** grep `core/`, `modules/`, `locales/` and `settings/` for ` > ` paths, and for the
  dependent-row tails that name another row (options-ui-§21).
- Count the rows per section and sections per tab, composed rows included, with `shownWhen` rows counted in the
  state that shows the most at once.

**Every element a player sees.** Surfaces first: each window and its tabs and views, each HUD display (bar, icon,
grid, container, text), each tooltip block, each toast, popup, callout and chat line, each nameplate or
other-frame widget, the launcher tooltip. Sources: `docs/module-map.md`, the README's feature list and the render
code. Then every look and size the code sets, over tracked files outside `libs/`, `Libs/`, `tests/` and `docs/`
(LibKa0s: over `LibKa0s/`):

```sh
git ls-files -- ':!libs' ':!Libs' ':!tests' ':!docs' | grep -E '\.lua$' |
  xargs grep -nE 'SetTextColor|SetVertexColor|SetColorTexture|SetGradient|SetBackdrop|SetFont\(|SetFontObject|SetShadow|SetTexture\(|SetStatusBarTexture|SetAtlas'
git ls-files -- ':!libs' ':!Libs' ':!tests' ':!docs' | grep -E '\.lua$' |
  xargs grep -nE 'SetSize\(|SetWidth\(|SetHeight\(|SetPoint\(|SetScale\(|SetAlpha\(|SetSpacing|SetJustify'
```

For each hit, record what it sets and where the value comes from: a **literal**, a **profile read**, a **skin
read** (the facade, a token, a `<key>FromSkin` companion) or a **library spec** default. Read the constants at the
top of each file and the spec tables too: a value set through a local never matches the grep. Group hits that draw
one element. Keep these kinds apart, because options-ui-§25 routes them differently:

- **Look:** color, font face, font flags and shadow, texture, border, background.
- **Size and position:** a frame's width and height, an icon, a bar, a font size, a spacing the player sees as
  part of the display, offsets and anchors, scale, opacity.
- **What shows:** which elements a display draws, which fields a tooltip block, chat line or toast carries, which
  counters a readout lists, the text and its format.
- **Internal geometry of a complex window:** a list's column widths, a tooltip's padding, the spacing inside a
  multi-pane layout, a chart's axis margins. Mark these; options-ui-§25 lets them stay fixed. The window's own
  size, position, scale, opacity and fonts are not geometry.

**Every knob the addon decides by:** each threshold, duration, interval, count limit, trigger condition, filter,
sound and output target (a chat channel, a frame, a toast), with its value today, its unit, and the event or path
that uses it.

```sh
git ls-files -- ':!libs' ':!Libs' ':!tests' ':!docs' | grep -E '\.lua$' |
  xargs grep -nE 'C_Timer\.(After|NewTimer|NewTicker)|ScheduleTimer|ScheduleRepeatingTimer|PlaySound|PlaySoundFile|SendChatMessage|[<>]=? *[0-9]+(\.[0-9]+)?\b|MAX_|LIMIT|THRESHOLD|INTERVAL|DURATION|DELAY'
```

The comparison pattern is noisy on purpose. Read each hit and keep only a value a player could reasonably want
different. A loop bound, an API constant or an index is not a knob.

**The control mark.** Each element and knob carries `file:line`, its value today, its kind, and what reaches it:

| Mark | Meaning |
|---|---|
| `R:<path>` | A settings row at that schema path. |
| `T:<token>` | A skin token (name its `<key>FromSkin` companion where there is one). |
| `L:<major>.<field>` | A library spec field or composed row. |
| `K:<row>` | A `Kit.skinValues` allow-list row with its `why` and `cause` (skinning-§9). The register does not repeat it. |
| `F` | A `## Fixed by design` row whose trigger has not fired. |
| `/:<verb>` | Only a slash option. The proposal adds the row the panel lacks. |
| `—` | **Not covered and not registered.** A gap. |
| `n/a` | Cannot apply, with the reason (a client that lacks the feature, a value the client owns). |

Add `hot` to one read on a **hot path** (an `OnUpdate`, a combat event handler, a tooltip fill, a unit or aura
event, a per-row paint in a scrolling list): its setting owes a cache (options-ui-§29). For a `retail+forever`
addon, a row that exists on one client says so, and a row that differs per client carries both values.

### 1.2 Coverage: what is missing (`SC-n`)

One finding per `—` mark, per `/:` mark and per register row whose trigger fired. Rank each:

| Priority | What it covers |
|---|---|
| **P1 — asked for** | An open issue or CurseForge comment asks for it, or a register row's *Re-open when* trigger has fired. |
| **P2 — what players see and meet** | A main display's look, size, position or opacity; what a display, tooltip block, chat line or toast shows; a threshold, timing, sound or output target met in ordinary play. |
| **P3 — fine knobs** | A fine timing, an internal limit or a rarely changed choice. Proposed for *Advanced* (options-ui-§30) or for the register. |

Walk the inventory against the fetched text and cite each rule:

- **Look goes through the skin** (options-ui-§25). A look literal outside a `K` row becomes a token, never a
  per-addon row that duplicates a token's job. An existing look row with no `<key>FromSkin` companion is a finding
  (options-ui-§16, §17).
- **Size, position and what shows are rows; behavior knobs are settings** (options-ui-§25).
- **The register** (options-ui-§27) exists where it must, has its columns, has no empty *Why* or *Re-open when*,
  holds no `K` literal, and lists no element that no longer exists.
- **The library first** (options-ui-§25). An element the library draws and the addon cannot reach is an upstream
  item, not an addon gap.
- **Anti-pattern #141** binds an addon only from its first ruled bundle that covered coverage. Before that, an
  uncovered element is a coverage item, not a violation. #145 to #147 bind existing rows the same way, from the first
  bundle that covered words with its fixes applied. #142 to #147 bind every row added after v2.138.0 from the start.

For **settings already there**, note anything options-ui-§26 to §30 would catch if the row were new: a value that
waits for a `/reload` without saying so, a hot-path read walked out of `self.db.profile` per call, a setting stored
outside the profile with no scope opening, a number with no range or unit, no smoke row. For a row older than v2.138.0 these are **side findings**,
left alone unless the owner rules them in.

### 1.3 Layout: what is misplaced (`SL-n`)

These are the patterns that lose a player:

- **A tab named for a surface holds rows that change something else.** Price rules for a verdict under "Item
  tooltip", say, or filters for both the tooltip and a window under the tooltip.
- **One decision's inputs are split across pages.** A player asking "why did it say Vendor?" should find every
  input on one page.
- **A name collides with another label:** a "Comparison" page next to a "Comparison tooltips too" checkbox.
- **The same control appears twice,** so the player cannot tell which one is the setting.
- **An overloaded tab,** with too many subjects or several screens of scroll.
- **A dependent row on a different tab from its parent,** with nothing saying where the parent is.
- **A page, tab or section named for a code module,** not for the player's question.

A move found by 1.4's *Orphans and order* or *Density* check is an `SL` finding.

### 1.4 Words: what reads badly (`SR-n`)

Run every check against existing **and proposed** rows. A finding names the page, the tab, the row (label and
schema path), what is wrong, the rule in `filename-§N` form, and the fix. A hit on a composed row is a `LibKa0s`
finding (options-ui-§32), never a host fix.

| Check | What it looks for | Rule |
|---|---|---|
| **Tooltip** | A row with no tooltip, or one that says only what the label says. | options-ui-§32, #146 |
| **Units and range** | A number whose label has no unit, a unit in a form options-ui-§21 forbids (*(in px)*, *(sec)*, *(s)*), a slider with no `min`, `max` or `step`, a step too fine to land on a round value, a range that cannot reach a value a player would want, a sentinel outside the label's parenthesis. The *Window* tab's two composed fade sliders are the recorded exception to the *(s)* rule and are never filed (options-ui-§21, §24). | options-ui-§21, §32 |
| **Default sentence** | A tooltip with no *Default: <value>.* where options-ui-§32 asks for one, or one whose value differs from the AceDB default and the row's own default. A mismatch is a defect for `/dev-copilot:review` as well as a wording finding. | options-ui-§32, #146 |
| **Defaults agree** | A row's schema default that differs from the addon's defaults table (AceDB `defaults`), or a defaults-table key no row reaches. | options-ui-§35, §26 |
| **Tail order** | The fixed tails (*Needs …*, the Multiplied tail, *Applies after a /reload.*) out of options-ui-§32's order, or text after the last tail. | options-ui-§32, §21 |
| **Dependent rows** | A row that does nothing unless another is on, with no `disabledIf` or `shownWhen`, or with one but no *Needs <exact row label>.* tail (and the location when the parent is on another tab or page). A dimmed group describing a value no selector picks. A group hidden by a selector out of sight with no note row naming the choice. A `<key>FromSkin` companion whose tooltip does not name the row it overrides. | options-ui-§21, §22, §32, #146 |
| **Glossary** | A label or tooltip in a form the fetched glossary's *Not* column lists, or a synonym for a concept the table names; a tooltip that departs from the concept's pattern. Build the search from the fetched table, never from memory. A concept the table lacks, named two ways across the collection, is noted for the next standard release. | options-ui-§33, #147 |
| **Names** | A tab or section named for a module, file, table key or stored path, or by a catch-all (*Misc*, *Other*, *Miscellaneous*, *Extra*, *More*, *Settings*, *Options*); a section that repeats its tab's name. | options-ui-§31, §7, #145 |
| **Orphans and order** | A row whose section's name does not describe it; tabs, sections or rows not running from most to least used; the fixed places out of order (*Master controls* first on the General page; *Advanced* last among the addon's own schema-drawn tabs, directly before *Window*, then *Skin* and *Keybindings*). | options-ui-§31, §3, §13, §15, §20, §24, §30 |
| **Density** | Rows per section and sections per tab against options-ui-§34's ceilings (12 and 6 in v2.150.0); a tab below options-ui-§13's two-line floor. Report every count, not only the breaches. A tab over a ceiling is a finding unless a reason is recorded and the owner rules it kept. | options-ui-§34, §13 |
| **Label length** | A row label over options-ui-§35's budget (40 characters in v2.150.0), counted on the resolved enUS string with its parenthesis. A SHOULD finding: the fix is shorter words, with the detail moved into the tooltip. | options-ui-§35, §6 |
| **Words** | Case, *&* for *and*, *+* as a word, a confirmation button with no closing *…* (U+2026), location strings not in the *<Page> > <Tab>[ > <Subsection>]* form, a bare *Test* or a *Preview* that draws nothing. | options-ui-§21 |
| **Complete** | A setting a coverage ledger records as built that no row reaches; a feature no row or host tab reaches; a page with no Defaults route, or a reset worded other than options-ui-§12's. | options-ui-§35, §25, §12 |
| **Live and safe** | A row whose `onChange` does not refresh the page in place, or rebuilds it; a write that can happen in combat where options-ui-§2 forbids it. A taint or error path is a defect for `/dev-copilot:review`; an error a player would only see in the client is a smoke row's result, not a finding here. | options-ui-§11, §2 |

Sort each finding by the fix it needs:

- **wording:** a label, tooltip, tab or section name, unit or tail. Never a migration (options-ui-§21).
- **definition:** a missing `disabledIf` or `shownWhen`, a range, a step, a note row, a default.
- **move:** an `SL` finding.
- **library:** a composed row or a library tab, filed on `LibKa0s`.
- **missing:** an `SC` finding.
- **defect:** a Lua error, a taint, a row that does nothing, for `/dev-copilot:review`.

A note that cites no rule goes under `## Taste notes` and is fixed only if the owner rules it in
(options-ui-§35). Never guess at clipping, wrapping or overlap. The label budget is the one layout proxy, because
it is counted.

### 1.5 The one target panel

Write one panel: today's rows and the proposed settings, arranged, with final words. Then work out the decisions
that lead there.

**Guidelines**

- **Group by what the player is setting up,** not by widget type and not by code module.
- **A surface's tab holds only rows that change that surface.** Rows that change several surfaces get a shared tab
  or section named for what they do, and their tooltips say which surfaces they reach.
- **Gather every input of one decision onto one page,** named for the decision in the player's words.
- **Keep a dependent row on its parent's tab** where possible. Otherwise its tooltip names the parent's location,
  as options-ui-§21 words it.
- **Give a feature its own tab** when it has its own switch and look, and reaches more than one surface.
- **Remove duplicate surfaces** unless a recorded ruling keeps them. Move anything useful the duplicate carried,
  such as an intro line, to the surviving one.
- **A stored setting path never moves for layout or wording.** Only `page`, `group`, `subgroup`, `solo` and
  declaration order change, so stored values and profiles need no migration. If a path truly has to move, that is
  a migration under savedvariables and its own decision for the owner. The one ordinary case is a new setting that
  replaces a stored key.
- **Keep an internal page key when renaming a page title.** The key is plumbing; the title is what the player reads.

**The standards check.** Walk the target panel against each of these in the fetched text, naming each rule and
never restating it:

- the landing page, which is not reorganized;
- the General page: its first tab *Master controls* and the canonical set (#68);
- the *Keybindings* tab's place and its single intro line (#98);
- the *Profiles* page;
- the tab strip: the tab-count ceiling, the minimum tab size, page-wide Defaults and unpersisted tab state (#69);
- section headings: the unheaded master switch and the one-row merge (#71);
- the sub-page count that calls for a load-on-demand options addon, counting *Profiles*;
- labels, units, location strings and dependent rows;
- hidden sections: hidden, not dimmed, for a value no selector picks;
- color swatches' class-color companion, and reorder lists (#75);
- the *Skin* tab (skinning), the test mode switch (preview-mode), default keys (launcher), defaults
  (savedvariables), the case inventory and badge (testing) and doc homes (documentation);
- **placement after the change:** each section's row count and each tab's section count against options-ui-§34.

A change that would deviate is **flagged, never done silently**. The owner either ratifies a row in the addon's
`## Documented deviations` or takes the change upstream to the standard.

**Trade-offs to weigh and state**

- **A row against the register.** Prefer the register for a value almost no player would touch, with a trigger
  that would bring it back.
- **A token against a row.** A look a player changes collection-wide belongs to the skin.
- **One row against several.** One *Size* for a square beats width and height. One scale on a display beats a size
  on each part when the parts scale together.
- **Advanced.** Fine knobs go there first. Moving rows there is how a tab stays under the ceilings.
- **Hot-path cost.** The setting needs its cache and must leave the perf scenarios inside their ceilings. Say which
  scenario covers it.
- **Library first.** When several addons draw the same element through the library, one token or spec field there
  beats a row in each. Say so and file it upstream.
- **Page count against the load-on-demand threshold.** Splitting a big page can cross it. Prefer tabs and sections
  on an existing page.
- **What each Defaults button resets.** It is page-wide, so moving a row moves it into another page's reset. **Never
  put cheap cosmetic rows on a page with costly user data** (per-spec stat weights, imported scales): a player
  resetting colors would lose their weights.
- **Consistency across addons.** A library drop-in shared with a sibling may carry that addon's page name. Renaming
  it here is allowed, but say that the two will now differ.
- **Tabs against sections.** More tabs make each one short, but a long strip is hard to scan. Sections keep related
  rows on one scroll.
- **Test churn.** Suites that pin row order, tab names and row counts move with the layout. Look for a case that
  only ever exercised the first tab.
- **Smoke records.** Signed-off rows keep their sign-off and get updated step paths. The row that describes the
  page's layout is rewritten and owes a new sign-off.

### 1.6 Decisions, not findings

The owner rules **decisions**. Group the findings into decisions `D-1`, `D-2`, … so that every finding the owner
could rule belongs to exactly one. A ruling on a decision is a ruling on each finding it lists.

- **A decision states its consequences.** "Adding *Unit visibility* also gives it its own tab", "moving these rows
  puts them under this page's Defaults". They are not asked again.
- **Where one choice depends on another answer,** the proposal states the condition and the fallback: "if D-3 is
  *fixed*, this tab folds into *Icons*".
- **Its options fit its kind,** your recommendation first:
  - a gap: **build**, **fixed** (a register row) or **later**, with the reason;
  - a move or a new arrangement: **do it**, or **keep** as it is, with the reason;
  - wording and definitions, usually one decision per tab: **fix**, **keep** with the reason, or **file** (a GitHub
    issue for later). The owner may pick single findings out of the group.

Each **build** fills every one of these:

| Field | Holds |
|---|---|
| Element | What it is, in the player's words, and `file:line`. |
| Kind | `token` (look), `row` (size, position, what shows, behavior), `spec` or `composed row` (LibKa0s mode), or `upstream` (the library owns it). |
| Control | A token name (an existing one, a new owner token per skinning-§1, or a library token per skinning-§4), or the widget: checkbox, slider, dropdown, font block, color swatch with its class-color companion, a `Ka0sMedia_*` picker (options-ui-§16, §17, §23), text input. |
| Label and tooltip | In the glossary's words (options-ui-§33), worded per options-ui-§21 and §32, units in the label. |
| Default | **Today's value**, exactly (options-ui-§26): the literal the draw uses now, or for a look already on the skin, the skin's value through a `<key>FromSkin` companion defaulting on. Never an "improved" value. |
| Range and units | `min`, `max`, `step` and the unit for a number; a sentinel in the label's parenthesis; the entries for a dropdown. |
| Scope | `profile` (the default, options-ui-§30); `char` or `global` only with the reason and the tooltip opening the rule names. |
| Placement | page → tab → section in the target panel, or *Advanced*. |
| Hot path | `no`, or `hot` with the cache plan: where the value is resolved once, and the routes that refresh it (options-ui-§29). |
| Apply | `live`, or `reload` with the reason the client reads it only at load. |
| Stored key | `new` (additive, no schema step), or `moves <old path>` (a migration step, savedvariables-§1, with the upgrade test releasing-§2.B10 asks for). |
| Test | The headless case that pins it, with the assertion that goes red without it: the default reproduces today, the bounds hold on `/<slash> set`, the value reaches the draw or decision. |
| Smoke | What to change in game and what should happen. |
| Clients | The clients it applies to. |
| Follow-ups | A test or sim data gap it opens, a consumer that must expose it (LibKa0s mode). |

### 1.7 Write the bundle

`docs/settings/<YYYY-MM-DD>/`. If today's folder belongs to a closed bundle, append `-2`, `-3` and so on. Never edit
a closed bundle.

| File | Holds |
|---|---|
| `01_INVENTORY.md` | A header (the addon and its version, the vendored LibKa0s tag, the standard version fetched, the clients, the bundles it follows), 1.1's tables, the density counts, the renderer's rules as read, and the baseline. The standard goes on a line of its own, `- **Standard:** v<version>`: `prerelease.py holds` reads it back. |
| `02_FINDINGS.md` | `## Coverage now` (the totals per mark and per client), `## Missing (SC)`, `## Misplaced (SL)`, `## Badly worded (SR)` by tab in draw order, `## Upstream items`, `## Side findings`, `## Taste notes`, `## For another part`, `## Carried forward`. |
| `03_PROPOSAL.md` | The target panel, page by page, tab by tab, section by section, marking every row that is new, moved or re-worded, and what stays with the rule that fixes it; the decisions; the standards check; the trade-offs; the mockups; the fixed-by-design draft. |
| `04_PLAN.md` | `Status:`, `Lenses:`, then `## Rulings`, `## Final layout`, `## Claude's calls` and `## Ledger`. |

`04_PLAN.md` opens with these two lines. `Lenses:` names the parts that ran, because the standard starts counting some
anti-patterns at the first bundle that covered them:

```
Status: awaiting rulings
Lenses: coverage, layout, words
```

- **Mockups.** For each tab that gains or loses rows, a text sketch of the tab as it would draw: its rows in order on
  the two-column grid, new and moved ones marked. For a visual knob, the element at its default and at each end of the
  range.
- **The fixed-by-design draft.** One row per gap you recommend *fixed*, in the register's own columns: *Element*,
  *Where*, *Fixed value*, *Why*, *Re-open when*, *Ruled* (`pending`). *Why* names the real reason: complex window
  geometry, a client limit, a value with no player meaning, a value a setting would break. "It looks better this way"
  and "nobody asked" are not reasons. *Re-open when* is something someone could notice.
- **Upstream items** each name the token, spec field or composed row the library needs, and the proposed words.
- **The documentation map.** Register `docs/settings/` once in `docs/ARCHITECTURE.md` → `## Documentation map` as a
  frozen store (documentation-§3), named as a directory, never per bundle. Leave the lines for the three old folders.
- **The prose test reads this folder** until the vendored test kit's skip list names `docs/settings/`
  (`tests/_kit/prose_lists.lua`). Run the suite after writing, and fix the bundle's wording, never the kit.
- **Commit** only with `commit`: the bundle and the map line, on the current branch. Commit again once the rulings are
  recorded.

### 1.8 Show it, and take the rulings

In chat, in this order:

1. **What is wrong now,** in one paragraph with the totals: elements and knobs covered, gaps, misplaced rows, badly
   worded rows, density breaches, per client.
2. **The target panel,** and every row that moves.
3. **The decisions,** P1 first, each in a few lines: its findings with their evidence (`file:line`, value today), the
   proposed control or fix, its consequences, your recommendation. The register draft goes with them.
4. **The standards check** and **the trade-offs,** each with the choice you made and why.
5. **Upstream items, defects, side findings and taste notes.** A side finding or a taste note is changed only if the
   owner says so.

Then ask through AskUserQuestion, a page or surface at a time and at most four questions per call. The owner may rule
a tab, a surface or the whole proposal "as recommended" in one answer. Decide everything else yourself: the widget
within a ruling, exact wording within the glossary, test names. Record those under `## Claude's calls`.

Record each ruling under `## Rulings` as it is given, with the date, and the reason for a *keep* or a *later*. A ruling
the owner recorded earlier, passed on by a run lead, counts. Silence never does.

Once every decision is ruled:

1. **Work the layout out again from the answers,** before any code. Write it to `## Final layout` in `04_PLAN.md`, with
   the counts per section and tab after the change. Use the conditions and fallbacks the proposal stated. If the answers
   lead somewhere the proposal did not, that is a new decision: ask it, do not guess.
2. **Fill `## Ledger`,** one row per item: decision, finding ids, ruling, files, test, smoke row, Status, Commit.
3. **Set `Status: building`.** With nothing to build, register or file, set `Status: closed` instead.
4. Files 01 to 03, the rulings and the final layout are frozen from here. Only the status and the ledger move.

**Then stop.** Do not edit addon code in `review`.

## Step 2 — `apply` (after the rulings)

Runs only from a bundle at `Status: building`. **A finding with no recorded ruling is never fixed.** If the code under a
ruled item has changed since the review, say so and check the item still holds before building it.

**Branch.** Create `feat/<date>-settings`. An existing branch the run was started on for this work takes precedence, and
so does a repo-local plan convention.

**For every item, in this order:** test, change, words, docs, smoke row, gate, ledger row.

- **Test first.** Write the case that pins it, give it a `-- red under:` comment and see it fail before the change
  (testing's sections on characterization and on a test that cannot fail).
- **Docs travel with the change.** The row in `docs/settings-panel.md`'s tree, `docs/schema.md`, the smoke row, and the
  regenerated `docs/test-cases.md` and README badge when case names or counts changed go in the same commit
  (options-ui-§28). The sweep (2.5) only catches leftovers.
- **Gate after each item.** `luacheck` and `lua tests/run.lua` through `~/.claude/dev-copilot/bin/ka0s-bounded`, plus
  whatever else the addon's `CLAUDE.md` lists, under both client profiles for a `retail+forever` addon
  (`KA0S_KIT_CLIENT=forever` for the second) and Forever only for a `forever` addon. It must reach 0 failed and
  0 warnings, with the perf scenarios inside their existing ceilings, before the ledger row is marked done. A wider
  ceiling is a `## Documented deviations` row the owner ratifies, never a quiet edit (options-ui-§29).
- **Keep each file's line endings** (`git check-attr eol <path>`). An edit from a script or `sed` on a CRLF file is the
  usual way a bare LF slips in. Write such a file back with its own terminator, then re-run the line-ending case.
- **Never edit `libs/` or `tests/_kit/`** in an addon. A defect there is an upstream finding.

### 2.1 Moves of existing rows (one commit)

Existing rows only, to their places in `## Final layout`. A tab that only new settings fill arrives with the first of
them.

1. **Rows.** Change only `page`, `group`, `subgroup`, `solo` and declaration order. Declare rows in strip order and keep
   each subgroup's rows contiguous. A page that now holds rows of its own must register even when an optional library is
   missing: do not leave it inside an `if Library then … end`.
2. **Hooks.** Move an `afterGroup` widget to `afterSubgroup` when its anchor moves. Merge hook maps; do not replace one
   with another.
3. **Duplicates.** Remove the duplicate tab and its helper, and move its useful words to the surviving surface.
4. **The words a move breaks.** Add and remove locale keys in the file's own key order (the key is the English text).
   Remove the old tab and heading names. Rewrite every location text that names a moved page or tab. Give each dependent
   row now on another tab its location tail. Rewrite each affected page's Defaults tooltip to list what it resets.
5. **Tests.** Update the row table, the page row counts and the section assertions. Where a case exercised a widget that
   left the first tab, select the new tab first. Add one case pinning each changed page's strip order.

### 2.2 New settings (one commit each)

1. **The test** proves that the default draws or acts exactly as today (options-ui-§26), the bounds hold on a
   `/<slash> set`, and the value reaches the draw or the decision. For a `hot` item, every route refreshes the cache:
   profile switch, copy, *Reset all settings*, page Defaults, `/<slash> set`. For a token, a skin change reaches the
   element.
2. **The setting is complete in the same change** (options-ui-§28):
   - the default in the AceDB defaults and on the row with the same value, recorded in `docs/schema.md`. The literal
     leaves the draw code for the setting's read;
   - the label and tooltip as ruled, ending with the default sentence and the fixed tails, their locale keys in the
     file's own key order;
   - `min`, `max`, `step` and the unit for a number;
   - live apply through the single write seam and the row's `onChange`. A value that cannot apply live carries the reload
     tail and prints it once;
   - a hot-path read cached as planned (options-ui-§29);
   - stored in the profile unless the ruling says otherwise, with the scope opening when it does (options-ui-§30);
   - placed where `## Final layout` says.
3. **Tokens.** Read an existing token where one describes the element. Otherwise declare an owner token per skinning-§1
   with today's value as its default. A library token is an upstream item, built only in LibKa0s mode (skinning-§4, every
   shipped skin given today's value).
4. **Migrations.** A setting that replaces a stored key moves the player's value to the new path in one migration step
   (savedvariables-§1), with a test that upgrades a settings table shaped like the last release's (releasing-§2.B10). A
   setting at a new path with its default needs no step.

### 2.3 The register (one commit)

Write the rows ruled **fixed** into `## Fixed by design` at the end of `docs/settings-panel.md` (LibKa0s:
`docs/fixed-by-design.md`). Create the section and its table if missing. *Ruled* is the date and `settings/<date>`.
Delete a row whose element no longer exists, and a row the owner re-ruled to **build**.

### 2.4 Wording and definitions (one commit per tab)

- **The test** pins the label or tooltip as the locale resolves it (the default sentence, the unit, the tail order, the
  length), the `disabledIf` or `shownWhen` that grays or hides the row in the parent's state, the slider's bounds, or the
  default.
- **The change.** Locale strings in the file's own key order, in every locale that carries the key; schema fields in the
  row's own file. A label change is never a migration and moves no stored path. A location text that names a renamed tab or
  section is updated everywhere it lives: drag-handle tooltips and chat route lines carry them too.
- **Library findings** are never patched under `libs/`. In LibKa0s mode they are fixed in the library.

### 2.5 The sweep (one commit)

Each change above carries its own tests, docs and smoke row. The sweep catches what is left once all of them are in:

- **Location texts** in `core/`, `modules/`, `locales/` and `settings/`, and each page's **Defaults tooltip**, against
  the panel as it now draws.
- **Docs:** `docs/settings-panel.md`'s page → tab → row tree, `docs/schema.md`, the module map, common tasks, scope,
  `docs/ARCHITECTURE.md`, the README's settings and usage lines, `docs/testing.md`'s suite rows, the generated
  `docs/test-cases.md` and the README badge when case names or counts changed, and each touched file's header comment.
  LibKa0s mode: what *LibKa0s mode* lists.
- **Smoke rows** in `docs/smoke-tests.md`, in its own format and ID scheme, with the client column filled and the
  **Results blank**: nobody has run them yet. Each setting, token, move and fix has one. It says which tab to open or
  what to change, and what should happen, including that a new setting's default looks exactly as before. A row whose
  label changed also says to check it reads on one line. Update the step paths in older rows, keep their sign-off, and
  rewrite the row that describes the layout. **The owner runs them. This command never marks one passed.**

### 2.6 Findings ruled *file*

File each as an issue on the addon's repo with `gh issue create --repo <slug>`, labelled `state:untriaged` and the
severity it deserves, its body naming the bundle and the finding id. Record the number in the ledger. Space the calls
out. Without `gh`, list them for the owner.

### 2.7 Finish

Set `Status: closed` once every ledger row is done, filed or handed off. The bundle is frozen from then, and a later pass
is a new bundle. Report:

- what was built, moved, registered and re-worded, and the coverage totals before and after;
- the gate's numbers per client;
- the items ruled *later* and *keep*, with their reasons, and the issues filed;
- the upstream issues to file on `LibKa0s`, the defects for `/dev-copilot:review`, the follow-ups for
  `/dev-copilot:wow-test-sim-mode-data`, the side findings left alone, and anything left `## For another part`;
- the smoke rows owed. Remind the owner that they block the next release until they are passed or ruled
  (releasing-§2.B8), and that a later change adding a tab or moving sections calls for a new review (options-ui-§35).

Commit only with `commit`, one commit per item or group as above, each updating the ledger. Never push or merge without
the owner's word.

## Orchestrated mode

With `orchestrated` in the arguments, `/dev-copilot:wow-pre-release` runs this command as its `settings` step in a
subagent, for the addon at the cwd, with all three parts. Read *Orchestrated mode* in
`<root>/orchestration/CONTRACT.md` and follow it, and return the result block. Running the chain is the owner's ask for
local commits on the work branch, never for a push. What is particular to this command:

- **Never ask.** Saving the questions takes the place of 1.8, and every other AskUserQuestion here has a fixed answer:
  the parts are all three, and an open bundle is followed by a new one, as below.
- **Does the last run still hold?** Ask `prerelease.py holds --step settings`. It holds only when no answer is waiting,
  no commit since the newest inventory changed Lua that the review reads (this step's own work, debug lines, sample
  data, comments and a version bump aside), and the standard's `options-ui` section still reads as it did for it.
- **Answers first.** An answer filed under this step is the owner's ruling on that decision. Record it under
  `## Rulings` in the bundle that asked, work out `## Final layout` from the answers together, and run `apply` on them, on
  the branch the chain chose. Mark each one applied in the commit that builds it. *Yes* is your recommendation as shown.
  *Fixed* is a register row. *No* is *keep*, and *leave* is *later*. A decision with no answer is not built.
- **An answer that leads where the proposal did not** comes back as a new question, `<id>:followup`, and nothing is built
  from a guess. The approved one stays open.
- **Then review again.** Write a new bundle when code changed since the last inventory: start from that inventory, read
  again only what the changed files can affect, and name the bundle it follows. Read everything when there is no
  earlier inventory, or when the standard's section changed. With nothing changed but this step's own work, write no new bundle.
- **Close the bundle before it.** Set `Status: closed` once its answered items are done. Decisions nobody ruled move to
  the new bundle's `## Carried forward`, with the same question ids.
- **Each decision is a question,** saved with `questions add --step settings`: `kind: settings`, so that the answer comes
  back to this step, today's state and the proposed one as before and after, its consequences, a recommendation,
  `changes_files: true` and `blocks_release: false`. Never use `kind: code` here: it would send the answer to the `fixes`
  step.
- **Ids that outlive a run:** `SETTINGS:<kind>:<place>`, never the bundle's `D-n`, which changes from run to run. The kind is
  `gap` (`SETTINGS:gap:<file>:<element>`), `move` (`SETTINGS:move:<page>/<tab>`) or `words`
  (`SETTINGS:words:<page>/<tab>`). Write the id beside its decision in `03_PROPOSAL.md`.
- **Keep the list short.** One question per tab for its wording, one per tab or page for a new arrangement, and one per
  element for a new setting, or per surface when its settings only make sense together. A taste note is never a
  question. Recommend *leave* for a finding no player would notice.
- **What the owner already settled is not asked again:** a *keep*, a *later* whose evidence has not changed, a
  fixed-by-design row, or a finding the newest audit lists. Name the audit row beside it.
- **Do not offer *file*.** No step may write to GitHub. A library finding is `kind: other` with `changes_files: false`;
  a yes means reporting it on `LibKa0s`, which the main session does.
- **A question whose finding is gone** is removed with `questions applied --id <id> --gone`.
- **A red gate** before or after a change returns `failed` with the output.
- **`owner_only`** lists the smoke rows added, each with its `file:line`.

## Split across agents

By hand, a lead may still split this command the way `<root>/orchestration/CONTRACT.md` splits a chain: `review` up to 1.7 in a subagent, 1.8 in the main session, `apply` in
a subagent. A subagent never asks: it returns the decisions as questions. It leaves the ledger rows for 2.6 open, and the
main session files those issues. Nothing starts `apply` before the rulings are recorded in `04_PLAN.md`.

## Pitfalls seen in practice

- **An "improved" default.** A setting added at a rounder or nicer value than the literal it replaced changes every
  player's game on update. The default is today's value, exactly, and the test proves it.
- **A typed copy of the skin's value.** A look that followed the skin, given a typed default equal to what the skin drew
  that day, stops following it. Use the `<key>FromSkin` companion, defaulting on.
- **A per-addon color row** for something every addon draws duplicates a token's job. Route it through the skin.
- **A hot-path read walked per call.** A size read out of `self.db.profile` in an `OnUpdate` passes every functional case
  and costs every frame. Cache it, and test that a profile switch refreshes the cache.
- **Discovery by name misses values.** A literal set through a local constant, or passed in a library constructor's spec,
  never matches a `SetSize(` grep.
- **A setting that silently waits for a reload.** Say so in the tooltip's tail and print it once.
- **A register row with no trigger.** "Fixed" without a way back is an omission with a label.
- **A move folded into a wording commit.** A move shifts the page's Defaults and the tests that pin the layout. Keep the
  two in separate commits, moves first.
- **A subgroup split by another subgroup** draws its heading twice.
- **A page registered only inside `if Library then … end`** disappears with the library, taking its host rows with it.
- **A case that passed only because its widget sat on the first tab.** After the move it has to select the new tab.
- **Old tab and heading names left in the locale.** A case that fails on unused keys catches every one. Remove them in the
  same change.
- **Findings about how a row might look.** A guess at clipping or overlap from the code is not a finding.
- **Patching a composed row in the host.** It drifts from every other addon at the next re-vendor. File it on `LibKa0s`.
- **A fix with no ruling.** Every ledger row traces to a ruling in the same bundle. An "obvious" fix made without one is a
  finding against options-ui-§35.
- **A taste note fixed as a finding.** "Reads better" is not a rule. It waits for the owner.
- **A consequence nobody stated.** If a ruling turns out to add a tab or change a reset the owner was not told about, stop
  and ask. Do not call it implied.
- **Trusting `docs/settings-panel.md`.** It can lag the code.
