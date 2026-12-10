# Screenshot showcase + update CurseForge project: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship `/dev-copilot:wow-screenshot-showcase` and `/dev-copilot:wow-update-curseforge-project` in dev-copilot 2.15.0, plus the `bump-version` showcase-staleness line.

**Architecture:** A stdlib-only Python package `scripts/showcase/` does all repo-side work (roster/TOC reads from `master`, schemas, capture matching, README transforms, layout math, HTML generation, CurseForge desired state and diffs). A small render module needs Pillow + Playwright and runs only inside a managed venv. `bin/ka0s-showcase` dispatches subcommands. The two command specs tell Claude when to call the script and how to drive the CurseForge author site through the Playwright browser tools.

**Tech Stack:** Python 3.12 stdlib (`unittest`), Pillow + Playwright (headless Chromium) in `~/.claude/dev-copilot/showcase/venv/`, Markdown command specs.

**Specs:** `docs/superpowers/specs/2026-12-10-screenshot-showcase-design.md` and
`docs/superpowers/specs/2026-12-10-update-curseforge-project-design.md`; mockup source in
`docs/superpowers/specs/2026-12-10-screenshot-showcase-mockup/`.

**Branch:** `feat/2026-12-10-screenshot-showcase` (dev-copilot). **Resume rule:** a task is done when a
commit whose subject starts `SS-NN: ` exists on the branch (`git log --oneline master.. | grep '^.\{8\} SS-'`).

## Owner rulings for this run (2026-12-10)

- **Build only.** No live CurseForge change in this run: no upload, no apply. Read-only browser reads are allowed.
- The AuraMaster pilot (old SS-13) happens **after** this branch is merged on the owner's go-ahead, the owner's
  titles run (`feat/2026-12-10-curseforge-readme-titles`, dev-copilot 2.14.1) is merged first, and the owner has
  updated the installed plugin. Pilot fixes ship as 2.15.x patches.
- Version 2.15.0 sits on top of 2.14.1; re-check `plugin.json` on `origin/master` before finalize and renumber if
  another run moved it.

## Global Constraints

- Every uploaded file ≤ **1.9 MB** (CurseForge cap 2 MB).
- Slides **1920×1080**; GIF **960×540**, hold ~**2.8 s** per slide, **8**-frame transitions rotating **wipe → iris → slide-over → wipe**, **128**-color shared palette, no dither; ladder: frames 8→6→4, colors 128→96, width 960→854, then drop feature slides (keep title + skins).
- Social preview **1280×640**.
- Addon display name = TOC `## Title` minus the leading `Ka0s ` and minus WoW color codes (`|cAARRGGBB`, `|r`).
- **No brand line** on slides. Fonts: Oxanium (headline, kicker, counter), Fira Sans (body), from the addon's `libs/LibKa0s/media/fonts/`.
- Skin data from the addon's `libs/LibKa0s/SkinDefs.lua` and `SkinDefsOthers.lua`.
- All showcase files under the addon's `media/screenshots/`; captures dir `media/screenshots/captures/` is git-ignored.
- Repo sources for CurseForge fields are read from the default branch with `git show <branch>:<path>` (detect the branch: `git symbolic-ref --short refs/remotes/origin/HEAD`, strip `origin/`, else `master`).
- `all` = every roster addon except `LibKa0sSkinTester`.
- Never change a CurseForge slug; never delete a CurseForge image not in `published.curseforge.images` (first run: owner-confirmed list, never the Logo).
- Never name a module in `scripts/showcase/` after a stdlib module (`html`, `json`, …): `cli.py` runs as a script, so its folder shadows the stdlib.
- Plugin rules: LF; new `bin/` file `+x` via `git update-index --chmod=+x`; no `$1`-style positionals in `commands/*.md`; WoW-only command opening block + `dev-copilot-profile`; every `scripts/test_*.py` and `scripts/check_overlays.py` green; stdlib-only tests (venv tests skip cleanly).
- Commit subjects start with the task id; messages end with the session trailers. Never push or merge without the owner's go-ahead.

## Review Focus

1. A README with **no `## Screenshots` section** → the section is inserted before the first `## ` heading after the badges/intro (SS-02 test).
2. Capture files with **different case or extension** (`01-Hero.PNG`, `01-hero.jpg`) → matched by case-insensitive stem; two files with the same stem is an error naming both (SS-03 test).
3. A callout **target outside [0, 1]** or **more than 5 callouts** on one slide → validation error naming the slide id (SS-03 test).
4. A TOC **Title with color codes** (Pretty Chat) → stripped for the display/project name (SS-01 test).
5. README links with **anchors** (`#usage`, `docs/x.md#y`, `./media/a.png`) → pure anchors untouched, `./` normalized, anchors kept on rewritten links; absolute URLs and badge images untouched (SS-02 test).

---

### Task SS-01: Shared repo module

**Files:**
- Create: `scripts/showcase/__init__.py` (empty), `scripts/showcase/repo.py`
- Test: `scripts/test_showcase_repo.py`

**Interfaces:**
- Produces:
  - `default_branch(repo: str) -> str`
  - `read_at(repo: str, path: str, ref: str | None = None) -> str | None` (`git show <ref or default>:<path>`; None when absent)
  - `dirty(repo: str, paths: list[str]) -> list[str]` (paths with uncommitted changes)
  - `toc_fields(text: str) -> dict[str, str]` (`## Key: value` lines, keys as written)
  - `display_name(title: str) -> str` (strip color codes, then a leading `Ka0s `)
  - `project_id(fields: dict) -> int | None` (`X-Curse-Project-ID` digits only; a commented `# X-Curse…` line is ignored by `toc_fields`)
  - `RosterRow` dataclass: `name, folder, repo_url, clients, skin_preview, launcher`
  - `roster_rows(text: str) -> list[RosterRow]` (addon table only; reuse `roster_clients.roster_candidates`/`default_roster` for lookup)
  - `scope(word_list: list[str], rows: list[RosterRow], cwd_folder: str | None) -> list[RosterRow]` (`all` excludes `LibKa0sSkinTester`; named folders case-insensitive; empty → cwd addon)
  - `vendored_libs(repo: str) -> set[str]` (directory names under `libs/`, plus `Ace3` when any `libs/Ace*` exists)

- [ ] **Step 1: Write failing tests** in `scripts/test_showcase_repo.py` (unittest, temp git repos like `test_roster_clients.py`):
  - `test_display_name_strips_prefix_and_colors`: `display_name("Ka0s Aura Master") == "Aura Master"`; `display_name("|cff33ff99Ka0s|r Pretty Chat") == "Pretty Chat"`; `display_name("Outfitter Reborn") == "Outfitter Reborn"`.
  - `test_toc_fields_ignores_comment_lines`: `"# X-Curse-Project-ID: not published"` → no key; `"## X-Curse-Project-ID: 1698345"` → `project_id(...) == 1698345`.
  - `test_read_at_uses_default_branch_not_worktree`: commit README "A" on master, write "B" uncommitted → `read_at(repo, "README.md") == "A"` and `dirty(repo, ["README.md"]) == ["README.md"]`.
  - `test_scope_all_excludes_skin_tester` and `test_scope_named_is_case_insensitive` on a fixture roster with columns `Addon | Folder | Repository | Clients | Launcher menu entries | Skin picker preview`.
  - `test_vendored_libs_folds_ace` : `libs/AceDB-3.0`, `libs/LibStub` → contains `Ace3`, `LibStub`.
- [ ] **Step 2:** `python3 scripts/test_showcase_repo.py` → FAIL (module missing).
- [ ] **Step 3:** Implement `scripts/showcase/repo.py` with the signatures above (subprocess git with 10 s timeout, as `roster_clients._git`).
- [ ] **Step 4:** `python3 scripts/test_showcase_repo.py` → OK.
- [ ] **Step 5:** Commit `SS-01: shared repo module for the showcase and CurseForge project commands`.

### Task SS-02: README transforms

**Files:**
- Create: `scripts/showcase/readme.py`
- Test: `scripts/test_showcase_readme.py`

**Interfaces:**
- Produces:
  - `ScreenshotItem` dataclass: `caption: str, url: str, alt: str`
  - `rewrite_screenshots(readme: str, items: list[ScreenshotItem]) -> str`
  - `absolutize_links(readme: str, owner_repo: str, branch: str) -> str`

- [ ] **Step 1: Write failing tests:**
  - `test_replaces_image_caption_pairs_keeps_other_lines`: section with `**_A_**`, `![A](https://media.forgecdn.net/x.jpg)`, `_[Watch on YouTube](https://youtu.be/z)_` → output section = new items in order (each `**_cap_**`, blank, `![alt](url)`, blank) followed by the YouTube line; text outside the section byte-identical.
  - `test_inserts_section_when_missing` (Review Focus 1): README `# T\n\nbadges\n\nintro\n\n## Usage\n...` → `## Screenshots` block inserted directly before `## Usage`.
  - `test_absolutize_links` (Review Focus 5): `[d](docs/x.md#y)` → `https://github.com/o/r/blob/master/docs/x.md#y`; `![i](./media/a.png)` → `https://raw.githubusercontent.com/o/r/master/media/a.png`; `[u](#usage)` unchanged; `![b](https://img.shields.io/..)` unchanged; `<img src="media/b.png">` → raw URL.
  - `test_crlf_preserved`: CRLF input → CRLF output.
- [ ] **Step 2:** run → FAIL.
- [ ] **Step 3:** Implement (regex over Markdown links/images and `src="..."`; section bounds = `## Screenshots` to the next `^## `).
- [ ] **Step 4:** run → OK.
- [ ] **Step 5:** Commit `SS-02: README screenshots rewrite and description link transform`.

### Task SS-03: `showcase.json` schema and capture matching

**Files:**
- Create: `scripts/showcase/spec.py`
- Test: `scripts/test_showcase_spec.py`

**Interfaces:**
- Produces:
  - `load(path: str) -> dict`, `save(path: str, data: dict) -> None` (2-space JSON, LF, trailing newline, key order kept)
  - `validate(data: dict) -> list[str]` (error strings; empty = valid). Rules: `schemaVersion == 1`; `layout ∈ {title, callouts, strip, skins}`; exactly one `title` first and at most one `skins`, last; every `slide.shot` names a shot id; `crop == "auto"` or 4 non-negative ints; `headline` is 2 strings; `callouts` 1–5 items for `callouts`, exactly 4 for `strip`; every `target` in [0,1]²; `addon.accent` `#rrggbb`.
  - `match_captures(shots: list[dict], files: list[tuple[str, float]]) -> tuple[dict[str, str], list[str]]` → (shot id → file name, errors). Name match by case-insensitive stem against `shot.file`'s stem (Review Focus 2); unmatched shots take unmatched files in mtime order; duplicate stems → error naming both files; too few files → error naming the missing shot ids.

- [ ] **Step 1: Write failing tests:** `test_valid_example_passes` (the spec's example, completed), `test_target_out_of_range_names_slide`, `test_six_callouts_rejected` (Review Focus 3), `test_skins_must_be_last`, `test_match_by_stem_any_case_and_ext`, `test_duplicate_stem_is_error`, `test_mtime_fallback_order`, `test_missing_shot_named`.
- [ ] **Step 2:** run → FAIL. **Step 3:** implement. **Step 4:** run → OK.
- [ ] **Step 5:** Commit `SS-03: showcase.json validation and capture matching`.

### Task SS-04: Skin definitions and layout math

**Files:**
- Create: `scripts/showcase/skindefs.py`, `scripts/showcase/layout.py`
- Test: `scripts/test_showcase_layout.py`

**Interfaces:**
- Produces:
  - `Skin` dataclass: `key, label, swatches: list[str]` (hex `#rrggbb`); `parse_skindefs(texts: list[str]) -> list[Skin]` in definition order (port `LibKa0s/tools/skin_gallery.py`'s parser; read it first).
  - `order_callouts(callouts: list[dict]) -> list[dict]` (sorted by `target[1]`, stable).
  - `leader_paths(card_anchors: list[tuple[float,float]], targets: list[tuple[float,float]], gutter_x: float, step: float = 14) -> list[list[tuple[float,float]]]` (right-angle polylines card → `H` → `V` → `H` → target; vertical lanes offset by `step` so no two paths cross when cards are ordered by target y).
  - `fan_positions(n: int, step_deg: float = 7.0) -> list[tuple[int, float, int]]` → per skin index: (order offset 0, +1, −1, +2, −2 …, angle, z-index); index 0 is the default, flat (0°), highest z.

- [ ] **Step 1: Write failing tests:** `test_parse_skindefs_order_and_swatches` (a two-skin fixture in the SkinDefs shape), `test_order_callouts_by_y`, `test_leader_paths_do_not_cross` (segment-intersection check over 4 random-ordered targets after `order_callouts`), `test_fan_default_flat_in_front` (`fan_positions(9)[0] == (0, 0.0, max z)`, angles symmetric).
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5:** Commit `SS-04: skin definitions parser and slide layout math`.

### Task SS-05: HTML slide builder

**Files:**
- Create: `scripts/showcase/slides.py`, `scripts/showcase/templates/slide.css`
- Test: `scripts/test_showcase_slides.py`

**Interfaces:**
- Consumes: `layout.order_callouts`, `layout.leader_paths`, `layout.fan_positions`, `skindefs.Skin`.
- Produces: `SlideContext` dataclass (`name, tagline, accent, logo_uri, fonts_dir_uri, client_pill, index, total, backdrop_uri`); `build_slide_html(slide: dict, shot_uris: dict[str,str], ctx: SlideContext, skins: list[Skin] | None = None) -> str` — a complete HTML document for one 1920×1080 slide. Port the look from `specs/2026-12-10-screenshot-showcase-mockup/slides.html` (title, callouts, strip) and `skins.html?v=1` (Fan); leaders are emitted as inline SVG paths computed in Python (no page JS needed except image-size-dependent marker placement, which may stay in JS as in the mockup).

- [ ] **Step 1: Write failing tests:** `test_counter_text` (`"02 / 05"` present for index 2 of 5), `test_name_has_no_ka0s_and_no_brand_line` (no `CURSEFORGE`, no `Ka0s ` before the name), `test_title_kicker_carries_client_pill` (`"RETAIL · WOW FOREVER"` for `retail+forever`), `test_html_escapes_copy` (`<b>` in body appears escaped), `test_fan_lists_every_skin_once` (9 skins → 9 labels, one `DEFAULT`).
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5:** Commit `SS-05: HTML slide builder from the approved mockup`.

### Task SS-06: Venv bootstrap, CLI and wrapper

**Files:**
- Create: `scripts/showcase/venv.py`, `scripts/showcase/cli.py`, `bin/ka0s-showcase` (sh, LF, `+x`)
- Test: `scripts/test_showcase_cli.py`

**Interfaces:**
- Produces:
  - `venv.VENV = ~/.claude/dev-copilot/showcase/venv`; `venv.status() -> dict` (`exists`, `python`, `pillow`, `playwright`, `chromium_ok`); `venv.ensure(confirm: bool) -> int` (creates venv, `pip install pillow==<pin> playwright==<pin>`, tries an existing `~/.cache/ms-playwright` Chromium first, else `python -m playwright install chromium`; without `confirm` prints what it would install and exits 3).
  - `cli.main(argv) -> int` subcommands, each printing JSON on stdout: `scope`, `validate <repo>`, `match <repo>`, `readme-screenshots <repo> <items.json>`, `describe <repo>` (absolutized README from the default branch, refuses with exit 4 and the dirty paths if README/TOC is dirty), `staleness <repo>`, `cf-desired <repo>`, `cf-diff <repo> <live.json>`, `venv-status`, `venv-ensure [--yes]`, and the render subcommands `crop|render|gif|social <repo>` which re-exec under the venv Python.
  - `bin/ka0s-showcase`: `exec python3 "$(dirname "$(readlink -f "$0")")/../scripts/showcase/cli.py" "$@"` (pattern of `bin/ka0s-curseforge`).
- [ ] **Step 1: Write failing tests:** `test_validate_cli_exit_codes` (valid → 0, invalid → 2 with errors in JSON), `test_describe_refuses_dirty_readme` (exit 4), `test_venv_ensure_without_yes_exits_3` (with `HOME` pointed at a temp dir; no network).
- [ ] **Step 2–4:** fail → implement → pass. `git update-index --chmod=+x bin/ka0s-showcase`.
- [ ] **Step 5:** Commit `SS-06: ka0s-showcase CLI, wrapper and venv bootstrap`.

### Task SS-07: Render pipeline

**Files:**
- Create: `scripts/showcase/render.py`, `scripts/showcase/crop.py`, `scripts/showcase/gif.py`
- Test: `scripts/test_showcase_render.py`

**Interfaces:**
- Consumes: `slides.build_slide_html`, `spec.load`, `skindefs.parse_skindefs`, `repo.*`.
- Produces:
  - `gif.ladder() -> list[dict]` (stdlib, ordered settings per Global Constraints); `gif.choose(sizes_by_step: Callable[[dict], int], budget: int = 1_900_000) -> tuple[dict, list[str]]` (first fitting step; after the ladder, drops feature slides from the end until it fits; returns settings and omitted slide ids).
  - `gif.build(slides: list[Path], out: Path, settings: dict) -> int` (bytes; Pillow; transitions wipe/iris/slide-over as in `mockup/mkgif.py`).
  - `crop.auto_box(img) -> tuple[int,int,int,int]` (window-edge detection, Pillow only).
  - `render.render_all(repo: str) -> dict` (crops → `showcase/crops/`, backdrop blur, each slide via Playwright `page.set_content` at 1920×1080 → PNG, JPEG quality stepped from 92 down until ≤ 1.9 MB, GIF, `social-preview.png`; records `capture.commit`/`date`; returns a JSON report of files and sizes).
- [ ] **Step 1: Write failing tests:** `test_ladder_order` (stdlib), `test_choose_drops_feature_slides_last` (fake size function), and venv-only tests guarded by `@unittest.skipUnless(venv_available(), ...)`: `test_render_fixture_deck` (a 3-slide fixture with generated solid-color captures → 3 PNGs 1920×1080, JPEGs ≤ 1.9 MB, GIF ≤ 1.9 MB at 960×540).
- [ ] **Step 2–4:** fail → implement → pass (`python3 scripts/test_showcase_render.py` passes with stdlib tests run and venv tests skipped; then again under the venv Python with all run).
- [ ] **Step 5:** Commit `SS-07: slide render, crop, GIF fitting and social preview`.

### Task SS-08: CurseForge project desired state and diff

**Files:**
- Create: `scripts/showcase/cfproject.py`
- Test: `scripts/test_showcase_cfproject.py`

**Interfaces:**
- Consumes: `repo.read_at`, `repo.toc_fields`, `repo.display_name`, `repo.roster_rows`, `repo.vendored_libs`, `readme.absolutize_links`.
- Produces:
  - `validate_cfjson(data: dict, categories: list[str] | None) -> list[str]` (schema v1 of the design; categories checked when a live list is given).
  - `seed_from_live(live: dict, logo_sha: str) -> dict` (a `docs/curseforge.json` from the live read; `logo.sha256` = the repo file's hash).
  - `desired(repo: str, cf: dict | None) -> dict` (name = `## Title` as-is, summary = `## Notes` (error > 256), license = `## X-License`, description = absolutized README, repo URL from roster, plus every present `cf` key; absent keys omitted = unmanaged).
  - `diff(live: dict, want: dict) -> list[dict]` (`{field, live, repo, action}` with action `same|update|unmanaged|refused: <reason>`; description compared after normalizing line endings and trailing spaces).
  - `seed_relations(toc: dict, vendored: set[str]) -> list[dict]` (`Dependencies`/`OptionalDeps` minus vendored).
- [ ] **Step 1: Write failing tests:** `test_desired_reads_master_not_worktree`, `test_absent_key_is_unmanaged`, `test_summary_over_256_refused`, `test_diff_detects_aura_master_summary_drift` (live "…as bars or icons." vs TOC "…as bars, icons or lines of text."), `test_unknown_category_rejected`, `test_seed_relations_drops_vendored` (`Ace3, LibStub, EllesmereUI` with vendored Ace3/LibStub → `[EllesmereUI]`).
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5:** Commit `SS-08: CurseForge project desired state, seeding and diff`.

### Task SS-09: Command spec `wow-update-curseforge-project`

**Files:**
- Create: `commands/wow-update-curseforge-project.md`
- Modify: `scripts/test_command_specs.py` (add the new spec to any per-command fixture lists it keeps)

**Interfaces:**
- Consumes: `ka0s-showcase scope|describe|cf-desired|cf-diff`; the Playwright browser tools.
- Produces: the description-sync procedure the showcase spec references by heading: `## Description sync`.

- [ ] **Step 1:** Write the spec: frontmatter (`description`, `argument-hint: [check | apply] [all | <Addon>...] [--logo] [commit]`, `allowed-tools: [Bash, Read, Write, Edit, AskUserQuestion]` plus the Playwright tool names), the WoW-only opening block, Step 1 arguments, Step 2 sources (refuse on dirty README/TOC), Step 3 browser login check (navigate `authors.curseforge.com/#/projects/<id>/general`; logged-out → ask the owner to log in in that window), Step 4 live read per tab (General, License, Source, Default Relations, Description in Markdown mode) into a `live.json` in the session scratchpad, seeding of `docs/curseforge.json` when absent (and its documentation-map row), `## Description sync`, `check` table, `apply` per tab with Save → reload → read back, logo by sha256, `--logo`, `all` with one confirmation per addon, commit only with `commit`, never the slug, never Members/Files.
- [ ] **Step 2:** `python3 scripts/check_overlays.py && python3 scripts/test_command_specs.py` → OK.
- [ ] **Step 3:** Commit `SS-09: wow-update-curseforge-project command`.

### Task SS-10: Command spec `wow-screenshot-showcase`

**Files:**
- Create: `commands/wow-screenshot-showcase.md`
- Modify: `scripts/test_command_specs.py` (fixture lists, if any)

**Interfaces:**
- Consumes: every `ka0s-showcase` subcommand; `wow-update-curseforge-project`'s `## Description sync`.

- [ ] **Step 1:** Write the spec: frontmatter (`argument-hint: [identify | build_showcase | check | upload] [all | <Addon>...] [commit]`), WoW-only block; **identify** (sources, roster *Skin picker preview* rule incl. the debug-console-plus-HUD capture for `unlock` addons, test/sim staging, default 5 slides sized to complexity, `.gitignore` + `.pkgmeta` lines, the checklist format with file names and the two `/console` settings, diff-before-overwrite); **build_showcase** (venv check/ensure with the owner's OK, match → confirm, crop and view, place callout targets by viewing each crop, render, send every slide and the GIF to the owner; first AuraMaster deck is an approval checkpoint); **check**; **upload** (login, delete list confirm, add GIF then slides with titles and captions, reorder, star the GIF, read back ids/URLs into `published.curseforge`, README rewrite via `readme-screenshots`, then Description sync once merged, social-preview reminder); **all**; commit only with `commit`.
- [ ] **Step 2:** `python3 scripts/check_overlays.py && python3 scripts/test_command_specs.py` → OK.
- [ ] **Step 3:** Commit `SS-10: wow-screenshot-showcase command`.

### Task SS-11: Staleness line in `bump-version`

**Files:**
- Modify: `scripts/showcase/cli.py` (`staleness` subcommand), `profiles/wow/bump-version.md` (`## extra — adds`: new `### The showcase staleness line (Step 1c)` after Step 1b)
- Test: `scripts/test_showcase_cli.py`

**Interfaces:**
- Produces: `staleness <repo>` → JSON `{present, commit, date, ui_commits}`; UI paths = `core/ modules/ settings/ ui/` and `*.xml`, excluding `libs/` and `tests/`.

- [ ] **Step 1: Write failing test** `test_staleness_counts_ui_commits_only` (temp repo: capture commit, then one `core/a.lua`, one `tests/b.lua`, one `libs/c.lua` commit → `ui_commits == 1`; no `showcase.json` → `present: false`).
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5:** Write the overlay step: informational, never a gate, prints `Showcase: captured at <sha> (<date>), N UI commits since`, nudges when N > 0, records the line in the release bundle's `ANALYSIS.md`; skipped silently when `present` is false. Run `python3 scripts/check_overlays.py` → OK.
- [ ] **Step 6:** Commit `SS-11: bump-version showcase staleness line`.

### Task SS-12: Plugin bookkeeping and full gate

**Files:**
- Modify: `.claude-plugin/plugin.json` (2.15.0 + description), `.claude-plugin/marketplace.json` (description), `README.md`, `CLAUDE.md` (version paragraph, command counts, external needs: Pillow/Playwright venv, CurseForge login), `DEPENDENCIES.md`, `docs/ARCHITECTURE.md` (module map: `scripts/showcase/`, `bin/ka0s-showcase`; path-addressed surfaces; documentation map: both specs, the plan, the mockup folder), `.gitignore` if the venv or caches could land in the repo (they should not).

- [ ] **Step 1:** Make the edits.
- [ ] **Step 2:** Run every suite: `for t in scripts/test_*.py; do python3 "$t" || exit 1; done && python3 scripts/check_overlays.py` → all OK.
- [ ] **Step 3:** Commit `SS-12: dev-copilot 2.15.0: wow-screenshot-showcase and wow-update-curseforge-project`.

### Task SS-13: Offline rehearsal (no live changes)

- [ ] **Step 1:** In a temp copy of AuraMaster (never the live checkout), hand-write a 5-slide `showcase.json` and
  feed AuraMaster's existing `media/screenshots/*.png` plus Loot History's `skins/v2/0*.png` as stand-in captures;
  run `ka0s-showcase validate|match|crop|render|gif|social` end to end. Expect 5 slides 1920×1080, every JPEG and the
  GIF ≤ 1.9 MB. The lead views every slide against the mockup and fixes drift as `SS-13:` commits.
- [ ] **Step 2:** Read-only browser rehearsal by the lead (the browser lives in the lead session): read AuraMaster's
  live General/License/Source/Default Relations/Description into `live.json`, run `ka0s-showcase cf-diff`, and check
  the table shows the summary drift and the name change. Save nothing.
- [ ] **Step 3:** Record results under Execution notes.

The real AuraMaster pilot (identify → owner captures → build → owner approval → check → upload; project
check/apply) runs after merge, per the owner rulings above.

### Task SS-14: Finalize (owner go-ahead)

- [ ] **Step 1:** With the owner's go-ahead: `/dev-copilot:finalize` (merge `--no-ff`, push, delete branch).
- [ ] **Step 2:** Comment on LibKa0s#103 that the renderer and command live in dev-copilot 2.15.0 (link the spec) and close it, with the owner's OK.

## Execution notes

(append-only)

- SS-09: added `ka0s-showcase cf-seed <repo> <live.json> [--write]` (cli.py + 3 CLI tests) so the spec seeds `docs/curseforge.json` through `cfproject.seed_from_live`/`seed_relations` instead of hand-written JSON; SS-12 docs should list it with the other subcommands.

- 2026-12-10 SS-01..SS-12 built by a workflow: one implement, review and fix pass per task (all 12 approved),
  then a three-lens branch review (2 blocking and 8 minor findings; all fixed in 4ffd6f3 except indented code
  blocks in `absolutize_links`, a known limit recorded in readme.py). Gate: 330 tests plus OK: 14 overlays;
  the render venv suite passes. origin/master (2.14.1) merged in at 37eaea3, with 2.15.0 on top.
- 2026-12-10 SS-13 step 1: rehearsal deck in a scratch clone of AuraMaster, with its old screenshots and Loot
  History's skins/v2 as stand-ins. validate and match passed, and render took about 30 s: 5 slides at
  1920×1080, JPEGs 199–331 KB, GIF 1.53 MB on the first try (8 frames, 128 colors, 960 px), social card 0.9 MB.
  Visual check against the mockup found one drift: nine full skin names wrapped the legend onto two lines.
  Fixed in 200cf80 (`fan_label_style`). Backdrop brightness matches the mockup (left-column mean 20 vs 22).
- 2026-12-10 SS-13 step 2: skipped. The owner was using the shared browser (the navigation was aborted), so
  the live read waits for the post-merge pilot.
