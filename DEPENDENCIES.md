# DEPENDENCIES.md — dev-copilot

The toolchain contract for **this** repository (documentation-§7).

> **Read this first.** This is a **documentation-and-tooling repo** (`documentation-§8`; it declares
> `kind=tooling` in its `.dev-copilot` file), not an addon: no `.toc`, no Lua, no `libs/`, no
> `tests/` harness, nothing that loads in the WoW client. `documentation-§7` still binds, but it is
> read for that repo kind — a short **required** list, an explicit **not used here** list with
> reasons, and no invented rows. Every entry below names the `file:line` in *this* tree that needs
> it; an entry with no such line does not belong here.
>
> The inventory is stated by the commands that produce it, not by counts that drift with every
> commit: `git ls-files | wc -l` for the whole tree, `git ls-files '*.md' | wc -l` for the Markdown,
> and `git ls-files docs` for the docs store. The Markdown is the command specs (`commands/`), the
> agent specs (`agents/`), the WoW overlays (`profiles/wow/`), the chains' `orchestration/CONTRACT.md`, the root docs, and `docs/` — the
> `docs/ARCHITECTURE.md` hub and `docs/wow-skills.md` plus three frozen stores it registers as directory rows:
> `docs/superpowers/` (design specs and plans), `docs/audits/<date>/` and `docs/reviews/<date>/`.
> Beside the Markdown sit the two JSON manifests under `.claude-plugin/`, `hooks/hooks.json`, the
> Python under `scripts/` — the modules (the detector, the overlay checker, the bounded-runs matcher, the CurseForge journal
> fetcher, the roster Clients reader, the per-slot Interface rewriter, the ForeverDB evidence helper and the release helper), the `scripts/showcase/` package behind `ka0s-showcase` (with its one CSS template), one `test_*.py` each for those eight and for the line-ending hook, nine `test_showcase_*.py` for the package, plus `test_command_specs.py` for the command specs, `test_wow_skills.py` for the WoW skill registry and `test_wow_chain.py` for the one JavaScript file, the Workflow script `orchestration/wow-chain.js` — the Bash hook scripts
> (`scripts/*.sh`), five extensionless executables — the Bash runner `scripts/ka0s-bounded` and the
> four POSIX `sh` exec wrappers on the plugin's PATH entry, `bin/ka0s-bounded`,
> `bin/dev-copilot-profile`, `bin/ka0s-curseforge` and `bin/ka0s-showcase` — plus `LICENSE`, `.gitattributes`, `.gitignore` and the `.dev-copilot`
> profile override. Line endings are **LF** here, not the CRLF the client-bound addon repos pin.

## The short version

Clone it, then point Claude Code at it as a plugin. There is no build step and no package manifest —
the Python files are standard-library-only and the shell scripts are Bash, apart from the four
one-line POSIX `sh` wrappers in `bin/`, which only `exec` the Bash runner, the Python detector, the
Python CurseForge fetcher and the Python showcase CLI. The one exception to standard-library Python is
the showcase's render step, which runs under its own managed venv outside the repo (see *Required on
the machine of whoever runs a command*).

```sh
git clone https://github.com/tusharsaxena/dev-copilot.git
cd dev-copilot
python3 scripts/test_detect_profile.py    # the detector
python3 scripts/test_check_overlays.py    # the overlay checker
python3 scripts/test_bounded_runs.py      # the bounded-runs matcher and hook
python3 scripts/test_normalize_eol.py     # the line-ending hook
python3 scripts/test_curseforge_journal.py  # the CurseForge journal fetcher
python3 scripts/test_roster_clients.py    # the roster Clients reader
python3 scripts/test_bump_interface.py    # the per-slot Interface rewrite
python3 scripts/test_foreverdb.py         # the ForeverDB helper, over an invented fixture
python3 scripts/test_prerelease.py        # the release helper, over throwaway repos
python3 scripts/test_progress.py          # the progress-update helper
python3 scripts/test_command_specs.py     # no positionals in commands/*.md; the roster patterns
python3 scripts/test_wow_skills.py        # the WoW skill registry against the specs and the docs
python3 scripts/test_wow_chain.py         # the chain script, run in node (skips without it)
for t in scripts/test_showcase_*.py; do python3 "$t" || break; done  # the showcase package (render cases skip without the venv)
python3 scripts/check_overlays.py         # the live overlays against their bases
```

## Runtime — what the plugin needs on the machine running Claude Code

The hooks run on every Bash call and every file write, and every shared or `wow-*` command runs the
detector as its Step 0, so an absence here is felt immediately. All six ship with a stock WSL2
Ubuntu install; none needs a language package manager.

| Software | Package manager | Why this repo needs it | Evidence | Install (WSL2 / Ubuntu) | Verify |
|---|---|---|---|---|---|
| **bash** ≥ 4.2 | `apt` (`bash`) | Both hooks are invoked as `bash <script>`, and `scripts/ka0s-bounded` uses Bash-only syntax (arrays, `exec {fd}>`). | `hooks/hooks.json:9`, `hooks/hooks.json:20`; `scripts/ka0s-bounded:1`, `:86`, `:117` | preinstalled; `sudo apt update && sudo apt install -y bash` | `bash --version` |
| **python3** ≥ 3.10 (`scripts/showcase/` uses `X \| None` annotations, which 3.10 evaluates; the CurseForge fetcher's report times use `zoneinfo`, new in 3.9, with the system tz database in `/usr/share/zoneinfo`; Ubuntu 22.04 ships 3.10) | `apt` (`python3`) | The repo profile detector every command's Step 0 runs (`bin/dev-copilot-profile` `exec`s it), the PreToolUse guard, and the PostToolUse hook's `python3 -c` JSON parse, plus the CurseForge journal fetcher `bin/ka0s-curseforge` `exec`s, and the ForeverDB helper a WoW `forever` seed contract runs (`python3 "<root>/scripts/foreverdb.py"`), and the release helper the orchestrators, `wow-release-checklist`, `wow-tag-release` and `bump-version`'s WoW overlay run (`python3 "<root>/scripts/prerelease.py"`), and the showcase CLI `bin/ka0s-showcase` `exec`s. Standard library only — `argparse`, `copy`, `dataclasses`, `datetime`, `difflib`, `glob`, `hashlib`, `html`, `html.parser`, `json`, `math`, `os`, `pathlib`, `posixpath`, `re`, `shlex`, `struct`, `subprocess`, `sys`, `time`, `urllib`, `zlib`, `zoneinfo` — apart from the render step's Pillow and Playwright, imported only inside its functions. | `bin/dev-copilot-profile:8`; `bin/ka0s-showcase:9`; `scripts/showcase/cli.py:1`, `:29-46`; `scripts/detect_profile.py:1`, `:27-30`; `scripts/bounded_runs.py:1`, `:33-36`; `scripts/bounded-runs-hook.sh:30`; `scripts/normalize-eol.sh:15`; `bin/ka0s-curseforge:8`; `scripts/curseforge_journal.py:1`; `scripts/foreverdb.py:1`, `:37-46` | `sudo apt install -y python3` | `python3 --version` |
| **git** ≥ 2.34 (Ubuntu 22.04's; any recent git has `check-attr` and `rev-parse --show-toplevel`) | `apt` (`git`) | The detector classifies at the git top-level and reads the `origin` URL; the line-ending hook asks git — and only git — what a written file's declared ending is (`git rev-parse --show-toplevel`, then `git check-attr text eol`); the roster Clients reader finds `ADDONS.md` beside the working directory's git top-level (`git rev-parse --show-toplevel`, falling back to the cwd without git). | `scripts/detect_profile.py:41`, `:48`, `:89`; `scripts/roster_clients.py:37`; `scripts/normalize-eol.sh:41`, `:57`; `scripts/test_normalize_eol.py:40`; `scripts/test_roster_clients.py:82`; `scripts/curseforge_journal.py:118` (the fetcher finds the journal and the cwd addon by git top-level); `scripts/foreverdb.py:478` (the ForeverDB helper's `git ls-remote --tags` fallback when the GitHub tags API does not answer) | `sudo apt install -y git` | `git --version` |
| **perl** ≥ 5.10 (the hook uses only `-i`, `-0777` and a fixed-width lookbehind, all far older; any recent perl) | `apt` (`perl`) | The line-ending hook does the byte rewrite in perl rather than sed, deliberately, because BSD and GNU `sed -i` differ. Both the CRLF and the LF branch use it. | `scripts/normalize-eol.sh:68`, `:73`, `:81`; `scripts/test_normalize_eol.py:57-60` | preinstalled; `sudo apt install -y perl` | `perl --version` |
| **coreutils** (`readlink -f`, `timeout`) ≥ 8.30 (Ubuntu 20.04's; any recent GNU coreutils has `readlink -f` and `timeout -k`) | `apt` (`coreutils`) | `bin/dev-copilot-profile` and `bin/ka0s-bounded` resolve their own location with `readlink -f` (GNU), and the line-ending hook resolves a symlinked file to its target with it before rewriting. `ka0s-bounded`'s wall-clock bound is `timeout -k 10`, with `--foreground` added only when stdin is a terminal (it keeps Ctrl-C working there; off a terminal, timeout signals the whole process group so forked children die with the run); `timeout` is probed with `command -v`, so an absence drops the bound rather than failing the run. | `bin/dev-copilot-profile:8`; `bin/ka0s-bounded:10`; `scripts/normalize-eol.sh:36`; `scripts/ka0s-bounded:106-111` | preinstalled; `sudo apt install -y coreutils` | `readlink --version`; `timeout --version` |
| **grep**, **sed** | `apt` (`grep`, `sed`; both Essential, always present) | The line-ending hook reads `git check-attr`'s two answers with `sed` and tests a file for CR bytes with `grep`. | `scripts/normalize-eol.sh:58-59`, `:78` | preinstalled; `sudo apt install -y grep sed` | `grep --version`; `sed --version` |

If the plugin's `bin/` is not on PATH, the bare `dev-copilot-profile` is not found and every Step 0
falls back to `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"` — same script, same python3.

## Runtime — optional, and degraded gracefully when absent

`ka0s-bounded` probes each of these and drops the bound it provides rather than refusing to run. They
are listed because losing one silently weakens the guard the bounded-runs hook exists to enforce.

| Software | Package manager | Why this repo needs it | Evidence | Install (WSL2 / Ubuntu) | Verify |
|---|---|---|---|---|---|
| **util-linux** (`flock`) | `apt` (`util-linux`) | The machine-wide slot pool, so several repos and agents can start bounded runs in parallel without piling onto the same RAM. | `scripts/ka0s-bounded:70`, `:87` | preinstalled; `sudo apt install -y util-linux` | `flock --version` |
| **awk** | `apt` (`mawk`, preinstalled; or `gawk`) | `ka0s-bounded` reads `MemTotal`/`MemAvailable` from `/proc/meminfo` to size the tree cap and the slot pool; without it, it falls back to fixed 4096/16384 MB guesses. | `scripts/ka0s-bounded:51`, `:55`, `:57` | preinstalled; `sudo apt install -y mawk` | `awk -W version 2>/dev/null \|\| awk --version` |
| **systemd** (`systemd-run`) | `apt` (`systemd`) | The process-*tree* memory cap — a transient `--user --scope` with `MemoryMax`, `MemorySwapMax=0` and `TasksMax`, so a runaway runner is killed as one unit instead of by the kernel choosing among everything on the machine. Needs a user session bus; skipped where there is none. | `scripts/ka0s-bounded:114-118` | preinstalled on systemd WSL2; `sudo apt install -y systemd` | `systemd-run --version` |

## Development — what you need to change this repo

| Software | Package manager | Why this repo needs it | Evidence | Install (WSL2 / Ubuntu) | Verify |
|---|---|---|---|---|---|
| **python3** (with `unittest`) | `apt` (`python3`) | The `test_*.py` files, and the overlay checker that guards every edit to `commands/`, `agents/` or `profiles/`. | `scripts/test_detect_profile.py:1-14`; `scripts/test_check_overlays.py:1-12`; `scripts/test_bounded_runs.py:1-13`; `scripts/test_normalize_eol.py:1`; `scripts/test_curseforge_journal.py:1-20`; `scripts/test_command_specs.py:1-30`; `scripts/test_roster_clients.py:1-8`; `scripts/test_bump_interface.py:1-8`; `scripts/test_foreverdb.py:1-22`; `scripts/test_prerelease.py:1-20`; `scripts/test_progress.py:1-3`; `scripts/test_wow_skills.py:1-20`; `scripts/test_wow_chain.py:1-21`; `scripts/test_showcase_repo.py:1-13`, `scripts/test_showcase_readme.py:1-11`, `scripts/test_showcase_spec.py:1-13`, `scripts/test_showcase_layout.py:1-16`, `scripts/test_showcase_slides.py:1-20`, `scripts/test_showcase_render.py:1-19`, `scripts/test_showcase_cfproject.py:1-14`, `scripts/test_showcase_cli.py:1-18`; `scripts/check_overlays.py:1-20`; `CLAUDE.md:89-111` | `sudo apt install -y python3` | `python3 scripts/check_overlays.py` |
| **git** | `apt` (`git`) | The detector's tests build fixture repos with `git init` and `git remote add`, the line-ending hook's tests build one per case with `git init` and a `.gitattributes`, and the roster reader's tests build an addon and a standards repo with `git init`, and the pre-release helper's tests build an addon repo and a LibKa0s remote with tags, which the helper itself reads with `git log`, `git diff`, `git show` and `git ls-remote` (of LibKa0s, and of the addon's `origin` for `ready` and `state`). `.gitattributes` pins this repo to **LF**, and `git check-attr` is the only correct reader of that pin. | `scripts/test_detect_profile.py:25`, `:27`; `scripts/test_normalize_eol.py:40`; `scripts/test_prerelease.py:88-94`; `.gitattributes`; `scripts/normalize-eol.sh:57` | `sudo apt install -y git` | `git check-attr text eol -- CLAUDE.md` |
| **node** ≥ 18 (any version with async functions and `matchAll`; checked with 22) | `apt` (`nodejs`) or `nvm` | `scripts/test_wow_chain.py` runs `orchestration/wow-chain.js` the way the Workflow tool does, with stand-in agents. Only the tests need it: Claude Code runs the script itself. | `scripts/test_wow_chain.py:21`; `orchestration/wow-chain.js` | `sudo apt install -y nodejs` | `node --version`; without it the script's cases skip and the test says so |
| **Claude Code** | its own installer | The specs in `commands/`, `agents/` and `profiles/wow/` are only executable as plugin slash commands and subagents; `/reload-plugins` is the load check. | `.claude-plugin/plugin.json`; `CLAUDE.md:113` | see the Claude Code docs | `/reload-plugins` in a session |

## Required on the machine of whoever *runs* a command (not of this repo)

Several specs shell out. These are not dependencies of this tree — nothing here imports or invokes
them, except that `scripts/curseforge_journal.py` calls the two CurseForge endpoints itself and `scripts/foreverdb.py` calls GitHub itself — but a command will report a skip or a stall without them, so they are named once.

| Software | Package manager | Which specs need it | What happens without it |
|---|---|---|---|
| **`gh`** (GitHub CLI), authenticated | `apt` (`gh`, from the GitHub apt repository) | the six `issue-*` commands (any repo), `wow-harvest-standards`, `wow-revendor-libka0s`'s decline filing, `wow-curseforge-comments`' issue hand-off, the `wow-standards-audit` agent's register read, `wow-release-checklist`'s bug reads (releasing-§2.B9, W2), `scripts/prerelease.py ready`'s look for bugs opened since the record (`scripts/prerelease.py:1280`) | the `issue-*` commands stop rather than degrade (`commands/issue-audit.md:69`, `CLAUDE.md:157`); the others report an unfiled write rather than degrading silently (`CLAUDE.md:83`) |
| **network access to raw GitHub** | — | `wow-standards-audit`, `wow-scaffold`, `wow-revendor-standards`, `wow-automated-tests`, `wow-perf-analysis`, `wow-settings`, `wow-release-checklist`, `wow-test-sim-mode-data`, `wow-debug-coverage`, `wow-readme` and `wow-apply-fixes` (for an item that cites a rule), and so every chain that runs one, fetch the `WowAddonStandards` playbooks or the standard at runtime, with `curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2` (`apt` `curl`; `commands/wow-scaffold.md:242`, `commands/wow-revendor-standards.md:63`, `commands/wow-automated-tests.md:56`, `commands/wow-perf-analysis.md:40`, `commands/wow-settings.md:130`, `commands/wow-release-checklist.md:128`, `commands/wow-test-sim-mode-data.md:92`, `commands/wow-debug-coverage.md:76`, `commands/wow-readme.md:131`, `agents/wow-standards-audit.md:120`); the WoW review fetches the standard for its guardrail | the first three, `wow-settings`, `wow-release-checklist`, `wow-test-sim-mode-data` and `wow-readme` hard-stop rather than work from memory; the review proceeds and says the cross-check was skipped (`CLAUDE.md:139`) |
| **a CurseForge Core API key** and network access to `api.curseforge.com` and `www.curseforge.com` | console.curseforge.com issues the key; it goes in `CURSEFORGE_API_KEY` or `~/.claude/dev-copilot/curseforge.env` | `wow-curseforge-releases`, `wow-curseforge-comments` | the fetcher stops with an error naming where the key goes; a 403 means a wrong or revoked key (`scripts/curseforge_journal.py`, `commands/wow-curseforge-releases.md`) |
| **network access to `api.github.com` and `raw.githubusercontent.com`** | — | `wow-validate-seeds` in a repo whose `forever` contract names `Evidence: ForeverDB`: `scripts/foreverdb.py` reads the newest `foreverfraddons/forever-db` tag (no auth; `git ls-remote --tags` as the fallback) and downloads that tag's `ForeverDB/` TOC and Lua files, with the User-Agent `ka0s-seed-check` (`scripts/foreverdb.py:49-54`, `:457`) | `status` and a GitHub `fetch` stop with an error naming the URL; `fetch --from-install <AddOns/ForeverDB dir>` reads an installed copy instead and records the commit as unknown |
| **Pillow** and **Playwright** with a headless **Chromium**, in the managed venv `~/.claude/dev-copilot/showcase/venv/` | `pip` inside that venv (`pillow==13.0.0`, `playwright==1.61.0`); Chromium from Playwright's own cache `~/.cache/ms-playwright`; creating the venv needs `python3 -m venv` (`apt` `python3-venv` on Ubuntu) and network | `wow-screenshot-showcase`'s render steps, `ka0s-showcase crop\|render\|anim\|social\|anim-check` (`scripts/showcase/render.py`, `scripts/showcase/crop.py`, `scripts/showcase/anim.py`); `ka0s-showcase venv-ensure --yes` creates it, only with the owner's OK (`scripts/showcase/venvboot.py:20-21`, `:141-152`) | those subcommands exit 3 naming what is missing; nothing is installed system-wide, and every other subcommand runs on the system `python3` |
| **the Playwright browser tools** (the `playwright` plugin's MCP server) and the owner **logged in to `authors.curseforge.com`** in that browser | Claude Code plugin | `wow-screenshot-showcase` (`upload`, `check`) and `wow-update-curseforge-project` read and write the CurseForge author site through the browser, and `wow-release` checks the login and runs the latter's `check` and `apply`; `wow-release-checklist after-bump` reads that `check` (releasing-§2.B14) (`commands/wow-screenshot-showcase.md`, `commands/wow-update-curseforge-project.md`) | a logged-out page stops the run with a request to log in in that window; without the tools the commands cannot read the live project and stop |
| **sibling checkouts on local disk** | — | `wow-revendor-libka0s` reads `../LibKa0s` at a git tag; `wow-harvest-standards` reads every addon repo and the standards working tree; `finalize` and the issue commands' `all` scope read sibling repos; `wow-curseforge-releases` and `wow-curseforge-comments` read the `Ka0sAddonsCommonTasks` journal (or `$KA0S_CF_JOURNAL`) and every roster addon's TOC for its project id | reported as not run, never inferred (`commands/wow-revendor-libka0s.md`, `commands/wow-harvest-standards.md`) |
| **the target repo's own toolchain** | whatever that repo uses | `run-tests`, `review`, `bump-version` and `finalize`'s gate run the lint/test/type-check tools a *generic* repo declares (npm/pnpm/yarn, pytest/ruff/mypy, go, cargo, make, gradle/maven, dotnet, …) | a **stated skip**, never an inferred pass (`commands/run-tests.md`) |
| **Lua 5.1**, **luacheck**, **lizard** | `apt` (`lua5.1`), `luarocks` (`luacheck`), `pipx` (`lizard`; bare `pip` fails on Ubuntu 24.04's PEP 668 marker) | in a WoW repo: `run-tests`, `review`, `bump-version`, `wow-standards-audit`, `wow-automated-tests`, `wow-apply-fixes`, `wow-test-sim-mode-data`, `wow-debug-coverage`, `wow-settings`, plus Lua and `luacheck` for the gates `finalize` and `wow-revendor-libka0s` run (the latter's Lua 5.1 also runs the tag's `tools/prune-icons.lua`) — all of which execute **inside an addon repo**, never here (`commands/wow-automated-tests.md:106`, `profiles/wow/finalize.md:32-33`, `commands/wow-revendor-libka0s.md:445`) | a **stated skip** / *not run*, never an inferred pass and never a fabricated number (`CLAUDE.md:142`, `CLAUDE.md:147`) |

## Not used here, and why

Listed so a reader arriving from an addon's `DEPENDENCIES.md` can tell "not installed" from "not
applicable".

| Software | Status | Why |
|---|---|---|
| **Lua 5.1** | **not used here** | No `.lua` file is tracked in this repo. The Lua the specs talk about runs in the addon repo the command is invoked from. `scripts/foreverdb.py` reads ForeverDB's generated Lua with its own Python reader, so it needs no interpreter. |
| **luacheck** | **not used here** | Lint needs Lua to lint, and there is no `.luacheckrc`. |
| **lizard** | **not used here** | Cyclomatic complexity over zero Lua functions is not a measurement. The Python files and shell scripts are on no complexity gate. |
| **A WoW client** | **not used here** | Nothing here loads as an addon; there is no `.toc` and no `docs/smoke-tests.md`. |
| **pip / a `requirements.txt` / `pyproject.toml`** | **not used here** | The Python files import only the standard library (`argparse`, `concurrent`, `contextlib`, `copy`, `dataclasses`, `datetime`, `difflib`, `glob`, `hashlib`, `html`, `html.parser`, `importlib`, `io`, `itertools`, `json`, `math`, `multiprocessing`, `os`, `pathlib`, `posixpath`, `random`, `re`, `shlex`, `shutil`, `struct`, `subprocess`, `sys`, `tempfile`, `time`, `typing`, `unittest`, `urllib`, `zlib`, `zoneinfo`). The showcase render step's Pillow and Playwright are pinned in `scripts/showcase/venvboot.py` and installed by `ka0s-showcase venv-ensure` into a venv outside the repo, so this tree still needs no manifest; adding one would be the first thing to go stale. |
| **packager / release tooling** | **not used here** | No `.pkgmeta` and no artifact to publish. The plugin is consumed from the repo by Claude Code (the repo is its own marketplace), not released as a build. |
