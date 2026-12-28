---
description: Create a new Ka0s WoW addon that is born compliant with the Ka0s WoW Addon Standard. An orchestrator, it asks its few questions once at the start, then runs the scaffold, the README check, the first test bundle and a first standards audit in subagents, and adds the addon's row to the roster on a branch. Commits locally only when the owner allows git init; never pushes.
argument-hint: <AddonName> [one-line description]
---

Create the addon named in `$ARGUMENTS`, in the current working directory.

## Before anything — check where the addon will be born

There is no repo to classify yet, so this command **never refuses**. Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`) for two things: `<root>` below is the `root=` it prints, and a `repo=` means the cwd is inside a git checkout. In that case, warn the owner that the addon would be nested in another repo, and ask before going on.

Read `<root>/orchestration/CONTRACT.md` and follow it. Call the Workflow tool as its section 4 says.

## Chain

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `scaffold` | `wow-scaffold` | `{name} clients={clients} {retail} {forever} git {description}` | subagent, parent folder | the folder exists, or a playbook cannot be fetched |
| 2 `readme` | `wow-readme` | `apply commit clients={clients}` | subagent | a red gate |
| 3 `tests` | `wow-automated-tests` | `clients={clients}` | subagent, exclusive | lint or tests fail |
| 4 `audit` | `wow-standards-audit` (agent) | `clients={clients}` | subagent | the standard cannot be fetched |
| 5 `roster` | `wow-scaffold` | `roster <Name> clients=<value>` | main | `../WowAddonStandards` is dirty |

The contract's section 11 covers what is special about a repo that does not exist yet.

## Questions

Once, at the start. Skip what `$ARGUMENTS` already says:

- the name and a one-line purpose;
- which clients: Retail and Forever (the default), Retail only, or Forever only, with the reason for a single one;
- the Interface numbers, if the session is not sure of them;
- whether it may run `git init` and commit locally.

If the last answer is no, only step 1 runs, without `git`, and the end lists the commands that are left:
`/dev-copilot:wow-readme apply`, `/dev-copilot:wow-automated-tests`, `/dev-copilot:wow-standards-audit` and
`/dev-copilot:wow-scaffold roster <Name>`.

What a step would have asked is listed at the end, because a new addon has no attempt file.

## Ends

- "Created `<Name>`: tests pass, N audit findings (listed). Roster row on branch `<branch>` in WowAddonStandards, not
  pushed." The findings are reported, not fixed. Its smoke checks are all still to be run by the owner.
- "Created `<Name>`, not committed. Left to run:" and the commands above.
- "Stopped at `<step>`: `<reason>`." With what is already there, and that the roster row is still owed if it is.
