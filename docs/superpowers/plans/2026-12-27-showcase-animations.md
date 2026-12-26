# Showcase Animations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every showcase build writes a regular and a hi-res animation, each as WebP and GIF, with the regular WebP as the CurseForge featured image and README hero.

**Architecture:** `scripts/showcase/anim.py` replaces `gif.py`. Its stdlib half decides which settings to try and which result wins, from a caller-supplied batch measuring function, so tests can fake sizes. Its Pillow half encodes and inspects files. `render.py` joins the two with a process pool, and the command spec's upload steps move from the GIF to the WebP.

**Tech Stack:** Python 3 stdlib, Pillow 13.0.0 in the managed render venv, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-27-showcase-animations-design.md`

## Global Constraints

- Regular files are strictly under 2,000,000 bytes: 1,999,999 passes and 2,000,000 fails. Slide JPEGs keep 1,900,000.
- 1920x1080 slides, held 2800 ms each, looping forever, no transition frames in any file.
- File names in `media/screenshots/showcase/`: `showcase.webp`, `showcase.gif`, `showcase-hires.webp`, `showcase-hires.gif`.
- No new program or Python package. The stdlib half never imports Pillow at module level.
- LF line endings. No positional parameters (`$1`) in any `commands/*.md` shell. Terse capitalized imperative commit subjects, plus the session's attribution trailers.
- Branch `feat/2026-12-27-showcase-animations` in dev-copilot. No addon repo and no CurseForge page is changed. No merge, push or tag without the owner's go-ahead.
- `PY` below is `~/.claude/dev-copilot/showcase/venv/bin/python`.

## Review Focus

1. **A failed rebuild over an older good deck:** no stale `showcase.webp` or `showcase.gif` is left for `upload` to publish (Task 2).
2. **Two identical neighboring slides:** Pillow merges equal frames, so the check compares total time, not only the frame count (Task 1).
3. **A one-slide deck:** all four files are still written (Task 1).
4. **CurseForge flattens the WebP to one frame:** the check catches it before anything is deleted (Task 3).
5. **An encoder worker crashes or runs out of memory:** the step reports an error and leaves no partial output (Task 2).

---

### Task 1: `anim.py`, the fitting and the encoders

**Files:**
- Create: `scripts/showcase/anim.py`
- Create: `scripts/test_showcase_anim.py`

`gif.py` stays until Task 2, so the tree is green after this task.

**Interfaces (produced):**

```python
LIMIT = 2_000_000
HOLD_MS = 2800
SIZE = (1920, 1080)
FEATURE_LAYOUTS = ("callouts", "strip")

@dataclass(frozen=True)
class Settings:
    fmt: str               # "webp" | "gif"
    width: int             # height is always width * 9 // 16
    quality: int = 0       # webp only; 0 with lossless=True
    colors: int = 0        # gif only
    lossless: bool = False

@dataclass(frozen=True)
class Measured:
    settings: Settings
    bytes: int
    error: float           # mean squared error against the 1920x1080 slides; 0.0 is exact

# measure(settings_list, omitted_ids) -> one Measured per setting, in the same order
Measure = Callable[[list[Settings], list[str]], list[Measured]]

def fits(n: int) -> bool
def best_webp(measure: Measure, omit: list[str]) -> Measured | None
def best_gif(measure: Measure, omit: list[str]) -> Measured | None
def choose(measure: Measure, slides: list[dict]) -> tuple[Measured | None, Measured | None, list[str]]
    # (webp, gif, omitted slide ids); None for a format that never fitted
HIRES = (Settings("webp", 1920, lossless=True), Settings("gif", 1920, colors=256))

# Pillow half (imports inside the functions)
def encode(slides: list[Path], out: Path, st: Settings) -> Measured
def inspect(path: Path) -> dict
    # {"format": "WEBP"|"GIF", "width", "height", "frames", "totalMs", "loop", "bytes"}
```

- [ ] **Step 1: Write the failing stdlib tests** in `scripts/test_showcase_anim.py`, class `Fitting`. Fakes return `Measured(st, size, error)` from a formula.

  - `test_limit_is_strict`: `fits(1_999_999)` is True, `fits(2_000_000)` is False.
  - `test_webp_takes_the_highest_quality_that_fits`: size `= 1_000_000 + 10_310 * quality` at 1920 gives `quality == 96, width == 1920`.
  - `test_webp_perfect_deck_uses_quality_100`: every size 900_000 gives quality 100.
  - `test_webp_narrows_only_after_quality_75`: size `= 2_100_000 * width // 1920` gives `width == 1792, quality == 75`.
  - `test_webp_none_below_1280`: every size 3_000_000 gives `None`, and no measured width is below 1280.
  - `test_gif_takes_the_lowest_error_that_fits`: three settings fit, and the lowest-error one is not the widest; it wins. An over-limit setting with lower error does not.
  - `test_gif_ties_go_to_the_wider_file`.
  - `test_both_formats_omit_the_same_slides`: WebP fits whole, GIF only without `04-c`; for the deck in `test_showcase_render.Ladder.test_choose_drops_feature_slides_last` the result is `omitted == ["04-c"]`, and both results were measured with that omit list.
  - `test_title_and_skins_are_never_omitted`: nothing ever fits; `(None, None, ["04-c", "03-b", "02-a"])`.

- [ ] **Step 2: Run and see it fail.** `python3 scripts/test_showcase_anim.py` → `ImportError: cannot import name 'anim'`.

- [ ] **Step 3: Implement the stdlib half.**
  - `best_webp`: measure 100, 95, 90, 85, 80, 75 at 1920 in one batch; take the highest that fits, then measure the four qualities above it in a second batch and return the highest that fits. If none of the six fits, measure widths 1856 down to 1280 in steps of 64 at quality 75 in one batch and return the widest that fits.
  - `best_gif`: one batch of widths 1920 down to 960 in steps of 64 for 256, 192 and 128 colors. Of those that fit, minimum `error`, then maximum `width`.
  - `choose`: try with no omission, then omit `FEATURE_LAYOUTS` slides one at a time from the end until both formats fit. When both never fit, return each format's last result.

- [ ] **Step 4: Run and see `Fitting` pass.** Same command → `OK`.

- [ ] **Step 5: Write the failing Pillow tests**, class `Encoding`, skipped without Pillow (copy `pillow_available` from `test_showcase_render.py`). Fixture: three 1920x1080 PNGs with different backgrounds, a vivid green `(0, 255, 0)` block and some text.

  - `test_four_kinds`: for `Settings("webp", 1920, quality=90)`, `Settings("gif", 1152, colors=256)` and both `HIRES`: `inspect` gives the right format, `width`, `height == width * 9 // 16`, `frames == 3`, `totalMs == 8400`, `loop == 0`, and `bytes` equal to the file's size and to `Measured.bytes`.
  - `test_hires_webp_is_pixel_exact`: every decoded frame equals its slide, and `error == 0.0`.
  - `test_gif_keeps_vivid_green`: the center of the green block in the 1152-wide GIF is within 40 of `(0, 255, 0)` on each channel.
  - `test_identical_neighbours_keep_their_time`: slides A, A, B give `totalMs == 8400` in both formats.
  - `test_one_slide`: one slide encodes in both formats with `frames == 1`.
  - `test_still_image`: `inspect` of a plain one-frame WebP gives `frames == 1` and `totalMs == 0`.

- [ ] **Step 6: Run and see them fail.** `$PY scripts/test_showcase_anim.py` → `AttributeError` on `encode`.

- [ ] **Step 7: Implement `encode` and `inspect`.**
  - Resize with LANCZOS only when the width is not 1920. WebP: `method=6`; lossless adds `exact=True`.
  - GIF: each slide is quantized to its own palette without dithering; save with `optimize=False, disposal=1`.
  - `error`: decode the written file, resize each held frame to 1920x1080, and average the squared channel error. Match frames to slides by start time, since equal neighbors merge.
  - Before settling the palette method, compare `MEDIANCUT`, `MAXCOVERAGE`, `FASTOCTREE` and MEDIANCUT with `kmeans=1` at 1152 wide on `../AuraMaster` and `../SearchMaster` (read-only, output to the scratchpad), in parallel. Use the lowest mean error that also passes `test_gif_keeps_vivid_green`, and put the numbers in the module docstring.

- [ ] **Step 8: Run both ways.** `python3 scripts/test_showcase_anim.py` → OK with skips; `$PY scripts/test_showcase_anim.py` → OK, none skipped.

- [ ] **Step 9: Commit** `Add anim.py: fit and encode the showcase as WebP and GIF`.

### Task 2: Build the four files

**Files:**
- Modify: `scripts/showcase/render.py` (docstring, imports, `BUDGET`, `render_all`, `gif_all` → `anim_all`)
- Modify: `scripts/showcase/cli.py` (docstring, `RENDER_COMMANDS`, `RENDER_ENTRY`)
- Modify: `scripts/test_showcase_render.py` (drop `Ladder`; extend `RenderDeck`), `scripts/test_showcase_cli.py`
- Delete: `scripts/showcase/gif.py`

**Interfaces:**
- Consumes: everything Task 1 produces.
- Produces: `render.anim_all(repo_dir, data=None) -> dict` returning `{"ok", "errors", "animations": [entry × 4], "omitted": [ids]}`, each entry `{"path", "bytes", "width", "height", "frames", "settings"}`; `render.workers(cpus: int, avail_bytes: int) -> int`; CLI `anim <repo>` with `gif` as an alias. `render_all`'s report replaces its `gif` key with `animations` and `omitted`. `render.BUDGET = 1_900_000` is now for JPEGs only.

- [ ] **Step 1: Write the failing tests.**
  - `RenderDeck.test_render_fixture_deck`: replace the GIF assertions. All four files exist; the regular two are `< 2_000_000`; both WebPs and the hi-res GIF are 1920x1080; each `inspect` gives `totalMs == 8400`; `report["omitted"] == []`; `report["animations"]` has four entries.
  - New class `AnimAll` (Pillow only), on a scratch repo with a valid `showcase.json` and three ready slide PNGs:
    - `test_failed_fit_leaves_no_regular_file`: with `anim.LIMIT` patched to 10 and an old `showcase.webp` and `showcase.gif` present, `ok` is False, `errors` names both files, and neither exists afterwards.
    - `test_worker_crash_is_an_error`: one slide PNG is truncated to 20 bytes; `ok` is False, `errors` is non-empty, no exception escapes, and no regular file or temporary file remains.
    - `test_missing_slides`: one PNG absent keeps today's `render the slides first` error.
  - Class `Workers` (stdlib): `workers(16, 30 * 2**30) == 12`; `workers(16, 3 * 2**30) == 3`; `workers(1, 2**29) == 1`.
  - `test_showcase_cli.py`: `anim` and `gif` both exit 3 without a venv.

- [ ] **Step 2: Run and see them fail.** `$PY scripts/test_showcase_render.py` and `python3 scripts/test_showcase_cli.py`.

- [ ] **Step 3: Implement.**
  - `workers`: `max(1, min(12, cpus - 2, avail_bytes // 2**30))`. Read available memory from `/proc/meminfo`'s `MemAvailable`; when that is unreadable, assume 4 GiB.
  - `anim_all`: check the slides, delete the old regular pair, then run `anim.choose` with a `measure` that maps `anim.encode` over a `ProcessPoolExecutor` using the `spawn` context, writing candidates to a temporary folder. Encode `HIRES` from every slide in the same pool. Copy the winners into place with `os.replace` from a temporary name in the output folder. Any worker exception becomes one `errors` entry.
  - Point `gif` at `anim_all` in `RENDER_ENTRY`. Delete `gif.py`.

- [ ] **Step 4: Run and see them pass.** In parallel: `$PY scripts/test_showcase_render.py`, `$PY scripts/test_showcase_anim.py`, `python3 scripts/test_showcase_cli.py`. Then `grep -rn 'import gif\|gif\.' scripts/showcase` → no output.

- [ ] **Step 5: Commit** `Build the regular and hi-res showcase animations`.

### Task 3: README hero and the upload check

**Files:**
- Modify: `scripts/showcase/readme.py` (docstring, `set_hero`), `scripts/showcase/cli.py`
- Test: `scripts/test_showcase_readme.py`, `scripts/test_showcase_cli.py`

**Interfaces:**
- Consumes: `anim.inspect`, `anim.fits`.
- Produces: `ka0s-showcase anim-check <file> [--like <file>]`, run under the venv. It prints `inspect`'s fields plus `fits`, and exits 2 with `errors` when the file is not animated or, with `--like`, when its format, dimensions or total time differ. Without `--like` it also exits 2 when the file is not under `LIMIT`.

- [ ] **Step 1: Write the failing tests.**
  - `SetHero.test_webp_replaces_a_gif_hero`: a README with a `.gif` hero, given `https://cdn/new.webp`, has no `.gif` and exactly one `.webp`; running it again changes nothing.
  - `SetHero.test_webp_after_badges_with_no_blank_line` keeps the badge block as it is.
  - CLI class `AnimCheck` (Pillow): a two-slide WebP exits 0; a still WebP exits 2 with `not animated` in the error; an animated file compared with a longer one exits 2; an unreadable file exits 2 with JSON.

- [ ] **Step 2: Run and see them fail.**
- [ ] **Step 3: Implement.** The hero pattern becomes `\.(?:gif|webp)\)\s*$`. Move `cmd_render_step`'s re-exec into `_ensure_venv(argv)` so both commands share it.
- [ ] **Step 4: Run and see them pass.** `$PY scripts/test_showcase_cli.py` and `python3 scripts/test_showcase_readme.py`.
- [ ] **Step 5: Commit** `Accept a WebP hero and check an uploaded animation`.

### Task 4: The command, the docs and the version

**Files:**
- Modify: `commands/wow-screenshot-showcase.md`, `commands/wow-readme.md` (lines 50, 178, 418), `README.md`, `DEPENDENCIES.md`, `CLAUDE.md`, `docs/ARCHITECTURE.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`
- Test: `scripts/test_command_specs.py`

- [ ] **Step 1: Write the failing test** `ShowcaseAnimation` in `test_command_specs.py`, over `commands/wow-screenshot-showcase.md`: it names all four files; it contains `ka0s-showcase anim-check` before the `**Delete** every item` bullet; it contains no `<folder lowercased>-showcase.gif`.
- [ ] **Step 2: Run and see it fail.**
- [ ] **Step 3: Edit the command.**
  - Outputs table: four rows; only `showcase.webp` is uploaded.
  - Build step: describe the fitting as the spec's *Fitting* does. The deck check sends the slides and `showcase.webp`.
  - Ready check: also runs `ka0s-showcase anim-check` on `showcase.webp`, before the browser opens.
  - Plan, add, order, star, record and README steps: WebP in place of the GIF; upload name `<folder lowercased>-showcase.webp`.
  - Between Add and Delete: download the new image's CDN copy to the scratchpad and run `ka0s-showcase anim-check <download> --like <showcase.webp>`. On failure, stop for this addon: delete nothing, leave the README alone, and tell the owner what CurseForge served.
- [ ] **Step 4: Edit the other docs** so none says the hero is a GIF or that the build makes one animation. Register the new spec and plan in the `docs/superpowers/` row of `docs/ARCHITECTURE.md`, and `test_showcase_anim.py` in `CLAUDE.md`'s test list. Update both manifest descriptions, and the version to 2.38.0 in `plugin.json` and `CLAUDE.md`.
- [ ] **Step 5: Run the whole suite,** each `scripts/test_*.py` in parallel under `python3`, then the `test_showcase_*.py` files under `$PY`, then `python3 scripts/check_overlays.py` (→ `OK: 14 overlays`) and the manifest parse from `CLAUDE.md`. All pass.
- [ ] **Step 6: Commit** `Upload the WebP showcase and document the four animations (2.38.0)`.

### Task 5: Prove it on the published decks

**Files:** none in any repo; a scratchpad script.

- [ ] **Step 1:** For each roster addon with a rendered deck, copy only `showcase.json` and the slide PNGs into its own scratch folder, and run `ka0s-showcase anim` on it. Decks run one after another, since each run already uses the pool; run in the background in batches if the total passes a few minutes.
- [ ] **Step 2:** Check every deck: four files; both regular files under 2,000,000 bytes; `anim-check` passes; total time is 2800 ms times the slides kept; and `git status --short` is unchanged in every addon.
- [ ] **Step 3:** Report a table per addon: WebP quality and bytes, GIF width, colors and bytes, hi-res bytes, omitted slides, seconds. View the WebP and GIF of the three decks with the highest error, and send them to the owner.

Then stop: merging, pushing, the plugin update and the addon rollout each wait for the owner.
