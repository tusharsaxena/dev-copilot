---
description: Refresh an addon's in-repo reference to the Ka0s WoW Addon Standard so its documentation matches the current upstream standard — the three-place standards reference (TOC X-Standard, README badge, CLAUDE.md "Standards compliance"), plus retired notation, retired file names and unresolvable section references swept out of the whole repo, excluding libs/, tests/_kit/ and the frozen docs/audits/, docs/reviews/ and docs/automated-tests/ bundles. Documentation only, and never writes the standard's rules into the repo; the one upstream text it carries is the per-client quirks catalogs, vendored as marked blocks into docs/midnight-quirks.md (Retail) and docs/forever-quirks.md (Forever) as the roster Clients value requires, with a Forever-only addon's midnight-quirks.md renamed to forever-quirks.md. A citation sitting in a code or config comment is reported and corrected only on confirmation, comment-only. Defaults to the repo at cwd; pass repos or `all` to sweep siblings.
argument-hint: [path | repo names | all]
allowed-tools: [Read, Glob, Grep, Bash, Edit, Write, AskUserQuestion]
---

Refresh the **in-repo reference to the Ka0s WoW Addon Standard** in the addon(s) in scope, so the documentation an agent loads as working context matches the standard as it exists **today**. Scope comes from `$ARGUMENTS` (see Step 1); with no arguments this is the repo at cwd.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no target** (no path, repo name or `all`) — print exactly this and stop: "`/dev-copilot:wow-revendor-standards` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=generic`, but `$ARGUMENTS` names targets** — the cwd is not what is being swept, so it does not decide. Resolve the scope (Step 1) first, then apply the per-target rule below; refuse with the line above only if every resolved target comes back `generic`.
- **`profile=wow`** — Continue. When the scope names other repos, run the detector **per target repo** (`dev-copilot-profile <path>`) and skip — with a one-line note in the report — any target that comes back `generic`.

## What this is, and what it is not

The standard evolves upstream. An addon that was compliant when it was written keeps a *snapshot* of that standard in its docs — the `X-Standard:` line, the README badge, the `CLAUDE.md` compliance section, and every doc sentence that names a section, counts a doc set (root or `docs/`) without naming its members, or cites a file the standard has since retired. None of that goes red. No test covers a doc, lint does not read prose, and a stale brief does not go quiet — it is loaded as working context and gets **followed**. This command is the sweep that closes that gap.

Three commands touch the same doc set from different directions; keep them apart:

- **`/dev-copilot:wow-standards-audit`** measures the addon against the standard and writes a frozen `docs/audits/<date>/` bundle. It is **read-only** and produces findings. This command is not an audit: it produces no bundle, no deviation IDs, and no severity ratings, and it **edits**.
- **`/dev-copilot:sync-docs`** reconciles the docs against the addon's **own code**. It owns count claims, slash parity, dead exports, doc scaffolding, and the migrate-and-delete flow for `docs/agent-context.md`.
- **This command** reconciles the docs against the **current upstream standard text**. Where the two overlap, `sync-docs` owns anything requiring code analysis; this one owns anything requiring the fetched standard.

**"Revendor" here means the *reference*, never a copy — with exactly one exception.** Do not write the standard's rules, its section files, or the scaffolding context pack into the addon under any name. A stored copy of the standard's *rules* is the same failure as a stored context pack (`documentation-§3`, anti-pattern #49) — it describes the standard on the day it was copied, forever, and because it sits inside the repo it wins over the live document for every agent that reads it. What lives in the addon is a **pointer** plus the small canonical block the standard itself says to carry.

The exception is the **quirks catalogs** (Step 3d), one per client: the Retail catalog in `docs/midnight-quirks.md` and the Forever catalog in `docs/forever-quirks.md`, each carried when the addon's roster Clients value includes that client. They are not rules and not scaffolding — they are reference data about the game client, and a working addon needs them at hand, offline, next to the code that works around them. Each is carried as a **vendored block**, under the same discipline as `libs/LibKa0s/`: copied whole, replaced wholesale, never patched locally, and stamped with the version it came from. Keep the two straight — the rules are pointed at, the catalog is vendored — because relaxing the first rule to accommodate the second is how a whole copy of the standard ends up in a repo.

## Standards source

The living standard lives at `https://github.com/tusharsaxena/WowAddonStandards`. Read its files from the raw base:

```
RAW=https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master
```

## Step 1 — Establish the scope, and never guess it

Decide **which repos** before touching anything. The failure mode is asymmetric: too narrow leaves a repo carrying a stale brief that keeps teaching the old rule, while too wide rewrites the working context of a repo nobody asked you to open — and an edit to `CLAUDE.md` is not something the user notices in a diff they were not expecting.

Proceed **unasked** only when the answer is certain:

- `$ARGUMENTS` names repos, a path, or `here` — obey it verbatim.
- `$ARGUMENTS` holds `orchestrated` (and `rulings=<file>`) — an orchestrator's chain is running this command; neither word names a target. See *Orchestrated mode* at the end.
- `$ARGUMENTS` is empty — the scope is the repo at **cwd**, and only that repo. Never widen on your own initiative; a sibling repo being equally stale is not evidence the user meant it.

`$ARGUMENTS` of `all` means the sibling repos next to this one. Do **not** treat that as blanket approval: build the candidate list, print for each candidate what this run would change (file, item, before → after in one line), and **ask before the first edit**. The same holds for any multi-repo scope — with more than one repo in scope, nothing applies silently.

Identify a candidate as a Ka0s addon by finding a `.toc` at its root. A directory with no TOC is **skipped with the reason printed**, not guessed at — this command edits `CLAUDE.md` and `README.md`, filenames common enough that a wrong directory is a real risk.

Do **not** consult `standards/ADDONS.md` to build the scope. The roster names addons that exist; it does not say which ones this user wants edited right now, and a roster-driven sweep would reach repos the session never touched.

## Step 2 — Resolve the standard (do this before reading any repo doc)

Fetch these **faithfully** (see the fetch rule below), in order:

1. `$RAW/standards/STANDARDS.md` — the standard's **entry point / index**. Read its version/date line at the top and hold it; the report cites it.
2. **Every section file the `STANDARDS.md` Sections list links.** Discover them by following the Sections links and fetch each `$RAW/standards/standards/<file>.md`. **Do NOT hard-code section filenames.** The set of section files, and their names, is exactly the kind of thing that changes upstream — and this command's job is to notice that change in a repo's docs, which it cannot do from a hard-coded list that changed at the same time. The only fixed path is `standards/STANDARDS.md`.
3. Any further file those reference and you need — follow the links under `STANDARDS.md`'s "Related documents", on demand.

**Faithful-fetch rule.** Use `curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>` via Bash and read the saved file — this preserves the document verbatim, which matters here more than almost anywhere: you are copying the standard's **canonical wording** into a repo's `CLAUDE.md`, so a summarizer's paraphrase becomes that repo's permanent instruction to every future agent. Do **not** rely on WebFetch as the primary path; it is a last-resort fallback only if `curl` is unavailable, and then treat its output as lossy and **ask before writing any canonical block sourced from it**. Save fetched docs under a scratch path (e.g. `/tmp` or the session scratchpad), then `Read` them. The timeouts and retries keep a stalled connection from hanging the run, and `-f` turns a fetch that still fails after its retries into a visible error, never a partial file to read.

**Hard stop.** If you cannot resolve `standards/STANDARDS.md` **and** the section files it lists (no network, repo moved, 404), stop and tell the user exactly which fetch failed and what you tried. Do **not** refresh anything from memory. This command's whole output is text written into the one document every future agent loads first; refreshing it from a half-read or remembered standard is strictly worse than leaving the old text alone, because the old text at least was correct once and is dated by its own staleness.

**Referencing rule.** The standard cites sections as `filename-§N` — a whole section is its bare filename (e.g. `documentation`, `anti-patterns`), a subsection is `filename-§N` (e.g. `documentation-§6`). Use that exact form in everything you write; the retired global `§N.M` notation is gone, and putting it back is one of the drifts this command exists to remove.

## Step 3 — Build the refresh inventory (per repo, read-only)

Read the repo's doc set: root `README.md`, root `CLAUDE.md` (and `CLAUDE.*.md` variants), root `DEPENDENCIES.md`, every `docs/*.md` (including the standing `docs/perf-analysis/README.md`), and the `.toc` file(s) — the TOC only for its `## X-Standard:` field. Then inventory drift across the areas below. **One of them, 3b, reads wider than the doc set** — a standards citation is bound wherever the repo authored it, so that sweep covers code, tests and config too, under its own edit boundary. Everything else here stays inside the doc set.

Two artifacts in that set are **generated**, not prose: `docs/test-cases.md` and the automated-test record (`docs/automated-tests/RESULTS.md` and the frozen per-run bundles; a standalone `docs/complexity.md` is **retired** as of standard v2.19.0 — finding one is a pre-adoption finding to report, not a doc to sync). Read them for stale *references* only — a retired notation or a dead section name in their headers is fair game — and never touch their numbers. A hand-edited complexity report is worse than an absent one, because it reads as measured (`performance-§10`, anti-pattern #51).

### 3a. The three-place standards reference (`documentation-§6`)

The standard requires the reference in **all three** places; a repo missing any of them is non-compliant (anti-pattern #34). Read `documentation-§6` from the fetched section file — it is authoritative for the list and the canonical wording, and it may have moved past what is written here. As of this writing:

1. **TOC `## X-Standard:`** — must carry the standard's repo URL (`toc-file-§1`). Check presence, exact field spelling, and that the URL matches the standard's current home.
2. **README standard badge** — the badge in the README badge row that **declares** the standard (`documentation-§1`). Check presence and URL. Two rules bind its exact form and both are stated as **MUST NOT**s because the wrong form and the right form look almost identical in a diff:
   - **It is not a link, and MUST NOT be re-wrapped in one.** The canonical template is the bare image and nothing else:

     ```
     ![Standard](https://img.shields.io/badge/Ka0s-WoW_Addon_Standard-yellow)
     ```

     A badge found in the linked form — `[![Standard](…)](https://github.com/tusharsaxena/WowAddonStandards)` — is **drift to correct**: strip the surrounding `[…](…)` wrapper and leave the image markdown byte-identical. Never add the wrapper back, and never treat its absence as a missing link to repair. The standards-repo reference that actually binds the addon is items 1 and 3 above — the two places `documentation-§6` makes normative and a reader can act on. The badge is the third place, on a page written for **players**, and its job there is to declare: a player who follows a link to the standards repo lands somewhere that tells them nothing about the addon they installed, and the contributor who needs that repo already has it in the two files they open first.
   - `_`, not `%20` — `documentation-§1` forbids percent-escaped spaces in badge URLs, and angle-bracket placeholders in shipped README content. If the badge you would write or repair trips either rule, write the compliant form.
3. **`CLAUDE.md` → `## Standards compliance (read first)`** — the agent-facing directive. Check that the section exists under that heading and that its **substance** matches the canonical wording: the addon is built to the standard, the standard is the source of truth, and — the load-bearing part — a change that would deviate makes the agent **stop and flag** it rather than silently deviate *or* silently conform, leaving the user to classify it as an accepted deviation or an upstream change to the standard.

The canonical block is **adapt-the-name, keep-the-substance**. A repo that renamed `<Name>` or reflowed the paragraphs is fine. A repo whose version has lost the stop-and-flag directive, dropped the two-way classification, or softened "MUST" into a suggestion has drifted in the way that matters, because that directive is the entire mechanism keeping the collection converged — record it as drift.

### 3b. Retired and unresolvable references, swept out of the whole repo

**Scope: the whole repo, not just `docs/`.** A standards citation is bound by `documentation-§6` ("Citing the standard") wherever the repo authored it — code comments, `.luacheckrc` and `.pkgmeta` headers, test files, `docs/` pages alike. Scoping this sweep to `docs/` is why most surviving retired notation lives in code: it was never looked at. Grep the whole repo and record each hit with `file:line`:

```sh
grep -rEn '§[0-9]+\.[0-9]' . \
  --exclude-dir=.git --exclude-dir=libs --exclude-dir=_kit \
  --exclude-dir=audits --exclude-dir=reviews --exclude-dir=automated-tests
```

**Five paths are excluded, and each for its own reason.** Read `documentation-§6` from the fetched section file for the authoritative list; as of this writing:

- **`libs/`** — vendored payload. It is not this repo's authored text, and patching it locally is the vendoring failure `3d` describes at length.
- **`tests/_kit/`** — the vendored test kit, same rule.
- **`docs/audits/`**, **`docs/reviews/`** and **`docs/automated-tests/`** — **frozen evidence**, all three. A bundle records what was true on its date against the standard of its date; its notation is part of what it recorded. **`docs/automated-tests/` is the one that gets forgotten, and it is not a rounding error**: in one roster addon, 30 of its 69 `§N.M` lines live inside frozen automated-test bundles (`test-cases.md` and `tests.txt` under three run stamps), so a sweep that omits this exclusion "finishes" only by corrupting three bundles. Those 30 are evidence and are **expected to survive**.

`--exclude-dir` matches by directory **basename**, so `_kit`, `audits`, `reviews` and `automated-tests` are excluded wherever they sit rather than only at their canonical path. That is intended — but it also means the exclusion list is coarser than the five paths it stands for, so state the command you ran in the report and let the count be reproducible rather than asserted.

Then inventory these forms:

- **Global `§N.M` notation** (e.g. `§4.2`, `Section 12.1`) → the `filename-§N` scheme. `documentation-§6` grades this a **SHOULD**: it is uniformly wrong in a way a machine sweeps mechanically, which is what this command is. Resolve each old reference to the section it actually means by reading the fetched section files; if a reference cannot be resolved with confidence, flag it for the user rather than guessing a target.
- **Section filenames that no longer exist upstream** — any doc citing a section file not in the fetched Sections list. Renamed sections get rewritten to the new name; genuinely deleted ones are flagged.
- **Out-of-range and malformed `filename-§N` references** — the **MUST-fix** half of `documentation-§6`, and the reason this command range-checks rather than just rewrites. A retired `§N.M` at least tells the reader "this is old"; these send the reader to a section that does not exist while looking perfectly current.
  - **Malformed** — anything that does not parse as `filename-§N` at all: an empty or non-numeric N (`slash-commands-§:`, `foo-§`, `foo-§a`), an abbreviated filename (`perf-§2` for `performance`), a `STANDARDS.md` reference carrying a number.
  - **Out-of-range** — the section file exists but has no such section: `options-ui-§41` against a file whose own heading count (`grep -c '^### [0-9]'`) is far short of 41.
  - **Range-check it, don't eyeball it.** Step 2 already fetched every section file, so this command holds exactly the data needed. For each fetched `<file>.md`, count its **local** `§`-numbered headings (the `### N.` subsection headings the file's own numbering uses — count them, don't infer from the largest number you see, since a renumbering gap is itself the defect). Hold `{filename → highest local N}`. Then extract every `filename-§N` reference the sweep found and flag any whose filename is unknown, whose N exceeds that file's count, or whose N does not parse.
  - **Report these individually, never rolled up.** The `§N.M` sweep is one line with the command and the count (`documentation-§6`'s reporting shape); these are few and each needs a decision, because the correct target is not mechanically derivable — a citation numbered past the end of a file could mean the section moved, was deleted, or was a typo for a different file. Flag with `file:line`, the reference as written, and the file's real range. **Do not guess a target.**
- **A doc set stated as a count without its members** — "the four canonical docs", "the quartet", "the three root docs", or any count that leaves a slot open. This is the specific failure that reconstructs a deleted file from memory: a model that reads "quartet", counts three names and supplies the fourth produces exactly one answer, and it is the forbidden one. Rewrite to name the members inline, in both places a count is now made:
  - **Root** — the full `README.md`, the `CLAUDE.md` stub, and `DEPENDENCIES.md`, plus `LICENSE` (`documentation`, `documentation-§7`).
  - **`docs/`** — the canonical trio `ARCHITECTURE.md`, `testing.md`, `smoke-tests.md`; the five verification-and-record docs `test-cases.md`, `performance.md`, `perf-analysis/README.md`, `automated-tests/README.md`, `automated-tests/RESULTS.md`; and the six unconditional **Tier 1** topic-detail docs `scope.md`, `module-map.md`, `schema.md`, `settings-panel.md`, `data-flow.md`, `common-tasks.md`, plus whatever **Tier 2** triggers have fired and any **Tier 3** docs the addon ships (`documentation-§3`). A standalone `complexity.md` is **not** a member — retired in v2.19.0 — and neither is `file-index.md` or `conventions.md`, retired in v2.23.0. Text calling the topic-detail docs "optional" or saying they "vary per addon and are not fixed by the standard" is the **pre-v2.23.0 wording** and is rewritten: the tier is fixed, the content is per-addon.
- **The retired "drop-in" label** for the scaffolding context pack, and any live imperative to copy the pack's contents into `docs/` — that instruction *is* the forbidden file in everything but name, so an agent following it ships the file without ever reading the name. Rewrite to fetch-and-discard wording.

Sweep hits are the fetched standard's current vocabulary applied to this repo's prose — do not invent a rename the standard has not made, and do not touch quoted historical text inside `docs/audits/`, `docs/reviews/` or `docs/automated-tests/` (see the hard rules).

#### The edit boundary, now that the sweep reaches code

Widening the *scope* does not widen the *permission*. Sort every 3b hit by where it lives, and treat the two halves differently:

- **A hit in `docs/`, the README, `CLAUDE.md` or any other prose file** — applies automatically, exactly as before. Nothing about doc handling changes.
- **A hit in `.lua`, `.xml`, `.toc`, `.luacheckrc`, `.pkgmeta` or any other code or config file** — is **reported with `file:line`, listed in the Step 4 inventory, and applied only on the user's explicit confirmation**. When they confirm, the edit is **comment-only**: it changes the text of a comment or a commented header line and nothing else. If correcting a reference would require touching a line that is not a comment — a string literal, a key, a value — do not edit it; report it and say why.

This is a deliberate, narrow relaxation of this command's blanket "never edit code" rule, and it is written as an exception in the hard rules rather than left to be inferred, because the rule and this behavior would otherwise contradict each other. The rule exists so an agent authorized to rewrite every repo's `CLAUDE.md` cannot also reach into `.lua`; a confirmed comment-only correction of a citation the standard MUSTs or SHOULDs is the one case where the rule's purpose and its letter come apart. It stays narrow: this sweep only, comments only, confirmation always, and never in a multi-repo run without the whole plan confirmed up front (Step 4).

### 3c. `CLAUDE.md` pointer list and the `docs/` shape

- The `CLAUDE.md` pointer list **MUST NOT** name a file the standard forbids (`documentation-§2`). Record any such pointer, and any pointer to a file that does not exist in the repo.
- Verify **root** against the standard's root doc set — the full `README.md`, the `CLAUDE.md` stub and `DEPENDENCIES.md`, plus `LICENSE` (`documentation-§7`). A missing `DEPENDENCIES.md`, or a fourth doc sitting at root, is recorded.
- Verify `docs/` against the canonical set — `ARCHITECTURE.md`, `testing.md`, `smoke-tests.md`; the five verification-and-record docs `test-cases.md`, `performance.md`, `perf-analysis/README.md`, `automated-tests/README.md` and `automated-tests/RESULTS.md`; the six **Tier 1** docs `scope.md`, `module-map.md`, `schema.md`, `settings-panel.md`, `data-flow.md` and `common-tasks.md`; plus fired **Tier 2** triggers and any **Tier 3** docs (`documentation-§3`). A surviving `docs/complexity.md`, `docs/file-index.md` or `docs/conventions.md` is a **pre-adoption finding to report**, never a missing member to create — and so is a Tier 1/2 subject filed under a non-canonical name (`data-model.md`, `saved-variables.md`, `pipeline.md`, `settings-system.md`, `wow-quirks.md`, `slash-commands.md`, `debug-console.md`, …): report the rename, do not perform it.
- **Flag missing members; do not create them** — root and `docs/` alike. Writing an `ARCHITECTURE.md` requires reading the addon's code, which this command does not do; a `DEPENDENCIES.md` must be **evidence-based** (`documentation-§7`), which means reading the scripts, the harness and the TOC, and a speculative one costs the reader's trust in the whole list; and the automated-test record is produced by running the vendored runner, which this command does not run. An empty or invented one is worse than an absent one — `/dev-copilot:sync-docs` owns the scaffolding, and the record is regenerated for a release by `/dev-copilot:wow-automated-tests`.

### 3d. The vendored quirks catalogs, one file per client

The standard carries **two quirks catalogs**, one per client: client behaviors the collection discovered the hard way, promoted upstream by `/dev-copilot:wow-harvest-standards` so no addon pays the discovery cost twice. The **Retail catalog** (today the section `client-quirks`) is vendored into `docs/midnight-quirks.md`. The **Forever catalog** (today the section `forever-quirks`, standard v2.117.0 and later) is vendored into `docs/forever-quirks.md`. Find both sections through the fetched Sections list, by what each blurb says it catalogs, and **never hard-code either filename**; the two names above say what to look for, not where. If the standard has no catalog at all, skip this step and say so: inventing a catalog from this repo's own notes is the harvest command's job, in the other direction. If it has the Retail catalog but no Forever catalog yet (a standard older than v2.117.0), run the Retail half only and say that the Forever half was skipped and why.

**Which files the addon carries is decided by its roster Clients value, never by what is on disk.** Resolve it with the helper at the plugin root (`root=` above): `python3 "<root>/scripts/roster_clients.py" <AddonFolder>`, where `<AddonFolder>` is the repo's basename. The helper ships in the plugin but finds the roster from the working directory, not from where it is installed: run it with the cwd inside the addon repo (any sibling collection checkout works too) and it reads `../WowAddonStandards/standards/ADDONS.md` beside that repo's git top-level; `KA0S_GIT=<GIT dir>` or `--roster <path>` overrides it. Exit 2 (not in the roster) or 3 (no Clients column, or an unknown value) means stop this step and say so; never guess the value. Then:

| Clients value | Files the addon carries | Catalog vendored into each |
|---|---|---|
| `retail+forever` | `docs/midnight-quirks.md` **and** `docs/forever-quirks.md` | Retail catalog, Forever catalog |
| `retail`, `retail-pending` | `docs/midnight-quirks.md` only | Retail catalog |
| `forever` | `docs/forever-quirks.md` only | Forever catalog |

Each file is **two parts**, and the split is the whole design:

```markdown
<!-- BEGIN VENDORED: quirks catalog v2.117.0 (source: WowAddonStandards) -->
… the upstream Retail catalog, whole …
<!-- END VENDORED -->

## <Addon>-specific quirks

… findings not yet promoted upstream, plus genuine one-repo residue …
```

`docs/forever-quirks.md` has the same shape. Its opening marker names the other catalog, `<!-- BEGIN VENDORED: forever quirks catalog v2.117.0 (source: WowAddonStandards) -->`, and the end marker is the same `<!-- END VENDORED -->`. Spell both markers exactly as shown: the standard describes them rather than printing them and defers the spelling to this command, so this spec is where the spelling lives. The Retail marker keeps its pre-split wording so that no existing file churns on its first revendor after the split.

- **Replace each vendored block wholesale, from its own catalog.** Same rule as `libs/LibKa0s/`: whole payload, never a subset, never a local patch, and never the other client's catalog. A local edit inside the markers is reverted silently by the next revendor, and the behavior it fixed comes back as a regression with **no cause in this repo's history**, which is the exact failure the vendoring discipline exists to prevent. If a repo has edited inside the markers, do not merge it. Report the edit verbatim, tell the user it belongs in that file's own section (where `wow-harvest-standards` will find it and promote it), and overwrite only once they have somewhere to put it.
- **Stamp each block with the version it came from.** This is the one place a standard version *does* belong in the repo. A vendored payload with no source version cannot be told stale from current, which is why LibStub minors exist. It does not contradict the no-version-stamp rule in Step 5: that rule governs the **reference**, which points at a live document and is dated by its own staleness; this is a **copy**, which is not. Both blocks of a dual-client addon carry the same version after a run, because both come from the one fetched standard.
- **Prune what has been promoted, per file.** Any quirk in a file's own section that now appears in **that file's** vendored block is duplicated: the upstream version won, and it is usually the deeper write-up, since the harvest promotes the deepest of several independent discoveries. Remove the addon's copy and say which entries you removed. Prune only against the file's own catalog. A Forever entry in `forever-quirks.md` that matches a Retail catalog entry is a Forever measurement of a shared engine behavior and is harvest evidence for the Forever catalog, so it stays.
- **Never touch an own section otherwise.** Everything below an end marker belongs to the repo. It is the harvest's input, and editing it here would let this command launder its own text into the next harvest's evidence. The one exception is a **misfiled entry** in a dual-client addon: an entry in `midnight-quirks.md`'s own section whose *Client* is `Forever`, or one in `forever-quirks.md`'s whose *Client* is `Retail`. Report it with `file:line`. On the user's explicit confirmation, move it **verbatim** to the other file's own section, because the harvest routes each finding by the file it sits in and a misfiled entry is promoted into the wrong catalog. Silence is a decline.
- **A missing required file is a mechanical create.** When the Clients value requires a file that does not exist and the standard has its catalog, creating it is one of the mechanical items. A vendored block plus an empty `## <Addon>-specific quirks` section is complete and correct, and unlike an `ARCHITECTURE.md` it needs no knowledge of the addon's code. Register it in `docs/ARCHITECTURE.md`'s `## Documentation map` Conditional table in the same pass, worded as its sibling rows are: a *Not applicable* row it had (its trigger had not fired) becomes its *Present* row, so the new file is neither unregistered nor registered twice. This is how a Retail addon that gains Forever (`retail-pending` to `retail+forever`) picks up `docs/forever-quirks.md`.
- **A Forever-only addon still holding `docs/midnight-quirks.md` (and no `docs/forever-quirks.md`) has a retired name.** For a `forever` addon that file is the pre-split name of its quirks file, and its own section already holds Forever measurements. Do not create a second file beside it. Rename it with `git mv docs/midnight-quirks.md docs/forever-quirks.md`, so the history follows the file, keep its own section byte-for-byte, and swap the vendored block for the Forever catalog under the Forever marker. Then sweep the retired name out of the repo's live docs: the `## Documentation map` row (renamed to `forever-quirks.md`; `midnight-quirks.md` then takes a *Not applicable* row naming Clients `Forever`, like any Tier 2 doc whose trigger has not fired), `CLAUDE.md` pointers, the README, `docs/*.md` prose and any doc that links the file. Excluded as usual are `libs/`, `tests/_kit/` and the frozen `docs/audits/`, `docs/reviews/` and `docs/automated-tests/` bundles, which keep the old name because it was true on their date. A hit in a code or config comment follows 3b's edit boundary. The rename and the sweep are mechanical in a single-repo run; in a multi-repo run they are confirmed up front with everything else.
- **A file the Clients value does not call for is reported, never deleted.** A `retail` or `retail-pending` addon holding `docs/forever-quirks.md`, or a `forever` addon holding both files (the rename above cannot run onto an existing `docs/forever-quirks.md`), has a file the roster does not support. Either the roster is stale or the file is, and only the user knows which. Name the file and its own-section entry count, and leave it alone.

### 3e. `docs/agent-context.md` — report, do not delete

If the file exists (under that name or any other stored copy of the context pack), record it as a compliance failure (`documentation-§3`, anti-pattern #49) and **point the user at `/dev-copilot:sync-docs`**, which owns the migrate-then-delete flow: salvage anything genuinely addon-specific into `docs/ARCHITECTURE.md` or the `CLAUDE.md` stub, then delete. Do not delete it here and do not migrate from it here. Two specs owning one destructive action is how the migration half gets skipped and real content is lost.

You **may** still fix references *to* it — a `CLAUDE.md` pointer naming it is 3c drift — but say plainly in the report that the file itself is still there and which command removes it.

### 3f. Normative claims the standard has since changed

3b sweeps forms the standard has **retired**. This sweep is the other half: a doc sentence that still *paraphrases correctly-named rules the standard has since rewritten*. It is scoped narrowly and deliberately — to statements about **which checkpoint gates on what** — because that is where the collection's docs are one template with a copy per addon, and because the rewrite is fully determined by the fetched section rather than by judgment.

Read `automated-tests-§3` ("What gates, and what only records", including its release-gate subsection) from the fetched section file and hold its current wording. Then check these locations, by name:

- **`docs/testing.md`** — its `Gates?` table (the per-suite yes/no column) **and** its "Commits are gated on…" paragraph.
- **`docs/automated-tests/README.md`** — the section headed "What gates, and what only records", including its per-suite rows.
- **root `CLAUDE.md`** — any sentence of the form "complexity — recorded, never a gate", or the same claim about `perf`.

The drift is always the same shape: a **gate statement that names no checkpoint**. `automated-tests-§3` gates lint and tests at the **commit**, and gates all four suites plus zero functions above CCN 15 at the **release**, so a bare "perf and complexity never fail a run" is now only half true and reads as the whole truth. Rewrite so every gate statement names its checkpoint — for example "…never fail a **run** and never gate a **commit**; the **tag** is gated on all four suites plus zero functions above CCN 15, judged from the run's `manifest.json`". Take the wording from the fetched section, not from this example, and change nothing about a sentence that already qualifies its checkpoint.

Record each hit with `file:line` like any other sweep item. A doc that already names both checkpoints is not a hit — do not rewrite prose that is already correct.

**One statement of this claim is out of this sweep's reach, and the report must say so.** The lead-in paragraph of `docs/automated-tests/RESULTS.md` is **generated** — the vendored runner writes it on every run (`tests/_kit/run-automated-tests.sh`, from `LibKa0s`'s `testkit/`). Editing it here would be reverted by the next run, and the record is generated besides (Step 3's note, and the hard rule below). Fixing it means re-vendoring a corrected runner from `LibKa0s` and re-running. So the report **MUST** state plainly that the `RESULTS.md` lead-in is runner-generated, that this sweep did not touch it, and that it is fixed upstream — a report that lists three fixed locations and stays silent about the fourth reads as having finished the job.

### 3g. `.gitattributes` — the line-ending policy file

This command is the one that re-syncs a repo to an **evolved upstream standard**, and `line-endings`
is new upstream, so the file it mandates is exactly this sweep's business.

Read the fetched `line-endings` section and hold its two canonical bodies. Then, per repo:

- **Does `.gitattributes` exist at the repo root?** Absent is the finding, not a neutral default
  (`line-endings-§1`).
- **Does its pin match the repo's kind?** `* text=auto eol=crlf` where the repo ships Lua to the
  client — it has a `.toc`, or a client-bound `libs/` payload; `* text=auto eol=lf` where it has
  neither (`line-endings-§2`).
- **Are both shebang carve-outs, `*.sh text eol=lf` and `*.py text eol=lf`, present?** Mandatory in
  both kinds (`line-endings-§3`).
- **Are binaries marked `binary`?** (`line-endings-§4`.)
- **Does the working tree agree with the declared pin?** One number, with the command that produced
  it:

  ```sh
  # named variables only: a dollar-digit positional in a command spec is replaced by the user's
  # argument words before the shell sees it. Paths travel NUL-separated and stay a variable (for p do
  # walks the arguments xargs hands the inner shell), never spliced into code, and each stray is one
  # NUL counted as a byte, so a name holding a tab, a quote or even a newline counts once
  git ls-files -z | xargs -0 sh -c 'for p do
    attrs=$(git check-attr text eol -- "$p" | sed "s/.*: //" | tr "\n" " ")
    text=${attrs%% *}; eol=${attrs#* }; eol=${eol%% *}
    [ "$text" = unset ] && continue               # binary: git converts nothing here
    cr=$(tr -dc "\r" < "$p" | wc -c); lf=$(tr -dc "\n" < "$p" | wc -c)
    case "$eol" in crlf) [ "$lf" -gt 0 ] && [ "$cr" -ne "$lf" ] && printf "%s\0" "$p";;
                   lf)   [ "$cr" -gt 0 ] && printf "%s\0" "$p";; esac
  done' sh 2>/dev/null | tr -cd "\0" | wc -c
  ```

  Paste it as written (`| tr '\0' '\n'` in place of the count lists the names). It asks git for `text` as well as `eol` and counts bytes rather than asking
  `file(1)`, and both halves are corrections to an earlier form of this check that over-reported by
  roughly a factor of three (`line-endings-§7`): `binary` expands to `-text` and says nothing about
  `eol`, so a marked PNG still answers `crlf` from the pin; and `file(1)` sniffs types, reporting
  `JSON text data` for a fully-CRLF JSON file and `with CRLF line terminators` when only one line ends
  CRLF — counting binaries and JSON forever while passing the half-converted file. Do **not**
  "simplify" it back toward `file(1)`.

A file holding **only** the `*.sh` carve-out with no pin above it is a hit, not a pass — it is the
near-miss `line-endings-§1` names, and the state that reads in review as already handled.

**The edit boundary, stated because this one is neither prose nor a code comment.** `.gitattributes`
is config, so it follows the CODE / CONFIG rule: **ask first, always**, showing the before and after,
including when the file is absent and would be created whole from the canonical body. One exception in
the other direction — **never renormalize here**. `git add --renormalize .` and the working-tree
re-checkout rewrite the entire tree, which is not a documentation refresh and must not ride along
inside one; report the straggler count and the two commands (`line-endings-§6`) and let the user run
them as their own change, since `line-endings-§6` requires that diff to be committed alone.

### 3h. Retired skill names

An addon's docs name the plugin's commands: the first lines of a seed contract, a documentation-map row, a how-to. When a command is renamed there is no alias, so the old name is an instruction nobody can follow. This is the one sweep here whose source is the plugin and not the fetched standard. The table is the whole list; never rename anything it does not hold.

| Retired | Now |
|---|---|
| `validate-seeds` | `wow-validate-seeds` |
| `wow-pre-release-check` | `wow-release-checklist` |
| `wow-settings-coverage` | `wow-settings` (its `coverage` part) |
| `wow-settings-rework` | `wow-settings` (its `layout` part) |
| `wow-settings-review` | `wow-settings` (its `words` part) |

```sh
git grep -nP '(?<![-\w])validate-seeds(?!\.md)|wow-pre-release-check|wow-settings-(coverage|rework|review)' -- . \
  ':!libs' ':!Libs' ':!tests/_kit' ':!docs/audits' ':!docs/reviews' ':!docs/automated-tests' \
  ':!docs/perf-analysis' ':!docs/revendor' ':!docs/test-sim' ':!docs/pre-release-checklist' ':!docs/seed-research' \
  ':!docs/settings' ':!docs/settings-coverage' ':!docs/settings-rework' ':!docs/settings-review' ':!docs/superpowers'
```

- **A hit in a prose file is mechanical**: the name changes and nothing else does, and a smoke row's Result is never touched. The usual case is line 3 of `docs/validate-seeds.md`.
- **The file `docs/validate-seeds.md` keeps its name**, and so does every link to it. Only the command was renamed.
- **The old settings folders keep their names.** `docs/settings-coverage/`, `docs/settings-rework/` and `docs/settings-review/` are frozen history. A sentence that records which command wrote one of them stays true and is left alone. A sentence that tells the reader to run the old command is rewritten.
- **A sentence that would be wrong after a plain rename is an ask-first item.** The usual one says that the pre-release check is run by `bump-version`: the old command's work is now split. `wow-pre-release` fixes, `wow-release-checklist` evaluates.
- **A hit in code or config** (a tool's docstring, a comment) follows 3b's edit boundary: reported, and changed only on confirmation, comment-only. A docstring counts as a comment here. A string the program prints or compares does not.
- Hits in a generated file (`docs/test-cases.md`) are reported, not edited: they come from a case name in the code.

## Step 4 — Show the inventory, then apply

Print the inventory before writing anything, grouped by repo and file, one line per item:

```
STANDARDS REFRESH — KickCD (standard v2.18.0, 2026-08-04)

KickCD.toc
  MISSING: ## X-Standard: line absent (documentation-§6 #1, anti-pattern #34)

README.md
  STALE:   standard badge URL uses %20 escapes (documentation-§1)
  DRIFT:   standard badge wrapped in a link to WowAddonStandards — the badge
           is not a link (documentation-§1); unwrap to the bare ![Standard](…)

CLAUDE.md
  DRIFT:   "Standards compliance (read first)" lost the stop-and-flag directive (documentation-§6 #3)
  ORPHAN:  pointer list names docs/agent-context.md

docs/ARCHITECTURE.md
  RETIRED: cites §4.2 → architecture-§5 (line 31)
  RETIRED: "the canonical quartet" → name the members inline (line 88)

docs/forever-quirks.md (Clients: retail+forever)
  MISSING: Forever catalog file absent; create with the Forever block (v2.117.0) and an empty own section

docs/midnight-quirks.md
  STALE:   vendored Retail block stamped v2.103.1, standard is v2.117.0 (replace wholesale)
  MISFILED: own-section entry with Client: Forever (line 248), move verbatim to forever-quirks.md? (needs your confirmation)

docs/testing.md
  CHANGED: Gates? table and "Commits are gated on…" state no release checkpoint (automated-tests-§3, line 24)

.gitattributes
  MISSING: no pin — file carries only "*.sh text eol=lf" (line-endings-§1, line-endings-§2)
  STRAYS:  9 tracked files disagree with the declared pin, from
    git ls-files -z | xargs -0 sh -c 'for p do attrs=$(git check-attr text eol -- "$p" …); …; done' sh | tr -cd "\0" | wc -c
    (reported only — renormalization is the user's own commit, line-endings-§6)

CODE / CONFIG — comment-only, needs your confirmation before anything is written
  core/Constants.lua:11        RETIRED:  cites §3.4 → architecture-§4
  settings/Slash.lua:199       MALFORMED: "slash-commands-§:" — no section number at all
  settings/OptionsSetup.lua:43 OUT-OF-RANGE: "options-ui-§41" — options-ui.md carries §1–§18
  .luacheckrc:1                RETIRED:  cites §7.2 → testing-§7
  Notation sweep: 39 hits, from
    grep -rEn '§[0-9]+\.[0-9]' . --exclude-dir=.git --exclude-dir=libs --exclude-dir=_kit \
      --exclude-dir=audits --exclude-dir=reviews --exclude-dir=automated-tests
    (30 further hits live inside frozen docs/automated-tests/ bundles and are excluded as evidence)

FLAGGED (not changed here)
  docs/automated-tests/RESULTS.md lead-in states the same gate claim, but it is runner-generated
    (tests/_kit/run-automated-tests.sh) — out of this sweep's reach; fixed by re-vendoring a
    corrected runner from LibKa0s and re-running
  docs/agent-context.md exists — run /dev-copilot:sync-docs to migrate and delete it
  docs/smoke-tests.md absent — canonical member missing; /dev-copilot:sync-docs scaffolds it
  DEPENDENCIES.md absent at root — required by documentation-§7 (anti-pattern #50); it must be
    written from this repo's own evidence, so /dev-copilot:sync-docs owns it, not this command
  docs/automated-tests/RESULTS.md absent — required by automated-tests-§4; regenerated at release by
    /dev-copilot:wow-automated-tests, never written here
```

Then apply:

- **Apply automatically, in prose files only** — the mechanical items, where the correct output is fully determined by the fetched standard and no repo prose is lost: the `X-Standard:` URL (adding the field in its correct TOC position, or correcting it), the README badge URL **and unwrapping a linked standard badge to the bare image** (the wrapper is deleted; the image markdown is untouched, so no repo prose is lost), notation and filename rewrites, retired-label rewrites, **the 3h retired skill names in prose**, **the 3f checkpoint-qualification rewrites** (the correct sentence is fixed by `automated-tests-§3`; a gate statement gains its checkpoint and loses nothing the repo wrote), **adding** a missing `## Standards compliance (read first)` section verbatim from the canonical wording, and the 3d quirks-file items: refreshing each vendored block, creating a required per-client file with its `## Documentation map` row, and, in a Forever-only addon, the `git mv` of `docs/midnight-quirks.md` to `docs/forever-quirks.md` with its retired-name sweep. A misfiled own-section entry is never mechanical: it moves only on confirmation.
- **Ask first** — anything that overwrites the repo's own words. Replacing prose in an existing `Standards compliance` section that has drifted, rewriting a sentence whose intended meaning is ambiguous, and any retired-notation hit whose target you could not resolve with confidence. Show the before and after and let the user decide.
- **Ask for every code and config hit, always** — every 3b or 3h hit outside a prose file, however mechanical it looks. Present the whole `CODE / CONFIG` block, confirm once, then apply **comment-only** edits (see 3b, *The edit boundary*). No confirmation, no edit: an unanswered prompt is a decline, not a default. Out-of-range and malformed references are shown with the reference as written and the file's real section range, and are **not** rewritten to a guessed target even after confirmation — the user names the target or the item stays flagged.
- **Ask for everything** when more than one repo is in scope. In a multi-repo run nobody is watching each repo, so nothing applies silently there — confirm the whole plan up front, then run it.

Use `Edit` for surgical changes. Only `Write` a whole file when adding one that does not exist, which for this command means nothing under `docs/` except a per-client quirks file that 3d requires and the repo lacks.

**Write the DECLARED line ending, not the observed one.** Ask git what the repo declares for the file — `git check-attr eol -- <path>` — and write that: CRLF in a client-bound repo, LF in one that ships nothing to the client (`line-endings-§2`). Do **not** simply mirror what the file currently has: a file whose endings disagree with the declaration is a **straggler**, and faithfully preserving it re-blesses the defect this sweep just reported in 3g. The plugin's line-ending hook normalizes to whatever the repo declares, in either direction, but writing the right ending first keeps the diff to the lines that actually changed. Where nothing is declared, preserve what is there.

## Step 5 — Report

Per repo:

- Files changed, with a line-count delta each.
- Items applied, items deferred by the user, and items **flagged for another command** (with the command named).
- Anything you could not reconcile — an unresolvable section reference, a doc whose intent was ambiguous — stated plainly rather than resolved by guess.
- **The 3b sweep's command and its count**, verbatim, so the number is reproducible rather than asserted (`documentation-§6`'s reporting shape) — one rolled-up line for the retired-notation half, plus the exclusions and, where any exist, how many hits were left standing inside frozen `docs/audits/`, `docs/reviews/` and `docs/automated-tests/` bundles **on purpose**. A count with no stated scope is not a count.
- **The 3g line-ending state**: whether `.gitattributes` exists, whether its pin matches the repo's kind, whether the `*.sh` and `*.py` carve-outs and the binary markings are present, and the **worktree straggler count with the command that produced it** — as one rolled-up line, never a file list. Say explicitly that renormalization was **not** performed here and name the two commands that do it, so the count does not read as fixed.
- **The 3h sweep**: its count, what was renamed, and what was left alone as history or left for an answer.
- **Every out-of-range and malformed reference, individually**, whether it was corrected or left flagged — these are `documentation-§6`'s MUST-fix half and the one part of this sweep that never rolls up.
- **Every code or config hit**, split into applied-after-confirmation and declined, and the fact that each applied one was comment-only.
- **The 3d quirks state, per file**: the Clients value the helper printed, each required file and its block's stamp before and after, any file created or renamed (`git mv`) and the retired-name hits swept, entries pruned as promoted, misfiled entries moved or declined, and any file present that the Clients value does not call for.
- **Whenever 3f changed anything**: the sentence that the `docs/automated-tests/RESULTS.md` lead-in carries the same gate claim, is **runner-generated**, was therefore **not** swept, and is fixed by re-vendoring a corrected `tests/_kit/run-automated-tests.sh` from `LibKa0s` and re-running. Say it even when the repo's `RESULTS.md` is currently absent.

Then, once for the run:

- **The standard version resolved** — the version and date from the top of `STANDARDS.md` (e.g. `v2.17.1, 2026-08-03`), so the run is reproducible.
- A reminder to review the diffs and commit. This command does not commit.

**Do not write the standard version into any repo file — except each vendored quirks block's own stamp (Step 3d).** A version stamp attached to the *reference* is a fact that goes stale the moment the standard moves, silently and invisibly, so it belongs in the run's report where it is read once, at the moment it is true. A version stamp attached to a *vendored copy* is the opposite: it describes the copy, which genuinely is that version, and without it nobody can tell a current block from a stale one.

## Hard rules

- **Documentation only, with exactly two named exceptions.** Never edit `.lua`, `.xml`, or any code. The exceptions are:
  1. The `.toc`'s `## X-Standard:` field — documentation living in metadata. Leave every other TOC field alone.
  2. **A 3b standards-citation correction, or a 3h retired skill name, in a comment, after the user confirms it.** A citation is bound by `documentation-§6` wherever the repo authored it, including code and config, so the sweep must be able to see those files; this exception is what lets it also fix them, and it is fenced on all four sides — **these two sweeps only** (never any other drift this command notices in code), **comments only** (a string literal, a key or a value is reported, never edited), **explicit confirmation every time** (silence is a decline, and a multi-repo run confirms the whole plan up front), and **never a guessed target** for an out-of-range or malformed reference. Everything else in code stays untouched and gets reported. The rule's purpose — that an agent licensed to rewrite every repo's `CLAUDE.md` cannot also reach into `.lua` — is intact: this exception cannot reach a line that runs.
- **Never write the standard's rules into the repo.** No copy of `STANDARDS.md`, no section files, no context pack, under any name. What lives in the addon is the reference, the canonical `CLAUDE.md` block the standard itself prescribes, and the vendored quirks blocks, one per client the addon supports — those blocks are the *only* upstream text carried in, each carried whole or not at all and each from its own client's catalog.
- **Never merge inside the vendored quirks markers.** Replace each block wholesale from its own client's catalog; a local edit found inside one is reported and relocated to that file's own section, never quietly preserved and never quietly overwritten.
- **Carry exactly the quirks files the roster Clients value calls for.** `retail+forever` carries `docs/midnight-quirks.md` and `docs/forever-quirks.md`, `retail` and `retail-pending` carry `docs/midnight-quirks.md`, `forever` carries `docs/forever-quirks.md`. A Forever-only addon's `docs/midnight-quirks.md` is renamed with `git mv`, never copied and never deleted; a file the value does not call for is reported, never deleted. An unresolvable Clients value stops 3d rather than being guessed.
- **Never edit an addon's own quirks section.** It is `/dev-copilot:wow-harvest-standards`' input. The only changes permitted below an end marker are removing an entry that has since been promoted into that file's own catalog, which is reported, and moving a misfiled entry verbatim to the other client's file on the user's confirmation.
- **Never create missing `docs/` members, and never create a missing root `DEPENDENCIES.md`.** Flag them; `/dev-copilot:sync-docs` scaffolds them from the repo's own evidence.
- **Never hand-edit the automated-test record or `docs/test-cases.md`.** They are generated. Correcting a retired section reference in their header text is allowed; touching a number is not, and a hand-edited complexity report reads as measured when it is not (`performance-§10`, anti-pattern #51). This command does not run `lizard`.
- **Never delete `docs/agent-context.md`.** Report it and name the command that removes it.
- **Never touch `docs/audits/<date>/`, `docs/reviews/<date>/` or `docs/automated-tests/<stamp>/`.** All three are frozen history — they record what was true on their date, against the standard of their date, and rewriting their notation falsifies the record. This holds even when they use retired forms; that is what a dated artifact is *for*. **All three are excluded from the 3b sweep, and the third is the one that gets forgotten**: one roster addon carries 30 `§N.M` lines inside its automated-test bundles, so a sweep that reaches zero without this exclusion reached zero by corrupting evidence. If a repo's notation count will not go to zero, check what the surviving hits are *in* before assuming the sweep is unfinished.
- **Don't bump the version, don't commit, don't push.** (The one exception to "don't commit" is *Orchestrated mode*.) Version bumping is `/dev-copilot:bump-version`'s job; pushing is `/dev-copilot:finalize`'s alone.
- **Don't sync docs against code.** Count claims, slash parity, dead exports and module maps are `/dev-copilot:sync-docs`'s. If you notice such drift, mention it in the report and name that command; do not fix it here.
- **Never hard-code a section filename.** Discover every one from the fetched `STANDARDS.md` Sections list.
- If this file and the fetched standard ever disagree about what the reference must contain, **the fetched standard wins**.

## Orchestrated mode

`orchestrated` in the arguments means an orchestrator's chain runs this command in a subagent, for the repo at cwd. Read *Orchestrated mode* in `<root>/orchestration/CONTRACT.md` (`<root>` is the detector's `root=`) and follow it; this section says what it means here. Running the orchestrator is the owner's ask for local commits on the work branch, never for a push. Without the word, nothing in this section applies.

**Does the last run still hold?** The step holds when the three references are present, the quirks stamps name the current standard and no answer is waiting (`prerelease.py holds --step standard`).

**Applied without asking:** everything Step 4 lists under *Apply automatically, in prose files only*, including the required quirks file, its rename in a Forever-only addon and the retired skill names in prose.

**Each of these is a question instead of a prompt,** and is left as it was until the answer comes:

| What | `id` | `kind` |
|---|---|---|
| Drifted wording in the *Standards compliance* section, an ambiguous sentence, a retired reference with no certain target | `STD:<file>:<the reference or a few words>` | `docs` |
| A citation or a retired skill name in a code or config comment. Group one kind of hit in one question, with every `file:line`. | `STD:comments:<the name or citation>` | `docs` |
| A missing or wrong `.gitattributes` | `STD:gitattributes` | `other` |
| A misfiled quirk, or a local edit found inside a vendored block | `STD:quirks:<entry title>` | `docs` |

- Give the `before` and `after`. An out-of-range or malformed reference has no `after`: ask the owner to name the target, and never guess one.
- `changes_files` is true. `blocks_release` is false.
- A vendored block with a local edit is not overwritten until its question is answered.
- **Never use `kind: code` here.** That would send the answer to another step, and a comment-only fix belongs to this one.

**Answers** filed under this step are carried out inside the same fences: comments only, and only the text the owner named.

**What this command only flags** (a missing doc, a surviving `docs/agent-context.md`, a file the Clients value does not call for) goes in `summary` with the command that owns it. The line-ending renormalization is the owner's own commit, so it goes under `owner_only` with its two commands. An unresolvable Clients value stops 3d alone; say so.

**Commit** the files this run changed, by name, in one commit, once the addon's gate is green. A suite may read the README or the docs, so run the gate even though nothing here is code. If the standard cannot be fetched, return `failed` and change nothing.
