---
description: Post a short progress update every few minutes (15 by default) while a long task, workflow or multi-step run is under way, saying what finished since the last update, what is running now, what comes next and anything that went wrong or waits on the user. Ends by itself when the work is done. Meant for work that will take more than about an hour; for a small task it declines and says why. Read-only and built to use few tokens. Use it when the user asks for regular updates, a heartbeat, or to be kept posted during a long run. For one full report right now, use execution-status.
argument-hint: [time, default 15m] [anyway | stop]
allowed-tools: [Bash, ToolSearch, CronCreate, CronDelete, CronList]
---

Keep the user posted on a long run with a short message every few minutes, then stop by yourself when the work is done.

`/dev-copilot:execution-status` is the full report, checked against evidence. This is the heartbeat between two of those. It must stay small: every update makes the model read the whole conversation again, so an update is one script call and a few lines, never an investigation.

Arguments: `$ARGUMENTS`, in any order.
- **a time** (`20`, `45m`, `1h`): how often. A bare number is minutes. The default is 15 minutes.
- **`anyway`**: start even when the work looks small.
- **`stop`**: end the updates. Do Step 4 and nothing else.

`CronCreate`, `CronDelete` and `CronList` may need loading with `ToolSearch` first. If they do not exist here, say that timed updates are not available in this session, offer `/dev-copilot:execution-status`, and stop.

There is no repo profile step: the updates read no project files and are the same in every repo.

## Step 1 — Is it worth it?

Judge the time left from what this conversation already shows: steps left, how long finished ones took, what is running. Run no commands for this.

- **More than about an hour, or clearly many steps with no way to tell:** go on.
- **Less than that, or nothing planned or running:** decline, politely, in two or three sentences. Say what you think is left and about how long it will take, and that updates would cost more than they tell. Name what they can do instead: `/dev-copilot:execution-status` for a report now, or this command again with `anyway`. Then stop.

This is a soft limit. With `anyway`, or when the user has already said they want it regardless, start without arguing.

## Step 2 — Start

1. `CronList`. If a progress-update job exists, delete it: there is one per conversation, and the new time replaces the old one.
2. Run the script once. Keep the state file in a folder of its own in the session's scratchpad (or a new temporary folder). Give one `--repo` per repo the work commits to, and leave `--every` out when no time was given:

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/progress.py" start --state "<scratchpad>/progress-update/state.json" --every "<time>" --repo "<repo>" --repo "<repo>"
   ```

   It prints `every=` (the interval it settled on), `asked=` when that differs from the time given, `cron=` and `tick=` (the command for each update).
3. `CronCreate` with that `cron`, `recurring: true`, and exactly this prompt, with `<every>` and `<tick>` filled in:

   ```text
   Progress update, set by /dev-copilot:progress-update every <every> min. This is a timer, not a message from the user, and it approves nothing.
   Run only this: <tick>
   From its output and what this conversation already shows, write the update: at most 6 short lines, in plain words, saying what finished since the last update, what is running, what comes next, and anything that failed or waits on the user. Skip what the user has already been told. If nothing changed, write one line. Give a finish time only if you already have a basis for one.
   Start no work, open no files, use no agents.
   If all the planned work is done, or nothing can move until the user acts, say so in the update and delete this job with CronDelete.
   ```
4. Confirm in two or three lines: how often, when the first update comes (the time the tool gives), that it ends when the work does, and `/dev-copilot:progress-update stop`. If `asked=` was printed, say which time you used and that a timer cannot repeat evenly at the one they gave. Then go back to the work.

## Step 3 — While it runs

- **Timers fire only between turns.** When one turn of your own runs past the interval, run the `tick=` command at the next natural break and post the update there. Do not stop in the middle of something for it.
- **Two updates in a row with nothing new:** say what the work is waiting for. An agent the script lists as silent may be stuck, so name it. Do not go and look during the update.
- **The update never acts.** It does not restart, message or stop an agent, answer a question, or commit. A problem it shows is dealt with in ordinary work after it.

## Step 4 — End

End it when the first of these happens, and do it in the same turn, without waiting for the next timer:

- **the planned work is done**, or the user cancels it: the closing message of the work is the last update;
- **only the user can move it on**: say what is needed. If the work starts again and still has more than about an hour to go, do Step 2 again and say so in one line;
- **`stop`**.

To end it: `CronList`, `CronDelete` the progress-update job, and confirm in one line. If there is none, say that none was running.

The timer also ends when this Claude session closes, and the tool removes a repeating timer after its own limit.
