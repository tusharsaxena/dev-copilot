---
description: Re-look at a Ka0s addon's test mode (preview) and sim mode data and scenario coverage against everything the addon actually draws, and close the gaps. Phase 1 (the default, read-only on addon code) inventories the test-mode data sets, the unlock preview, the simulator's scenarios and steps, the sample people and the suites, maps them against every player-visible feature, state and edge case (empty, full and overflow, every display mode and rendering option, both clients where dual-client, Retail secret values, combat), checks them against the fetched standard (preview-mode and its neighbors, cited, never copied), and writes the coverage matrix and a prioritized fix list to docs/test-sim/<YYYY-MM-DD>/. Phase 2 runs once the owner approves the fix list, or at once with `release`, which is how wow-pre-release runs it; it adds the data and scenarios with a characterization test first, smoke rows with blank Results and the docs, behind a green gate. Commits only when passed `commit` or `release`.
argument-hint: [focus area] [execute] [release] [commit]
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, WebFetch, AskUserQuestion]
---

Re-look at the test mode and sim mode of the addon at the cwd: the data each one draws, the scenarios
the simulator plays, and how much of what a player can actually see they cover. Then close the gaps,
once the owner has approved which.

The command runs in two phases with a hard stop between them:

1. **Research and propose.** This is the default, and it is read-only on addon code. It inventories
   every test-mode data set, preview, scenario, step, sample person and suite; builds the coverage
   matrix of what the addon draws against what those data sets and scenarios exercise; checks both
   against the standard; and writes the gaps and a prioritized fix list to a dated bundle. It then
   shows the fix list and stops.
2. **Execute.** This runs only after the owner approves the fix list (in this conversation, or by
   passing `execute` once a bundle's fix list is approved; a run lead acting on the owner's recorded
   go-ahead counts). It adds data and scenarios with a characterization test first, writes smoke rows
   with blank Results, updates the docs, and runs the gate.

**Why the stop matters.** Which gaps are worth closing is a judgment about what players need to see
before they meet it live, and some fixes cost real work (a new scenario, a sample state a renderer was
never fed). The owner makes those calls by reading the fix list. A run that edits first turns each
call into a revert. The one run without the stop is `release` (below), where the owner has ruled in advance.

`$ARGUMENTS` (free text, every part optional):
- **A focus area** (a display, a window, a tab, a scenario name, `test`, `sim`, `forever`) narrows the
  matrix to that part. The standards check and the inventory still cover the whole addon, because a
  gap's fix usually lands in shared data.
- **`execute`** runs Phase 2 from the newest bundle's approved fix list.
- **`release`** is how `/dev-copilot:wow-pre-release` runs this command (its `sim` step), and the owner's ruling of
  2026-12-28 is the approval: Phase 1, then Phase 2 at once, with no stop and no question.
  - It takes every P1, P2 and P3 row it can close in the test and sim data, the scenarios, their suites, the
    smoke rows and the docs. It decides each open point by its own recommendation and writes that down in
    `04_PLAN.md`.
  - It leaves for later, with the reason in `03_FIX_LIST.md`, a row that needs a change to what the addon draws or
    stores, to a setting, or to the library. It asks nothing about them and files no issue.
  - It works on the current branch (no new one), commits its fixes and its bundle there without `commit` being
    passed, and never pushes or merges. With nothing to fix it still writes and commits the bundle: files 01 to
    03, with `Nothing to fix.` in the third.
  - A focus area does not go with it: a release looks at the whole addon.
- **`orchestrated`** and **`rulings=<file>`** mean a chain is running this command; see *Orchestrated mode* at the end.
  They are not a focus area.
- **`commit`** commits at the end. Without it (or `release`) nothing is staged or committed: Ka0s addon CLAUDE.md
  files forbid committing unasked.

## Keep it apart from its neighbors

| Command | Owns |
|---|---|
| `/dev-copilot:wow-pre-release` | **When the refresh runs before a release.** Its `sim` step runs this command with `release`, or reuses the newest bundle when nothing has outdated it. |
| `/dev-copilot:wow-automated-tests` (`release=X.Y.Z`) | The **release-time answer**: Current / Refreshed / Deferred / Not applicable, recorded in the release bundle's `ANALYSIS.md` under `## Preview and simulation data` and read from this command's newest bundle. This command is the refresh behind that answer. It never writes `ANALYSIS.md` or a release bundle, and never reads the version or bumps it. In the bundle it wrote, the inventory is the files-reviewed list and the Phase 2 commits are the *Refreshed* commits. |
| `/dev-copilot:wow-automated-tests`, the battery | Recording the four suites. This command runs the gate; it never writes `docs/automated-tests/`. |
| `/dev-copilot:wow-standards-audit` | Grading the addon against the standard. This command reads a fresh audit's preview-mode findings if there is one, and checks only the preview and sim surfaces itself. |
| `/dev-copilot:review` | Code defects. A gap found here that is really a render bug is reported, not fixed under this command. |
| `/dev-copilot:wow-settings` (`layout`) | Where the *Test mode* and *Sim mode* rows sit in the settings panel. This command checks that they exist and drive the one handler; it does not move them. |
| `/dev-copilot:wow-settings` (`coverage`) | Whether an element or knob is a setting at all. A coverage run notes a new *what shows* row, or a size whose extremes test mode cannot draw, as a follow-up here; this command adds the data and scenarios that show those states, and never adds a setting. |
| `/dev-copilot:wow-revendor-libka0s` | What the library draws or answers: the step panel, the strip, the sample people. A gap there is an upstream issue to file, never a local patch. |
| `/dev-copilot:wow-validate-seeds` | Seed id lists. When sample data names game content the addon also seeds, currency is checked against the seed contract, not re-derived. |

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`** — print exactly this and stop: "`/dev-copilot:wow-test-sim-mode-data` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`** with a `kind` other than `addon` — say that this command re-looks at an addon's test mode and simulator data, and that a `<kind>` repo has none to re-look at (LibKa0s's own Sim and strip fixtures are the library's `docs/releasing.md` concern), then stop.
- **`profile=wow`, `kind=addon`** — Continue.

## Step 0 — Fetch the standard

The rules are **living** and they live in the standards repo. Fetch them rather than working from
memory, and **never write their text into the addon**. Cite them as `filename-§N`, or by heading in
words for a section with no numbered subsections.

- **`standards/STANDARDS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/standards/STANDARDS.md>

Follow its Sections list and fetch these sections whole: **`preview-mode`** (the subject: test mode, the
marker and the strip, the in-game simulator, the sample characters, *Kept current at every release*),
and every neighbor it leans on: **`options-ui`** (the Master-controls rows), **`launcher`** (the
right-click entries), **`slash-commands`** (the verbs and the stood-down refusals), **`skinning`** (the
picker entering test mode), **`standalone-windows`** and **`frame-layering`** (where the strip sits, the
chrome band), **`compat`**, **`clients`**, **`client-quirks`** and **`forever-quirks`** (the seam's reach, the
client split, secret values, combat), **`events-frames-taint`** (sends under test and sim),
**`localization`**, **`savedvariables`**, **`library-stack`** (when a re-vendor binds a rule), **`testing`**,
**`automated-tests`**, **`documentation`** and **`anti-patterns`**. Hard-code only the entry point and
discover each section file by **following the Sections list**. Never hard-code an individual section
filename.

**Fetch faithfully.** Use
`curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>` via Bash, saving to
the session scratchpad (never the repo), and `Read` the saved file.
- A sibling `../WowAddonStandards` checkout may stand in only if it is clean and its HEAD equals
  `git ls-remote origin master`. A checkout with local commits describes a standard nobody else is held to.
- WebFetch is a last-resort fallback, and its output is lossy.
- **If the standard cannot be resolved, stop.** A coverage check against a remembered standard is worse
  than none.

Record the version the fetched `STANDARDS.md` names. Every section reference this command writes must
exist in the fetched file; a section number past a file's last section is an error, not a citation.

Also read, before Phase 1:

- **The Sim major's API document, at the addon's vendored version.** Most addons drive sim mode through
  `LibKa0s-Sim-1.0`. Take the tag from the addon's root `CLAUDE.md` provenance line
  (`Bundles [LibKa0s](…) vX.Y.Z (MIT).`) and read the Sim document from the sibling checkout at that
  tag, never its working tree: list `git -C ../LibKa0s ls-tree --name-only <tag> docs/api/Sim/` and read
  the `version-<minors>-docs.md` whose minors match the vendored `libs/LibKa0s/Sim*.lua` LibStub minors
  (`git -C ../LibKa0s show <tag>:docs/api/Sim/<file>`). Without the checkout, fetch the same path from
  raw GitHub at the tag. The parts this command uses are *The host contract (H1–H10)*, *What the library
  enforces, and what it only documents*, the descriptor table and *Sample characters*. Cite them; do not
  copy them.
- **The addon's own `docs/ARCHITECTURE.md` → `## Documented deviations`.** A ratified row may already
  allow something that otherwise looks like a gap.
- **The newest `docs/automated-tests/<run>/ANALYSIS.md` that carries `## Preview and simulation data`,**
  and the newest `docs/test-sim/<date>/` bundle if there is one. The first is the last release's answer;
  the second is the last deep re-look. A gap a previous bundle recorded as Deferred is carried forward
  with its reason, not rediscovered as new.
- **The addon's Clients value:** `python3 "<root>/scripts/roster_clients.py" <AddonFolder>` (`<root>` is
  the detector's `root=`, `<AddonFolder>` the repo's basename). It prints `retail+forever`, `retail`,
  `retail-pending` or `forever`, and decides which client columns the matrix has.

## Phase 1 — Research

Do all of this before proposing anything. Work from the code, never from `docs/scope.md` or
`docs/smoke-tests.md` alone: both can lag it.

### 1.1 What the addon draws

Build the list of **player-visible features and states**, one row each. This is the matrix's row axis,
and it is the part a quick re-look skips.

- **Every surface.** Each window and its tabs and views, each HUD display (bar, icon, grid, container,
  HUD text), each tooltip block the addon adds, each toast, popup, call-out and chat line it prints,
  each nameplate or other-frame widget, the launcher tooltip. Sources: `docs/module-map.md`,
  `docs/scope.md`, the README's feature list, and the render code under `core/` and `modules/`.
- **Every option that changes rendering.** From the settings schema, every row whose value a render
  path reads (grep each path under `core/` and `modules/`): display modes, layouts, orientation, grow
  direction, compact or header-hidden layouts, sort and filter choices, which columns or segments show,
  bar textures, fonts and the skin. Each value that draws differently is its own row; a slider is one
  row with its minimum and maximum as states.
- **Every state each surface can be in.** Walk this list per surface and keep each that applies:
  - **Amount:** empty (the first-run and no-data views, the empty-state text), one item, typical,
    **full** (exactly what fits), **overflow** (more than fits: scrolling, truncation, a "+N more", a
    wrapped row).
  - **Values:** zero, the largest plausible (a huge number, a long duration), negative or missing where
    the code allows it, a long name, a localized or non-ASCII string, an unknown or uncached id (an
    item or spell the client has not loaded).
  - **Variety:** every class, spec or role the display colors or sorts by, every quality or category
    it styles, solo / party / raid sizes, own character against others, cross-realm.
  - **Time:** fresh, aging, stale or expired, a timer at start, mid and end, a cooldown ready.
  - **Mode:** locked and unlocked, minimized, the addon stood down, test mode on, a simulation running,
    every skin the picker offers.
  - **Client:** a feature that exists on one client only (`NS.Compat.ForClient`, `IsRetail`,
    `IsForever`), and a feature that draws differently per client (the identity shape, the realm).
  - **Combat and restriction:** in combat, out of combat, the instance chat lockdown, and every value
    that arrives as a **secret value** in Retail combat (`client-quirks`' secret-values section).
- **Every event-driven feature.** Each thing the addon does because an event fired, in the player's
  words ("a new best is toasted", "a looted item joins History"). These are what a scenario step can
  exercise and a static test mode cannot.

A focus area narrows the rows; it never drops a whole state category from the rows it keeps.

### 1.2 The inventory of test and sim data

Discover by code as well as by name. File names alone miss data: an addon's mock histories may be named
`Mock*`, its samples built inside a renderer. Over tracked files outside `libs/`, `Libs/`, `tests/_kit/`
and `docs/`:

```sh
git ls-files -- ':!libs' ':!Libs' ':!tests/_kit' ':!docs' \
  | grep -iE '(preview|test_?mode|test_?data|sample|placeholder|demo|mock|showcase|fixture|sim)'
git grep -nE 'TestStrip|SetTestMode|ToggleTestMode|isTestMode|testMode|toggleSim|LibKa0s-Sim-1\.0|NewSeam|RunVerb|SampleCrowd|Sim\.Sample|SAMPLE|PLACEHOLDER|PREVIEW|showcase' \
  -- ':!libs' ':!Libs' ':!tests/_kit' ':!docs'
```

Record what was found in these groups, each item with `file:line`:

- **A. Test mode.** Its switch and the one handler every surface drives (the `test` verb, the
  Master-controls *Test mode* row, the launcher entry, the skin picker's eye); what turns it off
  (combat start, its own switch, *Reset all settings*, the stand-down); every surface it fills, and
  **each data set** that fills it: the builder, its size, whether it is deterministic (a seeded PRNG
  against `math.random`), where it lives (a session-only store, never SavedVariables) and the read path
  that switches to it. Note the state words a test verb takes (`/<slash> test race running`) and which
  state each holds.
- **B. The unlock preview.** Where unlocking is the preview (the preview-mode exception), what it draws
  and what re-locking clears.
- **C. The simulator.** The setup file that wraps `NS.Compat` (its TOC slot and LOAD-BEARING comment);
  the descriptor (`refusal`, `gate`, `prepare`, `play`, `deliver`, `stepDelay`, host `verbs`, `stopText`,
  `panel`); the guarded members; the world or fixture `prepare` builds; the drivers; and the **scenario
  table**: one row per scenario with its label, its sizes, its steps (kind, label, the events each
  fires) and the clients it is listed on. A scenario listed on one client only is recorded as such,
  with the gate that hides it.
- **D. One-shot previews and showcases.** A toast's or card's preview button, a skin picker preview, a
  showcase screen, a `debug hold` value, each with what it draws.
- **E. Sample people.** Every named person each data set and scenario draws, and where it comes from:
  `Sim.Sample(client)`, `Sim.SampleCrowd(client, n, seed)`, or a literal in the addon's own code. List
  any `Sample…`/`Mock…` person literal outside `tests/`, any real realm and any real-looking
  `Name-Realm` pair.
- **F. Suites.** Every case that exercises test mode, the preview, the simulator or the sample data
  (`tests/test_*testmode*.lua`, `*preview*`, `*sim*`, `*sample*`, `*showcase*`, `tests/sim_support.lua`,
  and any case that turns either mode on), what each asserts, and whether it would go red if the data
  stopped reaching the renderer (`testing`'s section on a test that cannot fail).
- **G. Smoke rows.** Every `docs/smoke-tests.md` row that runs test mode or the simulator, with its ID,
  client and whether its Results are signed off.
- **H. Docs.** Where the addon documents its test mode and simulator (`docs/scope.md`,
  `docs/slash-dispatch.md`, `docs/debug.md`, the README's usage, `docs/testing.md`).

### 1.3 The coverage matrix

One table per surface (or one for the whole addon when it is small), rows from 1.1, and one column per
data source from 1.2: each test-mode data set or held state, the unlock preview, each scenario, the
suites, the smoke rows. A cell holds **how** the row is covered:

| Mark | Meaning |
|---|---|
| `T` | Test mode draws it (name the data set or held state). |
| `U` | The unlock preview draws it. |
| `S:<scenario>#<step>` | A scenario step drives it through the real engine. |
| `P` | A one-shot preview or showcase draws it. |
| `K:<file>:<case>` | Only a headless case covers it. **The player cannot see it before meeting it live.** |
| `M:<ID>` | A smoke row checks it in game. |
| `—` | **Not covered.** This is a gap. |
| `n/a` | Cannot apply, with the reason in a note (a frameless view, a client that lacks the feature). |

Keep `K` apart from `T`/`S`. A state that only a suite reaches is tested, but a player turning on test
mode to position or judge the display will not see it, and that is the gap this command exists to find.

Under the matrix, list each **event-driven feature with no scenario step**, and for each either the step
that would exercise it or the reason a scenario cannot (preview-mode's *Coverage* count asks for exactly
this "or why not").

### 1.4 The client split

For a `retail+forever` addon, the matrix carries a column pair (Retail, Forever) for every source that
can differ, and for each data set and scenario record:

- **What exists on each client.** A feature gated to one client needs its sample and scenario on that
  client only, and an `n/a` on the other. A feature on both needs coverage on both.
- **What differs.** The identity shape (preview-mode's sample characters, rule 3: `Name-Realm` with a
  spec on Retail, `First Surname` with no realm and a talent tree on Forever), currencies, a warband bank
  that Forever lacks, labels that change per client.
- **Currency of game content per client.** Every item, spell, encounter, instance, currency and affix id
  in the data must exist on the client that draws it, at the patch the TOC `## Interface:` names. Check
  ids against the addon's seed data or its seed contract (`docs/validate-seeds.md`) where it has one, else against that
  client's wago.tools DB2 (`clients`' section on validating seed data against the client's own DB2). An id you cannot check offline becomes a
  smoke row that reads it in game, never an assumed pass.

A `retail` addon has one column per source; a `retail-pending` addon records the Forever column as
pending, not as a gap; a `forever` addon has the Forever column only.

### 1.5 Secret values and combat

Test mode ends when combat starts and refuses during it, and a simulation refuses in combat (preview-mode),
so **neither mode can show a combat-only state**. Record, per surface that renders in combat:

- **Which values arrive secret** on Retail in combat (`client-quirks`' secret-values section) and which
  render path receives them.
- **Whether a headless case drives that path with secrets.** The shared kit's `tests/_kit/secrets.lua`
  (`Kit.secret`, `Kit.installSecretValue`) is the simulator; a case fed plain numbers proves nothing,
  because a plain number satisfies every assertion a secret would fail. The kit's header lists what Lua
  5.1 cannot trap (a boolean test, `==` against a non-table); a path that does either needs an explicit
  assertion.
- **Whether the combat transition itself is covered:** test mode ending on combat start, a simulation
  refusing in combat, a sim that plays a simulated combat edge through the seam (a scenario step whose
  `PlayerInCombat` answer is simulated), and the state each display is left in afterwards.
- **The restriction model**, where the addon has one (instance chat lockdown, a restricted send): which
  scenario or case drives it.

A combat-only state is covered by `K` at best and by `M` in game. Mark it so, not `—`, when a case with
secrets exists; mark it `—` when only plain-number cases exist.

### 1.6 The standards check

Walk the inventory against the fetched text and name each rule as `filename-§N` (or by heading), never
restating it. Cite the section that holds the rule in the version you fetched.

- **preview-mode, the test mode:** the mode's lifetime (session-only, ended by combat, refused in it,
  not cleared by re-locking), the Master-controls row, the launcher entry, the skin picker; the **marker**
  on every display and in every layout that shows placeholder data (a hidden header, a compact or
  minimized layout), the strip's placement under the title bar or on a HUD display's edge, one marker per
  mode (anti-patterns #97 and #118).
- **preview-mode, the simulator:** built on the major where the timing rule says so; Compat routing and
  the seam's `Unwrapped()` assertion; the refusals (stood down, test mode, combat, instance, group);
  nothing sent, no real player acted on, no SavedVariables written; a clean stop; the step panel on
  **every** start route (anti-pattern #126); the three surfaces onto one handler and the Master-controls
  *Sim mode* checkbox (anti-pattern #112). Read the host contract H1–H10 in the Sim document beside it.
- **preview-mode, the sample characters:** rules 1 to 5 for every sample identity, and rule 6, every
  named person from the library (anti-pattern #128), each at the re-vendor or adoption the rule's *When
  it binds* names. Check the provenance tag before grading: before the binding tag a miss is a re-vendor
  item, not a finding.
- **preview-mode, *Kept current at every release*:** run its three counts here in depth. *Coverage* is
  1.3; *currency* is 1.4's id check plus the season content (the season's dungeon list, level and
  item-level ranges); *fidelity* is every data field still read by its renderer, every option a data set
  or step sets still in the schema, every control a step drives still present, every scenario still
  playing to its end headless.
- **Neighbors:** the test and sim verbs' rows and refusals (`slash-commands`), sends under either mode
  (`events-frames-taint`), new labels through the locale table and names never (`localization`), the
  session-only stores (`savedvariables`), the case inventory and badge (`testing`), and where the
  re-look is recorded (`automated-tests`, `documentation`).

A finding against the standard goes in the fix list with its citation. A shape the standard allows only
by a ratified deviation is checked against `## Documented deviations`, never assumed.

### 1.7 The baseline

Run the addon's gate once as its CLAUDE.md lists it, through `~/.claude/dev-copilot/bin/ka0s-bounded`
(`luacheck` and `lua tests/run.lua`), and for a `retail+forever` addon the suite again under
`KA0S_KIT_CLIENT=forever`; a `forever` addon runs under Forever only. Record the pass and fail counts.
Output goes to the scratchpad, never into the repo. A red baseline is reported and Phase 2 waits on it,
because a fix list executed over a red gate cannot show what it changed.

Write 1.1 to 1.5 to `docs/test-sim/<YYYY-MM-DD>/01_INVENTORY.md` (the feature and state list, groups A
to H, the client split, secret values and combat, the baseline) and the matrix with the standards check to
`02_COVERAGE.md`. If today's folder exists, append `-2`, `-3` and so on; never edit an earlier bundle.

## Phase 2a — Propose

### The fix list

Write `docs/test-sim/<date>/03_FIX_LIST.md`. One row per gap, each with a stable ID (`TS-1`, `TS-2`, …),
ranked by priority:

| Priority | What it covers |
|---|---|
| **P1 — wrong or unsafe** | A MUST finding on a preview or sim surface (a missing or layout-hidden marker, a sim that writes SavedVariables or sends, a missing refusal, a start route without the step panel, an addon-owned sample-name list once the rule binds); a **fidelity** break (data feeding a field no renderer reads, a step setting a removed option or driving a vanished control, a scenario that errors or never reaches its end); a **currency** error (an id the client cannot resolve, drawing *Unknown spell* or a blank icon). |
| **P2 — a player-visible gap** | A feature, state, display mode or rendering option the player meets live that neither test mode nor a scenario can show: an empty, full or overflow view; a display mode; a client-only feature on its client; an event-driven feature with no step. |
| **P3 — depth** | Coverage that exists only as `K` where a `T` or `S` is cheap; a combat path tested with plain numbers rather than secrets; a non-deterministic builder; a missing smoke row or doc line for coverage that exists. |

Each row carries: the matrix cell or cells it closes; the fix kind (**data** in a test-mode set, a held
**state** word, a **scenario** or a **step**, a **suite-only** case, a **smoke** row, a **doc** line, or a
**standard** finding); the files it touches; the characterization test that will pin it (named, with the
assertion that goes red without the fix); the smoke row it owes; and the clients it applies to.

Also in the file:

- **Side findings:** render bugs and unrelated defects noticed along the way, reported and left alone.
- **Upstream items:** anything the library owns (the step panel, the strip, `Sim.SAMPLE` and the crowd,
  the kit's secret simulator), each as an issue to file on LibKa0s, never a local patch.
- **Deferred carry-overs:** gaps an earlier bundle or release answer deferred, with their reasons.

### Trade-offs to weigh and state

- **One data set against many states.** A held state word (`/<slash> test <state>`) shows a state on
  demand without crowding the default view. Prefer a state word over a default sample that tries to show
  everything at once.
- **Overflow without noise.** An overflow sample has to overflow at the default size and font, and stay
  readable at the largest; say which size the sample is tuned to.
- **Determinism.** A seeded builder keeps screenshots, smoke rows and cases stable. A data set that draws
  differently on each toggle cannot be signed off.
- **A scenario against a suite case.** A scenario is player-visible and costs steps, labels and a smoke
  row; a case is cheap and invisible. Spend scenarios on event-driven features a player would want to
  watch, and cases on edge paths.
- **Per-client scenarios.** A scenario listed on one client is fine; a scenario that silently errors on
  the other is a P1.
- **Test churn.** Cases that pin a data set's exact rows or a scenario's step count move with it. Say
  which cases change.

### The proposal

Show it in chat in this order:

1. **Coverage now,** in one paragraph and the matrix's totals: rows, covered by `T`/`U`/`S`/`P`, `K` only,
   `—`, `n/a`, per client.
2. **The fix list,** P1 first, each with its evidence (`file:line`, the matrix cell).
3. **The standards check,** each rule cited, compliant or not.
4. **The trade-offs,** each with the choice you made and why.
5. **Side findings and upstream items.**
6. **Open decisions,** asked together through AskUserQuestion, each with a recommendation: typically
   which P2 and P3 rows to take now, a new scenario's name, and a state word's spelling. Decide everything
   else yourself.

**Then stop** (with `release`, go straight on to Phase 2b instead, with nothing asked). Do not edit addon code in Phase 1 or 2a.

## Phase 2b — Execute (after approval, or at once with `release`)

1. **Branch and plan** (with `release`, stay on the current branch). Create a branch `feat/<date>-test-sim` (an existing branch the run was started on
   for this work takes precedence, and so does a repo-local plan convention) and write
   `docs/test-sim/<date>/04_PLAN.md`. It holds the approved fix rows, the owner's answers, Claude's
   calls, the rows left for later with their reasons, and a ledger with one row per approved fix
   (Status, Commit). Files 01 to 03 are frozen from approval on; only the ledger moves.
2. **Test first, per fix.** Before touching data or a scenario, write the characterization case that
   pins the gap: the state drawn from the new data, the step reaching the handler, the client gate, the
   secret-value path. Give it a `-- red under:` comment naming what makes it fail, and see it fail where
   the fix is additive (`testing`'s sections on characterization and on a test that cannot fail). A case
   that passes before the fix lands is not pinning the gap.
3. **Data and scenarios.**
   - Feed new samples through the **same render path** as live data (preview-mode). A sample handed to a
     view's receiver is fine; a sample sent on the bus, or written where a capture can read it, is not.
   - Keep builders deterministic (a seeded PRNG), and keep every store session-only.
   - Every named person comes from `Sim.Sample(client)` or `Sim.SampleCrowd(client, n, seed)` where the
     rule binds; never add a `Sample…`/`Mock…` person literal outside `tests/`.
   - Per client: gate a one-client sample or scenario with the addon's own client check
     (`NS.Compat.ForClient`, `IsRetail`, `IsForever`), and use ids that exist on that client.
   - New scenario and step labels and new state words go through the locale table, in the file's own key
     order; names never do.
   - A new file joins the TOC load list in its proper slot (a sim file after the seam's setup file), and
     the suite's load list follows the TOC (`testing`'s load-list section).
4. **Gate after each fix.** `luacheck` and `lua tests/run.lua` through
   `~/.claude/dev-copilot/bin/ka0s-bounded`, under both client profiles for a `retail+forever` addon
   (`KA0S_KIT_CLIENT=forever` for the second) and Forever only for a `forever` addon. It must reach
   0 failed and 0 warnings before the ledger row is marked done.
   - Keep each file's line endings (`git check-attr eol <path>`). An edit from a script or `sed` on a CRLF
     file is the usual way a bare LF slips in.
   - **Never edit `libs/` or `tests/_kit/`.** A defect there is an upstream finding.
5. **Smoke rows.** Add a row for every in-game check a fix owes, in `docs/smoke-tests.md`'s own format and
   ID scheme, under its test-mode and simulator section, with the client column filled and the
   **Results blank**: nobody has run it yet. A changed signed-off row keeps its sign-off only when its
   steps and expectation are unchanged; otherwise its Results are cleared and it owes a new sign-off.
6. **Docs.**
   - `docs/testing.md`'s suite rows; the generated `docs/test-cases.md` and the README badge, regenerated
     if case names or counts changed (`testing`).
   - Where the addon documents its test mode and simulator (the state words, the scenario list and what
     each plays, the refusals): `docs/scope.md`, `docs/slash-dispatch.md`, `docs/debug.md`, the README's
     usage lines, `docs/module-map.md` for a new file.
   - Register `docs/test-sim/` once in `docs/ARCHITECTURE.md`'s `## Documentation map` as a repo-own
     frozen store, named as a directory, never per bundle (`documentation`'s Documentation-map section).
   - Each touched file's header comment.
7. **Finish.** Report the fixes landed, the gate's numbers per client, the matrix totals before and after,
   the rows left for later, the side findings left alone, the upstream issues to file, and the smoke rows
   owed. Say that the next `/dev-copilot:wow-pre-release` reuses this
   bundle while no later commit changes the addon's code, and runs this command again otherwise.
   - Commit only with `commit` or `release`: one commit per approved fix, each updating the ledger, or one commit for
     the run when the fixes are small and touch the same files. **The commit that updates the `docs/test-sim/`
     bundle comes last**, or carries the last fix: a later run counts changes from the last commit that touched the
     bundle, so a code commit after it makes the bundle look outdated. Never push or merge without the owner's
     word.

## Pitfalls seen in practice

- **Discovery by name misses data.** A combat addon's mock fight history, races and rotations lived in
  `Mock*.lua` files that a name pattern without `mock` never lists. Grep for the switches and builders as
  well as the names.
- **A Retail id on Forever.** A sample spell at a rank or id the Forever client lacks drew *Unknown spell*
  with no icon there while Retail was fine. Check every id per client, and keep the smoke row that reads
  them in game.
- **The marker rides the header.** A meter's test text sat in its header and vanished when the header
  was hidden, while the sample bars stayed. Walk every layout that shows sample data.
- **A sample sent on the bus.** Handing a sample fight to the recorder rather than to the views' receivers
  lets it reach the bests and the saved history. Samples go to renderers only.
- **A start route without the step panel.** `/<slash> sim start <scenario>` played with the panel hidden
  while a bare `/<slash> sim` showed it. Exercise every start route.
- **A one-client scenario that errors on the other.** A Mythic+ key scenario belongs on Retail only;
  listed on both, it fails on Forever. Record each scenario's clients and its gate.
- **Plain numbers in a combat case.** A case fed plain numbers passes code that compares a secret.
  Use the kit's secret simulator for every path that runs in Retail combat.
- **`K` counted as coverage.** A state reached only by a suite case is invisible to the player in test
  mode. Keep it separate in the matrix.
- **A builder on `math.random`.** Each toggle drew a different sample, so screenshots and smoke rows could
  not be compared. Seed it.

## Orchestrated mode

`orchestrated` in the arguments means an orchestrator's chain runs this command in a subagent, for the
addon at the cwd. Read *Orchestrated mode* in `<root>/orchestration/CONTRACT.md` (`<root>` is the
detector's `root=`) and follow it; this section says what it means here. Running the orchestrator is the
owner's ask for local commits on the work branch, never for a push. Without the word, nothing in this
section applies.

The arguments are `release orchestrated rulings=<file>`. `release` already asks nothing and commits its
fixes and its bundle, so only these points change:

- **Does the last run still hold?** Ask `prerelease.py holds --step sim`. It holds only when nothing touched
  `core/`, `modules/`, `settings/`, `defaults/`, `locales/` or the TOC since the newest bundle, **and** the
  standard's `preview-mode` section has not changed since the version that bundle names.
- **A row left for later is also a question.** `release` still writes the reason in `03_FIX_LIST.md`. Save
  the row as well:
  - `id: SIM:<bundle date>:<TS-n>`, taken from the **first** bundle that listed the gap. A gap carried forward
    from an older bundle keeps its old id, and `03_FIX_LIST.md` names that id beside the new row.
  - `kind: code` when the fix changes what the addon draws, stores or offers as a setting. The step that
    applies code changes builds it, so the evidence must point at the row in `03_FIX_LIST.md`.
  - `kind: other` when the fix belongs to the library. Say in the question that a yes means reporting it
    upstream, which the main session does, and that it is never patched here. `changes_files` is false.
  - `kind: sim` for anything else that needs the owner's word. The answer comes back to this step.
- **An open P1 row is `blocks_release: true`**, whatever its kind. P2 and P3 rows are false.
- **When an earlier P1 no longer exists**, say so in `changes`, so that its question can be closed.
- **A red baseline (1.7) or a gate that will not go green** returns `failed` with the output.
- **New smoke rows** have a blank Result and are listed under `owner_only`. You never mark one.
- An addon with no test mode and no simulator still gets its bundle: `preview-mode` says whether it should
  have them. Return `n/a` only when the repo is not an addon.
