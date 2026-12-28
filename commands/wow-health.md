---
description: Find out what is wrong with a Ka0s addon and put it in its issue list. An orchestrator, it runs the whole-addon code review and the standards audit in subagents, collects what is not tracked yet, asks once, and files the accepted findings as GitHub issues labeled state:untriaged. Changes no code; commits its two dated bundles on the current branch and never pushes.
argument-hint: [all | <Addon>...]
---

Check the addons named in `$ARGUMENTS`. With no name, the addon at the cwd.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`**: print exactly this and stop: "`/dev-copilot:wow-health` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`**: continue. `<root>` below is the `root=` it printed.

Read `<root>/orchestration/CONTRACT.md` and follow it. Call the Workflow tool as its section 4 says.

## Chain

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `review` | `review` (agent) | `all` | subagent | never |
| 2 `audit` | `wow-standards-audit` (agent) | | subagent | the standard cannot be fetched |
| 3 `find` | `issue-audit` | `plans` | subagent | `gh` is not available |
| 4 `file` | `issue-audit` | `file=<list>` | main | the owner says no |

`find` looks only at the newest review plan and the newest audit plan. It lists what it would write and writes
nothing. `file` gets the list the owner accepted.

## Questions

**One question, after step 3:** "File these N issues?" Group them by addon and severity, and show the labels and
stray issues `issue-audit` would repair. Each issue is filed as `state:untriaged`.

A finding that is wrong behavior gets the `bug` label. A deviation from the standard does not. Say so in the
list, because a `bug` that is critical or high blocks a release.

## Ends

- "Filed N issues (M were already tracked). Next: `/dev-copilot:issue-triage`."
- "Nothing new."
- "Nothing filed." With where the two bundles are.
- "Stopped at `<step>`: `<reason>`."
