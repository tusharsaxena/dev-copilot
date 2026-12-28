---
description: Record the Ka0s addons' CurseForge downloads, releases and comments in the collection's journal, in one go. An orchestrator, it runs wow-curseforge-releases, then wow-curseforge-comments, which offers each new bug report and feature request to the owner before filing it. Writes only in Ka0sAddonsCommonTasks/journal/curseforge. Pushes only with push.
argument-hint: [all | <Addon>...] [push] [--no-issues]
---

Record CurseForge releases and comments for the addons named in `$ARGUMENTS`. With no name, the addon at the cwd.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`**: print exactly this and stop: "`/dev-copilot:wow-curseforge-journal` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`**: continue. `<root>` below is the `root=` it printed.

Read `<root>/orchestration/CONTRACT.md` and follow it. Call the Workflow tool as its section 4 says.

## Chain

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `releases` | `wow-curseforge-releases` | `{scope}` | subagent, own check | no API key, or the journal has uncommitted changes |
| 2 `comments` | `wow-curseforge-comments` | `<scope> [push] [--no-issues]` | main | as step 1 |

The contract's section 12 says how the journal repo is scoped. `push` goes to the second step only, so one push
carries both commits. Say so if the chain stops before it: the first commit is then local.

## Questions

None of its own. `wow-curseforge-comments` offers each bug report and feature request before it files one;
`--no-issues` skips that.

## Ends

- The two reports, one after the other.
- "Stopped at `<step>`: `<reason>`."
