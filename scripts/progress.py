#!/usr/bin/env python3
"""dev-copilot plugin: the facts behind one /dev-copilot:progress-update, in a few lines.

    python3 progress.py start --state FILE [--every 15] [--repo DIR ...] [--session DIR]
    python3 progress.py tick  --state FILE

`start` records what is already done, copies this script beside the state file (a plugin update can
remove the version folder during a long run) and prints the interval it settled on, the cron
expression and the command each update runs. `tick` prints only what changed since the last tick:
commits per repo, agents that finished, agents running now. Its output is capped, because an update
that costs more to read than it says is not worth sending.

Read-only apart from its own state file. The session folder's layout is Claude Code's own and not
documented, so anything missing or unreadable there is left out, never an error.
"""

import argparse
import concurrent.futures
import datetime
import glob
import json
import os
import shutil
import subprocess
import sys
import time

DEFAULT_MINUTES = 15
# What a five-field cron expression can repeat evenly. 45 minutes, for one, it cannot.
INTERVALS = (5, 6, 10, 12, 15, 20, 30, 60, 120, 180, 240)
MAX_ITEMS = 6        # per line of output
MAX_SUBJECTS = 2     # per repo
MAX_TEXT = 70        # characters of a subject or a label
SILENT = 3600        # an agent that wrote nothing for this long is named as silent, not running
GIT_TIMEOUT = 20


def minutes(text):
    """'15', '45m', '30 mins', '1h', '1.5h' as minutes; ValueError on anything else."""
    t = str(text).strip().lower().replace(" ", "")
    for suffixes, factor in ((("hours", "hour", "hrs", "hr", "h"), 60),
                             (("minutes", "minute", "mins", "min", "m"), 1)):
        for suffix in suffixes:
            if t.endswith(suffix):
                return float(t[:-len(suffix)]) * factor
    return float(t)


def nearest(value):
    """The interval cron can repeat that is closest to value; the longer one on a tie."""
    return min(INTERVALS, key=lambda n: (abs(n - value), -n))


def cron(every, now):
    """The expression whose first run is about one interval from now."""
    if every < 60:
        return "%s * * * *" % ",".join(str(m) for m in range(now.minute % every, 60, every))
    hours = every // 60
    if hours == 1:
        return "%d * * * *" % now.minute
    return "%d %s * * *" % (now.minute, ",".join(str(h) for h in range(now.hour % hours, 24, hours)))


def short(text):
    text = " ".join(str(text).split())
    return text if len(text) <= MAX_TEXT else text[:MAX_TEXT - 1] + "…"


def capped(items, sep="; "):
    more = len(items) - MAX_ITEMS
    return sep.join(items[:MAX_ITEMS]) + ("; and %d more" % more if more > 0 else "")


def find_session():
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    hits = glob.glob(os.path.join(glob.escape(base), "projects", "*", glob.escape(sid))) if sid else []
    return hits[0] if hits else None


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def born(path):
    """When a transcript started: its first line's timestamp, or None."""
    try:
        with open(path, encoding="utf-8") as f:
            stamp = json.loads(f.readline())["timestamp"]
        return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def journal(path):
    """({key: (label, agent id)}, {key: result}) of a workflow run."""
    started, results = {}, {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                    if row.get("type") == "started":
                        started[row["key"]] = (row.get("label") or "agent", row.get("agentId"))
                    elif row.get("type") == "result":
                        results[row["key"]] = row.get("result")
                except (ValueError, KeyError, AttributeError, TypeError):
                    continue        # a line still being written
    except OSError:
        pass
    return started, results


def agents(session, since):
    """Every agent touched after `since`: {id, label, log, done, note}."""
    out = []
    if not session:
        return out
    root = os.path.join(glob.escape(session), "subagents")
    for path in sorted(glob.glob(os.path.join(root, "workflows", "*", "journal.jsonl"))):
        started, results = journal(path)
        folder = os.path.dirname(path)
        for key, (label, agent) in started.items():
            log = os.path.join(folder, "agent-%s.jsonl" % agent)
            if max(mtime(log), mtime(path) if key in results else 0) < since:
                continue
            result = results.get(key)
            status = result.get("status") if isinstance(result, dict) else None
            note = ""
            if key in results:
                note = " (no result)" if result is None else " (%s)" % status if status in ("failed", "blocked") else ""
            out.append({"id": os.path.basename(folder) + ":" + str(key), "label": label, "log": log,
                        "done": key in results, "note": note})
    for path in sorted(glob.glob(os.path.join(root, "agent-*.meta.json"))):
        log = path[:-len(".meta.json")] + ".jsonl"
        if max(mtime(log), mtime(path)) < since:
            continue
        meta = load(path)
        if isinstance(meta, dict):
            out.append({"id": os.path.basename(path), "label": meta.get("description") or "agent",
                        "log": log, "done": bool(meta.get("finished")), "note": ""})
    return out


def commits(repo, since):
    """Subjects committed on any local branch after `since`, newest first; None when git failed."""
    try:
        run = subprocess.run(["git", "-C", repo, "log", "--branches", "--since=@%d" % (since + 1),
                              "--format=%s"], capture_output=True, text=True, timeout=GIT_TIMEOUT,
                             encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    return run.stdout.splitlines() if run.returncode == 0 else None


def save(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path)


def start(args, now):
    try:
        asked = minutes(args.every)
    except ValueError:
        print("error: not a time: %s" % args.every, file=sys.stderr)
        return 2
    if not 0 < asked < float("inf"):
        print("error: the time must be above zero", file=sys.stderr)
        return 2
    every = nearest(asked)
    state_path = os.path.abspath(args.state)
    os.makedirs(os.path.dirname(state_path), exist_ok=True)
    session = args.session or find_session()
    repos = list(dict.fromkeys(os.path.abspath(r) for r in args.repo))
    stamp = now.timestamp()
    save(state_path, {"every": every, "started": stamp, "last": stamp, "count": 0, "quiet": 0,
                      "repos": repos, "session": session,
                      "seen": [a["id"] for a in agents(session, stamp - SILENT) if a["done"]]})
    copy = os.path.join(os.path.dirname(state_path), "progress.py")
    if os.path.realpath(__file__) != os.path.realpath(copy):
        shutil.copyfile(os.path.realpath(__file__), copy)
    print("every=%d" % every)
    if every != asked:
        print("asked=%g" % asked)
    print("cron=%s" % cron(every, now))
    print("tick=python3 '%s' tick --state '%s'" % (copy, state_path))
    print("session=%s" % ("found" if session else "none"))
    return 0


def tick(args, now):
    state = load(args.state)
    if not isinstance(state, dict) or "last" not in state:
        print("no state: write the update from the conversation alone")
        return 0
    stamp, last = now.timestamp(), state["last"]
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        logs = list(pool.map(lambda r: commits(r, last), state["repos"]))
    found = agents(state["session"], state["started"] - SILENT)
    seen = set(state["seen"])
    fresh = [a for a in found if a["done"] and a["id"] not in seen]
    live = [a for a in found if not a["done"]]
    silent = [a for a in live if stamp - mtime(a["log"]) >= SILENT]

    news = []
    done = []
    for repo, subjects in zip(state["repos"], logs):
        if subjects:
            named = ", ".join(short(s) for s in subjects[:MAX_SUBJECTS])
            done.append("%s %d (%s)" % (os.path.basename(repo), len(subjects), named))
    if done:
        news.append("commits: " + capped(done))
    if fresh:
        news.append("finished: " + capped([short(a["label"]) + a["note"] for a in fresh]))

    state["count"] += 1
    state["quiet"] = 0 if news else state["quiet"] + 1
    print("update %d at %s, %d min since the last one" % (
        state["count"], now.strftime("%H:%M"), round((stamp - last) / 60)))
    print("\n".join(news) if news else "nothing new (%d in a row)" % state["quiet"])
    running = []
    for a in live:
        if a not in silent:
            begun = born(a["log"])
            running.append(short(a["label"]) + (" %d min" % ((stamp - begun) / 60) if begun else ""))
    if running:
        print("running: " + capped(running))
    if silent:
        print("silent for an hour or more, stopped or stuck: " + capped([short(a["label"]) for a in silent]))
    unread = [os.path.basename(r) for r, s in zip(state["repos"], logs) if s is None]
    if unread:
        print("not read: " + capped(unread, ", "))

    state["last"] = stamp
    state["seen"] = sorted(seen | {a["id"] for a in fresh})
    save(args.state, state)
    return 0


def main(argv=None, now=None):
    parser = argparse.ArgumentParser(prog="progress.py")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("start")
    s.add_argument("--state", required=True)
    s.add_argument("--every", default=str(DEFAULT_MINUTES))
    s.add_argument("--repo", action="append", default=[])
    s.add_argument("--session")
    t = sub.add_parser("tick")
    t.add_argument("--state", required=True)
    args = parser.parse_args(argv)
    now = now or datetime.datetime.fromtimestamp(time.time())
    return start(args, now) if args.command == "start" else tick(args, now)


if __name__ == "__main__":
    sys.exit(main())
