---
description: Take a ready Ka0s addon from version bump to tag on one yes. An orchestrator, it checks the addon is ready (running wow-pre-release when it is not), previews the CurseForge changes, asks one question that names the version, the release notes, every step, the tag and the tag push, then bumps and commits, merges and pushes, syncs CurseForge, checks again and tags. A release that was stopped halfway goes on from where it stood. Asks before anything public; a yes covers one run. For addons only, never LibKa0s or the standard.
argument-hint: [all | <Addon>...]
---

Release the addons named in `$ARGUMENTS`. With no name, the addon at the cwd.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`**: print exactly this and stop: "`/dev-copilot:wow-release` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`**: continue. `<root>` below is the `root=` it printed.

Read `<root>/orchestration/CONTRACT.md` and follow it. Call the Workflow tool as its section 4 says.

## Chain

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `bump` | `bump-version` | `X.Y.Z commit` | main | not ready, or an edit fails |
| 2 `publish` | `finalize` | `<repo> no-sync` | main | red gate, conflict, rejected push |
| 3 `curseforge` | `wow-update-curseforge-project` | `apply approved=<file> commit` | main (browser) | login lost, or a save does not read back |
| 4 `logo` | `finalize` | `<repo> no-sync`, only if step 3 made a commit | main | rejected push |
| 5 `recheck` | `wow-release-checklist` | `commit after-bump curseforge={curseforge} retail={retail} forever={forever}` | subagent | any blocker, or any row still `owed` |
| 6 `record` | `finalize` | `<repo> no-sync` | main | rejected push |
| 7 `tag` | `wow-tag-release` | `X.Y.Z [push]` | main | not clean, or the tag exists |

The contract's section 10 says what comes before the question, where a stopped release goes on, and how these
rows are run. When an addon is not ready, it runs `wow-pre-release` first. Nothing in the chain runs before the yes.

## Questions

**One confirmation**, for every addon that is ready. Show together, per addon:

- the version, and why that number;
- the release notes: the exact README Version History row, with the perf sentence when one is owed;
- the warnings, "nothing changed for players" first;
- the CurseForge rows that will change;
- the steps: bump and commit; merge `<branch>` into `<default>` and push; sync CurseForge, and commit and push the
  logo hash if the logo changed; re-check, commit and push the record; **create the tag `X.Y.Z-release`**;
  **push the tag, which makes CurseForge build and publish the file**.

Choices:

1. *Yes, all of it.*
2. *Yes, but do not push the tag.*
3. *Change the version or the notes.* The contract says what runs again; then this question is shown again.
4. *No.*

After a stop, the next run shows this question with only the steps that are left. Smoke checks are never marked
passed here: a blank one means the addon is not ready.

## Ends

- "Released X.Y.Z: tag pushed." Then the two duties that follow: run `/dev-copilot:wow-curseforge-journal` to confirm
  the build, and close the issues this release fixed (listed).
- "X.Y.Z is ready to go: tag created, not pushed."
- "Stopped at `<step>`. The version is / is not public. No tag was made."
- "Not ready", with the end `wow-pre-release` printed, or "Nothing done" after a no.
