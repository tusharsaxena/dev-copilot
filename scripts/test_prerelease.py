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
        for v in ("pass", "PASS (owner, 2026-11-24)", "Passed (owner, 2026-11-02)",
                  "ruled passed (owner, 2026-12-24)", "2026-10-21, pass (the owner's run)",
                  "Owner reported pass", "passed on Retail and Forever"):
            self.assertEqual(c(v), "cleared", v)
        for v in ("pending", "owed", "not run", "not yet run"):
            self.assertEqual(c(v), "open", v)
        self.assertEqual(c("Failed: the bar did not draw"), "failed")
        self.assertEqual(c("retired"), "retired")
        self.assertEqual(c("Superseded before it ran"), "retired")
        self.assertEqual(c("the bar drew twice"), "open")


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
        self.assertEqual(checks["BARE-3"]["results"][0]["state"], "open")

    def test_index_ranges_and_backticked_mentions_are_not_checks(self):
        text = """| ID range | Theme |
|---|---|
| INSTALL-1 – 14 | Install |

- **ONE-1. A check.** It names the `Result:` line in passing. Result: pass
"""
        checks = prerelease.parse_smoke(text)
        self.assertEqual(list(checks), ["ONE-1"])
        self.assertEqual([r["state"] for r in checks["ONE-1"]["results"]], ["cleared"])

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
        smoke = SMOKE_V1.replace("| TAB-1 | A row. | pass |", "| TAB-1 | A row. | |") + """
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
        self.assertEqual(set(since), {"NEW-1", "NEW-2", "TAB-1"})
        self.assertEqual(since["NEW-1"]["why"], "new since tag")
        self.assertEqual(since["TAB-1"]["why"], "id line changed since tag")
        self.assertEqual(sorted(d["smoke"]["blocking"]), ["NEW-1", "TAB-1"])
        self.assertEqual(sorted(d["smoke"]["older_open"]), ["OLD-1", "TAB-2"])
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
