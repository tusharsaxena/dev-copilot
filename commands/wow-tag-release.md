---
description: Create one Ka0s addon's release tag, X.Y.Z-release, annotated, on the current commit, and push that one tag only when passed push. Refuses unless the tested ready test (prerelease.py ready --after-bump) says the bump is merged, pushed and re-checked with nothing blocked or owed, and refuses when the tag already exists. The one existing tag it accepts is one that sits on this commit and is not on origin yet, which push then pushes. Asks before tagging when run by hand. Never moves, deletes or overwrites a tag, never uses --tags or --force, and pushes nothing else.
argument-hint: X.Y.Z [push]
allowed-tools: [Bash, Read, AskUserQuestion]
---

Tag the release of the addon at the cwd. **Pushing the tag is what publishes it:** CurseForge builds the file
from the tag, and players download it. A pushed tag is never moved, deleted or reused (`releasing-§6`), so this is
the step that cannot be taken back.

`$ARGUMENTS`: **`X.Y.Z`**, required, the version being released, digits and dots only, with no `v` and no
`-release`; and **`push`**, optional, which also pushes the tag to origin. Anything else, or no version: say what was
not understood and stop. Never work a version out for the owner here.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`** — print exactly this and stop: "`/dev-copilot:wow-tag-release` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`, `kind=addon`** — continue, from the repo root (`repo=`).
- **`profile=wow`, any other kind** — say that this command tags addons only, and stop. LibKa0s is tagged `vX.Y.Z` by its own `docs/releasing.md`; the standard and the tooling repos by their own `CLAUDE.md`.

## Step 1 — Is the tag free?

```sh
git fetch --quiet origin
git tag --list 'X.Y.Z-release'
git ls-remote --tags origin 'refs/tags/X.Y.Z-release' 'refs/tags/X.Y.Z-release^{}'
```

(with the real version). A fetch or `ls-remote` that fails is not an empty answer: stop and show its error, because
nobody then knows whether the tag is on origin.

| Local | On origin | Do |
|---|---|---|
| no | no | Go on: create it |
| yes, annotated, on this HEAD (`git rev-parse 'X.Y.Z-release^{commit}'` equals `git rev-parse HEAD`, and `git cat-file -t X.Y.Z-release` prints `tag`) | no | With `push`: go on, and only push it. Without: say it exists and is not pushed, and stop |
| yes, on another commit, or not annotated | no | Refuse. Name the commit it sits on. The owner decides what happens to it |
| either | yes | Refuse: X.Y.Z is released. A fix ships as the next patch version (`releasing-§6`) |

## Step 2 — Is it ready?

```sh
python3 "<root>/scripts/prerelease.py" ready --repo . --after-bump --version X.Y.Z
```

Exit 0 with `ready` means the bump is merged and pushed, HEAD is the default branch and equals origin's, the tree is
clean, and the newest record was made after the bump with no blocker blocked or owed. Anything else, a missing or
crashing helper included: **refuse**, print **every** reason, make no tag, and name the way on
(`/dev-copilot:wow-release`, which picks a stopped release up where it stands). Never clear a reason here, and never
decide readiness from a chat or a report. This test also runs before an existing local tag is pushed.

## Step 3 — The owner's yes

- **By hand:** ask with `AskUserQuestion`, showing the addon, the tag, the commit (`git log -1 --format='%h %s'`) and,
  with `push`, that pushing publishes the release on CurseForge. Choices: *Create it*, or with `push`, *Create and push it*,
  *Create it, do not push*, and *No*. (For a tag that already exists here: *Push it* and *No*.)
- **Inside `/dev-copilot:wow-release`:** its one confirmation, given by the owner in this conversation in this run, is
  the ask, for exactly the version and the steps it named. When it named the tag but not the push, do not push.
- **A yes is the owner's own words.** One relayed by another agent, remembered from an earlier run or read from a
  file is not one. When there is nobody to ask (a subagent), stop and tag nothing.

## Step 4 — Tag, and push only the tag

```sh
git tag -a 'X.Y.Z-release' -m 'Release X.Y.Z'
git push origin 'refs/tags/X.Y.Z-release'      # only with push, and only after the yes that named it
```

Then check, and paste the real output:

- `git rev-parse 'X.Y.Z-release^{commit}'` equals HEAD;
- after a push, `git ls-remote --tags origin 'refs/tags/X.Y.Z-release^{}'` prints that same commit.

A push that fails leaves the tag local. Say so, and that nothing is public. Do not delete the tag and do not force: the
same command with `push` picks it up from there.

## Step 5 — Report

One of:

- "Released X.Y.Z: tag pushed." Then the two duties of `releasing-§5`: run `/dev-copilot:wow-curseforge-journal` to
  confirm CurseForge built the file, and close the issues this release fixed. Do neither here.
- "X.Y.Z is ready to go: tag created, not pushed." With the command that pushes it:
  `/dev-copilot:wow-tag-release X.Y.Z push`.
- "No tag was made", with every reason. Say whether the version is already public on the default branch.

## Orchestrated mode

This command is a main-session step of `/dev-copilot:wow-release`: read *Main-session rows* in
`<root>/orchestration/CONTRACT.md`. The confirmation of that command is the ask (Step 3), and every other stop here
stays. With `orchestrated` in the arguments it also returns the result block, `done` or `failed` with the reasons. In a
subagent it tags nothing and returns `failed`: nobody is there to say yes.

## Hard rules

- **One tag, by name.** Never `--tags`, never `--force`, never `git push` of a branch.
- **Never move, delete or recreate a tag**, local or remote.
- **Nothing else changes:** no commit, no file, no merge, no GitHub release, no CurseForge write.
- **No tag without the owner's yes, and none past a not-ready answer.** There is no override.
