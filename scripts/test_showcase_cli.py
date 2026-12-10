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
            caps = os.path.join(d, "media", "screenshots", "captures")
            for n in ("01-Hero.PNG", "02-spell-categories.jpg", "03-unlocked.png",
                      "skin-ka0s.png", "skin-obsidian.png"):
                write(os.path.join(caps, n), "x")
            code, out = run(["match", d])
            self.assertEqual(code, 0, out)
            self.assertEqual(out["mapping"]["01-hero"], "01-Hero.PNG")
            self.assertEqual(out["skins"], {"ka0s": "skin-ka0s.png", "obsidian": "skin-obsidian.png"})

    def test_match_missing_capture_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "media", "screenshots", "showcase.json"), json.dumps(EXAMPLE))
            os.makedirs(os.path.join(d, "media", "screenshots", "captures"))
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
