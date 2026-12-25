# sync-docs — WoW overlay

Applies on top of `commands/sync-docs.md` when `dev-copilot-profile` reports `profile=wow`. The base spec runs as written except at the hook points below. In a WoW repo the job is: deep-analyze the current state of the WoW addon in the cwd, then rewrite its documentation files — `README.md`, `CLAUDE*.md`, `DEPENDENCIES.md` and `ARCHITECTURE*.md` — so they accurately describe what the code does today, against the Ka0s WoW Addon Standard's fixed doc structure (documentation). That structure binds an addon; for `kind=standards` and `kind=tooling` it does not apply (see *How `kind` changes this overlay*). Step numbers below are the base spec's: Step 1 layout, Step 2 discover the project, Step 3 discover the docs (drift axes and the comment-citation check), Step 4 drift inventory, Step 5 rewrite, Step 6 report.

### How `kind` changes this overlay

- **`kind=addon`** — every section below applies as written. This is the case the rules were written for.
- **`kind=library`** (`LibKa0s`) — the sections apply wherever their subject exists in the repo. A check whose subject is absent — the `LibKa0s` provenance line (the library does not vendor itself), the `## Reporting a bug` section and diagnostics slash forms, a `COMMANDS` table, a `Schema.lua` — is recorded **not applicable**, never *not run*. A Ka0s-owned library is the one place `documentation-§1` permits a root `CHANGELOG.md` (and requires it); it is `/dev-copilot:bump-version`'s to write at release, so this command still does not touch it (see `todo-changelog`).
- **`kind=standards`** (`WowAddonStandards`) and **`kind=tooling`** (this plugin, `dev-copilot`, and the `Ka0sAddonsCommonTasks` workspace) — documentation-and-tooling repos: no Lua, no TOC, nothing shipped to the WoW client. The addon doc structure (`layout-rule`, `architecture-decision`, `claude-decision`, `claude-rewrite`'s stub rule, the `extra` agent-context check), the addon discovery (`discover-project`), slash/COMMANDS parity, schema drift, addon-table API parity and dead exports, the README exceptions in `readme-rewrite` other than the standard badge (unwrapped if the README carries one; a tooling repo is not required to carry one), the `LibKa0s` provenance line and the Lua-specific comment-citation scope and tokens have no subject here: record them **not applicable** and use the base spec's generic versions of those steps instead (its generic doc layout, discovery, parity axes and comment-citation scope over the repo's own scripts and specs). Still applied: root `DEPENDENCIES.md` is mandatory and evidence-based (read for a documentation-and-tooling repo under `documentation-§8`) — `dependencies-decision`, `stale-facts`' `DEPENDENCIES.md` bullet and `dependencies-rewrite`, where an established `documentation-§8` shape that covers runtime, development and release (release tooling may be a row in an explicit "not used here" list) satisfies the three-way split, so keep it rather than adding an empty section; frozen dated bundles (`docs/audits/`, `docs/reviews/`, and the like) are never edited; the declared line ending (`line-endings`; these repos pin LF); the README de-AI pass (`extra`); the version rule and `todo-changelog`.
- **`kind=standards` only: run the standard's own mechanical gate.** When `scripts/check-standard.sh` exists at the repo root, run `bash scripts/check-standard.sh` during discovery (Step 3), before any rewrite, and record its output. Each `FAIL <check>: <detail>` line it prints is drift: add it to the Step 4 inventory and fix it before writing. A non-zero exit means the docs are not in sync, so do not report the run as clean while the script still fails; re-run it after the rewrite and report the final exit code. Its checks (version stamps, Sections links, citations, the anti-pattern range, the `.gitattributes` body, relative links, CR bytes) are the repo's, not this overlay's: read them from the script's header rather than restating them here. The script is the standard repo's on-demand gate and this command is one of its two documented callers; it is never a commit hook. A repo without the script records the gate **not applicable**.

## layout-rule — replaces

Replaces both opening paragraphs of Step 1 (the "decide whether the project needs" lead-in and the source-file count).

Before doing anything else, check the addon's doc layout against the Ka0s WoW Addon Standard's fixed structure (documentation). Do **not** count source files — this layout is fixed; it does **not** vary with addon size.

The **root** ships exactly three docs plus `LICENSE`, and never a fourth: a **full** `README.md`, a **stub** `CLAUDE.md`, and `DEPENDENCIES.md` (documentation-§7). Everything else lives under `docs/`, which carries:

- the canonical trio — `docs/ARCHITECTURE.md`, `docs/testing.md` and `docs/smoke-tests.md`;
- the five **verification-and-record** docs: the generated `docs/test-cases.md`, `docs/performance.md`, `docs/perf-analysis/README.md`, `docs/automated-tests/README.md` and the generated `docs/automated-tests/RESULTS.md`;
- the **six unconditional Tier 1 topic-detail docs**: `docs/scope.md`, `docs/module-map.md`, `docs/schema.md`, `docs/settings-panel.md`, `docs/data-flow.md`, `docs/common-tasks.md`;
- plus whatever **Tier 2** triggers have fired and any **Tier 3** addon-specific docs (documentation-§3).

A standalone `docs/complexity.md` is **retired** (v2.19.0), as are `docs/file-index.md` and `docs/conventions.md` (v2.23.0) — finding one is a pre-adoption finding to report, never a doc to keep in sync. There is **no** `docs/agent-context.md` (documentation-§3; see `extra`).

### Sync `## Documentation map` against the directory, in both directions

`docs/ARCHITECTURE.md`'s tenth mandated section registers every `.md` under `docs/` in exactly one of its four tables — Required, Conditional, **Verification and record** and Addon-specific (documentation-§3). It drifts the way every register does — a doc is added and the row is not, a doc is renamed and the row keeps the old name — and it is the one part of the doc set whose check is purely mechanical, so do it properly:

- every file on disk has a row, and every row resolves to a file;
- each Tier 2 row whose doc is absent carries a *Not applicable* status **and** its trigger;
- the quirks files are registered **per client** (documentation-§3, standard v2.117.0): `docs/midnight-quirks.md` (the Retail catalog) when the addon's roster Clients value includes Retail, `docs/forever-quirks.md` (the Forever catalog) when it includes Forever, each in the Conditional table; the file the value does not call for is a *Not applicable* row whose reason names the Clients value (`Clients is Retail; the Forever catalog is carried only where Clients includes Forever`), like any Tier 2 doc whose trigger has not fired. Read the value with `python3 "<root>/scripts/roster_clients.py" <AddonFolder>`. A required file that is absent, a Forever-only addon still holding `docs/midnight-quirks.md` (a retired name), or a file the value does not call for is **reported and handed to `/dev-copilot:wow-revendor-standards`**, which creates, renames and fills these files; this command neither creates one nor writes inside a `BEGIN VENDORED` / `END VENDORED` block, and it never edits a file's own quirks section;
- the **Verification and record** table carries its six standing rows (`testing.md`, `smoke-tests.md`, `test-cases.md`, `performance.md`, `automated-tests/README.md`, `automated-tests/RESULTS.md`) and nothing else — `perf-analysis/README.md` belongs in Conditional with its trigger, in both of its states, and the hub's own row is optional and never synced in or out;
- the frozen directories (`audits/`, `reviews/`, `automated-tests/`, `perf-analysis/`, `pending/`, `superpowers/`, `investigations/`) are named once each rather than enumerated per run — `perf-analysis/` and `automated-tests/` get **one** row apiece for the store, never a row per dated bundle.

A **missing Tier 1 doc is reported, not stubbed** — that is a compliance finding for `/dev-copilot:wow-standards-audit`, and a placeholder written here would close the finding without answering the question the doc exists to answer.

## architecture-decision — replaces

`ARCHITECTURE.md` belongs under `docs/` as part of the canonical trio. Check whether `docs/ARCHITECTURE.md` exists (or an `ARCHITECTURE.md` in some other location/variant).
- If it already exists in some form, **leave the structure alone — just sync content.**
- If absent, propose creating `docs/ARCHITECTURE.md` with the standard's sections: Overview, Module Map, Settings Schema, Message Bus (named messages with sender/payload/consumers), Slash Commands, Event Subscriptions, Taint Notes, Known Limitations.

The Step 5 ARCHITECTURE rewrite targets `docs/ARCHITECTURE.md` (and variants).

## claude-decision — replaces

### CLAUDE.md decision

The root `CLAUDE.md` is a **stub** — identity, `## Standards compliance (read first)`, a pointer list into `docs/`, and the green gate (documentation-§2). It is the **only** agent brief a Ka0s addon ships (no `AGENTS.md`, no `CLAUDE_*.md` split).
- If it is already in that shape, **leave the structure alone — just sync content.**
- If it is missing, propose creating the stub.
- If it carries a **full** brief inline, flag it: the durable per-addon detail belongs in `docs/ARCHITECTURE.md`, and the rest is scaffolding that does not belong in the repo at all.

The base Confirmation applies: if you propose creating or restructuring either doc (ARCHITECTURE or CLAUDE), ask the user to confirm before scaffolding.

## dependencies-decision — replaces

Root `DEPENDENCIES.md` is **mandatory** (documentation-§7): every piece of software needed to build, run, test or release the addon, split **runtime (in-game) / development / release-and-assets**, with copy-pasteable WSL2 / Ubuntu install commands and a one-line verification per tool. It answers *what to install*; `docs/testing.md` answers *how to verify* — the two point at each other and neither restates the other.

This command is the one that can write it, because it is the one that reads the repo. Every entry **MUST** be **evidence-based** — a `file:line`, a script's `import`, a documented command — and a speculative entry is worse than an omission, because a reader who installs three unnecessary things stops trusting the list and then misses the one that mattered. Build the list from what Step 2 actually found: the TOC's `## Dependencies` / `## OptionalDeps`, the interpreter and version the harness requires (the headless kit uses `setfenv`, which is Lua 5.1-only — state that as a requirement with its reason, never a preference), `luacheck` and its `.luacheckrc`, `lizard` for the bundle's complexity suite, anything the tests shell out to, and anything a script or asset-regeneration step imports. Name each tool's **own** package manager, not the one you reached for last: `luacheck` is a Lua rock (`sudo luarocks install luacheck`), `lizard` is a Python package (`pipx install lizard`). For the Python ones, note the Ubuntu 24.04 trap: `pip install <tool>` fails on PEP 668's `EXTERNALLY-MANAGED` marker, so the instruction that works is `pipx`.

- If it exists, **sync it against the evidence** — a dependency added since it was written, or a tool no longer used, is drift like any other. Report each change with what proved it.
- If it is absent, propose creating it (an undocumented toolchain is anti-pattern #50) and confirm before writing, as with the other scaffolded docs.
- If the repo genuinely has no release/asset tooling, the release section says so plainly. "None" is a **result**; a missing section reads as an omission.

## discover-project — replaces

### Step 2 — Discover the addon

1. Locate the `.toc` file(s) in cwd. Read every one. Extract: addon name, title, version, interface versions (a two-number line is Retail first, then Forever; a lone `16xxx` number is a Forever-only addon's), saved variables, library deps, full file load order.
2. List every `.lua` and `.xml` file the TOC loads. Build a mental map of: core entry point, modules, settings UI, locales, libs (skip `libs/`/`Libs/` content).
3. Read every loaded file (skip libs). Identify:
   - The addon-init pattern (Ace3 `NewAddon`, vanilla frame, etc.)
   - All slash commands registered (and their subcommands — including any `COMMANDS` dispatcher table)
   - All events registered, and which handlers they map to
   - All saved-variable scopes used (profile, char, global, etc.) and the shape of each
   - All modules and their responsibilities
   - All user-visible strings (especially un-localized ones)
   - All public APIs the addon exposes (functions on the addon table, messages it sends)
   - All schema-row paths (if there's a `Schema.lua`) — what settings exist and where they live
   - Any TODO/FIXME/HACK comments and their locations
4. The toolchain evidence for `DEPENDENCIES.md` is what `dependencies-decision` lists (TOC deps, the harness's Lua 5.1 requirement, `luacheck` / `.luacheckrc`, `lizard`, anything the tests shell out to or a script imports).

## doc-discovery — replaces

Replaces Step 3's doc-list paragraph and its generated-docs paragraph. The lead-in that follows them ("For each, read the current contents and build a drift inventory across these axes") still applies.

Find every documentation file: `README.md`, `README.*`, `CLAUDE.md`, `CLAUDE.*.md`, `CLAUDE/*.md`, `DEPENDENCIES.md`, `ARCHITECTURE.md`, `ARCHITECTURE.*.md`, `docs/*.md`, `docs/**/*.md` (the nested **live** ones are `docs/perf-analysis/README.md` and `docs/automated-tests/README.md` / `RESULTS.md`; the `.md` files inside a dated `docs/perf-analysis/<run>/` or `docs/automated-tests/<run>/` bundle are frozen evidence — list the store, not its bundles' contents). List them. `TODO.md` and `CHANGELOG.md` are **not** in the sync set here (see `todo-changelog`).

**Two of them are generated and are not synced by hand:** `docs/test-cases.md` (the inventory the harness emits) and the automated-test record — `docs/automated-tests/RESULTS.md` plus the frozen per-run bundles (`automated-tests-§1`, `automated-tests-§4`). Read both — a count claim elsewhere in the docs must agree with `test-cases.md`, and the newest `RESULTS.md` row dates the record — but never edit their numbers. `test-cases.md` is refreshed by regenerating it; the record is regenerated at **release** by `/dev-copilot:bump-version`. A hand-edited complexity record is worse than an absent one because it reads as measured (anti-pattern #51). If the newest row is older than the last release, that is a **finding** to report, not something to fix here.

## stale-facts — replaces

**Stale facts** — claims in docs that contradict code:
- Numeric counts in prose or headings ("8 macros", "tracks 12 spells", "5 modules") vs. the actual count from Step 2. Flag any mismatch.
- Wrong slash commands, wrong file paths, wrong saved-variable name, wrong Interface number (either slot of a two-number line), a supported-clients claim that disagrees with the roster's Clients value (the README H1's `(<Clients>)` suffix, the `[wow]` badge and the description's closing clients sentence; documentation-§1)
- Wrong/missing dependencies, removed-but-still-listed modules
- **`DEPENDENCIES.md` vs. what the repo actually needs** — a tool the tests or a script now require but the file does not name; a tool named there that nothing in the repo uses any more; an install command that never worked or no longer does (`pip install <tool>` on Ubuntu 24.04; a Lua rock like `luacheck` handed to `pipx`); a stated Lua version that disagrees with what the harness requires. Cite the evidence for each direction.
- Outdated version number anywhere docs mention it
- **A README `## Usage` out of shape** (`documentation-§1` item 5, standard v2.141.0; not applicable in a documentation-and-tooling repo, with the other `readme-rewrite` exceptions). It is drift, listed as a `SHAPE:` line, when the section is one block over about 300 words, has a sub-section over 300 words, runs over 1500 words in all, has a catch-all sub-section name, a task-phrase or numbered heading, or carries a table. Item 5 is the rule and this list only names its checks; read the fetched section for the budgets' targets, the catch-all names and what a feature-name heading is. Count body words, headings excluded, with this, run from the addon root (it strips CRLF, so a client-bound README counts right; the closing configuration pointer lands in the last row):

  ```sh
  awk '{ sub(/\r$/, "") }
  /^## Usage[[:space:]]*$/ { u = 1; s = "(lead, before the first ###)"; order[++n] = s; next }
  /^## / { u = 0 }
  !u { next }
  /^### / { s = ""; for (i = 2; i <= NF; i++) s = s (i > 2 ? " " : "") $i; order[++n] = s; next }
  /^[[:space:]]*\|/ { t++ }
  { w[s] += NF; total += NF }
  END { for (k = 1; k <= n; k++) printf "%5d  %s\n", w[order[k]], order[k]; printf "%5d  total\n", total; if (t) printf "TABLE: %d table line(s)\n", t }' README.md
  ```

  One row per sub-section, the lead first, then the total, then any table lines. The headings themselves are judged by reading them against item 5, not by the script.

## command-parity — replaces

**Slash command parity (COMMANDS ↔ README)**
- If the addon has a `COMMANDS` (or similarly named) dispatcher table:
  - Every entry in the table should appear in the README's slash-command documentation
  - Every slash command the README documents should be in the table
  - Flag both directions
- **The diagnostics dump has exactly two forms** (`debug-logging-§14`, `slash-commands-§2`): a `diagnostics` row in `COMMANDS`, and the `debug` handler routing `debug diagnostics` (through `DebugVerb`, tested before `on`/`off`). Flag either form missing, and flag any other verb, debug word or descriptor `aliases` entry that runs the report (`diag`, `dump` and the like). The README's `## Reporting a bug` section names `/<slash> diagnostics`, so check it names the addon's real slash. Since standard v2.71.0 a run turns debug logging on for the session (the library's `SetEnabled(true)`, LibKa0s v1.64.0) unless the DebugLog descriptor sets `diagnosticsEnablesLogging = false`: `docs/debug.md` must say which, so flag a page that still says the report leaves the flag alone, or an opt-out the page does not state.

## config-drift — replaces

**Schema row drift**
- If the addon has a `Schema.lua`: every setting path docs cite (`db.profile.bar.texture`, etc.) should still exist in the schema. Every schema row that's user-tunable and prominent should be at least mentioned in user-facing docs.

## dependency-drift — replaces

No separate axis in an addon: dependency claims are checked under `stale-facts` (wrong/missing dependencies, and `DEPENDENCIES.md` vs. what the repo actually needs), against the TOC's `## Dependencies` / `## OptionalDeps` and the toolchain evidence from Step 2.

## api-parity — replaces

**Exported API parity**
- Every function exported on the addon table that docs claim exists → verify it's still there
- Every function exported on the addon table that docs DON'T mention → flag if it looks like a public API (not a hyphenated/leading-underscore private name)

## dead-exports — replaces

**Dead exports** (separate finding, often surfaces while building the API parity check)
- Functions on the addon table with **zero callers** in the addon's own `.lua` files (excluding libs). Use `grep -r` to verify. List these as candidates for deletion — don't auto-delete.

## citation-scope — replaces

`luacheck` does not read prose, no test covers a comment, and a header block naming `core/DebugLog.lua` in a repo whose `core/` never held that file survives every green suite indefinitely. The same class shows up as a comment naming a reader that does not read.

**Scope.** The addon's *own* source and config: `.lua`, `.xml`, `.toc`, `.luacheckrc`, `.pkgmeta`. **Exclude `libs/`, `Libs/` and `tests/_kit/`** — those are vendored payloads, byte-identical to their upstream tag, and a comment inside them is upstream's to fix; editing one reddens the repo's vendor-sync gate. Read only **comment** text: Lua `--` lines and `--[[ … ]]` blocks, XML `<!-- … -->`, and `#` lines in `.toc`/`.pkgmeta`. A path or a name inside a string literal, a key or a value is not a citation and is not in scope.

## citation-tokens — replaces

**Extract three kinds of token, and resolve each:**

- **Path-like tokens** — anything shaped `some/dir/File.lua`, `File.xml`, `docs/testing.md`, with an optional `:N` or `:N-M` suffix. Resolve the path relative to the repo root first, then relative to the commenting file's own directory. Report it when **no such file exists**. When the path resolves and carries a line suffix, check the suffix too: report a `:N` (or a range whose end) that is **past the end of the file**. A line number that resolves but now points at unrelated code is *not* mechanically detectable — see the limits.
- **`Symbol.Member` references** — dotted or colon-qualified names such as `KCM.DebugLog.AddLine`, `Core.ApplySkin`, `O.AceGUI`, `Kit.assertSurfaceParity`. Report one that has **no call site**: `grep -rn` the member name across the addon's own `.lua`/`.xml` (same exclusions) and find zero definition and zero call. Resolve against `libs/` and `tests/_kit/` as well when the root is a vendored table — a comment may legitimately name a library member the addon only calls indirectly, and a hit anywhere in the loaded tree clears it.
- **Version citations** — a comment naming a version the tree itself stamps somewhere. Two shapes qualify, and they qualify because each has an authority in the repo to be checked against; that is the whole of what separates them from prose that merely holds a number. **A migration step**, shaped `v6->v9` or `v1→v2` or "bumps the stamp to 2": resolve it against the migration table's own highest `to =` (`grep -n 'to = ' core/Database.lua`, or wherever the runner lives) and report a step naming a version the table does not define. **A bundled-library tag**, shaped `v1.8.3` quoted inside a sentence about what this build vendors: resolve it against the `Bundles [LibKa0s](…) vX.Y.Z (MIT).` provenance line in the root `CLAUDE.md` — the same line `tests/test_vendor_sync.lua` reads, with no fallback — and report a quoted tag the line does not carry. A version with no such authority in the tree is prose, and stays unreported.

## citation-false-positives — replaces

**Keep the false-positive rate near zero, because a noisy check gets ignored and then the real hit rides through with it.** Do not report:

- A root that is a Blizzard global or a live client API — the addon does not define it and is not expected to.
- Prose that merely contains a dot: sentence-ending words, `e.g.`, ellipses, a decimal number, a URL's host, and a version string with **no authority in the tree** — the version-citation rule names the only two shapes that have one, and everything else numeric stays prose. Require a path token to end in a known source/doc extension, and a symbol token to be at least two `[A-Za-z_][A-Za-z0-9_]*` segments with the final segment starting upper-case or matching a name Step 2 actually found on the addon table.
- A member reached only through a vendored library's own dispatch, when a grep of the loaded tree finds it.

## citation-limits — adds

The addon-flavored examples of what the check cannot see: "all four of `PollSpell`'s exits" over a function with two, and a self-referential explanation such as "`O.AceGUI` is reached through `O.AceGUI`". The mechanical half it closes, in an addon, is **a named path that is not there, a named caller that does not call, and a named version the tree does not stamp.**

## citation-boundary — adds

The edit boundary is **identical in shape to `/dev-copilot:wow-revendor-standards`'s, and deliberately so.** The two commands differ only in what they cite: `wow-revendor-standards` corrects references to the **standard**, this one corrects references to **this repo**. If the two ever disagree, that is the bug — bring them back into alignment rather than let one drift wider.

## drift-example — replaces

```
DRIFT INVENTORY

README.md
  STALE: "8 macros" — actual count is 10 (LIST in core/Macros.lua:42)
  STALE: /kcm dispatcher prefix — actual is /cm (core/Slash.lua:18)
  ORPHAN: links to docs/old-spec.md (file deleted in 73a2f1c)
  MISSING: /cm preview subcommand documented nowhere
  SHAPE: ## Usage is one 1250-word block — restructure into ### feature sub-sections
         (documentation-§1 item 5)

CLAUDE.md
  STALE: claims schema lives in Settings.lua — moved to Schema.lua

ARCHITECTURE.md
  MISSING: Castbar module added in 1.6.0, not in the module map

DEAD EXPORTS (candidates for deletion, not auto-removed)
  core/Util.lua:88   addon.ParseColor    (zero callers)
  core/Util.lua:103  addon.PrintLSMList  (zero callers)

COMMENT CITATIONS — comment-only, needs your confirmation before anything is written
  modules/Bar.lua:5      NO SUCH PATH: "core/DebugLog.lua" — core/ holds DebugLogSetup.lua
  modules/Bar.lua:86     NO SUCH PATH: "core/DebugLog.lua" — same block, repeated
  core/CoreSetup.lua:21  NO SUCH PATH: "modules/DebugLog.lua" — modules/ holds Artwork, Canvas,
                         Registry, SunnArt, SunnArtPacks, Unlock
  settings/Slash.lua:111 NO CALL SITE: comment names settings/Panel.lua as a reader of
                         FormatSchemaValue; Panel.lua does not reference it
  core/Util.lua:40       LINE PAST EOF: "docs/testing.md:210" — the file has 96 lines
  core/Database.lua:195  NO SUCH VERSION: comment describes the "v6->v9" migration;
                         the MIGRATIONS table at :19 stops at to = 8
  tests/test_vendor_sync.lua:14  NO SUCH VERSION: header quotes v1.8.3; CLAUDE.md's
                         provenance line carries v1.25.0
```

## readme-rewrite — adds

Six exceptions, where the README's shape itself is wrong and `documentation-§1` says so:

- **A `## Usage` out of shape is restructured into `###` feature sub-sections** (`documentation-§1` item 5; the checks are under `stale-facts`). Choose the sub-sections for this addon from what it does, not from a fixed list, and order and name them as item 5 says: the first-run path first, then features in the order a new player meets them, each heading a feature name in the addon's own terms. Then move the existing content under them:
  - **Keep every player-facing fact.** A slash verb, a setting, a default, a client difference or a caveat that was in Usage before is in Usage after. Add nothing the code does not back.
  - **Move rather than reword.** Most sentences already belong to one feature; carry them across as they are. Rewrite only where a paragraph mixed two features and has to be split, or where a sentence leaned on the paragraph before it.
  - **Then trim to the budgets** item 5 sets, per sub-section and for the whole section, cutting repetition first (a feature described twice, a sentence restating its heading). A sub-section still over budget with nothing left to cut is split in two, never padded out with a catch-all.
  - **Keep the fixed pieces where item 5 puts them**: the `/<slash> skin` sentence in the sub-section about the addon's look, the configuration pointer as the section's last line with no heading of its own. A table becomes prose or, where its rows are genuinely parallel, a short bullet list.
  - **Touch no other section.** The restructure is confined to `## Usage`.

  Then the README's de-AI pass (`extra`) covers the restructured section, as it covers any README edit. This is mechanical with judgement: it changes no fact, so it applies **without confirmation**, and it is one drift item, not one per paragraph, when the base counts items against its confirmation threshold. The judgement it takes is reported instead: the outline goes in the Step 6 report (`report`). `wow-pre-release-check`'s `releasing-§2.B13` runs this same analysis report-only, so a Usage out of shape blocks a release until this command has restructured it.

- **The README MUST NOT carry a bundled-library inventory** (anti-pattern #58). That is `## Libraries`, `## Bundled libraries`, `## Libraries and credits`, `## Credits and libraries`, `## Credits and bundled libraries` — **and** a library roll-call smuggled into the intro paragraph with no heading at all, which is where the rule is most often satisfied in letter and broken in fact. The Ace3 / LibSharedMedia / LibDataBroker / LibDBIcon list, the "everything ships inside the addon, nothing else to install" library prose and the `Bundles [LibKa0s] …` sentence all come out together. Which libraries a build vendors is a **contributor** fact and it already has two homes read by the people it is for — root `DEPENDENCIES.md` (`documentation-§7`) and `docs/ARCHITECTURE.md` (`documentation-§3`) — and a third copy on the player-facing page is the one place no gate has ever looked.
  **What survives is external credit and nothing else.** If the section also carried a third-party artist, a font or a sound pack, keep **only** those lines, as a plain `## Credits` (`documentation-§1` item 12) placed **last**, after `## Version History`. If nothing external remains, delete the section outright — and with it any link, TOC row or cross-reference elsewhere in the README that pointed at the deleted heading, since a live link to a heading you removed is the same failure one step removed. Removing content is the one case where you may drop a section the user wrote; say plainly in the report what came out and what (if anything) was kept. **Icon-set credits are external credit and stay**: a `## Credits` line for a `LibKa0s` icon set (Game-icons, or an MIT set the `LibKa0s icons:` line ships) is kept. Check the credits against the sets the declaration ships, and report a set credited but not shipped, or shipped but uncredited, as drift (`documentation-§1` item 12).
- **The standard badge is not a link** (`documentation-§1`). If you find `[![Standard](https://img.shields.io/badge/Ka0s-WoW_Addon_Standard-yellow)](https://github.com/tusharsaxena/WowAddonStandards)`, strip the wrapper and leave the bare `![Standard](…)`. Never add the wrapper back.
- **The `LibKa0s` provenance line belongs in the root `CLAUDE.md`**, not here — see `claude-rewrite`.
- **The README carries no numbered list** (`documentation-§1`'s CurseForge rendering rules, standard v2.72.0): CurseForge's description page does not render one. Turn every `1.`, `2.` … list into `- ` bullets and change the markers only: no item is reordered, merged, split or reworded, unless it cites another by number ("step 2"), which then names it in words. Numbered lists in `docs/` are fine; this binds the README alone.
- **`## Reporting a bug` is a MUST with fixed text** (`documentation-§1` item 9, between `## Troubleshooting` and `## Issues and feature requests`). If it is missing, add it: this is the one section you create rather than preserve, because every addon ships the diagnostics dump (`debug-logging-§14`). If it is present, bring its body back to the standard's text **verbatim apart from the slash**, which is the addon's real one, as three `- ` bullets (a numbered form is the pre-v2.72.0 shape and comes back to bullets): `debug on` and reproduce, `diagnostics`, then open the window with `debug`, press **Copy** and include the entire output with the bug report, followed by the one closing line about a single copy carrying both. It names **no destination** and carries **no** GitHub or issues link; if a README says "paste it into a GitHub issue" or links the tracker there, that wording comes out. Don't reword the fixed text to match the README's voice. A Troubleshooting row that tells players to paste logs some other way points at this section instead.

## claude-rewrite — replaces

- **CLAUDE.md** (root **stub**): project context for future Claude sessions, and the only agent brief in the repo. Update against your Step 2 map. Keep it short — it loads into every session's context — and keep the detail in `docs/ARCHITECTURE.md`. There is no `docs/agent-context.md`; see `extra`.
  - **If the addon vendors `LibKa0s`, this file carries the provenance line** — `Bundles [LibKa0s](https://github.com/tusharsaxena/LibKa0s) vX.Y.Z (MIT).` (`documentation-§2`). It moved here from `README.md` at LibKa0s v1.8.1 / test-kit revision 9, and the consumer-side vendored-payload gate (`tests/test_vendor_sync.lua`, `testing-§11`) reads it from `CLAUDE.md` with **no fallback**, so a line left in the README reads to the gate as no line at all. If you find it only in the README, **move** it — same commit, same version string, no second copy — and do not restate the tag from memory or from the sibling `LibKa0s` checkout's HEAD: carry across whatever version the README's line named, and if it names none, report the gap rather than inventing a tag. A **missing** line is a gate failure, not a skip, so say so loudly. **The `LibKa0s icons:` line sits directly under the provenance line, as its next non-blank line, and moves with it.** Never insert prose between the two, and never join the provenance line to a following sentence: `tests/test_vendor_sync.lua` reads only the next non-blank line, so either edit turns the gate red. Never edit the declaration's names either; `wow-revendor-libka0s` owns them.

## dependencies-rewrite — adds

`DEPENDENCIES.md` always exists in a Ka0s repo (or has been proposed per `dependencies-decision`). Keep the **runtime / development / release-and-assets** split and each entry's install command plus its verification line.

## todo-changelog — replaces

Replaces only Step 5's `TODO.md` and `CHANGELOG.md` bullets. The paragraphs after them (applying confirmed comment corrections, `Edit` vs `Write`) still apply.

Do **not** touch `TODO.md` or `CHANGELOG.md`. In an addon, `documentation-§1` forbids a root `CHANGELOG.md` — the release history lives in the README's `## Version History`, which `/dev-copilot:bump-version` rolls; in a Ka0s-owned library repo `CHANGELOG.md` is required and is likewise `/dev-copilot:bump-version`'s to write. Pending work is tracked in the repo's GitHub issue store (`/dev-copilot:issue-audit`), not a `TODO.md`.

## line-endings — adds

The declared ending is CRLF in a client-bound repo, LF in one that ships nothing to the WoW client (`line-endings-§2`). Do **not** simply mirror what the file happens to carry: a file whose endings disagree with the declaration is a **straggler**, and preserving it faithfully propagates the defect. The plugin's line-ending hook normalizes to whatever the repo declares, in either direction, but writing the right ending the first time keeps diffs clean. Where nothing is declared, preserve what is there.

## extra — adds

### In Step 1, after `dependencies-decision` and before Confirmation: CRITICAL — `docs/agent-context.md` MUST NOT exist

**If the addon has a `docs/agent-context.md`, that is a compliance failure, not a doc to sync** (documentation-§3, anti-pattern #49). It is `NEW_ADDON_CONTEXT.md` — the **scaffolding pack** — which is fetched at runtime and never stored. Every question it answers is answered the moment the addon exists, and because it is loaded as *working context* a stale copy gets **followed**: a pack still showing how to hand-write a debug console, a dispatcher or a harness will get one hand-written in an addon that replaced all three with `LibKa0s` (#47). No gate can see it — no test covers a doc, lint does not read prose.

Do **not** sync its content. Instead:
1. Read it and identify anything genuinely **addon-specific** that accumulated in it — real invariants, real module structure, real hard rules for *this* addon.
2. Move that content to its proper home: structure and invariants → `docs/ARCHITECTURE.md`; hard rules → the root `CLAUDE.md` stub.
3. **Delete the file.** The pack's own generic content — kickstart walkthrough, starter tree, starter snippets, definition-of-done — is deleted outright, never migrated.
4. Fix every reference to it: the `CLAUDE.md` pointer list, `docs/*.md`, and any Claude memory file that names it.

Report the deletion and what was migrated. This one does **not** wait for confirmation — the standard forbids the file.

### At the end of Step 5, before Step 6: the de-AI pass on the README (MUST)

`documentation-§1` MUSTs a **de-AI writing pass** on every `README.md` edit (anti-pattern #77): run the `/humanize` skill, or audit against a published AI-writing pattern catalog, and fix what it finds **before** the change is committed.

It binds the README and nothing else. `docs/`, `CLAUDE.md`, `DEPENDENCIES.md` and code comments are contributor surfaces and are deliberately exempt — do not run it over them, and do not "improve the voice" of a comment. Apply it to **what this command changed**, not to the whole file: a README already through the pass is not re-audited section by section on every later edit.

What the pass looks for, so it is not a vibe check: uniform paragraph and sentence length (the strongest signal, ahead of vocabulary), `**Bold lead.**` openers on every bullet, see-saw pairs, the same rhetorical move repeated across sections, rhetorical-question openers, rule-of-three padding, em-dash overuse, and the AI vocabulary set (delve, leverage, robust, seamless, testament to, showcase, foster). Removal is half of it — prose with every tell stripped and no voice put back reads as a press release, which is its own tell.

This command is the single largest rewriter of README prose in the plugin, so the pass is not optional here and it is not "if time allows": a sync that rewrites six sections and skips the audit ships six sections of machine-shaped prose to the one page players read. State in the Step 6 report that the pass ran and what it changed.

## report — adds

Add, right after "Files updated":
- **The README de-AI pass** — that it ran, and what it changed. If `README.md` was not touched this run, say so; skipping the pass because nothing changed is correct, skipping it silently is not
- **The `## Usage` outline**, when this run restructured it: the sub-section names in order, each with its word count from the `stale-facts` script, the total, and any fact that moved to a different sub-section from the one a reader would guess. If Usage already conformed, say so with the script's total

Also report any `docs/agent-context.md` deletion and what was migrated, and any bundled-library section removed from the README and what (if anything) was kept as `## Credits`.

## hard-rules — adds

- **Don't invent features — one exemption.** The README's **bundled-library inventory** is not covered by "ask before deleting": `documentation-§1` states its removal as a MUST NOT, so it comes out without asking (keeping any genuinely external credit as `## Credits`) — see `readme-rewrite`.
- **Don't bump the version** — in an addon that means: do NOT change `## Version:` in the TOC, the `VERSION` constant in code, or the README badge URL.
- **Documentation only** — this command does not otherwise edit `.lua`, `.xml`, `.toc`, `.luacheckrc` or `.pkgmeta`. `/dev-copilot:wow-revendor-standards` carries the same boundary for standards citations; the two are written to match, and if they ever disagree, that is the bug.
- **Never edit `libs/`, `Libs/` or `tests/_kit/`.** They are vendored payloads and must stay byte-identical to their upstream tag — a comment defect in there is fixed upstream and re-vendored, never patched in place.
- **Don't hand-edit a generated doc.** The automated-test record and `docs/test-cases.md` are produced by tools, not written. Report staleness; never edit the numbers, and never run `lizard` here — the complexity report's checkpoint is **release**, and it MUST NOT gate a commit (`performance-§10`).
- **Never edit a frozen dated bundle** (`docs/audits/`, `docs/reviews/`, `docs/automated-tests/<run>/`, `docs/perf-analysis/<run>/`).

## out-of-scope — replaces

**Files out of scope:** don't touch `LICENSE`, `CHANGELOG.md`, `TODO.md`, or any file that isn't a project doc (apart from the confirmed comment-only corrections, and the `docs/agent-context.md` deletion in `extra`).
