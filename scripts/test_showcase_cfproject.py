#!/usr/bin/env python3
"""Tests for scripts/showcase/cfproject.py. Run: python3 scripts/test_showcase_cfproject.py"""

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase import cfproject  # noqa: E402

ROSTER = """# Roster

| Addon | Folder | Repository | Clients | Launcher menu entries (launcher-§2) | Skin picker preview (skinning-§10) |
|---|---|---|---|---|---|
| Ka0s Aura Master | `../../AuraMaster/` | https://github.com/o/AuraMaster | Retail · Forever | Enabled | test |
"""

NOTES_OLD = "Tracks buffs, debuffs and cooldowns as bars or icons."
NOTES_NEW = "Tracks buffs, debuffs and cooldowns as bars, icons or lines of text."
LOGO = b"\x89PNG\r\n\x1a\nfake-logo-bytes"

CATEGORIES = ["Buffs & Debuffs", "Combat", "Combat > Healer", "Unit Frames > HUDs"]


def git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True, text=True)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data.encode("utf-8") if isinstance(data, str) else data)


def toc_text(notes=NOTES_NEW, extra=""):
    return ("## Interface: 120001\n## Title: Ka0s Aura Master\n## Notes: %s\n"
            "## X-License: MIT\n## X-Curse-Project-ID: 1698345\n%s" % (notes, extra))


class Fixture:
    """A collection folder: WowAddonStandards/standards/ADDONS.md beside an AuraMaster repo."""

    def __init__(self, d, notes=NOTES_NEW):
        self.root = d
        write(os.path.join(d, "WowAddonStandards", "standards", "ADDONS.md"), ROSTER)
        self.repo = os.path.join(d, "AuraMaster")
        os.makedirs(self.repo)
        git(self.repo, "init", "-q", "-b", "master")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "T")
        git(self.repo, "config", "core.autocrlf", "false")
        write(os.path.join(self.repo, "AuraMaster.toc"), toc_text(notes))
        write(os.path.join(self.repo, "README.md"), "# Aura Master\n\nSee [docs](docs/usage.md).\n")
        write(os.path.join(self.repo, "media", "logos", "auramaster.logo.png"), LOGO)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "init")


def live_read(**over):
    live = {
        "name": "Aura Master (Retail)",
        "summary": NOTES_OLD,
        "description": "# Aura Master\n\nSee [docs](https://github.com/o/AuraMaster/blob/master/docs/usage.md).\n",
        "license": "MIT",
        "sourceUrl": "https://github.com/o/AuraMaster",
        "githubLink": "https://github.com/o/AuraMaster",
        "mainCategory": "Buffs & Debuffs",
        "additionalCategories": ["Combat"],
        "allowComments": True,
        "unlisted": False,
        "projectPages": False,
        "thirdPartyDistribution": False,
        "automaticPackaging": True,
        "wiki": "",
        "donation": None,
        "socials": [{"type": "GitHub", "url": "https://github.com/o/AuraMaster"},
                    {"type": "Discord", "url": "https://discord.gg/x"}],
        "relations": [],
    }
    live.update(over)
    return live


def by_field(rows):
    return {r["field"]: r for r in rows}


class DesiredTest(unittest.TestCase):
    def test_desired_reads_master_not_worktree(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            write(os.path.join(fx.repo, "AuraMaster.toc"), toc_text("Uncommitted notes."))
            write(os.path.join(fx.repo, "README.md"), "# Uncommitted\n")
            want = cfproject.desired(fx.repo, None)
            self.assertEqual(want["summary"], NOTES_NEW)
            self.assertEqual(want["name"], "Aura Master")
            self.assertEqual(want["slug"], "ka0s-aura-master")
            self.assertEqual(want["license"], "MIT")
            self.assertEqual(want["sourceUrl"], "https://github.com/o/AuraMaster")
            self.assertEqual(want["githubLink"], "https://github.com/o/AuraMaster")
            self.assertIn("https://github.com/o/AuraMaster/blob/master/docs/usage.md",
                          want["description"])
            self.assertNotIn("Uncommitted", want["description"])

    def test_name_is_the_readme_h1_with_clients(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            write(os.path.join(fx.repo, "README.md"),
                  "```\n# not this\n```\n\n# Loot History (Retail and Forever)\n\n## Usage\n")
            git(fx.repo, "commit", "-q", "-am", "h1")
            want = cfproject.desired(fx.repo, None)
            self.assertEqual(want["name"], "Loot History (Retail and Forever)")
            row = by_field(cfproject.diff(live_read(name="Ka0s Loot History"), want))["name"]
            self.assertEqual(row["action"], "update")

    def test_readme_without_h1_refuses_the_name(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            write(os.path.join(fx.repo, "README.md"), "No heading here.\n")
            git(fx.repo, "commit", "-q", "-am", "no h1")
            want = cfproject.desired(fx.repo, None)
            self.assertNotIn("name", {k for k in want if k != "refused"})
            self.assertIn("name", want["refused"])
            row = by_field(cfproject.diff(live_read(), want))["name"]
            self.assertTrue(row["action"].startswith("refused: "), row["action"])

    def test_slug_is_compared_never_updated(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            want = cfproject.desired(fx.repo, None)
            rows = by_field(cfproject.diff(live_read(slug="ka0s-aura-master"), want))
            self.assertEqual(rows["slug"]["action"], "same")
            rows = by_field(cfproject.diff(live_read(slug="aura-master-retail"), want))
            self.assertTrue(rows["slug"]["action"].startswith("refused: "), rows["slug"]["action"])
            self.assertIn("ka0s-aura-master", rows["slug"]["action"])
            rows = by_field(cfproject.diff(live_read(), want))
            self.assertEqual(rows["slug"]["action"], "unread")
            self.assertNotIn("update", {r["action"] for r in cfproject.diff(live_read(slug="x"), want)
                                        if r["field"] == "slug"})

    def test_expected_slug_form(self):
        self.assertEqual(cfproject.expected_slug("|cff00ff00Ka0s|r Loot History"), "ka0s-loot-history")
        self.assertEqual(cfproject.expected_slug("Ka0s Premade Groups Filter Extension"),
                         "ka0s-premade-groups-filter-extension")
        # A joined word splits where its case turns (the live slugs: ka0s-trade-craft, ka0s-kick-cd).
        self.assertEqual(cfproject.expected_slug("Ka0s TradeCraft"), "ka0s-trade-craft")
        self.assertEqual(cfproject.expected_slug("Ka0s KickCD"), "ka0s-kick-cd")
        self.assertEqual(cfproject.expected_slug("Ka0s WhatGroup"), "ka0s-what-group")

    def test_license_matches_the_sites_option_name(self):
        # The License tab names the option "MIT License"; the TOC says "MIT". Same license.
        self.assertTrue(cfproject._same("license", "MIT License", "MIT"))
        self.assertTrue(cfproject._same("license", "MIT", "MIT"))
        self.assertFalse(cfproject._same("license", "Apache License version 2.0", "MIT"))

    def test_description_ignores_curseforges_rewrite(self):
        # What CurseForge stores after a save: joined lines, - bullets, *x*, HTML in table cells,
        # %2F decoded, an ellipsis, a trailing slash, a repeated URL, no fence language.
        repo = ("# Ka0s Thing\n\n![Tests](https://img.shields.io/badge/Tests-5%2F5_passing-green)\n<br>\n"
                "It keeps\nyour bags tidy...\n\n*   One _two_ **three**\n\n"
                "| Verb | Does |\n| ---- | ---- |\n| `/t go` | Opens **it** |\n\n"
                "See (<https://example.com/a>) and [docs](https://example.com/b/).\n\n"
                "```lua\nlocal x = 1\n```\n")
        live = ("# Ka0s Thing\n\n![Tests](https://img.shields.io/badge/Tests-5/5_passing-green)\n\n"
                "It keeps your bags tidy\u2026\n\n- One *two* **three**\n\n"
                "|Verb |Does |\n|-- |-- |\n|<code>/t go</code> |Opens <strong>it</strong> |\n\n"
                "See ([https://example.com/a](https://example.com/a)) and [docs](https://example.com/b).\n\n"
                "```\nlocal x = 1\n```\n")
        self.assertTrue(cfproject._same("description", live, repo))

    def test_description_reads_a_linked_badge(self):
        image = "https://img.shields.io/badge/Tests-5%s5_passing-green"
        target = "https://github.com/o/r/blob/master/docs/automated-tests/RESULTS.md"
        want = "# T\n\n[![Tests](%s)](%s)\n" % (image % "%2F", target)
        for live in ("# T\n\n[![Tests](%s)](%s)\n" % (image % "/", target),
                     '<h1>T</h1><p><a href="%s"><img src="%s" alt="Tests"></a></p>' % (target, image % "%2F")):
            with self.subTest(live=live):
                self.assertTrue(cfproject._same("description", live, want))
        # A page still showing the bare badge, or linking elsewhere, is a difference to sync.
        self.assertFalse(cfproject._same("description", "# T\n\n![Tests](%s)\n" % (image % "/"), want))
        self.assertFalse(cfproject._same("description", want.replace("RESULTS", "README"), want))

    def test_description_still_catches_a_word_change(self):
        repo = "# Thing\n\nThe window fades in.\n"
        self.assertFalse(cfproject._same("description", "# Thing\n\nThe window opens.\n", repo))
        self.assertFalse(cfproject._same("description", "# Thing\n\nThe window fades in.\n",
                                         repo + "\n[More](https://example.com/more)\n"))
        self.assertIn("+fades in", cfproject._token_diff("# Thing\n\nThe window.\n", repo))

    def test_relation_names_ignore_surrounding_spaces(self):
        # CurseForge's own project name can carry a trailing space ("ForeverDB ").
        live = [{"project": "ForeverDB ", "type": "Required Dependency"}]
        want = [{"project": "ForeverDB", "type": "Required Dependency"}]
        self.assertTrue(cfproject._same("relations", live, want))

    def test_absent_key_is_unmanaged(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            want = cfproject.desired(fx.repo, {"schemaVersion": 1,
                                               "categories": {"main": "Combat", "additional": []}})
            self.assertEqual(want["mainCategory"], "Combat")
            for key in ("allowComments", "wiki", "donation", "socials", "relations", "logo"):
                self.assertNotIn(key, want)
            rows = by_field(cfproject.diff(live_read(), want))
            self.assertEqual(rows["allowComments"]["action"], "unmanaged")
            self.assertEqual(rows["relations"]["action"], "unmanaged")
            self.assertEqual(rows["logo"]["action"], "unmanaged")
            self.assertEqual(rows["mainCategory"]["action"], "update")
            self.assertEqual(rows["additionalCategories"]["action"], "update")

    def test_summary_over_256_refused(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d, notes="x" * 257)
            want = cfproject.desired(fx.repo, None)
            self.assertIn("summary", want["refused"])
            row = by_field(cfproject.diff(live_read(), want))["summary"]
            self.assertTrue(row["action"].startswith("refused: "), row["action"])
            self.assertIn("256", row["action"])

    def test_logo_compared_by_sha(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            sha = hashlib.sha256(LOGO).hexdigest()
            same = cfproject.desired(fx.repo, {"schemaVersion": 1,
                                               "logo": {"sha256": sha, "date": "2026-12-10"}})
            self.assertEqual(by_field(cfproject.diff(live_read(), same))["logo"]["action"], "same")
            other = cfproject.desired(fx.repo, {"schemaVersion": 1,
                                                "logo": {"sha256": "0" * 64, "date": "2026-12-10"}})
            self.assertEqual(by_field(cfproject.diff(live_read(), other))["logo"]["action"], "update")


    def test_slug_from_a_colored_toc_title_name_from_the_readme(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            title = ("Ka0s |cffff0000P|cffff9900r|cffffff00e|cff00ff00t|cff00ffaat|cff00ffffy|r "
                     "|cff0000ffC|cff9900ffh|cffff00ffa|cffff0099t|r")
            write(os.path.join(fx.repo, "AuraMaster.toc"),
                  toc_text().replace("## Title: Ka0s Aura Master", "## Title: " + title))
            write(os.path.join(fx.repo, "README.md"), "# Pretty Chat (Retail and Forever)\n")
            git(fx.repo, "commit", "-q", "-am", "colored title")
            want = cfproject.desired(fx.repo, None)
            self.assertEqual(want["name"], "Pretty Chat (Retail and Forever)")
            self.assertEqual(want["slug"], "ka0s-pretty-chat")
            self.assertNotIn("name", want.get("refused") or {})
            row = by_field(cfproject.diff(live_read(name="Pretty Chat (Retail and Forever)"), want))["name"]
            self.assertEqual(row["action"], "same")


class DiffTest(unittest.TestCase):
    def test_diff_detects_aura_master_summary_drift(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            rows = by_field(cfproject.diff(live_read(), cfproject.desired(fx.repo, None)))
            self.assertEqual(rows["summary"]["action"], "update")
            self.assertEqual(rows["summary"]["live"], NOTES_OLD)
            self.assertEqual(rows["summary"]["repo"], NOTES_NEW)
            self.assertEqual(rows["name"]["action"], "update")
            self.assertEqual(rows["license"]["action"], "same")
            self.assertEqual(rows["sourceUrl"]["action"], "same")
            self.assertEqual(rows["description"]["action"], "same")

    def test_managed_field_left_out_of_live_is_unread(self):
        want = {"name": "Ka0s X", "githubLink": "https://github.com/o/X", "summary": "s"}
        rows = by_field(cfproject.diff({"summary": None}, want))
        self.assertEqual(rows["name"]["action"], "unread")
        self.assertEqual(rows["githubLink"]["action"], "unread")
        # A key that was read, even as null, still compares.
        self.assertEqual(rows["summary"]["action"], "update")
        self.assertEqual(rows["license"]["action"], "unmanaged")
        # githubLink counts as read when socials was read.
        rows = by_field(cfproject.diff({"socials": []}, want))
        self.assertEqual(rows["githubLink"]["action"], "update")

    def test_description_ignores_line_endings_and_trailing_spaces(self):
        want = {"description": "# T\n\nline\n"}
        live = {"description": "# T  \r\n\r\nline\r\n\r\n"}
        self.assertEqual(by_field(cfproject.diff(live, want))["description"]["action"], "same")
        live = {"description": "# T\n\nother\n"}
        self.assertEqual(by_field(cfproject.diff(live, want))["description"]["action"], "update")

    def test_category_order_does_not_matter(self):
        want = {"additionalCategories": ["Combat", "Combat > Healer"]}
        live = {"additionalCategories": ["Combat > Healer", "Combat"]}
        self.assertEqual(by_field(cfproject.diff(live, want))["additionalCategories"]["action"], "same")

    def test_unknown_live_category_list_refuses(self):
        want = {"mainCategory": "Not A Category"}
        live = {"mainCategory": "Combat", "categoryList": CATEGORIES}
        row = by_field(cfproject.diff(live, want))["mainCategory"]
        self.assertTrue(row["action"].startswith("refused: "), row["action"])


class ValidateTest(unittest.TestCase):
    def good(self):
        return {"schemaVersion": 1,
                "categories": {"main": "Buffs & Debuffs", "additional": ["Combat"]},
                "flags": {"allowComments": True, "unlisted": False, "projectPages": False,
                          "thirdPartyDistribution": False, "automaticPackaging": True},
                "wiki": "", "donation": None,
                "socials": [{"type": "Discord", "url": "https://discord.gg/x"}],
                "relations": [{"project": "EllesmereUI", "type": "Optional Dependency"}],
                "logo": {"sha256": "a" * 64, "date": "2026-12-10"}}

    def test_good_file_passes(self):
        self.assertEqual(cfproject.validate_cfjson(self.good(), CATEGORIES), [])
        self.assertEqual(cfproject.validate_cfjson(self.good(), None), [])

    def test_unknown_category_rejected(self):
        data = self.good()
        data["categories"]["additional"].append("Combat > Tank")
        errors = cfproject.validate_cfjson(data, CATEGORIES)
        self.assertTrue(any("Combat > Tank" in e for e in errors), errors)
        # Without a live list the name is not checked.
        self.assertEqual(cfproject.validate_cfjson(data, None), [])

    def test_schema_errors(self):
        data = self.good()
        data["schemaVersion"] = 2
        data["flags"]["bogus"] = True
        data["socials"].append({"type": "GitHub", "url": "https://github.com/o/r"})
        data["logo"]["sha256"] = "nothex"
        data["extra"] = 1
        errors = cfproject.validate_cfjson(data, None)
        for word in ("schemaVersion", "bogus", "GitHub", "sha256", "extra"):
            self.assertTrue(any(word in e for e in errors), (word, errors))


class SeedTest(unittest.TestCase):
    def test_seed_from_live_round_trips(self):
        seeded = cfproject.seed_from_live(live_read(), "b" * 64)
        self.assertEqual(cfproject.validate_cfjson(seeded, None), [])
        self.assertEqual(seeded["categories"], {"main": "Buffs & Debuffs", "additional": ["Combat"]})
        self.assertEqual(seeded["socials"], [{"type": "Discord", "url": "https://discord.gg/x"}])
        self.assertEqual(seeded["logo"]["sha256"], "b" * 64)
        self.assertTrue(seeded["flags"]["automaticPackaging"])

    def test_seed_relations_drops_vendored(self):
        toc = {"Dependencies": "", "OptionalDeps": "Ace3, LibStub, EllesmereUI"}
        rel = cfproject.seed_relations(toc, {"Ace3", "LibStub", "AceDB-3.0"})
        self.assertEqual([r["project"] for r in rel], ["EllesmereUI"])
        self.assertEqual(rel[0]["type"], "Optional Dependency")
        rel = cfproject.seed_relations({"Dependencies": "Details"}, set())
        self.assertEqual(rel, [{"project": "Details", "type": "Required Dependency"}])


def on_branch(fx, branch="work"):
    """The fixture with a work branch checked out that differs from master in every ref-read source."""
    git(fx.repo, "checkout", "-q", "-b", branch)
    write(os.path.join(fx.repo, "AuraMaster.toc"), toc_text("Notes from the work branch."))
    write(os.path.join(fx.repo, "README.md"),
          "# Aura Master (Retail)\n\nBranch text, see [docs](docs/usage.md) and ![shot](media/a.png).\n")
    write(os.path.join(fx.repo, "media", "logos", "auramaster.logo.png"), LOGO + b"-new")
    git(fx.repo, "add", "-A")
    git(fx.repo, "commit", "-q", "-m", "work")


class RefTest(unittest.TestCase):
    """`ref=` and `readme=`: the page as it will be once a work branch is merged (and bumped)."""

    def test_ref_reads_the_branch_and_links_name_the_default_branch(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            on_branch(fx)
            cf = {"schemaVersion": 1, "logo": {"sha256": hashlib.sha256(LOGO).hexdigest()}}
            want = cfproject.desired(fx.repo, cf, ref="work")
            self.assertEqual(want["summary"], "Notes from the work branch.")
            self.assertEqual(want["name"], "Aura Master (Retail)")
            self.assertEqual(want["logo"]["sha256"], hashlib.sha256(LOGO + b"-new").hexdigest())
            self.assertIn("Branch text", want["description"])
            self.assertIn("https://github.com/o/AuraMaster/blob/master/docs/usage.md", want["description"])
            self.assertIn("https://raw.githubusercontent.com/o/AuraMaster/master/media/a.png",
                          want["description"])
            self.assertNotIn("/work/", want["description"])
            # Without a ref, the default branch is still the source, wherever HEAD is.
            self.assertEqual(cfproject.desired(fx.repo, None)["summary"], NOTES_NEW)

    def test_toc_only_on_the_ref_is_found(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            git(fx.repo, "rm", "-q", "AuraMaster.toc")
            git(fx.repo, "commit", "-q", "-m", "no toc")
            on_branch(fx)
            self.assertNotIn("summary", cfproject.desired(fx.repo, None))
            self.assertEqual(cfproject.desired(fx.repo, None, ref="work")["summary"],
                             "Notes from the work branch.")

    def test_readme_text_replaces_the_refs_readme(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Fixture(d)
            text = "# Aura Master (Forever)\n\n[docs](docs/usage.md)\n\n## Version History\n\n- 2.3.0 new\n"
            want = cfproject.desired(fx.repo, None, readme_text=text)
            self.assertEqual(want["name"], "Aura Master (Forever)")
            self.assertIn("2.3.0 new", want["description"])
            self.assertIn("/blob/master/docs/usage.md", want["description"])
            self.assertEqual(want["summary"], NOTES_NEW)


class ApprovalTest(unittest.TestCase):
    """The owner's yes, stored per field, and what an apply may still write against it."""

    WANT = {"name": "X (Retail)", "summary": "s2", "slug": "ka0s-x", "license": "MIT",
            "description": "# X\n\nThe window fades in.\n"}
    LIVE = {"name": "X", "summary": "s1", "slug": "x", "license": "MIT", "description": "# X\n\nOld.\n"}

    def approve(self, want=None, live=None, **kw):
        want = want or self.WANT
        return cfproject.approval("X", cfproject.diff(live or self.LIVE, want), **kw)

    def gate(self, approval, want=None, live=None):
        return cfproject.gate(cfproject.diff(live or self.LIVE, want or self.WANT), approval)

    def test_approval_holds_the_update_rows_only(self):
        a = self.approve()
        self.assertEqual(sorted(a["fields"]), ["description", "name", "summary"])
        self.assertEqual(a["fields"]["summary"], "s2")
        self.assertEqual(a["fields"]["description"], cfproject.description_hash(self.WANT["description"]))
        self.assertEqual(cfproject.validate_approval(a, "X"), [])

    def test_everything_as_approved_is_written(self):
        got = self.gate(self.approve())
        self.assertEqual(got["write"], ["name", "summary", "description"])
        self.assertEqual(got["left"], [])

    def test_description_matches_by_words_and_links(self):
        a = self.approve()
        same = dict(self.WANT, description="# X\r\n\r\nThe window\r\nfades in.\r\n")
        self.assertIn("description", self.gate(a, same)["write"])
        other = dict(self.WANT, description="# X\n\nThe window slides in.\n")
        got = self.gate(a, other)
        self.assertNotIn("description", got["write"])
        self.assertEqual([x["field"] for x in got["left"]], ["description"])
        linked = dict(self.WANT, description="# X\n\nThe [window](https://example.com/w) fades in.\n")
        self.assertNotIn("description", self.gate(a, linked)["write"])

    def test_a_field_not_shown_is_left_alone(self):
        got = self.gate(self.approve(), dict(self.WANT, license="GPL"))
        self.assertNotIn("license", got["write"])
        self.assertEqual([x["field"] for x in got["left"]], ["license"])

    def test_a_changed_expected_value_is_left_alone(self):
        got = self.gate(self.approve(), dict(self.WANT, summary="s3"))
        self.assertEqual(got["write"], ["name", "description"])
        self.assertEqual([x["field"] for x in got["left"]], ["summary"])

    def test_a_page_already_matching_writes_nothing(self):
        a = self.approve()
        live = dict(self.LIVE, name="X (Retail)", summary="s2", description=self.WANT["description"])
        self.assertEqual(self.gate(a, live=live), {"write": [], "left": []})

    def test_an_unread_field_is_left_not_passed(self):
        live = {k: v for k, v in self.LIVE.items() if k not in ("summary", "license")}
        got = self.gate(self.approve(), live=live)
        self.assertEqual([x["field"] for x in got["left"]], ["summary", "license"])

    def test_an_approved_field_now_refused_or_unmanaged_is_left(self):
        a = self.approve()
        refused = dict(self.WANT, refused={"summary": "too long"})
        self.assertEqual([x["field"] for x in self.gate(a, refused)["left"]], ["summary"])
        gone = {k: v for k, v in self.WANT.items() if k != "summary"}
        self.assertEqual([x["field"] for x in self.gate(a, gone)["left"]], ["summary"])

    def test_the_slug_is_never_approved_or_written(self):
        a = self.approve()
        self.assertNotIn("slug", a["fields"])
        a["fields"]["slug"] = "ka0s-x"
        self.assertTrue(any("slug" in e for e in cfproject.validate_approval(a, "X")))
        self.assertNotIn("slug", self.gate(self.approve())["write"])

    def test_the_logo_is_approved_by_the_repo_files_hash(self):
        def want(sha):
            return dict(self.WANT, logo={"path": "p", "sha256": sha, "recorded": "0" * 64})
        a = self.approve(want("a" * 64))
        self.assertEqual(a["fields"]["logo"], "a" * 64)
        self.assertIn("logo", self.gate(a, want("a" * 64))["write"])
        self.assertNotIn("logo", self.gate(a, want("b" * 64))["write"])

    def test_a_null_value_can_be_approved(self):
        a = self.approve({"donation": None}, {"donation": "https://example.com"})
        self.assertEqual(a["fields"], {"donation": None})
        self.assertEqual(self.gate(a, {"donation": None}, {"donation": "https://example.com"})["write"],
                         ["donation"])

    def test_a_preview_readme_always_lists_the_description(self):
        live = dict(self.LIVE, description=self.WANT["description"])
        self.assertNotIn("description", self.approve(live=live)["fields"])
        self.assertIn("description", self.approve(live=live, preview=True)["fields"])
        # Not one that cannot be written, though.
        refused = dict(self.WANT, refused={"description": "no owner"})
        self.assertNotIn("description", self.approve(refused, preview=True)["fields"])

    def test_validate_approval(self):
        good = self.approve()
        for bad in ([], dict(good, schemaVersion=2), dict(good, fields=[]), dict(good, addon="Y"),
                    dict(good, fields={"bogus": 1}), dict(good, fields={"description": "plain text"})):
            self.assertTrue(cfproject.validate_approval(bad, "X"), bad)


class SpecTest(unittest.TestCase):
    """The command spec's half of the preview and approval rules."""

    def setUp(self):
        path = os.path.join(os.path.dirname(HERE), "commands", "wow-update-curseforge-project.md")
        with open(path, encoding="utf-8") as f:
            self.text = " ".join(f.read().split())

    def test_apply_refuses_a_preview(self):
        self.assertIn("**Refuse these, and stop before opening the browser:** `ref=` or `readme=` with `apply`",
                      self.text)
        self.assertIn("write anything to CurseForge from a preview", self.text)

    def test_only_an_approval_skips_the_question(self):
        self.assertIn("without `approved=`, `apply` always asks", self.text)
        self.assertIn("cf-diff <path> <live.json> --approved <file>", self.text)
        self.assertIn("**Never write these and never ask about them.**", self.text)


if __name__ == "__main__":
    unittest.main()
