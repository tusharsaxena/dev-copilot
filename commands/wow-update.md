---
description: Bring one Ka0s addon, several or all up to date with the newest LibKa0s, the current Ka0s WoW Addon Standard and the Live Interface numbers, then try the test suites. An orchestrator, it runs the specialists that do the work, each in its own subagent, on a work branch, and asks at most one list of questions at the end. Commits locally; never pushes, merges, bumps a version or tags.
argument-hint: [all | <Addon>...]
---

Bring the addons named in `$ARGUMENTS` up to date with LibKa0s, the standard and the game. With no name, the addon
at the cwd.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`**: print exactly this and stop: "`/dev-copilot:wow-update` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`**: continue. `<root>` below is the `root=` it printed.

Read `<root>/orchestration/CONTRACT.md` and follow it. Call the Workflow tool as its section 4 says.

## Chain

| Step | Skill | Arguments | Runs in | Stop when |
|---|---|---|---|---|
| 1 `libka0s` | `wow-revendor-libka0s` | `{path} --tag {tag}` | subagent | a contract blocker, or a red gate |
| 2 `standard` | `wow-revendor-standards` | `{path}` | subagent | the standard cannot be fetched |
| 3 `interface` | `wow-bump-interface` | `{retail} {forever}` | subagent | the TOC's shape contradicts its clients |
| 4 `tests` | `wow-automated-tests` | `trial` | subagent, exclusive | lint or tests fail |

Each step makes its own commit, LibKa0s first.

## Questions

One list, after the chain (contract, section 7):

- new LibKa0s features to adopt;
- a new or changed `LibKa0s icons:` or `LibKa0s forever:` line;
- an Interface number the session is not sure of. The step leaves the TOC alone and never guesses;
- citations in code comments, and prose a step was not sure of.

The answers go back through the same chain. A step with an answer waiting for it always runs, even when
everything else about it is current. Smoke checks a step adds have a blank Result, and are never marked passed here.

## Ends

- "Up to date: LibKa0s vA, standard vB, Interface N. Branch `<branch>`, not pushed. Next: `/dev-copilot:finalize`."
- "Already up to date."
- "Stopped at `<step>`: `<reason>`."
