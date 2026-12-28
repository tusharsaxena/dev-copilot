---
description: Check that a Ka0s addon's debug trace and diagnostics report can explain a bug from a pasted log, and are short enough to read, then close the gaps the owner rules in. check (the default, read-only on addon code) lists the addon's main flows and decision points, maps every debug line and every diagnostics section to one, measures the lines a normal session prints and the size of the report, and lists what is missing, what is unsafe and what is noise, each with file and line, against the fetched standard (debug-logging, cited, never copied). It writes a dated bundle, docs/debug-coverage/<YYYY-MM-DD>/, and stops for rulings. fix adds, merges or removes the approved lines through the shared LibKa0s-DebugLog-1.0 console, test first, proves that nothing is built or printed while debug is off, updates docs/debug.md, adds smoke rows with blank Results and measures again. A LibKa0s mode covers the library's own lines. wow-pre-release runs it as its debug step. Scope is the repo at the cwd, named addons, or all. Commits only when passed commit, or in a chain.
argument-hint: [check | fix] [DC-<n>...] [all | <Addon>... | LibKa0s] [focus] [commit]
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, WebFetch, AskUserQuestion]
---

Make an addon's debug output good enough to explain a bug, and quiet enough to read.

Two outputs are checked together, because one pasted log carries both: the **trace** (`/<slash> debug on`, what the
addon did) and the **diagnostics report** (`/<slash> diagnostics`, what it was working with). Debug lines are written
when a feature is built and rarely looked at again. So a flow fails in game and neither output says why, or the line
that says why is buried under hundreds that do not matter.

- **`check`** (the default) is read-only on addon code. It writes a bundle and stops for the owner's rulings.
- **`fix`** builds the approved rows and nothing else.

`$ARGUMENTS` (free text, every part optional):
- **`DC-<n>`**, with `fix` and one addon: the rows of the newest bundle to build. The owner naming a row is the
  ruling. Without rows, `fix` builds what the bundle's `04_PLAN.md` records as approved, or what the owner approved in
  this conversation.
- **Scope.** Nothing means the repo at the cwd. Addon folder names, as the roster writes them, mean those checkouts.
  `all` means every addon in the roster. `LibKa0s` means the library, in *LibKa0s mode*; `all` never includes it.
- **A focus** (a flow, a window, a file, `trace`, `diagnostics`, `forever`) narrows the findings. The flow list still
  covers the whole addon.
- **`commit`** commits at the end of the step. Without it nothing is staged: Ka0s addon `CLAUDE.md` files forbid
  committing unasked.
- **`orchestrated`** and **`rulings=<file>`** mean a chain runs this command; see *Orchestrated mode*. They are not a focus.

## Keep it apart from its neighbors

| Command | Owns |
|---|---|
| `/dev-copilot:wow-standards-audit` | **Grading the addon against the whole standard.** It checks that the console is wired and samples the coverage. This command walks every flow. A gap the newest audit already lists is linked to that row and not asked twice. |
| `/dev-copilot:review` | **Bugs.** A flow that goes wrong is reported here as a side finding, never fixed. |
| `/dev-copilot:wow-test-sim-mode-data` | **What test mode and the simulator show.** This command only checks that the trace says when they are on. |
| `/dev-copilot:wow-perf-analysis` | **What the addon costs in play.** This command proves only that debug code does nothing while debug is off. |
| `/dev-copilot:wow-revendor-libka0s` | **The library's own lines and the console.** A gap there is a `LibKa0s` finding, never a patch under `libs/`. |
| `/dev-copilot:wow-release-checklist` | **The release verdict.** It reads this command's newest bundle for releasing-§2.B18 and releasing-§2.W7. |

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no target** — print exactly this and stop: "`/dev-copilot:wow-debug-coverage` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`, `kind=addon`** — continue. With no target named, the target is this repo.
- **`profile=wow`, `kind=library`** — continue in *LibKa0s mode*.
- **Any other kind** — with a target named, continue against the named sibling checkouts. With none, say that this command checks an addon or the library, that it takes addon names, `all` or `LibKa0s`, and stop.

## Scope

Resolve each named target as a sibling checkout `../<Folder>` of the repo the command runs in. For `all`, read the
folders from the roster, never from a list you remember:

```sh
roster=../WowAddonStandards/standards/ADDONS.md
sed -n '/^## In-scope addons/,/^## Ka0s-owned/p' "$roster" |
  sed -nE 's/^\| [^|]+ \| `\.\.\/\.\.\/([A-Za-z0-9]+)\/` \|.*/\1/p'
```

A named folder that is not in the roster (and is not `LibKa0s`) is refused by name; the rest still run. Run the profile
check against each target. With several, check them one after another, each with its bundle in its own repo, then show
all proposals together. `fix` starts on a target only once that target's rulings are recorded. A commit never spans
two repos.

## Step 0 — Read what the check needs

**The standard.** The rules are living. Fetch them, never work from memory, and **never write their text into the
addon**. Cite them as `filename-§N`.

- **`standards/STANDARDS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/standards/STANDARDS.md>

Follow its Sections list and fetch these sections whole: **`debug-logging`** (the subject), **`releasing`** (what
blocks a release), **`events-frames-taint`** (secret values), **`performance`**, **`preview-mode`**, **`slash-commands`**,
**`clients`**, **`client-quirks`**, **`forever-quirks`**, **`testing`**, **`documentation`** and **`anti-patterns`**.
Discover each file by **following the Sections list**; never hard-code a section's filename. Use
`curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>`, save to the session
scratchpad and `Read` the saved file. A sibling `../WowAddonStandards` checkout may stand in only when it is clean and its
HEAD equals `git ls-remote origin master`. WebFetch is a lossy last resort. **If the standard cannot be resolved, stop.**

The parts this command leans on, as numbered in standard v2.151.0 (check each number in the fetched text):
debug-logging-§1 (the console's gates), §4 (the sink, and the library's own lines), §8 (coverage, the diagnosis
checklist, and flows left untraced on purpose), §9 (one summary per pass, quiet steady state), §10 (settings
changes), §14 (the diagnostics report), §15 (reports go to the console); releasing-§2.B18 and releasing-§2.W7;
anti-patterns #90 and #91.

**The addon.**
- Its `CLAUDE.md`: the commit gate and the conventions.
- `docs/debug.md`, with `## Not traced on purpose` when it has one. A flow listed there is ruled, not missing.
- `docs/ARCHITECTURE.md` → `## Documented deviations`. A ratified row is not a finding.
- The newest `docs/debug-coverage/<date>/`. A finding that is still there **keeps its id**, and a row the owner ruled
  against is not raised again unless the code it describes changed.
- The newest `docs/audits/<date>/`, its debug-logging rows.
- The library's descriptors and lines at the vendored tag (the `CLAUDE.md` provenance line): the `DebugLog`, `Slash`,
  `Options`, `Launcher` and `Lifecycle` documents under `docs/api/`, read with `git -C ../LibKa0s show <tag>:<path>`,
  never from the working tree. They say which lines the library writes, so the addon must not.
- Its clients: `python3 "<root>/scripts/roster_clients.py" <AddonFolder>` (`<root>` is the detector's `root=`). They
  decide which client profiles the gate and the measurement run under. Code for a client the addon does not ship is out of
  scope; say which.

## Step 1 — `check`

Work from the code. Docs can lag it. Leave out `libs/`, `tests/`, `tools/` and `docs/`.

### 1.1 The flows

One row per flow and per decision point, in the player's words, with `file:line`:

- **Events in**, and for each: what was recorded, what was skipped, and why.
- **The core flow**, the addon's reason for existing, to each place it can end. Every early return, guard and "nothing
  found" is an end. "Nothing happened" is what most bug reports say.
- **Messages sent**, settings writes, data the player deletes, migrations, retention.
- **Timers**, held work and its flush, hooks installed and what they decide.
- **Lifecycle**: enable, stand-down, combat, loading screens, an optional addon found or missing, errors a `pcall` caught.
- **Views**: windows opened, tabs changed, lists recomputed.
- **Modes** that change what is shown: test mode and sim mode.

Mark each **main** or **minor**. A flow is main when debug-logging-§8 names its class: lifecycle, the core capture or
compute flow with its not-recorded decisions, data mutations, a view's opening and recompute, settings changes. Items of
the diagnosis checklist, a refusal in a side feature and a rare branch are minor unless a main flow cannot be followed
without them.

### 1.2 The lines and the sections

```sh
git grep -nE '\b(Debug|DebugOnce|DebugChanged|DebugAtEnable)\(|DebugLog[:.]Add\(|DebugLog[:.]Report\(|\bdebug(AtEnable)? *=' \
  -- '*.lua' ':!libs' ':!Libs' ':!tests' ':!tools' ':!docs'
git grep -nE 'diagnostics *=|BuildDiagnostics|initSummary' -- '*.lua' ':!libs' ':!Libs' ':!tests' ':!tools' ':!docs'
```

Then find the addon's own wrappers and local names for the sink (`local Debug = NS.Debug`, a `say` or `trace` helper),
and grep those too. Record every debug line (`file:line`, tag, text, what fires it, how often) and every diagnostics
section (its name and what it prints). Map each to a flow. Add the lines the library writes for the addon, with the
descriptor field that turns them on.

A line that maps to no flow is noise, or it shows a flow 1.1 missed. A flow that no line maps to is missing.

### 1.3 Read each line as someone who was not there

For each main flow, write the lines a failed run would print and ask: **could I say what happened, and why, from these
lines and the report alone?** Do the same for the addon's five most likely bug reports. Take them from its open and
closed bugs (`gh issue list --repo <slug> --label bug --state all --limit 100`, read-only; say so when `gh` is not
there) and from its CurseForge comments in `../Ka0sAddonsCommonTasks/journal/curseforge/`, where that checkout exists.

### 1.4 Measure it

Headless, with the addon's own loader, mocks and file lists (`tests/run.lua` shows how they are put together). Write the
script in the session scratchpad, never in the repo, and run it from the addon's root:
`~/.claude/dev-copilot/bin/ka0s-bounded lua <scratch>/measure.lua`, once per client the addon ships
(`KA0S_KIT_CLIENT=forever` for WoW Forever). It turns logging on and plays **one normal session**:

1. login and enable, then `debug on`;
2. each main flow once with a normal result, and once with each way it can end in nothing;
3. each window and tab opened once, one setting changed, combat entered and left, stand-down and stand-up;
4. every repeating path run 100 more times with nothing changed, counted apart: this is the steady state;
5. the diagnostics report, built with sample data and again while stood down.

Record the console lines per step (`NS.DebugLog.buffer`), the total for steps 1 to 3, the total for step 4 (it should be
0), and the report's lines per section and in all, against `lib.DIAG_MAX_LINES`. Then run steps 1 to 4 with logging
**off** and record that the buffer stays empty and that no debug string was built: count the `string.format`,
`table.concat` and `tostring` calls made on the way to a debug call. These are counts from fakes; say so. Test mode and sample-data
builders often call the same store functions as the player. Play them apart, and check that a new line in a store function
does not appear for actions nobody took. A flow the
mocks cannot play is listed as not measured, never guessed.

Run the addon's commit gate once too, through the bounded runner, for every client profile. A red gate is reported and
`fix` waits for it.

### 1.5 The findings

One row per finding. Join lines with one cause (one loop, one handler) into one row.

| Kind | What it is | Blocks a release |
|---|---|---|
| `missing` | A flow, a refusal or an early return with no trace; a line that does not give its reason or its values; state a bug report needs that the report leaves out (debug-logging-§8, §10, §14). | **Yes** when a **main** flow has no line, or can end in nothing with no line that says why. Otherwise no. |
| `unsafe` | A value that may be secret and is formatted, joined or compared outside the library's safe path. Work done while debug is off: a string, a table or a loop built before the gate. Personal data no bug report needs, such as a BattleTag or the text of a private message. Character and realm names are not personal data here: debug-logging-§14 redacts nothing a maintainer needs. | **Yes**, always |
| `noise` | A line per item, frame or event where one summary per pass would do; a steady state that is not quiet; a repeat of a line the library or another module already writes; a diagnostics section nobody would read (debug-logging-§4, §9, §10). | No |

Each row carries:
- **`DC-<n>`**, its number in this bundle, and its **stable id**, built from the thing itself and never from a line number:
  `DEBUG:<kind>:<file>:<function>`, with `:<what>` added when one function has more than one, or
  `DEBUG:<kind>:diagnostics:<section or state>` for the report. A row that spans several files takes the first place in
  the flow. A settings write whose value prints badly is `DEBUG:missing:<file>:<function>:<settings path>`. A finding carried over keeps the id it was first given.
- the flow, `file:line`, the rule, and whether it blocks;
- **before and after**: the line as it reads now and as proposed, with its tag and an example with values in it;
- how often it fires in play, and what it adds to or takes from 1.4's counts;
- the test that will pin it, and the clients it applies to;
- the audit row that already lists it, if there is one.

Every `missing` proposal has to pass the `noise` test as well: one line per event, on change for a repeating path, built
behind the gate. Do not trade a gap for a flood.

**A flow may be left untraced on purpose.** Which side flows are worth a line is the addon's own call. Propose that where
a trace would not help, with the reason; once the owner agrees, `fix` writes it in `docs/debug.md`. An `unsafe` row has
no such way out.

Library findings (a library line that is missing, repeated or unsafe) go under `## For LibKa0s`. Bugs go under
`## Side findings`. Neither is fixed here.

### 1.6 The bundle

`docs/debug-coverage/<YYYY-MM-DD>/` (`-2`, `-3` when today's exists; an earlier bundle is never edited, its `04_PLAN.md`
excepted while it is open):

| File | What it holds |
|---|---|
| `01_INVENTORY.md` | `- **Standard:** v<version>` (the helper reads this line), `- **Evaluated:** <full sha>`, the clients, the vendored LibKa0s tag, the flows, the lines and the sections |
| `02_COVERAGE.md` | The coverage table (each flow with its lines, sections and what is not covered), the bug reports tried in 1.3, the counts of 1.4 per client, and the measuring script in a fenced block, so that the same session can be played again |
| `03_FIX_LIST.md` | The findings, the blocking ones first, or `Nothing to fix.` Then `## For LibKa0s` and `## Side findings` |
| `04_PLAN.md` | `Status: awaiting rulings`, then `building`, then `closed`. The rulings with their dates, and a ledger: row, id, ruling, test, smoke row, commit. With nothing to fix it is `closed` from the start. |

Files 01 to 03 are frozen once the owner has ruled. Then:

- **Register the store once** in `docs/ARCHITECTURE.md`'s `## Documentation map`, as a frozen directory, never per bundle.
- **Write US English.** The kit's prose gate reads this folder until the library's list of frozen stores names it. Quote no
  code line that would fail it; cite the `file:line`.
- **Run the commit gate again** with the bundle in place. In a checkout that pins CRLF, `rm` each new file after its commit
  and `git checkout -- <file>`, so that the line-ending test reads the right bytes.

### 1.7 Show it, and stop

In chat: what the log could not explain, in a few sentences; the counts; the fix list with before and after, blocking
rows first and a recommendation for each; then the library and side findings. Ask with AskUserQuestion, grouped, "take
all recommendations" first. Record each ruling in `04_PLAN.md`. **Then stop.** `check` never edits addon code.

## Step 2 — `fix` (approved rows only)

**A row with no ruling is never built.** The tree must be clean, this bundle excepted: otherwise list the files and
stop, and never stash or discard. When Lua changed since the bundle's `Evaluated:` commit, check the changed files
again first: the bundle's last commit will count as the new starting point. Stay on a feature branch that was made for this work; from the default branch create
`feat/<YYYY-MM-DD>-debug-coverage`. Read each cited line again first. A finding that is already gone is recorded with
the line that shows it. A row that now needs more than debug code (a behavior change, a stored value, a new setting) goes
back to the owner.

For each row:

1. **The test first,** seen failing for the reason the row gives, with a `-- red under:` comment (testing).
   - *missing:* play the flow to that end with logging on; the line is there, with its reason and its values.
   - *noise:* play the pass with many items, or 100 times unchanged; the number of lines stays at one, or at none.
   - *unsafe:* feed the path a secret from the kit's `tests/_kit/secrets.lua`, or play it with logging off and count what
     was built. A plain number proves nothing about a secret.
   - *Every row:* with logging off, the path writes nothing and builds nothing.
2. **The change,** through the shared console only: `NS.Debug` for an event, `DebugChanged` or `DebugOnce` for a repeating
   path, `DebugAtEnable` for a state line at login, a section in the addon's own diagnostics function for state. Pass
   the values as arguments and never build the text before the call. Never write a new console, buffer, gate or
   formatter, and never put trace output in chat. Never write a line the library already writes: pass it the sink
   instead (debug-logging-§4). Trace lines are plain English and do not go through the locale table.
3. **The docs, in the same commit.** `docs/debug.md`: its tags, its sections, and a row under `## Not traced on purpose`
   (the flow, the reason, the date of the ruling). Regenerate the test inventory and counts when cases changed.
4. **A smoke row** in `docs/smoke-tests.md` for what only the game can show, such as a secret value in combat, a line on
   the other client or a quiet console over a real dungeon. One row may cover several fixes. Its **Result is blank**.
   Never mark one.
5. **The gate,** exactly as `CLAUDE.md` writes it, through `~/.claude/dev-copilot/bin/ka0s-bounded`, under every client
   profile the addon ships. 0 failed, 0 warnings, and the perf scenarios inside their ceilings. A row that adds lines to
   the diagnostics report can outgrow that report's own ceiling: move it in this commit, to just above the new figure,
   with the old and new numbers in the commit body and wherever the addon records them. Never move another ceiling.
   Then the complexity suite, because a branch around a trace line counts too:
   `~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh --suite complexity --no-bundle`, with no
   function above CCN 15.
   Keep each file's line endings (`git check-attr eol <path>`). Never edit `libs/` or `tests/_kit/`.
6. **The ledger row.** With `commit`, one commit per row, or one for rows that share a file. The subject starts with the
   row's number: `DC-3: say why the popup found nobody`.

**Then measure again,** with the same script and the same session. Write the counts beside the old ones in `04_PLAN.md`:

| | Before | After |
|---|---|---|
| Lines in a normal session | | |
| Lines in a steady state of 100 passes | | |
| Lines in the diagnostics report | | |

A higher total is fine when each new line answers something the log could not. Say which ones raised it. Read the main
flows once more as 1.3 does, and say what the log can now explain. Set `Status: closed` when no approved row is left.
**The commit that updates the bundle comes last.** A later run counts code changes from it.

Report the rows built and handed back, the counts, the gate per client, the smoke rows owed, and the findings for
`LibKa0s`. Never push or merge.

## LibKa0s mode

The subject is what the library writes, through the sink a host hands it, and the console and report it draws. Read
`LibKa0s/` in the working tree, and read "addon" as "library". What changes:

- **The flows** are the decisions only a module can see: a refusal, a held or flushed act, a lifecycle edge, a callback
  that raised, work given up after retries. For each, check that the module takes a `debug` field, writes one line, and
  stays silent without it. The settings writes of `Schema` and the library's half of the diagnostics report count too.
- **Unsafe** weighs more here: a line in the library runs in every addon.
- **Noise** is judged in a host. Play the session in one roster addon that uses the module.
- **There is no `docs/debug.md`.** A flow left untraced on purpose is said in the module's API document.
- **`fix` follows the library's `CLAUDE.md` and `docs/releasing.md`:** its gate, the minor of each file changed, the API
  documents, the changelog. It never tags, and no addon has the change until its next re-vendor.
- No smoke file means no smoke rows. Name the in-game checks for the owner in the report.

## Orchestrated mode

With `orchestrated` in the arguments, `/dev-copilot:wow-pre-release` runs this command as its `debug` step in a
subagent, for the addon at the cwd. Read *Orchestrated mode* in `<root>/orchestration/CONTRACT.md` and follow it, and
return the result block. Running the chain is the owner's ask for local commits on the work branch, never for a push.
What is particular to this command:

- **Does the last run still hold?** Ask `prerelease.py holds --step debug`. It holds only when no answer is waiting, no
  commit since the newest bundle changed Lua that the check reads (comments, the `sim` step's sample data and a version
  bump aside), and the standard's `debug-logging` section still reads as it did for that bundle.
- **Answers first.** Build the rows whose answers are filed under this step, as Step 2 says, on the branch the chain
  chose. Mark each one applied in the same commit, and record every answered row in its bundle's `04_PLAN.md`. An answer that
  says the flow is not a main one, or need not be traced, is carried out by its row in `docs/debug.md`.
- **Then run the whole check again** and write a new bundle: an accepted code fix or a re-vendor may have added a flow
  since. That bundle is the last commit of the step, and its counts are the *after* counts. With no answer waiting, the
  check is all there is.
- **Each finding is a question,** saved with `questions add --step debug`: the stable id, `kind: debug`, so that the
  answer comes back to this step, the line before and after, a recommendation, `changes_files: true`, and
  `blocks_release` as 1.5 says. Never use `kind: code` here: it would send the answer to the `fixes` step.
- **A finding the newest audit already lists is not asked again.** Name the audit row beside it in `03_FIX_LIST.md`. It
  counts as open until the code is fixed.
- **A library finding** is `kind: other` with `changes_files: false`. A yes means reporting it on `LibKa0s`, which the main
  session does. It never
  blocks.
- **A finding that is gone** is removed with `questions applied --id <id> --gone`.
- **A red gate** before or after a fix returns `failed` with the output. A row that cannot be built as approved comes
  back as a new question, `<id>:followup`, and the approved one stays open.
- **`owner_only`** lists the smoke rows added, each with its `file:line`.

## Hard rules

- **Never build a row the owner has not approved,** and never answer for them.
- **Evidence or it is not a finding.** Each has a `file:line`, and each count says how it was made.
- **Never mark a smoke check.**
- **Never push, merge, tag or bump,** and write nothing on GitHub.
- **Never edit `libs/` or `tests/_kit/`** in an addon.
