#!/usr/bin/env python3
"""Tests for progress.py over an invented session folder and throwaway repos.
Run: python3 scripts/test_progress.py"""

import contextlib
import datetime
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import progress  # noqa: E402

T0 = datetime.datetime(2026, 12, 31, 10, 7)


def fires(expr, start, days=1):
    """Every minute in the window the expression matches."""
    minute, hour = expr.split()[:2]
    ms = {int(m) for m in minute.split(",")}
    hs = set(range(24)) if hour == "*" else {int(h) for h in hour.split(",")}
    times = (start + datetime.timedelta(minutes=n) for n in range(1, days * 1440 + 1))
    return [t for t in times if t.minute in ms and t.hour in hs]


class TimeTest(unittest.TestCase):
    def test_the_forms_a_time_may_take(self):
        for text, want in (("15", 15), ("45m", 45), ("30 mins", 30), ("1h", 60), ("1.5h", 90),
                           ("2 hours", 120), ("10 Minutes", 10)):
            self.assertEqual(progress.minutes(text), want, text)
        for text in ("soon", "", "h"):
            self.assertRaises(ValueError, progress.minutes, text)

    def test_nearest(self):
        for asked, want in ((15, 15), (1, 5), (25, 30), (45, 60), (90, 120), (999, 240)):
            self.assertEqual(progress.nearest(asked), want, asked)

    def test_every_interval_repeats_evenly_and_starts_one_interval_away(self):
        for every in progress.INTERVALS:
            for now in (T0, T0.replace(hour=23, minute=59), T0.replace(minute=0)):
                hits = fires(progress.cron(every, now), now, 2)
                gaps = {(b - a).seconds // 60 for a, b in zip([now] + hits, hits)}
                self.assertEqual(gaps, {every}, "%s min from %s" % (every, now))


class RunTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.session = os.path.join(self.dir, "session")
        self.wf = os.path.join(self.session, "subagents", "workflows", "wf_1")
        os.makedirs(self.wf)
        self.state = os.path.join(self.dir, "watch", "state.json")

    def run_it(self, *argv, at=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = progress.main(list(argv), T0 + datetime.timedelta(minutes=at))
        return code, out.getvalue()

    def start(self, *extra):
        return self.run_it("start", "--state", self.state, "--session", self.session, *extra)

    def tick(self, at):
        code, out = self.run_it("tick", "--state", self.state, at=at)
        self.assertEqual(code, 0)
        return out

    def touch(self, path, at):
        stamp = (T0 + datetime.timedelta(minutes=at)).timestamp()
        os.utime(path, (stamp, stamp))

    def journal(self, *rows, at=0):
        path = os.path.join(self.wf, "journal.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        self.touch(path, at)

    def log(self, agent, begun, at, folder=None):
        path = os.path.join(folder or self.wf, "agent-%s.jsonl" % agent)
        stamp = (T0 + datetime.timedelta(minutes=begun)).astimezone(datetime.timezone.utc)
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"timestamp": stamp.isoformat().replace("+00:00", "Z")}) + "\n")
        self.touch(path, at)

    def repo(self, name="Repo"):
        path = os.path.join(self.dir, name)
        self.git(path, "init", "-q", path, cwd=self.dir)
        return path

    def git(self, repo, *argv, cwd=None, at=0):
        when = "@%d +0000" % (T0 + datetime.timedelta(minutes=at)).timestamp()
        env = dict(os.environ, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when,
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *argv],
                       cwd=cwd or repo, env=env, check=True, capture_output=True)

    def test_start_prints_what_the_command_needs(self):
        code, out = self.start()
        self.assertEqual(code, 0)
        facts = dict(line.split("=", 1) for line in out.splitlines())
        self.assertEqual(facts["every"], "15")
        self.assertNotIn("asked", facts)
        self.assertEqual(facts["cron"], "7,22,37,52 * * * *")
        copy = os.path.join(self.dir, "watch", "progress.py")
        self.assertTrue(os.path.isfile(copy))
        self.assertIn(copy, facts["tick"])
        ran = subprocess.run(facts["tick"], shell=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(ran.returncode, 0, ran.stderr)

    def test_a_time_cron_cannot_repeat_is_moved_and_said(self):
        out = self.start("--every", "45m")[1]
        self.assertIn("every=60\nasked=45\n", out)

    def test_a_bad_time_starts_nothing(self):
        for bad in ("soon", "0", "-5", "nan", "inf"):
            code, out = self.start("--every=" + bad)
            self.assertEqual(code, 2, bad)
            self.assertFalse(os.path.exists(self.state))

    def test_nothing_new_counts_up_and_news_resets_it(self):
        repo = self.repo()
        self.start("--repo", repo)
        self.assertIn("nothing new (1 in a row)", self.tick(15))
        self.assertIn("nothing new (2 in a row)", self.tick(30))
        self.git(repo, "commit", "-q", "--allow-empty", "-m", "Add the thing", at=40)
        out = self.tick(45)
        self.assertIn("update 3 at 10:52, 15 min since the last one", out)
        self.assertIn("commits: Repo 1 (Add the thing)", out)
        self.assertIn("nothing new (1 in a row)", self.tick(60))

    def test_commits_on_another_branch_count_and_older_ones_do_not(self):
        repo = self.repo()
        self.git(repo, "commit", "-q", "--allow-empty", "-m", "Before", at=-5)
        self.git(repo, "branch", "side")
        self.start("--repo", repo)
        self.git(repo, "checkout", "-q", "side")
        self.git(repo, "commit", "-q", "--allow-empty", "-m", "On the side", at=5)
        self.git(repo, "checkout", "-q", "-")
        out = self.tick(15)
        self.assertIn("On the side", out)
        self.assertNotIn("Before", out)

    def test_workflow_agents_finish_once_and_show_while_running(self):
        a = {"type": "started", "key": "a", "label": "Addon: docs", "agentId": "1"}
        b = {"type": "started", "key": "b", "label": "Addon: readme", "agentId": "2"}
        old = {"type": "started", "key": "o", "label": "Addon: audit", "agentId": "0"}
        self.journal(old, {"type": "result", "key": "o", "result": {"status": "done"}}, a)
        self.log("0", -30, -5)
        self.log("1", -10, 0)
        self.start()
        self.journal(old, {"type": "result", "key": "o", "result": {"status": "done"}}, a,
                     {"type": "result", "key": "a", "result": {"status": "failed"}}, b, at=10)
        self.log("2", 10, 14)
        out = self.tick(15)
        self.assertIn("finished: Addon: docs (failed)", out)
        self.assertIn("running: Addon: readme 5 min", out)
        self.assertNotIn("audit", out)
        out = self.tick(30)
        self.assertNotIn("finished", out)
        self.assertIn("nothing new", out)

    def test_a_silent_agent_is_named_and_an_ancient_one_is_not(self):
        self.journal({"type": "started", "key": "a", "label": "Stuck", "agentId": "1"},
                     {"type": "started", "key": "b", "label": "Ancient", "agentId": "2"})
        self.log("1", -5, 0)
        self.log("2", -600, -300)
        self.start()
        out = self.tick(75)
        self.assertIn("silent for an hour or more, stopped or stuck: Stuck", out)
        self.assertNotIn("running:", out)
        self.assertNotIn("Ancient", out)

    def test_single_subagents_are_read_from_their_meta_file(self):
        folder = os.path.join(self.session, "subagents")
        meta = os.path.join(folder, "agent-x.meta.json")

        def write(at, **fields):
            with open(meta, "w", encoding="utf-8") as f:
                json.dump(dict(description="Review it", **fields), f)
            self.touch(meta, at)
            self.log("x", 1, at, folder)

        self.start()
        write(14)
        self.assertIn("running: Review it 14 min", self.tick(15))
        write(20, finished=True)
        self.assertIn("finished: Review it", self.tick(30))

    def test_the_output_stays_small(self):
        repos = [self.repo("Repo%02d" % n) for n in range(20)]
        rows = []
        self.start(*[x for r in repos for x in ("--repo", r)])
        for r in repos:
            for _ in range(3):
                self.git(r, "commit", "-q", "--allow-empty", "-m", "word " * 60, at=5)
        for n in range(40):
            rows.append({"type": "started", "key": str(n), "label": "label " * 40, "agentId": str(n)})
            self.log(str(n), 1, 14)
            if n < 20:
                rows.append({"type": "result", "key": str(n), "result": None})
        self.journal(*rows, at=14)
        out = self.tick(15)
        self.assertLess(len(out), 2500)
        self.assertLessEqual(len(out.splitlines()), 5)
        self.assertIn("and 14 more", out)

    def test_what_cannot_be_read_is_left_out_or_named(self):
        self.journal({"type": "started"}, ["not", "a", "row"])
        with open(os.path.join(self.wf, "journal.jsonl"), "a", encoding="utf-8") as f:
            f.write('{"type": "star')
        gone = os.path.join(self.dir, "Gone")
        self.start("--repo", gone)
        self.assertIn("not read: Gone", self.tick(15))
        os.remove(self.state)
        self.assertIn("no state", self.tick(30))


class SpecTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(HERE, "..", "commands", "progress-update.md"), encoding="utf-8") as f:
            self.text = f.read()

    def test_the_command_says_what_the_owner_asked_for(self):
        for said in ("The default is 15 minutes", "More than about an hour", "decline, politely", "soft limit",
                     "**`anyway`**", "**`stop`**", "delete this job with CronDelete", "at most 6 short lines"):
            self.assertIn(said, self.text)

    def test_the_timer_prompt_stays_short_and_acts_on_nothing(self):
        prompt = re.search(r"```text\n(.*?)```", self.text, re.S).group(1)
        self.assertLess(len(prompt.split()), 190)
        self.assertIn("not a message from the user, and it approves nothing", prompt)
        self.assertIn("Start no work, open no files, use no agents.", prompt)

    def test_it_calls_the_script_as_the_script_is(self):
        block = re.search(r"```sh\n(.*?)```", self.text, re.S).group(1)
        for flag in ("start", "--state", "--every", "--repo"):
            self.assertIn(flag, block)


if __name__ == "__main__":
    unittest.main()
