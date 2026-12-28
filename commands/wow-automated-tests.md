---
description: Run the addon's full automated-test battery through the vendored runner and record it — lint, headless tests, offline perf scenarios and lizard complexity — writing a frozen bundle to docs/automated-tests/<YYYYMMDD-HHMMSS>/, rolling the run into RESULTS.md, and writing the ANALYSIS.md write-up. trial runs the four suites and writes nothing. release=X.Y.Z makes an addon's release bundle: a trial first, then the recorded run judged against the release gate (all four suites pass, zero functions above CCN 15), with the sample data re-look in its write-up. Commits its bundle only with commit. Fetches the living AUTOMATED_TESTS.md playbook from the standards repo.
argument-hint: [trial | release=X.Y.Z] [clients=<value>] [commit] [suite or label, in words]
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, WebFetch]
---

Run and **record** the addon at the cwd's automated tests.

This is the recorded, four-suite run. For the fast green gate — lint and tests only, writing nothing
— use `/dev-copilot:run-tests`, or the runner's own `--suite lint --suite tests --no-bundle`.

`$ARGUMENTS`, every part optional:

- **Nothing:** the recorded run, Steps 0 to 5 as written. It gates on nothing but lint and tests.
- **`trial`:** all four suites, nothing written: no bundle, no `RESULTS.md` row, no write-up (*Trial*, below).
- **`release=X.Y.Z`:** the release battery of an addon, for the version it is about to become
  (*Release mode*, below). It runs before the bump, on the commit the release is cut from.
- **`clients=<value>`** (`retail`, `retail+forever`, `forever`): the addon's Clients value, used **only** when
  the roster has no row for it, as for a new addon. When the roster has one, the roster wins; say so when
  they differ.
- **`commit`:** commit the bundle and the `RESULTS.md` change, alone and by name, on the current branch. Without
  it they stay uncommitted for the user to review.
- A subset of suites or a label may be asked for in words (Step 2). Neither goes with `trial` or `release=`.

`trial` and `release=` do not go together.

Everything here runs **outside** the game client. An **in-game** capture — the report and the JSON
dump a player copied out of the client after a `/<slash> perf` run — is `/dev-copilot:wow-perf-analysis`'s,
and lands under `docs/perf-analysis/<YYYYMMDD-HHMMSS>/`. The offline perf scenarios recorded below
answer a different question and are never a stand-in for one.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`** — print exactly this and stop: "`/dev-copilot:wow-automated-tests` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`** — Continue; `kind` is normally `addon` (`library` is fine too — LibKa0s runs the same kit).

## Step 0 — Fetch the playbook

The process spec is **living** and lives in the standards repo. Fetch it rather than working from
memory:

- **`AUTOMATED_TESTS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/AUTOMATED_TESTS.md>

Also fetch the standard's entry point and follow its Sections list to the **`automated-tests`**
section, which is where the normative rules live (what a bundle contains, what gates, what
`RESULTS.md` is):

- **`standards/STANDARDS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/standards/STANDARDS.md>

Hard-code only that entry point and discover the section file by **following the Sections list** —
never hard-code an individual section filename.

**Fetch faithfully.** Use
`curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>`
via Bash, saving to a scratch path (the session scratchpad, never the repo), and `Read` the saved
file, so the playbook arrives verbatim. The timeouts and retries keep a stalled connection from
hanging the run, and `-f` turns a fetch that still fails after its retries into a visible error,
never a partial file to read. WebFetch is a last-resort fallback only if `curl` is unavailable, and
then treat its output as lossy: its summarizer rewrites and truncates content.

Follow the playbook to the letter. Everything below is orchestration; the playbook is the spec.

## Step 1 — Confirm the addon has adopted the section

The runner is **vendored**: `tests/_kit/run-automated-tests.sh`, from `LibKa0s`'s `testkit/`.

- If it is **missing**, the addon has not adopted `automated-tests` yet. Say so, name what adoption
  needs (re-vendor `tests/_kit/` from the LibKa0s release the **root `CLAUDE.md`** provenance line
  names, add create `docs/automated-tests/`, and get `.gitattributes` right), and stop. On the
  provenance line: it lives in `CLAUDE.md`, **not** `README.md`, since LibKa0s v1.8.1 / test-kit
  revision 9, and the consumer-side gate has **no fallback** — a repo whose line is still in the
  README reads as having none at all, so the line must move into `CLAUDE.md` in the **same** commit
  as the re-vendored bytes, and `docs/test-cases.md` regenerates with it (the first case's name
  changed). On that last item, name
  the **whole** rule and not just the carve-out: if the repo has no `.gitattributes`, or has one with
  no `* text=auto eol=…` pin, the fix is to write the canonical body for the repo's kind — pin,
  `*.sh text eol=lf`, binary markings — and then renormalize (`line-endings`). Telling the user to
  "add `*.sh text eol=lf`" to a file that does not exist or states no rule produces exactly the
  carve-out-without-a-pin state the standard names as a defect in its own right.
- **Do not** hand-roll a substitute, and **do not** run the four tools individually and assemble a
  bundle yourself. A bundle whose provenance is "an agent ran some commands" is not the artifact the
  standard defines, and it will not compare against one that is.
- If it is present, test the **recorded index mode**, never the working-tree bit:
  `git ls-files -s tests/_kit/run-automated-tests.sh`. If it does not report **`100755`**, fix it and
  say so — this is a normal re-vendor artifact rather than a finding:

  ```sh
  chmod +x tests/_kit/run-automated-tests.sh
  git update-index --chmod=+x tests/_kit/run-automated-tests.sh
  git ls-files -s tests/_kit/run-automated-tests.sh   # re-check: expect 100755
  ```

  Do **not** decide this from `ls -l` or a `-x` test. `cp` does not reliably carry the bit; every repo
  here sits on a WSL **DrvFs** mount that reports every file as `rwxrwxrwx`, so the working tree always
  claims the file is executable; and every repo has **`core.fileMode=false`**, so git ignores the
  working tree's mode even when `chmod` does change it. The mode that survives a clone is the one git
  recorded, which is why `chmod +x` on its own leaves the file `100644` forever (`automated-tests-§2`).

## Step 2 — Run

From the repo root:

```sh
~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh                    # the default: all four, writes a bundle
~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh --label <text>     # when the run answers a specific question
~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh --suite <name>     # repeatable, for a subset
```

**Every run goes through the bounded runner.** Prefix each command with `~/.claude/dev-copilot/bin/ka0s-bounded` (e.g. `~/.claude/dev-copilot/bin/ka0s-bounded lua tests/run.lua`). It caps process memory, process-tree memory and wall-clock time, and queues on a machine-wide slot pool, so running several repos' suites **in parallel** is fine — the pool, not you, decides how many run at once. The plugin's `PreToolUse` hook refuses an unbounded `lua tests/run.lua` / `tests/perf.lua`, `run-automated-tests.sh`, `luacheck` or `lizard` (a repo whose `tests/_kit` is kit revision 23+ self-bounds its Lua runs and is let through). A run that exits **124** hit the time limit and **137** was killed, most likely by the memory limit — report either as exactly that, never as a test failure or a pass.

**A `retail+forever` addon is tested under both client profiles** (`clients-§6`). Resolve the Clients
value with `python3 "<plugin root>/scripts/roster_clients.py" <AddonFolder>` (the plugin root is the
detector's `root=`); with no roster row, take `clients=<value>` when it was given. When it prints `retail+forever`, the runs above are the Retail profile (the kit's
default, `KA0S_KIT_CLIENT=retail`), and the headless suite is then run once more under Forever, bounded:

```sh
KA0S_KIT_CLIENT=forever ~/.claude/dev-copilot/bin/ka0s-bounded lua tests/run.lua
```

Both must show 0 failed. The second run writes no bundle, so the `RESULTS.md` trend line gets one row per
run. Record the Forever result (the pass count and failed count) in the `ANALYSIS.md` write-up. For
`retail` and `retail-pending` addons nothing changes.

**A `forever` addon is tested under the Forever profile only.** When the resolve prints `forever`,
every run above carries `KA0S_KIT_CLIENT=forever` (for example
`KA0S_KIT_CLIENT=forever ~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh`), so
the one bundle is the Forever run, and no Retail run is made: the addon load-gates Retail out and has
no Retail path to test. Say in `ANALYSIS.md` that the bundle ran under `forever`.

The runner writes the bundle and prepends the `RESULTS.md` row. It does **not** write `ANALYSIS.md`
or the `RESULTS.md` watch list — those need a reader, and they are Steps 3 and 4.

**Capture the run's console output to a path no other run can share.** Several repos' batteries often
run at once (parallel subagents, or one session sweeping the collection), and a fixed name such as
`/tmp/run.log` or `run.log` in a shared directory lets one run overwrite another's log mid-read, so the
analysis cites the wrong repo's figures. Put the repo name and a unique suffix in the path, in your
scratchpad directory when you have one, and never inside the repo (the log is not part of the bundle):

```sh
log=$(mktemp "${TMPDIR:-/tmp}/ka0s-ats-$(basename "$PWD")-XXXXXX.log")
~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh >"$log" 2>&1; echo "exit $?"
```

Read the bundle path and the verdict from that log, and cite figures from the bundle's own files, not
from the log.

If the user asked for a subset, pass `--suite` and say in the report which suites were **not** run.
A partial run that reads as a full one is the same failure as a skipped suite reported as a pass.

### Trial

`trial` is Steps 0 to 2 with nothing written, then the console part of Step 5:

```sh
~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh --no-bundle
```

Capture its output as above and read the figures from that log, because there is no manifest. The Forever pass of a
`retail+forever` addon runs too, and a `forever` addon runs under its own profile. Report **every** failing
case, lint finding, function above CCN 15, blind file and crashed file, never the first one only. The trial fails
when lint or the tests fail; perf and complexity are reported, not gated. Steps 3 and 4 do not run.

### Release mode

`release=X.Y.Z` makes the bundle an addon's release rests on (`automated-tests-§3`, *The release gate*). It binds
**addons only**: for `kind=library`, say that a library's release battery is `/dev-copilot:bump-version`'s own
Step 2, and stop. It is a gate, unlike the recorded run: **all four suites** plus **zero functions above CCN 15**,
measured sighted. That is right here because a release has no `--no-verify`, and wrong at a commit, which is why
the threshold is read from the manifest and never put into the runner.

1. **Is a run needed?** `python3 "<plugin root>/scripts/prerelease.py" holds --repo . --step tests --version X.Y.Z` prints
   `holds` when the newest release bundle already covers this version and this tree. Say which bundle that is and stop: a second bundle for one version forks the trend line.
2. **The sample data first.** The write-up records the release's look at the test-mode data and simulator
   scenarios (`preview-mode`, *Kept current at every release*). By hand, run the same helper with `--step sim`; when
   it does not hold, stop before the battery and name `/dev-copilot:wow-test-sim-mode-data release`: that
   command can change the tree, and the battery has to run on the tree that ships. In a chain, the sim step has
   just run, and its result is the answer.
3. **Trial.** Run the *Trial* above. Judge it by the table in item 5, not by lint and tests alone. **Red: write no
   bundle.** Report every failure in that shape and stop; nothing was recorded and nothing was modified.
4. **The release run**, on a clean tree. The runner refuses `--release` when anything at all is uncommitted,
   untracked files included, so everything is committed first. Never stash to get there; say what is dirty and stop.

   ```sh
   ~/.claude/dev-copilot/bin/ka0s-bounded tests/_kit/run-automated-tests.sh --release X.Y.Z
   ```

   Then the Forever pass of a `retail+forever` addon, as in Step 2. Both profiles must show 0 failed.
5. **Judge the gate from `docs/automated-tests/<stamp>/manifest.json`** — read the file, do not infer from console
   text. All six conditions must hold:

   | Gate | Condition |
   |---|---|
   | Lint | `suites.lint.status == "pass"` — which already means **0 warnings and 0 errors**, since `luacheck` exits non-zero on either |
   | Tests | `suites.tests.status == "pass"` **and** `suites.tests.failed == 0` |
   | Perf | `suites.perf.status == "pass"` |
   | Complexity | `suites.complexity.status == "pass"` |
   | CCN | `suites.complexity.warnings == 0` — no function above CCN 15 (from kit revision 35 the runner passes `lizard` `-L 1500`, so a warning is a CCN finding and never a length one: `automated-tests-§3`, *What a complexity warning means*) |
   | Sighted | `suites.complexity.blindFiles == 0` and, where present, `suites.complexity.crashedFiles == 0` — `lizard` saw every function and did not raise (`automated-tests-§3`, *The complexity gate is sighted*) |

   A `retail+forever` addon has a seventh row, **Forever tests**: `0 failed` from the second run.

   - **Print `blindFiles` whatever it is**, on a pass as well as a refusal: it is the figure that says the CCN row
     measured every function. Above 0, name every blind file (the console line `lizard blind in N file(s): …`,
     and the **Not sighted** line at the top of `RESULTS.md`'s watch list). A manifest with **no** `blindFiles`
     field is from a kit older than revision 35: its figures are **unsighted**, the Sighted row is **NOT
     EVALUATED**, and the remedy is `/dev-copilot:wow-revendor-libka0s`, never a local scanner.
   - **A crashed run** (kit revision 41+) makes the **CCN** and **Sighted** rows **NOT EVALUATED**, never PASS: the
     runner zeroes the CCN figures and skips the parity check, so those zeroes were not measured. Print
     `crashedFiles N` with the names from the console line `lizard raised on N file(s): …` and the
     `Not measured — lizard raised` line in `RESULTS.md`. A whole-tree crash that no single file reproduces leaves
     `crashedFiles` 0 with the status still `fail`: equally NOT EVALUATED. A manifest without the field predates
     kit 41: print `crashedFiles —`; the remedy is a re-vendor. The usual fix is to hoist a keyed function literal
     out of a multi-line `for`/`while` header table into a local first, never a local scanner.
   - **A `skip` is not a pass.** It is **NOT EVALUATED**, visibly distinct from FAILED, with the tool and its install
     command from `DEPENDENCIES.md` (`pipx install lizard`, `sudo luarocks install luacheck`, a Lua 5.1
     interpreter). **One narrow exception:** `perf` skipped for one of the two reasons `automated-tests-§3`
     sanctions, no `tests/perf.lua` or a ratified `performance-§12` exemption. That passes, and the report says so
     plainly: three suites covered this release, not four. The release notes must say it too;
     `/dev-copilot:wow-release-checklist` reads the reason from this manifest and writes that sentence.
   - **Report every failed gate, not the first**, in this shape:

     ```
     RELEASE GATE FAILED — X.Y.Z is not covered

     | Gate       | Result       | Detail                                          |
     |------------|--------------|-------------------------------------------------|
     | Lint       | PASS         | 0 warnings / 0 errors in 24 files                |
     | Tests      | FAIL         | 3 failed of 689                                  |
     | Perf       | PASS         | 6 scenarios                                      |
     | Complexity | PASS         | ran; lizard 1.17.31                              |
     | CCN <= 15  | FAIL         | 14 functions over 15, max CCN 33                 |
     | Sighted    | PASS         | blindFiles 0, crashedFiles 0                     |

     Failing tests:
       - <case name>  (tests/test_ledger.lua:212)
     Functions over CCN 15 (worst first):
       - Database:QueryList  CCN 33  core/Database.lua:90
     Bundle: docs/automated-tests/<stamp>/, or "none, the trial was red"
     ```

     Name **every** failing case and **every** function over CCN 15 with its file:line and CCN. A count alone sends
     the reader back to the log. A pass prints a one-line `RELEASE GATE PASSED` with the same table.
6. **Write up the bundle, pass or fail:** Steps 3 and 4, with their release parts. A release bundle without an
   `ANALYSIS.md` breaches `automated-tests-§5`, and a refusal is a record too. Nothing is re-run for it.

There is no "release ungated" option. A failed gate changes nothing but this record: no version, no README.

## Step 3 — Write `<bundle>/ANALYSIS.md`

Use the playbook's template **verbatim in structure**. Two rules from it are worth restating because
they are the ones under pressure:

- **Never fabricate a number.** Every figure comes from `manifest.json` or a suite artifact in this
  bundle. Cite the file, and **link it from the row** — a reader should reach the evidence in one click.
- **Report complexity in full — totals *and* averages.** `manifest.json`'s `suites.complexity` carries
  every field of `lizard`'s footer. A total that rose because the addon grew is a different fact from
  an average that rose because it got denser, and only the second is a complexity signal.
- **A `blindFiles` above 0 is complexity not passing**, whatever the warnings count says
  (`automated-tests-§3`, *The complexity gate is sighted*): name every blind file the runner listed.
  A manifest with no `blindFiles` came from a kit older than revision 35, so its complexity figures
  are **unsighted**, and the analysis says so. Functions the first sighted run reports above CCN 15
  are **newly measured**, not regressions.
- **A `crashedFiles` above 0 is complexity not passing** (kit revision 41+): name every file and the
  `lizard` 1.24.0 trigger with its hoist (a keyed function literal in a multi-line `for`/`while`
  header table, hoisted into a local first). The CCN figures are zeroed in the manifest and `n/a` in
  `RESULTS.md`, whose watch list opens with `Not measured — lizard raised`, and any `@` rows before
  the traceback in `complexity.txt` are partial, never a measurement. `ANALYSIS.md` must not compare
  them with earlier runs. An absent field means kit < 41, where a crash read as blind in every file.
- **Never soften a skip into a pass.** "luacheck unavailable" is not "lint clean". If a suite was
  skipped, the analysis says what was not measured and why.

Diff against the **previous** run — the row above this one in `RESULTS.md` — and say what moved. If
this is the first run, say so and treat every figure as a baseline rather than describing it as
unchanged.

**When this runs as a subagent, the Write tool may refuse `ANALYSIS.md`** (a guard that stops
subagents writing report files). That refusal is not a reason to skip the file: `ANALYSIS.md` is part
of the bundle the standard defines. Write the text to a file in your scratchpad directory (with the
Write tool there, or `cat > "$scratch/ANALYSIS.md" <<'EOF'`), then `cp` it to
`<bundle>/ANALYSIS.md`. The bounded-runs hook reads only command position, so a heredoc body that
names `lizard` or `luacheck` passes; never set `KA0S_BOUNDED_HOOK=off` to get a write through. The
same route applies to any other file in this command that Write refuses.

**In release mode** the write-up is a MUST and carries more:

- the gate's verdict and its table, and for a refused bundle, that it does not cover a release;
- the template's **`## Preview and simulation data`** section, taken from the newest `docs/test-sim/<date>/`
  bundle and never from the owner:
  - **Answer**, exactly one of `preview-mode`'s four. **Current:** the look found nothing to change.
    **Refreshed:** it changed data or scenarios. **Deferred:** it left a P1 or P2 row for later. **Not
    applicable:** the addon has no positionable display and no simulator. A P3 left for later does not make the
    answer Deferred; name it in the Note. A P1 left open is Deferred here and blocks the release at
    `releasing-§2.B15`.
  - **Asked:** today's date, by `/dev-copilot:wow-pre-release` when orchestrated, else by hand, as the template
    writes it. Then name the bundle, and say whether it was made for this release or still held from an earlier look.
  - **Files reviewed:** the files the bundle's inventory lists.
  - **Commits since `<since>` touching them:** the count. `<since>` is `git describe --tags --abbrev=0` or, with no
    tag, the date of the README's top `## Version History` row (or the first commit when that row has no date).
  - **Note:** the commits for Refreshed; each row's id and reason from `03_FIX_LIST.md` for Deferred; for Not
    applicable, what in the code shows it (the TOC's files, no `CreateFrame` display, no `LibKa0s-Sim-1.0`). An
    empty file list alone is not that evidence.

Nothing of this section goes into the README. The showcase staleness line is not part of this write-up; the release
checklist prints and records it.

## Step 4 — Refresh the `RESULTS.md` standing sections

Below the table, describe the **current** state — four sections, one per suite (the playbook gives
each in full):

- **`## Test suite`** — case count and coverage; flag a count that has not moved while the addon has.
- **`## Lint`** — clean or not, over how many files, and **what `.luacheckrc` excludes**. A `0/0` row
  means nothing without knowing what was in scope.
- **`## Perf`** — the scenarios and what they pin, or a plain statement that the addon ships none and
  that the run is therefore silent about runtime cost.
- **`## Complexity watch list`** — **two tables, both with header rows** (a bare row of pipes renders
  as literal pipes, not a table): warned functions as Function / CCN / Location / Disposition, and
  files as **Band** / File / LOC / Disposition with the band as a *column* so more than today's two
  bands render uniformly. Anything that **newly** crossed is marked as such.

A disposition has a **shelf life**. An entry carried as **Accepted** across three consecutive
release runs is owed either a fix or a tracked deviation ID with an owner — check the previous rows
in `RESULTS.md`'s git history before writing "accepted" again, and say so in the run summary when one
crosses that line (`automated-tests-§4`, anti-pattern #53). A watch list where everything is accepted
costs maintenance and carries no signal.

When writing dispositions, remember `lizard` counts every `and`/`or` short-circuit as a decision: in
Lua a run of `t.k = rec.k or D.k` defaulting lines scores high with no visible branching, so say
whether a warned function is dense **defaulting/guarding** or genuinely tangled control flow. The two
want different fixes and carry different risk.

**On a release bundle**, two more things hold:

- **The first sighted run is not a regression report.** On the first release after the re-vendor to kit revision
  35, a function the sighted suite lists and the old record never did was there all along, unseen: mark it **newly
  measured**, not *newly crossed*. Method names change once, from `a` to `a.b`, and a disposition carried under the
  old name does not follow it: re-rule it (`automated-tests-§3`).
- After a passing gate the **functions** table reads **"None."** by construction. That is a result: write "None."
  rather than dropping the heading. The **files** table is unaffected, because the 1000–1500 LOC band is not part of
  the gate: each file in it still needs its disposition. A refresh that gives no disposition to what newly crossed
  has performed the ritual and skipped the point (anti-pattern #51).

Do not let the complexity watch list be the only prose. It came first, and a record whose only
narrative is about complexity teaches the reader that the other three suites are pass/fail lights.

Carry forward a disposition that is still true rather than re-arguing it. `None.` where a section has
nothing to report — that is a **result**, not a reason to drop the heading.

## Step 5 — Report

Print:

- One line per suite: name — status — headline figure. Tag `perf` and `complexity`
  **`(recorded, non-gating)`** so nobody reads a complexity count as a gate. In release mode they do gate:
  print the gate table instead.
- The verdict (`green` / `amber` / `red`) and the bundle path.
- Anything that newly crossed a threshold, with its disposition.
- `blindFiles`, and every blind file the run named, when it is above 0: complexity did not pass. On a
  kit older than revision 35, say the complexity figures are unsighted.
- `crashedFiles`, and every file `lizard` raised on with its hoist, when it is above 0: complexity
  did not pass and its figures were not measured. On a kit older than revision 41 the field is absent.
- Every **skipped** suite, with what is missing and its install hint (`sudo luarocks install luacheck`,
  `pipx install lizard`, a Lua 5.1 interpreter). Never let a skip pass silently — recording skips is
  the whole reason a green run can be trusted.
- The bundle's commit, or, without `commit`, a reminder that the bundle and `RESULTS.md` are uncommitted
  changes for the user to review. A release bundle counts only once it is committed.

**With `commit`,** stage `docs/automated-tests/<stamp>/` and `docs/automated-tests/RESULTS.md` (and
`docs/test-cases.md` when the run regenerated it) by name and commit those paths alone, with the session's
attribution trailers. Subject: `Record automated tests <stamp>`, with ` for X.Y.Z` in release mode. The commit
comes straight after the write-up and before the pre-release record, because the bundle names the commit it
measured. In a CRLF working copy, `rm` the new files and `git checkout -- <paths>` afterwards, so the working copy
matches the attributes. Never push.

## Orchestrated mode

With `orchestrated` in the arguments, a chain runs this command in a subagent, alone on the machine, because the
offline perf numbers move with load. Read *Orchestrated mode* in `<root>/orchestration/CONTRACT.md` and follow it,
and return the result block. What is particular to this command:

- **Running the chain is the owner's ask to commit the bundle** on the work branch, so `commit` is implied where a
  bundle is written. It is never an ask to push.
- **`trial`** (`/dev-copilot:wow-update`): `failed` when lint or the tests fail, with every failure and the real
  output. Functions above CCN 15 and perf go into `summary`; they do not fail an update.
- **Neither word** (`/dev-copilot:wow-new-addon`): the recorded run. Write up and commit the bundle either way, then
  return `failed` when lint or the tests fail under any client profile, with every failure listed. Functions above
  CCN 15 and perf go into `summary`.
- **`release={version}`** (`/dev-copilot:wow-pre-release`): run the `holds` test of *Release mode* first and return
  `unchanged` when it holds. **A red suite is not `failed`.** Return `done` with one `needs_ruling` item of kind
  `code` for **every** failure, `changes_files` and `blocks_release` true, with its `file:line` as evidence and your
  recommended fix, and save them with `prerelease.py questions add --step tests` in the attempt file. Commit the attempt file
  when it changed. The ids are stable from run to run: `TEST:<suite>:<case>`, `LINT:<file>:<code>`,
  `CCN:<file>:<function>`, `BLIND:<file>`, `CRASH:<file>`. One item per function above CCN 15; the owner's list
  shows them as one group with one answer.
- A question saved on an earlier run whose failure is gone is removed from the attempt file (`questions applied
  --id <id> --gone`) and that change is committed.
- **Stop after a green trial**, with no bundle, when the version is `none`, or when the attempt file holds an open
  question (`prerelease.py questions list --open`, any step's) with `blocks_release` or `waiting` true: the release
  cannot go out before that work is done, and the work would outdate the bundle.
  Return `done` and say in `summary` what the battery is waiting for, and which ids.
- **A harmless question never holds the battery back**, even with `changes_files` true. Record the run and name the
  open ids in `summary`. A `no` or `leave` keeps the bundle good; a yes changes code, and the next pass records a
  new one.
- When the recorded run fails after a green trial, its failures come back as questions too, and the bundle is still
  written up and committed.
- **In `release=` mode `failed`** is for a run that measured nothing it should have: no runner, a refused `--release`, an exit of 124 or
  137, a missing tool. Name the tool and its install hint; no code change fixes those.
- Put the bundle's path in `evidence`.

## Hard rules

- **Don't commit unless asked.** This command records; committing is the user's call: the word `commit`, or a chain
  they started.
- **Never edit a frozen bundle.** A bundle is evidence. If a reading was wrong, the *next* run's
  analysis says so; this one stands as what was believed at the time.
- **Never edit `tests/_kit/`.** It is vendored. A runner problem is fixed in `LibKa0s` and
  re-vendored; a local patch is reverted silently by the next re-vendor, and the behavior it fixed
  returns as a regression with no cause anywhere in this repo's history.
- **Never make the recorded run gate on perf or complexity**, and never present a run as failed because of
  them. They are measured and recorded; a complexity warning count does not fail a run. The **release**
  gate — all four suites plus zero functions above CCN 15 — applies only with `release=X.Y.Z` (and in
  `/dev-copilot:bump-version` for a library), read from this run's `manifest.json`. Never edit the vendored
  runner's exit code to implement it: the same script is the commit gate, and a threshold there is the
  `--no-verify` failure the standard refuses (`automated-tests-§3`).
- **Never hand-write a number into a bundle.** Everything in it came from a tool. A hand-edited
  record is worse than an absent one, because it reads as measured.
- **A missing tool is a skip, not a failure** — report it as skipped with an install hint, never as a
  red suite.
