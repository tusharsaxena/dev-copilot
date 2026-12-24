---
description: Reorganize a Ka0s addon's settings panel (its pages, tabs and subsections) so players can find things, without breaking the Ka0s WoW Addon Standard. Phase 1 (the default, read-only) inventories every settings row, maps what each row actually changes, diagnoses the confusing parts and proposes a layout with its standards check and trade-offs, written to docs/settings-rework/<YYYY-MM-DD>/. Phase 2 runs only once the owner approves the proposal; it moves rows without moving any schema path, and updates the tests, docs and smoke rows behind the gate. Fetches the living standard (STANDARDS.md, then options-ui and its neighbors) from the standards repo. Commits only when passed `commit`.
argument-hint: [focus page or tab] [execute] [commit]
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, WebFetch, AskUserQuestion]
---

Reorganize the settings panel of the addon at the cwd so a player can find what they want, without
breaking the Ka0s WoW Addon Standard.

The command runs in two phases with a hard stop between them:

1. **Research and propose.** This is the default, and it is read-only on addon code. It inventories every row, maps what each row really changes,
   diagnoses the confusing parts, and writes a proposed layout to a dated bundle. It then shows the proposal and stops.
2. **Execute.** This runs only after the owner approves the proposal (in this conversation, or by passing `execute`
   once a bundle's proposal is approved). It moves rows, keeps every schema path, updates the tests, docs and
   smoke rows, and runs the gate.

**Why the stop matters.** A reorganization is a set of judgment calls about what a player is looking for. The owner
makes those calls, and they make them by reading the proposal. A rework that edits first and explains later turns
every call into a revert.

`$ARGUMENTS` (free text, every part optional):
- **A page or tab name** narrows the research to that part. The standards check still covers the whole panel.
- **`execute`** runs Phase 2 from the newest bundle's approved proposal.
- **`commit`** commits at the end. Without it nothing is staged or committed: Ka0s addon CLAUDE.md files forbid
  committing unasked.

## Keep it apart from its neighbors

| Command | Owns |
|---|---|
| `/dev-copilot:wow-standards-audit` | Grading the panel against the standard. This command reads a fresh audit's settings findings if there is one, but it does not grade. |
| `/dev-copilot:review` | Code defects. A rework does not fix unrelated bugs it notices; it reports them. |
| `/dev-copilot:wow-revendor-libka0s` | Changing what a library drop-in section draws or says. Words a library owns change upstream, never here. |
| `/dev-copilot:wow-new-addon` | A new addon's first panel. |
| `/dev-copilot:wow-settings-coverage` | **Which settings exist**: the gap list of what a player cannot change yet, the settings built from the owner's rulings, and the fixed-by-design register. A rework moves rows and never adds a setting. A coverage run places new rows in existing tabs only; a gap it marks `rework` (a new tab, a moved existing row, a split) comes here. |
| `/dev-copilot:wow-settings-review` | **How the panel reads to a player**, read from the code and never from screenshots: each finding citing a rule, and the wording and definition fixes the owner rules in. A review finding whose fix is a move (an orphan row, a tab past the density ceilings, a tab below the two-line floor) is handed here with its finding id; this command makes the move and never re-words rows the review did not rule on. |

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`** — print exactly this and stop: "`/dev-copilot:wow-settings-rework` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`** with a `kind` other than `addon` — say that this command reorganizes an addon's settings panel and that a `<kind>` repo has none, then stop.
- **`profile=wow`, `kind=addon`** — Continue.

## Step 0 — Fetch the standard

The rules are **living** and they live in the standards repo. Fetch them rather than working from memory, and
**never write their text into the addon**. Cite them as `filename-§N`.

- **`standards/STANDARDS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/standards/STANDARDS.md>

Follow its Sections list and fetch these sections whole: **`options-ui`**, **`skinning`**, **`preview-mode`**,
**`launcher`**, **`savedvariables`**, **`localization`**, **`testing`**, **`documentation`** and **`anti-patterns`**. Hard-code only the
entry point and discover each section file by **following the Sections list**. Never hard-code an individual section
filename.

**Fetch faithfully.** Use
`curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>` via Bash, saving to
the session scratchpad (never the repo), and `Read` the saved file.
- A sibling `../WowAddonStandards` checkout may stand in only if it is clean and its HEAD equals
  `git ls-remote origin master`. A checkout with local commits describes a standard nobody else is held to.
- WebFetch is a last-resort fallback, and its output is lossy.
- **If the standard cannot be resolved, stop.** A layout checked against a remembered standard is worse than no proposal.

Record the version the fetched `STANDARDS.md` names. Every section reference this command writes must exist in the fetched
file; a section number past a file's last section is an error, not a citation.

Also read the addon's own `docs/ARCHITECTURE.md` → `## Documented deviations`. A ratified row may already allow something
that otherwise looks like a violation.

## Phase 1 — Research

Do all of this before proposing anything.

### 1.1 The row inventory

Build one table of **every** settings row, from the schema and row files under `settings/`. Do not work from
`docs/settings-panel.md` alone, because it can lag the code.

| Path | Page | Tab (`group`) | Subsection (`subgroup`) | Type | solo / skipRender / disabledIf / shownWhen | Read by | Surface it changes |
|---|---|---|---|---|---|---|---|

- **Read by:** grep the path under `core/`, `modules/` and `settings/`.
- **Surface it changes:** the tooltip, a window, a frame's look, a decision (a verdict, a filter) or a data source. **This column
  is where misfiled rows show up.** A row read by two surfaces belongs to neither surface's tab alone.
- **Library drop-ins:** the rows a library section supplies, such as a verdict section, an arrow's settings or an Appearance tab.
  Note where each takes its `page`, `group` and words from.
- **Host tabs and hooks:** each page's `opts.tabs`, `afterGroup` and `afterSubgroup` hooks, `beforeClear`, the Defaults tooltip,
  and any page whose builder skips registration when an optional library is missing.
- **Duplicates:** any control drawn on two pages (a second Keybindings tab is the usual one). Run `git log -S` on its helper to
  find the ruling that put it there. A port carry-over is not a ruling.
- **Location strings:** grep `locales/` for ` > ` paths and for the dependent-row tails that name another row
  (`options-ui-§21`).

### 1.2 The renderer's rules, read from the vendored library

Read these out of the addon's vendored Options library (`libs/`), never from memory. The proposal depends on each one, and they
can change between library tags:

- **The order of the tabs.** Find how the tabbed renderer partitions rows into tabs. In LibKa0s it is by `group`, in
  declaration order across every row registered for the page. If so, the TOC load order of the settings files decides the
  first tab.
- **Subsection headings.** Find when a subsection heading is drawn. If it is per contiguous run of one `subgroup`, a subgroup
  that comes back after another draws its heading twice.
- **Rows with no `subgroup`.** Find whether such a row draws a heading. If it does not, that is how a master switch leads a
  tab unheaded.
- **The hooks.** Find when each hook fires (`afterGroup`, `afterSubgroup`), and whether a `skipRender` last row still triggers
  one. A host-drawn widget (a reorder list) moves with its hook.
- **Host tabs.** Find where host tabs land in the strip.

### 1.3 Diagnose

Find the places a player gets lost. These are the patterns that cause it:

- **A tab named for a surface holds rows that change something else.** For example, price rules for a verdict under "Item
  tooltip", or filters for both the tooltip and a window under the tooltip.
- **One decision's inputs are split across pages.** A player asking "why did it say Vendor?" should find every input on one page.
- **A name collides with another label.** For example, a "Comparison" page next to a "Comparison tooltips too" checkbox.
- **The same control appears twice,** so the player cannot tell which one is the setting.
- **An overloaded tab,** with too many subjects or a scroll several screens long.
- **A dependent row on a different tab from its parent,** with nothing saying where the parent is.
- **A page named for a code module** rather than for the player's question.

Write the inventory and the diagnosis to `docs/settings-rework/<YYYY-MM-DD>/01_INVENTORY.md`. If today's folder exists, append
`-2`, `-3` and so on; never edit an earlier bundle.

## Phase 2a — Propose

### Design guidelines

- **Group by what the player is setting up,** not by widget type and not by code module.
- **A surface's tab holds only rows that change that surface.** Rows that change several surfaces get a shared tab or
  subsection named for what they do, and their tooltips say which surfaces they reach.
- **Gather every input of one decision onto one page,** named for the decision in the player's words.
- **Keep a dependent row on its parent's tab** where possible. Otherwise its tooltip names the parent's location, as
  `options-ui-§21` words it.
- **Give a feature its own tab** when it has its own switch and look, and it reaches more than one surface.
- **Remove duplicate surfaces** unless a recorded ruling keeps them. Move anything useful the duplicate carried, such as an
  intro line, to the surviving surface.
- **Keep every schema path.** Move only `page`, `group`, `subgroup`, `solo` and declaration order, so stored values and profiles
  need no migration. A path that truly has to move is a migration under `savedvariables`. That is outside this command:
  raise it with the owner.
- **Keep an internal page key when renaming a page title.** The key is plumbing; the title is what the player reads.

### The standards check

Walk the proposal against each of these in the fetched text. Name each rule as `filename-§N`, never restate it. Cite the
section that actually holds the rule in the version you fetched, because numbering can move.

- **The landing page:** `options-ui`'s landing-page section. It is not reorganized.
- **The General page:** its first tab, *Master controls*, and the canonical set (`options-ui`'s Master-controls section,
  anti-pattern #68).
- **The Keybindings tab:** its place on the General page and its single intro line (`options-ui`'s Keybindings section,
  anti-pattern #98).
- **The Profiles page:** `options-ui`'s profiles section.
- **The tab strip:** tabbed pages, the tab-count ceiling, the minimum tab size, page-wide Defaults and unpersisted tab state
  (`options-ui`'s tabbed-pages section, anti-pattern #69).
- **Subsection headings:** the unheaded master switch and the one-row merge (`options-ui`'s section-headers section,
  anti-pattern #71).
- **The sub-page count** that calls for a load-on-demand options addon (`options-ui`'s lazy-loading section). Count Profiles.
- **Labels:** case, units, location strings and dependent rows (`options-ui`'s label-conventions section).
- **Hidden sections:** hidden, not dimmed, for a value no selector picks (`options-ui`'s hidden-sections section).
- **Color swatches:** the class-color companion (`options-ui`'s class-color section).
- **Ordered lists:** reorder lists (`options-ui`'s reorder section, anti-pattern #75).
- **The Skin tab** (`skinning`), the **test mode switch** (`preview-mode`), **default keys** (`launcher`), **defaults** (`savedvariables`),
  the **case inventory and badge** (`testing`), and **doc homes** (`documentation`).

A proposed change that would deviate is **flagged, never done silently**. The owner either ratifies a row in the addon's
`## Documented deviations` register or takes the change upstream to the standard.

### Trade-offs to weigh and state

- **Page count against the load-on-demand threshold.** Splitting a big page into two reads well, but it can cross the line.
  Prefer tabs and subsections on an existing page.
- **What each Defaults button resets.** A page's Defaults is page-wide, so moving a row moves it into another page's reset.
  **Never put cheap cosmetic rows on a page with costly user data** (per-spec stat weights, imported scales). A player
  resetting colors would lose their weights.
- **Cross-addon consistency.** A library drop-in shared with a sibling addon may carry that addon's page name. Renaming it here
  is allowed, but say that the two addons will now differ.
- **Library-owned words.** A drop-in section's tab and row labels change only upstream. Note the issue to file; never override
  them through the locale table.
- **Tabs against subsections.** More tabs make each one short, but a long strip is hard to scan. Subsections keep related rows on
  one scroll.
- **Test churn.** Suites that pin row order, tab names and page row counts move with the layout. The thing to check is a case that
  only ever exercised the first tab.
- **Smoke records.** Signed-off smoke rows keep their sign-off and get updated step paths. The row that describes the page layout is
  rewritten and owes a new sign-off.

### The proposal

Write it to `docs/settings-rework/<date>/02_PROPOSAL.md`, then show it in chat in this order:

1. **What is confusing now.** Give each point with its evidence: the row, its tab, and the surface it actually changes.
2. **The proposed layout,** page by page, tab by tab, subsection by subsection. Name every row that moves, and mark what stays and
   the rule that fixes it.
3. **Why it stays inside the standard,** walking the check above.
4. **The trade-offs,** each with the choice you made and why.
5. **Side findings:** existing violations noticed along the way. They are reported separately and changed only if the owner says so.
6. **Open decisions,** asked together through AskUserQuestion, each with a recommendation. Decide everything else yourself.

**Then stop.** Do not edit addon code in Phase 1 or 2a.

## Phase 2b — Execute (after approval)

1. **Branch and plan.** Create a branch `feat/<date>-settings-rework` and write `docs/settings-rework/<date>/03_PLAN.md`. It holds the approved layout, the
   owner's answers, Claude's calls, the side findings left alone, and a ledger with one row per step below (Status, Commit). A repo-local plan
   convention takes precedence. The proposal files are frozen from approval on; only the ledger moves.
2. **Rows.** Change only `page`, `group`, `subgroup`, `solo` and declaration order.
   - Declare the rows in strip order, and keep each subgroup's rows contiguous.
   - A page that now holds rows of its own must register even when an optional library is missing. Don't leave it inside an
     `if Library then … end`.
3. **Hooks.** Move an `afterGroup` widget to `afterSubgroup` when its anchor moves. Merge hook maps; don't replace one with another.
4. **Duplicates.** Remove the duplicate tab and its helper, and move its useful words to the surviving surface.
5. **Words.**
   - Add and remove locale keys in the file's own key order (the key is the English text).
   - Rewrite every location string that names a moved page or tab.
   - Give each dependent row now on another tab the location tail.
   - Rewrite each page's Defaults tooltip to list what it resets.
   - Remove the old tab and heading names; an unused-key case catches leftovers.
6. **Tests.**
   - Update the cases that pin the layout: the row table, the page row counts and the subsection assertions.
   - Where a case exercised a widget that moved off the first tab, select the new tab first.
   - Add one case pinning each changed page's strip order, with a `-- red under:` comment.
   - Regenerate the case inventory and the README badge if names or counts changed (`testing`).
7. **Docs.**
   - The settings-panel doc (the page table and every tab), the module map, the testing doc's suite rows, common tasks, scope,
     README and ARCHITECTURE.
   - The header comments of each settings file.
   - The smoke-test doc: rewrite the layout row and update the step paths in the others.
8. **Gate.** Run the addon's full battery as its CLAUDE.md lists it. Run `luacheck` and `lua tests/run.lua` through
   `~/.claude/dev-copilot/bin/ka0s-bounded` where the addon says so. It must reach 0 failed and 0 warnings.
   - Keep each file's line endings. An edit from a script or `sed` on a CRLF file is the usual way a bare LF slips in.
   - **Never edit `libs/` or `tests/_kit/`.** A defect there is an upstream finding.
9. **Finish.** Report what moved, the gate's numbers, the side findings left alone, the upstream issues to file, and the smoke rows owed.
   - Commit only with `commit`, one commit for the rework.
   - Never push or merge without the owner's word.

## Pitfalls seen in practice

- A locale case that fails on **unused** keys catches every old tab and heading name left behind. Remove them in the same change.
- A case that drew a page and checked a host widget passed only while that widget sat on the first tab. After the move it has
  to select the widget's new tab.
- A page registered only inside `if Library then … end` disappears with the library, taking any host rows on it with it.
- A subgroup split by another subgroup draws its heading twice. Keep each subgroup's rows together.
- When editing CRLF files from a script, write them back with the file's own terminator, then re-run the line-ending case.
