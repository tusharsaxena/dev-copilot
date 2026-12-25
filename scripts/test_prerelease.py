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


if __name__ == "__main__":
    unittest.main()
