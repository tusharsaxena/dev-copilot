---
description: Make a Ka0s addon's CurseForge project settings match its repo. Reads the default branch as merged (the README's H1 as the project name, TOC Notes and X-License, the README as the description with absolute links, the roster's repository URL, and the CurseForge-only settings in docs/curseforge.json), reads the live project on authors.curseforge.com through the browser, and shows a per-field diff. check writes nothing to CurseForge; apply changes exactly what check showed, tab by tab, after you confirm, and reads each tab back. Seeds docs/curseforge.json from the live project when it is missing. Never changes the slug (it checks the ka0s-<name> form and puts it back if the site rewrites it), Members or Files. The scope is the addon at the cwd, the addons you name, or all. Commits only with commit.
argument-hint: [check | apply] [all | <Addon>...] [--logo] [commit]
allowed-tools: [Bash, Read, Write, Edit, AskUserQuestion, mcp__plugin_playwright_playwright__browser_navigate, mcp__plugin_playwright_playwright__browser_navigate_back, mcp__plugin_playwright_playwright__browser_snapshot, mcp__plugin_playwright_playwright__browser_take_screenshot, mcp__plugin_playwright_playwright__browser_click, mcp__plugin_playwright_playwright__browser_type, mcp__plugin_playwright_playwright__browser_fill_form, mcp__plugin_playwright_playwright__browser_select_option, mcp__plugin_playwright_playwright__browser_press_key, mcp__plugin_playwright_playwright__browser_hover, mcp__plugin_playwright_playwright__browser_file_upload, mcp__plugin_playwright_playwright__browser_evaluate, mcp__plugin_playwright_playwright__browser_wait_for, mcp__plugin_playwright_playwright__browser_handle_dialog, mcp__plugin_playwright_playwright__browser_tabs, mcp__plugin_playwright_playwright__browser_console_messages]
---

Make a Ka0s addon's CurseForge project settings match its repo: name, summary, description, logo,
categories, license, source, relations and the rest, for one addon, several, or the whole roster.

**The repo's default branch, as merged, is the source of truth.** Every repo value is read with
`git show <default branch>:<path>`, never from the working tree or a feature branch. Run this once
everything is merged and pushed. In a release, its `apply` is the step that
clears `releasing-§2.B14`: it runs after `/dev-copilot:bump-version`, once the bump commit is merged to
the default branch and pushed, so the description it writes is the release README with the bump's
Version History row (`releasing-§4`, owner ruling of 2026-12-26). The pre-release check reports B14
`owed` until then, and is re-run after this command to clear it. Design:
`docs/superpowers/specs/2026-12-10-update-curseforge-project-design.md` in this plugin.

No author API exists for these fields (the Core API key is read-only and the packager's upload token
covers files only), so the browser on `authors.curseforge.com` is the only route. Claude drives it with
the Playwright browser tools, in a window the owner has logged into. `/dev-copilot:wow-screenshot-showcase`
shares this browser session and runs this command's `## Description sync` after it rewrites a README.

**Never, in any mode:**

- change the **Slug** field (it is the project URL; changing it breaks every link to the page), even
  when it sits beside a field being edited, and even when the site's form rewrites it from a new project
  name (Step 6 puts it back before Save);
- open the **Members** or **Files** tabs to change anything (files and releases are the packager's job);
- save a field the owner did not see in the diff, or save a half-filled form;
- write a CurseForge field from a missing or empty repo value (missing means **unmanaged**, never
  "clear it");
- create a project.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`**: print exactly this and stop: "`/dev-copilot:wow-update-curseforge-project` is for the Ka0s WoW collection; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`**: continue. With no addon named, `kind` must be `addon`. From `Ka0sAddonsCommonTasks` or any other non-addon repo, the user names addons or passes `all`.

## Step 1 — Parse the arguments

`$ARGUMENTS` holds these words, in any order; matching ignores case:

- **Mode:** `check` (diff, write nothing to CurseForge) or `apply` (run `check`, confirm, change).
  No mode runs `check`, then offers `apply` for the same scope.
- **Scope:** nothing (the addon at the cwd), `all` (every roster addon except `LibKa0sSkinTester`,
  which is never published), or one or more addon names as the roster's Folder column writes them
  (`AuraMaster`, `KickCD`).
- **`--logo`:** with `apply`, upload the repo logo even when its sha256 matches the recorded one.
- **`commit`:** commit the repo files this run writes (Step 9). Without it, leave them uncommitted and
  list them.

Any other word: say which one and stop.

## Step 2 — Resolve the scope and read the sources

Run `ka0s-showcase scope <scope words>` (if the bare name is not found,
`"${CLAUDE_PLUGIN_ROOT}/bin/ka0s-showcase"`). It prints JSON with `addons[]`: `name`, `folder`,
`path`, `repoUrl`, `projectId`. On exit 2 print its `errors` and stop.

- An addon whose `projectId` is null has no `## X-Curse-Project-ID` in its TOC: skip it, and name it in
  the final report. Never guess an id.
- An addon whose `path` does not exist is not checked out: skip it and name it.

Then, per addon, run `ka0s-showcase cf-desired <path>`. It prints `desired` (the fields the default
branch asks for) and `dirty` (any of `README.md`, the TOC or `docs/curseforge.json` with uncommitted
changes). **If `dirty` is not empty, refuse this addon** and say which files: "README.md has
uncommitted changes; commit and merge them to master first, CurseForge is published from master." A
dirty working tree means the owner is mid-change, and publishing master would silently drop it. With
`all`, report the refusal and go on with the next addon.

What `desired` holds, and where each value comes from:

| CurseForge field | Key | Source |
|---|---|---|
| Project name | `name` | the README's H1, the title at its top, verbatim (e.g. "Loot History (Retail and Forever)", standard `documentation`: `# <Name> (<Clients>)`); the first ATX `# ` line outside fenced code; refused when the README has none, or over 128 characters |
| Slug | `slug` | **compared, never written**: the Ka0s form, `ka0s-` plus the TOC `## Title` without its color codes and its `Ka0s ` prefix, kebab-cased, a joined word split where its case turns (e.g. "Ka0s Loot History" to `ka0s-loot-history`, "Ka0s TradeCraft" to `ka0s-trade-craft`). A live slug off that form shows as `refused` for the owner to change by hand, if they want the URL moved |
| Summary | `summary` | TOC `## Notes`; refused over 256 characters |
| Description | `description` | `README.md` with relative links made absolute (see `## Description sync`) |
| License | `license` | TOC `## X-License` |
| Repository URL, GitHub social link | `sourceUrl`, `githubLink` | the roster's Repository column |
| Logo | `logo` | `media/logos/<folder lowercased>.logo.png`, compared by sha256 against `logo.sha256` in `docs/curseforge.json` |
| Categories, flags, wiki, donation, other socials, relations | `mainCategory`, `additionalCategories`, `allowComments`, `unlisted`, `projectPages`, `thirdPartyDistribution`, `automaticPackaging`, `wiki`, `donation`, `socials`, `relations` | `docs/curseforge.json` on the default branch |

A key `desired` leaves out is unmanaged. Values that must not be written are under `desired.refused`
with the reason; they show in the diff as `refused: <reason>` and are never written.

## Step 3 — Browser login check

Navigate to `https://authors.curseforge.com/#/projects/<projectId>/general` with
`browser_navigate`, then take a `browser_snapshot`.

- **Logged in:** the General form shows the project's name field. Continue.
- **Logged out** (a sign-in page or a login button): tell the owner "Please log in to CurseForge in the
  browser window I opened, then tell me when you are done." Wait for their answer, then snapshot again.
  Never type credentials, never ask for them, and never try another login route.
- **Not the owner's project** (an access error, or a different project's name): skip the addon and
  name it.

With `all`, this login serves every addon in the run.

## Step 4 — Read the live project

Read each tab in turn and collect one flat JSON object in the session scratchpad,
`<scratchpad>/cf-<folder>/live.json` (never inside the repo). Use `browser_snapshot` to find the
controls and `browser_evaluate` to read values exactly (input values, the selected option, checkbox
states, the Markdown text). A field you could not read is **left out** of `live.json`, never guessed:
`cf-diff` marks a managed field whose key is left out `unread`, and `apply` never writes an `unread`
field, since its live value was never seen.

| Tab (URL `#/projects/<id>/<tab>`) | Keys |
|---|---|
| General | `name`, `slug` (the Slug input's value, read to compare and to restore, never to write), `summary`, `mainCategory`, `additionalCategories` (a list), `allowComments`, `unlisted`, `projectPages`, `wiki`, `donation`, `socials` (a list of `{type, url}`, the GitHub link included), `categoryList` (every category the dropdown offers, top-level and `Parent > Child`; about 75 entries) |
| License | `license` (the selected license's name), `thirdPartyDistribution` |
| Source | `sourceUrl`, `automaticPackaging` |
| Default Relations | `relations` (a list of `{project, type}`, with the relation type as the dialog names it) |
| Description | `description`: switch the editor to **Markdown mode** first and read the Markdown text whole |

Write `live.json` with the Write tool. Each tab has its own Save and nothing persists until Save, so
reading never changes anything; leave a tab without saving.

### Seeding `docs/curseforge.json`

When the addon has no `docs/curseforge.json` on its default branch and none in the working tree, seed
it now, so the first `apply` changes only the TOC- and README-sourced fields:

1. Run `ka0s-showcase cf-seed <path> <live.json>`. It prints the seeded file (`curseforge`: the live
   categories, flags, wiki, donation, non-GitHub socials and relations, and `logo.sha256` set to the
   **repo** logo's hash, so a first run uploads no logo), `suggestedRelations` (TOC `## Dependencies`
   and `## OptionalDeps` minus every library vendored under `libs/`) and `errors` (a category that is
   not in `categoryList`, say).
2. Show the seeded file to the owner. Ask them, through AskUserQuestion, to confirm the categories, and
   to confirm each suggested relation and its type one at a time (the types are those the Default
   Relations dialog offers, such as Required Dependency and Optional Dependency). Never add a relation
   the owner did not accept.
3. Run `ka0s-showcase cf-seed <path> <live.json> --write`. It writes `docs/curseforge.json` (LF, two-space
   indent) and refuses when the file already exists or the seed has errors. Then add the accepted
   relations and any category correction with Edit.
4. Register the file in the addon's documentation map (`docs/ARCHITECTURE.md` → `## Documentation map`,
   the table for living reference files), one row: `docs/curseforge.json` — the CurseForge-only project
   settings `/dev-copilot:wow-update-curseforge-project` manages; absent keys are unmanaged. `docs/` is
   already in every addon's `.pkgmeta` ignore list, so the file never ships.

Until the seeded file is committed and merged, `cf-desired` reads none of it (it reads the default
branch), so this run treats those fields as unmanaged. Say so in the report.

When the file exists, read it and check it against the live `categoryList`; a category that is not
offered shows as `refused` in the diff.

## Description sync

The description is a copy-paste of the README: every section kept, Version History and badges
included, with each relative link made absolute
(`https://github.com/<owner>/<repo>/blob/<branch>/<path>` for links,
`https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>` for images), pure `#anchor` links and
absolute URLs untouched. This section is the one procedure for it; the showcase's `upload` runs it as
written, except that it does not ask in step 4 (the owner's standing approval, 2026-12-11).

The README's shape is `/dev-copilot:wow-readme`'s, the one home for the README rules; this command
publishes the README as merged and never edits it.

1. Run `ka0s-showcase describe <path>`. Exit 4 means `README.md` or the TOC has uncommitted changes:
   print the `dirty` list and stop for this addon. Otherwise it prints `branch`, `repo` and
   `description`, the text to publish, already transformed. Never edit the text by hand.
2. Open `#/projects/<id>/description`, switch the editor to **Markdown mode** (the site remembers the
   mode, so it may already be on) and read the current text (or take it from `live.json`). The
   Markdown editor is a TipTap ProseMirror holding one paragraph per line, an empty paragraph for a
   blank line: read it with `browser_evaluate` as `el.editor.getText({blockSeparator: '\n'})` on the
   visible `.tiptap.ProseMirror`, never with `innerText`, which doubles the blank lines.
3. Compare the words and link targets, not the Markdown: the `description` row of `cf-diff` does this
   and carries a word `diff` (`-` live, `+` repo, a few words of context per change). CurseForge
   rewrites a saved description (joined lines, `-` bullets, `*x*` for `_x_`, HTML inside table cells,
   `%2F` decoded, an ellipsis for `...`, a trailing `/` on some links, a URL repeated when it is its
   own link text, no fence language), and none of that is a change. Equal: report `same` and stop.
4. Show the owner the word diff and ask to replace the description. Declined: stop. Run from the
   showcase's `upload`, print the diff and go on without asking.
5. Replace the **whole** Markdown text with `description`: put the text into the Markdown editor's input
   in one fill (`browser_fill_form` or `browser_type` on the Markdown text area, or a
   `browser_evaluate` that sets its value and fires the editor's input event), never by typing it key
   by key. On the TipTap editor that is `el.editor.commands.setContent(doc, true)` with one paragraph
   per line of `description`; when `description` is byte-identical to the README at the merged commit
   (no relative links to rewrite), the page may `fetch` it from
   `raw.githubusercontent.com/<owner>/<repo>/<commit>/README.md` instead of carrying the text inline,
   after checking its sha256 against `describe`'s. Read it back with `getText` and check it equals
   `description`. Setting the content from code does not mark the form as changed, and Save then sends
   nothing: put the cursor at the end of the text, type a space, then Backspace with real key presses
   (`browser_press_key`), and check `getText` still equals `description`.
6. Save, and wait for the `PUT` to `/_api/projects/<id>/save` to answer 200; no such request means
   nothing was saved. Then open `about:blank` and the tab again (a plain reload can show a local
   draft), switch to Markdown mode and read the text back. Equal to `description`
   by the step 3 comparison: report `updated`. Not equal: report the field as **did not stick** with
   the word diff, and do not retry blindly.

## Step 5 — `check`

Run `ka0s-showcase cf-diff <path> <live.json>`. It prints `rows`: one per field, in tab order, with
`field`, `live`, `repo` and `action`, which is one of:

- `same`: nothing to do. The license compares without case and without a trailing "License" (the
  site's "MIT License" is the TOC's `MIT`), and relation project names without surrounding spaces.
- `update`: `apply` will set the repo value.
- `unmanaged`: the repo does not manage this field (no source, or a key absent from
  `docs/curseforge.json`); never written.
- `unread`: the repo manages this field but `live.json` left it out (Step 4 could not read it); never
  written. Read that tab again to compare it.
- `refused: <reason>`: the repo value is not writable (a summary over 256 characters, a category the
  site does not offer, an invalid `docs/curseforge.json`, a README with no H1); never written. Fix the
  source and rerun. The `slug` row is never anything but `same`, `unread` or `refused`: a live slug off
  the `ka0s-<name>` form is reported, and changing it is the owner's call, by hand, outside this
  command.

Print one table per addon: Field | Live | Repo | Action, values shortened to fit a line. Show the
`description` row as its word `diff` below the table, and the `logo` row as the recorded and the
repo sha256 (first 12 hex digits). An `update` on `name` that only changes its form ("Ka0s Loot
History" to "Loot History (Retail and Forever)") is still an update; say what changed in a word.

`check` writes nothing to CurseForge. It may have seeded `docs/curseforge.json` (Step 4).

## Step 6 — `apply`

`apply` changes exactly the `update` rows `check` just printed, for one addon at a time.

1. Ask the owner to confirm the addon's update rows (AskUserQuestion: apply all, pick rows, or skip the
   addon). With `all`, ask once per addon, never once for the run.
2. Work **tab by tab**, in the order General, License, Source, Default Relations, Description, opening
   only the tabs that hold a confirmed row:
   - Set every confirmed field on the tab and nothing else. Leave Slug alone.
   - **The slug guard (General tab).** The site's Slug field "uses the project name by default", so
     typing a new name can rewrite it. Before setting `name`, read the Slug input's value; after setting
     every General field, read it again. If it changed, type the value read before back into it, and
     read it once more: Save only when it equals the value from before the edit. After Save and reload,
     read the slug back too; a slug that moved anyway is reported at once, as **slug changed**, with
     both values, and the owner is told to put it back by hand. Never Save a General tab whose slug
     differs from the live one.
   - Snapshot, and check that each changed control shows its new value and that no other control
     changed. If any field could not be set, **do not Save**: reload the tab to discard the half-filled
     form, and report the tab's rows as **not applied** with the reason.
   - Save. Wait for the save to finish (the site's confirmation, or the button settling), reload the
     tab, and read the changed fields back. A field whose read-back differs from the repo value is
     reported as **did not stick**, with what the site shows. Never retry blindly.
   - **Categories:** choose the main category, then add and remove additional categories until the set
     matches.
   - **Socials:** set the GitHub link to the roster URL; add, change or remove the other socials to
     match `socials`.
   - **Relations:** add each missing `{project, type}` through the Default Relations dialog by searching
     the project name; remove a relation only when `relations` in `docs/curseforge.json` lacks it.
   - **Description:** run `## Description sync` from step 5 (the owner confirmed in step 1).
3. **Logo.** Upload when the `logo` row is `update`, or with `--logo` whatever the row says (only when
   the repo file exists). Upload the repo file (`media/logos/<folder lowercased>.logo.png` from the
   default branch: extract it with `git -C <path> show <branch>:media/logos/<file> > <scratchpad>/cf-<folder>/logo.png`
   and upload that copy) through the General tab's logo control, then Save and check the page shows a
   new logo. Then set `logo.sha256` to the repo file's hash and `logo.date` to today in
   `docs/curseforge.json` with Edit. Until that edit is merged, the next `check` still shows the logo as
   `update`; say so.
4. Print the per-addon result: each field `updated`, `did not stick`, `not applied` or `skipped by the
   owner`.

## Step 7 — `all`

`all` runs Steps 2 to 6 addon by addon in roster order, over the one browser login, with one
confirmation per addon. A refusal or failure on one addon is reported and the run goes on with the next.
The final report lists, per addon: the result, any skipped addon (no project id, not checked out, dirty
sources, owner skipped) with its reason, and any repo file written.

## Step 8 — Report

End with:

- the per-addon tables (check) or results (apply);
- every repo file this run wrote or edited (a seeded `docs/curseforge.json`, its documentation-map row,
  a logo sha256), and whether it is committed;
- what the owner still owes: merging a seeded or edited `docs/curseforge.json` to master so the next run
  manages those fields, and a `refused` source to fix.

## Step 9 — Commit (only with `commit`)

With `commit`, commit each addon's written files in that addon's repo, on its current branch, by
explicit path (`git add docs/curseforge.json docs/ARCHITECTURE.md`): one commit per addon, subject
`Seed CurseForge project settings` or `Record CurseForge logo upload`, with the session's attribution
trailers. Never push, never merge, never commit anything else in the addon. Without `commit`, write the
files and list them.
