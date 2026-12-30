#!/usr/bin/env python3
"""Tests for scripts/prerelease.py. Run: python3 scripts/test_prerelease.py

Each end-to-end case builds a throwaway addon repo (and a throwaway LibKa0s remote) with git, so
nothing touches the network or a real checkout: the standard version is passed with
--standard-version or read from a file:// URL, and the LibKa0s tags come from a local remote.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
SCRIPT = os.path.join(HERE, "prerelease.py")
sys.path.insert(0, HERE)
import prerelease  # noqa: E402

ROSTER = """# Roster

## In-scope addons

| Addon | Folder | Repository | Clients | Launcher |
|---|---|---|---|---|
| Ka0s Fixture | `../../Fixture/` | https://github.com/someone/Fixture | Retail · Forever | Enabled |
| Ka0s Solo | `../../Solo/` | https://github.com/someone/Solo | Retail | Enabled |
"""

TOC = """## Interface: 120107, 16001
## Title: Ka0s Fixture
## Version: 1.0.0
## X-Standard: https://github.com/tusharsaxena/WowAddonStandards

core\\Database.lua
"""

README = """# Fixture (Retail and Forever)

![Interface](https://img.shields.io/badge/Midnight-12.1.7-purple)
![Interface](https://img.shields.io/badge/Forever-1.60.1-brown)
![Standard](https://img.shields.io/badge/Ka0s-WoW_Addon_Standard-yellow)

## Version History

| Version | Date | Highlights |
| --- | --- | --- |
| 1.0.0 | 2026-12-01 | - First |
"""

BARE_STANDARD = "![Standard](https://img.shields.io/badge/Ka0s-WoW_Addon_Standard-yellow)"
LINKED_ROW = """<br>
[![License](https://img.shields.io/badge/License-MIT-orange)](LICENSE)
[%s](https://github.com/tusharsaxena/WowAddonStandards)
[![Tests](https://img.shields.io/badge/Tests-1238%%2F1238_passing-green)](docs/automated-tests/RESULTS.md)""" % BARE_STANDARD

CLAUDE = """# CLAUDE.md

## Standards compliance (read first)

Bundles [LibKa0s](https://github.com/tusharsaxena/LibKa0s) v1.9.0 (MIT).
"""

SMOKE_V1 = """# Smoke tests

Record the outcome on the check's `Result:` line.

## INSTALL

- **OLD-1. An old check.** Do a thing. Result:
- **OLD-2. A passed check.** Do it.
  Result: pass (owner-marked 2026-10-10)

## Table

| ID | Check | Result |
|---|---|---|
| TAB-1 | A row. | pass |
| TAB-2 | Another row. | |
"""

PKGMETA = """package-as: Fixture

ignore:
  - docs
  - tests   # dev only
  - "*.bak"
  - CLAUDE.md
"""


def g(repo, *args, env_date=None):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    if env_date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = env_date
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True,
                          env=env).stdout


def write(repo, rel, text):
    path = os.path.join(repo, rel)
    os.makedirs(os.path.dirname(path) or repo, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def commit(repo, msg, date="2026-12-10T12:00:00+00:00"):
    g(repo, "add", "-A")
    g(repo, "commit", "-q", "-m", msg, env_date=date)
    return g(repo, "rev-parse", "HEAD").strip()


class ClassifyResultTest(unittest.TestCase):
    def test_states(self):
        c = prerelease.classify_result
        self.assertEqual(c(""), "blank")
        self.assertEqual(c("  "), "blank")
        # releasing-§2, *A `Result:` line's state*: the opening words decide, case ignored, after
        # optional markdown and a client label.
        for v in ("pass", "PASS (owner, 2026-11-24)", "Passed (owner, 2026-11-02)",
                  "pass (owner-marked 2026-12-16)", "ruled passed (owner, 2026-12-24)",
                  "Owner reported pass, 2026-11-20", "passed on Retail and Forever",
                  "**pass** (owner, 2026-12-20)", "*Passed (owner, 2026-12-01)*",
                  "Retail: pass (owner, 2026-12-20)", "forever: Ruled passed (owner, 2026-12-21)"):
            self.assertEqual(c(v), "cleared", v)
        for v in ("pending", "owed", "not run", "not yet run", "ok", "OK (owner)",
                  "2026-10-21, pass (the owner's run)", "the owner says pass", "no failures, pass",
                  "passes", "bypassed", "the bar drew twice", "WoW Forever: pass"):
            self.assertEqual(c(v), "blank", v)
        for v in ("Failed: the bar did not draw", "fail (owner, 2026-12-20)", "**FAIL** twice",
                  "Retail: failed"):
            self.assertEqual(c(v), "failed", v)
        for v in ("retired", "Superseded before it ran", "Retired 2026-12-20 (now NEW-3)",
                  "Forever: retired"):
            self.assertEqual(c(v), "retired", v)
        # Words that used to count anywhere on the line count only as its opening.
        self.assertEqual(c("owed; it failed last round"), "blank")
        self.assertEqual(c("see note: retired in round 2"), "blank")

    def test_one_line_holding_a_part_per_client(self):
        c = prerelease.classify_result
        both = "Retail: pass (owner, 2026-12-20); Forever: pass (owner, 2026-12-21)"
        self.assertEqual(c(both), "cleared")
        self.assertEqual(c("Retail: pass (owner, 2026-12-20); Forever: owed"), "blank")
        self.assertEqual(c("Retail: pass (owner, 2026-12-20); Forever: fail"), "failed")
        self.assertEqual(c("Retail: retired; Forever: retired"), "retired")
        row = prerelease.result_row(None, both)
        self.assertEqual(row["date"], "2026-12-20")
        self.assertEqual(row["clients"], [
            {"client": "Retail", "state": "cleared", "date": "2026-12-20"},
            {"client": "Forever", "state": "cleared", "date": "2026-12-21"}])
        self.assertNotIn("clients", prerelease.result_row(None, "pass (owner, 2026-12-20)"))
        self.assertIsNone(prerelease.result_row(None, "pass")["date"])


class ParseSmokeTest(unittest.TestCase):
    def test_bullets_tables_and_dual_results(self):
        text = SMOKE_V1 + """
## Both clients

- **DUAL-1. Loads on each client.**
  Result (Retail): pass 2026-12-20
  Result (WoW Forever):
**BARE-3. A check with no bullet.** Do it. Result: pending

### Notes

Text naming a `Result:` line, outside any check.
"""
        checks = prerelease.parse_smoke(text)
        self.assertEqual(list(checks), ["OLD-1", "OLD-2", "TAB-1", "TAB-2", "DUAL-1", "BARE-3"])
        self.assertEqual(checks["OLD-1"]["results"][0]["state"], "blank")
        self.assertEqual(checks["OLD-2"]["results"][0]["state"], "cleared")
        self.assertEqual([r["state"] for r in checks["TAB-1"]["results"]], ["cleared"])
        self.assertEqual([r["state"] for r in checks["TAB-2"]["results"]], ["blank"])
        self.assertEqual([(r["label"], r["state"]) for r in checks["DUAL-1"]["results"]],
                         [("Retail", "cleared"), ("WoW Forever", "blank")])
        self.assertEqual(prerelease.check_state(checks["DUAL-1"]), "blank")
        self.assertEqual(checks["BARE-3"]["results"][0]["state"], "blank")

    def test_escaped_pipe_in_a_cell_and_the_word_result_in_step_text(self):
        # KickCD SREV-1 (an escaped \| inside a step cell) and PrettyChat PANEL-32 (step text saying
        # "in the Result:"), 2026-12-25: neither may read as a blank Result.
        text = """| Id | Steps | Expected | Result |
|---|---|---|---|
| ESC-1 | The strip reads **A \\| B \\| C**. | It does. | owner reported pass (2026-12-25) |
- **WORD-1. Timings.** Note the figures. Write them in the Result: the first under 50 ms.
  Result: owner reported pass (2026-12-25)
- **INLINE-1. A bullet whose Result sits at its end.** Do it. Result: pass 2026-12-25
"""
        checks = prerelease.parse_smoke(text)
        self.assertEqual([(r["value"], r["state"]) for r in checks["ESC-1"]["results"]],
                         [("owner reported pass (2026-12-25)", "cleared")])
        self.assertEqual([r["state"] for r in checks["WORD-1"]["results"]], ["cleared"])
        self.assertEqual([r["state"] for r in checks["INLINE-1"]["results"]], ["cleared"])

    def test_id_forms(self):
        text = """| ID | Check | Result |
|---|---|---|
| SM-CT-L12 | A letter run into the number | pass |
| SM-CT-PL1 | Two letters | |
| SM-CT-RM94 | Two letters, two digits | pass |
| R4-CT-SM9 | A digit in the theme | pass |
| INSTALL-12 | A plain number | pass |
| SM-CT-LG-3 | A hyphenated theme | pass |
| PANEL-12a | A suffixed number | pass |
| SM-CT-RM | No number | pass |
| Retail | Not an id | pass |

- **SM-CT-IC7. A bullet whose letters run into the number.** Result: pass
- **SM-CT-LG-4a. A bullet with a hyphenated theme and a suffix.** Result: pass
- **Note-1.** Not an id (lower case). Result: pass
- **SM-CT.** Not an id (no number). Result: pass
"""
        checks = prerelease.parse_smoke(text)
        self.assertEqual(list(checks), ["SM-CT-L12", "SM-CT-PL1", "SM-CT-RM94", "R4-CT-SM9", "INSTALL-12",
                                        "SM-CT-LG-3", "PANEL-12a", "SM-CT-IC7", "SM-CT-LG-4a"])
        self.assertEqual(checks["SM-CT-PL1"]["results"][0]["state"], "blank")
        self.assertEqual(checks["SM-CT-RM94"]["results"][0]["state"], "cleared")
        self.assertEqual(checks["SM-CT-IC7"]["results"][0]["state"], "cleared")

    def test_index_ranges_and_backticked_mentions_are_not_checks(self):
        text = """| ID range | Theme |
|---|---|
| INSTALL-1 – 14 | Install |

- **ONE-1. A check.** It names the `Result:` line in passing. Result: pass
"""
        checks = prerelease.parse_smoke(text)
        self.assertEqual(list(checks), ["ONE-1"])
        self.assertEqual([r["state"] for r in checks["ONE-1"]["results"]], ["cleared"])

    def test_wrapped_result_takes_the_next_line(self):
        text = """- **WRAP-1. A check whose Result wraps.** Do it. Result:
pass (owner, 2026-11-24)
- **WRAP-2. A blank Result with a note under it.** Do it. Result:
  *Note 2026-12-22:* the header moved.
- **WRAP-3. A blank Result, then a blank line.** Result:

pass written in a later paragraph
- **WRAP-4. Two client lines.**
  Result (Retail):
  Result (WoW Forever): pass
"""
        checks = prerelease.parse_smoke(text)
        self.assertEqual(checks["WRAP-1"]["results"][0]["value"], "pass (owner, 2026-11-24)")
        self.assertEqual(prerelease.check_state(checks["WRAP-1"]), "cleared")
        self.assertEqual(prerelease.check_state(checks["WRAP-2"]), "blank")
        self.assertEqual(prerelease.check_state(checks["WRAP-3"]), "blank")
        self.assertEqual([(r["label"], r["state"]) for r in checks["WRAP-4"]["results"]],
                         [("Retail", "blank"), ("WoW Forever", "cleared")])

    def test_per_client_result_matrix_merges_with_the_bullet(self):
        text = """- **ANCHOR-1. Free on screen.** Do it.
- **ANCHOR-2. On a frame.** Do it.
- **ANCHOR-3. A third.** Do it. Result: pass (owner-marked 2026-12-16)

| Check | Mode | Retail result | WoW Forever result |
|---|---|---|---|
| ANCHOR-1 | `screen` | PASS (owner, 2026-11-24) | PASS (owner, 2026-11-24) |
| ANCHOR-2 | `frame` | PASS (owner, 2026-11-24) | |
| ANCHOR-3 | `frame`, ElvUI | | |

| ID | Origin | Why it is owed |
|---|---|---|
| ANCHOR-1, ANCHOR-2 | a note | so any earlier result is cleared |
| ANCHOR-2 | a note | so any earlier result is cleared |
"""
        checks = prerelease.parse_smoke(text)
        self.assertEqual([(r["label"], r["state"]) for r in checks["ANCHOR-1"]["results"]],
                         [("Retail", "cleared"), ("WoW Forever", "cleared")])
        self.assertEqual(prerelease.check_state(checks["ANCHOR-1"]), "cleared")
        self.assertEqual(prerelease.check_state(checks["ANCHOR-2"]), "blank")
        # The bullet's pass and the matrix's blank cells disagree: the blank is kept, never dropped.
        self.assertEqual(prerelease.check_state(checks["ANCHOR-3"]), "blank")
        self.assertEqual(len(checks["ANCHOR-2"]["results"]), 2)

    def test_retired_check_with_no_result_line(self):
        text = """- **SLASH-15 – 24. Retired 2026-10-23: now in [SIM](#sim).** The sim verb's row.
- **PANEL-8. The tab strips.** *Superseded, not a live step.* It described the old strips.
- **TREE-5.** Retired in v0.2.0 (the tab is gone).
- **SLASH-9. Retired reset words answer.** `/kcd reset general` answers.
- **MACRO-14. Drums.** With only a superseded, capped drum in bags it resolves.
"""
        checks = prerelease.parse_smoke(text)
        states = {cid: prerelease.check_state(c) for cid, c in checks.items()}
        # releasing-§2 reads a retirement from a Result line only: an id line's mark is kept as a
        # hint, and the check still has no Result line.
        self.assertEqual(set(states.values()), {"no-result-line"})
        marks = {cid: c["retired_mark"] for cid, c in checks.items()}
        self.assertEqual(marks, {"SLASH-15": True, "PANEL-8": True, "TREE-5": True,
                                 "SLASH-9": False, "MACRO-14": False})
        retired = prerelease.parse_smoke("- **TREE-6.** Retired in v0.2.0. Result: retired (2026-12-01)\n")
        self.assertEqual(prerelease.check_state(retired["TREE-6"]), "retired")

    def test_opening_line_leaves_out_the_result(self):
        a = prerelease.parse_smoke("- **ED-1. A check.** Do it. Result:\n| TAB-1 | A row. | pass |\n")
        b = prerelease.parse_smoke("- **ED-1. A check.** Do it. Result: pass (owner, 2026-12-20)\n")
        self.assertEqual(a["ED-1"]["opening"], b["ED-1"]["opening"])
        t1 = prerelease.parse_smoke("| ID | Check | Result |\n|---|---|---|\n| TAB-1 | A row. | pass |\n")
        t2 = prerelease.parse_smoke("| ID | Check | Result |\n|---|---|---|\n| TAB-1 | A row. | |\n")
        t3 = prerelease.parse_smoke("| ID | Check | Result |\n|---|---|---|\n| TAB-1 | A new row. | |\n")
        self.assertEqual(t1["TAB-1"]["opening"], t2["TAB-1"]["opening"])
        self.assertNotEqual(t1["TAB-1"]["opening"], t3["TAB-1"]["opening"])

    def test_crlf_text(self):
        checks = prerelease.parse_smoke("- **CR-1. A check.** Result: pass\r\n- **CR-2. B.** Result:\r\n")
        self.assertEqual([prerelease.check_state(c) for c in checks.values()], ["cleared", "blank"])


class HelpersTest(unittest.TestCase):
    def test_bump(self):
        self.assertEqual(prerelease.bump("2.1.0", "patch"), "2.1.1")
        self.assertEqual(prerelease.bump("2.1.3", "minor"), "2.2.0")
        self.assertEqual(prerelease.bump("2.1.3", "major"), "3.0.0")
        self.assertIsNone(prerelease.bump("2.1.3", "none"))
        self.assertIsNone(prerelease.bump(None, "patch"))

    def test_dotted_interface(self):
        self.assertEqual(prerelease.dotted(120107), "12.1.7")
        self.assertEqual(prerelease.dotted(16001), "1.60.1")

    def test_pkgmeta_ignores(self):
        got = prerelease.pkgmeta_ignores(PKGMETA + "enable-nolib-creation: no\n")
        self.assertEqual(got, ["docs", "tests", "*.bak", "CLAUDE.md"])
        self.assertTrue(prerelease.ignored("docs/smoke-tests.md", got))
        self.assertTrue(prerelease.ignored("core/x.bak", got))
        self.assertFalse(prerelease.ignored("core/Database.lua", got))
        self.assertFalse(prerelease.ignored("docsy/x.lua", got))


@unittest.skipUnless(shutil.which("git"), "git not found")
class EndToEndTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = self.tmp.name
        self.roster = os.path.join(base, "ADDONS.md")
        write(base, "ADDONS.md", ROSTER)
        # A LibKa0s remote whose tags only sort right by version: v1.10.0 is newer than v1.9.0.
        self.lib = os.path.join(base, "LibKa0s")
        os.makedirs(self.lib)
        g(self.lib, "init", "-q")
        write(self.lib, "x.txt", "x")
        commit(self.lib, "lib")
        for t in ("v1.9.0", "v1.10.0", "v1.2.0"):
            g(self.lib, "tag", t)
        self.repo = os.path.join(base, "Fixture")
        os.makedirs(self.repo)
        g(self.repo, "init", "-q", "-b", "master")
        files = {
            "Fixture.toc": TOC, "README.md": README, "CLAUDE.md": CLAUDE, ".pkgmeta": PKGMETA,
            "docs/smoke-tests.md": SMOKE_V1,
            "docs/midnight-quirks.md": "<!-- BEGIN VENDORED: quirks catalog v2.100.0 (source: x) -->\n",
            "docs/forever-quirks.md": "<!-- BEGIN VENDORED: forever quirks catalog v2.100.0 (source: x) -->\n",
            "defaults/Profile.lua": "local D = {\n    alpha = 1,\n    scale = 1,\n}\n",
            "core/Database.lua": "NS.SCHEMA_VERSION = 1\n",
            "core/Frame.lua": "local f = CreateFrame('Frame')\n",
        }
        for rel, text in files.items():
            write(self.repo, rel, text)
        self.c0 = commit(self.repo, "init", "2026-12-01T12:00:00+00:00")
        g(self.repo, "tag", "1.0.0-release")
        g(self.repo, "tag", "0.9.0-release", self.c0)
        g(self.repo, "tag", "v0.1.0", self.c0)

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, *extra, repo=None):
        args = [sys.executable, SCRIPT, "--repo", repo or self.repo, "--roster", self.roster,
                "--libka0s-remote", self.lib, *extra]
        if "--standard-url" not in extra and "--no-network" not in extra:
            args += ["--standard-version", "2.100.0"]
        r = subprocess.run(args, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_clean_tag_and_nothing_since(self):
        d = self.run_script()
        self.assertEqual(d["tag"]["name"], "1.0.0-release")
        self.assertEqual(d["tag"]["date"], "2026-12-01")
        self.assertTrue(d["tag"]["ancestor_of_head"])
        self.assertEqual(d["commits_since_tag"], 0)
        self.assertEqual(d["roster"]["clients"], "retail+forever")
        self.assertEqual(d["roster"]["slug"], "someone/Fixture")
        self.assertEqual(d["branch"]["current"], "master")
        self.assertEqual(d["branch"]["dirty"], [])
        self.assertEqual(d["smoke"]["blocking"], [])
        self.assertEqual(sorted(d["smoke"]["older_open"]), ["OLD-1", "TAB-2"])
        self.assertEqual(d["libka0s"]["vendored"], "1.9.0")
        self.assertEqual(d["libka0s"]["line"], "CLAUDE.md:5")
        self.assertEqual(d["libka0s"]["newest"], "1.10.0")
        self.assertIs(d["libka0s"]["current"], False)
        self.assertEqual(d["standard"]["places"],
                         {"toc_x_standard": True, "readme_badge": True, "claude_md": True})
        self.assertIs(d["standard"]["stamps_current"], True)
        self.assertEqual([q["expected"] for q in d["standard"]["quirks"]], [True, True])
        self.assertEqual(d["interface"]["tocs"][0]["numbers"], [120107, 16001])
        self.assertIs(d["interface"]["badges_match"], True)
        self.assertEqual(d["version"], {"toc": "1.0.0", "at_tag": "1.0.0", "readme_top": "1.0.0",
                                        "readme_top_date": "2026-12-01"})
        self.assertIsNone(d["proposal"]["level"])
        self.assertIs(d["schema"]["changed"], False)
        self.assertIs(d["pkgmeta"]["nothing_for_players"], True)  # no commit since the tag at all

    def test_changes_since_the_tag(self):
        # TAB-1's only change is its Result (not new: W1); TAB-2's check text changed (new: B8).
        smoke = SMOKE_V1.replace("| TAB-1 | A row. | pass |", "| TAB-1 | A row. | |").replace(
            "| TAB-2 | Another row. | |", "| TAB-2 | Another row, reworded. | |") + """
## New

- **NEW-1. A new check.** Result:
- **NEW-2. Another.** Result: ruled passed (owner, 2026-12-20)
"""
        write(self.repo, "docs/smoke-tests.md", smoke)
        commit(self.repo, "SM-1: smoke rows")
        write(self.repo, "defaults/Profile.lua", "local D = {\n    alpha = 1,\n    scale = 1,\n    glow = true,\n}\n")
        commit(self.repo, "FX-2: the glow")
        write(self.repo, "core/Frame.lua", "local f = CreateFrame('Frame')\nf:SetScript('OnUpdate', tick)\n")
        commit(self.repo, "FX-3: fix the frame tick")
        write(self.repo, "core/Database_Migrations.lua", "migrations[2] = function(db) end\n")
        write(self.repo, "core/Database.lua", "NS.SCHEMA_VERSION = 2\n")
        commit(self.repo, "FX-4: fix stored scale")
        d = self.run_script()
        self.assertEqual(d["commits_since_tag"], 4)
        since = {r["id"]: r for r in d["smoke"]["since_tag"]}
        self.assertEqual(set(since), {"NEW-1", "NEW-2", "TAB-2"})
        self.assertEqual(since["NEW-1"]["why"], "new since tag")
        self.assertEqual(since["TAB-2"]["why"], "id line changed since tag")
        self.assertEqual(sorted(d["smoke"]["blocking"]), ["NEW-1", "TAB-2"])
        self.assertEqual(sorted(d["smoke"]["older_open"]), ["OLD-1", "TAB-1"])
        p = d["proposal"]
        self.assertEqual((p["base"], p["level"], p["version"]), ("1.0.0", "minor", "1.1.0"))
        self.assertEqual([c["subject"] for c in p["set_by"]], ["FX-2: the glow"])
        self.assertIn("glow", p["set_by"][0]["why"])
        levels = {c["subject"]: c["level"] for c in p["commits"]}
        self.assertEqual(levels["SM-1: smoke rows"], "none")
        self.assertEqual(levels["FX-3: fix the frame tick"], "patch")
        s = d["schema"]
        self.assertIs(s["changed"], True)
        self.assertEqual((s["at_tag"]["value"], s["head"]["value"]), ("1", "2"))
        self.assertIn("core/Database_Migrations.lua", s["files_changed"])
        self.assertTrue(any("migrations[2]" in e for e in s["evidence"]))
        hot = {f["path"]: f for f in d["hot_paths"]["files"]}
        self.assertEqual(d["hot_paths"]["base"], {"kind": "tag", "ref": "1.0.0-release"})
        self.assertEqual(hot["core/Frame.lua"]["markers_in_diff"], ["OnUpdate"])
        self.assertNotIn("docs/smoke-tests.md", hot)

    def test_breaking_change_and_removed_key(self):
        write(self.repo, "defaults/Profile.lua", "local D = {\n    alpha = 1,\n}\n")
        commit(self.repo, "FX-5: drop scale", )
        d = self.run_script()
        self.assertEqual(d["proposal"]["level"], "patch")
        self.assertTrue(any("scale" in f for f in d["proposal"]["flags"]))
        write(self.repo, "core/Frame.lua", "-- v2\n")
        commit(self.repo, "FX-6: rename the slash verb\n\nBREAKING: /fx show is now /fx open")
        d = self.run_script()
        self.assertEqual((d["proposal"]["level"], d["proposal"]["version"]), ("major", "2.0.0"))

    def test_commit_words_trial_subjects(self):
        write(self.repo, "core/Frame.lua", "-- a\n")
        commit(self.repo, "PL-R-RangeMaster: MEASURE: open timers on the preset picker, band set "
                          "dialog and settings pages")
        write(self.repo, "core/Frame.lua", "-- b\n")
        commit(self.repo, "PL-R-KickCD: IDLE (X-7 + X-8, S-2): the first-run skin picker, the font "
                          "preload and the pixel snap leave the login and regen frames")
        write(self.repo, "core/Frame.lua", "-- c\n")
        commit(self.repo, "FX-10: tidy the frame\n\nNo new user features, no breaking changes. "
                          "Corrected, with the breaking change written down.")
        write(self.repo, "core/Frame.lua", "-- d\n")
        commit(self.repo, "FX-11: no breaking change to the slash table")
        p = self.run_script()["proposal"]
        self.assertEqual((p["level"], p["version"]), ("patch", "1.0.1"))
        self.assertEqual({c["level"] for c in p["commits"]}, {"patch"})
        write(self.repo, "core/Frame.lua", "-- e\n")
        commit(self.repo, "FX-12: rename the verb\n\nBREAKING CHANGE: /fx show is now /fx open")
        self.assertEqual(self.run_script()["proposal"]["level"], "major")

    def test_vendored_library_changes_are_hot_path_candidates(self):
        write(self.repo, "libs/LibKa0s/DebugLogTiming.lua",
              "watch.frame:SetScript(\"OnUpdate\", want and onUpdate or nil)\n")
        write(self.repo, "tests/test_x.lua", "-- OnUpdate\n")
        commit(self.repo, "RV-1: re-vendor LibKa0s")
        files = {f["path"]: f for f in self.run_script()["hot_paths"]["files"]}
        self.assertEqual(set(files), {"libs/LibKa0s/DebugLogTiming.lua"})
        self.assertIs(files["libs/LibKa0s/DebugLogTiming.lua"]["vendored"], True)
        self.assertEqual(files["libs/LibKa0s/DebugLogTiming.lua"]["markers_in_diff"], ["OnUpdate"])
        self.assertIs(files["libs/LibKa0s/DebugLogTiming.lua"]["debug_named"], True)
        write(self.repo, "core/Frame.lua", "f:SetScript(\"OnUpdate\", tick)\n")
        commit(self.repo, "FX-2: a ticker")
        files = {f["path"]: f for f in self.run_script()["hot_paths"]["files"]}
        self.assertIs(files["core/Frame.lua"]["debug_named"], False)

    def test_schema_derived_from_steps(self):
        steps = ("local SCHEMA_STEPS = {\n    { to = 1, apply = a },\n    { to = 2, apply = b },\n%s}\n"
                 "NS.SCHEMA_VERSION = SCHEMA_STEPS[#SCHEMA_STEPS] and SCHEMA_STEPS[#SCHEMA_STEPS].to or 0\n")
        write(self.repo, "core/Store.lua", steps % "")
        write(self.repo, "core/Database.lua", "-- the store lives in Store.lua\n")
        commit(self.repo, "DB-1: move the store")
        g(self.repo, "tag", "1.1.0-release")
        write(self.repo, "core/Store.lua", steps % "    { to = 3, apply = c },\n")
        commit(self.repo, "DB-2: fix the stored scale")
        s = self.run_script()["schema"]
        self.assertIs(s["changed"], True)
        self.assertEqual((s["at_tag"]["steps_max"], s["head"]["steps_max"]), (2, 3))
        self.assertIn("core/Store.lua", s["files_changed"])
        self.assertTrue(any("to = 3" in e for e in s["evidence"]))

    def test_retired_since_the_tag_does_not_block(self):
        smoke = SMOKE_V1.replace("- **OLD-1. An old check.** Do a thing. Result:",
                                 "- **OLD-1. Retired 2026-12-20: now NEW-3.** Do a thing. "
                                 "Result: retired (2026-12-20)")
        write(self.repo, "docs/smoke-tests.md", smoke + "- **GONE-1.** Retired in round 2.\n")
        commit(self.repo, "SM-2: retire OLD-1")
        sm = self.run_script()["smoke"]
        since = {r["id"]: r for r in sm["since_tag"]}
        self.assertEqual(since["OLD-1"]["why"], "id line changed since tag")
        self.assertEqual(since["OLD-1"]["state"], "retired")
        # An id line's mark with no `Result: retired` line is not a retirement (releasing-§2).
        self.assertEqual(since["GONE-1"]["state"], "no-result-line")
        self.assertIs(since["GONE-1"]["retired_mark"], True)
        self.assertEqual(sm["blocking"], ["GONE-1"])
        self.assertEqual(sm["older_open"], ["TAB-2"])

    def test_an_id_the_tag_carries_unparsed_is_not_new(self):
        # At the tag the table had no Result column, so the parser read no checks there;
        # the id was still in the file, so it is not new (releasing-§2).
        write(self.repo, "docs/smoke-tests.md",
              "| ID | Check |\n|---|---|\n| SM-CT-L12 | Open the console. |\n")
        commit(self.repo, "SM-3: an old-format table")
        g(self.repo, "tag", "1.1.0-release")
        write(self.repo, "docs/smoke-tests.md",
              "| ID | Check | Result |\n|---|---|---|\n| SM-CT-L12 | Open the console. | |\n"
              "| SM-CT-PL1 | A new check. | |\n")
        commit(self.repo, "SM-4: a Result column")
        sm = self.run_script()["smoke"]
        self.assertEqual([r["id"] for r in sm["since_tag"]], ["SM-CT-PL1"])
        self.assertEqual(sm["blocking"], ["SM-CT-PL1"])
        self.assertEqual(sm["older_open"], ["SM-CT-L12"])

    def test_docs_only_is_nothing_for_players(self):
        write(self.repo, "docs/notes.md", "notes\n")
        write(self.repo, "CLAUDE.md", CLAUDE + "\nMore.\n")
        commit(self.repo, "DOC-1: notes")
        d = self.run_script()
        self.assertIsNone(d["proposal"]["level"])
        self.assertIs(d["pkgmeta"]["nothing_for_players"], True)
        self.assertEqual(d["pkgmeta"]["player_files_changed"], [])

    def test_perf_bundle_after_the_tag_moves_the_base(self):
        write(self.repo, "core/Frame.lua", "f:SetScript('OnUpdate', a)\n")
        commit(self.repo, "FX-7: fix a")
        write(self.repo, "docs/perf-analysis/20261211-101010/report.md", "r\n")
        write(self.repo, "docs/perf-analysis/20261101-101010/report.md", "old\n")
        bundle = commit(self.repo, "PERF: capture")
        write(self.repo, "core/Other.lua", "RegisterEvent('UNIT_AURA')\n")
        commit(self.repo, "FX-8: fix b")
        h = self.run_script()["hot_paths"]
        self.assertEqual(h["newest_bundle"]["path"], "docs/perf-analysis/20261211-101010")
        self.assertEqual(h["base"], {"kind": "perf bundle", "ref": bundle})
        self.assertEqual([(f["path"], f["markers_in_diff"]) for f in h["files"]],
                         [("core/Other.lua", ["UNIT_AURA"])])

    def test_reads_head_not_the_working_tree(self):
        write(self.repo, "docs/smoke-tests.md", SMOKE_V1 + "- **DIRTY-1. Uncommitted.** Result:\n")
        d = self.run_script()
        self.assertNotIn("DIRTY-1", d["smoke"]["older_open"] + d["smoke"]["blocking"])
        self.assertEqual([l[3:] for l in d["branch"]["dirty"]], ["docs/smoke-tests.md"])

    def test_the_record_bundle_is_not_dirt(self):
        write(self.repo, "docs/pre-release-checklist/2026-12-25/00_SUMMARY.md", "Verdict: ready\n")
        d = self.run_script()
        self.assertEqual(d["branch"]["dirty"], [])
        self.assertEqual([l[3:] for l in d["branch"]["record"]], ["docs/pre-release-checklist/"])
        write(self.repo, "core/Other.lua", "local x = 1\n")
        self.assertEqual([l[3:] for l in self.run_script()["branch"]["dirty"]], ["core/Other.lua"])

    def test_no_release_tag(self):
        for t in ("1.0.0-release", "0.9.0-release"):
            g(self.repo, "tag", "-d", t)
        d = self.run_script()
        self.assertIsNone(d["tag"])
        self.assertEqual({r["why"] for r in d["smoke"]["since_tag"]}, {"no release tag"})
        self.assertEqual(sorted(d["smoke"]["blocking"]), ["OLD-1", "TAB-2"])
        self.assertIsNone(d["proposal"]["version"])
        self.assertIsNone(d["schema"]["changed"])

    def test_tag_order_is_by_version(self):
        write(self.repo, "core/Frame.lua", "-- a\n")
        commit(self.repo, "FX-9: fix")
        g(self.repo, "tag", "1.10.0-release")
        self.assertEqual(self.run_script()["tag"]["name"], "1.10.0-release")

    def test_stale_stamps_and_badges(self):
        write(self.repo, "README.md", README.replace("12.1.7", "12.1.5"))
        commit(self.repo, "DOC-2: badge")
        d = self.run_script("--standard-url", "file://" + self.write_std("2.101.0"))
        self.assertEqual(d["standard"]["current"], "2.101.0")
        self.assertIs(d["standard"]["stamps_current"], False)
        self.assertIs(d["interface"]["badges_match"], False)

    def test_a_linked_badge_row_reads_the_same(self):
        # documentation-§1 item 2: License, Standard and Tests are links from standard v2.151.0.
        write(self.repo, "README.md", README.replace(BARE_STANDARD, LINKED_ROW))
        commit(self.repo, "DOC-3: link the badges")
        d = self.run_script()
        self.assertIs(d["standard"]["places"]["readme_badge"], True)
        self.assertIs(d["interface"]["badges_match"], True)
        write(self.repo, "README.md", README.replace(BARE_STANDARD, LINKED_ROW.replace("![Standard]", "![Std]")))
        commit(self.repo, "DOC-4: lose the standard badge")
        self.assertIs(self.run_script()["standard"]["places"]["readme_badge"], False)

    def test_curseforge_published_from_the_toc_field(self):
        cf = self.run_script()["curseforge"]
        self.assertIs(cf["published"], False)
        self.assertEqual(cf["project_ids"], {"Fixture.toc": None})
        self.assertEqual(cf["comments"], {"Fixture.toc": None})
        write(self.repo, "Fixture.toc", TOC.replace(
            "## X-Standard", "# X-Curse-Project-ID: never published on CurseForge (a showroom)\n## X-Standard"))
        commit(self.repo, "FX-3: say why there is no project id")
        cf = self.run_script()["curseforge"]
        self.assertIs(cf["published"], False)
        self.assertEqual(cf["comments"]["Fixture.toc"], "never published on CurseForge (a showroom)")
        write(self.repo, "Fixture.toc", TOC.replace("## X-Standard", "## X-Curse-Project-ID: 123456\n## X-Standard"))
        commit(self.repo, "FX-4: the project exists")
        cf = self.run_script()["curseforge"]
        self.assertIs(cf["published"], True)
        self.assertEqual(cf["project_ids"], {"Fixture.toc": "123456"})

    def write_std(self, version):
        path = os.path.join(self.tmp.name, "STANDARDS.md")
        write(self.tmp.name, "STANDARDS.md", "# Ka0s WoW Addon Standard (v%s, 2026-12-24)\n" % version)
        return path

    def test_no_network_is_not_evaluated(self):
        d = self.run_script("--no-network")
        self.assertIsNone(d["libka0s"]["newest"])
        self.assertIn("not evaluated", d["libka0s"]["newest_error"])
        self.assertIsNone(d["libka0s"]["current"])
        self.assertIn("not evaluated", d["standard"]["current_error"])
        self.assertIsNone(d["standard"]["stamps_current"])

    def test_retail_only_addon_expects_one_quirks_file(self):
        solo = os.path.join(self.tmp.name, "Solo")
        shutil.copytree(self.repo, solo)
        d = self.run_script(repo=solo)
        self.assertEqual(d["roster"]["clients"], "retail")
        self.assertEqual([(q["file"], q["expected"]) for q in d["standard"]["quirks"]],
                         [("docs/midnight-quirks.md", True), ("docs/forever-quirks.md", False)])

    def test_refusals(self):
        r = subprocess.run([sys.executable, SCRIPT, "--repo", self.tmp.name], capture_output=True,
                           text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("not a git checkout", r.stderr)
        g(self.lib, "status")
        r = subprocess.run([sys.executable, SCRIPT, "--repo", self.lib], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no root .toc", r.stderr)


STD = "# Ka0s WoW Addon Standard (v%s, 2026-12-01)\n"
MANIFEST = {
    "schema": 1, "addon": "Fixture", "addonVersion": "1.0.0", "release": "1.1.0",
    "git": {"sha": None, "branch": "master", "dirty": False},
    "suites": {"lint": {"status": "pass"}, "tests": {"status": "pass", "failed": 0},
               "perf": {"status": "pass"},
               "complexity": {"status": "pass", "warnings": 0, "blindFiles": 0, "crashedFiles": 0}}}
CHAIN = "\n\nWow-Chain: wow-pre-release/%s\nCo-Authored-By: t <t@t>"
DAY = "2026-12-20"


class ReleaseCase(unittest.TestCase):
    """A throwaway addon with an origin, a LibKa0s remote, a standard checkout and a stand-in `gh`,
    walked through a release the way the chain walks it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = self.tmp.name
        self.std = os.path.join(base, "WowAddonStandards")
        os.makedirs(self.std)
        g(self.std, "init", "-q", "-b", "master")
        write(self.std, "standards/ADDONS.md", ROSTER)
        self.standard("2.100.0", "old rules\n")
        self.lib = os.path.join(base, "LibKa0s")
        os.makedirs(self.lib)
        g(self.lib, "init", "-q")
        write(self.lib, "x.txt", "x")
        commit(self.lib, "lib")
        g(self.lib, "tag", "v1.9.0")
        self.origin = os.path.join(base, "origin.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "master", self.origin], check=True)
        self.repo = os.path.join(base, "Fixture")
        os.makedirs(self.repo)
        g(self.repo, "init", "-q", "-b", "master")
        g(self.repo, "remote", "add", "origin", self.origin)
        for rel, text in {
                "Fixture.toc": TOC, "README.md": README, "CLAUDE.md": CLAUDE, ".pkgmeta": PKGMETA,
                "docs/smoke-tests.md": SMOKE_V1,
                "docs/midnight-quirks.md": "<!-- BEGIN VENDORED: quirks catalog v2.100.0 (source: x) -->\n",
                "docs/forever-quirks.md":
                    "<!-- BEGIN VENDORED: forever quirks catalog v2.100.0 (source: x) -->\n",
                "core/Const.lua": "local VERSION = \"1.0.0\"\nlocal X = 1\n",
                "libs/LibKa0s/A.lua": "return 1\n", "tests/run.lua": "-- 1\n",
                "tests/perf.lua": "-- p\n"}.items():
            write(self.repo, rel, text)
        commit(self.repo, "init", "2026-12-01T12:00:00+00:00")
        g(self.repo, "tag", "1.0.0-release")
        self.push("--tags")
        self.bin = os.path.join(base, "bin")
        self.gh("[]")

    # helpers

    def standard(self, version, preview, debug="debug rules\n", options="options rules\n"):
        write(self.std, "standards/STANDARDS.md", STD % version)
        write(self.std, "standards/standards/preview-mode.md", preview)
        write(self.std, "standards/standards/debug-logging.md", debug)
        write(self.std, "standards/standards/options-ui.md", options)
        commit(self.std, "standard " + version)
        self.version = version

    def gh(self, output):
        write(self.bin, "gh", "#!/bin/sh\ncat <<'X'\n%s\nX\n" % output)
        os.chmod(os.path.join(self.bin, "gh"), 0o755)

    def push(self, *extra):
        g(self.repo, "push", "-q", "origin", "HEAD:master", *extra)
        g(self.repo, "fetch", "-q", "origin")

    def run_cmd(self, *args, stdin=None):
        env = dict(os.environ, PATH=self.bin + os.pathsep + os.environ["PATH"])
        env.pop("KA0S_GIT", None)
        args = [args[0], "--repo", self.repo, *args[1:]]
        if args[0] == "questions":          # the action may come after --repo or before it
            args = ["questions", args[3], "--repo", self.repo, *args[4:]]
        if args[0] in ("ready", "holds", "state"):
            args += ["--roster", os.path.join(self.std, "standards", "ADDONS.md"),
                     "--libka0s-remote", self.lib, "--standard-version", self.version]
        r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, timeout=120,
                           env=env, input=stdin)
        return r.returncode, r.stdout, r.stderr

    def out(self, *args, code=0, stdin=None):
        rc, out, err = self.run_cmd(*args, stdin=stdin)
        self.assertEqual(rc, code, "%s\n%s%s" % (args, out, err))
        return out

    def ready(self, *args):
        self.assertEqual(self.out("ready", *args), "ready\n")

    def not_ready(self, expect, *args):
        out = self.out("ready", *args, code=1)
        self.assertTrue(out.startswith("not ready\n"), out)
        self.assertIn(expect, out)
        return out

    def holds(self, step, *args):
        self.assertEqual(self.out("holds", "--step", step, *args), "holds\n")

    def lost(self, step, expect, *args):
        out = self.out("holds", "--step", step, *args, code=1)
        self.assertIn(expect, out)

    def state(self, word):
        out = self.out("state").splitlines()
        self.assertEqual(out[0], word, out)
        self.assertEqual(len(out), 2)

    def change(self, rel, text, msg="work", chain=None):
        write(self.repo, rel, text)
        return commit(self.repo, msg + (CHAIN % chain if chain else ""))

    def battery(self, version="1.1.0", run="20261220-100000", **suites):
        m = json.loads(json.dumps(MANIFEST))
        m["release"] = version
        m["git"]["sha"] = g(self.repo, "rev-parse", "HEAD").strip()
        for name, row in suites.items():
            m["suites"][name].update(row)
        return self.change("docs/automated-tests/%s/manifest.json" % run, json.dumps(m), "battery", "tests")

    def result(self, moment="check", version="1.1.0", **over):
        states = {"B%d" % n: "pass" for n in range(1, 19)}
        if moment == "check":
            states.update(B12="owed", B14="owed")
        states.update(over.pop("states", {}))
        r = {"schema": 1, "addon": "Fixture", "date": DAY, "moment": moment, "verdict": "ready",
             "evaluated_head": g(self.repo, "rev-parse", "HEAD").strip(),
             "standard_version": self.version, "libka0s": "v1.9.0", "states": states,
             "version": {"value": version, "chosen_by": "checklist", "level": "minor", "why": [],
                         "notes": "- Added bars<br>- Fixed icons", "perf_note": None},
             "closed_deviations": [], "waivers": [], "questions": [], "steps": []}
        r["version"].update(over.pop("info", {}))
        r.update(over)
        return r

    def record(self, moment="check", day=DAY, **over):
        r = self.result(moment, **over)
        return self.change("docs/pre-release-checklist/%s/result.json" % day, json.dumps(r),
                           "Record release checklist", "checklist")

    def prepared(self):
        self.change("core/Bars.lua", "local a = 1\n", "Add bars")
        self.battery()
        self.record()

    def bump(self, version="1.1.0", old="1.0.0", extra=None):
        text = self.out("readme-after-bump", "--version", version, "--date", DAY)
        write(self.repo, "README.md", text)
        write(self.repo, "Fixture.toc", TOC.replace("1.0.0", version))
        write(self.repo, "core/Const.lua", "local VERSION = \"%s\"\nlocal X = 1\n" % version)
        for rel, body in (extra or {}).items():
            write(self.repo, rel, body)
        return commit(self.repo, "Release " + version)

    def ask(self, step, *items):
        base = {"kind": "other", "question": "Do it?", "evidence": "core/A.lua:3",
                "recommendation": "yes", "changes_files": True, "blocks_release": False}
        return self.out("questions", "add", "--step", step,
                        stdin=json.dumps([dict(base, **i) for i in items]))

    def answer(self, qid, text):
        self.out("questions", "answer", "--id", qid, "--answer", text)

    def questions(self, *args):
        return {q["id"]: q for q in json.loads(self.out("questions", "list", *args))["questions"]}


class ReadyTest(ReleaseCase):
    def test_ready_with_the_records_own_commit_on_top_and_after_a_merge(self):
        self.prepared()
        self.ready("--version", "1.1.0")
        self.ready()
        g(self.repo, "checkout", "-q", "-b", "feat")
        self.change("core/Bars.lua", "local a = 2\n")
        self.battery(run="20261220-110000")
        self.record()
        g(self.repo, "checkout", "-q", "master")
        g(self.repo, "merge", "-q", "--no-ff", "-m", "Merge feat", "feat")
        self.ready("--version", "1.1.0")

    def test_no_record(self):
        self.not_ready("no release checklist record")
        self.change("docs/pre-release-checklist/2026-12-19/facts.json", "{}")
        self.not_ready("has no result.json")

    def test_a_code_commit_after_the_record(self):
        self.prepared()
        self.change("core/Bars.lua", "local a = 3\n", "Fix", "fixes")
        out = self.not_ready("changed since the record was made: core/Bars.lua")
        self.assertIn("no longer covers the tree", out)

    def test_a_default_branch_that_moved_since_the_record(self):
        g(self.repo, "checkout", "-q", "-b", "feat")
        self.prepared()
        self.ready("--version", "1.1.0")
        other = os.path.join(self.tmp.name, "other")
        subprocess.run(["git", "clone", "-q", self.origin, other], check=True)
        write(other, "core/Other.lua", "local b = 1\n")
        commit(other, "somebody else's work")
        g(other, "push", "-q", "origin", "HEAD:master")
        self.not_ready("origin's master has commits this branch lacks")     # not even fetched here
        g(self.repo, "fetch", "-q", "origin")
        self.not_ready("origin's master has commits this branch lacks")
        g(self.repo, "remote", "set-url", "origin", self.origin + ".gone")
        self.not_ready("origin's master cannot be read")

    def test_even_a_document_after_the_record(self):
        self.prepared()
        self.change("docs/schema.md", "x\n")
        self.not_ready("changed since the record was made: docs/schema.md")

    def test_dirty_tree_and_uncommitted_record(self):
        self.prepared()
        write(self.repo, "stray.txt", "x")
        self.assertNotIn("not committed", self.not_ready("the tree is not clean: stray.txt"))
        os.remove(os.path.join(self.repo, "stray.txt"))
        write(self.repo, "docs/pre-release-checklist/2026-12-21/result.json", json.dumps(self.result()))
        self.not_ready("is not committed")

    def test_wrong_version_and_blocked_verdict(self):
        self.prepared()
        out = self.not_ready("is for version 1.1.0, not 1.2.0", "--version", "1.2.0")
        self.assertIn("no release battery for 1.2.0", out)
        self.record(verdict="blocked")
        self.not_ready("verdict is blocked")

    def test_a_ready_verdict_over_a_state_that_is_not(self):
        self.prepared()
        self.record(states={"B8": "block", "B9": "not evaluated", "B4": "owed", "B18": "block"})
        out = self.not_ready("B8 is block")
        for s in ("B9 is not evaluated", "B4 is owed", "B18 is block"):
            self.assertIn(s, out)
        r = self.result()
        del r["states"]["B17"]
        self.change("docs/pre-release-checklist/%s/result.json" % DAY, json.dumps(r))
        self.not_ready("B17 is missing")

    def test_waiver_only_from_the_attempt_file_and_only_where_allowed(self):
        self.prepared()
        self.record(states={"B11": "block"}, waivers=[{"id": "B11", "by": "owner"}])
        self.not_ready("B11 is block")
        self.out("waive", "--id", "B11", "--reason", "no player path changed")
        commit(self.repo, "waive")
        self.ready()
        self.assertIn("cannot be waived", self.run_cmd("waive", "--id", "B8", "--reason", "x")[2])
        self.assertEqual(self.run_cmd("waive", "--id", "B11", "--reason", " ")[0], 2)

    def test_b17_is_waived_one_deviation_at_a_time(self):
        self.prepared()
        self.ask("audit", {"id": "FIX-01", "kind": "code", "blocks_release": True})
        self.assertIn("by its own id", self.run_cmd("waive", "--id", "B17", "--reason", "can wait")[2])
        self.out("waive", "--id", "FIX-01", "--reason", "can wait")
        commit(self.repo, "waive")
        self.ready()
        self.ask("audit", {"id": "FIX-09", "kind": "code", "blocks_release": True})
        commit(self.repo, "a later audit")
        self.not_ready("question FIX-09 is open")
        self.record(states={"B17": "block"}, waivers=[{"id": "B17"}])
        self.not_ready("B17 is block")

    def test_what_moved_outside_since_the_record(self):
        self.prepared()
        self.gh('[{"number": 7, "title": "Bars vanish"}]')
        self.not_ready("#7 Bars vanish")
        write(self.bin, "gh", "#!/bin/sh\necho offline >&2\nexit 1\n")
        self.not_ready("cannot be read: offline")
        self.gh("[]")
        self.version = "2.101.0"
        self.not_ready("the standard is at v2.101.0")
        self.version = "2.100.0"
        write(self.lib, "x.txt", "y")
        commit(self.lib, "lib 2")
        g(self.lib, "tag", "v1.10.0")
        self.not_ready("LibKa0s v1.10.0 is out")

    def test_no_network_is_never_ready(self):
        self.prepared()
        self.not_ready("cannot be read", "--no-network")

    def test_an_open_question_that_changes_files(self):
        self.prepared()
        self.ask("docs", {"id": "NOTE", "changes_files": False})
        commit(self.repo, "ask")
        self.ready()                        # it neither changes files nor blocks
        self.ask("libka0s", {"id": "LIB-02", "kind": "library-feature"})
        commit(self.repo, "ask")
        self.not_ready("question LIB-02 is open (not answered)")
        self.answer("LIB-02", "yes")
        commit(self.repo, "answer")
        self.not_ready("its accepted work is not done")
        self.answer("LIB-02", "leave")
        commit(self.repo, "answer")
        self.ready()

    def test_an_open_p1_is_not_closed_by_leave(self):
        self.prepared()
        self.ask("sim", {"id": "P1-1", "kind": "sim", "blocks_release": True})
        self.answer("P1-1", "leave")
        commit(self.repo, "ask")
        self.not_ready("P1-1 is open (answered 'leave', but it blocks the release)")
        self.assertEqual(self.run_cmd("waive", "--id", "P1-1", "--reason", "x")[0], 2)

    def test_a_library_change_after_the_battery(self):
        self.change("core/Bars.lua", "local a = 1\n")
        self.battery()
        self.change("libs/LibKa0s/A.lua", "return 2\n", "Re-vendor", "libka0s")
        self.record()
        self.not_ready("changed since: libs/LibKa0s/A.lua")

    def test_the_battery_must_pass(self):
        for name, row, expect in (
                ("tests", {"failed": 2}, "tests.failed is 2"),
                ("perf", {"status": "skip"}, "perf is skip"),
                ("complexity", {"warnings": 3}, "complexity.warnings is 3"),
                ("complexity", {"blindFiles": None}, "blindFiles is None")):
            self.battery(run="20261220-1%05d" % len(expect), **{name: row})
            self.record()
            self.not_ready(expect)
            shutil.rmtree(os.path.join(self.repo, "docs/automated-tests"))
        os.remove(os.path.join(self.repo, "tests/perf.lua"))
        commit(self.repo, "no scenarios")
        self.battery(perf={"status": "skip"})
        self.record()
        self.ready()                        # nothing to run is the one skip that passes

    def test_b17_a_commit_alone_does_not_close_a_deviation(self):
        self.change("docs/audits/2026-12-19/02_DEVIATIONS.md",
                    "**Standard:** v2.100.0\n\n| FIX-01 | MUST |\n| FIX-02 | MUST |\n")
        sha = self.change("core/Bars.lua", "local a = 1\n", "FIX-01: Hide bars at the source", "fixes")
        audit = prerelease.audit_section(self.repo)
        self.assertEqual([c["id"] for c in audit["claimed"]], ["FIX-01"])
        self.assertIn("never closes", audit["note"])
        self.battery()
        row = {"id": "FIX-01", "commit": sha, "read_at": None}
        self.record(closed_deviations=[row])
        self.not_ready("FIX-01: a commit names it, but no line was read")
        self.record(closed_deviations=[dict(row, read_at="core/Bars.lua:99")])
        self.not_ready("no line was read")
        self.record(closed_deviations=[dict(row, id="FIX-02", read_at="core/Bars.lua:1")])
        self.not_ready("does not start with that id")
        self.record(states={"B17": "block"})
        self.not_ready("B17 is block")
        self.record(closed_deviations=[dict(row, read_at="core/Bars.lua:1")])
        self.ready()

    def test_the_owners_version_and_notes_beat_the_record(self):
        self.prepared()
        self.out("set-version", "--version", "2.0.0")
        commit(self.repo, "owner's number")
        self.not_ready("the owner chose version 2.0.0")
        self.out("set-version", "--version", "1.1.0", "--notes", "- Added better bars")
        commit(self.repo, "owner's notes")
        self.not_ready("the owner's release notes are not the ones in the record")
        self.record(info={"notes": "- Added better bars"})
        self.ready()


class ReadyAfterBumpTest(ReleaseCase):
    def test_after_the_bump(self):
        self.prepared()
        self.bump()
        self.not_ready("moment is check, not after-bump", "--after-bump")
        self.push()
        self.record("after-bump")
        self.not_ready("HEAD is not what origin has on master", "--after-bump", "--version", "1.1.0")
        self.push()
        self.ready("--after-bump", "--version", "1.1.0")
        self.not_ready("moment is after-bump, not check")
        g(self.repo, "checkout", "-q", "-b", "other")
        self.not_ready("HEAD is on other, not on the default branch master", "--after-bump")
        g(self.repo, "checkout", "-q", "master")
        self.record("after-bump", states={"B14": "owed"})
        self.push()
        self.not_ready("B14 is owed", "--after-bump")

    def test_the_tag_that_only_waits_for_its_push_is_still_ready(self):
        self.prepared()
        self.out("waive", "--id", "B11", "--reason", "r")
        commit(self.repo, "waive")
        self.bump()
        self.record("after-bump", states={"B11": "block"})
        self.push()
        self.ready("--after-bump", "--version", "1.1.0")
        g(self.repo, "tag", "1.1.0-release")
        self.ready("--after-bump", "--version", "1.1.0")


    def test_a_bumped_version_whose_documents_changed_can_be_released(self):
        # Bumped, never tagged, then only documents: the battery still covers the tree, and `holds` and
        # `ready` say so with one voice.
        self.prepared()
        self.bump()
        self.push()
        self.change("docs/schema.md", "x\n", "fix the docs")
        self.state("stale")
        self.holds("tests", "--version", "1.1.0")
        self.record()
        self.ready("--version", "1.1.0")
        g(self.repo, "commit", "-q", "--allow-empty", "-m", "Release 1.1.0")
        self.state("publish")
        self.push()
        self.record("after-bump")
        self.push()
        self.state("tag")
        self.ready("--after-bump", "--version", "1.1.0")
        # A code change is never explained by the version swap.
        self.change("core/Bars.lua", "local a = 9\n")
        self.lost("tests", "core/Bars.lua", "--version", "1.1.0")
        self.record()
        self.not_ready("no longer covers the tree", "--version", "1.1.0")


class HoldsTest(ReleaseCase):
    def test_battery_kept_and_lost(self):
        self.lost("tests", "no release battery")
        self.battery()
        self.holds("tests")
        self.holds("tests", "--version", "1.1.0")
        self.lost("tests", "no release battery for 1.2.0", "--version", "1.2.0")
        self.change("docs/smoke-tests.md", SMOKE_V1.replace("Result:\n", "Result: pass\n", 1))
        self.holds("tests")
        for rel, text in (("core/Bars.lua", "x\n"), ("Fixture.toc", TOC + "core\\Bars.lua\n"),
                          ("libs/LibKa0s/A.lua", "return 3\n"), ("tests/run.lua", "-- 2\n")):
            self.change(rel, text)
            self.lost("tests", "changed since: " + rel)
            g(self.repo, "revert", "--no-edit", "HEAD")
            self.holds("tests")
        g(self.repo, "mv", "core/Const.lua", "docs/Const.lua")
        commit(self.repo, "move")
        self.lost("tests", "core/Const.lua")

    def test_battery_over_the_bump_commit(self):
        self.prepared()
        self.bump()
        self.holds("tests")
        self.change("core/Const.lua", "local VERSION = \"1.1.0\"\nlocal X = 2\n")
        self.lost("tests", "core/Const.lua")

    def test_battery_lost_when_the_bump_carries_a_code_change(self):
        self.prepared()
        self.bump(extra={"core/Const.lua": "local VERSION = \"1.1.0\"\nlocal X = 2\n"})
        self.lost("tests", "core/Const.lua")

    def test_a_version_number_inside_the_library_is_not_the_bumps(self):
        self.change("libs/LibKa0s/A.lua", "return '1.0.0'\n")
        self.battery()
        self.record()
        self.bump(extra={"libs/LibKa0s/A.lua": "return '1.1.0'\n"})
        self.lost("tests", "libs/LibKa0s/A.lua")

    def test_the_battery_of_a_released_version_covers_nothing_new(self):
        self.battery("1.0.0")
        self.lost("tests", "already released")

    def test_version_swapped(self):
        f = prerelease.version_swapped
        self.assertTrue(f(b"v1.2.0 x\n", b"v1.3.0 x\n", "1.2.0", "1.3.0"))
        self.assertFalse(f(b"11.2.0\n", b"11.3.0\n", "1.2.0", "1.3.0"))
        self.assertFalse(f(b"1.2.0.1\n", b"1.3.0.1\n", "1.2.0", "1.3.0"))
        self.assertFalse(f(b"1.2.0\n", b"1.3.0\nnew\n", "1.2.0", "1.3.0"))
        self.assertFalse(f(b"1.2.0\n", None, "1.2.0", "1.3.0"))
        self.assertFalse(f(b"\xff1.2.0", b"\xff1.3.0", "1.2.0", "1.3.0"))

    def test_library_current_but_an_accepted_feature_waits(self):
        self.holds("libka0s")
        self.ask("libka0s", {"id": "LIB-02", "kind": "library-feature"})
        self.holds("libka0s")               # asked is not answered
        self.answer("LIB-02", "yes")
        self.lost("libka0s", "waiting for this step: LIB-02")
        self.out("questions", "applied", "--id", "LIB-02")
        self.holds("libka0s")
        g(self.lib, "tag", "v1.10.0")
        self.lost("libka0s", "v1.10.0 is out")

    def test_a_refusal_is_written_down_by_its_step(self):
        self.ask("libka0s", {"id": "LIB:Skin:x", "kind": "library-feature"})
        self.answer("LIB:Skin:x", "not now")
        self.assertEqual(self.questions("--open"), {})      # nothing for the owner, nothing for `ready`
        self.lost("libka0s", "waiting for this step: LIB:Skin:x")
        self.out("questions", "applied", "--id", "LIB:Skin:x")
        self.holds("libka0s")
        self.ask("libka0s", {"id": "LIB:Skin:x", "kind": "library-feature"})    # refused stays refused
        self.assertEqual(self.questions("--open"), {})
        self.holds("libka0s")
        self.ask("libka0s", {"id": "LIB:Skin:y", "kind": "library-feature"})
        self.answer("LIB:Skin:y", "leave")
        self.holds("libka0s")               # `leave` rules nothing
        self.ask("docs", {"id": "D-1", "kind": "docs"})
        self.answer("D-1", "no")
        self.assertNotIn("waiting", self.out("holds", "--step", "docs", code=1))

    def test_accepted_and_rejected_seeds_are_marked_together(self):
        self.ask("seeds", {"id": "SEED:retail:1", "kind": "seed"}, {"id": "SEED:retail:2", "kind": "seed"})
        self.answer("SEED:retail:1", "accept")
        self.answer("SEED:retail:2", "no")
        self.lost("seeds", "SEED:retail:1, SEED:retail:2")
        self.out("questions", "applied", "--id", "SEED:retail:1", "--id", "SEED:retail:2")
        self.assertEqual(self.questions("--open"), {})
        self.assertNotIn("waiting", self.out("holds", "--step", "seeds", code=1))

    def test_a_refusal_never_closes_what_blocks_the_release(self):
        self.ask("sim", {"id": "P1-1", "kind": "sim", "blocks_release": True})
        self.answer("P1-1", "no")
        self.assertIn("blocks the release", self.run_cmd("questions", "applied", "--id", "P1-1")[2])
        self.assertEqual(list(self.questions("--open")), ["P1-1"])

    def test_standard_and_interface(self):
        self.holds("standard")
        self.version = "2.101.0"
        self.lost("standard", "stamped v2.100.0")
        self.lost("interface", "no confirmed retail number")
        self.out("set-interface", "--retail", "120107", "--forever", "16001", "--by", "command")
        self.holds("interface")
        self.lost("interface", "not 120200", "--retail", "120200")
        self.assertEqual(self.run_cmd("set-interface", "--retail", "unsure")[0], 2)

    def test_fixes_wait_for_an_answer(self):
        self.holds("fixes")
        self.ask("tests", {"id": "CCN:core/A.lua:Draw", "kind": "code"})
        self.answer("CCN:core/A.lua:Draw", "yes")
        self.lost("fixes", "CCN:core/A.lua:Draw")
        self.lost("tests", "no release battery")

    def test_never_skipped_and_unknown(self):
        for step in ("seeds", "readme", "version", "checklist"):
            self.assertEqual(self.run_cmd("holds", "--step", step)[0], 1, step)
        self.assertEqual(self.run_cmd("holds", "--step", "nope")[0], 2)

    def test_audit(self):
        self.lost("audit", "no audit yet")
        self.change("docs/audits/2026-12-08/01_CURRENT_STATE.md", "**Standard:** v2.90.0\n")
        self.change("docs/audits/2026-12-19/01_CURRENT_STATE.md",
                    "**Prior audit:** standard v2.90.0\n**Standard:** **v2.100.0 (2026-12-01)**\n",
                    "audit", "audit")
        self.holds("audit")
        self.change("core/Bars.lua", "a\n", "FIX-01: x", "fixes")
        self.change("docs/schema.md", "a\n", "docs by hand")
        self.holds("audit")
        self.change("core/Bars.lua", "b\n", "by hand")
        self.lost("audit", "outside a chain")
        self.version = "2.101.0"
        self.lost("audit", "names standard v2.100.0")

    def sim_bundle(self):
        self.change("docs/test-sim/2026-12-19/01_INVENTORY.md", "- **Standard:** v2.100.0\n", "sim", "sim")

    def test_sim(self):
        self.lost("sim", "no test and sim data bundle")
        self.sim_bundle()
        self.holds("sim")
        self.standard("2.101.0", "old rules\n")
        self.holds("sim")                   # a new standard, the same section
        self.standard("2.102.0", "new rules\n")
        self.lost("sim", "preview-mode section changed since v2.100.0")
        self.version = "2.103.0"
        self.lost("sim", "checkout is not at v2.103.0")

    def test_a_fix_in_the_same_run_makes_sim_and_docs_run(self):
        self.sim_bundle()
        self.change("docs/schema.md", "x\n", "Sync docs", "docs")
        self.holds("sim")
        self.holds("docs")
        self.change("core/Bars.lua", "b\n", "FIX-01: x", "fixes")
        self.lost("sim", "FIX-01")
        self.lost("docs", "core/Bars.lua")

    def debug_bundle(self):
        self.change("docs/debug-coverage/2026-12-19/01_INVENTORY.md", "- **Standard:** v2.100.0\n", "debug", "debug")

    def test_debug(self):
        self.lost("debug", "no debug coverage bundle")
        self.debug_bundle()
        self.holds("debug")
        # What the check does not read: suites, words, sample data by the sim step, other vendored code.
        self.change("tests/test_a.lua", "a\n")
        self.change("locales/enUS.lua", "a\n")
        self.change("libs/LibKa0s/Skin.lua", "a\n")
        self.change("modules/TestData.lua", "a\n", "sim", "sim")
        self.holds("debug")
        self.change("libs/LibKa0s/DebugLog.lua", "a\n")
        self.lost("debug", "libs/LibKa0s/DebugLog.lua")
        self.debug_bundle_again()
        # A ruled fix is new code, so the check looks again.
        self.change("core/Bars.lua", "b\n", "FIX-01: x", "fixes")
        self.lost("debug", "core/Bars.lua")

    def debug_bundle_again(self):
        self.change("docs/debug-coverage/2026-12-19-2/01_INVENTORY.md", "- **Standard:** v2.100.0\n", "debug", "debug")
        self.holds("debug")

    def test_debug_follows_its_section_of_the_standard(self):
        self.debug_bundle()
        self.standard("2.101.0", "new preview rules\n")
        self.holds("debug")
        self.standard("2.102.0", "new preview rules\n", "new debug rules\n")
        self.lost("debug", "debug-logging section changed since v2.100.0")

    def test_the_final_text_of_a_version_is_the_one_compared(self):
        # The section was amended after the title already carried the version.
        self.standard("2.100.0", "old rules\n", "debug rules, amended\n")
        self.debug_bundle()
        self.standard("2.101.0", "old rules\n", "debug rules, amended\n")
        self.holds("debug")
        self.standard("2.102.0", "old rules\n", "new debug rules\n")
        self.lost("debug", "debug-logging section changed since v2.100.0")

    def test_debug_over_a_corrected_comment(self):
        self.change("core/Bars.lua", "-- see docs/old.md:3\nlocal a = \"x -- y\" -- why\n")
        self.debug_bundle()
        self.change("core/Bars.lua", "-- see docs/new.md\n-- (two lines)\nlocal a = \"x -- y\"\n", "Sync docs", "docs")
        self.holds("debug")
        self.change("core/Bars.lua", "local a = \"x -- z\"\n", "Sync docs", "docs")
        self.lost("debug", "core/Bars.lua")

    def settings_bundle(self, folder="2026-12-19"):
        self.change("docs/settings/%s/01_INVENTORY.md" % folder, "- **Standard:** v2.100.0\n", "settings", "settings")

    def test_settings(self):
        self.lost("settings", "no settings bundle")
        self.settings_bundle()
        self.holds("settings")
        # What the review does not read, or what the steps after it add.
        self.change("tests/test_a.lua", "a\n")
        self.change("libs/LibKa0s/DebugLog.lua", "a\n")
        self.change("modules/TestData.lua", "a\n", "sim", "sim")
        self.change("core/Bars.lua", "NS.Debug('x')\n", "DC-1: x", "debug")
        self.change("core/Bars.lua", "-- why\nNS.Debug('x')\n", "Sync docs", "docs")
        self.holds("settings")
        # The words a player reads, and the library's composed rows, are part of the panel.
        self.change("locales/enUS.lua", "a\n")
        self.lost("settings", "locales/enUS.lua")
        self.settings_bundle("2026-12-19-2")
        self.holds("settings")
        self.change("libs/LibKa0s/OptionsCompose.lua", "a\n")
        self.lost("settings", "libs/LibKa0s/OptionsCompose.lua")

    def test_settings_over_its_own_work_and_its_ledger(self):
        self.settings_bundle()
        self.change("settings/Page.lua", "a\n", "SC-1: x", "settings")
        self.holds("settings")
        # The ledger moves with later commits; the review is as old as its inventory.
        self.change("core/Bars.lua", "b\n", "FIX-01: x", "fixes")
        self.change("docs/settings/2026-12-19/04_PLAN.md", "Status: closed\n", "ledger", "settings")
        self.lost("settings", "core/Bars.lua")

    def test_settings_follows_its_section_of_the_standard(self):
        self.settings_bundle()
        self.standard("2.101.0", "new preview rules\n", "new debug rules\n")
        self.holds("settings")
        self.standard("2.102.0", "new preview rules\n", "new debug rules\n", "new options rules\n")
        self.lost("settings", "options-ui section changed since v2.100.0")

    def test_settings_over_the_bump_commit(self):
        self.prepared()
        self.settings_bundle()
        self.bump()
        self.holds("settings")

    def test_a_settings_ruling_goes_back_to_the_settings_step(self):
        qid = "SETTINGS:gap:modules/Popup.lua:width"
        self.settings_bundle()
        self.ask("settings", {"id": qid, "kind": "settings"})
        self.holds("settings")              # asked is not answered
        self.answer(qid, "yes")
        self.lost("settings", "waiting for this step: " + qid)
        self.holds("fixes")
        self.assertEqual(self.questions()[qid]["apply_in"], "settings")

    def test_lua_code(self):
        f = prerelease.lua_code
        self.assertEqual(f("a = 1 --[[ long\n]] b = 2\n\n--[==[ x ]] y\n]==]\nc()\n"), ["a = 1   b = 2", "c()"])
        self.assertEqual(f("s = [[ -- kept ]]\nt = 'it\\'s -- kept'\n"), ["s = [[ -- kept ]]", "t = 'it\\'s -- kept'"])
        self.assertEqual(f(None), [])

    def test_debug_over_the_bump_commit(self):
        self.prepared()
        self.debug_bundle()
        self.bump()
        self.holds("debug")
        self.change("core/Const.lua", "local VERSION = \"1.1.0\"\nlocal X = 2\n")
        self.lost("debug", "core/Const.lua")

    def test_debug_lost_when_the_bump_carries_a_code_change(self):
        self.prepared()
        self.debug_bundle()
        self.bump(extra={"core/Const.lua": "local VERSION = \"1.1.0\"\nlocal X = 2\n"})
        self.lost("debug", "core/Const.lua")

    def test_an_approved_debug_row_goes_back_to_the_debug_step(self):
        self.debug_bundle()
        self.ask("debug", {"id": "DEBUG:missing:modules/Popup.lua:Show", "kind": "debug", "blocks_release": True})
        self.holds("debug")                 # asked is not answered
        self.answer("DEBUG:missing:modules/Popup.lua:Show", "yes")
        self.lost("debug", "waiting for this step: DEBUG:missing:modules/Popup.lua:Show")
        self.holds("fixes")
        self.assertEqual(self.questions()["DEBUG:missing:modules/Popup.lua:Show"]["apply_in"], "debug")

    def test_docs(self):
        self.lost("docs", "no docs sync is on record")
        self.change("docs/schema.md", "x\n", "Sync docs", "docs")
        self.change("README.md", README + "\nmore\n")
        self.ask("docs", {"id": "D-1", "kind": "docs"})
        self.battery()
        self.record()
        self.change("docs/smoke-tests.md", SMOKE_V1.replace("Result:\n", "Result: pass\n", 1))
        self.holds("docs")
        self.change("docs/smoke-tests.md", SMOKE_V1 + "\n- **NEW-1. A check.** Result:\n")
        self.lost("docs", "docs/smoke-tests.md")

    def test_docs_that_left_no_commit_are_checked_again_until_a_record_says_so(self):
        # Cut off at the docs step: the audit carries its trailer and holds, the docs left nothing.
        self.change("docs/audits/2026-12-19/01.md", "Standard: v2.100.0\n", "audit", "audit")
        self.holds("audit")
        self.lost("docs", "no docs sync is on record")
        head = g(self.repo, "rev-parse", "HEAD").strip()
        self.record(steps=[{"id": "docs", "status": "failed", "head": head}])
        self.lost("docs", "no docs sync is on record")
        self.record(steps=[{"id": "docs", "status": "unchanged", "head": head}])
        self.holds("docs")


class AttemptTest(ReleaseCase):
    def path(self):
        return os.path.join(self.repo, "docs/pre-release-checklist/attempt.json")

    def test_questions_survive_a_run_that_stopped_at_the_list(self):
        self.ask("libka0s", {"id": "LIB-02", "kind": "library-feature"})
        self.ask("tests", {"id": "TEST:bars:draw", "kind": "code", "blocks_release": True})
        commit(self.repo, "ask")
        q = self.questions("--open")
        self.assertEqual(sorted(q), ["LIB-02", "TEST:bars:draw"])
        self.assertEqual(q["LIB-02"]["apply_in"], "libka0s")
        self.assertEqual((q["TEST:bars:draw"]["asked_by"], q["TEST:bars:draw"]["apply_in"]),
                         ("tests", "fixes"))
        self.ask("libka0s", {"id": "LIB-02", "kind": "library-feature"})
        self.assertEqual(len(self.questions()), 2)
        with open(self.path(), encoding="utf-8") as f:
            self.assertNotIn('"open"', f.read())    # computed, never stored

    def test_the_agent_cannot_choose_where_an_answer_goes(self):
        self.ask("audit", {"id": "FIX-01", "kind": "code", "apply_in": "audit"})
        self.assertEqual(self.questions()["FIX-01"]["apply_in"], "fixes")

    def test_an_answer_is_applied_once(self):
        self.ask("seeds", {"id": "S-1", "kind": "seed"})
        self.assertEqual(self.run_cmd("questions", "applied", "--id", "S-1")[0], 2)
        self.answer("S-1", "Keep the first one")
        self.assertTrue(self.questions()["S-1"]["waiting"])
        self.out("questions", "applied", "--id", "S-1")
        q = self.questions()["S-1"]
        self.assertFalse(q["waiting"] or q["open"])
        self.ask("seeds", {"id": "S-1", "kind": "seed"})   # found again after the work
        self.assertTrue(self.questions()["S-1"]["open"])

    def test_leave_is_asked_again_only_on_new_evidence(self):
        self.ask("docs", {"id": "D-1", "kind": "docs"}, {"id": "D-2", "kind": "docs"})
        self.answer("D-1", "leave")
        self.answer("D-2", "never")
        self.assertEqual(self.questions("--open"), {})
        self.ask("docs", {"id": "D-1", "evidence": "core/A.lua:40"}, {"id": "D-2", "evidence": "x"})
        self.assertEqual(self.questions("--open"), {})
        self.ask("docs", {"id": "D-1", "evidence": "core/B.lua:3"})
        self.assertEqual(list(self.questions("--open")), ["D-1"])

    def test_a_finding_that_is_gone_is_removed(self):
        self.ask("docs", {"id": "D-1"}, {"id": "D-2"})
        self.out("questions", "applied", "--id", "D-1", "--gone")
        self.assertEqual(list(self.questions()), ["D-2"])

    def test_an_answer_that_matches_nothing_changes_nothing(self):
        self.ask("docs", {"id": "D-1"})
        rc, _, err = self.run_cmd("questions", "answer", "--file", "-",
                                  stdin='{"D-1": "yes", "D-9": "yes"}')
        self.assertEqual(rc, 2)
        self.assertIn("no question D-9", err)
        self.assertIsNone(self.questions()["D-1"]["answer"])

    def test_a_waiver_closes_an_audit_question(self):
        self.ask("audit", {"id": "FIX-01", "kind": "code", "blocks_release": True})
        self.out("waive", "--id", "FIX-01", "--reason", "next release")
        self.assertEqual(self.questions("--open"), {})
        self.ask("tests", {"id": "TEST:a:b", "kind": "code", "blocks_release": True})
        self.assertEqual(self.run_cmd("waive", "--id", "TEST:a:b", "--reason", "x")[0], 2)

    def test_a_new_file_after_the_tag(self):
        self.out("set-version", "--version", "1.1.0")
        self.ask("docs", {"id": "D-1"})
        self.answer("D-1", "leave")
        commit(self.repo, "attempt")
        g(self.repo, "tag", "1.1.0-release")
        self.assertEqual(json.loads(self.out("questions", "list")),
                         {"after": "1.1.0-release", "questions": [], "version": None, "waivers": [],
                          "interface": None})
        self.ask("docs", {"id": "D-1"})
        self.assertEqual(list(self.questions("--open")), ["D-1"])
        commit(self.repo, "next attempt")
        self.assertEqual(list(self.questions("--open")), ["D-1"])

    def test_the_owners_version(self):
        self.ask("checklist", {"id": "VERSION", "blocks_release": True})
        self.out("set-version", "--version", "3.0.0")
        self.assertEqual(self.questions("--open"), {})
        self.assertEqual(prerelease.attempt_section(self.repo)["version"]["chosen"], "3.0.0")
        self.assertEqual(self.run_cmd("set-version", "--version", "1.0.0")[0], 2)
        self.assertEqual(self.run_cmd("set-version", "--version", "3.0")[0], 2)
        self.battery("1.1.0")
        self.lost("tests", "no release battery for 3.0.0")
        g(self.repo, "tag", "3.0.0-release")
        self.assertIsNone(prerelease.attempt_section(self.repo)["version"])

    def test_unreadable_file_and_bad_input(self):
        write(self.repo, "docs/pre-release-checklist/attempt.json", "{oops")
        self.assertEqual(self.run_cmd("questions", "list")[0], 2)
        os.remove(self.path())
        self.assertEqual(self.run_cmd("questions", "add", "--step", "docs", stdin="nope")[0], 2)
        self.assertEqual(self.run_cmd("questions", "add", "--step", "docs",
                                      stdin='[{"id": "A", "question": "q", "kind": "odd"}]')[0], 2)
        self.assertFalse(os.path.exists(self.path()))

    def test_line_endings_follow_the_repo(self):
        self.change(".gitattributes", "* text=auto eol=crlf\n")
        self.ask("docs", {"id": "D-1"})
        with open(self.path(), "rb") as f:
            data = f.read()
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertEqual(list(self.questions()), ["D-1"])


class StateTest(ReleaseCase):
    def test_a_whole_release(self):
        self.state("unbumped")
        self.prepared()
        self.state("unbumped")
        self.bump()
        self.state("publish")
        self.push()
        self.state("curseforge")
        # The re-check found the page different: blocked, so the page is synced again.
        self.record("after-bump", verdict="blocked", states={"B14": "block"})
        self.push()
        self.state("curseforge")
        self.change("docs/curseforge.json", "{}\n", "logo hash")
        self.state("publish")
        self.push()
        self.record("after-bump")
        self.state("record")
        self.push()
        self.state("tag")
        g(self.repo, "tag", "1.1.0-release")
        self.state("tag-unpushed")
        g(self.repo, "push", "-q", "origin", "1.1.0-release")
        self.state("unbumped")

    def test_a_recheck_blocked_by_more_than_the_page_goes_back_to_pre_release(self):
        self.prepared()
        self.bump()
        self.push()
        for states in ({"B4": "block"}, {"B9": "block", "B14": "block"}, {}):
            self.record("after-bump", verdict="blocked", states=states)
            self.push()
            self.state("stale")
        self.record("after-bump", version="1.0.1")
        self.push()
        self.state("curseforge")
        self.record()                       # pre-release ran again and only its record is new
        self.push()
        self.state("curseforge")

    def test_on_a_branch_and_merged(self):
        g(self.repo, "checkout", "-q", "-b", "feat")
        self.prepared()
        self.bump()
        self.state("publish")
        g(self.repo, "checkout", "-q", "master")
        g(self.repo, "merge", "-q", "--no-ff", "-m", "Merge feat", "feat")
        self.state("publish")
        self.push()
        self.state("curseforge")

    def test_version_edited_and_not_committed(self):
        self.prepared()
        write(self.repo, "Fixture.toc", TOC.replace("1.0.0", "1.1.0"))
        self.state("bump-uncommitted")
        g(self.repo, "checkout", "--", "Fixture.toc")
        write(self.repo, "README.md", README.replace("2026-12-01", DAY))
        self.state("bump-uncommitted")
        write(self.repo, "README.md", README.replace("# Fixture", "# The Fixture"))
        self.state("unbumped")

    def test_code_after_the_bump(self):
        self.prepared()
        self.bump()
        self.change("core/Bars.lua", "local a = 9\n")
        self.state("stale")

    def test_no_ready_record_before_the_bump(self):
        self.change("Fixture.toc", TOC.replace("1.0.0", "1.1.0"), "Release 1.1.0")
        self.state("stale")

    def test_code_inside_the_bump_or_between_record_and_bump(self):
        self.prepared()
        self.bump(extra={"core/Bars.lua": "local a = 9\n"})
        self.state("stale")
        g(self.repo, "reset", "-q", "--hard", "HEAD^")
        self.change("core/Bars.lua", "local a = 9\n")
        self.bump()
        self.state("stale")

    def test_a_bump_with_another_subject(self):
        self.change("Fixture.toc", TOC.replace("1.0.0", "1.1.0"), "Version 1.1.0")
        self.state("stale")

    def test_no_release_tag(self):
        g(self.repo, "tag", "-d", "1.0.0-release")
        self.state("unbumped")

    def test_a_tag_left_behind_does_not_hold_up_the_next_release(self):
        g(self.repo, "push", "-q", "origin", ":refs/tags/1.0.0-release")
        self.state("tag-unpushed")
        self.change("core/Bars.lua", "local a = 9\n")
        self.state("unbumped")


class ReadmeAfterBumpTest(ReleaseCase):
    def rows(self, *args):
        text = self.out("readme-after-bump", *args)
        return text, [l for l in text.splitlines() if l.startswith("| ") and "Version" not in l
                      and "---" not in l]

    def test_a_new_row_and_nothing_else(self):
        self.record()
        text, rows = self.rows("--version", "1.1.0", "--date", DAY)
        new = "| 1.1.0 | 2026-12-20 | - Added bars<br>- Fixed icons |"
        self.assertEqual(rows, [new, "| 1.0.0 | 2026-12-01 | - First |"])
        self.assertEqual(text.replace(new + "\n", ""), README)

    def test_the_perf_sentence_goes_last(self):
        self.record(info={"perf_note": "Three suites, not four | no scenarios."})
        _, rows = self.rows("--version", "1.1.0", "--date", DAY)
        self.assertTrue(rows[0].endswith(
            "- Fixed icons<br>Three suites, not four \\| no scenarios. |"), rows[0])

    def test_a_bump_that_was_never_tagged_is_retitled(self):
        self.prepared()
        self.bump()
        self.record(version="1.2.0", info={"notes": "- Added more"})
        _, rows = self.rows("--version", "1.2.0", "--date", "2026-12-21")
        self.assertEqual(rows, ["| 1.2.0 | 2026-12-21 | - Added more |", "| 1.0.0 | 2026-12-01 | - First |"])

    def test_the_same_number_again_and_the_text_the_bump_wrote(self):
        self.prepared()
        self.bump()
        text, rows = self.rows("--version", "1.1.0", "--date", DAY)
        self.assertEqual(len(rows), 2)
        with open(os.path.join(self.repo, "README.md"), encoding="utf-8") as f:
            self.assertEqual(text, f.read())
        self.record(info={"notes": "- Better words"})
        self.assertEqual(self.rows("--version", "1.1.0", "--date", "2026-12-22")[1][0],
                         "| 1.1.0 | 2026-12-22 | - Better words |")

    def test_a_version_badge_above_the_first_section(self):
        self.change("README.md", README.replace(
            "![Standard]", "![Version](https://img.shields.io/badge/version-1.0.0-blue)\n![Standard]"))
        self.record()
        self.assertIn("badge/version-1.1.0-blue", self.rows("--version", "1.1.0")[0])

    def test_a_linked_badge_row_is_left_as_it_is(self):
        self.change("README.md", README.replace(BARE_STANDARD, LINKED_ROW))
        self.record()
        self.assertIn(LINKED_ROW, self.rows("--version", "1.1.0", "--date", DAY)[0])

    def test_refusals(self):
        self.assertEqual(self.run_cmd("readme-after-bump", "--version", "1.1.0")[0], 2)
        self.record()
        self.assertIn("is for version 1.1.0", self.run_cmd("readme-after-bump", "--version", "1.2.0")[2])
        self.record(info={"notes": ""})
        self.assertIn("no release notes", self.run_cmd("readme-after-bump", "--version", "1.1.0")[2])


class SmokeDirtTest(ReleaseCase):
    def dirt(self, text, code):
        write(self.repo, "docs/smoke-tests.md", text)
        return self.out("smoke-dirt", code=code)

    def test_only_result_text(self):
        filled = SMOKE_V1.replace("thing. Result:", "thing. Result: pass (owner, 2026-12-20)") \
                         .replace("| TAB-2 | Another row. | |", "| TAB-2 | Another row. | pass |")
        self.assertEqual(self.dirt(filled, 0), "results only\nOLD-1\nTAB-2\n")

    def test_any_other_line(self):
        filled = SMOKE_V1.replace("thing. Result:", "thing. Result: pass")
        self.assertIn("line 7", self.dirt(filled.replace("Do a thing", "Do nothing"), 1))
        self.assertIn("line 16", self.dirt(filled.replace("Another row", "A changed row"), 1))
        self.assertIn("added or removed", self.dirt(filled + "\nnote\n", 1))
        self.dirt(filled, 0)
        write(self.repo, "core/New.lua", "x")
        self.assertIn("core/New.lua", self.out("smoke-dirt", code=1))


if __name__ == "__main__":
    unittest.main()
