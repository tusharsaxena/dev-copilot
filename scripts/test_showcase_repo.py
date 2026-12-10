#!/usr/bin/env python3
"""Tests for scripts/showcase/repo.py. Run: python3 scripts/test_showcase_repo.py"""

import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase import repo  # noqa: E402

ROSTER = """# Roster

| Addon | Folder | Repository | Clients | Launcher menu entries (launcher-§2) | Skin picker preview (skinning-§10) |
|---|---|---|---|---|---|
| Ka0s Aura Master | `../../AuraMaster/` | https://github.com/o/AuraMaster | Retail · Forever | Enabled · Locked · Test mode | test |
| Ka0s Skin Tester | `../../LibKa0sSkinTester/` | https://github.com/o/LibKa0sSkinTester | Retail · Forever | Enabled · Show window | window (the skin showroom) |
| Ka0s Pretty Chat | `../../PrettyChat/` | https://github.com/o/PrettyChat | Retail · Forever | Enabled | console |
| Ka0s WhatGroup | `../../WhatGroup/` | https://github.com/o/WhatGroup | Retail | Enabled · Locked | test |

## Libraries

| Library repo | Folder | Repository |
|---|---|---|
| LibKa0s | `../../LibKa0s/` | https://github.com/o/LibKa0s |
"""


def git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True, text=True)


def make_repo(d):
    git(d, "init", "-q", "-b", "master")
    git(d, "config", "user.email", "t@example.com")
    git(d, "config", "user.name", "T")
    git(d, "config", "core.autocrlf", "false")


class DisplayNameTest(unittest.TestCase):
    def test_display_name_strips_prefix_and_colors(self):
        self.assertEqual(repo.display_name("Ka0s Aura Master"), "Aura Master")
        self.assertEqual(repo.display_name("|cff33ff99Ka0s|r Pretty Chat"), "Pretty Chat")
        self.assertEqual(repo.display_name("Outfitter Reborn"), "Outfitter Reborn")
        self.assertEqual(repo.display_name("|cFF33FF99Ka0s|r |cffffffffKickCD|r"), "KickCD")


    def test_plain_title_keeps_ka0s(self):
        self.assertEqual(repo.plain_title("|cff33ff99Ka0s|r Pretty Chat"), "Ka0s Pretty Chat")
        self.assertEqual(repo.plain_title("Ka0s Aura Master"), "Ka0s Aura Master")

    def test_clients_slug_maps_roster_cells(self):
        self.assertEqual(repo.clients_slug("Retail · Forever"), "retail+forever")
        self.assertEqual(repo.clients_slug("Retail (port pending)"), "retail-pending")
        self.assertEqual(repo.clients_slug(" Forever "), "forever")
        self.assertEqual(repo.clients_slug("retail+forever"), "retail+forever")


class TocTest(unittest.TestCase):
    def test_toc_fields_ignores_comment_lines(self):
        f = repo.toc_fields("## Title: Ka0s Aura Master\n# X-Curse-Project-ID: not published\n")
        self.assertNotIn("X-Curse-Project-ID", f)
        self.assertIsNone(repo.project_id(f))
        self.assertEqual(f["Title"], "Ka0s Aura Master")
        f = repo.toc_fields("## Interface: 120001, 16001\r\n## X-Curse-Project-ID: 1698345\r\n")
        self.assertEqual(repo.project_id(f), 1698345)
        self.assertEqual(f["Interface"], "120001, 16001")

    def test_project_id_not_digits(self):
        self.assertIsNone(repo.project_id({"X-Curse-Project-ID": "pending"}))


class GitTest(unittest.TestCase):
    def test_read_at_uses_default_branch_not_worktree(self):
        with tempfile.TemporaryDirectory() as d:
            make_repo(d)
            p = os.path.join(d, "README.md")
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write("A")
            with open(os.path.join(d, "clean.txt"), "w", encoding="utf-8") as f:
                f.write("x")
            git(d, "add", "README.md", "clean.txt")
            git(d, "commit", "-q", "-m", "init")
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write("B")
            self.assertEqual(repo.default_branch(d), "master")
            self.assertEqual(repo.read_at(d, "README.md"), "A")
            self.assertEqual(repo.read_at(d, "README.md", "HEAD"), "A")
            self.assertIsNone(repo.read_at(d, "missing.md"))
            self.assertEqual(repo.dirty(d, ["README.md", "clean.txt"]), ["README.md"])
            with open(os.path.join(d, "new.txt"), "w", encoding="utf-8") as f:
                f.write("n")
            self.assertEqual(repo.dirty(d, ["clean.txt", "new.txt"]), ["new.txt"])

    def test_default_branch_without_origin_head_finds_main(self):
        with tempfile.TemporaryDirectory() as d:
            git(d, "init", "-q", "-b", "main")
            git(d, "config", "user.email", "t@example.com")
            git(d, "config", "user.name", "T")
            with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
                f.write("x\n")
            git(d, "add", "README.md")
            git(d, "commit", "-q", "-m", "init")
            self.assertEqual(repo.default_branch(d), "main")
            self.assertEqual(repo.read_at(d, "README.md"), "x\n")

    def test_read_at_keeps_crlf(self):
        with tempfile.TemporaryDirectory() as d:
            make_repo(d)
            with open(os.path.join(d, "a.toc"), "w", encoding="utf-8", newline="") as f:
                f.write("## Title: X\r\n")
            git(d, "add", "a.toc")
            git(d, "commit", "-q", "-m", "init")
            self.assertEqual(repo.read_at(d, "a.toc"), "## Title: X\r\n")


class RosterTest(unittest.TestCase):
    def setUp(self):
        self.rows = repo.roster_rows(ROSTER)

    def test_roster_rows_addon_table_only(self):
        self.assertEqual([r.folder for r in self.rows],
                         ["AuraMaster", "LibKa0sSkinTester", "PrettyChat", "WhatGroup"])
        am = self.rows[0]
        self.assertEqual(am.name, "Ka0s Aura Master")
        self.assertEqual(am.repo_url, "https://github.com/o/AuraMaster")
        self.assertEqual(am.clients, "Retail · Forever")
        self.assertEqual(am.launcher, "Enabled · Locked · Test mode")
        self.assertEqual(am.skin_preview, "test")

    def test_scope_all_excludes_skin_tester(self):
        got = repo.scope(["all"], self.rows, None)
        self.assertEqual([r.folder for r in got], ["AuraMaster", "PrettyChat", "WhatGroup"])

    def test_scope_named_is_case_insensitive(self):
        got = repo.scope(["prettychat", "AURAMASTER"], self.rows, None)
        self.assertEqual([r.folder for r in got], ["PrettyChat", "AuraMaster"])
        got = repo.scope(["libka0sskintester"], self.rows, None)
        self.assertEqual([r.folder for r in got], ["LibKa0sSkinTester"])

    def test_scope_empty_is_cwd_addon(self):
        self.assertEqual([r.folder for r in repo.scope([], self.rows, "WhatGroup")], ["WhatGroup"])

    def test_scope_unknown_raises(self):
        with self.assertRaises(ValueError) as cm:
            repo.scope(["NoSuch"], self.rows, None)
        self.assertIn("NoSuch", str(cm.exception))
        with self.assertRaises(ValueError):
            repo.scope([], self.rows, None)
        with self.assertRaises(ValueError):
            repo.scope([], self.rows, "LibKa0s")


class VendoredTest(unittest.TestCase):
    def test_vendored_libs_folds_ace(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("AceDB-3.0", "LibStub"):
                os.makedirs(os.path.join(d, "libs", name))
            with open(os.path.join(d, "libs", "embeds.xml"), "w", encoding="utf-8") as f:
                f.write("<Ui/>")
            got = repo.vendored_libs(d)
            self.assertIn("Ace3", got)
            self.assertIn("LibStub", got)
            self.assertIn("AceDB-3.0", got)
            self.assertNotIn("embeds.xml", got)

    def test_vendored_libs_no_libs_dir(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(repo.vendored_libs(d), set())


if __name__ == "__main__":
    unittest.main()
