# ARCHITECTURE.md — dev-copilot

Engineer context for **this** repository, and the hub of its doc set (`documentation-§8`).

> **This repo is a documentation-and-tooling repo** (`documentation-§8`), the collection's third repo
> kind beside addons and Ka0s-owned library repos. It ships nothing to the WoW client and vendors no
> payload into any addon's `libs/`, so §8's applicability lists govern it rather than the addon rule
> set. §8 reduces this file's mandated sections to **five**: Overview, Module Map read as the
> file-and-path map, Known Limitations, the documentation map and the deviation register. The five
> addon-runtime sections (Settings Schema, Message Bus, Slash Commands, Event Subscriptions, Taint
> Notes) are not written here as "not applicable" headings, because §8 says they **SHOULD NOT** be:
> the exemption is granted once, in the standard.

## Overview

A **Claude Code plugin**: Markdown command, agent and overlay specs, a stdlib-only Python profile
detector, overlay checker, release helper, CurseForge journal fetcher, roster Clients reader, per-slot Interface
rewriter and ForeverDB evidence helper, the `scripts/showcase/` package behind the screenshot-showcase and
CurseForge-project commands (stdlib-only apart from a render step that runs in a managed Pillow +
Playwright venv outside the repo), a contract and a Workflow script for the chains
(`orchestration/`), two hooks (line endings and bounded runs) with the bounded runner they
point at, and two JSON manifests. There is no compiled code and no package manifest. The root
`CLAUDE.md` is the full agent brief (purpose, repo profiles, the overlay contract, conventions and
footguns); `README.md` is the user-facing description of the plugin, with the WoW skills in `docs/wow-skills.md`; `DEPENDENCIES.md` is the
toolchain contract. This file holds what those three point at: the file-and-path map, the known
limitations and the doc register.

**How it is consumed.** The repo is its own marketplace. A user installs it with
`/plugin install dev-copilot@dev-copilot`; Claude Code copies it into its plugin cache, auto-discovers
`commands/` and `agents/` by directory (there is no registration file), puts `bin/` on `PATH` and
registers both hooks from `hooks/hooks.json`. `profiles/` is not discovered: overlays are plain files a
command Reads at run time from the detector's `root`.

**One plugin, two profiles.** Every command first runs `dev-copilot-profile` to classify the repo it is
in. In a `generic` repo it follows its base spec and never reads WoW text; in a `wow` repo (a Ka0s
addon, `LibKa0s`, `WowAddonStandards`, or a tooling repo such as this one, which opts in through its
`.dev-copilot` override) it also applies its `profiles/wow/<name>.md` overlay. Twenty-four of the twenty-six
`wow-*` commands refuse in a generic repo; `wow-new-addon` and `wow-scaffold` do not, because the addon they
create does not exist yet. Eleven of the WoW specialists and the WoW review fetch the living
Ka0s WoW Addon Standard over HTTPS at run time, so the standard can change without a plugin release.

## Module Map

Read as the **file-and-path map** (`documentation-§8`): which paths exist, what reads each one, and
which are **addressed by name or path** and therefore breaking to rename.

- `.claude-plugin/plugin.json` — plugin manifest; **the single source of truth for the version**.
  Read by Claude Code at install and reload.
- `.claude-plugin/marketplace.json` — marketplace entry; carries a **mirror of the description** (no
  version field of its own). Read by `/plugin marketplace add|update`.
- `.dev-copilot` — this repo's own profile override (`profile=wow`, `kind=tooling`), so its docs and
  reviews follow the WoW documentation lane. Without it the detector would call this repo `generic`.
  Read by `scripts/detect_profile.py`.
- `bin/dev-copilot-profile` — POSIX `sh` one-liner that `exec`s `python3 ../scripts/detect_profile.py`
  (resolved through `readlink -f`). Claude Code puts the plugin's `bin/` on `PATH`, so this is what
  makes the **bare** `dev-copilot-profile` in every Step 0 resolve. Keep it LF and `+x`.
- `bin/ka0s-curseforge` — the same shape for the CurseForge journal fetcher: a POSIX `sh` one-liner
  that `exec`s `python3 ../scripts/curseforge_journal.py`. Keep it LF and `+x`.
- `bin/ka0s-showcase` — the same shape for the showcase CLI: a POSIX `sh` one-liner that `exec`s
  `python3 ../scripts/showcase/cli.py`. Keep it LF and `+x`.
- `bin/ka0s-bounded` — the same shape for the bounded runner: a POSIX `sh` one-liner that `exec`s
  `../scripts/ka0s-bounded`, making the **bare** name `ka0s-bounded` resolve. Keep it LF and `+x`.
- `scripts/detect_profile.py` — the repo profile detector (`CLAUDE.md` § *Repo profiles*).
  `scripts/test_detect_profile.py` — its unit test (tempdir fixtures per kind, subdirectory, non-git
  dir, nested/Interface-less `.toc`, override with CRLF/comments/odd spacing, CLI key order).
- `scripts/check_overlays.py` — overlay ↔ base consistency checker (`CLAUDE.md` § *Overlay contract*);
  holds `STEP0_BLOCK` and the `SHARED` command list. `scripts/test_check_overlays.py` — its unit test.
- `scripts/curseforge_journal.py` — the CurseForge journal fetcher behind `wow-curseforge-releases`
  and `wow-curseforge-comments`: scope against the roster, the API key read literally, the journal-path
  guard, the Core API and site-endpoint fetches, and the journal merges. It writes only to
  `Ka0sAddonsCommonTasks/journal/curseforge/` (or `$KA0S_CF_JOURNAL`). `scripts/test_curseforge_journal.py` — its unit test,
  over synthetic payloads only.
- `scripts/roster_clients.py` — prints an addon's Clients value from the roster (`retail+forever`,
  `retail`, `retail-pending`, `forever`). The roster is `--roster`, else `$KA0S_GIT/WowAddonStandards/…`,
  else `../WowAddonStandards/standards/ADDONS.md` beside the **working directory's** git top-level (so it
  works from the installed plugin cache), then beside a linked worktree's main checkout, then under the
  working directory itself (the folder holding the checkouts), else beside the plugin root; `scripts/test_roster_clients.py` —
  its unit test.
  `scripts/bump_interface.py` — rewrites a TOC's `## Interface:` per client slot, Retail first, keeping
  the file's line endings; `scripts/test_bump_interface.py` — its unit test. Both back `wow-bump-interface`.
- `scripts/foreverdb.py` — the ForeverDB evidence helper a WoW `forever` seed contract runs (`wow-validate-seeds`,
  `Evidence: ForeverDB`): `status` (the newest `vYYYY.MM.DD.N` tag of
  `foreverfraddons/forever-db`, GitHub tags API then `git ls-remote`), `fetch` (the tag's TOC and Lua
  files from raw GitHub, or read-only from an install; the TOC Version check; its own reader for the
  generated Lua, which skips only the code files named in `CODE_FILES`; the row-count check against `meta.counts`) and `get`. It writes only to
  `${XDG_CACHE_HOME:-~/.cache}/ka0s-seeds/foreverdb/<tag>/`, never into a repo, because the data is
  GPL-3.0. `scripts/test_foreverdb.py` — its unit test, over an invented fixture, with no network.
- `scripts/prerelease.py` — the release helper. With no subcommand it prints the mechanical half of
  releasing-§2 and §3 as JSON for `wow-release-checklist`: the branch, the newest `<X.Y.Z>-release` tag, the
  smoke rows since it, the LibKa0s provenance against the remote's newest tag, the standard's stamps, the
  Interface numbers, the version proposal, the schema step, the hot-path files and more. Its subcommands are the
  tested decisions the orchestrators rest on: `ready [--after-bump]` (may this commit be released), `holds --step`
  (does a chain step's last result still hold), `state` (where a stopped release stands), `readme-after-bump`,
  `smoke-dirt`, and the attempt file's `questions`, `waive`, `set-version` and `set-interface`. It writes only
  `docs/pre-release-checklist/attempt.json`. `scripts/test_prerelease.py` — its unit test, over throwaway
  repos, with no network.
- `scripts/progress.py` — the facts behind one `progress-update`: `start` records the baseline, copies itself
  beside its state file and prints a cron expression; `tick` prints what changed since the last one (commits per
  repo, agents finished, running or silent) in at most five short lines. It writes only its state file and that
  copy. `scripts/test_progress.py` — its unit test, over an invented session folder and throwaway repos.
- `orchestration/` — what the six orchestrators share. `CONTRACT.md` is how the main session runs a chain, and
  what `orchestrated` means in a specialist's arguments. `wow-chain.js` is the one Workflow script; the main
  session launches a scratchpad copy of it, because the tool refuses a path inside the plugin folder. Claude Code
  loads neither by itself. `scripts/test_wow_chain.py` — runs the script in `node` with stand-in agents, and
  skips those cases when `node` is missing.
- `scripts/test_wow_skills.py` — the registry of the WoW skills: the 6 orchestrators, the 19 specialists and each
  chain. It checks them against the command files, the orchestrators' `## Chain` tables, `docs/wow-skills.md`,
  the README and this file, and that no live file names a removed skill.
- `scripts/showcase/` — the stdlib package behind `ka0s-showcase`, used by `wow-screenshot-showcase`,
  `wow-update-curseforge-project` and `wow-release-checklist` (`releasing-§2.W3`). `cli.py` is the entry point (run as a
  script; every subcommand prints one JSON object; exit 0 ok, 1 internal error, 2 invalid, 3 venv missing, 4
  dirty source, 5 unbuilt): `scope`, `validate`, `match`, `readme-screenshots`, `describe`, `staleness`, `cf-desired`,
  `cf-diff`, `cf-seed`, `venv-status`, `venv-ensure`, and the render steps `crop|render|anim|social` (`gif` is
  an alias of `anim`) and `anim-check`, which re-exec under the venv's Python. `repo.py` reads the roster, the TOC and the README from the addon's
  default branch with `git show`; `readme.py` rewrites the README `## Screenshots` section and makes the
  description's links absolute; `spec.py` validates `media/screenshots/showcase.json` and matches captures
  to shots; `skindefs.py` parses the vendored `SkinDefs.lua`/`SkinDefsOthers.lua`; `layout.py` does the
  callout, leader and Fan math; `slides.py` builds each 1920×1080 slide's HTML from the approved mockup,
  with `templates/slide.css`; `anim.py` fits and encodes the four animated decks (WebP and GIF,
  regular and hi-res) and reads one back for `anim-check`; `cfproject.py` builds the CurseForge project's desired state, validates and
  seeds `docs/curseforge.json`, and diffs against a live read. `render.py` and `crop.py` (and the encoders in
  `anim.py`, whose fitting is stdlib) need Pillow and Playwright, import them inside their functions,
  and run only under `~/.claude/dev-copilot/showcase/venv/`, which `venvboot.py` reports on and creates
  (pinned versions, only with the owner's OK). No module is named after a stdlib module, because the
  script's folder would shadow it. `scripts/test_showcase_{repo,readme,spec,layout,slides,anim,render,cfproject,cli}.py`
  — its unit tests; the render cases skip cleanly without the venv.
- `scripts/test_command_specs.py` — the command specs' own regression test: no positional parameter
  (`$1`, `${2}`, …) in any `commands/*.md`, since Claude Code substitutes them with the user's
  arguments (`$ARGUMENTS` is allowed), and the `ADDONS.md` roster patterns of `wow-revendor-libka0s`
  Step 0 and `profiles/wow/agent-review.md` run against a fixture copy of the roster's table rows,
  the quirks-file pairing (a spec naming `docs/midnight-quirks.md` must name `docs/forever-quirks.md`;
  `wow-revendor-standards` spells both vendored markers), no spec telling the agent to run
  `roster_clients.py` "from the plugin root" (it finds the roster from the working directory),
  and the line-ending stray count (`wow-revendor-standards`, and the identical copy in
  `agents/wow-standards-audit.md`) counts each stray once under sh, bash and zsh, whatever its name, `wow-revendor-libka0s`'s `LibKa0s forever:` read (3k) over an invented fixture, and the two CurseForge-page specs
  name only `ka0s-showcase` subcommands that exist, with the showcase running the project command's
  `## Description sync` by heading, and `wow-settings`' argument hint, roster read, standard fetch, every wording check, its stop for rulings
  its rule never to ask for a screenshot and its place and return in the `wow-pre-release` chain, and `wow-release-checklist`'s argument hint, roster read, standard
  fetch, read-only-apart-from-its-record rule (no GitHub issues), its dated record, its helper call and every
  releasing-§2 id, `wow-debug-coverage`'s stop for rulings, its stable ids and its return to the `debug` step, and the perf note that reaches the release notes, and `wow-readme`'s argument hint, roster read,
  standard fetch and every README rule named, its Usage counter run over fixture READMEs (the configuration line on
  its own row and out of the last sub-section's count, CRLF) and its placeholder grep, `sync-docs`' overlay running it
  and carrying no README rule, the checklist running it as B16 (B13 left to doc drift outside the README) and
  the one-part README editors pointing at it, `releasing-§2.B14` owed until the bump is merged and pushed, and
  that the library half of `bump-version`, its generic spec and `finalize`'s docs step kept their full gates.
- `commands/*.md` — slash-command specs (`/dev-copilot:<name>`), **41 commands**, each also invocable as a Skill
  of the same name:
  - **15 shared**: `diff`, `commit`, `sync-docs`, `review`, `run-tests`, `bump-version`, `finalize`,
    `execution-status`, `progress-update`, `issue-add`, `issue-audit`, `issue-triage`, `issue-details`,
    `issue-fetch-all`, `issue-summary`. Generic core; WoW behavior in an overlay.
  - **26 WoW-only**, with no overlay. Each opens with a guard step: a refusal, or for `wow-new-addon` and
    `wow-scaffold` a nesting check. `docs/wow-skills.md` says what each does.
    - **6 orchestrators**, a chain table and no work of their own: `wow-new-addon`, `wow-update`,
      `wow-pre-release`, `wow-release`, `wow-health`, `wow-curseforge-journal`.
    - **20 specialists**: `wow-scaffold`, `wow-revendor-libka0s`, `wow-revendor-standards`,
      `wow-bump-interface`, `wow-standards-audit`, `wow-apply-fixes`, `wow-validate-seeds`,
      `wow-debug-coverage`, `wow-test-sim-mode-data`, `wow-readme`, `wow-automated-tests`, `wow-perf-analysis`,
      `wow-release-checklist`, `wow-update-curseforge-project`, `wow-tag-release`, `wow-settings`,
      `wow-curseforge-releases`, `wow-curseforge-comments`, `wow-screenshot-showcase`, `wow-harvest-standards`.
  - Two are thin **wrappers that dispatch to a subagent**: `review` → `dev-copilot:review`,
    `wow-standards-audit` → `dev-copilot:wow-standards-audit`. `wow-readme` is the one home for the addon README
    rules, and `sync-docs`' WoW overlay runs its procedure for the README part instead of carrying them.
- `agents/*.md` — **2** subagent specs: `review` (generic principal-level review → `reviews/<date>/`;
  in a WoW repo, via its overlay, the WoW review → `docs/reviews/<date>/` with `03_SMOKE_TESTS.md`;
  fetches the standard only to keep its own remediation compliant, and does **not** audit) and
  `wow-standards-audit` (read-only compliance audit → `docs/audits/<date>/`, over a three-kind
  rotation rather than addons alone).
- `profiles/wow/*.md` — **13 overlays** for WoW: one per shared command that has WoW deltas
  (`bump-version`, `commit`, `diff`, `finalize`, the six `issue-*`, `run-tests`, `sync-docs`) plus
  `agent-review.md` for the review agent. `review` (the wrapper), `execution-status` and `progress-update` have none.
  Read by the matching base's Step 0, only when the profile is `wow`.
- `hooks/hooks.json` — registers both hooks: `PreToolUse(Bash)` → `scripts/bounded-runs-hook.sh` and
  `PostToolUse(Write|Edit|MultiEdit)` → `scripts/normalize-eol.sh`, each by
  `${CLAUDE_PLUGIN_ROOT}`-relative path.
- `scripts/normalize-eol.sh` — the line-ending-normalization hook. It normalizes a just-written file
  to whatever `.gitattributes` declares for it, **CRLF** or **LF**, and exits silently when nothing is
  declared (`line-endings-§2`). It reads `text` **and** `eol`, never `eol` alone: `binary` expands to
  `-text` and says nothing about `eol`, so a marked PNG in a CRLF-pinned repo answers `eol: crlf` for a
  file git will never convert, and rewriting its bytes on that answer corrupts the asset
  (`line-endings-§7`). It resolves a symlinked path with `readlink -f` before anything else, because
  `perl -i` on a link path would replace the link with a regular file and leave the target
  unconverted; the target's own repo and `.gitattributes` decide. Renamed from `normalize-crlf.sh`
  when it gained the LF arm. `scripts/test_normalize_eol.py` — its harness (a throwaway git repo per
  case; both arms, binary and `-text` inside a CRLF pin, symlinks, files outside any repo).
- `scripts/bounded-runs-hook.sh` + `scripts/bounded_runs.py` + `scripts/ka0s-bounded` — the
  **bounded-runs** hook, its Python matcher and the runner it points at. The hook refreshes one
  symlink to the installed runner, `~/.claude/dev-copilot/bin/ka0s-bounded` (the path specs and the
  refusal message name, stable across plugin-cache version directories), then denies a heavy run
  (`lua tests/run.lua`/`tests/perf.lua`, `run-automated-tests.sh`, `luacheck`, `lizard`) that is not
  prefixed with the runner, not bounded by hand (a numeric `ulimit -v <kB>` **and** `timeout`;
  `ulimit -v unlimited` is no bound), not opted out (`KA0S_BOUNDED_HOOK=off`), and, for Lua runners
  only, not in a repo whose `tests/_kit` is kit revision **23+** (that kit self-bounds with the same
  `KA0S_KIT_*` variables). The refusal prints each blocked run with the runner in front, its
  redirections dropped (they stay where the caller wrote them), so the retry is a copy. It **fails open**: any error exits 0 silently. The matcher looks only at
  **command position**: a word inside quotes or a heredoc body is prose, while `$(…)`, backticks,
  subshells, a heredoc fed to a bare shell (`bash <<EOF`) and a shell's `-c` script string (two levels
  deep) are scanned as commands. A probe such as `command -v luacheck` is not a run. The runner caps
  process memory, process-tree memory and tasks, and wall-clock time (a timeout kills the whole run,
  children included), and queues on a machine-wide `flock` slot pool whose size it recomputes while
  it waits. `scripts/test_bounded_runs.py` — the matcher, the hook script, the runner symlink (and
  that the retired `~/.claude/wow-addon/` dir is never recreated), the `bin/ka0s-bounded` wrapper and
  the runner's timeout.
- `docs/` — design notes and frozen records kept out of the root docs: this hub, `docs/wow-skills.md`, the
  `docs/superpowers/` specs and plans, and this repo's own `docs/audits/<date>/` and
  `docs/reviews/<date>/` bundles (see *Documentation map*). Nothing here is loaded by Claude Code.
- `DEPENDENCIES.md` — the root toolchain contract (`documentation-§7`, read for a
  documentation-and-tooling repo under `documentation-§8`).
- `README.md` — user-facing docs. `CLAUDE.md` — the agent brief. `LICENSE` — MIT.
- `.gitattributes` — the LF pin with the `*.sh`/`*.py` shebang carve-outs (`line-endings-§2`,
  `§3`, `§5`). `.gitignore` — Python bytecode only (the render venv and every
  showcase output live outside this repo).

### Path-addressed surfaces — renaming any of these breaks callers

Each of these is reached **by its name or path** from outside the file that defines it, so a rename is
a breaking change (a major version bump), not a refactor:

- **`bin/dev-copilot-profile`, `bin/ka0s-bounded`, `bin/ka0s-curseforge` and `bin/ka0s-showcase`** — the bare command names every Step 0, every
  suite-running spec and every user's shell history call through `PATH`.
- **The script paths in `hooks/hooks.json`** — `scripts/bounded-runs-hook.sh` and
  `scripts/normalize-eol.sh`, invoked by `${CLAUDE_PLUGIN_ROOT}`-relative path. A renamed script turns
  the hook into a silent no-op, not an error. `scripts/ka0s-bounded` is the symlink target the hook
  maintains and `bin/ka0s-bounded` execs.
- **`profiles/wow/<name>.md` overlay names** — each base's Step 0 Reads its overlay by this exact path,
  and `scripts/check_overlays.py` checks the pairing; an overlay is named after its command
  (`agent-<name>.md` for an agent).
- **`~/.claude/dev-copilot/bin/ka0s-bounded`** — the stable runner path the hook keeps pointed at the
  installed runner, named in specs, in the hook's refusal message, in the README and in other repos'
  plans and briefs. Moving the state dir from `~/.claude/wow-addon/` is what made 2.0.0 a major.
- **`~/.claude/dev-copilot/curseforge.env`, `CURSEFORGE_API_KEY` and `KA0S_CF_JOURNAL`** — where the
  owner put the CurseForge key and where the journal lives. `scripts/curseforge_journal.py` reads the
  file by that fixed path and the two names from the environment; renaming any of them strands a
  configured machine with a missing-key or no-journal error.
- **`scripts/foreverdb.py`, its subcommands and its cache path** — other repos' seed contracts call it as
  `python3 "<root>/scripts/foreverdb.py" status|fetch`, and their tools read
  `${XDG_CACHE_HOME:-~/.cache}/ka0s-seeds/foreverdb/<tag>/foreverdb.json` from the path `fetch` prints.
- **`ka0s-showcase`'s subcommands and exit codes** — `commands/wow-screenshot-showcase.md`,
  `commands/wow-update-curseforge-project.md` and `commands/wow-release-checklist.md` call them by name and
  branch on the exit code; `scripts/test_command_specs.py` fails when a spec names one that does not exist.
- **`~/.claude/dev-copilot/showcase/venv/`** — the render venv the render subcommands re-exec under;
  moving it strands a configured machine with an exit-3 "venv missing" until `venv-ensure` runs again.
- **The addon-side paths the CurseForge-page commands own** — `media/screenshots/showcase.json`, its
  `showcase/` outputs and the git-ignored `captures/` folder, and `docs/curseforge.json`. They live in
  every addon that has run the commands, and the release checklist reads `showcase.json` by path.
- **`orchestration/CONTRACT.md`, `orchestration/wow-chain.js` and `scripts/prerelease.py`'s subcommands** — the
  orchestrators, the specialists' *Orchestrated mode* sections and the chain script name them by path, and the
  subcommands' exit codes decide whether a release goes on.
- **`docs/pre-release-checklist/attempt.json` and each record's `result.json` in an addon** — `prerelease.py`
  finds them by path. Moving either makes a half-finished pre-release look like a new one.
- **`commands/<name>.md` and `agents/<name>.md` filenames** — the filename **is** the public name:
  `/dev-copilot:<name>`, the Skill `dev-copilot:<name>`, and the subagent `dev-copilot:<name>`. Every
  other repo's docs, plans and memory cite these names.

## Known Limitations

- **The bounded-runs matcher is a tokenizer, not a shell parser.** It is quote- and heredoc-aware and
  reads only command position. False negatives on exotic shell (an alias, a variable holding the
  command name, `eval` of a string built from pieces) are accepted; false positives on ordinary commands are not. It also
  **fails open** on any internal error, so a broken hook allows rather than blocks.
- **The plugin Claude Code runs is the installed copy, not this checkout.** It lives under
  `~/.claude/plugins/cache/dev-copilot/dev-copilot/<version>/`. An edit here takes effect in a session
  only after it reaches the marketplace source and `/plugin marketplace update` plus `/reload-plugins`
  are run; until then the hooks and specs in use are the cached ones.
- **The line-ending hook acts only where `.gitattributes` declares an `eol`.** A file with no declared
  `eol`, or one outside any git repo, is left exactly as written; the hook never blocks a write, so a
  failure is silent.
- **Lua runs in a repo on kit revision 23+ are let through unprefixed**, on the strength of the kit
  bounding itself. A repo that pins an older kit gets the hook's refusal instead.
- **`scripts/check_overlays.py` does not check file modes.** `core.fileMode=false` on this DrvFs
  checkout hides them, so a new script's exec bit is set with `git update-index --chmod=+x` and
  checked by hand.
- **Base + overlay parity with the retired `/wow-addon:` specs is checked by hand.** The checker
  verifies markers, sections and the Step 0 block, not that every WoW instruction survived; that walk
  is a human or agent reading `4914203^2:commands/<x>.md` section by section.
- **The runtime-fetch commands need network and a reachable standard.** `wow-standards-audit`,
  `wow-scaffold`, `wow-revendor-standards`, `wow-settings`, `wow-release-checklist`,
  `wow-debug-coverage`, `wow-test-sim-mode-data` and `wow-readme` hard-stop without it, and so does the chain that runs one; `review` degrades and says so.
  The `issue-*` family stops without an authenticated `gh`.
- **`progress-update` reads Claude Code's own session folder,** whose layout is not documented (workflow journals,
  subagent transcripts and their `.meta.json`). `progress.py` leaves out what it cannot read, so a layout change
  costs detail and never an error. Its timer fires only between turns and ends with the session.
- **A chain is run by the main session, not by code.** `wow-chain.js` orders the agents and `prerelease.py` decides
  what may be released, and both are tested. Following `CONTRACT.md` is judgment: which answers were given, when to
  stop. Without the Workflow tool the steps run one after another with `Task`.
- **The CurseForge comments come from an undocumented endpoint.** It is the site's own call, not part
  of the Core API, so it can change without notice. The fetcher reports a shape change per addon and
  continues with the rest; it never falls back to scraping the page.
- **The CurseForge author site is driven through its web UI.** `authors.curseforge.com` has no
  documented API for project settings or the gallery, so `wow-screenshot-showcase` and
  `wow-update-curseforge-project` read and write it with the Playwright browser tools in the owner's
  logged-in window. A redesign of a tab can break a read; every `apply` and `upload` reads its result
  back, so a broken step shows as a mismatch rather than a silent wrong write.
- **The showcase renderer is outside the stdlib-only rule, and its tests mostly run outside the gate.**
  The render step needs the managed Pillow + Playwright venv; under the system `python3` the gate runs
  the render suite's stdlib cases and skips the rest, so a change to the render step is checked by running
  `scripts/test_showcase_render.py` under the venv's Python by hand.

## Documentation map

Every `.md` this repo tracks is covered by exactly one row below: a file row, a directory row for a
tree of executable specs, or a single row for a frozen store.

| Doc | What it is |
|---|---|
| `README.md` | User-facing docs: what the plugin is, every command, the hooks, install and migration |
| `CLAUDE.md` | The agent brief: purpose, repo profiles, overlay contract, conventions and footguns |
| `DEPENDENCIES.md` | The toolchain contract (`documentation-§7`, read per `documentation-§8`) |
| `docs/ARCHITECTURE.md` | This file, the hub |
| `LICENSE` | MIT |
| `docs/wow-skills.md` | Every WoW skill, each chain, which one to run, and what they need |
| `commands/*.md` (41 files) | Slash-command specs: executable instructions Claude Code runs, not documentation |
| `agents/*.md` (2 files) | Subagent specs: executable, not documentation |
| `profiles/wow/*.md` (13 files) | WoW overlays read by the bases' Step 0: executable, not documentation |
| `orchestration/CONTRACT.md` | How the main session runs a chain: executable, not documentation |
| `docs/superpowers/` | Frozen design specs and plans with their execution ledgers, named once here rather than per file. It includes the 2026-12-10 `screenshot-showcase` and `update-curseforge-project` designs, their plan, the 2026-12-27 `showcase-animations` design and plan, and the `2026-12-10-screenshot-showcase-mockup/` folder (`slides.html`, `skins.html`, `mkgif.py`), the approved mockup `scripts/showcase/slides.py` ports (its `mkgif.py` animation was replaced by `anim.py`'s hard cuts) |
| `docs/audits/<date>/` | Frozen bundles of this repo's own documentation-lane audits (audit-review-history), named once here rather than per file |
| `docs/reviews/<date>/` | Frozen bundles of this repo's own reviews (audit-review-history), named once here rather than per file |

The addon doc set (`docs/testing.md`, `docs/smoke-tests.md`, the topic-detail tiers and the
verification-and-record docs) is absent, and that is **compliance rather than deviation**:
`documentation-§8` places all of it in its *does not apply* list for this repo kind. How the Python
and shell scripts are verified is recorded in `DEPENDENCIES.md`, as §8 requires.

## Documented deviations

**None.**

No decline is ratified for this repo. The heading stays, empty, because `documentation-§3` requires
it present even when there is nothing in it: an absent section is indistinguishable from an unwritten
one.
