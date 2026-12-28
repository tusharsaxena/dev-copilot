---
description: Make a Ka0s addon's CurseForge project settings match its repo. Reads the default branch as merged (the README's H1 as the project name, TOC Notes and X-License, the README as the description with absolute links, the roster's repository URL, and the CurseForge-only settings in docs/curseforge.json), reads the live project on authors.curseforge.com through the browser, and shows a per-field diff. check writes nothing to CurseForge; apply changes exactly what check showed, tab by tab, after you confirm, and reads each tab back. check ref=<branch> readme=<file> previews the page as it will be after a merge and a bump, and apply approved=<file> writes only the rows the owner already said yes to, at the values they were shown, without asking again. Seeds docs/curseforge.json from the live project when it is missing. Never changes the slug (it checks the ka0s-<name> form and puts it back if the site rewrites it), Members or Files. The scope is the addon at the cwd, the addons you name, or all. Commits only with commit.
argument-hint: [check | apply] [all | <Addon>...] [--logo] [ref=<branch>] [readme=<file>] [approved=<file>] [commit]
allowed-tools: [Bash, Read, Write, Edit, AskUserQuestion, mcp__plugin_playwright_playwright__browser_navigate, mcp__plugin_playwright_playwright__browser_navigate_back, mcp__plugin_playwright_playwright__browser_snapshot, mcp__plugin_playwright_playwright__browser_take_screenshot, mcp__plugin_playwright_playwright__browser_click, mcp__plugin_playwright_playwright__browser_type, mcp__plugin_playwright_playwright__browser_fill_form, mcp__plugin_playwright_playwright__browser_select_option, mcp__plugin_playwright_playwright__browser_press_key, mcp__plugin_playwright_playwright__browser_hover, mcp__plugin_playwright_playwright__browser_file_upload, mcp__plugin_playwright_playwright__browser_evaluate, mcp__plugin_playwright_playwright__browser_wait_for, mcp__plugin_playwright_playwright__browser_handle_dialog, mcp__plugin_playwright_playwright__browser_tabs, mcp__plugin_playwright_playwright__browser_console_messages]
---

Make a Ka0s addon's CurseForge project settings match its repo: name, summary, description, logo,
categories, license, source, relations and the rest, for one addon, several, or the whole roster.

**The repo's default branch, as merged, is the source of truth.** Every repo value is read with
`git show <default branch>:<path>`, never from the working tree or a feature branch. The one exception
is a `check` with `ref=` or `readme=`, a preview that never writes to CurseForge. Run `apply` once
everything is merged and pushed. In a release, its `apply` is the step that
clears `releasing-§2.B14`: it runs after `/dev-copilot:bump-version`, once the bump commit is merged to
the default branch and pushed, so the description it writes is the release README with the bump's
Version History row (`releasing-§4`, owner ruling of 2026-12-26). `/dev-copilot:wow-release-checklist` reports B14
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
- write anything to CurseForge from a preview (`ref=` or `readme=`);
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
- **`ref=<branch>`** (with `check` only): read every repo value from this branch instead of the default
  branch. Absolute links still name the default branch, because that is where they will live.
- **`readme=<file>`** (with `check` only, one addon): use this file as the README. A release passes the
  output of `prerelease.py readme-after-bump`, so the diff shows the page as it will be after the bump.
- **`approved=<file>`** (with `apply` only, one addon): the approval file a `check` wrote (Step 5), which
  the owner has since said yes to. It replaces Step 6's question. Never pass or accept one the owner has
  not answered, and never write or edit one by hand.
- **`commit`:** commit the repo files this run writes (Step 9). Without it, leave them uncommitted and
  list them.
- **`orchestrated`:** an orchestrator runs this command. See *Orchestrated mode*.

**Refuse these, and stop before opening the browser:** `ref=` or `readme=` with `apply` ("`apply`
publishes the default branch as merged; `ref=` and `readme=` are for `check`"); `approved=` with `check`,
or with no mode; `approved=` with `--logo`, which would upload a logo the owner was not shown; `readme=`
or `approved=` with more than one addon. With `ref=` or `readme=` and no mode, run `check` and do not
offer `apply`.

Any other word: say which one and stop.

## Step 2 — Resolve the scope and read the sources

Run `ka0s-showcase scope <scope words>` (if the bare name is not found,
`"${CLAUDE_PLUGIN_ROOT}/bin/ka0s-showcase"`). It prints JSON with `addons[]`: `name`, `folder`,
`path`, `repoUrl`, `projectId`. On exit 2 print its `errors` and stop.

- An addon whose `projectId` is null has no `## X-Curse-Project-ID` in its TOC: skip it, and name it in
  the final report. Never guess an id.
- An addon whose `path` does not exist is not checked out: skip it and name it.

Then, per addon, run `ka0s-showcase cf-desired <path>`, adding `--ref <branch>` for `ref=` and
`--readme <file>` for `readme=`. A branch or file that does not exist is exit 2: print its `errors` and
stop. It prints `desired` (the fields the default
branch, or that ref, asks for) and `dirty` (any of `README.md`, the TOC or `docs/curseforge.json` with uncommitted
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

With `ref=`, read "the default branch" in this table as that branch. With `readme=`, the name and the
description come from that file.

A key `desired` leaves out is unmanaged. Values that must not be written are under `desired.refused`
with the reason; they show in the diff as `refused: <reason>` and are never written.

## Step 3 — Browser login check

Navigate to `https://authors.curseforge.com/#/projects/<projectId>/general` with
`browser_navigate`, then take a `browser_snapshot`.

- **Logged in:** the General form shows the project's name field. Continue.
- **Logged out** (a sign-in page or a login button): tell the owner "Please log in to CurseForge in the
  browser window I opened, then tell me when you are done." Wait for their answer, then snapshot again.
  Never type credentials, never ask for them, and never try another login route.
  **With `approved=`**, do not wait: stop, and say the login was lost and which fields were already
  written.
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

**Never seed with `ref=`, `readme=` or `approved=`, or in orchestrated mode.** Say the file is missing and
go on: the fields it would manage show as `unmanaged`.

Otherwise, when the addon has no `docs/curseforge.json` on its default branch and none in the working tree, seed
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
written, except that it does not ask in step 4 (the owner's standing approval, 2026-12-11). `apply
approved=<file>` does not ask in step 4 either: the owner's yes is in that file.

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
   showcase's `upload`, print the diff and go on without asking. With `approved=`, do the same, but only
   when Step 6 lists `description` under `write`.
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

Run `ka0s-showcase cf-diff <path> <live.json> > <scratchpad>/cf-<folder>/check.json`, adding the same
`--ref` and `--readme` as Step 2, and read that file. It holds `addon`, `ref`, `commit` (what the repo side was
read at), `preview` and `rows`: one per field, in tab order, with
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

### The approval file

Every `check` also gives `cf-diff` `--save-approval <scratchpad>/cf-<folder>/approved.json`. It
writes the `update` rows, each with the exact value `apply` would set. The description is kept as a hash of its words and links, the same comparison
`cf-diff` makes, and the logo as the repo file's sha256. With `readme=` the description is always in it,
because the bump always adds a Version History row; list it as a row that will change even when its action
is `same`. The slug, and `refused`, `unread` and `unmanaged` fields, are never in it.

The file approves nothing by itself. It becomes the owner's yes only when they have been shown these rows
and said yes to them. Read a tab again before showing the rows if it left an `unread` one.

## Step 6 — `apply`

`apply` changes exactly the `update` rows `check` just printed, for one addon at a time.

1. Ask the owner to confirm the addon's update rows (AskUserQuestion: apply all, pick rows, or skip the
   addon). With `all`, ask once per addon, never once for the run. **With `approved=<file>`, do not
   ask:** follow `### With approved=` below, and treat its `write` list as the confirmed rows.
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

### With `approved=`

The owner said yes to these rows before the merge. `apply` may write those, at the values they were shown,
and nothing else.

1. Before the browser opens, check that the addon is on its default branch, because a logo upload commits
   there. If not, stop and say so. Step 2's dirty refusal holds as usual.
2. Read the live project again (Step 4). Never reuse the `live.json` from before the question.
3. Run `ka0s-showcase cf-diff <path> <live.json> --approved <file>`. Exit 2 means the file is broken or is
   for another addon, or `--ref` or `--readme` was passed with it: stop and write nothing. Otherwise it adds
   two lists to the rows:
   - `write`: the approved fields that still differ and whose repo value is still the approved one.
   - `left`: every other difference, with its reason. That is a field that was not in the list, a repo value
     that is no longer the approved one, a field that could not be read, or an approved field that can no
     longer be written. **Never write these and never ask about them.** Report each one. The re-check that
     follows sees them too, and stops the release tag.
4. An empty `write` means there is nothing to save. Save no tab. Report `left` if it has anything.
5. Set the `write` fields by the steps above: tab by tab, with the slug guard, the snapshot and the
   read-back. The logo is uploaded only when `logo` is in `write`.
6. **Stop at the first failure:** the login is lost, a field cannot be set, a save does not go through, a
   field did not stick, or the slug changed. Open no further tab. Say what was written, what did not stick
   and what was not reached. If a logo upload was already confirmed, still record its hash and commit it, so
   the next run does not upload it again.
7. When every tab is saved, commit the logo record if a logo was uploaded (Step 9), because the diff reads
   the recorded hash from the default branch. Then read the project once more and run the same
   `cf-diff --approved` again. `write` must be empty. If it is not, those fields did not stick.

## Step 7 — `all`

`all` runs Steps 2 to 6 addon by addon in roster order, over the one browser login, with one
confirmation per addon. A refusal or failure on one addon is reported and the run goes on with the next.
The final report lists, per addon: the result, any skipped addon (no project id, not checked out, dirty
sources, owner skipped) with its reason, and any repo file written.

`readme=` and `approved=` take one addon, so a release that covers several runs this command once per
addon, one after another, never side by side: the browser is one shared window.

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
files and list them. With `ref=` or `readme=` there is nothing to commit.

## Orchestrated mode

`/dev-copilot:wow-release` runs this command twice, in the main session, because the browser is a shared
window. The `orchestrated` word turns this mode on, and so does `approved=`. Follow "Orchestrated mode" in
`<root>/orchestration/CONTRACT.md` (`root=` from `dev-copilot-profile`), with these differences.

- **`check ref=<branch> readme=<file>`, before the owner is asked.** It writes nothing in the repo and
  nothing to CurseForge, and it never offers `apply`. A logged-out browser is found here: ask the owner to log
  in, as in Step 3. That is a request to act, not a ruling. Return `check.json` and `approved.json` under
  `evidence`, and the rows that will change under `summary`.
- **`apply approved=<file> commit`, after the yes.** Follow `### With approved=`. The yes covers exactly the
  listed rows. Running an orchestrator is the owner's ask for the local commit in Step 9, never for a push.
- **`check` after the last save.** A plain `check` of the default branch, with no `ref=` or `readme=`. Its
  `check.json` is the `curseforge=<file>` that `/dev-copilot:wow-release-checklist` reads for
  `releasing-§2.B14`. Its `preview` must be `false`.
- **Status.** `n/a` for an addon with no CurseForge project id (never published). `unchanged` when `write` was
  empty. `done` when every `write` field read back. `failed` for a refusal (bad arguments, a dirty source, a
  bad approval file, not the owner's project) or a stop in `### With approved=`. A `left` row is not a
  failure: name each one, with its reason, in `summary`.
- **By hand, nothing changes:** without `approved=`, `apply` always asks.
