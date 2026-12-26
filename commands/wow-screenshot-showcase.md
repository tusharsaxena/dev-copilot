---
description: Take a Ka0s addon from raw in-game captures to a published CurseForge gallery. identify drafts the shot list and slide copy into media/screenshots/showcase.json and prints the capture checklist; build matches the owner's captures, crops and QCs them, places the callouts and renders 1920x1080 slides, a skin Fan, the deck as an animated WebP and GIF (regular and hi-res) and a social preview, each slide JPEG under 1.9 MB and the uploaded WebP under 2,000,000 bytes; upload waits for the owner's check of the rendered deck (no-review skips it), prints exactly what it will change, then adds and titles the new images, checks CurseForge still serves the WebP animated, clears every other gallery item, puts the WebP below the README badges, rewrites the README Screenshots section, sets the GitHub social preview in the browser, merges the showcase branch into the default branch, pushes it and runs the CurseForge description sync (upload dry-run stops after the plan). Every step commits its files on the addon's showcase branch. The scope is the addon at the cwd, the addons you name, or all.
argument-hint: [identify | build | upload] [all | <Addon>...] [dry-run] [no-review]
allowed-tools: [Bash, Read, Write, Edit, AskUserQuestion, mcp__plugin_playwright_playwright__browser_navigate, mcp__plugin_playwright_playwright__browser_navigate_back, mcp__plugin_playwright_playwright__browser_snapshot, mcp__plugin_playwright_playwright__browser_take_screenshot, mcp__plugin_playwright_playwright__browser_click, mcp__plugin_playwright_playwright__browser_type, mcp__plugin_playwright_playwright__browser_fill_form, mcp__plugin_playwright_playwright__browser_select_option, mcp__plugin_playwright_playwright__browser_press_key, mcp__plugin_playwright_playwright__browser_hover, mcp__plugin_playwright_playwright__browser_drag, mcp__plugin_playwright_playwright__browser_file_upload, mcp__plugin_playwright_playwright__browser_evaluate, mcp__plugin_playwright_playwright__browser_wait_for, mcp__plugin_playwright_playwright__browser_handle_dialog, mcp__plugin_playwright_playwright__browser_tabs, mcp__plugin_playwright_playwright__browser_console_messages]
---

Turn a Ka0s addon's raw in-game captures into a branded showcase deck (a title slide, the main
features with numbered callouts, and a Fan of every skin), the deck as animated WebP and GIF files
and a GitHub social card; publish them to the addon's CurseForge gallery; and link them in the README, which then
becomes the CurseForge description. For one addon, several, or the whole roster, and again whenever
the UI changes. Design: `docs/superpowers/specs/2026-12-10-screenshot-showcase-design.md` in this
plugin; the approved look is the mockup source beside it (`2026-12-10-screenshot-showcase-mockup/`).
The animated files: `docs/superpowers/specs/2026-12-27-showcase-animations-design.md`.

The command never takes a screenshot: in-game capture is the owner's, and the command tells them what
to capture. Everything it writes in an addon lives under `media/screenshots/`, which `.pkgmeta`
ignores, so nothing ships in the addon's zip.

**Never, in any mode:**

- delete anything from a CurseForge gallery before the new WebP and slides are uploaded and titled
  and the WebP's CDN copy has passed its check (Step 6 step 3), or
  touch the project's own logo (set on the General tab by `wow-update-curseforge-project`, not a
  gallery item); the gallery itself belongs to this command (see `## Upload`);
- upload or publish a capture that shows a character name, guild, chat, whisper, friend list or any
  other personal data (stage shots through test or sim mode; when a capture still shows any, stop and
  ask for a new one);
- replace the live CurseForge description with anything but `describe`'s text from the merged README
  (the replacement itself needs no confirmation: show its diff in the report);
- write anything into this plugin repo, or slides anywhere but the addon's `media/screenshots/`;
- modify, re-save, rename, pre-crop or delete a raw capture in `media/screenshots/captures/raw/`
  during a run: the owner's captures are read-only to every step, and a wrong one goes back to the
  owner. Raw captures are removed only when a new showcase is started (`identify` step 3, the owner
  choosing a new capture set);
- tag or bump a version, or merge or push anything but the run's own showcase branch merged into
  the default branch, and that only at the end of `upload` (Step 9).

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`**: print exactly this and stop: "`/dev-copilot:wow-screenshot-showcase` is for the Ka0s WoW collection; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`**: continue. With no addon named, `kind` must be `addon`. From `Ka0sAddonsCommonTasks` or any other non-addon repo, the user names addons or passes `all`.

## Step 1 — Parse the arguments

`$ARGUMENTS` holds these words, in any order; matching ignores case:

- **Step:** `identify`, `build` or `upload`, each runnable alone. No step runs `identify` → `build` →
  `upload` in order, stopping wherever the owner's input is needed (captures to take, a mapping to
  confirm, the deck check before `upload`, a login); a rerun picks up at the first step whose output is missing. Two older words are
  still understood: `build_showcase` is `build`, and `check` is `upload dry-run`; say which you read.
- **Scope:** nothing (the addon at the cwd), `all` (every roster addon except `LibKa0sSkinTester`, a
  developer showroom never published on CurseForge, which runs only when named), or one or more addon
  names as the roster's Folder column writes them (`AuraMaster`, `KickCD`).
- **`dry-run`** (with `upload` only): print the upload plan (Step 5) and stop, changing nothing on
  CurseForge or in the addon.
- **`no-review`** (with `upload`, or with no step): skip the deck check (Step 6 step 0), for an owner
  who has already looked at the rendered slides. Say in the report that the check was skipped.
- `commit` is no longer a word: every step commits (Step 9). Accept it and say it is not needed.

Any other word: say which one and stop.

## Step 2 — Resolve the scope

Run `ka0s-showcase scope <scope words>` (if the bare name is not found,
`"${CLAUDE_PLUGIN_ROOT}/bin/ka0s-showcase"`; use the same fallback for every `ka0s-showcase` call
below). It prints JSON with `addons[]`: `name`, `folder`, `path`, `repoUrl`, `clients`, `skinPreview`,
`launcher` and `projectId`. On exit 2 print its `errors` and stop.

- An addon whose `path` does not exist is not checked out: skip it and name it in the report.
- An addon whose `projectId` is null has no `## X-Curse-Project-ID` in its TOC: `identify` and
  `build` still run; `upload` skips it and names it. Never guess an id.

The files, per addon (all under `media/screenshots/`):

| Path | What | In git |
|---|---|---|
| `showcase.json` | shot list, slide copy, capture stamp, upload record | yes |
| `captures/raw/` | the owner's raw captures, read-only to the command | yes |
| `captures/cleaned/<shot file stem>.<ext>`, `captures/cleaned/skin-<key>.<ext>` | working copies of the matched raw captures under their shot's name, which the command may rename, swap or fix before cropping | yes |
| `captures/crops/<shot-id>.png`, `captures/crops/<shot-id>--<slide-id>.png` (a later slide's own crop of the same shot), `captures/crops/skin-<key>.png` | cleaned crops, rebuilt from the captures on every run | yes |
| `captures/crops/qc/<crop>-edges.png` | the crop QC's zoomed edge sheets | yes |
| `showcase/<NN>-<slug>.png` and `.jpg` | rendered slides, 1920x1080; the JPEG is uploaded | yes |
| `showcase/showcase.webp` | the animated deck, 1920x1080 lossy (narrower only if it must be), under 2,000,000 bytes; **the only animation uploaded**: CurseForge featured image and README hero | yes |
| `showcase/showcase.gif` | the animated deck as a GIF, up to 1920 wide, under 2,000,000 bytes; not uploaded | yes |
| `showcase/showcase-hires.webp` | the animated deck, 1920x1080 lossless, no size limit; not uploaded | yes |
| `showcase/showcase-hires.gif` | the animated deck, 1920x1080, 256 colors per slide, no size limit; not uploaded | yes |
| `showcase/social-preview.png` | 1280x640 GitHub social card | yes |

Older files in `media/screenshots/` (hand-annotated shots, the `skins/vN/` galleries) are left alone.
A rerun overwrites `showcase/`; git keeps the history.

## Step 3 — `identify`

1. **Read the addon.** Its `README.md`, `docs/ARCHITECTURE.md`, its slash commands (the command
   table in the README or the code that registers them), its TOC `## Title` and `## Notes`, its logo
   in `media/logos/`, and its roster row from Step 2: `clients`, `skinPreview` (the skin surface) and
   `launcher` (a `Test mode` or `Sim mode` entry says how to stage demo data). Read the vendored skin
   list from `libs/LibKa0s/SkinDefs.lua` and `libs/LibKa0s/SkinDefsOthers.lua`: the skin keys, their
   labels and which is the default.
2. **Draft `showcase.json`** (schema version 1, as the design describes it):
   - `addon`: `name` is the TOC `## Title` minus the leading `Ka0s ` and minus WoW color codes
     (`|cAARRGGBB`, `|r`), so "Aura Master", "Pretty Chat"; `tagline` is one short line; `accent` is
     one `#rrggbb` taken from the logo's dominant color (view the logo). The owner may change any of it.
   - **The deck.** Five slides by default: one `title` slide first, three feature slides, one `skins`
     slide last. Size it to the addon: a simple addon may need one or two feature slides, a large one
     four or five. Feature slides cover **major functionality only**; a settings panel is a feature
     only when settings are the addon's core function (Pretty Chat).
   - **Layouts.** `title` (the hero capture, fitted to its box and centred, a small crop enlarged, so a hero may be cropped tight to a small HUD; its kicker carries the client pill, read from the
     roster at render time and never stored); `callouts` (a window with 1 to 5 numbered cards, each
     with a `title`, a short `text` and a `target`), **the layout of every feature slide**: every
     slide but the `title` slide and the `skins` slide explains its capture with numbered cards whose
     leaders end beside the specific elements they describe, in-world captures included, so a feature
     slide is never drafted as `strip` (cards along the bottom with no leaders, still rendered for an
     older file until `build` converts it); `skins` (last: **always the Fan**, every skin's capture fanned with the default
     flat in front and the legend below, no cards and no `style`, whatever the skin surface's shape:
     the renderer fits each card inside the approved card box, so a portrait or near-square surface
     gets narrower cards. `"style": "grid"`, the default skin large beside a grid of the others with
     0 to 4 numbered `callouts` cards (a `title` and `text`, no `target`), is drafted only when the
     owner asks for it). **No card is ever about staging:** never draft a callout on test mode, sim
     mode, a sample or placeholder strip or banner (the amber test strip, the cyan sim strip, a
     "SAMPLE:" line), a sim step panel or the demo data as such. They are how the shot was staged,
     not what the addon does, so every card points at the addon's own features, preferably in the
     capture's main content. Every other card
     needs a `target` `[x, y]` in [0, 1] of the **cropped** image; draft `[0.5, 0.5]` and set the real points in `build`. Each
     `headline` is two strings (the second takes the amber gradient), each `body` two or three lines.
     Use `crop: "auto"` unless the window edge will be hard to find.
   - **Shots.** One entry per capture the deck needs: `id`, `file` (the exact name the owner saves it
     as, `NN-<slug>.png`), `skin` (the skin it is captured in, the default skin unless the slide is
     about a skin), `setup` (the slash commands and clicks, in order) and `shows` (what must be in the
     frame).
   - **Skins.** `skins.surface` names what is captured once per skin, and `skins.shots` maps every
     skin key to its file, `skin-<key>.png`. The roster's *Skin picker preview* column decides the
     surface: `test` (the test-mode display), `window (...)` (that window), `console (...)` (the
     debug console as described). For **`unlock`** addons, whose only surface is a small HUD frame
     (AbsorbTracker, ConsumableMaster, KickCD, PanelMaster and PartyFrameEnhanced today), each skin
     capture shows the addon's **debug console with the unlocked HUD element placed beside it**, in one
     shot per skin, so the Fan has a real window to show. Skin captures name no slide, so their crop
     lives in `skins.crop`: omit it for `"auto"`, give one `[x, y, w, h]` for all nine captures, or
     a map of skin key to crop (a key it leaves out is `"auto"`).
   - **Staging.** Set every shot up through the addon's **test or sim mode** where it has one
     (`/<slash> test`, `/<slash> sim`, the launcher's Test mode or Sim mode entry), so the capture
     shows full, clean demo data and no personal data. Where the addon has neither, say in `setup`
     what to hide (chat frame, name plates, guild) before the capture.
3. **Existing file.** When `showcase.json` already exists, never overwrite it silently: build the new
   draft in the session scratchpad, show the owner a unified diff against the file, and ask
   (AskUserQuestion: replace, keep the current file, or merge named parts). The owner edits the file
   freely between runs; keep their edits unless they choose otherwise. A replaced shot list starts a
   new showcase: ask, in the same question, whether the old raw captures in `captures/raw/` and
   their crops go (a new capture set) or stay (the same captures, a new deck). Only that answer ever
   deletes a raw capture; git keeps the old set.
4. Write the file (LF, two-space indent) and run `ka0s-showcase validate <path>`. Exit 2: fix every
   error it names and validate again.
5. **Folders and ignore lines.** Create `media/screenshots/captures/raw/` (the owner's captures;
   `captures/crops/` beside it is the command's). The captures and crops are
   committed with the deck (the owner's ruling), so the folder is never git-ignored: remove a
   `media/screenshots/captures/` line (and the comment line written above it) that an older version
   of this command added to the addon's `.gitignore`. When `.pkgmeta` has no `media/screenshots`
   entry under `ignore:`, add `- media/screenshots` there, as the standard's `packaging` section
   requires once the folder exists, so none of it ships in the zip. Edit both files in place,
   keeping their style.
6. **Commit** the step's files (Step 9).
7. **Show the capture checklist: the last thing `identify` prints,** after the commit, every time
   the step ends: a new draft, a replaced or merged file, or the current file kept. It lists **every**
   capture the committed `showcase.json` names, not only the ones still missing, read from the file
   as committed (never from memory of the draft), and nothing comes after it but the report's
   one-line commit and branch. Print it as Markdown, in this order:
   - a heading, `## Capture checklist for <addon.name>`;
   - **Run once first:** `/console screenshotFormat png` and `/console screenshotQuality 10`;
   - **Before every shot:** the setup lines every shot shares (hiding names, a lock or test command
     common to all), written once here and left out of the shots below, and the skin the shots are
     taken in (the shots' `skin` label, from the vendored skin list) when every shot uses one skin;
   - the shots, numbered from 1 in deck order: the file name as bold code (`01-hero-bars.png`, in bold), then
     a colon and the shot's remaining `setup` in order as one sentence (a step that must not be
     taken, such as pressing Apply, in bold), then an indented *Shows:* line with `shows`. A capture
     already in `captures/raw/` under that stem (match ignores case and extension) says so on a
     third line: whether it stays (the owner kept the set) or is retaken (a new capture set). One
     the owner set aside in a folder under `raw/` (`raw/old/`) is named with that path, as one they
     may move back rather than retake;
   - **Skin shots**, one per skin: one line from `skins.surface` saying how to stage each one (select
     the skin and Apply, what must be on screen), and that each is taken **full-screen and
     uncropped**, in the order listed; then one **unnumbered** bullet per skin, in `skins.shots`
     order, with its file in code and its label from the vendored skin list in parentheses when the
     label is not the file's own word (`skin-contrast.png` (High Contrast));
   - **Where they go:** WoW saves screenshots in its `Screenshots` folder; drop each in
     `<path>/media/screenshots/captures/raw/` itself, not a folder under it. A shot's capture may
     keep WoW's name with its checklist number in front (`04-WoWScrnShot_121226_155116.png` is shot 4)
     or be renamed to its name above. Skin captures need no renaming: left with WoW's name and no
     number, they are matched to the skins in the order taken, so take them in the order listed;
   - **Then run:** `/dev-copilot:wow-screenshot-showcase build <Folder>`.

   With `all`, one such block per addon in roster order, each under its own heading.

## Step 4 — `build`

1. **Render venv.** Run `ka0s-showcase venv-status`. When `ready` is false, run
   `ka0s-showcase venv-ensure`: it changes nothing, exits 3 and prints `wouldDo` (create the venv at
   `~/.claude/dev-copilot/showcase/venv/`, pip-install pinned Pillow and Playwright, reuse the Chromium
   in `~/.cache/ms-playwright` or download one). Show the owner that list and ask; only on their OK run
   `ka0s-showcase venv-ensure --yes`. Never install anything system-wide and never use sudo. Declined:
   stop the step.
2. **Validate.** `ka0s-showcase validate <path>`; exit 2 stops the step with its errors.
3. **Match captures.** `ka0s-showcase match <path>` maps the files in `captures/raw/` to shots, in
   this order: by file stem, ignoring case and extension (`01-Hero.PNG` matches `01-hero.png`); then
   by **number prefix**, a file starting with the shot's checklist number (`04-WoWScrnShot_….png` and
   `4_x.png` are shot 4: the number its `file` starts with, else its place in the shot list); then,
   once every shot has its capture, the **unnumbered** files go to the skins in modification-time
   order, in `skins.shots` order (the checklist's skin lines are unnumbered); anything still unmatched
   takes the next spare file in modification-time order, the one guess. It prints `mapping` (shot id
   → file), `skins` (skin key → file), `matchedBy` (each shot or skin key → `name`, `number`,
   `skin-order` or `time-order`), `guessed` (the `time-order` pairs), `unused` and `errors`. Errors
   stop the step: two files sharing a stem or a number (keep one), or a shot with no capture (name it
   and the checklist step that makes it). Show the mapping with how each pair was made. When
   `guessed` is empty, go on: step 4 still looks at every capture, so a skin taken out of order is
   caught there as the wrong skin. When it is not, flag each guessed pair and ask the owner to
   confirm the mapping before anything is rendered. The raw file is never renamed to fix a pair: fix
   it in `captures/cleaned/` (step 5), or the owner renames their own file. Captures an older version left directly in `captures/` (image files,
   and folders other than `raw/` and `crops/`) are moved into `captures/raw/` first, byte for byte,
   and named in `movedToRaw`; that move is the only time the command touches a raw capture's path.
4. **Look at every capture** (Read the image). A capture that shows personal data, the wrong skin, or
   not what its `shows` asks for goes back to the owner by name; stop until it is replaced.
5. **Crop.** `ka0s-showcase crop <path>` first copies each matched raw capture into
   `captures/cleaned/` under its shot's name (the shot's `file` stem, or `skin-<key>`; the report's
   `cleanedCopied` names the copies made), then cuts each cleaned copy to its window into
   `captures/crops/`. `cleaned/` is the command's working copy: rename, swap or fix a file there
   before cropping (a wrong pair: copy the right raw capture onto the shot's cleaned name). A cleaned
   copy is kept across re-crops and replaced only when its raw capture's content changes (the owner took it
   again; `captures/cleaned/sources.json` records each raw file's hash), so such a fix lasts until then.
   `cleanedKept` names copies of an older showcase, with no record yet, that differ from their raw
   capture and were kept because git has both committed: if one is not a deliberate fix but a retaken
   capture, delete that cleaned copy and crop again.
   The copies are committed with the captures. A `showcase/crops/` folder left by an older build is
   removed and its crops rebuilt in the new place (`legacyCropsRemoved` names them). The step stamps
   `capture.commit` (`git rev-parse HEAD`) and `capture.date` in `showcase.json`. Its `crops` report
   gives each shot's box. Set a box that is wrong as an explicit `[x, y, w, h]` in source pixels: a
   slide's `crop` for a shot, `skins.crop` for a skin capture (one box for every skin, or a map of
   skin key to box, since skins with a thicker frame or no outline sit on different pixels). Each
   slide cuts its own crop: two slides may show one capture with different boxes (the hero on the
   window, a later slide on the tooltip beside it), and a later slide whose `crop` differs from the
   first slide's on that shot gets `captures/crops/<shot-id>--<slide-id>.png`, keyed
   `<shot-id>@<slide-id>` in the report and in `slideCrops` (slide id → crop). A
   full-screen capture with the player's UI around the window is where the auto box keeps the whole
   screen. Prefer an explicit box to editing a cleaned copy, and never edit a raw capture.
6. **Crop QC.** No crop goes into a slide until it passes. The `crop` report carries, per crop, a
   `qc` block (each side's verdict, `innerBorders`, the `sheet` path) and a run-wide `qcFlags` list:
   - `ok` / `image-border`: the side sits on the window's own edge, or on the capture's border;
   - `loose` N: the side keeps N px of what lies outside the window (the world, another window);
   - `clips` N: the side cuts N px off the window;
   - `no-edge`: the side runs through content or the world: the box is in the wrong place;
   - an inner border: a two-pixel line of the window's outline color inside the box, two windows
     side by side, so the box holds more than the one window its slide is about.

   Fix every flag: measure the edge from the pixels (never from a downscaled preview, where a
   one-pixel strip of world is invisible), set the box, and crop again until `qcFlags` is empty.
   Then view every edge sheet in `captures/crops/qc/` (three zoomed samples of each side, the
   outside on top, the box edge in red) and every crop at full size: the window's outline must sit
   directly under the red line on all four sides, and the crop must hold exactly the window or panel
   its slide names (a docked panel's slide holds that panel, not the window it docks to). A flag the
   sheets show to be wrong (a skin whose frame texture fools the step test) may stand only when the
   report says which flag and why.
7. **Place the callouts.** Every slide but the `title` and `skins` slides must point its cards at
   specific elements: a `strip` slide in the file (an older draft) is changed to `"layout":
   "callouts"`, keeping its cards and targets, and a feature slide without cards gets them drafted
   (1 to 5, each a `title`, `text` and `target`). A card in the file about staging (test mode, sim
   mode, a sample strip; see `identify` step 2) is replaced with one on a feature in the main
   content, or dropped when the slide has others. View each `callouts` slide's crop and set each card's `target`
   **beside** the element the card describes, never on it, as `[x, y]` fractions of the crop (a
   1000-px-wide crop with the element's right edge at x = 545 and a clear gap after it gives about
   0.553). The leader arrives from the right and ends in a small white dot, so put the dot in the
   empty space just right of the element (8 to 12 crop pixels clear of its last pixel), level with its
   vertical centre: on no text, icon or border, the element itself left fully readable. When nothing
   to the element's right is clear, use the gap just left of it or above it. Measure the element's
   edges on the full-size crop, not a preview. The renderer orders cards by target y, so the leaders
   never cross; still check that no two targets point at the same element. Validate again.
8. **Render.** `ka0s-showcase render <path>`. It re-crops, re-running the crop QC (a `qcFlags` entry in its report sends you back to step 6),
   keeping the capture stamp (only `crop` moves it, so a copy or target edit does not hide UI commits the captures never saw), draws a
   blurred backdrop from the hero capture, renders every slide to `showcase/<NN>-<slug>.png` at 1920x1080 with a JPEG beside it
   (quality stepped down from 92 until it fits 1.9 MB), makes `social-preview.png` (re-saved with a
   256-color palette when over GitHub's 1 MB limit; a warning names it when still over), and builds
   the four animations. Each holds a slide 2.8 s, loops forever and changes slides with a hard cut:
   - `showcase.webp` and `showcase.gif`, the regular pair, each strictly under 2,000,000 bytes. The
     WebP is 1920 wide at the highest quality from 100 down to 75 that fits; if none does, it gets
     narrower at quality 75, not below 1280. The GIF is searched over widths from 1920 down to 960
     and 256, 192 or 128 colors per slide, and of those that fit the one closest to the original
     slides is kept.
   - When either still does not fit, feature slides are left out from the end of the deck, the same
     ones from both regular files; the title and skins slides stay. When nothing fits, the step fails
     and neither regular file is written.
   - `showcase-hires.webp` (lossless) and `showcase-hires.gif` (256 colors per slide), 1920x1080,
     every slide, no size limit.

   Its report lists every file with bytes and size, `warnings`, the `animations` (each with its
   dimensions, frames and settings), the `omitted` slides and `errors`. Errors stop the step. To redo
   only the four animations or the card, run `ka0s-showcase anim <path>` or
   `ka0s-showcase social <path>`.
9. **Show the owner every slide and `showcase.webp`**: view each PNG yourself first (a callout on the wrong
   element, a dot sitting on the content it points at instead of beside it, crossed leaders or clipped
   text means fix the target or copy and render again), then send the files to the owner with SendUserFile when it is available, else list their
   paths. Name any slide the regular animations left out (each is still uploaded on its own). The owner may edit the
   copy or targets; render again after each change.
10. **First deck checkpoint.** The first deck the renderer produces for AuraMaster is the owner's
   approval checkpoint for the look: until they approve it, `build all` builds AuraMaster alone
   and stops. Every later deck still passes the owner's deck check before it is uploaded (Step 6
   step 0).
11. **Commit** the step's files (Step 9).

## Step 5 — The upload plan

The first half of `upload`, and all of `upload dry-run`: it reads, and writes nothing to CurseForge
or the addon.

1. **Ready?** Every slide's JPEG, `showcase.webp` and `social-preview.png` exist, `showcase.json`
   validates, and `ka0s-showcase anim-check <path>/media/screenshots/showcase/showcase.webp` exits 0
   (it is animated and under 2,000,000 bytes). It runs here, before the browser opens. Exit 3 means
   the render venv is missing: set it up as Step 4 step 1 says and run the check again. Any other
   failure: show its `errors`, say "run `build` first" and stop for this addon. When
   `capture.commit` is not the addon's `HEAD`, say how many commits behind it is
   (`git rev-list --count <commit>..HEAD`); it is informational.
2. **Log in** as Step 6 step 1 says, and open
   `https://authors.curseforge.com/#/projects/<projectId>/media`. Read the gallery (`browser_snapshot`,
   then `browser_evaluate` for exact values): each item's id, title, file name, URL and featured
   state (a featured item's star is filled), including any item titled Logo and any YouTube video.
   Record every item's id: these are the **old ids**, the only way to tell what was there before
   this upload from what it adds, since every upload reuses the same file names. Reading changes
   nothing.
3. **Delete list.** The command owns the gallery: it holds the showcase and nothing else. Every item
   there now (old screenshots, a gallery image titled Logo, a YouTube video, and the images an earlier
   `upload` recorded in `published.curseforge.images`) is deleted once the new set is uploaded, titled
   and checked. The delete list is exactly the old ids; list each with its id, title and URL. The
   project's own logo is not a gallery item and is never touched.
4. **Add list,** in upload order: `showcase.webp` first, then slides `01…N` (JPEGs). **Every** image gets a
   title and a description: the WebP's title is `<name>: <tagline>` and its description one sentence
   naming what the deck covers; a slide's title is its headline (both lines joined with a space) and
   its description its body (the caption and alt text), each within the site's limits (title 128,
   description 256 characters). Each upload copies the file under a stable name,
   `<folder lowercased>-showcase.webp` and `<folder lowercased>-showcase-NN.jpg`, since CurseForge names
   its CDN file after it, into `<cwd>/.playwright-mcp/showcase-<folder>/`: the browser's file upload
   reads only from the working folder, not the scratchpad. Delete that folder after the upload.
5. **Final order:** WebP, slides in deck order; the WebP starred as featured.
6. **README diff.** Build what the upload would write, with placeholder URLs: the WebP on its own line
   directly below the badges, and the slides as the `## Screenshots` block. Show both against the
   current README (Step 6 step 5 says what is replaced and what is kept).
7. **Description diff.** Run `wow-update-curseforge-project`'s check for the description alone:
   `ka0s-showcase describe <path>` and the description row of `ka0s-showcase cf-diff` against the live
   text, as that command's `## Description sync` steps 1 to 3 do. The published description
   follows the README on the default branch, which `upload` merges into before it syncs (Step 9).

Print one block per addon: Delete, Add, Order, README diff, Description diff.

## Step 6 — `upload`

First run Step 5 step 1 (**Ready?**) for the addon, with or without `no-review`: the deck is not
shown and no browser opens for it until that check passes.

0. **Deck check (a pause for the owner).** Nothing is uploaded until the owner has looked at the
   rendered deck and approved it, unless `no-review` was passed. Send every slide PNG and `showcase.webp`
   with SendUserFile (else list their paths), then ask with AskUserQuestion: *Upload this deck for
   <Folder>?*, with **Upload it** and **Stop, I want changes**. The pause applies whether `upload`
   follows `build` in the same run or runs on its own, and with `all` it is asked per addon. Stop, or
   no answer: the addon is not uploaded; its build commit stays on the showcase branch, nothing is
   merged or pushed, and the report says the deck waits for the owner's changes and a rerun of
   `build` then `upload`. `dry-run` changes nothing, so it does not pause.
1. **Log in.** Navigate to `https://authors.curseforge.com/#/projects/<projectId>/media` with
   `browser_navigate`, then `browser_snapshot`. Logged out (a sign-in page or a login button): tell the
   owner "Please log in to CurseForge in the browser window I opened, then tell me when you are done",
   wait for their answer and snapshot again. Never type credentials, never ask for them, and never try
   another login route. An access error or another project's name: skip the addon and name it. With
   `all`, one login serves the run.
2. **Print the plan** (Step 5): one block per addon, Delete, Add, Order, README diff, Description
   diff. With `dry-run`, stop here. Otherwise go straight on: the delete list needs no confirmation,
   since the gallery is this command's to keep current.
3. **Apply exactly what the plan showed, in this order:**
   - **Add** `showcase.webp`, then the slide JPEGs (*Add media* → *Upload or Drag Image*, then
     `browser_file_upload` with the working-folder copies; several files may go in one chooser).
     Then wait until every file's upload shows as finished, or as failed, before you reload or leave
     the page: a reload during an upload can cancel it or read too few ids. Never upload a file again,
     whatever happens below.
   - **Tell new from old by id.** Reload the page and read every item's id again. The **new ids** are the
     ids in the gallery now that are not among the old ids of Step 5, read in this run before anything
     was added. Never tell them apart by file name, title or position: an earlier showcase, or the
     leftovers of a failed run, carry the same file names. There must be one new id for each file
     uploaded. With fewer, wait and re-read, a few times over about a minute; if there are still fewer
     new ids than files uploaded, **stop before Delete** (below). More new ids than files uploaded stops
     at once: **stop before Delete**, without re-reading. Either way, tell the owner both numbers and
     the ids. Match files to CDN file names among the new ids only, once the count is right, and use
     those ids for every step below: titles, the CDN check, order, star, record and README.
   - **Title** each new id. The site titles each upload with a generated `image-attachment_<uuid>`
     name, so open the editor of each (hover its card, then its pencil), fill **Title** and
     **Description**, press *Apply* and close the editor.
   - **Check the CDN copy** of the WebP, before anything is deleted. Reload the page and read the
     full-size `media.forgecdn.net` URL (not a thumbnail) of the new id that is the WebP. Download it
     with
     `curl -fsSL -o <download> <url>`, where `<download>` is
     `<scratchpad>/showcase-<folder>/cdn/showcase.webp` (make the folder; remove an earlier download
     first), then run
     `ka0s-showcase anim-check <download> --like <path>/media/screenshots/showcase/showcase.webp`.
     Exit 0 means what CurseForge serves is animated and matches the repo file in format, dimensions
     and total time: go on.
     A download that errors: wait and download again, a few times over about a minute; if it still errors,
     **stop before Delete**. A file that downloads but fails `anim-check` stops at once: **stop before
     Delete**.
     **Stop before Delete** (a CDN download that still errors, a copy that fails `anim-check`, or a
     wrong number of new ids) ends this addon here: delete nothing, do not reorder or star, and skip
     steps 4 to 9 below (the README stays unchanged; nothing is recorded, committed, merged or pushed;
     the build commit stays on the showcase branch). Delete the `.playwright-mcp/showcase-<folder>`
     folder. Tell the owner plainly: why it stopped (for the CDN check, what CurseForge served: the URL
     and the check's `errors`, format, size, frames, total time and bytes, or the download error); that
     the old gallery is whole and the README is unchanged; and that **the new images that did upload are
     still in the gallery** beside the old ones (the next `upload` that passes deletes them with the
     rest). With `all`, go on with the next addon.
   - **Delete** every item on the delete list, one at a time (hover the card, then its trash button,
     then *OK* in the site's dialog). Delete exactly the old ids, finding each card by its id, and no
     other item. Only after every new image is uploaded and titled and the CDN check has passed.
   - **Order** through *Reorder gallery*: the new ids, WebP first, slides in deck order. Save the order
     (skip when the gallery already reads in that order).
   - **Star** the new WebP id as the featured image.
   - Reload the page and read the gallery back: the order, the featured star, and each new id's
     `media.forgecdn.net` URL, title and description. An image with a generated or empty title or an
     empty description is fixed now; an order or star that did not stick is reported as such with what
     the site shows; never retry blindly. **One read is not proof:** CurseForge's servers cache the
     gallery separately, so for some minutes after a write a reload can list a deleted item again or
     show an old title, order or star. When a read is not what was written, read again on fresh loads
     (`about:blank`, then the Media tab), several times over a few minutes, and never repeat a write on
     a single read. A read that shows everything as written settles it; an item wrong in every read
     did not stick.
4. **Record.** Write `published.curseforge` into `showcase.json` with Edit: `projectId`, `date`
   (today), and `images` (one entry per new id: `id`, `file` (the repo file name, such as
   `02-spell-categories.jpg` or `showcase.webp`), `title`, `url`). Replace the previous list whole: it
   records what this run published; the delete list always comes from the gallery itself (Step 5).
   Validate again.
5. **README,** written only after the upload, from the CDN URLs of the new ids read back in step 3. Write the
   slides to `<scratchpad>/showcase-<folder>/readme-items.json`, a JSON list of `{caption, url, alt}`, one per
   slide in deck order with its headline as `caption` and `alt` and its CDN `url`. Run
   `ka0s-showcase readme-screenshots <path> <items.json> --hero <WebP url> --hero-alt "<name>: <tagline>"`.
   It puts the WebP on its own line directly below the badges at the top of the README (replacing the
   WebP or GIF hero already there), so it is the first thing a visitor sees on GitHub and on CurseForge, and rewrites
   `## Screenshots` on the addon's current branch: `**_<caption>_**` above `![<alt>](<url>)` for each
   slide; the section's old image and caption pairs are replaced and every other line (AuraMaster's
   *Watch on YouTube* link, say) is kept, in order, after the new block; a README with no section gets
   one before its first `## ` heading. These two are the only README parts this command writes; the rest
   of the README's shape is `/dev-copilot:wow-readme`'s, which checks that the hero line and
   `## Screenshots` sit where the standard puts them.
   Show the diff (`git -C <path> diff README.md`).
6. **Social preview.** Set the repo's GitHub social preview from
   `media/screenshots/showcase/social-preview.png` in the browser, since GitHub has no API for it:
   - Copy the card to `<cwd>/.playwright-mcp/social-<folder>/<folder lowercased>-social-preview.png`
     (the browser's file upload reads only from the working folder).
   - Navigate to `https://github.com/<owner>/<repo>/settings` (from the roster's `repoUrl`). A 404 or a
     sign-in page means the browser is not signed in to GitHub: open
     `https://github.com/login?return_to=/<owner>/<repo>/settings` and tell the owner "Please sign in
     to GitHub in the browser window I opened, then tell me when you are done"; wait for their
     answer. Never type credentials, never ask for them, never try another route. The browser keeps
     the session, so this is a one-time sign-in. With `all`, one sign-in serves the run.
   - Set the file on the Social preview section's file input (`#repo-image-file-input`, with
     `page.setInputFiles` or `browser_file_upload`); GitHub saves on upload, with no button to press.
   - **Read it back:** reload the settings page, take its `og:image` (a custom preview is served from
     `repository-images.githubusercontent.com`), download it into the scratchpad and compare it with
     the card (same size, mean pixel difference 0, or near 0 if GitHub re-encoded it). Equal: report
     `set`. Not equal or still GitHub's generated card: report it as **did not stick** with what the
     page shows, and do not retry blindly.
   - Delete the `social-<folder>` folder afterwards.
7. **Commit** this step's files (`showcase.json` with its `published` record, and `README.md`)
   (Step 9).
8. **Finish: merge, push, delete the branch** (Step 9), the run's last git step: merge the showcase
   branch into the default branch, push the default branch, then delete the showcase branch.
9. **Description.** CurseForge's description is published from the default branch as pushed
   (`describe` refuses a dirty README), so it is the one thing that follows the finish: run the
   `## Description sync` of
   `/dev-copilot:wow-update-curseforge-project`. It prints the diff and saves without asking (the
   owner's standing approval), then reads the text back. When Step 9 could not merge or push (the
   steps ran on a branch that is not the run's showcase branch, the merge conflicted, or the push
   was refused), say that the description waits until the README is merged and pushed, and that the
   owner then runs
   `/dev-copilot:wow-update-curseforge-project apply <Folder>`.

## Step 7 — `all`

`identify all` drafts a `showcase.json` for every addon in scope and ends with the capture checklist
(`identify` step 7), one block per addon in roster order. `build all` and `upload all` run addon by addon in roster order, over one browser login, with each confirmation asked per addon (never once for
the run). An addon that is not ready (not checked out, no `showcase.json`, missing captures, no project
id, a failing render) is skipped and named, and the run goes on with the next.

## Step 8 — Report

End with, per addon:

- the step's outcome: the capture checklist in full (`identify` step 7), the files rendered with their sizes (and any slide left
  out of the regular animations), the upload plan, or the upload results (deleted, added, the CDN
  check, ordered, starred, the GitHub social preview set, and anything that did not stick);
- every addon file written or edited (`showcase.json`, `.gitignore`, `.pkgmeta`, `captures/`, the
  `showcase/` files, `README.md`), the commit that holds them and its branch, and after `upload`
  the merge commit on the default branch and the pushed head (or why the push did not happen);
- what the owner still owes: captures to take, a mapping or deck to approve, a branch to merge or
  push when Step 9 could not, a stop before Delete, a GitHub sign-in or a social preview that did not stick; and every
  addon skipped, with its reason.

The command never marks its own upload or deck as smoke-passed; the owner checks the CurseForge page.

## Step 9 — Commit, merge and push

Every step commits its own files in each addon's repo; nothing the command writes is left uncommitted.

- **Branch.** The steps of one showcase run share a branch, `feat/<YYYY-MM-DD>-showcase` (the date
  the run's first step created it). A step that finds the addon on its default branch creates that
  branch from it first and works there; a step that finds a `feat/*-showcase` branch checked out
  continues on it. On any other branch (the owner's own work), commit there, say so, and do not
  merge it.
- **Commit** by explicit path, only the files this step touched: `git add media/screenshots/showcase.json
  media/screenshots/showcase media/screenshots/captures .gitignore .pkgmeta README.md` (the raw
  captures, the crops and their QC sheets are committed with the deck, and so are files the owner
  removed under `media/screenshots/`). One commit per addon and step, subject `Showcase: shot list and
  capture checklist` (`identify`), `Showcase: render the deck` (`build`) or `Showcase: publish to
  CurseForge` (`upload`), with the session's attribution trailers. Never commit anything else in the
  addon; a step that changed nothing commits nothing. Text files the command writes land LF while the
  addon pins CRLF: after the commit, remove and check out each new text file again so the working
  tree matches.
- **Finish: merge, push, delete the branch.** The flow's final git step, run once, after `upload`
  has committed (Step 6 step 8), in this order and needing no confirmation (the owner's standing
  request); `identify` and `build` never merge, push or delete a branch:
  1. **Merge:** switch to the default branch and `git merge --no-ff feat/<date>-showcase` with the
     subject `Merge feat/<date>-showcase: showcase deck <YYYY-MM-DD>` and the session's attribution
     trailers. A conflict stops the finish (`git merge --abort`, still on the showcase branch's
     commits) and is reported; nothing is pushed or deleted, and the description sync waits. When the
     steps committed straight on the default branch there is nothing to merge.
  2. **Push** the default branch (`git push origin <default branch>`), so GitHub holds the README and
     the files the description links to before the description sync runs. Never force-push; a
     refused push (the remote moved on) stops the finish and is reported with git's message: the
     branch is kept, and the description sync waits.
  3. **Delete the branch** once the push has landed: `git branch -d feat/<date>-showcase` (and its
     remote copy, `git push origin --delete feat/<date>-showcase`, should one exist; the command
     itself never pushes the showcase branch).
- **Never tag, never bump a version.**
