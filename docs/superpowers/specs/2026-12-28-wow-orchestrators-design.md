# WoW skills: six orchestrators over one-task specialists

Design, 2026-12-28. Written against dev-copilot 2.39.0 (`47e9e9a`) and the Ka0s WoW Addon Standard v2.150.0 (`5da9075`).

**How to read the labels.**

- **[Owner]**: the owner decided this. It is settled.
- **[Proposal]**: Claude's choice. The ones that matter are gathered in section 16 for a yes or no.
- **[Fact]**: read from the files, with `file:line`.

**Paths.** Plain paths are in `dev-copilot`. `WAS:` means `WowAddonStandards`; its section files are under `WAS:standards/standards/`. `<root>` is the plugin's install folder, as printed by `dev-copilot-profile`.

---

## 1. Intent and why

Today a release is about ten commands that the owner starts by hand, in an order they have to remember. The order is written in `WAS:standards/standards/releasing.md` §4. Some commands do several jobs (`bump-version` runs the pre-release check, refreshes sample data, runs the tests, writes the analysis and then edits the version). Some jobs are spread over several commands (three skills for one settings panel).

The change:

- **One command per common job.** Six orchestrators: new addon, update, pre-release, release, health, CurseForge journal.
- **One task per specialist.** An orchestrator only says which specialists run, in what order, and when to stop.
- **Fewer interruptions.** Pre-release fixes the routine and asks once. Release asks once.

## 2. Goals, non-goals, anti-goals

**Goals**

1. The owner types one command for each of the six jobs. **[Owner]**
2. `wow-pre-release` fixes as well as checks, and asks at most once per run. **[Owner]**
3. `wow-release` asks once, then goes from bump to tag. **[Owner]**
4. Any orchestrator can be stopped at any point and run again without redoing finished work. **[Owner]** for pre-release, **[Proposal]** for the rest.
5. Every specialist still works when run by hand, as it does now. **[Proposal]**

**Non-goals**

- An orchestrator for releasing LibKa0s or the standard. **[Owner]**
- Orchestrators for features or feedback batches. **[Owner]**
- Changing what an addon must satisfy to be released, apart from the two new checks in section 10 (standards audit, seeds), which the owner's wider pre-release needs.

**Anti-goals** (if the build drifts here, it is wrong)

- An orchestrator file that contains rules, fixes, test commands or git commands of its own. (Two small commits of the owner's own input live in the shared contract, section 4.10.)
- A smoke check marked passed by Claude.
- A tag, merge, version bump or push that no owner yes named.
- A "ready" that only exists as prose in a chat.
- Weaker behavior for shared commands in non-WoW repos.
- Two agents working in one repo at the same time.

---

## 3. The skill map

### Orchestrators [Owner]

| Skill | Run it when | Chain |
|---|---|---|
| `wow-new-addon` | You want a new addon | scaffold > README > tests > standards audit |
| `wow-update` | LibKa0s, the standard or the game moved | LibKa0s > standard > Interface numbers > tests |
| `wow-pre-release` | You want an addon ready to release | update > audit > seeds > sim data > docs > README > tests > checklist |
| `wow-release` | It is ready and you want it out | bump > finalize > CurseForge sync > re-check > tag |
| `wow-health` | You want to know what is wrong | code review + standards audit > file findings as issues |
| `wow-curseforge-journal` | You want downloads and comments recorded | releases > comments |

### Specialists: one task each

| Specialist | Its one task | Change |
|---|---|---|
| `wow-scaffold` | Create the addon's files | New; takes the work out of `wow-new-addon` **[Owner]** |
| `wow-revendor-libka0s` | Bring in the newest LibKa0s | Orchestrated mode |
| `wow-revendor-standards` | Bring references to the standard up to date | Orchestrated mode; retired skill names |
| `wow-bump-interface` | Set the Interface numbers | Orchestrated mode |
| `wow-standards-audit` | Audit against the standard | Orchestrated mode |
| `wow-apply-fixes` | Make the code changes the owner ruled in | New **[Proposal P4]** |
| `wow-validate-seeds` | Recheck seed ID lists against game data | Renamed from `validate-seeds` **[Owner]**; WoW-only **[Proposal P13]** |
| `wow-test-sim-mode-data` | Keep test and sim mode data current | Orchestrated mode |
| `wow-readme` | Shape and check the README | Orchestrated mode |
| `wow-automated-tests` | Run and record the four test suites | Gains a release mode |
| `wow-perf-analysis` | Record an in-game capture the owner pasted | Unchanged; owner-run |
| `wow-release-checklist` | Evaluate the releasing checklist and record it | New; from `wow-pre-release-check` **[Proposal, decision 9]** |
| `wow-update-curseforge-project` | Make the CurseForge page match the repo | Gains `approved` |
| `wow-tag-release` | Create and push one release tag | New **[Proposal P5]** |
| `wow-settings` | Find, arrange and word the settings | Merges three skills **[Owner]** |
| `wow-curseforge-releases` | Record releases and downloads | Unchanged |
| `wow-curseforge-comments` | Record and sort comments | Unchanged |
| `wow-screenshot-showcase` | Build and publish the gallery | Unchanged; owner-run |
| `wow-harvest-standards` | Feed addon lessons back to the standard | Unchanged; owner-run |

Shared commands the chains use: `sync-docs`, `review`, `issue-audit`, `bump-version`, `finalize`.

**Removed, with no aliases** **[Proposal, decision 11]**: `wow-pre-release-check`, `validate-seeds`, `wow-settings-coverage`, `wow-settings-review`, `wow-settings-rework`.

**Counts when everything has landed.** 39 commands: 14 shared, 25 WoW (6 orchestrators and 19 specialists). Today it is 33: 15 shared, 18 WoW.

**Two additions the owner has not seen.** Both exist because an orchestrator may not hold logic:

- `wow-apply-fixes`. The audit is read-only and calls fixing "a separate follow-up engagement" (`agents/wow-standards-audit.md:446`) **[Fact]**. Nothing today turns its plan into code.
- `wow-tag-release`. If `bump-version` only bumps, no skill owns the tag.

---

## 4. The orchestrator contract

### 4.1 What an orchestrator file may contain [Proposal, from the owner's "little to no logic"]

At most 150 lines, in this order:

1. Frontmatter.
2. The usual `dev-copilot-profile` check, and the refusal line for a non-WoW repo.
3. One line: "Read `<root>/orchestration/CONTRACT.md` and follow it."
4. `## Chain`: one table, columns *Step, Skill, Arguments, Runs in, Stop when*.
5. `## Questions`: what it asks, and when.
6. `## Ends`: its end states, word for word.

It may not contain: rules or citations of the standard, fetches, test or lint commands, `gh issue` commands, `git commit`, `merge`, `push` or `tag`, browser tools, or any file edit. Those belong to the specialists. A test enforces this (section 13).

### 4.2 Two shared files [Proposal]

A new folder, `orchestration/`:

- **`CONTRACT.md`**: how the main session runs a chain: scope, branch, launch, the owner's list, resume, the final report. All six orchestrators read it, so none repeats it.
- **`wow-chain.js`**: the one Workflow script. It takes the chain as data. No orchestrator writes its own script.

It is not placed in `profiles/wow/`, because `scripts/check_overlays.py` treats every file there as an overlay and fails one with no base command **[Fact]**.

### 4.3 Where a step runs [Proposal, decision 8]

| Runs in | What |
|---|---|
| **A fresh subagent** | Any specialist that works in one repo and needs no answer |
| **The main session** | Anything that asks the owner, pushes, writes to GitHub, drives the browser, or edits a second repo |

Reasons. A subagent has nobody to ask. Pushes and GitHub writes from subagents have been refused in auto mode. The browser is a single shared window.

**`finalize` is called once per repo, one repo after another.** Given several repos it starts one `Task` for each (`commands/finalize.md:67`) **[Fact]**, which would put the pushes in subagents. With one repo it runs inline. So a chain row always hands it one repo, and that part of `finalize` stays as it is.

A subagent does not see the addon's own `CLAUDE.md` when the session started elsewhere, so the prompt tells it to read that file first.

### 4.4 Orchestrated mode

Each specialist in a chain gains an `orchestrated` argument and a short `## Orchestrated mode` section. The mode means:

1. **Never ask.** Turn each question into a `needs_ruling` item. When a `rulings=` file is given, also save the question there and commit it with your work (section 4.10). Silence is never a yes.
2. **Do everything the spec already applies without confirmation.**
3. **Take answers.** `rulings=<file>` is the addon's attempt file, which holds the owner's answers. Apply the ones filed under your step first, and mark each one applied in the same commit. An answer of `leave` means "not in this release": do not ask it again unless its evidence changes.
4. **Start clean, end clean.** If `git status --porcelain` prints anything at the start, return `failed` and touch nothing. Commit your own named files before returning, so the tree is clean again. Commit only when the addon's gate is green. The dated record and the attempt file are the exception: they may be committed on a red gate, because they are how a red gate is reported. A new question counts as a change. When nothing changed, make no commit. If you must fail with edits in the tree, leave them there and list them in `changes`; never discard them. Two steps do not need a clean start: `wow-release-checklist`, which has to write its record after a failure (section 9.1), and `wow-scaffold`, which has no repo yet.
5. **Never push, merge, tag, bump, or write to GitHub.**
6. **Ask first whether your work still holds.** If the step is in the table of section 6.4, run `prerelease.py holds --step <id>` before anything else. If it holds, return `unchanged`.
7. **Never mark a smoke check.** New rows have a blank Result.
8. **Report files.** The Write tool may refuse a report file in a subagent. Write it to the scratchpad and `cp` it. `wow-automated-tests` already documents this (`commands/wow-automated-tests.md:164`) **[Fact]**.
9. **Long `lua` and `luacheck` runs go through `ka0s-bounded`.** Never wait on a process by searching for its command line.
10. **Sign each commit** with the trailer `Wow-Chain: <orchestrator>/<step>`, beside the attribution lines. That is how a later run knows which commits a chain made.

Rule 4 is needed. `validate-seeds` refuses a dirty tree (`commands/validate-seeds.md:79`), and the steps before it do not commit today **[Fact]**.

**Permission to commit.** Several specialists say "never commit", and addon `CLAUDE.md` files forbid unasked commits. Each spec gets a named exception: running an orchestrator is the owner's ask for local commits on the work branch. It is never an ask to push. If an agent is still refused a commit, it returns `failed` with the file list, and the main session commits.

For the shared commands (`sync-docs`, `review`, `issue-audit`, `finalize`, `bump-version`), the mode is written in their WoW overlays. The `no-sync` option of `finalize` is the one exception (section 9.6). Generic behavior stays the same.

### 4.5 The result block

Every specialist returns this. The script enforces it as a schema, so there is one copy, in `wow-chain.js`.

```json
{
  "status": "done | unchanged | n/a | failed",
  "summary": "one or two plain sentences",
  "changes": ["what changed, one line each"],
  "commits": ["<sha> <subject>"],
  "needs_ruling": [
    {
      "id": "LIB-02",
      "kind": "code | library-feature | seed | docs | readme | sim | interface | other",
      "question": "one sentence",
      "evidence": "path:line",
      "before": "...", "after": "...",
      "recommendation": "...",
      "changes_files": true,
      "blocks_release": false
    }
  ],
  "owner_only": ["smoke row UI-14 (docs/smoke-tests.md:212)"],
  "version": "X.Y.Z, only from the version step",
  "notes": "the drafted release notes, only from the version step; the checklist stores them",
  "evidence": ["path of the bundle or log that proves it"]
}
```

- A step with `needs_ruling` items is still `done`. Questions do not stop the chain.
- `failed` stops the chain for that addon only. The step marked *always* still runs, so the record is written.
- In pre-release, a suite that fails or a function that is too complex is not `failed`. It is a `kind: code` question, so it reaches the owner's list (section 6.5).
- `id` must be stable: the same finding gets the same id on the next run. Otherwise an answer cannot be matched. Use the bundle's own id where there is one. Otherwise build it from the thing itself: `TEST:<suite>:<case>`, `CCN:<file>:<function>`, `B10`.

### 4.6 The script

The body is below. I ran it in `node` with stand-in agents, for three addons: a failed step and a crashed agent each skipped to the checklist, no other step ran while a battery was running, and the version and Interface numbers were filled in. `RESULT` (the schema above) and `promptFor` are defined in the same file.

```js
export const meta = {
  name: 'wow-chain',
  description: 'Run a chain of WoW specialist skills over one or more addons',
}
const { root, date, repos, steps, vars } = args    // vars: retail, forever
const failed = { status: 'failed', summary: 'the agent returned nothing', changes: [], commits: [], needs_ruling: [] }
const state = repos.map(repo => ({ repo, results: [], version: null, stopped: null }))

const run = async (s, step) => {
  if (s.stopped && !step.always) return
  const fill = { ...vars, version: s.version || 'none' }
  const argv = (step.args || '').replace(/\{(\w+)\}/g, (m, k) => fill[k] ?? m)
  const r = await agent(promptFor(root, date, s.repo, step, argv, s.results), {
    label: `${s.repo.name}: ${step.id}`, schema: RESULT, ...(step.agent ? { agentType: step.agent } : {}),
  }).catch(() => null) || failed
  s.results.push({ step: step.id, ...r })
  if (r.version) s.version = r.version
  if (r.status === 'failed' && !s.stopped) s.stopped = step.id
}

// Split the chain at each exclusive step: [before], [tests], [after]
const phases = []
for (const step of steps) {
  const last = phases[phases.length - 1]
  if (step.exclusive || !last || last[0].exclusive) phases.push([step])
  else last.push(step)
}
for (const phase of phases) {
  if (phase[0].exclusive) for (const s of state) await run(s, phase[0])
  else await parallel(state.map(s => async () => { for (const step of phase) await run(s, step) }))
}
return state.map(({ repo, ...rest }) => ({ repo: repo.name, ...rest }))
```

`promptFor` tells the agent: the repo path (and to `cd` there), to read that repo's `CLAUDE.md`, to read `<root>/commands/<skill>.md` and follow it with these arguments plus `orchestrated`, the earlier results, and rules 1 to 10. For `wow-update` and `wow-pre-release` it also passes `rulings=<the attempt file>` to **every** step, so no row has to name it. For the scaffold step the agent works in the parent folder and is not told to read a `CLAUDE.md`, because the repo does not exist yet.

Notes for the builder:

- **Agents, not wrappers.** `review` and `wow-standards-audit` are thin commands that start an agent. Give their steps `agent: "dev-copilot:review"` or `agent: "dev-copilot:wow-standards-audit"`. The wrapper's own duties (pass `kind`; distrust a summary that calls the shared library "missing"; distrust a clean disabled-state result: `commands/wow-standards-audit.md:10, 34, 38`) go into the prompt.
- **A chain inside a chain.** When a chain row names an orchestrator, the main session replaces it with that orchestrator's own rows. No nested workflow.
- **`exclusive` is for the test battery.** With `all`, the batteries start only after every addon has finished its earlier steps, and then run one at a time with nothing beside them. Offline perf numbers move with machine load, and KickCD's 2.2.0 battery was once refused over 0.8% of noise. The price: one slow addon holds up everyone's battery.
- **The script keeps no list of steps to skip.** An earlier draft worked out before launch which steps still held. That list goes stale as soon as a step commits something. Now each step asks when it starts. A step that holds costs one short agent.
- **Workflow opt-in.** Each orchestrator says "Call the Workflow tool". A skill that says so counts as the opt-in.
- **Check first (stage 0).** I have not verified three things: that Workflow accepts a script path inside the plugin's install folder; that a command's `allowed-tools` may list `Workflow`; and that subagents may commit in auto mode. Fallbacks: read the file and pass it as inline `script`; leave `allowed-tools` out; let the main session commit.
- **No Workflow tool.** The main session runs the rows one after another with `Task`. If that is missing too, it runs them inline and says so.

### 4.7 Scope and "all" [Proposal]

- No argument: the addon at the cwd. Names: those addons. `all`: every row of `WAS:standards/ADDONS.md`.
- Unknown names are refused by name; the rest still run.
- `all` runs addons side by side. Inside one addon, steps run in order.
- What is the same for every addon is worked out once, by the main session, before the launch: `git fetch` in every repo, the newest LibKa0s tag (from the remote, not the local checkout), the standard's version, and the two Live Interface numbers. The numbers go to every step that needs them, with who confirmed them. One it is not sure of is passed as `unsure`, unless the owner has already confirmed it in the attempt file.
- A step that does not apply to an addon returns `n/a` with the reason. It is never a failure.
- The final report has one row per addon.

### 4.8 Branch [Proposal P2]

Chains that change an addon work on a branch. On the default branch, the main session creates `feat/<YYYY-MM-DD>-<pre-release|update>`. On another branch, it stays there and says so. `wow-health` changes no code and commits its bundles on the current branch.

Why not commit straight to the default branch: these are commits the owner has not read. On a branch they can drop them, and no unrelated push can carry them out. Decision 4 also has a merge step.

### 4.9 Failure and resume

- **State lives in git, in committed bundles and in the committed attempt file** (section 4.10). Nothing depends on the chat or on a Workflow run id. A run id may be used to continue within the same session, as a shortcut only.
- **Resume is the same command again.** Each step first asks "does my last result still hold?". A step that finished without a commit, in a run that was cut off before the checklist, is checked again. For docs that means the analysis runs once more.
- **A dirty tree at the start** stops that addon and lists the files. The main session reads them and asks. The session never resets or discards. **One exception [Proposal]:** when the only uncommitted file is `docs/smoke-tests.md` and only `Result:` text changed, the owner has just filled in results, as the last run asked him to. The main session lists those rows, commits them as the owner's results and goes on. Claude never writes a result itself.
- **An agent that returns nothing** counts as `failed`.
- **Messages from the owner during a run** go to the main session. The prompt tells agents that only their task and its rulings file direct them.

### 4.10 The attempt file [Proposal P14]

One small committed file per addon, `docs/pre-release-checklist/attempt.json`, holds what must survive until the release tag. It sits beside the dated records, not inside one, so a new day does not lose it. `wow-update` and `wow-pre-release` use it.

```json
{
  "questions": [
    {"id": "LIB-02", "asked_by": "libka0s", "apply_in": "libka0s", "kind": "library-feature",
     "question": "...", "evidence": "path:line", "recommendation": "...",
     "changes_files": true, "blocks_release": false,
     "answer": "yes | no | not now | never | leave | free text", "date": "...", "applied": false}
  ],
  "version": {"chosen": "3.0.0", "by": "owner", "notes": "only when the owner edited them", "date": "..."},
  "waivers": [{"id": "B11", "by": "owner", "date": "...", "reason": "..."}],
  "interface": {"retail": "120107", "forever": "16001", "confirmed_by": "owner | command", "date": "..."}
}
```

- **A step saves its questions in the commit it makes anyway**, so a session that ends before the owner answers loses nothing. The next run shows them again, even though the step that asked still holds.
- **The main session writes the owner's answers here and commits them before it starts the second pass.**
- **`apply_in` says which step carries the answer out.** `code` goes to `fixes`; everything else goes back to the step that asked. The helper sets it, not the agent.
- **A question is open** until it has an answer. An answer that asks for work still counts as open until the work is done. If the finding behind it is gone, the step that asked removes it.
- **A question that blocks the release** closes only when the work is done, or when the owner waives it and the check allows waivers. "Leave" or "no" does not close it.
- **It ends with the release.** Once a release tag contains the file, the helper starts a new one. "Leave" means "not in this release", and nothing more.
- Only `scripts/prerelease.py` reads and writes it (`questions add | answer | applied | list`), so the format has one tested home.

The main session makes two small commits under this contract: the owner's answers here, and the owner's smoke results (4.9). Neither contains anything Claude decided.

---

## 5. `wow-update`

**Job:** bring one addon, several or all up to date with LibKa0s, the standard and the game. **[Owner]**

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `libka0s` | `wow-revendor-libka0s` | `<path> --tag <newest>` | subagent | a contract blocker, or a red gate |
| 2 `standard` | `wow-revendor-standards` | `<path>` | subagent | the standard cannot be fetched |
| 3 `interface` | `wow-bump-interface` | `{retail} {forever}` | subagent | the TOC's shape contradicts its clients |
| 4 `tests` | `wow-automated-tests` | `trial` | subagent, exclusive | lint or tests fail |

LibKa0s goes first because the standard says so (`releasing-§4` step 1), each as its own commit.

**Questions.** One list at the end: new LibKa0s features to adopt, a changed `LibKa0s icons:` or `forever:` line, citations in code comments, prose it was unsure of. They are kept in the attempt file, and the answers go back through the same chain. A step with an answer waiting for it always runs, even when everything else about it is current.

**An Interface number it is unsure of** joins that list. The step then returns `unchanged`; it never guesses.

**Ends**

- "Up to date: LibKa0s vA, standard vB, Interface N. Branch `<branch>`, not pushed. Next: `/dev-copilot:finalize`."
- "Already up to date."
- "Stopped at `<step>`: `<reason>`."

---

## 6. `wow-pre-release`

**Job:** take an addon as far toward a release as Claude can, and hand the owner one list of the rest. **[Owner]**

### 6.1 Chain

Row 1 stands for the first three rows of `wow-update`: `libka0s`, `standard` and `interface`.

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `update` | `wow-update` (its rows, without its tests row) | | subagents | as in section 5 |
| 2 `audit` | `wow-standards-audit` (agent) | | subagent | the standard cannot be fetched |
| 3 `fixes` | `wow-apply-fixes` | | subagent | a red gate it cannot clear |
| 4 `seeds` | `wow-validate-seeds` | `all-flavors`: every flavor in the contract, one after another | subagent | a source or coverage failure |
| 5 `sim` | `wow-test-sim-mode-data` | `release` | subagent | a red gate |
| 6 `docs` | `sync-docs` | `no-readme` | subagent | a red gate |
| 7 `readme` | `wow-readme` | `apply commit` | subagent | a red gate |
| 8 `version` | `wow-release-checklist` | `propose` | subagent | never |
| 9 `tests` | `wow-automated-tests` | `release={version}` | subagent, exclusive | the runner cannot run at all |
| 10 `checklist` | `wow-release-checklist` | `commit retail={retail} forever={forever}` | subagent, **always** | never |

Every step also gets `rulings=<the attempt file>` (section 4.6).

Notes on the order:

- `wow-update`'s own tests row is left out because step 9 tests the finished tree. Each re-vendor still runs the addon's gate before it commits.
- Seeds come before sim data because sample ids are checked against the seed contract.
- Docs come after everything that changes code, test counts or smoke rows.
- `sync-docs` runs `wow-readme` itself in a WoW repo (`profiles/wow/sync-docs.md:200`) **[Fact]**. `no-readme` stops the README being done twice.
- The version is worked out before the tests, because a release bundle carries the version it is for.
- **Perf capture.** `wow-perf-analysis` needs text pasted from the game, so it is not a row. If the owner passes `perf=<file>`, the main session runs `wow-perf-analysis` before the chain starts and commits its bundle. Before, because the capture measured the addon as it was then: if the chain changes a hot path afterwards, B11 rightly asks for a new one. If no file is passed, the checklist judges whether a capture is owed (B11) and lists it. The offline perf suite never stands in for it.

### 6.2 What it fixes and what it asks

| Without asking **[Owner]** | In the one list **[Owner]** |
|---|---|
| Re-vendoring LibKa0s and the standard | New library features to adopt |
| Interface numbers it is sure of | An Interface number it is not sure of |
| Seeds that earlier rulings already decide | Seeds nobody has ruled on |
| Test and sim data | Sim gaps that would change drawing, storage or settings |
| Docs and README drift with one right answer | Claims it cannot confirm, comment citations, missing sections |
| | Code changes: from the audit, a failing suite, a function above CCN 15, a missing upgrade test (B10) |
| | The version, when the addon has no release tag yet |

"Clear-cut" for a seed means a stored ruling already covers it. `clients-§10` says every new candidate gets a human ruling (`WAS:standards/standards/clients.md:155`) **[Fact]**, so a new one always goes in the list.

### 6.3 The one stop

1. **First pass.** The whole chain runs. Everything routine is fixed and committed. The checklist writes the record.
2. **The one list.** The main session reads every open question from the attempt file, including ones left from an earlier run that ended early. It shows them once, grouped: *decide* (each with a recommendation) and *do in game* (smoke rows, capture, load checks). First choice: "take all recommendations". The owner may leave any item. A left item that does not block the release is recorded as `leave` and no longer counts as open; one that blocks stays open and goes in the end report.
3. **Second pass.** The answers are committed to the attempt file, and the same chain runs again. A step with an answer waiting for it runs. The others run only if something they depend on has changed.
4. **End.** Anything new found in the second pass is saved and goes in the end report. It is not a second stop; the next run asks it.

With no questions there is no stop. With `all`, there is still one list, grouped by addon.

A declined library feature is filed as a public issue today (`commands/wow-revendor-libka0s.md:509-531`) **[Fact]**. Here the item says so in its text, and the main session files it only after the owner rules "not now" or "never". A left item files nothing.

**Expect two runs, not one, when data changed.** New seeds, sim data or library changes can add smoke rows with a blank Result, and B8 blocks on those. That run ends with "only you can clear".

### 6.4 When a finished step still holds

A small tested helper answers this: `scripts/prerelease.py holds --repo <path> --step <id>`. It prints `holds`, or the reason it does not. Each step runs it when it starts, so it sees what the earlier steps of the same run have just committed.

**One rule comes before the table: a step never holds while an answer in the attempt file is waiting for it.** Without that, a library feature the owner has just accepted would never be built, because the vendored tag is already the newest.

| Step | It still holds when |
|---|---|
| `libka0s` | The vendored LibKa0s is the newest tag |
| `standard` | The three references are present and the quirks stamps name the current standard |
| `interface` | The TOC numbers match the confirmed ones |
| `audit` | The newest `docs/audits/` bundle names the current standard version, and every code change since then is in a commit with a `Wow-Chain:` trailer |
| `fixes` | No answer is waiting |
| `seeds` | The contract's own Status says current, for every flavor |
| `sim` | The existing rule, both halves: nothing touched `core/`, `modules/`, `settings/`, `defaults/`, `locales/` or the TOC since the newest `docs/test-sim/` bundle, **and** the standard's `preview-mode` section has not changed since the version that bundle names (`profiles/wow/bump-version.md:441-444`) |
| `docs` | The last sync is known, from its commit trailer or the last record, and since then only `README.md`, the records under `docs/`, the attempt file and smoke results have changed |
| `readme` | Never skipped; it is cheap |
| `version`, `checklist` | Never skipped |
| `tests` | See below |

- **Fixes do not start a new audit [Proposal].** The checklist reads each fixed deviation again at its own lines instead (B17). The new code is covered by its own test, the gate and the battery. A full audit of it waits for the next release.
- **For `sim`**, not every standard version has a tag. The helper finds the old `preview-mode` text through the commit that set that version in `STANDARDS.md`. If it cannot, the step does not hold. This release of the standard edits `preview-mode`, so every addon's sim data is looked at once more.

**The test battery** still holds when all of these are true:

1. Its manifest passes, and it names the proposed version.
2. Every file changed between the battery's commit and HEAD is under `docs/`, or is `README.md`, `CLAUDE.md` or `DEPENDENCIES.md`.
3. After the bump only: other files may differ too, if swapping the old version number for the new one in the battery's copy gives exactly the file at HEAD. Any other difference means the battery no longer covers the tree.

Point 3 is needed because the bump edits the TOC and code constants. Without it, the re-check would fail B4 on every release. Suites do read docs, so the checklist always runs the quick gate (lint and tests) again at HEAD. Recording smoke results or a perf capture therefore does not cost a new battery.

The helper cannot see inside a seed source, so `seeds` is decided by the specialist, which returns `unchanged`.

### 6.5 The battery inside pre-release [Proposal P1]

`wow-automated-tests release=X.Y.Z`:

1. Do a **trial** first: all four suites, no bundle.
2. If the trial is red, return each failure as a `code` question with a stable id: a failing case, a function above CCN 15, a blind or crashed file. Report every one, not the first. Write no bundle. The owner sees them in the one list, and `fixes` repairs what they accept in the second pass. This is common: 2.1.0 needed 56 functions brought under the limit. So the list shows functions over the limit as one group with one answer.
3. If an open question would change files, or there is no version, stop after the trial. The checklist shows B4 as not met, "waiting for your answers". Otherwise run once with `--release X.Y.Z`, judge the release gate from the manifest as `bump-version` does today, write `ANALYSIS.md` and the `RESULTS.md` watch list, and commit the bundle. If that run fails after a green trial, its failures come back as questions too. The bundle is still committed, because a refusal is also a record.
4. A dual-client addon runs the Forever pass after the Retail bundle, as today.

**Order against the record matters.** The runner refuses `--release` on any dirty tree, untracked files included (`../LibKa0s/testkit/run-automated-tests.sh:183, 207`) **[Fact]**. Today's flow writes the uncommitted pre-release record first, which trips it. So: everything committed, then the battery, then its commit, then the record, then its commit. The vendored runner needs no change.

**No `tests/perf.lua`.** `automated-tests-§3` wants the release notes to say that three suites, not four, covered the release, and why (no file, or the `performance-§12` exemption). The checklist reads the reason from the battery's manifest and stores the sentence as `version.perf_note`. `wow-release` shows it, and `bump-version` writes it. Today's overlay says both that the sentence goes in the Version History cell and that it does not (`profiles/wow/bump-version.md:506-537`). **[Proposal]** It goes in the cell, last, after the highlights.

### 6.6 Ends [Owner: the first two; Proposal: the third]

- **"Ready. Proposed version X.Y.Z."** With the reason for the number, the warnings, and "Next: `/dev-copilot:wow-release`".
- **"Here is what only you can clear."** Smoke rows with `file:line`, the capture, unanswered questions that block, open high bugs. Then: "Run `/dev-copilot:wow-pre-release` again when they are done."
- **"Stopped at `<step>`"**, with the real output and what is already committed. A battery ends here only when it is still red after the second pass.

An addon with no release tag has nothing to propose from. Its version question goes in the one list. The answer is stored in the attempt file, and `propose` returns it from then on.

---

## 7. `wow-release`

**Job:** take a ready addon from version bump to tag, on one yes. **[Owner]**

### 7.1 Before the question

All of this is read-only, except the pre-release run when it is needed.

1. **Where are we?** Run `prerelease.py state` (section 7.4). A release that was stopped halfway goes on from there. Only a tree that has not been bumped goes through point 2.
2. **Ready?** Run `prerelease.py ready` (section 9.2). If not ready, run `wow-pre-release`. If that does not end "ready", print its end and stop. **[Owner]**
3. **CurseForge.** Open the browser, check the login, and work out what will change (below). A logged-out browser shows up here, not after the version is public.
4. **Tag free.** `X.Y.Z-release` exists neither locally nor on origin.

**The CurseForge preview must show the page as it will be after the bump.** The description is a copy of the README, and the bump adds a Version History row to the README. A diff taken from today's README would be wrong for every published addon, and the re-check would then block the tag. So:

- One tested function, `prerelease.py readme-after-bump --version X.Y.Z`, returns the README with the new row. The preview uses it, and `bump-version` writes exactly its output, date included.
- The check runs against the work branch, with that README: `check ref=<branch> readme=<file>`. The description is always listed as a row that will change.
- The owner's yes is stored per field, with the expected value. For the description that is a hash of its words and links, the way `cf-diff` already compares it. After the merge, a field that is not in the list, or whose repo value is not the expected one, counts as a new difference.

**What `ref=` needs.** `read_at` already accepts a ref (`scripts/showcase/repo.py:71`), but its callers do not pass one: `desired()` picks the default branch itself (`scripts/showcase/cfproject.py:274`), and so do `_cf_json`, `cmd_describe` and the TOC lookup in `scripts/showcase/cli.py:236-307` **[Fact]**. The ref has to go through all of them, and through `logo_sha`. Absolute links must still name the default branch, or every relative link shows as a difference. `ref=` is refused with `apply`.

### 7.2 The one confirmation [Owner]

Shown together, per addon:

- the version, and why that number;
- the release notes: the exact README Version History row, with the perf sentence when one is owed;
- the warnings, "nothing changed for players" first;
- the CurseForge rows that will change;
- the steps: bump and commit; merge `<branch>` into `<default>` and push; sync CurseForge, and commit and push the logo hash if the logo changed; re-check, commit and push the record; **create the tag `X.Y.Z-release`**; **push the tag, which makes CurseForge build and publish the file**.

Choices **[Proposal P3]**:

1. *Yes, all of it.*
2. *Yes, but do not push the tag.* The owner asked for exactly this on 2026-12-26.
3. *Change the version or the notes.* The new number or text is saved in the attempt file as the owner's. `wow-pre-release` then runs again and skips what holds: a new number costs a battery and a record, new notes only a record. Then the question is shown again.
4. *No.*

### 7.3 Chain, after the yes

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `bump` | `bump-version` | `X.Y.Z commit` | main | not ready, or an edit fails |
| 2 `publish` | `finalize` | `<repo> no-sync` | main | red gate, conflict, rejected push |
| 3 `curseforge` | `wow-update-curseforge-project` | `apply approved=<file> commit` | main (browser) | login lost, or a save does not read back |
| 4 `logo` | `finalize` | `<repo> no-sync`, only if step 3 made a commit | main | rejected push |
| 5 `recheck` | `wow-release-checklist` | `commit after-bump curseforge=<file> retail={retail} forever={forever}` | subagent | any blocker, or any row still `owed` |
| 6 `record` | `finalize` | `<repo> no-sync` | main | rejected push |
| 7 `tag` | `wow-tag-release` | `X.Y.Z [push]` | main | not clean, or the tag exists |

Notes:

- **Step 3** changes only the rows shown at the question, to the values expected there. A new difference is left alone and reported, and the re-check then stops the tag. An addon never published on CurseForge returns `n/a`.
- **Step 4** exists because uploading a logo writes its hash into `docs/curseforge.json`. The re-check reads B14 only when nothing is unpushed (`commands/wow-pre-release-check.md:173-175`) **[Fact]**. Unpushed, B14 would stay `owed`, which today does not block, and the addon could be tagged with its page never checked.
- **Step 5** reads the CurseForge pages again in the main session first, after the last save. That result is the `curseforge=<file>`.
- **Step 6** pushes the record commit, so the tag carries it.
- **With `all`**: one question for every addon that is ready. The steps then run addon by addon. Addons that are not ready are listed and left out before the question. CurseForge syncs run one at a time. One addon failing does not stop the others.

### 7.4 Resume

Every state can be read from git, except CurseForge, which is read again. `prerelease.py state` names the state, so the orchestrator does not have to work it out. It is tested with the rest of the helper.

| What it finds | Next |
|---|---|
| No bump since the last tag | `ready`, then the question |
| Version edited, not committed | Stop and show the files |
| `Release X.Y.Z` committed, not merged or pushed | `publish` |
| Pushed, no clean after-bump record | `curseforge`, which changes nothing if the page already matches, then `recheck` |
| Clean after-bump record committed, not pushed | `record` |
| Record pushed, no tag | `tag` |
| Tag local only | Offer to push it |
| Bumped, but something else changed since, or no ready record came before it | Treat it as not bumped: `wow-pre-release` first |

**When a bump still counts.** Three things must be true: the record just before the `Release X.Y.Z` commit said ready for that version; the commit changed only what a bump changes; and since then only `docs/pre-release-checklist/` and `docs/curseforge.json` have changed. The pre-bump `ready` test cannot be used here, because the bump itself makes it fail.

**A yes covers one run.** After a stop, running again shows the question with only the steps that are left. **[Proposal]**

### 7.5 Ends

- "Released X.Y.Z: tag pushed." Then the two duties `releasing-§5` sets: run `wow-curseforge-journal` to confirm the build, and close the issues this release fixed (listed).
- "X.Y.Z is ready to go: tag created, not pushed."
- "Stopped at `<step>`. The version is / is not public. No tag was made."

---

## 8. The other three orchestrators

### 8.1 `wow-new-addon` [Owner]

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `scaffold` | `wow-scaffold` | `<Name> clients=<value> <retail> <forever> git <description>` | subagent, in the parent folder | the folder exists, or a playbook cannot be fetched |
| 2 `readme` | `wow-readme` | `apply commit clients=<value>` | subagent | a red gate |
| 3 `tests` | `wow-automated-tests` | `clients=<value>` | subagent, exclusive | lint or tests fail |
| 4 `audit` | `wow-standards-audit` (agent) | `clients=<value>` | subagent | the standard cannot be fetched |
| 5 `roster` | `wow-scaffold` | `roster <Name>` | main | `../WowAddonStandards` is dirty |

**Questions, once, at the start:** name and one-line purpose; which clients; the Interface numbers if unsure; whether it may run `git init` and commit locally. Steps 2 to 4 start from a clean commit and make their own, so they need a repository. If the answer is no, only the scaffold runs, and the end message lists the commands that are left. **[Proposal]**

**The roster problem.** Several specialists look the addon up in the roster, and the helper fails for an addon that is not there. The row is written in another repo, so it must not come early from a subagent. `clients=<value>` fills the gap: it is used only when the roster has no row. The audit then reports the missing row as "expected, step 5". **[Proposal]**

**No profile check refusal.** The repo does not exist yet. The exemption that `wow-new-addon` has today must hold for it and for `wow-scaffold`.

**What the README step would ask** is listed in the end message. A new addon has no attempt file.

**Ends:** "Created `<Name>`: tests pass, N audit findings (listed). Roster row on branch `<branch>` in WowAddonStandards, not pushed." Findings are reported, not fixed, since a new addon has nothing to release.

### 8.2 `wow-health` [Owner]

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `review` | `review` (agent) | `all` | subagent | never |
| 2 `audit` | `wow-standards-audit` (agent) | | subagent | the standard cannot be fetched |
| 3 `find` | `issue-audit` | `plans` | subagent | `gh` is not available |
| 4 `file` | `issue-audit` | `file=<list>` | main | the owner says no |

- Review and audit run one after the other. They write different folders, but both commit, and two commits at once in one repo can mix files.
- `issue-audit` sweeps far more than this job needs: TODO markers, docs, stashes, memory. A new `plans` source limits it to the newest audit plan and the newest review plan. **[Proposal]**
- In an established repo, `issue-audit` creates labels and repairs stray issues before it asks (`commands/issue-audit.md:76-111`) **[Fact]**. In orchestrated mode it lists those writes instead.
- **One question:** "File these N issues?", grouped by addon and severity. All are filed as `state:untriaged`. Writes are spaced out.
- **The `bug` label** decides whether an issue blocks a release (B9 reads `bug` plus critical or high). A review finding that is wrong behavior gets `bug`. A standard deviation does not. **[Proposal P9]**

**Ends:** "Filed N issues (M were already tracked). Next: `/dev-copilot:issue-triage`." Or "Nothing new."

### 8.3 `wow-curseforge-journal` [Owner]

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `releases` | `wow-curseforge-releases` | `<scope>` | subagent | no API key, or the journal has uncommitted changes |
| 2 `comments` | `wow-curseforge-comments` | `<scope> [push] [--no-issues]` | main | as above |

- Never side by side: both write and commit in the same journal repo, and both refuse uncommitted journal changes.
- `all` goes to each specialist as one run. It is not split by addon.
- Comments run in the main session because each bug report or request is offered to the owner before it is filed.
- `push` goes to the second step only, so one push carries both commits.

**Ends:** the two reports, one after the other.

---

## 9. Specialists that change

### 9.1 `wow-release-checklist` (new, from `wow-pre-release-check`) [Proposal, decision 9]

**One task:** evaluate the standard's releasing checklist, read fresh from the standard, and record the answer. It is **read-only apart from its record and the attempt file**. The record is still `docs/pre-release-checklist/<YYYY-MM-DD>/`.

`argument-hint: [propose | after-bump] [commit] [version=X.Y.Z] [retail=<n>] [forever=<n>] [curseforge=<file>] [rulings=<file>] [all | <Addon>...]`

- It keeps every check, evidence rule and state of today's command, and the staleness line for screenshots that `bump-version` prints today.
- `propose` only works out the version and drafts the release notes, after the de-AI pass. When the owner has chosen a number or edited the notes, it returns theirs. It writes nothing.
- `version=X.Y.Z` stores the owner's own number in the attempt file. Only the owner's word goes there.
- **`after-bump` is said, not guessed.** Today's command decides "the bump has run" from the TOC. That is wrong for an addon that was bumped and never tagged.
- **It runs on a dirty tree when orchestrated**, because it runs last even after a failure. It evaluates HEAD, reports B1 as `block` with the paths, marks the quick gate `not evaluated`, and commits only its own files, by name.
- A missing upgrade test (B10) comes back as a `code` question. The Interface numbers come from its arguments, or else from the attempt file. A number that is `unsure` leaves B5 `not evaluated`, which blocks.
- **It says `blocked` whenever a question that changes files or blocks the release is still open**, whatever the checklist rows say. An open P1 sim row is such a question. Today `bump-version` stops on it (`profiles/wow/bump-version.md:456-458`), and that must not be lost.
- `curseforge=<file>` is the result of the main session's CurseForge check. Without it, B14 is `not evaluated` in a subagent. The specialist never opens the browser when orchestrated.
- It adds one file, `result.json`. The five existing files stay.

```json
{
  "schema": 1,
  "addon": "KickCD", "date": "2026-12-28",
  "moment": "check | after-bump",
  "verdict": "ready | blocked",
  "evaluated_head": "<sha>",
  "standard_version": "2.151.0", "libka0s": "v1.147.0",
  "interface": {"retail": "120107", "forever": "16001", "confirmed_by": "owner | command", "date": "..."},
  "states": {"B1": "pass", "B12": "owed", "W4": "n/a"},
  "version": {"value": "2.3.0", "chosen_by": "checklist | owner", "level": "minor",
              "why": ["<sha> <subject>"], "notes": "...", "perf_note": null},
  "battery": {"bundle": "docs/automated-tests/<run>", "sha": "<sha>", "release": "2.3.0"},
  "closed_deviations": [{"id": "KICKCD-E-01", "commit": "<sha>", "read_at": "path:line"}],
  "waivers": [], "questions": [],
  "steps": [{"id": "docs", "status": "done", "head": "<sha>", "commits": ["<sha>"]}]
}
```

`waivers` and `questions` are copies from the attempt file, so the frozen record shows what the verdict rested on. The attempt file stays the one place they are kept.

### 9.2 The ready test: one helper, three callers [Proposal]

`scripts/prerelease.py ready --repo <path> [--version X.Y.Z] [--after-bump]` prints `ready`, or `not ready` with every reason. `bump-version`, `wow-release` and `wow-tag-release` all call it. None decides for itself.

**Before the bump**, ready means all of these:

1. The newest record at HEAD is committed, says `ready`, and its moment is `check`. The helper checks the states too, not only the verdict: every blocker is `pass`, `n/a` or waived, except B12 and B14, which may be `owed`.
2. The tree is clean.
3. Between `evaluated_head` and HEAD, only `docs/pre-release-checklist/` changed. Compare the trees, not the commit list. The record's own commit always sits on top of the commit it describes, so "same HEAD" can never be true.
4. The newest LibKa0s tag, the standard's version and the list of open critical and high bugs, read again now, still give the same answer.
5. The battery names this version **and still covers the tree** (section 6.4). A battery run before a library or code change does not count.
6. The attempt file has no open question that changes files or blocks the release. An accepted answer whose work is not done counts as open (section 4.10).

This is stricter than section 6.4 on purpose. "Nothing changed since" is the owner's wording. If something did change, `wow-pre-release` runs again and skips what still holds, so strict is cheap.

**After the bump** (`--after-bump`), ready means: the newest record has moment `after-bump` and verdict `ready`; **no blocker is `owed`**, each is `pass`, `n/a` or waived; points 2, 3, 5 and 6 hold; HEAD is the default branch, and it equals origin's. This is what `wow-tag-release` needs.

`state` (section 7.4) is a third question for the same helper: where an unfinished release stands.

### 9.3 `wow-apply-fixes` (new) [Proposal P4]

**One task:** make the code changes the owner ruled in.

- Input: `rulings=<file>`. It takes every accepted `code` item filed under `fixes`: an audit or review row (`docs/audits/<date>/05_EXECUTION_PLAN.md`, `docs/reviews/<date>/04_EXECUTION_PLAN.md`), a failing test, a function above CCN 15, a missing upgrade test. Run by hand, it also takes `<bundle> <ids>`.
- A test first, then the fix, then the addon's gate, then one commit per item. The subject starts with the item's id (`KICKCD-E-01: ...`), so the checklist can find the fix.
- It never picks work itself, never edits the frozen bundle, never touches `libs/` or `tests/_kit/`.
- A fix that turns out bigger than its row is left undone and returned as a new question.
- New library features are not its job; `wow-revendor-libka0s` already implements those.

### 9.4 `wow-scaffold` (new) [Owner]

Takes today's `wow-new-addon` text: fetch the playbook and context pack, lay out files, starters, tests, `DEPENDENCIES.md`, and the README text. It loses three things that are now steps of their own: the README check and de-AI pass, the first test bundle, and the roster row (kept as the separate `roster <Name>` mode). It asks nothing when orchestrated. It runs `git init` and makes the first commit only when given `git`.

### 9.5 `bump-version`

For **addons** it only bumps **[Proposal, decision 10]**:

1. Call `prerelease.py ready --version X.Y.Z`. Not ready: refuse, print every reason, change nothing, name `wow-pre-release`.
2. Edit the TOC version, code constants, version mentions in living docs other than the README, and the README. The README is written from `readme-after-bump` (section 7.1), which uses the notes and the perf sentence in `result.json`.
3. With `commit`: commit those files as `Release X.Y.Z`. Today the WoW version refuses `commit`; that changes for addons. `tag` and `push` stay refused.

Out of the addon path: the pre-release check (Step 0b), the sample data refresh (1b), the showcase line (1c), the battery (2) and the analysis write-up. They move to the specialists above.

**If the TOC version was bumped but never tagged** (this happened to 14 addons on 2026-12-26), a new number retitles that Version History row. It does not add a second one. If the number is the same one again, the row gets the new date and notes, and there is still one new `Release X.Y.Z` commit, on top of the new battery.

**LibKa0s and generic repos keep today's full gate.** LibKa0s has no pre-release record and releases by its own document. This is the easiest thing to break in the whole change, so it gets its own tests.

### 9.6 `finalize`

One new, generic-safe argument: `no-sync` skips step 3a. Without it, `finalize` rewrites docs after the owner has approved them. Default behavior does not change. Chains call it with one repo at a time (section 4.3). In the WoW overlay, the line that looks for a release bundle inside the bump commit (`profiles/wow/finalize.md:51`) now looks for a ready record.

### 9.7 `wow-tag-release` (new) [Proposal P5]

**One task:** create one annotated tag and, with `push`, push that tag.

- `X.Y.Z [push]`. Calls `prerelease.py ready --after-bump --version X.Y.Z`. Refuses if not ready or if the tag already exists. The one case it accepts is a tag that sits on this HEAD but is not on origin yet: with `push`, it pushes that tag.
- The tag is `X.Y.Z-release`, on HEAD. It pushes by name, never `--tags`, never `--force`. It never moves a tag.
- Run by hand, it asks first. Inside `wow-release`, the owner's yes that named the tag is the ask.

### 9.8 `wow-validate-seeds` (renamed)

The new name and its place in pre-release are **[Owner]**. WoW-only, `n/a` without a contract, and `all-flavors` are **[Proposal P13]**.

- The overlay `profiles/wow/validate-seeds.md` is folded into the command and deleted.
- **The contract file keeps its name, `docs/validate-seeds.md`** **[Proposal P7]**. Fourteen repos ship it. LibKa0s writes that path into the header of a shipped file, so renaming it would change library bytes.
- It gains `all-flavors`, so one agent does an addon's flavors in turn.
- Run by hand with no contract, it stops, as now. In pre-release, no contract means `n/a`. Nine of the 22 roster addons have none.
- New candidates and rows marked `needs owner review` come back as questions. An answer is stored through the contract's own tool, never by hand.
- **Two defects to fix here.** The overlay says a flavor is `retail` or `forever` and stops otherwise (`profiles/wow/validate-seeds.md:21`), but TradeCraft's only flavor is `forever-matcats`. Accept `<client>` or `<client>-<suffix>`. It also says a library ships no seed lists; LibKa0s has five flavors.

### 9.9 `wow-settings` (merges three) [Owner]

**One task:** make the settings panel complete, well arranged and clearly worded. One inventory, one round of rulings.

**Arguments [Proposal]:** `[review | apply] [coverage | layout | words]... [all | <Addon>... | LibKa0s] [focus] [commit]`. No step: continue the newest open bundle, or start a review. No part named: all three.

**Bundle [Proposal P6]:** `docs/settings/<YYYY-MM-DD>/`

| File | Holds |
|---|---|
| `01_INVENTORY.md` | Every element, knob and row, once, per client |
| `02_FINDINGS.md` | What is missing (SC-n), misplaced (SL-n) or badly worded (SR-n) |
| `03_PROPOSAL.md` | One target panel, the decisions, mockups, the fixed-by-design draft |
| `04_PLAN.md` | `Status:`, `Lenses:`, rulings, ledger |

Status runs `awaiting rulings` > `building` > `closed`. Files 01 to 03 freeze at the rulings.

**How three jobs become one round:**

1. Coverage runs first and says which settings to add.
2. Layout then arranges the panel **as it would be with those settings**.
3. Words then checks existing rows and proposed rows alike, so a new row is worded right the first time.
4. The owner rules **decisions**, not findings. A decision states its consequences ("adding *Unit visibility* also gives it its own tab"). They are not asked again.
5. Where a layout choice depends on another answer, the proposal states the condition and the fallback.
6. After the rulings, the layout is worked out again from the answers, before any code.

**Build order:** moves of existing rows; new settings, one commit each; the fixed-by-design register; wording, one commit per tab; then a sweep of location texts, Defaults tooltips and docs.

**What must survive from the three specs:** the stop before code; code only, never screenshots; stored setting paths never move for layout or wording; today's value is the default; the check table with all 14 names; the LibKa0s mode; `later` and `keep` rulings carried forward from old bundles; smoke rows blank; `all` never includes LibKa0s; library-composed rows never patched in the addon.

Old bundles stay where they are and are read as history. None is open.

It is owner-run. No orchestrator calls it **[Fact, from the owner's chains]**. It can still split under the contract: review in a subagent, rulings in the main session, apply in a subagent.

### 9.10 Orchestrated mode, per remaining specialist

| Specialist | What changes |
|---|---|
| `wow-revendor-libka0s` | Steps 0 to 4 run as routine. An existing `icons:` or `forever:` line that the evidence supports is kept without asking; a new or changed one is a question. Adoption candidates become questions. Accepted ones in the attempt file are built, one commit each, even when the vendored tag is already the newest. By hand, the interview stays. Its check of every roster addon's newest bundle runs once, in the main session. |
| `wow-revendor-standards` | Commit its changes. Unsure prose, comment citations, `.gitattributes` and misfiled quirks become questions. It also rewrites retired skill names in living docs (section 11). |
| `wow-bump-interface` | Commit. Takes both numbers. A number passed as `unsure` is left alone and comes back as a question. |
| `wow-standards-audit` agent | Commit its bundle. Accept `clients=`. Fix the same-day rule: the agent says append to today's folder, the playbook says `-2` (`agents/wow-standards-audit.md:447`; `WAS:AUDIT.md:37`). |
| `review` agent | Commit its bundle. Use the same `-2` rule. |
| `wow-test-sim-mode-data` | `release` already asks nothing and commits. Return deferred rows as questions. An open P1 is marked `blocks_release`. The caller's name changes from `bump-version`. |
| `sync-docs` (overlay) | `no-readme`. Commit. Drop the "more than 10 items" question. Comment citations, dead exports, claims it cannot find and missing documents become questions. |
| `wow-readme` | Return its "ask" list as questions. Accept `clients=`. |
| `wow-automated-tests` | `trial`, `release=`; commit. In a chain, `release=` returns failures as `code` questions. Takes over the release gate and the analysis write-up, including the sim data section, read from the newest `docs/test-sim/` bundle. |
| `issue-audit` (overlay) | `plans`; list-only; `file=<list>`. |
| `wow-update-curseforge-project` | `check ref= readme=`; `apply approved=<file>` applies exactly those rows, to the expected values, without asking again. By hand, it still asks. |

---

## 10. Changes to the standard

One minor release: v2.151.0, or the next free number if another session releases first. The skills read the standard live and follow it over their own text. So **the standard goes out before the plugin stage that depends on it, or at the same time**.

### 10.1 By section

| Section | Change |
|---|---|
| `releasing` intro | `wow-release-checklist` evaluates §2 and changes nothing but its record. `wow-pre-release` fixes, then runs it. `wow-release` runs it again before the tag. `bump-version` refuses without a ready result. |
| `releasing-§2` *Evaluated by* | The `bump` moment goes. B4's battery and B15 are evaluated at `check`. B12 and B14 stay `after bump`. |
| `releasing-§2` *The report* | The read-only rule now binds the checklist only. New paragraph: what pre-release fixes without asking, what it puts in the one list, that it commits locally, and that it never pushes, bumps, tags or clears a smoke row. |
| `releasing-§2` *The record* | Add `result.json`, and the living `attempt.json` beside the dated folders. The record is committed after the battery's bundle. Questions, answers, waivers and confirmed numbers live in the attempt file until the tag. After the bump, no blocker may be `owed`. The verdict is blocked while a question that changes files or blocks the release is open. |
| `releasing-§2` *Waivers* (new) | Which ids the owner may waive, and that a waiver has a date and a reason and ends with the tag. **[Proposal P10]** |
| `releasing-§2.B1` | At `check`: clean tree, and the branch contains all of origin's default branch. "On the default branch" becomes an `after bump` half. |
| `releasing-§2.B2, B3, B5, B6` | *Fix* becomes `wow-update`. |
| `releasing-§2.B4` | Both halves at `check`. The bundle comes before the bump. After the bump it still counts when everything since its commit is documents, plus files that differ only by the old version number replaced with the new one. The quick gate runs again at HEAD. |
| `releasing-§2.B13` | *Fix* is run by pre-release. The checklist still reads in report-only form; after the bump it looks only at files changed since the last clean read. |
| `releasing-§2.B14` | At `check`, evaluate one half: `docs/curseforge.json` exists. The rest stays after the bump. |
| `releasing-§2.B15, B16` | The actor is pre-release. B15 also says: a P1 row left open blocks. |
| `releasing-§2.B17` (new) | No open MUST deviation in the newest audit, at the grade the owner sets (open question 2). Audit bundles are frozen, so *open* needs a definition. A row is **closed** when a commit after the audit starts with its id **and** the checklist reads the cited lines at HEAD and finds the rule met; the commit is the evidence. A documented deviation or a waiver also closes it. Otherwise it is open. The grade is read from each row, because audits lay it out differently. |
| `releasing-§2.W5` (new) | Seed lists are checked against the current game build; `n/a` with no contract. **[Proposal P15]** |
| `releasing-§3` | The checklist proposes. The owner confirms in `wow-release`'s one question. |
| `releasing-§4` | Rewritten: (1) pre-release, with update inside it; (2) the owner clears their list; (3) one yes; (4) bump commit; (5) merge and push; (6) CurseForge, and push the logo hash if one was written; (7) re-check and push its record; (8) tag; (9) push the tag. A yes that names version, merge, pushes, sync and tag is the owner's ask for exactly those steps. A stop ends it. No other tool tags. |
| `releasing-§5` | No rule change. `wow-release` prints these as the next steps. |
| `automated-tests-§3, §6` | The bundle is made for the proposed version, on the commit the release is cut from, before the bump. Same sentence as B4: after it, only documents may change, and the bump may replace the old version number with the new one. The quick gate runs again at the end. The perf-skip sentence stays a MUST. |
| `performance-§10`, `versioning-git` | Same wording change for "in the same change that bumps the version". The Git workflow rules already allow the single yes; say so. |
| `preview-mode`, *Kept current at every release* | The actor becomes pre-release. "Without asking" stays. |
| `clients-§10`, `open-evolutions` | New command name. One sentence: pre-release runs it for every flavor and applies only what stored rulings decide. |
| `options-ui-§25, §27, §31 to §35` | `wow-settings` and `docs/settings/<date>/`. §35 today demands one `findings.md` and a separate run after coverage; rewrite both. |
| `anti-patterns` #141, #145 to #147 | These start counting for an addon at its first settings bundle. Accept the new folder **or** the old ones, or KickCD and LibKa0s lose their starting point. Read `Lenses:`, so a words-only bundle does not start #141. |
| `documentation-§3, §6`, `audit-review-history` | Add `docs/settings/` to the frozen folders; keep the three old names. New command names. |

Also restated, and to be updated together: `STANDARDS.md`, `EXECUTIVE_SUMMARY.md`, `NEW_ADDON_CONTEXT.md`, `AUTOMATED_TESTS.md`, `AUDIT.md` (release record check, settings bundle lookup, "do not run the pre-release from an audit": it would now loop), `NEW_ADDON.md` (which step belongs to which skill), `CLAUDE.md`, `README.md`, `docs/ARCHITECTURE.md`.

**No id changes meaning.** B1 to B16 and W1 to W4 keep their numbers.

### 10.2 Earlier rulings this replaces

The changelog must name them.

| Earlier ruling | Now |
|---|---|
| 2026-12-24, ruling 9: the pre-release check is read-only | Pre-release fixes; the checklist inside it is read-only |
| Same: `bump-version` runs the check as its first gate | It refuses without a ready result |
| Same: tagging and pushing are a separate ask | One yes that names both |
| 2026-12-28: the bump refreshes the sample data | Pre-release does it. "Without asking" stands. |
| `releasing-§4` step 4: version, battery bundle and record go in one commit | Battery, record and bump are three commits, in that order, because the runner refuses a dirty tree |

**Still standing:** no GitHub issue for a pre-release finding; B14 after the bump; no screenshots in the settings review; no re-tagging; no tag unless the owner asks; smoke rows cleared only by the owner.

### 10.3 Side effect to know about

A new standard version makes B3 and B6 fail in every addon until its quirks stamp is refreshed. The `update` step does that.

---

## 11. Renames and the reference sweep

**Rule [Proposal, decision 11]:** no aliases. Live text in the plugin and the standard is swept. Dated records stay as they are.

**Plugin:** `README.md`, `CLAUDE.md`, `DEPENDENCIES.md`, `docs/ARCHITECTURE.md`, both manifest descriptions, `scripts/prerelease.py` (docstring), `scripts/test_command_specs.py`, `profiles/wow/{bump-version,run-tests,finalize,sync-docs}.md`, and the specs that name a neighbor: `wow-readme`, `wow-revendor-libka0s`, `wow-test-sim-mode-data`.

**Standard:** the files in 10.1. Leave `standards/CHANGELOG.md` and `harvests/` alone.

**Left alone in the plugin:** `docs/audits`, `docs/reviews`, `docs/superpowers`, and dated history lines in `CLAUDE.md`.

**The gap in decision 11.** The old names are also in live files of LibKa0s and 16 addons: line 3 of all 14 seed contracts, documentation maps, tool docstrings, a few code comments. With no aliases, those lines name commands that do not exist. **[Proposal P11]** `wow-revendor-standards` already rewrites retired names in an addon's docs. Give it a small table of retired skill names. Each addon is then fixed at its next `wow-update`. Code comments stay a question, as today. The comment inside LibKa0s's test kit waits for the next kit release.

**Existing drift to fix on the way:** `CLAUDE.md:11` says 2.38.2 while the manifest says 2.39.0; `README.md:5` names standard v2.124.0; the two manifest descriptions differ.

---

## 12. README and `docs/wow-skills.md` [Owner]

**README.** Replace `### WoW-only` with a short `## WoW skills`, placed before `## Subagents`:

- two sentences on orchestrators and specialists;
- the six-row orchestrator table (section 3);
- "Every specialist, each chain and which one to run: `docs/wow-skills.md`".

Move `validate-seeds` out of the shared table. Add `docs/wow-skills.md` to `## Documentation`. Add a small "old name, new name" table beside the existing migration section.

**`docs/wow-skills.md`**, in this order:

1. **Which one do I run?** A table (below).
2. **The six chains**, each with its steps, its question and its end states.
3. **Every specialist**, grouped: libraries and standard, game data, docs, tests and audits, settings, CurseForge, release. One line each, its arguments, and which chains use it.
4. **What you need**: network, the LibKa0s checkout, `gh`, the CurseForge key, a logged-in browser. This moves from the README.

| I want to... | Run |
|---|---|
| Start a new addon | `wow-new-addon` |
| Take in a new LibKa0s, standard or game patch | `wow-update` |
| Get an addon ready to release | `wow-pre-release` |
| Ship it | `wow-release` |
| See what is wrong with an addon | `wow-health` |
| See new downloads and comments | `wow-curseforge-journal` |
| Improve the settings panel | `wow-settings` |
| Record a perf capture I just took | `wow-perf-analysis` |
| Make new screenshots | `wow-screenshot-showcase` |
| Fix only the README, the seeds or the sample data | that specialist, by hand |

`docs/ARCHITECTURE.md` needs a row for the new doc, one for `orchestration/`, and new counts. `CLAUDE.md` needs both as well. The plugin's own `sync-docs` expects commands to be in the README; the README line pointing at the full list must be explicit enough to satisfy it.

---

## 13. Tests

### 13.1 New: `scripts/test_wow_skills.py`

One constant holds the registry: orchestrators, specialists, and each chain as in this doc.

1. The registry equals the `commands/wow-*.md` files.
2. Every orchestrator is in the README section. Every skill is in `docs/wow-skills.md` exactly once in the specialist list or the chain list. The counts in `docs/ARCHITECTURE.md` match.
3. Each orchestrator has exactly one `## Chain` table, and its steps equal the registry.
4. Every skill a chain names exists.
5. Orchestrators call specialists and shared commands only. The two allowed exceptions: pre-release uses update, release uses pre-release. No loops.
6. At most 150 lines, and none of the forbidden content in 4.1.
7. Steps that ask, push, write to GitHub or use the browser are marked `main`. Every `finalize` row takes one repo.
8. Every specialist in a chain has an `## Orchestrated mode` section (in the overlay for shared commands).
9. No live file names a removed skill. Allowed: the README rename table, dated history, the contract filename.
10. `wow-release` has one confirmation that lists version, notes, steps, tag and tag push. `wow-pre-release` says one stop, and says smoke checks are never marked passed.

### 13.2 New: the script

Run `wow-chain.js` in `node` with stand-in agents. Check: order inside one addon; a failure skips to the *always* step, also when it left a dirty tree; one addon failing does not stop another; nothing runs beside an exclusive step; `{version}`, `{retail}` and `{forever}` are filled in; `rulings=` reaches every step; an agent returning nothing counts as failed. Skip with a clear message if `node` is missing.

### 13.3 `scripts/test_prerelease.py`, over throwaway repos

- `ready`: record commit on top; `--no-ff` merge; a code commit after the record; a dirty tree; wrong version; blocked verdict; uncommitted record; newer LibKa0s tag; no record; an open question that changes files; an open P1; **a battery, then a `libs/` change** (not ready).
- `ready --after-bump`: on and off the default branch, pushed and not; **an `owed` B14** (not ready).
- `holds`: battery kept after a smoke-only commit; lost after a `.lua`, TOC, `libs/` or `tests/` change; kept over a clean bump commit; **lost when the bump commit also carries a real code change**; `sim` lost when `preview-mode` changed; **`libka0s` is current but one accepted feature waits** (runs); a fix committed in the same run makes `sim` and `docs` run.
- Cut off at step 6: a second run skips the steps whose commits carry the trailer, and checks docs again if they left no commit.
- The attempt file: stopped at the list and started again (every question is still there, and still counts as open); an answer applied once only; an accepted answer not yet applied still blocks; "leave" on an open P1 does not close it; a new file after the tag; `apply_in` set from the kind.
- `state`: every row of 7.4, including a blocked re-check, and a bump followed by a code change.
- `readme-after-bump`: a new row; a retitled row; the perf sentence; the same text that `bump-version` writes.
- Smoke-only dirt: only `Result:` text changed (accepted); any other line (stops).
- B17: a commit that names the id but leaves the rule broken stays open.
- A version chosen by the owner beats the proposal, until the tag.
- No release tag: no proposal.

### 13.4 Existing tests to rewrite

In `scripts/test_command_specs.py`: `SettingsCoverageSpec`, `SettingsReviewSpec`, `PreReleaseCheckSpec`, `ReleaseRefreshesTestSimData`, and `test_pre_release_check_runs_it_as_b16`. Port what they protect; do not just delete them. The most important: never asks for screenshots, no fix without a ruling, every `releasing-§2` id described, no GitHub issues from the check, an open P1 stops the release, and the perf-skip sentence reaches the release notes.

In the `cfproject` tests: a ref that is not the default branch, with links still naming the default branch; `ref=` with `apply` is refused; a description that matches the expected hash, and one that does not.

Add: `bump-version` on a library and on a generic repo still has its full gate; `finalize` without `no-sync` still syncs docs.

`scripts/check_overlays.py` needs no rule change. Removing `commands/validate-seeds.md` without its overlay makes it fail, which is right.

### 13.5 Trying it for real

After the unit tests, and only with the owner's go-ahead: `wow-update` on one addon that is already current (expect no commits); `wow-pre-release` on one addon; stop it halfway and run it again; then `wow-release` on that addon with "do not push the tag".

---

## 14. Approaches

| | A. All in the main session | B. A fresh subagent per specialist | C. A script that drives everything |
|---|---|---|---|
| How | The session reads each spec in turn and does it | The Workflow tool runs each specialist; the main session asks, pushes and uses the browser | A program holds the state and calls Claude for each step |
| Good | Simplest. Can ask at any time. | Each spec gets a clean start. `all` runs side by side. Little text in the main session. Order is fixed by the script. | Most predictable. Strongest resume. |
| Bad | Ten long specs (up to 570 lines each) in one conversation. Later steps get less care. `all` is slow. | Specialists cannot ask, so each needs orchestrated mode. Uses more tokens. | A second system to maintain. Moves logic out of the skills. Poor at judgment. |

**Pick: B [Proposal, decision 8].** The owner's "Use ultracode" is read as "run specialists through the Workflow tool". That reading needs a yes.

B borrows one idea from C: the few facts that must be exact ("is it ready", "does this step still hold") are a small tested helper, not a judgment.

---

## 15. Delivery, in stages that each stand alone

Each stage ends with both repos' own gates green, docs in step, and nothing half-renamed. Merges, version bumps and tags in either repo wait for the owner.

| Stage | Contents | Needs the standard? | Usable after it |
|---|---|---|---|
| **0. Try the plumbing** | A throwaway chain on a scratch repo. Settle the three open points in 4.6. | No | Nothing ships |
| **1. The frame** | `orchestration/`, orchestrated mode for the three update specialists, tests and journal; the attempt file and `holds` for the update steps; `wow-update`, `wow-curseforge-journal`; README section; `docs/wow-skills.md`; the registry tests | Small: one sentence on the attempt file | Update and journal |
| **2. Health** | `plans` and list-only in `issue-audit`; agents commit their bundles; `wow-health` | No | Health |
| **3. Pre-release** | `wow-release-checklist`, `result.json`, `ready`, the rest of `holds`, `readme-after-bump`; `wow-apply-fixes`; `wow-validate-seeds`; orchestrated mode for sim, docs, README; battery release mode; `bump-version` only bumps; `wow-pre-release` | Yes: 10.1 except settings and the single yes | Pre-release. The owner releases by hand after it, step by step, as now. |
| **4. Release** | `state`; `no-sync`, `ref=`, `readme=`, `approved=`; `wow-tag-release`; `wow-release` | Yes: the single yes in `releasing-§4` | Release |
| **5. Settings** | `wow-settings`; the three old skills go | Yes: `options-ui`, `anti-patterns`, folder lists | One settings skill |
| **6. New addon** | `wow-scaffold`; `wow-new-addon` becomes a chain; `clients=` | Small: `NEW_ADDON.md` | New addon |
| **7. Addon sweep** | Retired names in addons, through `wow-update all` | No | No stale names |

- Stages 2, 5 and 6 can move earlier or later. Stage 4 needs 3; everything needs 1.
- In stage 3, `bump-version` and pre-release must ship together. If only one ships, either nothing runs the battery or two things do.
- **Settings bundles and the prose test.** LibKa0s's test kit does not skip `docs/settings/`, so an addon's gate would read the bundle. Add it to the kit's skip list in a LibKa0s release. Until then, bundles must pass the prose test.
- **Version numbers [Proposal P12].** The plugin's own rule makes a renamed or removed command a major version. Stages 1 and 2 are minor (2.40, 2.41). Stages 3 and 5 are breaking. Build both on one branch and release them together as 3.0.0, or accept a 3.0.0 and a 4.0.0. I would release them together.

### Risks

| Risk | What limits it |
|---|---|
| Subagents refused a commit in auto mode | Stage 0 checks it; the main session commits instead |
| A long `all` run is cut off | Every step commits; the same command resumes |
| Perf numbers fail under load | Batteries run one at a time, with nothing beside them |
| Many addons blocked at once by B17 | The owner sets the grade that blocks (open question 2); waivers exist (P10) |
| Question ids change between runs, so an answer is lost | Ids come from bundles; an answer that matches nothing is reported, never guessed |
| A step skips work it should do | `holds` is asked when the step starts, a waiting answer always wins, and the checklist runs the gate again |
| The seed or standard source is offline | That step fails for that addon and says so; nothing is called current unchecked |

---

## 16. Decisions taken

**Settled 2026-12-28.** The owner chose approach B's direction ("Use ultracode") and then told Claude to build
without further approval and to ask only when it cannot take the call. Every recommended answer and every
proposal below is therefore adopted as Claude's call, not as the owner's ruling: Workflow with one subagent per
step; open MUST findings block at Medium and above, Low ones warn (`releasing-§2.W6`); the battery runs in
pre-release; work is committed on a branch; P3 to P7 and P9 to P15 as written. Merges, pushes, version bumps and
tags in this build still wait for the owner.

### 16.1 Open questions, most important first

**1. May the orchestrators run their specialists through the Workflow tool, one fresh subagent per step?** (Decision 8, approach B.) Everything else is built on this. "Use ultracode" was read as a yes, but it was never said in so many words. *Recommended: yes.* The cost is more tokens, and one short agent even for a step with nothing to do. If no: approach A, with the same chain tables.

**2. Which open audit findings should block a release?** (P8.) Most MUST findings are graded Low, and many of those are about documentation:

| Last audit (2026-12-08) | MUST findings | Medium | Low |
|---|---|---|---|
| Aura Master | 6 | 1 | 5 |
| Loot History | 9 | 1 | 8 |
| KickCD | 8 | 2 | 6 |

Some may have been fixed since; I did not check.

- (a) Every open MUST blocks. Most addons then need fixes or waivers before their next release.
- (b) Medium and above blocks, and Low ones only warn (a new `releasing-§2.W6`). *Recommended.*
- (c) They all only warn.

**3. When should the release test battery run?** (P1.) *Recommended: in pre-release, for the proposed version.* A red suite then shows up before the yes. If the owner changes the number, it has to run again. The other way is inside `wow-release`, before the bump, where it can fail after the yes.

**4. Should pre-release and update commit to a branch, or to the local default branch?** (P2.) *Recommended: a branch.* The owner can drop it, and no unrelated push can carry it out.

### 16.2 The other proposals

A yes to all of these, with the four answers above, is enough to start planning.

| # | Proposal | If the answer is no |
|---|---|---|
| Decision 9 | `wow-release-checklist` is a separate specialist that only writes its record | The check lives inside pre-release, and release re-runs all of it |
| Decision 10 | For addons, `bump-version` only bumps and needs a ready result | It keeps its battery, which can then fail after the yes |
| Decision 11 | Old names go, with no aliases | Keep one-line stubs for one version |
| **P3** | The release question also offers "do not push the tag" | One yes always pushes it |
| **P4** | New specialist `wow-apply-fixes` for the code changes the owner accepts | Pre-release only lists them |
| **P5** | New specialist `wow-tag-release` | `bump-version` gets a `tag` mode for addons |
| **P6** | One settings folder, `docs/settings/<date>/`, four files; steps `review` and `apply` | Keep writing the three old folders |
| **P7** | `docs/validate-seeds.md` keeps its name | Rename in 14 repos, and cut a LibKa0s release |
| **P9** | In `wow-health`, only wrong behavior gets the `bug` label, so only that blocks a release | Deviations rated high also block |
| **P10** | The owner may waive B11 and B17, with date and reason. Smoke rows are never waived, only run or ruled. | No waivers; a missing capture always blocks |
| **P11** | Old names in addons are fixed by `wow-update` over time | Leave them |
| **P12** | Stages 3 and 5 release together as plugin 3.0.0 | Two major versions |
| **P13** | `wow-validate-seeds` is WoW-only, returns `n/a` for an addon with no contract, and can run every flavor in one go | Keep a generic version; the owner lists the flavors by hand |
| **P14** | A committed attempt file per addon keeps questions, answers, waivers and the chosen version until the tag | They go in each dated record and are copied forward from one to the next |
| **P15** | Stale seeds only warn (W5) | They block |
