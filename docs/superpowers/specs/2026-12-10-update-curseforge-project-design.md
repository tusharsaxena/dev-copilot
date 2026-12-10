# Update CurseForge project command: design

Date: 2026-12-10. Status: agreed with the owner in conversation; this records it. Built in the same run
and on the same branch as `/dev-copilot:wow-screenshot-showcase`
(`2026-12-10-screenshot-showcase-design.md`), whose browser approach it shares.

## Intent

A Ka0s addon's CurseForge project settings are typed in by hand and drift from the repo. On
2026-12-10 AuraMaster's live summary still said "as bars or icons" while its TOC `## Notes` says
"as bars, icons or lines of text", and its project name "Aura Master (Retail)" predates its Forever
support. The owner wants one command that makes the CurseForge project match the repo: name, summary,
description, logo, categories, license, source, relations and the rest, for one addon or every addon.

## Goals

- `/dev-copilot:wow-update-curseforge-project [check|apply] [addon…|all]`, WoW-only. No step argument
  runs `check` then `apply`.
- **The repo's default branch (`master`) as merged is the source of truth** (owner, 2026-12-10). Every
  repo source is read with `git show master:<path>`, never from the working tree or a feature branch;
  the command refuses when `README.md` or the TOC has uncommitted changes, and says which. The owner
  runs it as the last step of release prep, after everything else is merged.
- The repo is the source of truth for every field the command manages. Fields with a TOC home
  are read from the TOC; CurseForge-only settings live in a per-addon `docs/curseforge.json`.
- `check` diffs repo against live for every field and writes nothing. `apply` changes exactly what
  `check` showed, after the owner confirms.
- Owns the README → CurseForge description transform; the showcase's `upload` calls it.

## Non-goals

- Files and releases (the packager's job), Members, and the Issues tab (a legacy-site link).
- Changing the **slug**, ever: it is the project URL, and changing it breaks every link to the page.
- Creating projects.

## Anti-goals

- Saving a field the owner did not see in the diff, or saving a half-filled form.
- Overwriting a setting from an empty or missing repo value (a missing value means "unmanaged", never
  "clear it").

## Constraints

- No author API exists for these fields (the Core API key is read-only; the upload token covers files
  only), so the browser on `authors.curseforge.com` is the only route. Claude drives it with the
  Playwright tools in a session the owner logged into (verified working on 2026-12-10).
- Project id: TOC `## X-Curse-Project-ID`. All roster addons have one or will shortly (owner,
  2026-12-10: CharacterLedger 1864857, CombatTrail 1864863, ItemSearch 1864875, RangeMaster 1864883,
  TradeCraft 1864888). An addon with no id is skipped and named.
- `all` excludes LibKa0sSkinTester (never published), as in the showcase command.
- Plugin conventions as in the showcase design (WoW-only opening block, Step 0, overlay and spec
  checks, LF, docs maps, command counts, minor version bump; both commands ship in one release).
- `docs/` is already in every addon's `.pkgmeta` ignore list, so `docs/curseforge.json` never ships.

## The live form (read 2026-12-10, AuraMaster)

| Tab | Fields |
|---|---|
| General | Project name (≤128), Slug, Logo (upload), Summary (≤256, one English sentence), Class (Addons, fixed), Main category (one), Additional categories (several), Allow comments, Unlisted project, Enable project pages, Wiki URL, Donation method, Social links (type + URL; GitHub set today) |
| License | Project license (MIT selected), Allow distribution to 3rd party |
| Source | Source code host (GitHub) + repository URL, Automatic packaging |
| Default Relations | Related projects (none today) |
| Description | Rich editor with a Markdown mode |

The category list has 75 entries (top-level and `Parent > Child`, e.g. `Combat > Healer`,
`Unit Frames > HUDs`); it is the validation list for `docs/curseforge.json`. Each tab has its own
Save; nothing persists until Save.

## Approaches considered

There is one sensible way: Claude drives the browser exactly as the showcase's `upload` does, with a
stdlib script doing the repo side (reading sources, building the desired state, the description
transform, the diff). A scripted, unattended browser was rejected for the same reason as in the
showcase: the author site is a changing SPA and a scripted run would break silently; an API route
does not exist.

## Decided design

### Field sources

| CurseForge field | Source | Notes |
|---|---|---|
| Project name | TOC `## Title` (e.g. "Ka0s Aura Master") | Matches the slug; drops stale suffixes like "(Retail)" |
| Summary | TOC `## Notes` | Refuse if over 256 characters |
| Description | `README.md`, transformed (below) | Markdown mode |
| Logo | `media/logos/<folder lowercased>.logo.png` | Compared by sha256 against `logo.sha256` in `docs/curseforge.json`; uploaded only when they differ. Seeding records the repo file's current hash, so a first run uploads **no** logo (builder's call, accepted: the live logos are the repo's); `apply --logo` forces an upload |
| Main / additional categories | `docs/curseforge.json` | Validated against the live list |
| License | TOC `## X-License` | Must match a license name in the dropdown |
| Repository URL, GitHub social link | roster `Repository` column | |
| Comments, unlisted, project pages, wiki, donation, 3rd-party distribution, automatic packaging, other socials | `docs/curseforge.json` | |
| Default relations | `docs/curseforge.json` `relations` | Seeded from TOC `## Dependencies` / `## OptionalDeps` minus every library the addon vendors under `libs/`; the owner confirms each one and its relation type |

### `docs/curseforge.json` (schema version 1)

```json
{
  "schemaVersion": 1,
  "categories": { "main": "Buffs & Debuffs", "additional": ["Combat"] },
  "flags": { "allowComments": true, "unlisted": false, "projectPages": false,
             "thirdPartyDistribution": false, "automaticPackaging": true },
  "wiki": "",
  "donation": null,
  "socials": [ { "type": "Discord", "url": "..." } ],
  "relations": [ { "project": "EllesmereUI", "type": "Optional Dependency" } ],
  "logo": { "sha256": "<last uploaded>", "date": "2026-12-10" }
}
```

A key that is absent is **unmanaged**: the command neither reads nor writes that field. The GitHub
social link is not listed here; it always follows the roster.

**Seeding.** When an addon has no `docs/curseforge.json`, `check` reads the live project and writes the
file from it (so the first `apply` changes only the TOC- and README-sourced fields), shows it, and
asks the owner to review the categories and relations. The file is registered in the addon's
documentation map as the standard requires for files under `docs/`.

### Description transform

The description is a **copy-paste of the README** (the owner's original ask): every section is kept,
Version History and badges included. From `README.md`: rewrite every relative link and image path to an absolute GitHub URL
(`https://github.com/<owner>/<repo>/blob/master/<path>` for links,
`https://raw.githubusercontent.com/<owner>/<repo>/master/<path>` for images), leave absolute URLs and
badges alone, and paste the result in Markdown mode. The transform is a pure function with unit tests.

### `check`

Per addon: open each tab, read the live values (input values, selected options, checkbox states, the
description in Markdown mode), build the desired state from the sources above, and print a per-field
table: field, live, repo, action (`same`, `update`, `unmanaged`, `refused: <reason>`). The description
shows as a unified diff. Writes nothing to CurseForge; may write a seeded `docs/curseforge.json`.

### `apply`

Runs `check`, asks the owner to confirm, then per tab: set every `update` field, Save, reload the tab
and read it back; a field that did not stick is reported, never retried blindly. Records the logo
sha256 after a logo upload. With `all`, one confirmation per addon.

### Integration

- The showcase's `upload` step calls this command's description sync after it rewrites the README.
- Shared repo-side code (roster lookup, TOC reading, README transform) lives in one stdlib module both
  commands use; the browser steps are written once in this command's spec and referenced by the
  showcase spec rather than duplicated.

### Rollout

Pilot on AuraMaster (fixes the stale summary and the "(Retail)" name), then the rest. The five new
projects get their first full sync, including categories and logo, from this command.

## Left to the builder

- Selectors and click paths on the author site (intent and read-back verification are fixed here).
- The relation-type names as the Default Relations dialog offers them.
- Which shared module name and layout `scripts/` uses.
