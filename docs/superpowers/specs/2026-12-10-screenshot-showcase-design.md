# Screenshot showcase command: design

Date: 2026-12-10. Status: agreed with the owner in conversation; this records it. Tracks
[LibKa0s#103](https://github.com/tusharsaxena/LibKa0s/issues/103). Mockups (owner-approved look):
https://claude.ai/artifact/6ErGisXNgcqMT3Ytm6JCGL. Their HTML/CSS source and the GIF builder are
kept beside this doc in `2026-12-10-screenshot-showcase-mockup/` (`slides.html`, `skins.html` — the
Fan is variant `?v=1` — and `mkgif.py`); they reference stand-in images that are not committed.

## Intent

Each Ka0s addon's CurseForge page and README carry a handful of raw, hand-annotated screenshots of
uneven quality. The owner wants one command that takes an addon from raw in-game captures to a
published page: a branded deck of showcase slides that explains the addon's main features, a skin
showcase, an animated GIF of the deck, all uploaded to the addon's CurseForge gallery, linked in the
README, and the README copied in as the CurseForge description. It must work for one addon or for
every addon in the roster, and be re-runnable whenever the UI changes.

## Goals

- `/dev-copilot:wow-screenshot-showcase`, a WoW-only command with four steps, each runnable alone:
  `identify`, `build_showcase`, `check`, `upload`; no step argument runs `identify` →
  `build_showcase` → `check` → `upload` in order, stopping wherever owner input is needed (captures,
  confirmations, login).
- Scope: the addon at the cwd, addons named as arguments, or `all` (every addon in
  `WowAddonStandards/standards/ADDONS.md`).
- The shot list and slide copy are **data in the addon's own repo**, never central.
- The output matches the approved mockup look (below) and fits CurseForge's **2 MB per file** cap.

## Non-goals

- Taking screenshots. In-game capture is the owner's; the command tells them what to capture.
- Covering settings panels, unless settings are the addon's core function (e.g. Pretty Chat).
- Capturing both clients for a dual-client addon. One capture set per addon.
- Video/MP4 output, a README banner, or any store other than CurseForge.
- Merging, pushing, tagging or bumping. The command commits only when passed `commit`, like its
  siblings.

## Anti-goals (a failure even if it technically works)

- Deleting a CurseForge image the command did not upload (the project **Logo** above all), or
  overwriting the live description without the owner seeing the diff first.
- Publishing a capture showing the owner's character names, guild, chat or other personal data.
- A slide whose callout points at the wrong element, or leader lines that cross.
- Writing the renderer's dependencies or any output into the plugin repo, or the slides into anywhere
  but the addon's `media/screenshots/`.
- Shipping showcase files inside the addon's CurseForge zip.

## Constraints

- **2 MB per uploaded file** (CurseForge refuses larger: "File is too large, upload files smaller
  than 2 MB"). Budget each file at **≤ 1.9 MB**.
- **Packaging.** The standard's `packaging` section requires `.pkgmeta` to ignore `media/screenshots/`
  where it exists. Every showcase path therefore lives **under `media/screenshots/`**, so nothing new
  ships in the zip and the standard needs no change. Six roster repos have no such folder yet and so
  no ignore line; `identify` adds the line there (below).
- **dev-copilot is stdlib-only Python today.** The renderer needs Pillow and Playwright (headless
  Chromium). They live in a managed venv outside the repo (below); the plugin's own unit tests must
  run with stdlib alone and skip anything that needs the venv.
- **No sudo** on the owner's machine (WSL2). A Playwright headless Chromium already runs there
  (`~/.cache/ms-playwright/chromium_headless_shell-1228`, used for the mockups). ffmpeg is absent and
  not needed: Pillow made a 960×540, 32-frame GIF of four slides at **1.78 MB** (see GIF below).
- **Plugin conventions** (dev-copilot `CLAUDE.md`): a `wow-*` command opens with the
  "confirm this is a WoW repo" block and its own Step 0 using `dev-copilot-profile`;
  `scripts/check_overlays.py` and `scripts/test_command_specs.py` must pass (no `$1`-style
  positionals in a command spec); LF line endings; a new `bin/` wrapper is LF and `+x` via
  `git update-index --chmod=+x`; `docs/ARCHITECTURE.md`'s module map and documentation map register
  every new file; README and `CLAUDE.md` count the commands.
- **CurseForge has no author API for gallery images or the description.** The Core API key the
  journal uses (`~/.claude/dev-copilot/curseforge.env`) is read-only; the packager's upload token
  covers files only. Upload therefore goes through the browser on `authors.curseforge.com`.
- Project id per addon: the TOC's `## X-Curse-Project-ID` (AuraMaster: 1698345). An addon with no id
  stops `upload` for that addon.
- Use the addon's **base name without "Ka0s"** everywhere on slides: "Aura Master", "Loot History"
  (the TOC `## Title` minus the `Ka0s ` prefix).

## Approaches considered

| | Approach | Trade-off | Outcome |
|---|---|---|---|
| **A** | Command and renderer both in dev-copilot; slides drawn as HTML/CSS templates screenshotted by headless Chromium; GIF and size-fitting in Pillow; upload by Claude driving the browser | Typography, gradients and leader lines are easy in HTML; runs from the installed plugin anywhere; departs from the issue's "renderer in `LibKa0s/tools/`" | **Chosen** |
| B | Renderer in `LibKa0s/tools/` beside `skin_gallery.py`, command calls the sibling checkout | Skin tooling stays together, but every run needs a LibKa0s checkout and renderer changes ride the library's tag cycle | Rejected |
| C | Pillow-only, extending `skin_gallery.py` | No browser dependency, but every visual element is hand-drawn code; far more code to reach the mockup look | Rejected |

Choosing A closes LibKa0s#103 from this work with a comment that the renderer moved to dev-copilot.
`LibKa0s/tools/skin_gallery.py` stays as it is.

## Decided design

### Files in each addon repo (all under `media/screenshots/`, pkgmeta-ignored)

| Path | What | In git |
|---|---|---|
| `media/screenshots/showcase.json` | Shot list, slide copy, capture stamp, upload record (schema below) | yes |
| `media/screenshots/captures/` | The owner's raw captures, dropped here | **no**; `identify` adds the path to the addon's `.gitignore` |
| `media/screenshots/showcase/crops/<shot-id>.png` | Cleaned crops the slides are rendered from | yes |
| `media/screenshots/showcase/<NN>-<slug>.png` / `.jpg` | Rendered slides, 1920×1080; the JPEG is what gets uploaded | yes |
| `media/screenshots/showcase/showcase.gif` | The animated deck | yes |
| `media/screenshots/showcase/social-preview.png` | 1280×640 GitHub social card cut from the title slide | yes |

Existing files in `media/screenshots/` (the old annotated shots, the `skins/vN/` galleries) are left
alone. Re-runs overwrite `showcase/`; git keeps history, so there are no `vN` folders.

### `showcase.json` (schema version 1)

```json
{
  "schemaVersion": 1,
  "addon": { "name": "Aura Master", "tagline": "Your buffs and debuffs, your way", "accent": "#5aa9ff" },
  "capture": { "commit": "<sha the captures were taken against>", "date": "2026-12-10" },
  "shots": [
    { "id": "01-hero", "file": "01-hero.png", "skin": "ka0s",
      "setup": ["/am test", "Open two containers: bars and icons"],
      "shows": "Containers live in combat" }
  ],
  "slides": [
    { "id": "02-spell-categories", "layout": "callouts", "shot": "02-spell-categories",
      "crop": "auto",
      "kicker": "SPELL CATEGORIES",
      "headline": ["Pick a category,", "skip the list"],
      "body": "Every container draws from built-in spell categories ...",
      "callouts": [ { "title": "Shared categories", "text": "One list per category ...", "target": [0.545, 0.222] } ] }
  ],
  "skins": { "surface": "the History browser", "shots": { "ka0s": "skin-ka0s.png", "obsidian": "skin-obsidian.png" } },
  "published": { "curseforge": { "projectId": 1698345, "date": "...",
      "images": [ { "id": "<CurseForge image id>", "file": "02-spell-categories.jpg", "title": "...", "url": "https://media.forgecdn.net/..." } ] } }
}
```

- `layout` is one of `title`, `callouts`, `strip` (four cards along the bottom), `skins` (the Fan).
- `crop` is `"auto"` (detect the window edge) or `[x, y, w, h]` in source pixels.
- `target` is a fraction of the **cropped** image, `[x, y]`.
- `addon.accent` is one color per addon, taken from its logo; Claude proposes it, the owner can edit.
- The client pill text ("Retail · Forever", "Retail", "Forever") is **not stored**: it is read from
  the roster's Clients column at render time so it never drifts.
- `published` is written only by `upload`, and is the **only** source of image ids `upload` may
  delete.

### The look (approved mockup)

Every slide is 1920×1080 on a blurred, darkened backdrop made from a capture:

- **Header** (top left, identical on every slide): addon logo (from `media/logos/`), base name, a thin
  divider, tagline.
- **Left column:** kicker pill (`★ KICKER`), a two-line headline whose second line takes a warm
  amber-to-orange gradient, a two- or three-line body. Fonts: Oxanium (headline, kicker, counter) and
  Fira Sans (body), both from the vendored `libs/LibKa0s/media/fonts/`.
- **Footer:** slide counter `NN / NN` bottom right. **No brand line** (the owner removed
  "KA0S ADDONS · CURSEFORGE").
- **`title` layout:** hero capture large on the right; the kicker carries the client pill.
- **`callouts` layout:** the cropped window in the centre with a soft shadow; numbered cards on the
  right; each card has a leader line routed at right angles to a ringed marker on its target. Cards
  are ordered top-to-bottom by target y so leaders never cross.
- **`strip` layout:** a wide capture across the slide with four numbered cards along the bottom, no
  leaders (for in-world shots).
- **`skins` layout, the Fan (owner's pick):** one window captured in every skin, fanned as a hand of
  cards around a pivot below, the default skin flat and in front, the others alternating left/right
  at ~7° steps; a single row underneath names every skin with its two swatches and a `DEFAULT` pill on
  the default. Skin keys, labels, order and swatch colors come from the addon's **vendored**
  `libs/LibKa0s/SkinDefs.lua` and `SkinDefsOthers.lua` (as `skin_gallery.py` parses them),
  so a new skin needs no change here.
- A deck is **5 slides by default**: one `title`, three feature slides, one `skins` slide (last). The
  count follows the addon's complexity: a simple addon may need fewer feature slides, a large one more.

### Step `identify`

1. Read the addon's README, `docs/ARCHITECTURE.md`, its roster row (Clients, Launcher entries,
   Skin picker preview surface, test/sim mode) and its slash commands.
2. Draft the shot list and slide copy into `showcase.json`: one hero, the feature shots (major
   functionality only; settings only when they are the feature; as many as the addon's complexity
   needs around the default of three), and the skin surface, captured once per skin. The roster's
   *Skin picker preview* column names the surface (`test`, `unlock`, `window (...)`, `console (...)`).
   Where that surface is a window, use it. Where it is only a small HUD frame (`unlock`: AbsorbTracker,
   ConsumableMaster, KickCD, PanelMaster, PartyFrameEnhanced today), each skin capture shows the
   addon's **debug console** with the unlocked HUD element placed beside it, in one shot per skin, so
   the Fan has a real window to show (owner's ruling).
3. Stage every shot through the addon's **test or sim mode** where it has one, so captures show full,
   clean demo data and no personal data.
4. Create `media/screenshots/captures/`, add it to `.gitignore`, and, when `.pkgmeta` has no
   `media/screenshots` ignore line (repos that had no such folder before), add one, as the
   `packaging` section then requires; and print the capture checklist:
   numbered steps, each with the exact file name to save as, the setup commands, the skin, and what
   the shot must show; plus the two client settings to run first,
   `/console screenshotFormat png` and `/console screenshotQuality 10`.
5. The owner edits `showcase.json` freely; `identify` on an addon that already has one shows a diff
   of what it would change and asks before overwriting.

### Step `build_showcase`

1. **Match captures** in `media/screenshots/captures/` to shots by file name (owner's option B). Any
   shot without a matching name falls back to the unmatched files in modification-time order; the
   proposed mapping is shown and the owner confirms before anything is rendered. A missing shot stops
   the step and names it.
2. **Clean up:** crop each capture to its window (`crop: "auto"` uses edge detection in the spirit of
   `skin_gallery.py`; Claude views the result and may set an explicit box), save to
   `showcase/crops/<shot-id>.png`, and record `capture.commit` (`git rev-parse HEAD`) and date.
3. **Place callouts:** Claude views each crop and sets each `target` fraction on the exact element
   the card describes.
4. **Render** each slide with the HTML templates in headless Chromium at 1920×1080 → PNG, plus a JPEG
   (quality stepped down until ≤ 1.9 MB; ~0.25 MB is typical).
5. **GIF:** 960×540, each slide held ~2.8 s, 8-frame transitions rotating **wipe → iris → slide-over
   → wipe**, one shared palette (128 colors) quantized from the key slides, no dithering, loop
   forever. Crossfades and push transitions are **not** used: they change every pixel of every
   frame and measured 2.3–4.3 MB. If the result exceeds 1.9 MB, step down in this order: transition
   frames 8 → 6 → 4, colors 128 → 96, width 960 → 854. If a long deck is still over, the GIF keeps the
   title slide, the skins slide and as many feature slides, in deck order, as fit, and the report names
   the slides it left out (builder's call; every slide is still uploaded on its own).
6. **Social preview:** 1280×640 crop/re-layout of the title slide.
7. Show the owner every slide and the GIF (send the files) before `check`.

### Step `check` (dry run of `upload`)

Writes nothing to CurseForge. Shows: images to **delete** (only ids in `published.curseforge.images`;
on a first run, the gallery's current images other than the Logo, listed one by one), images to
**add** with titles and captions, the final gallery **order**, the README `## Screenshots` diff, and
the description diff (from `wow-update-curseforge-project`'s check).

### Step `upload`

1. Open `https://authors.curseforge.com/#/projects/<id>/media` in the browser (Claude drives it with
   the Playwright tools); if not logged in, ask the owner to log in in that window and wait.
2. Apply exactly what `check` showed, after the owner confirms the delete list:
   - **Delete** the listed images. Never the Logo; never an image not on the list.
   - **Add**: the GIF first, then slides `01…N` (JPEGs). Each image's title is its slide headline
     (both lines joined), its description the slide body (caption/alt text).
   - **Order** with *Reorder gallery*: Logo, GIF, slides in deck order. The GIF is starred as featured.
3. Read back every new image's `media.forgecdn.net` URL and id; write them to
   `published.curseforge` in `showcase.json`.
4. **README** (on the addon's current branch, committed with the `commit` argument; the description
   sync in step 5 reads `master`, so on a feature branch it waits until the owner merges and re-runs
   `wow-update-curseforge-project`): rewrite `## Screenshots`: the GIF first, then each slide as `**_<headline>_**` plus
   `![<headline>](<url>)` with alt text. Existing image+caption pairs in the section are replaced;
   any other lines (e.g. AuraMaster's *Watch on YouTube* link) are kept, in order, after the new block.
   Show the diff.
5. **Description:** run the description sync of `/dev-copilot:wow-update-curseforge-project`
   (`2026-12-10-update-curseforge-project-design.md`), which owns the README → CurseForge transform;
   it shows the diff and saves only on the owner's OK.
6. Remind the owner to set the GitHub social preview from `showcase/social-preview.png` (GitHub has
   no API for it).

### `all` scope

`all` means every roster addon **except LibKa0sSkinTester** (a developer showroom never published on
CurseForge), which runs only when named. `identify all` drafts a `showcase.json` and prints one combined checklist grouped by addon.
`build_showcase all` and `upload all` run addon by addon, in roster order, over one browser login,
and summarize per addon at the end. An addon that is not ready (no captures, no project id) is
skipped and named.

### Staleness check (in `bump-version`)

A new WoW `bump-version` step, informational and never a gate: when `media/screenshots/showcase.json`
exists, count commits since `capture.commit` that touched the addon's UI code (`core/`, `modules/`,
`settings/`, `ui/` and any `*.xml`, excluding `libs/` and `tests/`). Print
`Showcase: captured at <sha> (<date>), N UI commits since` with a nudge to re-run the showcase when
N > 0, and record the line in the release bundle's `ANALYSIS.md`.

### Runtime and tooling

- **Command spec:** `commands/wow-screenshot-showcase.md`.
- **Scripts:** `scripts/showcase/` — the renderer (templates, layout logic, crop, GIF fitting,
  SkinDefs parsing, README section rewrite, relative-link rewrite), invoked through a new
  `bin/ka0s-showcase` wrapper.
- **Venv:** `~/.claude/dev-copilot/showcase/venv/` with Pillow and Playwright, created by the wrapper
  on first use after telling the owner what it installs. Prefer reusing the Playwright Chromium
  already in `~/.cache/ms-playwright`; download one only if none launches.
- **Tests:** stdlib-only unit tests for everything that needs no browser (schema validation, capture
  matching, README section rewrite, link rewrite, leader ordering, SkinDefs parsing, size-fitting
  decision logic on fake sizes); render tests skip cleanly when the venv is absent.
- **Plugin bookkeeping:** version bump (minor), README/`CLAUDE.md` command count and description,
  `docs/ARCHITECTURE.md` module and documentation maps, command-spec test fixtures.

### Rollout

Pilot on one addon end to end (AuraMaster: project 1698345, the owner's example), then `all`. The
owner's captures and the CurseForge results are owner-verified; the command never marks its own
upload as smoke-passed.

## Left to the builder

- The exact HTML/CSS of the templates, ported from the mockup source beside this doc. The first deck the
  real renderer produces (the AuraMaster pilot) is an owner approval checkpoint before `all`.
- The edge-detection details of `crop: "auto"`.
- The CurseForge author-site click path (selectors, the star control, the reorder dialog); the spec
  states intent and verification, not selectors, since the site changes.
- Playwright and Pillow version pins, and the wrapper's bootstrap flow.
- Per-file naming of the uploaded JPEGs (CurseForge derives its CDN file name from it); a stable
  `<addon>-showcase-NN.jpg` pattern is suggested.
