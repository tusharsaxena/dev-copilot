# The orchestrator contract

How the main session runs a chain. The six orchestrators (`wow-new-addon`, `wow-update`,
`wow-pre-release`, `wow-release`, `wow-health`, `wow-curseforge-journal`) read this file and add only
their chain, their questions and their ends. Specialists point here for "Orchestrated mode" (section 9).

`<root>` is the plugin's install folder, the `root=` that `dev-copilot-profile` prints. "The helper" is
`python3 <root>/scripts/prerelease.py`; its `--help` gives the exact flags of each subcommand.

## 1. What an orchestrator file holds

At most 150 lines: frontmatter; the profile check; the line that points here; `## Chain`, one table with the
columns *Step, Skill, Arguments, Runs in, Stop when*; `## Questions`; `## Ends`, its end states word for word.

It holds no rule or citation of the standard, no fetch, no test or lint command, no GitHub or git write
command, no browser tool and no file edit. Work belongs to a specialist. Running a chain belongs here.

## 2. Scope

- No argument: the addon at the cwd. Names: those addons. `all`: every row of the *In-scope addons* table in
  `../WowAddonStandards/standards/ADDONS.md`. LibKa0s, the standard and the tooling repos are never in scope.
- Names match the roster's folder column, ignoring case. Refuse an unknown name by name; run the rest.
- With no name, a repo whose `kind` is not `addon` is not a scope: say so and stop.
- `all` runs addons side by side. Inside one addon, steps run in order. **Never two agents in one repo.**
- A step that does not apply to an addon returns `n/a` with the reason. That is never a failure.

## 3. Before the launch

Work out once, in the main session, what is the same for every addon:

1. `git fetch --tags` in each addon in scope, in `../LibKa0s` and in `../WowAddonStandards`. Agents do not fetch
   there. A fetch that fails is reported, and nothing that rests on it is called current.
2. The newest LibKa0s tag, from the remote and not from the local checkout. It is `{tag}`.
3. The standard's version, read from its remote.
4. The two Live Interface numbers, worked out as `wow-bump-interface` says. They are `{retail}` and `{forever}`.
   Pass one you are not sure of as `unsure`, unless the owner already confirmed it in that addon's attempt
   file. Never guess, and never save `unsure`. A number a command read travels only as an argument. A number the
   owner confirmed is saved with `set-interface --by owner` and committed with their answers (section 7);
   `--by owner` needs the owner's own word.
5. When the chain has a `libka0s` step: the pre-flight of `wow-revendor-libka0s` (Step 0, every roster addon's
   newest bundle), once. Put an addon's own mismatch in its `notes`.

Then, in each addon:

**The tree must be clean.** A dirty tree stops that addon and lists its files. Read them and ask the owner.
Never reset, stash, discard or clean. **One exception:** when the only uncommitted file is
`docs/smoke-tests.md` and only its results changed, the owner has filled them in. The helper's `smoke-dirt`
decides, not your reading: exit 0 says `results only` and lists the checks. List those rows, commit the file as
the owner's results, and go on. Any other exit, and the addon stops. Claude never writes a result itself.

**The branch.**

| Chain | Branch |
|---|---|
| `wow-update`, `wow-pre-release` | A work branch, as below |
| `wow-health` | The current branch. It changes no code; it commits its bundles. |
| `wow-release` | The branch pre-release left. `finalize` merges it. |
| `wow-new-addon` | The new repo's first branch |
| `wow-curseforge-journal` | The journal repo's default branch, as its specialists require |

- On a branch that is not the default one: stay there and say so.
- On the default branch, with an earlier chain branch (`feat/*-pre-release`, `feat/*-update`) that holds
  commits the default branch lacks: that run is unfinished. Switch to it and say so. If there are several, ask.
- Otherwise create `feat/<YYYY-MM-DD>-<pre-release|update>` from the default branch, or from origin's copy when
  the local one is only behind it. If the two have diverged, stop that addon and say so.
- If the run made no commit, go back to the default branch and delete the empty branch this run created.

## 4. The launch

**Call the Workflow tool.** The owner typed a command that says so, and that is their opt-in.

The tool refuses a script path inside the plugin folder. So copy `<root>/orchestration/wow-chain.js` with `cp` into
this session's scratchpad directory, and pass the copy's absolute path as `scriptPath`. Copy it again before every
launch, and never edit the copy. With no scratchpad directory, or if the tool refuses the copy too, Read the file and
pass its **whole text, unchanged**, as the inline `script`. Pass `args` as a real JSON value:

```json
{
  "chain": "wow-pre-release", "root": "<root>", "date": "<YYYY-MM-DD>",
  "rulings": true,
  "attribution": ["<each commit attribution line of this session>"],
  "vars": {"tag": "vX.Y.Z", "retail": "<number | unsure>", "forever": "<number | unsure>"},
  "repos": [{"name": "KickCD", "path": "/abs/path/KickCD", "vars": {}, "notes": ""}],
  "steps": [{"id": "libka0s", "skill": "wow-revendor-libka0s", "args": "{path} --tag {tag}"}]
}
```

Turn each table row into a step:

| In the row | In the step |
|---|---|
| Step, Skill, Arguments | `id`, `skill`, `args`. `{name}`, `{path}`, `{version}` come from the script; every other `{word}` must be in `vars`, or in that repo's own `vars`, which win. |
| Skill marked *(agent)* | also `"agent": "dev-copilot:<skill>"` |
| Runs in *exclusive* | `"exclusive": true`: nothing else runs beside it, in any addon |
| Runs in *always* | `"always": true`: it runs after a failure too |
| Runs in *parent folder* | `"parent": true`: the repo does not exist yet |
| Runs in *own check* | `"own_check": true`: the spec has its own rule for a dirty tree |
| *(section 11, git refused)* | `"no_commit": true`: the agent runs no `git init` and makes no commit |
| Skill that names an orchestrator | that orchestrator's own rows, in place. Never a workflow inside a workflow. |

- `rulings` is `true` for `wow-update` and `wow-pre-release`: every step gets the attempt file and saves its questions
  there. It is `"read"` for `wow-release`: its re-check reads the owner's version, notes, waivers and numbers from that
  file and changes nothing in it. It is `false` for every other chain.
- Rows that run in *main* are not steps of the script. Launch the subagent rows between two main rows as one
  workflow, and run the main rows yourself (section 6).
- `{version}` is `none` until the `version` step has returned one.
- Wait for the tool's own completion notice. Do not poll, and never wait on a process by its command line.
- To run the same chain again in this session, launch it the same way, from a fresh copy. **Leave
  `resumeFromRunId` out:** it replays the old answers. Use it only to continue a launch that was cut off.

**No Workflow tool.** Run the rows one after another with `Task`, one fresh agent per row, with the prompt
and result block that `promptFor` and `RESULT` in the script spell out. If `Task` is missing too, run them
inline, still in that order, and say so.

## 5. Reading what comes back

One row per addon: `results`, `stopped` (the step that failed, or null), `skipped`, `version`.

- An agent that returned nothing counts as `failed`. `failed` stops that addon only.
- A step `failed` because a commit was refused: read the listed files and the diff, run the addon's gate, and
  commit exactly those files yourself, with the step's `Wow-Chain:` trailer. Then run the chain again.
- **Distrust an audit summary** that calls a console, options toolkit, slash dispatcher, perf harness or test
  framework "missing": the library owns those. Distrust one that finds the disabled state clean, or that rests
  that on an earlier bundle. Have it checked again before you pass it on.
- Never repair a stopped step by hand. Report it with the real output.

## 6. Main-session rows

These rows ask the owner, push, write to GitHub, drive the browser or edit a second repo. A subagent has nobody
to ask, its pushes and GitHub writes are refused, and the browser is one shared window.

- Run the named command with the row's arguments, through the Skill tool or by reading its spec. It keeps
  every stop of its own.
- **`finalize` gets one repo per call**, one repo after another. Given several it starts agents, and the
  pushes would land in them.
- Space out GitHub writes.
- After each row check its *Stop when*. A stop ends that addon's chain.

## 7. The attempt file and the one list

`docs/pre-release-checklist/attempt.json` is one small committed file per addon. It holds the questions, answers,
waivers, chosen version and confirmed Interface numbers until the release tag. **Only the helper reads and
writes it** (`questions add | answer | applied | list`, `waive`, `set-version`, `set-interface`). It sets which
step carries an answer out, decides what is open, and starts a new file once a release tag contains the old one.

1. **First pass.** The whole chain runs. Each step saves its questions with its own commit, so a session that
   ends here loses nothing.
2. **The one list.** Read every open question with `questions list`, including those an earlier run left.
   Add any `needs_ruling` item in the results that is not in the file. Show them **once**, grouped by addon, then
   as *decide* (each with its evidence and a recommendation) and *do in game* (smoke rows, a capture, load
   checks). The first choice is "take all recommendations". The owner may leave any item. With no questions,
   there is no stop.
3. **Save the answers** and commit the attempt file **before** the second pass. `questions answer --file` takes a
   JSON object of id to answer; one unknown id and it saves nothing. Three kinds have their own command as well.
   `VERSION`: `set-version`, which also closes the question, so do not `answer` it. `INTERFACE:<retail|forever>`: `answer`,
   then `set-interface --by owner`, and put the number in that repo's `vars` for the second pass. A waiver:
   `waive`, only for an id the standard lets the owner waive. An answer
   is the owner's own word. Never fill one in for them. An item they left is saved as `leave` when it does not
   block the release. For a docs or README finding, `leave` has to be said about that item, because the checklist then
   passes over it (releasing-§2.B13, B16); one they did not mention stays open. One that blocks stays open: neither `leave` nor `no` closes it, only the work or a waiver
   the standard allows. Smoke rows are never waived.
4. **Second pass.** Run the same chain again. A step with an answer waiting always runs. The others ask whether
   their last result still holds, and return `unchanged` when it does.
5. **No second stop.** What the second pass finds is saved and goes in the end report. The next run asks it.
   A new finding that does not block the release never holds the battery back. Show those apart in the end report, as
   small leftovers, and recommend `leave` unless a player would notice. When the owner leaves them all, save and commit
   the answers and run the chain again: no code changed, so the battery still holds and only the checklist has work.

**A finding that belongs in LibKa0s** (its question says that a yes reports it upstream) is the main session's work,
because no step may write to GitHub. On a yes, file the issue in LibKa0s before the second pass, then mark the question
applied and commit that with the answers. The addon's own finding stays open until the library ships the fix.

**A library feature the owner declines** becomes a public issue. Its item in the list says so. File it only after
the owner rules "not now" or "never", the way `wow-revendor-libka0s` describes. An item they left files nothing.

The main session makes two small commits of its own: the owner's answers, and the owner's smoke results (section
3). Neither holds anything Claude decided. End each with the trailer `Wow-Chain: <chain>/answers` or
`Wow-Chain: <chain>/smoke`, in one block with the attribution lines.

## 8. Failure and resume

- State lives in git, in committed bundles and in the attempt file. Nothing depends on the chat or on a run id.
- **Resume is the same command again.** Each step asks `holds` when it starts, so it sees what the steps
  before it have just committed. Do not work out before the launch which steps to skip.
- A step that finished without a commit in a run that was cut off is simply checked again.
- A message from the owner during a run goes to the main session, not to the agents.

## 9. Orchestrated mode

What the word `orchestrated` in a specialist's arguments means. `promptFor` in the script gives each agent
the same rules.

1. **Never ask.** Turn each question into a `needs_ruling` item. With `rulings=<file>`, also save it there and
   commit it with your work. Silence is never a yes.
2. **Do everything the spec already applies without confirmation.**
3. **Take answers.** `rulings=<file>` is the attempt file. Apply the answers filed under your step first, and
   mark each one applied in the same commit. `leave` means "not in this release": do not ask it again unless its
   evidence changes. An answer that matches nothing is reported, never guessed.
4. **Start clean, end clean.** If `git status --porcelain` prints anything, return `failed` and touch nothing.
   Commit your own named files before you return, and only when the addon's gate is green. The dated record and the
   attempt file may be committed on a red gate, because they are how it is reported. A new question counts as a
   change. When nothing changed, make no commit. If you must fail with edits in the tree, leave them and list them
   in `changes`; never discard them. Three steps do not need a clean start: `wow-release-checklist`, which records
   a failure; `wow-scaffold`, which has no repo yet; `wow-curseforge-releases`, which checks its journal folder.
5. **Never push, merge, tag, bump or write to GitHub.**
6. **Ask first whether your work still holds**, with the helper's `holds --step <id>`. If it does, return
   `unchanged`. The steps `readme`, `version` and `checklist` are never skipped.
7. **Never mark a smoke check.** New rows have a blank Result.
8. **Report files.** If the Write tool refuses one, write it to the scratchpad and `cp` it into place.
9. **Long `lua` and `luacheck` runs go through `ka0s-bounded`.** Never wait on a process by its command line.
10. **Sign each commit** with `Wow-Chain: <orchestrator>/<step>`, in one block with the attribution lines. That is
    how a later run knows which commits a chain made.

**Permission to commit.** Running an orchestrator is the owner's ask for local commits on the work branch. It is
the named exception to "never commit" in a spec and to "no unasked commits" in an addon's `CLAUDE.md`. It is never
an ask to push. It does not hold where the owner said no to git (section 11). An agent that is refused a commit returns `failed` with the file list.

For the shared commands and the `review` agent the mode is written in their WoW overlays. Their generic behavior
stays the same.

### The result block

`RESULT` in `wow-chain.js` is the one copy of its shape. What the fields mean:

- `status`: `done`, `unchanged`, `n/a` or `failed`. A step with questions is still `done`.
- `kind` says who carries the answer out: `code` goes to the `fixes` step, every other kind back to the step that asked.
- In pre-release a failing suite or a function that is too complex is not `failed`. It is a `kind: code` question.
- `id` stays the same from run to run, or an answer cannot be matched. Use the bundle's own id. Otherwise build it
  from the thing itself: `TEST:<suite>:<case>`, `CCN:<file>:<function>`, `B10`.
- `version` and `notes` come from the `version` step only.
- `head` is the commit the step ended at. The checklist copies it into its record, and the next run measures "changed
  since the last docs sync" from it.

## 10. A release

This is what `wow-release` does around its one question. Everything before the question is read-only, except a
pre-release run when one is needed.

**Where are we?** Run the helper's `state` in each addon.

| It prints | Start at |
|---|---|
| `unbumped` | The ready test below, then the question |
| `bump-uncommitted` | Stop and show the files |
| `publish` | `publish` |
| `curseforge` | `curseforge`, which changes nothing if the page already matches, then `recheck` |
| `record` | `record` |
| `tag` | `tag` |
| `tag-unpushed` | Offer to push that tag |
| `stale` | `wow-pre-release` first, as for a tree that was never bumped. Then run `state` again and go on from what it prints: `stale` again means a new bump, so the ready test and the question. |

**Ready?** Run the helper's `ready`. If it says no, run `wow-pre-release`. If that does not end "ready", print its
end and leave the addon out. With `all`, list the addons left out before the question.

**CurseForge.** Skip this when that step is already done. Open the browser and check the login now, not after
the version is public. The bump will add a row to the README, and the page's description is a copy of the README.
So write the output of `readme-after-bump --version X.Y.Z` to a scratch file and run
`wow-update-curseforge-project check ref=<branch> readme=<file> orchestrated`. Its `approved.json` holds the rows
that will change; it approves nothing until the owner has seen them and said yes. After the bump is committed,
leave `readme=` out. The description is always listed as a row that will change. An addon that was never published
there (no TOC has an `## X-Curse-Project-ID:`) is `n/a`: open no browser, skip `curseforge` and `logo`, and pass
`none` as `{curseforge}`.

**Tag free.** `X.Y.Z-release` exists neither locally nor on origin, unless `state` says `tag-unpushed`.

**The yes.** Ask the one question of `wow-release`, with only the steps that are left. If the date has changed since
the preview, make the preview again first: the README row carries the date. **A yes covers one run.** After a stop,
the next run asks again.

- *Change the version or the notes*: save the owner's number or text with `set-version` and commit it. Run
  `wow-pre-release`, which skips what still holds. Then show the question again.
- *Yes, but do not push the tag*: run `tag` without `push`.

**After the yes**, addon by addon. One addon failing does not stop the others.

- `approved=<file>` is that `approved.json`, unchanged: exactly the rows shown at the question. A new difference is left alone and reported, and the re-check then stops the tag.
- `logo` runs only if `curseforge` made a commit. Unpushed, the page check would stay `owed`.
- Before `recheck`, read the page again with `wow-update-curseforge-project check orchestrated`, without
  `ref=` or `readme=`, after the last save. Pass the path of its `check.json` as `{curseforge}`.
- The re-check is told the version by the TOC. It copies the version and the notes from the ready record before the
  bump, and carries over the rows the bump cannot change.
- After `recheck`, read `verdict` and `states` in the record's `result.json`. If it is not `ready`, or any blocker
  is `owed`, stop there. `wow-tag-release` tests it again.
- Every stop says whether the version is public, and that no tag was made.

## 11. A new addon

- The repo does not exist yet, so the profile check never refuses. If the parent folder is itself inside a git
  checkout, the addon would be nested in another repo: warn the owner and ask before you go on.
- `repos` has one entry, with the path the addon will have. Its `vars` hold `clients` (`retail+forever`, `retail` or
  `forever`), `retail`, `forever` and `description`. A number its clients do not need is `none`.
- `clients=` is used only while the roster has no row for the addon. The audit then reports the missing row as
  "expected, step 5".
- If the owner said no to `git init`, launch the scaffold row alone, without the word `git` in its arguments and with
  `"no_commit": true` in the step. The other rows need a clean commit.

## 12. The CurseForge journal

`repos` has one entry, the journal repo (`Ka0sAddonsCommonTasks`), with the scope words in its `vars` as `scope`.
Pass the scope to each specialist as one run, `all` included; do not split it by addon. With no scope word, use the
name of the addon at the cwd. The two specialists never run side by side: both commit in that one repo.

## 13. The end report

Print one of the orchestrator's end states, word for word, with the blanks filled in. With several addons, print one
row per addon. Then list, when there are any: questions still open, what only the owner can do with its
`file:line`, answers that matched nothing, and stops with their real output. Say which branch the work is on
and that it is not pushed. Never say "ready" from the results alone: the helper's `ready` is what says it.
