#!/usr/bin/env python3
"""Tests for scripts/showcase/cli.py and bin/ka0s-showcase. Run: python3 scripts/test_showcase_cli.py"""

import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase import cli  # noqa: E402
from test_showcase_spec import EXAMPLE  # noqa: E402

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = os.path.dirname(HERE)
WRAPPER = os.path.join(ROOT, "bin", "ka0s-showcase")


def git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True, text=True)


def make_repo(d):
    git(d, "init", "-q", "-b", "master")
    git(d, "config", "user.email", "t@example.com")
    git(d, "config", "user.name", "T")
    git(d, "config", "core.autocrlf", "false")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def run(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli.main(argv)
    return code, json.loads(buf.getvalue())


class ValidateCli(unittest.TestCase):
    def test_validate_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "media", "screenshots", "showcase.json")
            write(path, json.dumps(EXAMPLE))
            code, out = run(["validate", d])
            self.assertEqual(code, 0, out)
            self.assertTrue(out["ok"])
            self.assertEqual(out["errors"], [])
            bad = copy.deepcopy(EXAMPLE)
            bad["slides"][1]["callouts"][0]["target"] = [1.5, 0.2]
            write(path, json.dumps(bad))
            code, out = run(["validate", d])
            self.assertEqual(code, 2)
            self.assertFalse(out["ok"])
            self.assertTrue(any("02-spell-categories" in e for e in out["errors"]), out)

    def test_validate_missing_file_is_error(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = run(["validate", d])
            self.assertEqual(code, 2)
            self.assertTrue(out["errors"])


class MatchCli(unittest.TestCase):
    def test_match_maps_shots_and_skin_shots(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "media", "screenshots", "showcase.json"), json.dumps(EXAMPLE))
            caps = os.path.join(d, "media", "screenshots", "captures", "raw")
            for n in ("01-Hero.PNG", "02-spell-categories.jpg", "03-unlocked.png",
                      "skin-ka0s.png", "skin-obsidian.png"):
                write(os.path.join(caps, n), "x")
            code, out = run(["match", d])
            self.assertEqual(code, 0, out)
            self.assertEqual(out["mapping"]["01-hero"], "01-Hero.PNG")
            self.assertEqual(out["skins"], {"ka0s": "skin-ka0s.png", "obsidian": "skin-obsidian.png"})

    def test_match_reports_how_each_pair_was_made(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "media", "screenshots", "showcase.json"), json.dumps(EXAMPLE))
            caps = os.path.join(d, "media", "screenshots", "captures", "raw")
            for i, n in enumerate(("01-WoWScrnShot_1.png", "02-WoWScrnShot_2.png", "03-WoWScrnShot_3.png",
                                   "WoWScrnShot_4.png", "WoWScrnShot_5.png")):
                write(os.path.join(caps, n), "x")
                os.utime(os.path.join(caps, n), (1000 + i, 1000 + i))
            code, out = run(["match", d])
            self.assertEqual(code, 0, out)
            self.assertEqual(out["mapping"]["01-hero"], "01-WoWScrnShot_1.png")
            self.assertEqual(out["skins"], {"ka0s": "WoWScrnShot_4.png", "obsidian": "WoWScrnShot_5.png"})
            self.assertEqual(out["matchedBy"]["01-hero"], "number")
            self.assertEqual(out["matchedBy"]["ka0s"], "skin-order")
            self.assertEqual(out["guessed"], [])

    def test_match_moves_old_top_level_captures_into_raw(self):
        # red under: captures/raw/ (2.21.0); an older run left the captures in captures/ itself
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "media", "screenshots", "showcase.json"), json.dumps(EXAMPLE))
            caps = os.path.join(d, "media", "screenshots", "captures")
            for n in ("01-hero.png", "02-spell-categories.png", "03-unlocked.png",
                      "skin-ka0s.png", "skin-obsidian.png"):
                write(os.path.join(caps, n), n)
            write(os.path.join(caps, "crops", "01-hero.png"), "crop")
            write(os.path.join(caps, "extra", "a.png"), "x")
            code, out = run(["match", d])
            self.assertEqual(code, 0, out)
            self.assertIn("01-hero.png", out["movedToRaw"])
            self.assertIn("extra", out["movedToRaw"])
            with open(os.path.join(caps, "raw", "01-hero.png"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "01-hero.png")       # moved, bytes untouched
            self.assertTrue(os.path.isfile(os.path.join(caps, "crops", "01-hero.png")))
            self.assertFalse(os.path.exists(os.path.join(caps, "01-hero.png")))

    def test_match_ignores_non_image_files(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "media", "screenshots", "showcase.json"), json.dumps(EXAMPLE))
            caps = os.path.join(d, "media", "screenshots", "captures", "raw")
            write(os.path.join(caps, "Thumbs.db"), "x")
            write(os.path.join(caps, "desktop.ini"), "x")
            code, out = run(["match", d])
            self.assertEqual(code, 2, out)
            self.assertEqual(out["mapping"], {})
            self.assertEqual(out["unused"], [])

    def test_non_object_showcase_json_is_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "media", "screenshots", "showcase.json"), "[]")
            os.makedirs(os.path.join(d, "media", "screenshots", "captures", "raw"))
            for cmd in ("match", "staleness"):
                code, out = run([cmd, d])
                self.assertEqual(code, 2, (cmd, out))
                self.assertIn("JSON object", out["errors"][0])

    def test_unexpected_exception_is_json_exit_1(self):
        orig = cli.COMMANDS["validate"]
        cli.COMMANDS["validate"] = lambda args: 1 / 0
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                code, out = run(["validate", "."])
        finally:
            cli.COMMANDS["validate"] = orig
        self.assertEqual(code, 1)
        self.assertFalse(out["ok"])
        self.assertIn("ZeroDivisionError", out["errors"][0])

    def test_match_missing_capture_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "media", "screenshots", "showcase.json"), json.dumps(EXAMPLE))
            os.makedirs(os.path.join(d, "media", "screenshots", "captures", "raw"))
            code, out = run(["match", d])
            self.assertEqual(code, 2)
            self.assertTrue(any("no capture" in e for e in out["errors"]), out)


README = "# T\n\nintro [d](docs/x.md#y)\n\n## Usage\n\nuse\n"
TOC = "## Title: Ka0s Thing\n## Notes: A thing.\n"


class DescribeCli(unittest.TestCase):
    def setup_repo(self, d):
        make_repo(d)
        git(d, "remote", "add", "origin", "https://github.com/o/Thing.git")
        write(os.path.join(d, "README.md"), README)
        write(os.path.join(d, "Thing.toc"), TOC)
        git(d, "add", ".")
        git(d, "commit", "-q", "-m", "init")

    def test_describe_absolutizes_default_branch_readme(self):
        with tempfile.TemporaryDirectory() as d:
            self.setup_repo(d)
            code, out = run(["describe", d])
            self.assertEqual(code, 0, out)
            self.assertIn("https://github.com/o/Thing/blob/master/docs/x.md#y", out["description"])
            self.assertEqual(out["branch"], "master")
            self.assertEqual(out["toc"], "Thing.toc")

    def test_describe_refuses_dirty_readme(self):
        with tempfile.TemporaryDirectory() as d:
            self.setup_repo(d)
            write(os.path.join(d, "README.md"), README + "\nmore\n")
            code, out = run(["describe", d])
            self.assertEqual(code, 4)
            self.assertFalse(out["ok"])
            self.assertEqual(out["dirty"], ["README.md"])

    def test_describe_refuses_dirty_toc(self):
        with tempfile.TemporaryDirectory() as d:
            self.setup_repo(d)
            write(os.path.join(d, "Thing.toc"), TOC + "## Version: 2\n")
            code, out = run(["describe", d])
            self.assertEqual(code, 4)
            self.assertEqual(out["dirty"], ["Thing.toc"])


class ReadmeScreenshotsCli(unittest.TestCase):
    def test_rewrites_section_in_place_keeping_crlf(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "README.md"), "# T\r\n\r\nintro\r\n\r\n## Usage\r\n\r\nuse\r\n")
            items = os.path.join(d, "items.json")
            write(items, json.dumps([{"caption": "A", "url": "https://media.forgecdn.net/a.jpg",
                                      "alt": "A"}]))
            code, out = run(["readme-screenshots", d, items])
            self.assertEqual(code, 0, out)
            self.assertTrue(out["changed"])
            with open(os.path.join(d, "README.md"), encoding="utf-8", newline="") as f:
                text = f.read()
            self.assertIn("## Screenshots\r\n", text)
            self.assertIn("![A](https://media.forgecdn.net/a.jpg)", text)
            self.assertEqual(text.count("\n"), text.count("\r\n"))


class ScopeCli(unittest.TestCase):
    def test_scope_reads_roster_rows(self):
        from test_showcase_repo import ROSTER
        with tempfile.TemporaryDirectory() as d:
            roster = os.path.join(d, "WowAddonStandards", "standards", "ADDONS.md")
            write(roster, ROSTER)
            code, out = run(["scope", "--roster", roster, "all"])
            self.assertEqual(code, 0, out)
            folders = [a["folder"] for a in out["addons"]]
            self.assertEqual(folders, ["AuraMaster", "PrettyChat", "WhatGroup"])
            self.assertEqual(out["addons"][0]["path"], os.path.join(d, "AuraMaster"))
            code, out = run(["scope", "--roster", roster, "Nope"])
            self.assertEqual(code, 2)


class CfSeedCli(unittest.TestCase):
    """`cf-seed` turns a live read into a docs/curseforge.json (SS-09: the spec's seeding step)."""

    LIVE = {"name": "Thing (Retail)", "mainCategory": "Combat", "additionalCategories": ["Buffs & Debuffs"],
            "allowComments": True, "unlisted": False, "wiki": "",
            "socials": [{"type": "GitHub", "url": "https://github.com/o/Thing"},
                        {"type": "Discord", "url": "https://discord.gg/x"}],
            "relations": [], "categoryList": ["Combat", "Buffs & Debuffs"]}

    def setup_repo(self, tmp, live=None):
        d = os.path.join(tmp, "Thing")
        os.makedirs(os.path.join(d, "libs", "AceAddon-3.0"))
        os.makedirs(os.path.join(d, "libs", "LibStub"))
        make_repo(d)
        write(os.path.join(d, "Thing.toc"),
              TOC + "## Dependencies: Ace3, LibStub\n## OptionalDeps: EllesmereUI\n")
        os.makedirs(os.path.join(d, "media", "logos"))
        with open(os.path.join(d, "media", "logos", "thing.logo.png"), "wb") as f:
            f.write(b"logo-bytes")
        git(d, "add", ".")
        git(d, "commit", "-q", "-m", "init")
        path = os.path.join(tmp, "live.json")
        write(path, json.dumps(live or self.LIVE))
        return d, path

    def test_seed_prints_without_writing(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            d, live = self.setup_repo(tmp)
            code, out = run(["cf-seed", d, live])
            self.assertEqual(code, 0, out)
            cf = out["curseforge"]
            self.assertEqual(cf["categories"], {"main": "Combat", "additional": ["Buffs & Debuffs"]})
            self.assertEqual(cf["socials"], [{"type": "Discord", "url": "https://discord.gg/x"}])
            self.assertEqual(cf["logo"]["sha256"], hashlib.sha256(b"logo-bytes").hexdigest())
            self.assertEqual(out["suggestedRelations"],
                             [{"project": "EllesmereUI", "type": "Optional Dependency"}])
            self.assertEqual(out["errors"], [])
            self.assertFalse(out["written"])
            self.assertFalse(os.path.exists(os.path.join(d, "docs", "curseforge.json")))

    def test_seed_write_refuses_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, live = self.setup_repo(tmp)
            code, out = run(["cf-seed", d, live, "--write"])
            self.assertEqual(code, 0, out)
            self.assertTrue(out["written"])
            with open(os.path.join(d, "docs", "curseforge.json"), "rb") as f:
                raw = f.read()
            self.assertNotIn(b"\r", raw)
            self.assertTrue(raw.endswith(b"\n"))
            self.assertEqual(json.loads(raw)["schemaVersion"], 1)
            code, out = run(["cf-seed", d, live, "--write"])
            self.assertEqual(code, 2)
            self.assertIn("already exists", out["errors"][0])

    def test_seed_write_follows_the_repo_eol_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, live = self.setup_repo(tmp)
            write(os.path.join(d, ".gitattributes"), "* text=auto eol=crlf\n")
            code, out = run(["cf-seed", d, live, "--write"])
            self.assertEqual(code, 0, out)
            with open(os.path.join(d, "docs", "curseforge.json"), "rb") as f:
                raw = f.read()
            self.assertTrue(raw.endswith(b"}\r\n"))
            self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))

    def test_seed_refuses_unknown_category(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, live = self.setup_repo(tmp, dict(self.LIVE, mainCategory="Nope"))
            code, out = run(["cf-seed", d, live, "--write"])
            self.assertEqual(code, 2)
            self.assertTrue(any("Nope" in e for e in out["errors"]), out)
            self.assertFalse(os.path.exists(os.path.join(d, "docs", "curseforge.json")))


class CfRefCli(unittest.TestCase):
    """`--ref`, `--readme`, `--save-approval` and `--approved`: the release's preview and its apply.
    Everything is a throwaway repo and a hand-written live.json; no browser and no network."""

    def fixture(self, tmp):
        d = os.path.join(tmp, "Thing")
        os.makedirs(d)
        make_repo(d)
        git(d, "remote", "add", "origin", "https://github.com/o/Thing.git")
        write(os.path.join(d, "Thing.toc"), "## Title: Ka0s Thing\n## Notes: Old notes.\n")
        write(os.path.join(d, "README.md"), "# Thing (Retail)\n\nSee [docs](docs/a.md).\n")
        write(os.path.join(d, "docs", "curseforge.json"),
              json.dumps({"schemaVersion": 1, "flags": {"allowComments": True}}))
        git(d, "add", "-A")
        git(d, "commit", "-q", "-m", "init")
        git(d, "checkout", "-q", "-b", "work")
        write(os.path.join(d, "Thing.toc"), "## Title: Ka0s Thing\n## Notes: New notes.\n")
        write(os.path.join(d, "docs", "curseforge.json"),
              json.dumps({"schemaVersion": 1, "flags": {"allowComments": False}}))
        git(d, "commit", "-q", "-am", "work")
        live = os.path.join(tmp, "live.json")
        write(live, json.dumps({
            "name": "Thing (Retail)", "summary": "Old notes.", "slug": "ka0s-thing", "allowComments": True,
            "description": "# Thing (Retail)\n\nSee [docs](https://github.com/o/Thing/blob/master/docs/a.md).\n"}))
        after = os.path.join(tmp, "after.md")
        write(after, "# Thing (Retail)\n\nSee [docs](docs/a.md).\n\n## Version History\n\n2.3.0 fades in.\n")
        return d, live, after

    def actions(self, out):
        return {r["field"]: r["action"] for r in out["rows"]}

    def test_ref_reaches_every_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, live, after = self.fixture(tmp)
            code, out = run(["cf-desired", d, "--ref", "work"])
            self.assertEqual(code, 0, out)
            self.assertEqual(out["desired"]["summary"], "New notes.")
            self.assertIs(out["desired"]["allowComments"], False)
            self.assertEqual((out["branch"], out["ref"]), ("master", "work"))
            code, out = run(["cf-desired", d])
            self.assertEqual(out["desired"]["summary"], "Old notes.")
            self.assertIs(out["desired"]["allowComments"], True)
            code, out = run(["cf-diff", d, live, "--ref", "work", "--readme", after])
            self.assertEqual(code, 0, out)
            acts = self.actions(out)
            self.assertEqual({f for f, a in acts.items() if a == "update"},
                             {"summary", "allowComments", "description"})
            self.assertEqual({f for f, a in self.actions(run(["cf-diff", d, live])[1]).items()
                              if a == "update"}, set())
            code, out = run(["describe", d, "--ref", "work", "--readme", after])
            self.assertEqual(code, 0, out)
            self.assertEqual(out["branch"], "master")
            self.assertIn("2.3.0 fades in", out["description"])
            self.assertIn("/blob/master/docs/a.md", out["description"])

    def test_describe_reads_the_refs_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, _, _ = self.fixture(tmp)
            write(os.path.join(d, "README.md"), "# Thing (Retail)\n\nBranch [docs](docs/a.md).\n")
            git(d, "commit", "-q", "-am", "readme")
            self.assertIn("Branch", run(["describe", d, "--ref", "work"])[1]["description"])
            self.assertNotIn("Branch", run(["describe", d])[1]["description"])

    def test_an_unknown_ref_or_readme_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, live, _ = self.fixture(tmp)
            for argv in (["cf-desired", d, "--ref", "nope"], ["cf-diff", d, live, "--ref", "nope"],
                         ["describe", d, "--ref=-x"], ["cf-desired", d, "--readme", d + "/none.md"]):
                code, out = run(argv)
                self.assertEqual(code, 2, argv)
                self.assertTrue(out["errors"])

    def test_apply_refuses_ref_and_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, live, after = self.fixture(tmp)
            ok = os.path.join(tmp, "approved.json")
            self.assertEqual(run(["cf-diff", d, live, "--ref", "work", "--save-approval", ok])[0], 0)
            for extra in (["--ref", "work"], ["--readme", after], ["--save-approval", ok]):
                code, out = run(["cf-diff", d, live, "--approved", ok] + extra)
                self.assertEqual(code, 2, extra)
                self.assertNotIn("write", out)

    def test_preview_then_merge_then_apply(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, live, after = self.fixture(tmp)
            ok = os.path.join(tmp, "approved.json")
            code, out = run(["cf-diff", d, live, "--ref", "work", "--readme", after, "--save-approval", ok])
            self.assertEqual((code, out["approval"]), (0, ok))
            # Before the merge the default branch still wants the old values: nothing approved is due.
            code, out = run(["cf-diff", d, live, "--approved", ok])
            self.assertEqual((code, out["write"]), (0, []))
            # The bump writes the previewed README; the merge publishes it.
            with open(after, encoding="utf-8") as f:
                write(os.path.join(d, "README.md"), f.read())
            git(d, "commit", "-q", "-am", "Release 2.3.0")
            git(d, "checkout", "-q", "master")
            git(d, "merge", "-q", "--no-ff", "work", "-m", "merge")
            code, out = run(["cf-diff", d, live, "--approved", ok])
            self.assertEqual(code, 0, out)
            self.assertEqual(out["write"], ["summary", "allowComments", "description"])
            self.assertEqual(out["left"], [])
            # A README that is not the one shown is left alone and reported.
            write(os.path.join(d, "README.md"), "# Thing (Retail)\n\nSomething else.\n")
            git(d, "commit", "-q", "-am", "late edit")
            code, out = run(["cf-diff", d, live, "--approved", ok])
            self.assertEqual(out["write"], ["summary", "allowComments"])
            self.assertEqual([x["field"] for x in out["left"]], ["description"])

    def test_a_bad_approval_file_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, live, _ = self.fixture(tmp)
            bad = os.path.join(tmp, "approved.json")
            for text in ("{not json", json.dumps({"schemaVersion": 1, "addon": "Other", "fields": {}})):
                write(bad, text)
                code, out = run(["cf-diff", d, live, "--approved", bad])
                self.assertEqual(code, 2)
                self.assertNotIn("write", out)


class StalenessCli(unittest.TestCase):
    """`staleness` counts commits since the capture commit that touched UI code (SS-11)."""

    def commit_file(self, d, rel, msg):
        write(os.path.join(d, rel), msg + "\n")
        git(d, "add", rel)
        git(d, "commit", "-q", "-m", msg)

    def head(self, d):
        return subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], check=True, capture_output=True,
                              text=True).stdout.strip()

    def test_staleness_counts_ui_commits_only(self):
        with tempfile.TemporaryDirectory() as d:
            make_repo(d)
            self.commit_file(d, "Thing.toc", "capture")
            sha = self.head(d)
            self.commit_file(d, "core/a.lua", "ui")
            self.commit_file(d, "tests/b.lua", "test")
            self.commit_file(d, "libs/c.lua", "lib")
            self.commit_file(d, "libs/LibX/x.xml", "lib xml")
            self.commit_file(d, "README.md", "docs")
            data = copy.deepcopy(EXAMPLE)
            data["capture"] = {"commit": sha[:7], "date": "2026-12-10"}
            write(os.path.join(d, "media", "screenshots", "showcase.json"), json.dumps(data))
            code, out = run(["staleness", d])
            self.assertEqual(code, 0, out)
            self.assertEqual(out["present"], True)
            self.assertEqual(out["commit"], sha[:7])
            self.assertEqual(out["date"], "2026-12-10")
            self.assertEqual(out["ui_commits"], 1)
            self.commit_file(d, "Frames.xml", "root xml")
            self.commit_file(d, "modules/deep/m.xml", "module xml")
            code, out = run(["staleness", d])
            self.assertEqual(out["ui_commits"], 3, out)

    def test_staleness_without_showcase_json(self):
        with tempfile.TemporaryDirectory() as d:
            make_repo(d)
            self.commit_file(d, "core/a.lua", "ui")
            code, out = run(["staleness", d])
            self.assertEqual(code, 0, out)
            self.assertEqual(out["present"], False)
            self.assertIsNone(out["ui_commits"])

    def test_staleness_unknown_commit_is_error(self):
        with tempfile.TemporaryDirectory() as d:
            make_repo(d)
            self.commit_file(d, "core/a.lua", "ui")
            data = copy.deepcopy(EXAMPLE)
            data["capture"] = {"commit": "deadbee", "date": "2026-12-10"}
            write(os.path.join(d, "media", "screenshots", "showcase.json"), json.dumps(data))
            code, out = run(["staleness", d])
            self.assertEqual(code, 2, out)
            self.assertTrue(out["present"])
            self.assertIsNone(out["ui_commits"])
            self.assertTrue(any("deadbee" in e for e in out["errors"]), out)


class VenvCli(unittest.TestCase):
    def test_venv_ensure_without_yes_exits_3(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home)
            r = subprocess.run([sys.executable, os.path.join(HERE, "showcase", "cli.py"), "venv-ensure"],
                               capture_output=True, text=True, env=env, timeout=60)
            self.assertEqual(r.returncode, 3, r.stderr)
            out = json.loads(r.stdout)
            self.assertTrue(out["needsConfirm"])
            self.assertTrue(any("pillow" in p for p in out["pins"]))
            self.assertTrue(any("playwright" in p for p in out["pins"]))
            self.assertFalse(os.path.exists(os.path.join(home, ".claude")))

    def test_render_without_venv_exits_3(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home)
            r = subprocess.run([sys.executable, os.path.join(HERE, "showcase", "cli.py"), "render", home],
                               capture_output=True, text=True, env=env, timeout=60)
            self.assertEqual(r.returncode, 3, r.stderr)
            self.assertIn("venv-ensure", json.loads(r.stdout)["errors"][0])

    def test_anim_and_its_gif_alias_without_venv_exit_3(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home)
            for cmd in ("anim", "gif"):
                with self.subTest(cmd=cmd):
                    r = subprocess.run([sys.executable, os.path.join(HERE, "showcase", "cli.py"), cmd, home],
                                       capture_output=True, text=True, env=env, timeout=60)
                    self.assertEqual(r.returncode, 3, r.stderr)
                    self.assertIn("venv-ensure", json.loads(r.stdout)["errors"][0])

    def test_anim_check_without_venv_exits_3(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home)
            r = subprocess.run([sys.executable, os.path.join(HERE, "showcase", "cli.py"), "anim-check",
                                os.path.join(home, "a.webp")],
                               capture_output=True, text=True, env=env, timeout=60)
            self.assertEqual(r.returncode, 3, r.stderr)
            self.assertIn("venv-ensure", json.loads(r.stdout)["errors"][0])


# Only under the venv's Python: anywhere else `cli.main` would re-exec the test runner.
@unittest.skipUnless(Image and cli._in_venv(), "needs the render venv's Python (Pillow)")
class AnimCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def make(self, name, slides=2, size=(64, 36), hold=2800):
        path = os.path.join(self.dir, name)
        frames = [Image.new("RGB", size, (i * 80, 0, 0)) for i in range(slides)]
        more = {"save_all": True, "append_images": frames[1:], "duration": hold, "loop": 0} \
            if slides > 1 else {}
        frames[0].save(path, **more)
        return path

    def test_two_slide_webp_passes(self):
        path = self.make("a.webp")
        code, out = run(["anim-check", path])
        self.assertEqual(code, 0, out)
        self.assertEqual(out, {"ok": True, "format": "WEBP", "width": 64, "height": 36, "frames": 2,
                               "totalMs": 5600, "loop": 0, "bytes": os.path.getsize(path),
                               "fits": True, "errors": []})

    def test_still_webp_is_not_animated(self):
        still = self.make("still.webp", slides=1)
        for argv in (["anim-check", still], ["anim-check", still, "--like", still]):
            with self.subTest(argv=argv):
                code, out = run(argv)
                self.assertEqual(code, 2, out)
                self.assertFalse(out["ok"])
                self.assertIn("not animated", out["errors"][0])

    def test_too_big_fails_alone_but_not_with_like(self):
        path = self.make("big.webp")
        with open(path, "ab") as f:  # trailing bytes past the RIFF chunk are ignored by the decoder
            f.write(b"\0" * 2_000_000)
        code, out = run(["anim-check", path])
        self.assertEqual(code, 2, out)
        self.assertFalse(out["fits"])
        self.assertIn("2000000", out["errors"][0])
        code, out = run(["anim-check", path, "--like", path])
        self.assertEqual(code, 0, out)

    def test_like_ignores_bytes_and_frame_count(self):
        # the same total time in fewer, longer frames: what Pillow does with equal neighboring slides
        local = self.make("local.webp", slides=4, hold=1400)
        live = self.make("live.webp", slides=2, hold=2800)
        code, out = run(["anim-check", live, "--like", local])
        self.assertEqual(code, 0, out)

    def test_like_a_longer_animation_fails(self):
        code, out = run(["anim-check", self.make("a.webp"), "--like", self.make("b.webp", slides=3)])
        self.assertEqual(code, 2, out)
        self.assertEqual(len(out["errors"]), 1, out)
        for part in ("totalMs", "5600", "8400"):
            self.assertIn(part, out["errors"][0])

    def test_like_names_each_difference(self):
        code, out = run(["anim-check", self.make("a.webp"),
                         "--like", self.make("b.gif", size=(128, 72))])
        self.assertEqual(code, 2, out)
        text = "\n".join(out["errors"])
        for part in ("format is WEBP", "GIF", "width is 64", "128", "height is 36", "72"):
            self.assertIn(part, text)

    def test_unreadable_file_is_json_exit_2(self):
        good = self.make("a.webp")
        bad = os.path.join(self.dir, "bad.webp")
        write(bad, "not an image")
        missing = os.path.join(self.dir, "missing.webp")
        for argv in (["anim-check", bad], ["anim-check", missing],
                     ["anim-check", good, "--like", bad]):
            with self.subTest(argv=argv):
                code, out = run(argv)
                self.assertEqual(code, 2, out)
                self.assertFalse(out["ok"])
                self.assertIn("cannot read", out["errors"][0])


class Wrapper(unittest.TestCase):
    def test_wrapper_runs_cli(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "media", "screenshots", "showcase.json"), json.dumps(EXAMPLE))
            r = subprocess.run(["sh", WRAPPER, "validate", d], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(json.loads(r.stdout)["ok"])

    def test_wrapper_is_lf(self):
        with open(WRAPPER, "rb") as f:
            self.assertNotIn(b"\r", f.read())


if __name__ == "__main__":
    unittest.main()
