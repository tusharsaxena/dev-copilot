---
description: Create the files of a new Ka0s WoW addon, born compliant with the Ka0s WoW Addon Standard. Fetches the NEW_ADDON.md playbook + the standards context pack from the WowAddonStandards repo at runtime and follows them to the letter — Ace3 skeleton, the modular layout, MIT, the root doc set (README.md, the CLAUDE.md stub, DEPENDENCIES.md), the canonical docs/ trio (ARCHITECTURE.md, testing.md, smoke-tests.md), starters and tests. The README check, the first test bundle and the audit are the later steps of /dev-copilot:wow-new-addon, which runs this command first. `roster <Name>` adds the addon's row to the standard's roster on a branch. Runs git init and commits only when given `git`; never pushes.
argument-hint: <AddonName> [clients=<value>] [<retail> <forever>] [git] [one-line description] | roster <AddonName> [clients=<value>]
allowed-tools: [Read, Glob, Grep, Bash, Edit, Write, WebFetch]
---

Create the files of a new WoW addon in the current working directory, **born compliant** with the Ka0s WoW Addon Standard. You do not carry the scaffolding rules yourself — the canonical rules and the new-addon procedure live in the `WowAddonStandards` repo and evolve there. Fetch the current playbook and context pack, then **follow them to the letter**.

This is one task: the files. `/dev-copilot:wow-new-addon` runs it as the first step of its chain and then checks the README, records the first test bundle, audits the addon and adds the roster row. Run by hand, this command stops after the files and prints which of those are left.

## Arguments

The arguments are `$ARGUMENTS`. Read them in this order:

- `roster <AddonName>` first: do only "Roster mode" at the end of this file.
- `<AddonName>`: the new folder's name.
- `clients=<value>`: `retail+forever` (dual-client, the default), `retail` or `forever`.
- `<retail> <forever>`: the two Interface numbers. `none` for a slot the clients do not use, `unsure` for one nobody confirmed.
- `git`, directly after those: the owner's yes to `git init` and local commits. Without it, do neither.
- Everything left is the one-line description. The word `orchestrated` and a `rulings=` value are never part of it.

**CRITICAL — the context pack is never stored in the addon.** You fetch `NEW_ADDON_CONTEXT.md` to a scratch path and build from it. Creating `docs/agent-context.md` — under that name or any other — is a compliance failure (`documentation-§3`, anti-pattern #49). The addon's `docs/` holds the canonical trio `ARCHITECTURE.md`, `testing.md` and `smoke-tests.md`, the five **verification-and-record** docs — the generated `test-cases.md`, `performance.md`, `perf-analysis/README.md`, `automated-tests/README.md` and the generated `automated-tests/RESULTS.md` — and the **six unconditional Tier 1 topic-detail docs** `scope.md`, `module-map.md`, `schema.md`, `settings-panel.md`, `data-flow.md`, `common-tasks.md`, plus whatever Tier 2 triggers have fired and any Tier 3 docs the addon needs (`documentation-§3`); the root `CLAUDE.md` stub is the repo's only agent brief.

## Before anything — check where the addon will be born

This command creates a new repository, so there is no repo to classify yet and it **never refuses**. Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`) on the cwd only as a guard: if it reports a `repo=` (a git checkout) that is not the cwd's parent collection folder — i.e. the new addon would be nested **inside** another repository — warn the user and ask before scaffolding. Otherwise continue. Orchestrated, the chain has already asked, so continue.

## `.gitattributes` — the first file, before anything else

**Write the root `.gitattributes` before you write any other file in the new repo** (`line-endings`,
and step 0 of the fetched `NEW_ADDON.md`). Take the **client-bound** body verbatim from the fetched
`line-endings-§5` — or the context pack's `### .gitattributes` starter snippet, which is the same text
— rather than composing one: the `* text=auto eol=crlf` pin, the `*.sh text eol=lf` carve-out, and the
`binary` markings. A new addon is always the client-bound kind.

It goes first because it is the one file whose cost grows with everything already committed.
Retrofitted later it needs `git add --renormalize .` plus a whole-tree re-checkout, and that diff
touches every line of every straggler — the sort of diff that gets approved rather than read. Written
first, every commit after it is correct by construction. **Do not stop at the `*.sh` line**: a
`.gitattributes` holding the carve-out with no pin above it is explicitly not compliance
(`line-endings-§1`), and it is how one repo in this collection reached 111 of 185 tracked text files
disagreeing with the collection's intent while looking handled in review. Add `- .gitattributes` to
`.pkgmeta`'s `ignore:` block — it is dev-only (`packaging`).

## Automated test records — scaffold them with the addon

A new addon is born having adopted `automated-tests`. Before the first commit:

1. Vendor `tests/_kit/` whole-folder from the `LibKa0s` release the **root `CLAUDE.md`** provenance
   line names — `Bundles [LibKa0s](https://github.com/tusharsaxena/LibKa0s) vX.Y.Z (MIT).`, in
   `CLAUDE.md` and **not** `README.md` since LibKa0s v1.8.1 / test-kit revision 9, with no fallback —
   it now carries `run-automated-tests.sh` — then set its executable bit **in the git index**, not
   just in the working tree:

   ```sh
   chmod +x tests/_kit/run-automated-tests.sh
   git update-index --chmod=+x tests/_kit/run-automated-tests.sh
   git ls-files -s tests/_kit/run-automated-tests.sh   # MUST print mode 100755
   ```

   `chmod` alone is not enough and in this collection does nothing at all: every repo sits on a WSL
   **DrvFs** mount that reports every file as `rwxrwxrwx`, so the bit always looks set, and every repo
   has **`core.fileMode=false`**, so git ignores the working tree's mode even when it does change. The
   mode that survives a clone is the one git recorded, so `git ls-files -s` reporting `100755` — not
   `100644` — is the only check worth making (`automated-tests-§2`).
2. Confirm the `.gitattributes` you wrote as the repo's **first** file (above) carries
   **`*.sh text eol=lf`**. Do not "add a line to `.gitattributes`" as if the file appeared from
   nowhere — the whole file is a first-commit artifact, and the carve-out is one clause of it.
   `line-endings-§3` requires that line **unconditionally, in both repo kinds**, so do not justify it
   with a collection-wide "everything else here is CRLF" — that is false of the repos which ship
   nothing to the client. What is true and sufficient: a shebang followed by CRLF makes the kernel
   look for an interpreter literally named `bash\r`, and the vendored runner is then broken on every
   checkout. Take the wording from the fetched section, not from this summary.
3. **Wire the kit's two own suites into `tests/run.lua`.** Vendoring lands them; it does not turn
   them on, and `Kit.assertSuiteInventory` scans `tests/_kit/` as well as `tests/`, so a scaffold
   that skips this is born **red** naming the entries to add. That is the intended failure: a gate
   that arrives silently and runs nothing is worse than no gate.

   ```lua
   Kit.run{ dir = "tests/", suites = {
     "test_schema", ...,
     { name = "test_eol",   dir = "tests/_kit/" },   -- line-endings-§7
     { name = "test_prose", dir = "tests/_kit/" },   -- localization-§5, kit revision 24+
   } }
   ```

   `test_prose` is the US-English gate. **Do not hand-write one** — `localization-§5` makes the
   kit's copy the SHOULD precisely because a hand-written copy in every addon is one more chance per addon to carry a
   subset, and a subset is a gate whose green means nothing. A new addon has no legacy copy to keep,
   so it takes the kit's and writes none of its own.

   A new addon normally needs **no** `tests/prose_waivers.lua`. Write one only when a scanned file
   legitimately holds a British spelling that is not the addon's English to correct — a library's
   field name, a Blizzard token matched verbatim, a generated dump of the client's own strings — and
   then per **file** and per **word**, with the reason beside it, never per file alone. The three
   MUSTs governing a waiver are in `localization-§5`; take them from the fetched section.

4. Create `docs/automated-tests/README.md` (what it is, how to run it, which suites gate) — and write
   its "what gates, and what only records" section, plus `docs/testing.md`'s gate table, so each states
   **both checkpoints**: `lint` and `tests` gate the **commit**, `perf` and `complexity` never fail a
   **run** and never gate a commit, and the **release** (the tag) is gated on all four suites plus zero
   functions above CCN 15, evaluated by `/dev-copilot:wow-automated-tests release=X.Y.Z` from the run's `manifest.json`. Take
   the wording from the fetched `automated-tests-§3` — including its release-gate subsection — not from
   this summary and not from the context pack's one-line version. A gate sentence that names no
   checkpoint is the drift `/dev-copilot:wow-revendor-standards` sweep 3f exists to clean up; a new addon
   should not be born needing it.

The first bundle, and the `RESULTS.md` it creates, are the next step's: `/dev-copilot:wow-automated-tests`. Do not
run the runner here and do not write `RESULTS.md` by hand.

`docs/complexity.md` is **retired** (standard v2.19.0) — do not scaffold one. Neither is
`docs/file-index.md` or `docs/conventions.md` (retired v2.23.0).

## Scaffold the full `docs/` tier model (documentation-§3)

**All six Tier 1 docs are unconditional and ship at v0.1.0**, under exactly these names:
`scope.md`, `module-map.md`, `schema.md`, `settings-panel.md`, `data-flow.md`, `common-tasks.md`.
Write each one **short** rather than deferring it — the tier model's value is that the same question
has the same filename in every repo, and a slot left "for when there's more to say" is a slot the
next agent fills with a name of its own. That is precisely how the collection ended up with five
filenames for the core pipeline and three for the SavedVariables shape.

**The quirks files are born with the addon, one per client its Clients value names**
(documentation-§3 Tier 2; client-quirks and the Forever catalog section, standard v2.117.0). The
Clients value is the one roster mode writes into the roster: dual-client (`Retail · Forever`, the
default) ships `docs/midnight-quirks.md` **and** `docs/forever-quirks.md`, Retail-only ships
`docs/midnight-quirks.md`, and Forever-only ships `docs/forever-quirks.md` and no
`midnight-quirks.md`. Each file is the shape `/dev-copilot:wow-revendor-standards` Step 3d writes:
its own client's catalog, fetched through the `STANDARDS.md` Sections list, copied whole between
that command's `BEGIN VENDORED` and `END VENDORED` markers and stamped with the fetched standard's
version (the Retail catalog under the `quirks catalog` marker, the Forever catalog under the
`forever quirks catalog` marker), then an empty `## <AddonName>-specific quirks` section. Read the
marker spelling from that spec rather than from memory. A fetched standard with no Forever catalog
(older than v2.117.0) means the addon is born with `docs/midnight-quirks.md` alone and the
Forever file is owed at its first revendor; say so in the closing summary.

Then evaluate each remaining **Tier 2** trigger against the code you just generated — count
`NS.COMMANDS`, count distinct messages, read `core/Compat.lua` — and either ship the doc or record a
*Not applicable* row carrying the trigger. Beyond the quirks files and `docs/debug.md`, whose
trigger has fired in every addon, a fresh addon normally ships none of Tier 2 and records the rest
as *Not applicable* rows, among them the quirks file its Clients value does not call for (its reason
names the Clients value); that is the compliant state, not an omission.

Finally write `docs/ARCHITECTURE.md`'s **`## Documentation map`** — the tenth mandated section —
listing every `.md` under `docs/`, the `automated-tests/RESULTS.md` that the first bundle will create included, in exactly one of its four tables — Required, Conditional, **Verification and record** (the six record docs, which sit outside the tier model) and Addon-specific. Write it now, while you still
know why each file exists; it is the register `/dev-copilot:wow-standards-audit` reads. Keep
`ARCHITECTURE.md` a **hub**: under ~400 lines, with any section past ~60 lines spilled into its
canonical topic doc behind a summary and one link.

## `docs/smoke-tests.md` — the non-English-client section ships with the scaffold

**A new addon is born with a locale check, not with a smoke doc that is silent about locale.** Write
`docs/smoke-tests.md` in the shape every addon in the collection uses (every addon then in the roster was
rewritten to it on 2026-09-29):

- `# Smoke tests — <Addon display name>`, then one intro paragraph: what the doc is (the in-client
  checks the headless suite cannot make), how to run it (a clean `/reload`, debug on only where a check
  says so), how to record a result (each check's `Result:` line), and the ID scheme.
- `## Index` — a table of `ID range | Theme | What it covers`, one row per theme.
- `## Before you start` — the setup every theme shares.
- One `## <Theme>` section per theme, its checks numbered `<THEME>-<n>`. IDs are stable: a new check
  takes the next free number in its theme, and a retired number is never reused. Keep the prefixes the
  collection already uses, so an ID means the same kind of check in every addon: INSTALL (install, load,
  reload, first run), SLASH (commands, help, disabled refusals), PANEL (settings panel and pages),
  PROFILE (the profiles page and the `profile` verb), STATE (enable/disable, stand-down, lock), COMBAT
  (lockdown, secret values, restrictions, M+), DIAG (debug console, diagnostics, perf), DEGRADED (the
  library-absent install), plus one to five feature themes named for the addon (MACRO is
  ConsumableMaster's, GRID is KickCD's).
- `## Non-English client` — this exact heading text, holding the `LOC-<n>` checks, the first of which
  is `LOC-1`, covering a deDE/frFR client. Its row in the Index makes it findable by someone planning
  client time rather than only by someone reading all of it.
- `## Pending sign-off` — only while a check has no recorded client pass: a table of ID, origin and why
  it is owed. A check leaves the table when its `Result:` line records a pass.

Each check is one bullet or short paragraph, `**<ID>. <Title>.** <setup / steps> → <expected>. Result:`,
covering one behavior, with steps that say exactly what to click or type.

The Non-English client section is scaffolded rather than left to the first person who trips over it,
because the headless harness structurally cannot see this class of bug. The base mock's globals are
enUS, so a path that keys off a localized string is green in the suite whether it is right or wrong —
the test and the bug agree. Every addon then in the roster carried a Non-English client
section when re-measured on 2026-09-29 (each opening with `LOC-1`) — but the section being present is not its
checks being right, and the two addons whose code is most locale-sensitive are still where the worked
examples come from.
LootHistory `core/Compat.lua` hard-codes the English
wordings — `WARBAND_LINES`, `BIND_TO_WARBAND_PREFIX`, `UE_LITERAL = "until equipped"` — as the fallback
for when the client leaves the `ITEM_ACCOUNTBOUND*` globals nil, reaches them from `isWarbandLine` and
`Compat.ScanBound`, and the
same file calls the tooltip "the ONLY witness" for items whose bind type lies; its cases assert against
those literals (`tests/test_compat.lua`'s case `Compat: IsAuctionHouseMail matches AH sender +
won-subject` passes `"Auction House"` and `"Auction won: %s"`).
PrettyChat's entire function is overwriting localized `_G` chat format strings — as of
`PrettyChat@6853211`, across 4957 lines of TOC-loaded source outside `libs/`, against a 120-line
`locales/enUS.lua`. Neither gap was visible from inside either repo's
green suite, and neither was found by a review that ran per-addon.

**Write the LOC checks from the addon's own seams, not from a template.** The section is unconditional;
what it looks at is whatever the addon you just scaffolded actually touches. Enumerate these while you still
have the code in front of you:

- anything reading a localized `_G` — chat format strings, `ITEM_*` and tooltip constants, mail
  subjects, spec and class display names;
- anything matching or parsing a **tooltip line** rather than an API return;
- anything keying off a display string where a numeric id exists — `subType` instead of
  `classID`/`subClassID` is the collection's worked example;
- anything writing a **header, token or key another tool parses**, which must be locale-independent by
  construction and needs a check to say so and prove it.

Where the addon has none of those, the section still ships with `LOC-1` saying what it checked and why
it came back empty. "This addon reads no localized global" is a claim the next agent can re-check; an
absent check is not.

**Each check names its failure, not only its pass.** A check whose only outcome is "it works" is
unfalsifiable in a client the operator booted specially. Write the concrete symptom: an English
sentence rendered on a German client, a stray `%d` or `%s` conversion artifact left by a format string
that did not match, a bind type that fell back to the English literal and misclassified, a row that
came back `(none)` where the enUS client fills it.

**Say when it can be signed off without the client.** A check that needs a language pack and offers
no alternative is skipped forever, which is how the gap gets recorded as coverage. State which headless
cases stand in for it and which other checks are sufficient on English —
`ConsumableMaster/docs/smoke-tests.md` LOC-1 does exactly this, and `KickCD/docs/smoke-tests.md` LOC-1
is the shape for a check where the client genuinely is the only witness. Copy the shape from those
two; do not invent a third.

## Standards source

The living standard lives at `https://github.com/tusharsaxena/WowAddonStandards`. Read its files from the raw base:

```
RAW=https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master
```

## Step 0 — Resolve the playbook and the context pack (do this first)

Fetch these **faithfully** (see the fetch rule below), in order:

1. `$RAW/NEW_ADDON.md` — the new-addon playbook. It is authoritative for *how the addon is scaffolded*: its numbered steps (however many it now carries), the identity defaults, and the hard rules.
2. `$RAW/standards/NEW_ADDON_CONTEXT.md` — the full context pack: kickstart walkthrough, the modular starter tree, the starter snippets, hard-rules cheat sheet, and the Definition-of-Done checklist. It is the **source of detail** for every starter, including the setup files that wire the shared library modules — read the snippets from the pack rather than inventing them, and do not restate them here. **It is scaffolding you read, not a file you ship** — it is never written into the new addon (see the CRITICAL note above).
3. `$RAW/standards/STANDARDS.md` — the standard's **entry point / index**, fetched when a step references a rule you need to satisfy precisely. Follow its **Sections** list to the specific section file (`$RAW/standards/standards/<file>.md`) on demand. **Don't hard-code section filenames — discover them from the index.** The only fixed paths are `NEW_ADDON.md`, `standards/NEW_ADDON_CONTEXT.md`, and `standards/STANDARDS.md`; everything else you reach by following links, so the standard can be re-organized without changing this command.

**Faithful-fetch rule.** Use `curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>` via Bash and read the saved file — this preserves the document verbatim, which matters most for `NEW_ADDON_CONTEXT.md` since you build the starters from its snippets verbatim. Do **not** rely on WebFetch as the primary path: its summarizer rewrites and truncates content, so the snippets you copy into code would be corrupted. WebFetch is a last-resort fallback only if `curl` is unavailable, and then treat its output as lossy. Save fetched docs under a scratch path (e.g. `/tmp` or the session scratchpad), then `Read` them. The timeouts and retries keep a stalled connection from hanging the run, and `-f` turns a fetch that still fails after its retries into a visible error, never a partial file to read.

**Hard stop.** If you cannot resolve `NEW_ADDON.md` **and** `standards/NEW_ADDON_CONTEXT.md` (no network, repo moved, 404), do not improvise a scaffold from memory. Stop and tell the user exactly which fetch failed and what you tried — the whole point is to be born compliant with the *current* standard.

**Referencing rule.** The standard cites sections as `filename-§N` (a whole section is its bare filename, e.g. `documentation`; a subsection is `documentation-§1`). Use that form; the retired global `§N.M` notation is gone.

## Step 1..N — Follow NEW_ADDON.md

Once fetched, **execute `NEW_ADDON.md`'s steps exactly as written**, scaffolding into a new `<AddonName>/` folder at cwd (bail with an error if it already exists). Do not restate or reinterpret them here — the fetched playbook is authoritative and may have evolved past this file. As of this writing it directs you to:

1. **Scaffold the skeleton** — the Ace3 stack (AceAddon registration, AceDB saved variables), the modular folder layout, MIT `LICENSE`, and an AceConsole slash command.
2. **Work from the context pack — never write it into the repo.** `standards/NEW_ADDON_CONTEXT.md` is *scaffolding*: read it from your scratch copy, build from it, and leave it there. Do **NOT** create `docs/agent-context.md` or any other stored copy of it (`documentation-§3`, anti-pattern #49) — every question it answers is answered the moment the addon exists, and a stored copy loads as *working context*, so a stale one gets **followed**. The addon's `docs/` carries the canonical trio — `ARCHITECTURE.md`, `testing.md`, `smoke-tests.md` — the five verification-and-record docs (`test-cases.md`, `performance.md`, `perf-analysis/README.md`, `automated-tests/README.md`, `automated-tests/RESULTS.md`) and the six Tier 1 topic-detail docs (`scope.md`, `module-map.md`, `schema.md`, `settings-panel.md`, `data-flow.md`, `common-tasks.md`); the only agent brief in the repo is the short root `CLAUDE.md` **stub** (see `documentation`), with the durable per-addon context in `docs/ARCHITECTURE.md`, `docs/testing.md` and the root `DEPENDENCIES.md`. **Root ships exactly three docs plus `LICENSE`, and never a fourth: the full `README.md`, the `CLAUDE.md` stub, and `DEPENDENCIES.md`** — `DEPENDENCIES.md` is a **root** file, not a `docs/` member.
3. **Lay out files** — use the single modular layout (`core/ modules/ defaults/ settings/ locales/`) for every addon regardless of size (a small addon just has thin folders). Copy the vendored Ace3 `libs/` set you actually `LibStub()` from an existing Ka0s addon so versions stay consistent. Then vendor the **two Ka0s-owned payloads** from the `LibKa0s` repo itself — never from a sibling addon's copy, which may already have drifted:
   - its inner `LibKa0s/` folder → the new addon's `libs/LibKa0s/`, copied **whole**, and TOC-listed as the single aggregate `.xml` line the library ships. Copy every module, including ones the first release won't wire — a partial copy is the forbidden case, and it fails two ways: a module missing its dependency never registers at all (silently absent), while a module whose shell arrived without its attach file constructs fine and dies at **call** time, a panel build later.
   - its root-level `testkit/` folder → the new addon's `tests/_kit/`. It is a **sibling** of the ship folder, not inside it, and it goes under `tests/` — **never** `libs/`, which is the ship payload.
4. **Fill in the starters** — TOC (fixed field order + `#`-section file listing), including the `## X-Standard:` line pointing at the standards repo; entry file, compat shims, locale, database/migrations, schema-driven settings, and the message bus — from the context pack's starter snippets.

   **The shared subsystems are consumed, not written.** The prefixed chat printer, the shared art and type, the debug console, the options panel toolkit, the slash dispatcher and the performance harness are `LibKa0s` modules. A new addon is born with **one setup file per adopted module**, and each holds exactly two things: a **descriptor** (the addon's seams into its own state — where a value lives, not how it looks) and a **degradation stub** for when the library is absent. Nothing else. Hand-building any of them — a private console, a private widget-maker set, a private dispatcher, a private test framework — is the forking anti-pattern the standard forbids outright, and so is patching the vendored copy instead of pushing an **additive** field upstream.

   **The art is already in the payload, so use it.** `LibKa0s-Media-1.0` ships the icon catalog, the monospace face and the bar textures inside `libs/LibKa0s/media/`, which the whole-folder copy in step 3 already brought in. Vendor `libs/LibKa0s/` whole from the tag, then prune `media/icons/` with the tag's own `tools/prune-icons.lua` (extracted with `tools` beside `LibKa0s` and `testkit`, as `wow-revendor-libka0s` Step 2 does) once step 6a has written the declaration, so the scaffold is born gated by kit revision 40 or later on its own declaration. A new addon is therefore born able to draw the collection's marks and has no reason to ship art of its own beyond its logo: wire `core/MediaSetup.lua` **first** of the setup files (`core/Constants.lua` resolves its font path from the seam that file publishes), draw window close controls through the **one** `NS.MakeCloseButton` wrapper the addon defines in `core/CoreSetup.lua` — never a bare two-argument call to the factory, anywhere, decoration hooks handed to a shared module included; the dropped third argument silently yields the fallback glyph, and because a texture path that is never built draws nothing and raises nothing, no lint run, test or smoke check can see it (this has shipped twice in the collection) — give a title-bar control strip and any modal catalog marks, and put a mark **beside** a wide action button's label rather than instead of it. Every call takes the addon's own **folder name** — the library is vendored and cannot know which folder it landed in, and a wrong texture path draws nothing and raises nothing. A mark the catalog lacks is added **upstream** in the `LibKa0s` repo by the generator that produced the rest, never drawn one-off into the new addon. The settings panel is deliberately out of scope for now.

   **A primary-window addon is scaffolded with its key binding** (the playbook's `launcher-§6` step): a root `Bindings.xml` and its `CLICK` binding, with `category="BINDING_HEADER_<FOLDERUPPER>"` on every `<Binding>`, no `header=`, the category global assigned the brand at file scope and the bindings listed once in `NS.BINDINGS`. The binding calls the same handler as the Show window entry and the slash toggle; take it from the playbook and the context pack. When the settings panel is built, its General page ends with the library-drawn Keybindings tab (`options-ui-§20`).

   **The layers table is born with the scaffold** (`frame-layering-§5`): `core/Constants.lua` carries `NS.Constants.LAYERS` with the stack header comment from the context pack, and every `SetFrameStrata` and `SetFrameLevel` the scaffold writes reads it; a primary window is `SetToplevel(true)` in its tier (`frame-layering-§1`, `§4`). Take the table and its comment from the context pack, not from this file.

   The playbook names the setup files, their TOC positions and the descriptor fields each one carries, and the context pack carries the snippets. Follow those; don't reconstruct them from this file. Two invariants worth carrying into every one of them: each stub **MUST** answer every member the addon actually calls (a stub missing one is a crash moved to a rarer code path, not a fallback), and a stub **MUST NOT** re-implement the library's formatters, line formats, color codes or layout constants — that copy is the one that goes stale.

   **The diagnostics dump is born wired, not added later** (`debug-logging-§14`, a MUST in every addon since standard v2.68.0). The scaffold carries `modules/Diagnostics.lua`, the one **sections** file: it writes the addon's own report sections and nothing else, because the line buffer, the per-section `pcall`, the begin and end markers, the cap and the `Add` loop belong to the library helper (`RunDiagnostics`, anti-pattern #90). The debug-console setup file's descriptor names the addon's `brandName` and points at those sections, and its stub answers `DebugVerb` and `RunDiagnostics` like every other member. The descriptor leaves out `diagnosticsEnablesLogging`, so running the report (either form, or the console's orange **Diagnostics** link) turns debug logging on for the session: the library does the enable through `SetEnabled(true)` before it writes (standard v2.71.0, LibKa0s v1.64.0), the addon never calls `SetEnabled` around the run, and the sections read state only and never touch the flag. The scaffolded `docs/debug.md` says a run turns logging on. The slash descriptor carries a `diagnostics` row in `NS.COMMANDS`, and the `debug` handler tests `diagnostics` **first** through `DebugVerb`, so `/<slash> diagnostics` and `/<slash> debug diagnostics` run the same report. Those are the only two forms: no `diag`, `dump` or other alias, as a row, a debug word or a descriptor `aliases` entry. `diagnostics` is a reserved live verb, so it answers while the addon is disabled. The playbook and the context pack carry the skeleton; take it from there.
5. **Write tests first** — stand up `tests/` on the **vendored** `tests/_kit/` harness (thin extender over its base mock, load list derived from the TOC) and drive behavior test-first. Test what is **yours** — the descriptors, the degradation stubs, the addon's own logic — and do not re-test the library's internals; those cases live in the library repo, and a second copy is exactly the duplication this arrangement exists to remove.
6. **Write the README to `documentation-§1`'s canonical structure.** The README's shape is `/dev-copilot:wow-readme`'s (`commands/wow-readme.md` under the detector's `root`), the one home for the README rules. **The check of every rule is that command's step, `/dev-copilot:wow-readme apply`, and it comes right after this one.** `documentation-§1` MUSTs a de-AI pass on every `README.md` edit **before it is committed** (anti-pattern #77), so with `git` run that pass (`/humanize` or its equivalent) on this README before the first commit. The README is not finished, and nothing is pushed, until the `wow-readme` step has run. Write it plainly from the start, because a brand-new README is the case the rule exists for: every word of it was just generated, with no human draft underneath. Avoid uniform paragraph and sentence length (the strongest signal, ahead of vocabulary), `**Bold lead.**` openers on every bullet, see-saw pairs, the same rhetorical move repeated across sections, rhetorical-question openers, rule-of-three padding, em-dash overuse, and the AI vocabulary set (delve, leverage, robust, seamless, testament to, showcase, foster). Put a voice in: prose with every tell stripped and none put back reads as a press release. The pass binds this file only — the `CLAUDE.md` stub, `DEPENDENCIES.md` and the `docs/` trio are contributor surfaces and are exempt. Take the section order and every template from the fetched playbook, and note five things it now states which older Ka0s READMEs get wrong, because a scaffold that copies an existing addon's README inherits all five:
   - **The H1 is `# <Name> (<Clients>)`** (`documentation-§1` item 1, standard v2.130.0): the brand without `Ka0s ` and the roster's Clients value in words, Retail first: `# Combat Trail (Retail and Forever)`, `# TradeCraft (Forever)`, `# WhatGroup (Retail)`. The supported-clients sentence ("Supports Retail and WoW Forever.", or "WoW Forever only." / "Retail only." plus its reason) is a paragraph of its own that **closes** the description, not its opening line. The README carries no published-version badge and the TOC no `X-Curse-Project-ID` until the owner creates the CurseForge project; both go in together then (`toc-file-§1`).
   - **The badge row is two lines** (`documentation-§1` item 2, standard v2.131.0): one `[wow]` badge per client the roster names, Retail first (`![Interface](https://img.shields.io/badge/<Expansion>-<X.Y.Z>-purple)`, `![Interface](https://img.shields.io/badge/Forever-<F.G.H>-brown)`), then the published-version badge once the CurseForge project exists, then a line holding only `<br>`, then license, standard and tests. One badge to a line, no blank line inside the block.
   - **The License, Standard and Tests badges are links** (`documentation-§1` item 2, standard v2.151.0): `[![License](https://img.shields.io/badge/License-MIT-orange)](LICENSE)`, `[![Standard](https://img.shields.io/badge/Ka0s-WoW_Addon_Standard-yellow)](https://github.com/tusharsaxena/WowAddonStandards)` and `[![Tests](https://img.shields.io/badge/Tests-<X>%2F<Y>_passing-green)](docs/automated-tests/RESULTS.md)`. Keep the relative paths. `LICENSE` is born with the scaffold, and the first `/dev-copilot:wow-automated-tests` bundle creates `RESULTS.md`, so write that link now. `_`, not `%20`, for the spaces. The Interface and CurseForge Version badges are bare images. The standard is also named in the TOC `## X-Standard:` field and the root `CLAUDE.md` `## Standards compliance (read first)` section (`documentation-§6`).
   - **The README MUST NOT carry a bundled-library inventory** — no `## Libraries`, `## Bundled libraries`, `## Libraries and credits`, `## Credits and libraries`, `## Credits and bundled libraries`, and no library roll-call smuggled into the intro prose. The Ace3 / LibSharedMedia / LibDataBroker / LibDBIcon list, the "everything ships inside the addon, nothing else to install" library paragraph and the `LibKa0s` provenance sentence all stay out. Which libraries a build vendors is a **contributor** fact with two homes that are already read by the people it is for: root `DEPENDENCIES.md` (`documentation-§7`) and `docs/ARCHITECTURE.md` (`documentation-§3`).
   - **`## Reporting a bug` is a MUST, and its text is fixed** (`documentation-§1` item 9, between `## Troubleshooting` and `## Issues and feature requests`). Copy the body from the fetched section **exactly**, with the addon's real slash in place of `/<slash>` and nothing else changed: the three `- ` bullets, never a numbered list (`debug on` and reproduce, `diagnostics`, then open the window with `debug`, press **Copy** and include the whole output with the bug report) and the closing line about one copy carrying both. It names **no destination** and carries **no** GitHub or issues link, because players send the report to the maintainer privately. The de-AI pass does not reword it. The Troubleshooting table **SHOULD** carry the row pointing at it.
   - **The README carries no numbered list; every list is a `- ` bullet list** (`documentation-§1`'s CurseForge rendering rules, standard v2.72.0). CurseForge's description page does not render a Markdown numbered list, so write steps as bullets in the order they are done and let the words carry the sequence. `## How <it> works` is a bulleted pipeline or prose. This binds the README only; numbered lists in `docs/` are fine.
   - **`## Credits` is external-only, and must credit Game-icons (and should credit each MIT icon set) the addon's `LibKa0s icons:` line ships** (`documentation-§1` item 12); otherwise it is optional — third-party artwork, a font, a sound pack, another author's work. It is the **last** section, after `## Version History`. A new addon that ships no icon set needing credit and has nothing else external to credit ships no `## Credits` section at all.

   And the playbook's **step 6a**, which is a `CLAUDE.md` edit rather than a README one and is therefore the step most easily lost: **write the `LibKa0s` provenance line into the root `CLAUDE.md` stub** — `Bundles [LibKa0s](https://github.com/tusharsaxena/LibKa0s) vX.Y.Z (MIT).`, naming the **exact tag** both vendored payloads (`libs/LibKa0s/` and `tests/_kit/`) were copied from in step 3, and, on the next non-blank line, the `LibKa0s icons:` declaration: `close`, `copy`, `clear` (the debug console every scaffold wires) plus whatever the scaffold draws. Not the README. The consumer-side vendored-payload gate (`tests/test_vendor_sync.lua`, `testing-§11`) reads this line out of `CLAUDE.md` — since LibKa0s v1.8.1 / test-kit revision 9, with **no fallback to `README.md`** — so a scaffold that omits it, or writes it to the README, is born red rather than born compliant. The line moves in the same commit as the bytes, in both directions.
7. **Write the root `DEPENDENCIES.md`** — the toolchain contract (`documentation-§7`). Every piece of software needed to build, run, test or release *this* addon, split **runtime (in-game) / development / release-and-assets**, each entry carrying the **evidence** for it (the TOC's dependency fields, a script's import, the command the harness runs) — never what a new addon usually needs, because one speculative entry costs the reader's trust in the whole list. Copy-pasteable WSL2 / Ubuntu install commands plus a one-line verification per tool. A new addon's honest runtime section is normally "World of Warcraft (Retail); nothing else", since every library is vendored. It answers *what to install*; `docs/testing.md` answers *how to verify* — point at it rather than restating it.
8. **Leave the first automated-test bundle to its own step**, `/dev-copilot:wow-automated-tests`, right after the README step. The addon is not ready to tag until that bundle exists (`automated-tests-§1`, `automated-tests-§4`): the **tag** is gated on all four suites plus zero functions above CCN 15, so `v0.1.0` waits on a green run of every one, and a skipped suite is not a pass. Here, run the commit gate only, lint and tests under each client profile the addon has, through `~/.claude/dev-copilot/bin/ka0s-bounded` where a command loads no kit. It must be green.
9. **Check the Definition of Done**, apart from the items the later steps own (the README check, the first bundle, the roster row). List those as owed. They come before tagging `v0.1.0`; never tag it yourself.
10. **Leave the roster row to roster mode**, below. It is in a different repo.

With `git`: write `.gitattributes`, run `git init`, set the executable bit in the index as above, and commit the green scaffold. Never add a remote and never push.

Use the identity defaults from the playbook (Author `add1kted2ka0s` / Ka0s, MIT, Ace3, dual-client by default: one unsuffixed TOC with the two-number line `## Interface: <retail>, <forever>` (Retail first; the numbers from the arguments, or else the Live ones, asked for when not certain), TOC `Title: Ka0s <Human Name>`, `<Addon>DB` saved-vars, 2–3 lowercase-char slash, PascalCase folder). **Dual-client is the default** (`clients`, `NEW_ADDON.md` Identity), and the playbook's wording wins on every detail. In practice: the roster row carries **Clients** `Retail · Forever`; a feature that exists on one client only is declared with the descriptor field `clients` and wired through `LibKa0s-Compat-1.0` (`IsForever`, `IsRetail`, `ClientKey`, `ForClient`), never by interface number and never by reading `WOW_PROJECT_*` in addon code; and the scaffold's gate in `CLAUDE.md` and `docs/testing.md` runs the suite under **both** kit profiles, `KA0S_KIT_CLIENT=retail lua tests/run.lua` and `KA0S_KIT_CLIENT=forever lua tests/run.lua` (retail is the default), with `docs/smoke-tests.md` covering both clients. Only when the owner decides the addon stays Retail-only: roster row `Retail`, one number, the two load-gating lines (`## AllowLoadGameType: standard`, `## ExcludeLoadGameType: camelot`) and no Forever wiring. Only when the owner decides the addon is Forever-only, because its core does not exist on Retail: roster row `Forever`, one number (the Forever one, e.g. `## Interface: 16001`, no Retail number), the Forever load-gating lines the roster's Clients value table names for `Forever` (`AllowLoadGameType` and `ExcludeLoadGameType`), copied from the fetched `ADDONS.md` and never written from memory, no Retail wiring (no `IsRetail()` branch, no Retail seed list, no `clients = { "retail" }` declaration), every data table a `*_Forever` file, a gate that runs the suite under the Forever profile only (`KA0S_KIT_CLIENT=forever lua tests/run.lua`, also for the first automated-test bundle, later), `docs/smoke-tests.md` covering Forever, and the reason it is single-client recorded in the README and `docs/ARCHITECTURE.md`. If the fetched roster has no `Forever` value yet, stop and say so: the standard has not admitted Forever-only addons and the scaffold must not invent the shape. Ask the owner which one when the arguments do not say.

Where the playbook says the context pack is the source of detail, read the snippet from the pack rather than inventing one.

If this list and the fetched `NEW_ADDON.md` ever disagree, **the fetched playbook wins**; where the playbook defers to `STANDARDS.md` (and its section files) / the context pack, those win.

## After scaffolding, print

- The created file tree (just the paths), including the **root** doc set — `README.md`, the `CLAUDE.md` stub and `DEPENDENCIES.md`, plus `LICENSE`, and nothing else at root — `docs/` (the trio — ARCHITECTURE.md, testing.md, smoke-tests.md — the five verification-and-record docs: test-cases.md, performance.md, perf-analysis/README.md, automated-tests/README.md, and automated-tests/RESULTS.md once the first bundle exists — and the six Tier 1 topic-detail docs: scope.md, module-map.md, schema.md, settings-panel.md, data-flow.md, common-tasks.md; the quirks file(s) the Clients value calls for: midnight-quirks.md and forever-quirks.md for dual-client, midnight-quirks.md alone for Retail-only, forever-quirks.md alone for Forever-only; **no** complexity.md, **no** agent-context.md, **no** file-index.md, **no** conventions.md), the vendored `libs/LibKa0s/`, and `tests/_kit/`.
- **What is still owed**, with its command, and that the addon must not be tagged before it: `/dev-copilot:wow-readme apply` (the README check and the de-AI pass), `/dev-copilot:wow-automated-tests` (the first bundle), `/dev-copilot:wow-standards-audit`, `/dev-copilot:wow-scaffold roster <AddonName>`. In a chain, the later steps do these, so leave the list out.
- The commit gate's result, per client profile.
- **Which `LibKa0s` modules the scaffold wired** (one setup file each) versus which were vendored but not yet wired — adoption is per module and on the addon's own schedule, so "vendored, not wired" is a normal state, not an omission. Say where each payload was copied **from** (the `LibKa0s` repo, not a sibling addon) and **at which tag**, and confirm that tag is what the root `CLAUDE.md` provenance line names — that line, not the README's, is what the vendored-payload gate reads.
- The exact `## Interface:` line used (both numbers for a dual-client addon, the Forever number alone for a Forever-only one) and where each came from, the **Clients** value the roster row needs, and whether the gate ran under both `KA0S_KIT_CLIENT` profiles (under `forever` alone for a Forever-only addon).
- The exact `## X-Standard:` URL written into the TOC.
- A reminder to run the packager (or fetch libs) before first use if `libs/` was left empty.

Do not run `git init` without the `git` argument, and do not create CI files or hooks unless the user asks or the playbook requires them.

## Roster mode

`roster <AddonName> [clients=<value>]` adds the addon's row to `standards/ADDONS.md` in the sibling `WowAddonStandards` checkout (`../WowAddonStandards`), and does nothing else. It works from the addon's repo or from its parent folder; find the sibling checkout beside the addon.

1. This edit is in a *different* repo, so touch that checkout only when it is safe: it must exist and `git -C ../WowAddonStandards status --porcelain` must be empty. If it is absent or its tree is dirty, do not touch it. Say that the row still needs adding, rather than skipping it silently, and stop.
2. If the roster already has the row, say so and stop.
3. Read the columns from the table's own header and fill each one from the addon as it stands. **Clients** is the `clients=` value in the roster's own words, or else what the TOC and the README say: `Retail · Forever`, `Retail` or `Forever`. If the roster has no `Forever` value yet, stop and say so.
4. Create a feature branch there from its default branch (`git -C ../WowAddonStandards checkout -b feat/<YYYY-MM-DD>-add-<addon>`), add the row with Edit (never rewrite the file with Write), and commit it on that branch.
5. **Never push it** — only `/dev-copilot:finalize` pushes, and only once the owner has authorized it. Print the branch, and that it is unpushed.

A chain runs this mode in the main session, because it writes in a second repo.

## Orchestrated mode

With `orchestrated` in the arguments, follow "Orchestrated mode" in `<root>/orchestration/CONTRACT.md`. For this command it means:

- **Ask nothing.** The chain asked for the name, the clients, the numbers and `git` before it started. If something the scaffold needs is missing, contradictory or `unsure`, return `failed` and name it. Never guess an Interface number or a client.
- It works in the parent folder and has no clean tree to start from. The folder must not exist yet: if it does, return `failed`.
- A playbook or context pack that cannot be fetched is `failed`, as in the hard stop above.
- Commit only with `git`, only on a green gate, with the `Wow-Chain:` trailer. Without `git`, return `done` with no commits.
- Put the lines of "After scaffolding, print" in `changes`, and every smoke check the scaffold wrote in `owner_only`, as one line with the file. Their Results stay blank.
