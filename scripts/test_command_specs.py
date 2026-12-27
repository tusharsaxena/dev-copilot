#!/usr/bin/env python3
"""Regression tests over the command specs' shell. Run: python3 scripts/test_command_specs.py

Two failures these pin down (FU-DC1, 2026-11-06):

- Claude Code substitutes positional parameters (a dollar sign followed by a digit, braced or not)
  and $ARGUMENTS in every commands/*.md before the model reads it. A shell or awk positional in a
  spec snippet therefore arrives as the user's argument words: wow-revendor-libka0s's Step 0
  `tag_at` helper ran `git -C "Ka0s" show "repos:CLAUDE.md"`. $ARGUMENTS is the intended use.
- The roster in WowAddonStandards/standards/ADDONS.md writes each folder as a backticked
  `../../<Folder>/` table cell, not as a markdown link, so a link-shaped pattern extracts nothing.
"""

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)

POSITIONAL = re.compile(r"\$(\d|\{\d)")

# A fixture copy of ADDONS.md's shape: a few In-scope rows, then the library and the
# documentation-and-tooling tables, whose folders must never be read as addons.
ROSTER_FIXTURE = """\
# Ka0s Addon Roster

## In-scope addons

Paths below are relative to this file (`standards/`).

| Addon | Folder | Repository | Launcher menu entries (launcher-§2) | Skin picker preview (skinning-§10) | Sim mode checkbox (options-ui-§15) |
|---|---|---|---|---|---|
| Ka0s Absorb Tracker | `../../AbsorbTracker/` | https://github.com/tusharsaxena/AbsorbTracker | Enabled · Locked · Sim mode | unlock | next to Lock frame |
| Ka0s Skin Tester | `../../LibKa0sSkinTester/` | https://github.com/tusharsaxena/LibKa0sSkinTester | Enabled · Show window (the skin showroom) | window (the skin showroom) | none |
| Ka0s Outfitter Reborn | `../../OutfitterReborn/` | https://github.com/tusharsaxena/OutfitterReborn | Enabled · Locked (the outfit bar) · Test mode · Show window (the outfit window) | test | none |
| Ka0s Premade Groups Filter Extension | `../../PremadeGroupsFilterExtension/` | https://github.com/tusharsaxena/PremadeGroupsFilterExtension | Enabled · Test mode (the attached panel shown on its own) | test | none |

**The launcher column is normative input to an audit, not decoration.** See `../../NotAnAddon/`.

## Ka0s-owned library repos

| Library repo | Folder | Repository |
|---|---|---|
| LibKa0s | `../../LibKa0s/` | https://github.com/tusharsaxena/LibKa0s |

## Documentation-and-tooling repos

| Repo | Folder | Repository |
|---|---|---|
| WowAddonStandards | `../../WowAddonStandards/` | https://github.com/tusharsaxena/WowAddonStandards |
| dev-copilot | `../../dev-copilot/` | https://github.com/tusharsaxena/dev-copilot |
"""

EXPECTED = ["AbsorbTracker", "LibKa0sSkinTester", "OutfitterReborn", "PremadeGroupsFilterExtension"]


def positional_hits(text):
    """(line number, line) for every positional parameter in text."""
    return [(n, line) for n, line in enumerate(text.splitlines(), 1) if POSITIONAL.search(line)]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def sh_block_after(text, heading):
    """The first ```sh fence after the line starting with heading."""
    start = text.index(heading)
    fence = text.index("```sh\n", start) + len("```sh\n")
    return text[fence:text.index("```", fence)]


def run_sh(script):
    out = subprocess.run(["sh", "-c", script], capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        raise AssertionError("sh failed (%d): %s" % (out.returncode, out.stderr))
    return out.stdout.split()


class PositionalTest(unittest.TestCase):
    def test_detector_flags_positionals_only(self):
        self.assertTrue(positional_hits('git show "$1:CLAUDE.md"'))
        self.assertTrue(positional_hits("awk '{print $2}'"))
        self.assertTrue(positional_hits('echo "${3}"'))
        self.assertTrue(positional_hits("sh -c 'echo $0' x"))
        self.assertEqual(positional_hits("The `$ARGUMENTS` tokens, in any order"), [])
        self.assertEqual(positional_hits('echo "$a" "${repo}" "$#" "$@" "$rev^"'), [])

    def test_no_command_spec_uses_a_positional(self):
        specs = sorted(glob.glob(os.path.join(ROOT, "commands", "*.md")))
        self.assertTrue(specs, "no commands/*.md found")
        hits = ["%s:%d: %s" % (os.path.relpath(p, ROOT), n, line.strip())
                for p in specs for n, line in positional_hits(read(os.path.relpath(p, ROOT)))]
        self.assertEqual(hits, [], "Claude Code substitutes these with the user's arguments; use a "
                                   "named variable, awk -v, or a script:\n" + "\n".join(hits))


class RosterPatternTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.fixture = os.path.join(self._tmp.name, "ADDONS.md")
        with open(self.fixture, "w", encoding="utf-8") as f:
            f.write(ROSTER_FIXTURE)

    def tearDown(self):
        self._tmp.cleanup()

    def test_revendor_libka0s_step0_roster(self):
        block = sh_block_after(read("commands/wow-revendor-libka0s.md"), "## Step 0")
        lines = block.splitlines()
        start = next(i for i, l in enumerate(lines) if l.startswith("sed -n '/^## In-scope addons/"))
        end = next(i for i in range(start, len(lines)) if "| while read -r a; do" in lines[i])
        pipeline = "\n".join(lines[start:end + 1]).replace("| while read -r a; do", "")
        self.assertIn('"$roster"', pipeline, "Step 0 must read the roster through $roster")
        got = run_sh("roster='%s'\n%s" % (self.fixture, pipeline))
        self.assertEqual(got, EXPECTED)

    def test_agent_review_roster(self):
        lines = read("profiles/wow/agent-review.md").splitlines()
        start = next(i for i, l in enumerate(lines) if l.startswith("set -- $(awk"))
        stmt = [lines[start]]
        while stmt[-1].rstrip().endswith("\\"):
            stmt.append(lines[start + len(stmt)])
        cmd = "\n".join(stmt).replace("WowAddonStandards/standards/ADDONS.md", "'%s'" % self.fixture)
        self.assertNotEqual(cmd, "\n".join(stmt), "agent-review no longer reads ADDONS.md by that path")
        got = run_sh(cmd + '\nprintf "%s\\n" "$@"')
        self.assertEqual(got, EXPECTED)

def stray_snippet(rel):
    """The working-tree stray count, cut from the spec exactly as a reader would paste it."""
    lines = read(rel).splitlines()
    start = next(i for i, l in enumerate(lines) if "# named variables only: a dollar-digit positional" in l)
    end = next(i for i in range(start, len(lines)) if lines[i].rstrip().endswith("| wc -c"))
    return "\n".join(l[2:] if l.startswith("  ") else l for l in lines[start:end + 1])


class StrayCountTest(unittest.TestCase):
    """Both copies of the line-ending stray count must count every stray once, whatever its name."""

    STRAYS = ["lf bad.lua", "tab\tname.lua", "na\u00efve.lua", "back\\slash.lua", 'dq"uote.lua',
              "new\nline.lua", "colon: name.lua", "mixed.bat"]

    def setUp(self):
        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        self._tmp = tempfile.TemporaryDirectory()
        d = self.repo = self._tmp.name
        def git(*args):
            subprocess.run(["git", "-C", d, "-c", "core.autocrlf=false"] + list(args), check=True,
                           capture_output=True)
        git("init", "-q")
        with open(os.path.join(d, ".gitattributes"), "w", newline="") as f:
            f.write("* text=auto eol=lf\n*.bat text eol=crlf\n*.png binary\n")
        names = self.STRAYS + ["clean.lua", "good.bat", "art.png"]
        for n in names:
            with open(os.path.join(d, n), "wb") as f:
                f.write(b"ok\n" if n.endswith(".lua") else b"ok\r\n" if n.endswith(".bat") else b"\x89\r\n")
        git("add", "-A")
        git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "fixture")
        for n in self.STRAYS:                      # now make each stray disagree with its pin
            with open(os.path.join(d, n), "wb") as f:
                f.write(b"a\r\nb\n" if n.endswith(".bat") else b"a\r\n")

    def tearDown(self):
        self._tmp.cleanup()

    def count(self, rel, shell):
        if shutil.which(shell) is None:
            self.skipTest(shell + " is not installed")
        out = subprocess.run([shell, "-c", stray_snippet(rel)], cwd=self.repo, capture_output=True,
                             text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return int(out.stdout.strip())

    def test_revendor_standards_counts_each_stray_once(self):
        for shell in ("sh", "bash", "zsh"):
            with self.subTest(shell=shell):
                self.assertEqual(self.count("commands/wow-revendor-standards.md", shell), len(self.STRAYS))

    def test_audit_agent_counts_each_stray_once(self):
        self.assertEqual(self.count("agents/wow-standards-audit.md", "sh"), len(self.STRAYS))

    def test_both_copies_are_the_same_text(self):
        self.assertEqual(stray_snippet("commands/wow-revendor-standards.md"),
                         stray_snippet("agents/wow-standards-audit.md"))


class QuirksFilesPerClient(unittest.TestCase):
    """The quirks catalog is split per client (standard v2.117.0, dev-copilot 2.11.0): Retail in
    docs/midnight-quirks.md, Forever in docs/forever-quirks.md. A spec that names only the Retail
    file is teaching the retired one-file model, and a Forever addon built from it ships the wrong
    catalog or none."""

    SPECS = sorted(glob.glob(os.path.join(ROOT, "commands", "*.md"))
                   + glob.glob(os.path.join(ROOT, "agents", "*.md"))
                   + glob.glob(os.path.join(ROOT, "profiles", "wow", "*.md")))

    def test_no_spec_names_the_retail_file_alone(self):
        for path in self.SPECS:
            with open(path, encoding="utf-8") as f:
                text = f.read()
            if "midnight-quirks.md" in text:
                with self.subTest(spec=os.path.relpath(path, ROOT)):
                    self.assertIn("forever-quirks.md", text)

    def test_revendor_spells_both_markers(self):
        with open(os.path.join(ROOT, "commands", "wow-revendor-standards.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("<!-- BEGIN VENDORED: quirks catalog v", text)
        self.assertIn("<!-- BEGIN VENDORED: forever quirks catalog v", text)
        self.assertIn("<!-- END VENDORED -->", text)
        self.assertIn("git mv docs/midnight-quirks.md docs/forever-quirks.md", text)


FOREVER_XML = """\
<Ui xmlns="http://www.blizzard.com/wow/ui/">
\t<Script file="AlphaData.lua"/>
\t<Script file="AlphaDataLoad.lua"/>
\t<Include file="sub\\Beta.xml"/>
</Ui>
"""


class RevendorForeverDeclaration(unittest.TestCase):
    """wow-revendor-libka0s honours the host's `LibKa0s forever:` line (LibKa0s#153, 2.32.0): 3k's
    snippet reads it (no line means no), names the Forever-only files the tag's LibKa0sForever.xml
    lists, and skips when the tag predates that file. Invented file names; no library data."""

    SPEC = "commands/wow-revendor-libka0s.md"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addon = os.path.join(self._tmp.name, "Addon")
        self.scratch = os.path.join(self._tmp.name, "scratch")
        os.makedirs(self.addon)
        os.makedirs(os.path.join(self.scratch, "LibKa0s"))
        with open(os.path.join(self.scratch, "LibKa0s", "LibKa0sForever.xml"), "w", newline="") as f:
            f.write(FOREVER_XML.replace("\n", "\r\n"))

    def tearDown(self):
        self._tmp.cleanup()

    def claude_md(self, *decl):
        with open(os.path.join(self.addon, "CLAUDE.md"), "w", newline="") as f:
            f.write("\r\n".join(["# CLAUDE.md", "",
                                 "Bundles [LibKa0s](https://github.com/tusharsaxena/LibKa0s) v1.0.0 (MIT).",
                                 "LibKa0s icons: none."] + list(decl) + ["", "Prose."]) + "\r\n")

    def run_3k(self):
        block = sh_block_after(read(self.SPEC), "### 3k.")
        return run_sh("addon='%s'\nscratch='%s'\n%s" % (self.addon, self.scratch, block))

    def test_no_line_means_no(self):
        self.claude_md()
        self.assertEqual(self.run_3k(), ["forever:", "no", "AlphaData.lua", "AlphaDataLoad.lua", "sub/Beta.xml"])

    def test_yes_and_no_lines(self):
        for line, want in (("LibKa0s forever: yes.", "yes"), ("LibKa0s forever: Yes", "yes"),
                           ("LibKa0s forever: no.", "no")):
            with self.subTest(line=line):
                self.claude_md("LibKa0s sounds: none.", line)
                self.assertEqual(self.run_3k()[:2], ["forever:", want])

    def test_two_lines_are_refused(self):
        self.claude_md("LibKa0s forever: yes.", "LibKa0s forever: no.")
        self.assertEqual(self.run_3k()[:2], ["forever:", "refused"])

    def test_tag_without_the_xml_skips(self):
        os.remove(os.path.join(self.scratch, "LibKa0s", "LibKa0sForever.xml"))
        self.claude_md("LibKa0s forever: yes.")
        self.assertEqual(self.run_3k()[:2], ["forever:", "skip"])

    def test_spec_states_the_rules(self):
        text = read(self.SPEC)
        self.assertIn("**No line means `no`.**", text)
        self.assertIn("libs\\LibKa0s\\LibKa0sForever.xml", text)
        self.assertIn("directly after `libs\\LibKa0s\\LibKa0s.xml`", text)
        self.assertIn("the `LibKa0s forever:` line written or kept", text)   # Step 8 reports it
        self.assertIn("LibKa0s forever:", text.split("\n", 3)[1])              # the description names it


class RosterHelperCwd(unittest.TestCase):
    """roster_clients.py finds ADDONS.md from the working directory's repo (dev-copilot 2.11.0).
    A spec that says to run it "from the plugin root" sends the agent to cd into the plugin cache,
    where no roster sits beside it."""

    def test_no_spec_runs_the_helper_from_the_plugin_root(self):
        paths = sorted(glob.glob(os.path.join(ROOT, "commands", "*.md"))
                       + glob.glob(os.path.join(ROOT, "agents", "*.md"))
                       + glob.glob(os.path.join(ROOT, "profiles", "wow", "*.md")))
        for path in paths:
            with open(path, encoding="utf-8") as f:
                text = f.read()
            with self.subTest(spec=os.path.relpath(path, ROOT)):
                self.assertNotIn("run from the plugin root", text)


class CurseForgeProjectSpec(unittest.TestCase):
    """wow-update-curseforge-project (SS-09): the showcase spec references its `## Description sync`
    by heading, and every `ka0s-showcase` subcommand it names must exist in the CLI."""

    SPEC = "commands/wow-update-curseforge-project.md"

    def test_description_sync_heading(self):
        lines = read(self.SPEC).splitlines()
        self.assertEqual(lines.count("## Description sync"), 1)

    def test_named_subcommands_exist(self):
        sys.path.insert(0, HERE)
        from showcase import cli
        known = set(cli.COMMANDS) | set(cli.RENDER_COMMANDS) | {"venv-ensure"}
        named = set(re.findall(r"ka0s-showcase ([a-z][a-z-]*)", read(self.SPEC)))
        self.assertTrue(named)
        self.assertEqual(sorted(named - known), [])

    def test_argument_hint(self):
        self.assertIn("argument-hint: [check | apply] [all | <Addon>...] [--logo] [commit]\n",
                      read(self.SPEC))


class ScreenshotShowcaseSpec(unittest.TestCase):
    """wow-screenshot-showcase (SS-10): every `ka0s-showcase` subcommand it names exists, it runs
    wow-update-curseforge-project's `## Description sync` by that heading, and it keeps the
    owner's guard rails (the delete list, the Logo, a commit per step, one merge and push after upload)."""

    SPEC = "commands/wow-screenshot-showcase.md"

    def test_argument_hint(self):
        self.assertIn("argument-hint: [identify | build | upload] [all | <Addon>...] [dry-run] [no-review]\n",
                      read(self.SPEC))

    def test_named_subcommands_exist(self):
        sys.path.insert(0, HERE)
        from showcase import cli
        known = set(cli.COMMANDS) | set(cli.RENDER_COMMANDS) | {"venv-ensure", "anim-check"}  # the last two are dispatched apart
        named = set(re.findall(r"ka0s-showcase ([a-z][a-z-]*)", read(self.SPEC)))
        for needed in ("scope", "validate", "match", "readme-screenshots", "venv-status",
                       "venv-ensure", "crop", "render"):
            self.assertIn(needed, named)
        self.assertEqual(sorted(named - known), [])

    def test_runs_the_description_sync_by_heading(self):
        text = read(self.SPEC)
        self.assertIn("`## Description sync`", text)
        self.assertIn("wow-update-curseforge-project", text)
        self.assertEqual(read(CurseForgeProjectSpec.SPEC).splitlines().count("## Description sync"), 1)

    def test_guard_rails(self):
        text = read(self.SPEC)
        self.assertIn("published.curseforge.images", text)
        self.assertIn("/console screenshotFormat png", text)
        self.assertIn("/console screenshotQuality 10", text)
        self.assertIn("Logo", text)
        self.assertIn("LibKa0sSkinTester", text)
        # every step commits; upload merges the run's branch once and pushes the default branch (2.20.1)
        self.assertIn("## Step 9 — Commit, merge and push", text)
        self.assertIn("**Finish: merge, push, delete the branch.**", text)
        self.assertIn("git merge --no-ff feat/<date>-showcase", text)
        self.assertIn("git push origin <default branch>", text)
        self.assertIn("Never force-push", text)
        # the owner's raw captures are read-only within a run (2.21.0)
        self.assertIn("media/screenshots/captures/raw/", text)
        self.assertIn("pre-crop or delete a raw capture", text)
        self.assertIn("captures/cleaned/", text)
        self.assertNotIn("build_showcase all", text)
        # the owner checks the deck before anything is uploaded; no-review skips it (2.22.0)
        self.assertIn("**Deck check (a pause for the owner).**", text)
        self.assertIn("`no-review`", text)
        self.assertIn("[no-review]", text)
        # callout targets sit beside the element, not on it (2.22.0)
        self.assertIn("**beside** the element the card describes, never on it", text)
        # every slide but title and skins points numbered cards at its elements (2.25.0)
        self.assertIn("**the layout of every feature slide**", text)
        self.assertIn("a feature\n     slide is never drafted as `strip`", text)
        self.assertIn("a `strip` slide in the file (an older draft) is changed to `\"layout\":\n   \"callouts\"`", text)
        # no callout is ever about staging: test mode, sim mode, sample strips (2.27.0)
        self.assertIn("**No card is ever about staging:**", text)
        self.assertIn("A card in the file about staging (test mode, sim\n   mode, a sample strip", text)
        # each slide cuts its own crop of a shared capture (2.30.0)
        self.assertIn("`captures/crops/<shot-id>--<slide-id>.png`, keyed", text)
        # captures match by checklist number; skin lines unnumbered, matched in time order (2.29.0)
        self.assertIn("then one **unnumbered** bullet per skin", text)
        self.assertIn("by **number prefix**, a file starting with the shot's checklist number", text)
        self.assertNotIn("continuing the shots' numbering", text)
        # upload sets the GitHub social preview in the browser and reads it back (2.28.0)
        self.assertIn("6. **Social preview.** Set the repo's GitHub social preview from", text)
        self.assertIn("`#repo-image-file-input`", text)
        self.assertNotIn("Remind the owner to set the repo's GitHub social preview", text)
        # the skins slide is always the Fan unless the owner asks for the grid (2.24.0)
        self.assertIn("`skins` (last: **always the Fan**", text)
        self.assertIn("is drafted only when the\n     owner asks for it", text)
        # identify ends with the full capture checklist, after its commit (2.23.0)
        self.assertIn("7. **Show the capture checklist: the last thing `identify` prints,**", text)
        self.assertIn("lists **every**\n   capture the committed `showcase.json` names", text)
        self.assertIn("**full-screen and\n     uncropped**", text)
        self.assertIn("6. **Commit** the step's files (Step 9).\n7. **Show the capture checklist", text)



class ReleaseRefreshesTestSimData(unittest.TestCase):
    """The bump refreshes an addon's test and sim data itself and never asks whether it is current (2.39.0)."""

    def step(self):
        text = read("profiles/wow/bump-version.md")
        return text[text.index("(Step 1b)\n"):text.index("### The showcase staleness line (Step 1c)")]

    def test_the_addon_half_runs_the_command_and_asks_nothing(self):
        addon = self.step().split("**In a library (`kind=library`)**")[0]
        self.assertIn("<root>/commands/wow-test-sim-mode-data.md", addon)
        self.assertIn("with `release` as its argument", addon)
        self.assertNotIn("AskUserQuestion", addon)
        self.assertIn("run Step 0b's check again", addon)   # blank smoke rows must still block

    def test_the_command_has_the_release_mode(self):
        text = read("commands/wow-test-sim-mode-data.md")
        self.assertIn("argument-hint: [focus area] [execute] [release] [commit]", text)
        self.assertIn("- **`release`** is how `/dev-copilot:bump-version` runs this command", text)
        self.assertIn("never pushes or merges", text)


class ShowcaseAnimation(unittest.TestCase):
    """The four animations of the showcase (2.38.0): only the WebP is uploaded, and its CDN copy is
    checked after the add and before anything is deleted."""

    SPEC = ScreenshotShowcaseSpec.SPEC

    def test_names_all_four_files(self):
        text = read(self.SPEC)
        for name in ("showcase.webp", "showcase.gif", "showcase-hires.webp", "showcase-hires.gif"):
            self.assertIn(name, text)
        self.assertNotIn("<folder lowercased>-showcase.gif", text)

    def test_ready_check_checks_the_webp(self):
        text = read(self.SPEC)
        plan = text[text.index("## Step 5"):text.index("## Step 6")]
        self.assertIn("ka0s-showcase anim-check", plan)

    def test_cdn_copy_is_checked_before_anything_is_deleted(self):
        text = read(self.SPEC)
        upload = text[text.index("## Step 6"):text.index("## Step 7")]
        self.assertIn("ka0s-showcase anim-check <download> --like", upload)
        self.assertLess(upload.index("ka0s-showcase anim-check <download>"), upload.index("**Delete** every item"))

    def test_a_failed_check_deletes_nothing(self):
        text = " ".join(read(self.SPEC).split())
        upload = text[text.index("## Step 6"):text.index("## Step 7")]
        branch = upload[upload.index("**Check the CDN copy**"):upload.index("**Delete** every item")]
        self.assertIn("**Stop before Delete** (", branch)
        self.assertIn("ends this addon here: delete nothing", branch)

    def test_the_record_is_not_the_delete_list(self):
        # a failed run records nothing, so its leftovers are only known from the gallery
        text = " ".join(read(self.SPEC).split())
        self.assertNotIn("only source of ids", text)
        self.assertIn("the delete list always comes from the gallery itself (Step 5)", text)

    def test_uploads_finish_before_the_gallery_is_reread(self):
        text = " ".join(read(self.SPEC).split())
        upload = text[text.index("## Step 6"):text.index("## Step 7")]
        wait = "wait until every file's upload shows as finished"
        self.assertIn(wait, upload)
        self.assertLess(upload.index(wait), upload.index("Reload the page and read every item's id again"))
        self.assertIn("Never upload a file again", upload)
        self.assertIn("More new ids than files uploaded stops at once", upload)
        self.assertIn("downloads but fails `anim-check` stops at once", upload)

    def test_new_gallery_items_are_told_from_old_ones_by_id(self):
        # every upload uses the same file names, so a name alone can pick the previous showcase
        text = " ".join(read(self.SPEC).split())
        plan = text[text.index("## Step 5"):text.index("## Step 6")]
        upload = text[text.index("## Step 6"):text.index("## Step 7")]
        self.assertIn("Record every item's id: these are the **old ids**", plan)
        self.assertIn("The **new ids** are the ids in the gallery now that are not among the old ids", upload)
        self.assertIn("Match files to CDN file names among the new ids only", upload)
        self.assertIn("still fewer new ids than files uploaded, **stop before Delete**", upload)
        self.assertIn("Delete exactly the old ids", upload)
        self.assertLess(upload.index("The **new ids** are"), upload.index("**Check the CDN copy**"))

    def test_a_stale_gallery_read_repeats_no_write(self):
        # CurseForge's servers cache the gallery apart: a deleted item or an old title can come back for a while
        text = " ".join(read(self.SPEC).split())
        back = text[text.index("read the gallery back: the order"):text.index("4. **Record.**")]
        self.assertIn("One read is not proof", back)
        self.assertIn("never repeat a write on a single read", back)

    def test_description_save_needs_a_keystroke(self):
        # setContent alone leaves the form clean, so Save sends nothing
        text = " ".join(read("commands/wow-update-curseforge-project.md").split())
        sync = text[text.index("5. Replace the **whole** Markdown text"):text.index("## Step 5")]
        self.assertLess(sync.index("setContent(doc, true)"), sync.index("type a space, then Backspace"))
        self.assertLess(sync.index("type a space, then Backspace"), sync.index("6. Save"))
        self.assertIn("`PUT` to `/_api/projects/<id>/save`", sync)
        self.assertIn("`about:blank`", sync)


class SettingsCoverageSpec(unittest.TestCase):
    """wow-settings-coverage (DC-COV, LibKa0s#164): its argument hint, its `all` roster read over the
    fixture, the living standard fetched by its entry point only, the bundle and register it writes,
    and the neighbor tables naming it both ways."""

    SPEC = "commands/wow-settings-coverage.md"

    def test_argument_hint(self):
        self.assertIn("argument-hint: [all | <Addon>... | LibKa0s] [focus area] [execute] [commit]\n",
                      read(self.SPEC))

    def test_scope_roster(self):
        block = sh_block_after(read(self.SPEC), "## Scope")
        lines = block.splitlines()
        self.assertTrue(lines[0].startswith("roster="), "## Scope must set $roster first")
        with tempfile.TemporaryDirectory() as tmp:
            fixture = os.path.join(tmp, "ADDONS.md")
            with open(fixture, "w", encoding="utf-8") as f:
                f.write(ROSTER_FIXTURE)
            got = run_sh("roster='%s'\n%s" % (fixture, "\n".join(lines[1:])))
        self.assertEqual(got, EXPECTED)

    def test_fetches_the_living_standard(self):
        text = read(self.SPEC)
        self.assertIn("https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/"
                      "standards/STANDARDS.md", text)
        self.assertIn("**following the Sections list**", text)
        self.assertIn("**If the standard cannot be resolved, stop.**", text)
        self.assertNotIn("standards/standards/", text)

    def test_two_phases_and_outputs(self):
        text = read(self.SPEC)
        for needed in ("## Phase 1 — Research", "## Phase 2a — Propose", "## Phase 2b — Execute",
                       "## LibKa0s mode", "docs/settings-coverage/<YYYY-MM-DD>/",
                       "03_GAP_LIST.md", "04_FIXED_BY_DESIGN.md", "06_PLAN.md",
                       "`## Fixed by design`", "docs/fixed-by-design.md", "**Results blank**",
                       "**Then stop.**", "Commit only with `commit`"):
            self.assertIn(needed, text)

    def test_neighbors_name_each_other(self):
        text = read(self.SPEC)
        self.assertIn("## Keep it apart from its neighbors", text)
        for neighbor in ("wow-settings-rework", "wow-test-sim-mode-data"):
            self.assertIn("| `/dev-copilot:%s` |" % neighbor, text)
            self.assertIn("| `/dev-copilot:wow-settings-coverage` |",
                          read("commands/%s.md" % neighbor))

    def test_readme_lists_it(self):
        self.assertIn("| `/dev-copilot:wow-settings-coverage [", read("README.md"))

class SettingsReviewSpec(unittest.TestCase):
    """wow-settings-review (DC-REV, LibKa0s#165; read from code, 2.34.0, owner ruling of 2026-12-25):
    its argument hint, its `all` roster read over the fixture, the living standard fetched by its entry
    point only, its two code-only steps and the one-file bundle they write, that it never asks for a
    screenshot, and the neighbor tables naming it both ways."""

    SPEC = "commands/wow-settings-review.md"

    def test_argument_hint(self):
        self.assertIn("argument-hint: [review | fix] [all | <Addon>... | LibKa0s] [commit]\n",
                      read(self.SPEC))

    def test_scope_roster(self):
        block = sh_block_after(read(self.SPEC), "## Scope")
        lines = block.splitlines()
        self.assertTrue(lines[0].startswith("roster="), "## Scope must set $roster first")
        with tempfile.TemporaryDirectory() as tmp:
            fixture = os.path.join(tmp, "ADDONS.md")
            with open(fixture, "w", encoding="utf-8") as f:
                f.write(ROSTER_FIXTURE)
            got = run_sh("roster='%s'\n%s" % (fixture, "\n".join(lines[1:])))
        self.assertEqual(got, EXPECTED)

    def test_fetches_the_living_standard(self):
        text = read(self.SPEC)
        self.assertIn("https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/"
                      "standards/STANDARDS.md", text)
        self.assertIn("**following the Sections list**", text)
        self.assertIn("**If the standard cannot be resolved, stop.**", text)
        self.assertNotIn("standards/standards/", text)

    def test_two_steps_and_bundle(self):
        text = read(self.SPEC)
        for needed in ("## Step 1 — `review`", "## Step 2 — `fix` (after the rulings)",
                       "## LibKa0s mode", "docs/settings-review/<YYYY-MM-DD>/findings.md", "`findings.md`",
                       "Status: awaiting rulings", "Status: fixing", "Status: fixed", "**Results blank**",
                       "**Then stop.**", "Commit** only with `commit`", "Commit only with `commit`",
                       "The bundle is the one file", "the proposed fix list"):
            self.assertIn(needed, text)
        for gone in ("## Step 1 — `identify`", "## Step 3"):
            self.assertNotIn(gone, text)
        # A 2.33.0 bundle's `Status: ruled` is named only where the legacy paragraph maps it to `fixing`.
        legacy = text.index("### An open v2.138.0 bundle")
        rest = text[:legacy] + text[text.index("\n## ", legacy):]
        self.assertNotIn("Status: ruled", rest)
        self.assertIn("`Status: ruled` has every ruling recorded: it is read as `Status: fixing`",
                      " ".join(text[legacy:].split()))
        self.assertIn("`Status: awaiting captures` therefore picks `review`", " ".join(text[legacy:].split()))

    def test_identify_is_a_deprecated_alias(self):
        text = read(self.SPEC)
        self.assertIn("**`identify`** is a deprecated alias for `review`", text)
        self.assertIn("says once, at the start, that `identify` is\n  deprecated", text)

    def test_code_checks_cite_the_v2_139_parts(self):
        text = read(self.SPEC)
        self.assertIn("as numbered in standard v2.139.0", text)
        for check in ("| **Tooltip** |", "| **Units and range** |", "| **Default sentence** |",
                      "| **Defaults agree** |", "| **Tail order** |", "| **Dependent rows** |",
                      "| **Glossary** |", "| **Names** |", "| **Orphans and order** |", "| **Density** |",
                      "| **Label length** |", "| **Words** |", "| **Complete** |", "| **Live and safe** |"):
            self.assertIn(check, text)
        self.assertIn("| options-ui-§35, §6 |", text)

    def test_never_asks_for_screenshots(self):
        """Owner ruling of 2026-12-25: no screenshots, no capture checklist, no captures folder. Outside
        the one paragraph that retires an open v2.138.0 bundle, every line naming a picture says never/no."""
        text = read(self.SPEC)
        self.assertIn("**The review is read from the code, and never from screenshots**", text)
        legacy = text.index("### An open v2.138.0 bundle")
        rest = text[:legacy] + text[text.index("\n## ", legacy):]
        for forbidden in ("Status: awaiting captures", "## Capture checklist", "`captures/`", "screenshotFormat",
                          "capture checklist for", "takes the\n   screenshots", "Look at every capture"):
            self.assertNotIn(forbidden, rest)
        for line in rest.splitlines():
            if re.search(r"\b(screenshots?|captures?|pictures?)\b", line, re.I):
                self.assertRegex(line, r"(?i)\b(never|no)\b", "line asks for a picture: %r" % line)

    def test_moves_go_to_the_rework(self):
        text = read(self.SPEC)
        self.assertIn("**Moves go to the rework.**", text)
        self.assertIn("A finding with no recorded ruling is never fixed", text)

    def test_neighbors_name_each_other(self):
        text = read(self.SPEC)
        self.assertIn("## Keep it apart from its neighbors", text)
        for neighbor in ("wow-settings-coverage", "wow-settings-rework"):
            self.assertIn("| `/dev-copilot:%s` |" % neighbor, text)
            self.assertIn("| `/dev-copilot:wow-settings-review` |",
                          read("commands/%s.md" % neighbor))

    def test_readme_lists_it(self):
        self.assertIn("| `/dev-copilot:wow-settings-review [", read("README.md"))


class PreReleaseCheckSpec(unittest.TestCase):
    """wow-pre-release-check (DC-PRC, LibKa0s#166): its argument hint, its `all` roster read over the
    fixture, the living standard fetched by its entry point only, read-only, the helper it calls, every
    releasing-§2 id of standard v2.138.0 described, the neighbors naming it, and bump-version's WoW
    overlay running it first (DC-BV)."""

    SPEC = "commands/wow-pre-release-check.md"

    def test_argument_hint(self):
        self.assertIn("argument-hint: [all | <Addon>...] [interface=<retail>] [commit]\n", read(self.SPEC))

    def test_b5_never_asks_and_takes_the_confirmed_number(self):
        # releasing-§2.B5 (standard 1bcaece): an undetermined Live Retail number is `not evaluated`,
        # which blocks and names the number to confirm; the owner's number comes back as an argument.
        text = read(self.SPEC)
        self.assertIn("- **`interface=<retail>`**", text)
        self.assertNotIn("ask with AskUserQuestion", text)
        self.assertIn("the row is `not evaluated`, which blocks, and names the number to confirm", text)
        self.assertIn("**The `interface=<retail>` argument.**", read("profiles/wow/bump-version.md"))

    def test_smoke_states_are_the_standards_terms(self):
        text = read(self.SPEC)
        self.assertNotIn("two forms", text)
        self.assertIn("*A `Result:` line's state*", text)
        self.assertIn("*A smoke check, and new since `<tag>`*", text)

    def test_scope_roster(self):
        block = sh_block_after(read(self.SPEC), "## Scope")
        lines = block.splitlines()
        self.assertTrue(lines[0].startswith("roster="), "## Scope must set $roster first")
        with tempfile.TemporaryDirectory() as tmp:
            fixture = os.path.join(tmp, "ADDONS.md")
            with open(fixture, "w", encoding="utf-8") as f:
                f.write(ROSTER_FIXTURE)
            got = run_sh("roster='%s'\n%s" % (fixture, "\n".join(lines[1:])))
        self.assertEqual(got, EXPECTED)

    def test_fetches_the_living_standard(self):
        text = read(self.SPEC)
        self.assertIn("https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/"
                      "standards/STANDARDS.md", text)
        self.assertIn("**following the Sections list**", text)
        self.assertIn("**If the standard cannot be resolved, stop.**", text)
        self.assertIn("**The fetched list is the list.**", text)
        self.assertNotIn("standards/standards/", text)

    def test_read_only_apart_from_its_record(self):
        # Standard v2.140.0 (owner ruling 2026-12-25): the one write is the dated record bundle; the
        # check never files a GitHub issue and edits no other file.
        text = read(self.SPEC)
        tools = text.split("---")[1].split("allowed-tools:")[1].split("\n")[0]
        self.assertIn("**Read-only apart from its record**", text)
        self.assertIn("**Never** run `tests/_kit/run-automated-tests.sh`", text)
        self.assertIn("do not seed it, because seeding writes into the tree", text)
        self.assertIn("Write", tools)
        self.assertNotIn("Edit", tools)
        self.assertIn("**It never files a GitHub issue**", text)
        self.assertIn("- **No GitHub issues, ever.**", text)
        self.assertNotIn("gh issue create", text)

    def test_writes_the_dated_record(self):
        text = read(self.SPEC)
        self.assertIn("## The record", text)
        self.assertIn("`<addon>/docs/pre-release-checklist/<YYYY-MM-DD>/`", text)
        for f in ("`00_SUMMARY.md`", "`01_CHECKLIST.md`", "`02_OWED.md`", "`03_VERSION.md`", "`facts.json`"):
            self.assertIn("| %s |" % f, text)
        self.assertIn("**A same-day re-run rewrites the day's folder whole**", text)
        self.assertIn("- **`commit`**:", text)
        self.assertIn("| `branch` | current and default branch, `dirty` (porcelain lines, without the record folder)", text)
        overlay = read("profiles/wow/bump-version.md")
        self.assertIn("the pre-release record `docs/pre-release-checklist/<YYYY-MM-DD>/`", overlay)

    def test_calls_the_helper_with_every_key(self):
        text = read(self.SPEC)
        self.assertIn('python3 "<root>/scripts/prerelease.py"', text)
        with open(os.path.join(HERE, "prerelease.py"), encoding="utf-8") as f:
            helper = f.read()
        for key in ("branch", "tag", "libka0s", "standard", "interface", "smoke", "roster", "schema",
                    "hot_paths", "version", "proposal", "screenshots", "pkgmeta"):
            self.assertIn("| `%s` |" % key, text)
            self.assertIn('"%s":' % key, helper)

    def test_every_id_is_described(self):
        text = read(self.SPEC)
        for n in range(1, 16):
            self.assertIn("- **releasing-§2.B%d — " % n, text)
        for n in range(1, 5):
            self.assertIn("- **releasing-§2.W%d — " % n, text)
        for needed in ("A blocker that is `not evaluated` is\nreported as blocking.", "## Step 3 — The version proposal",
                       "Verdict: ready | blocked by", "Proposed version:"):
            self.assertIn(needed, text)

    def test_neighbors_name_it(self):
        self.assertIn("## Keep it apart from its neighbors", read(self.SPEC))
        for neighbor in ("wow-settings-coverage", "wow-settings-review"):
            self.assertIn("`/dev-copilot:wow-pre-release-check`", read("commands/%s.md" % neighbor))

    def test_readme_lists_it(self):
        self.assertIn("| `/dev-copilot:wow-pre-release-check [", read("README.md"))

    def test_bump_version_runs_it_first(self):
        # DC-BV: the WoW bump overlay runs the check as Step 0b, refuses on a blocker, takes the
        # proposal as Step 1's default, and leaves B4 to its own battery so the suites run once.
        overlay = read("profiles/wow/bump-version.md")
        self.assertIn("### The pre-release check (Step 0b)", overlay)
        self.assertIn("<root>/commands/wow-pre-release-check.md", overlay)
        self.assertIn("PRE-RELEASE CHECK BLOCKED — version NOT bumped", overlay)
        self.assertIn("`owed — Step 2`. Do **not** run the addon's commit\n  gate here.", overlay)
        self.assertIn("2. **The proposal is the pre-release check's**", overlay)
        self.assertIn("- **Don't bump past a pre-release blocker.**", overlay)
        self.assertIn("Run from `bump-version`, B4 is `owed —", read(self.SPEC))

    def test_b14_is_owed_until_after_the_bump(self):
        # Owner ruling of 2026-12-26 (standard v2.142.0): the CurseForge description is a copy of the
        # merged README and the bump adds its Version History row, so B14 is `after bump`: owed (never
        # blocking) before the bump is merged and pushed, cleared by the CurseForge apply, then re-checked.
        text = read(self.SPEC)
        b14 = text[text.index("- **releasing-§2.B14"):text.index("- **releasing-§2.B15")]
        self.assertIn("Evaluated `after bump`", b14)
        self.assertIn("`owed — after the bump\n  (/dev-copilot:wow-update-curseforge-project apply)`", b14)
        self.assertIn("never blocks the bump", b14)
        self.assertIn("Before it, B4's bump half, B12, B14 and B15 are `owed`.", text)
        self.assertIn("before the bump the verdict is *ready* with B4's battery, B12, B14 and B15\nowed.", text)
        self.assertIn("B14 is `after bump`", text[text.index("## Keep it apart"):text.index("## Before anything")])
        self.assertIn("**After the bump is merged and pushed:** B14", text)
        overlay = read("profiles/wow/bump-version.md")
        self.assertIn("**`releasing-§2.B14` (the CurseForge page matches the repo):** `owed — after the bump\n"
                      "  (wow-update-curseforge-project apply)`", overlay)
        order = ["bump-and-record commit", "merge the bump", "`/dev-copilot:wow-update-curseforge-project apply`",
                 "re-run `/dev-copilot:wow-pre-release-check commit`", "tag only on the owner's ask (step 8)"]
        report = overlay[overlay.index("**Next steps, in an addon"):]
        positions = [report.index(step) for step in order]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("is the step that\nclears `releasing-§2.B14`",
                      read("commands/wow-update-curseforge-project.md"))


class ReadmeSpec(unittest.TestCase):
    """wow-readme (RU-02, the owner's ruling of 2026-12-25): the one home for the Ka0s addon README rules.
    Its argument hint, its `all` roster read, the living standard fetched by its entry point only, every
    README rule named, the Usage counter (the configuration line on its own row, out of the last
    sub-section's count), the placeholder grep, sync-docs running it and carrying no README rule itself,
    the pre-release check running it as B16 (B13 left to doc drift outside the README), the one-part editors pointing at it, and its registration."""

    SPEC = "commands/wow-readme.md"

    def counter(self, readme):
        block = sh_block_after(read(self.SPEC), "### Usage (item 5")
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "README.md"), "w", encoding="utf-8", newline="") as f:
                f.write(readme)
            out = subprocess.run(["sh", "-c", block], cwd=tmp, capture_output=True, text=True, timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        return [" ".join(line.split()) for line in out.stdout.splitlines()]

    def test_argument_hint(self):
        self.assertIn("argument-hint: [check | apply] [all | <Addon>...] [commit]\n", read(self.SPEC))

    def test_scope_roster(self):
        block = sh_block_after(read(self.SPEC), "## Scope")
        lines = block.splitlines()
        self.assertTrue(lines[0].startswith("roster="), "## Scope must set $roster first")
        with tempfile.TemporaryDirectory() as tmp:
            fixture = os.path.join(tmp, "ADDONS.md")
            with open(fixture, "w", encoding="utf-8") as f:
                f.write(ROSTER_FIXTURE)
            got = run_sh("roster='%s'\n%s" % (fixture, "\n".join(lines[1:])))
        self.assertEqual(got, EXPECTED)

    def test_fetches_the_living_standard(self):
        text = read(self.SPEC)
        self.assertIn("https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/"
                      "standards/STANDARDS.md", text)
        self.assertIn("**following the Sections list**", text)
        self.assertIn("**If the standard cannot be resolved, stop.**", text)
        self.assertIn("**Cite, never copy.**", text)
        self.assertNotIn("standards/standards/", text)

    def test_every_readme_rule_is_named(self):
        text = read(self.SPEC)
        for rule in ("- **Section order**", "- **No logo image**", "- **H1**", "- **Badge row**",
                     "- **Keep-in-sync**", "- **Description**", "### Usage (item 5, anti-pattern #148)",
                     "- **Split**", "- **Budgets**", "- **No lead**", "- **First-run path first**",
                     "- **Headings**", "- **Prose and short lists**", "- **The skin sentence**",
                     "- **The configuration line**", "- **How it works**", "- **FAQ and Troubleshooting**",
                     "- **Reporting a bug**", "- **Issues and feature requests**", "- **Version History**",
                     "- **Credits**", "- **No bundled-library inventory**", "- **Screenshots**",
                     "- **No numbered lists**", "- **No angle-bracket placeholders**",
                     "- **README-side slash parity**", "- **Links resolve**", "- **The de-AI pass**",
                     "### Restructuring a Usage into feature sub-sections", "### Usage outline"):
            self.assertIn(rule, text)

    def test_counter_rows(self):
        readme = ("# X (Retail)\r\n\r\n## Usage\r\n\r\nA lead line.\r\n\r\n### Getting started\r\n\r\n"
                  "one two three\r\n\r\nfour five\r\n\r\n### Looks\r\n\r\n| a | b |\r\n\r\nskin text six\r\n\r\n"
                  "Everything else is under Settings, and help lists commands.\r\n\r\n## How it works\r\n\r\nz\r\n")
        self.assertEqual(self.counter(readme), [
            "3 (lead, before the first ###)", "5 Getting started", "8 Looks",
            "9 (configuration line, README.md:19)", "25 total", "TABLE: 1 table line(s)"])

    def test_counter_short_last_sub_section_is_not_the_configuration_line(self):
        readme = ("## Usage\n\n### Start\n\nOpen it with /x and search.\n\nMore words here please.\n\n"
                  "### Looks\n\nPick a skin in Settings any time.\n\n## How it works\n\nz\n")
        self.assertEqual(self.counter(readme), [
            "0 (lead, before the first ###)", "10 Start", "7 Looks", "- (configuration line: none found)",
            "17 total"])
        only = "## Usage\n\n### Start\n\nwords\n\n### Looks\n\nOpen Settings \u2192 AddOns to change it.\n"
        self.assertIn("- (configuration line: none found)", self.counter(only))

    def test_counter_skips_fenced_code(self):
        readme = ("## Usage\n\n### Start\n\nwords\n\n```\n### not a heading\n| not | a table |\n\n"
                  "## not the end\nSettings \u2192 AddOns help\n```\n\n## How\n")
        self.assertEqual(self.counter(readme), [
            "0 (lead, before the first ###)", "21 Start", "- (configuration line: none found)", "21 total"])
        lead = "## Usage\n\nfirst words\n\nThe rest is under Settings \u2192 AddOns.\n\n## How\n"
        self.assertEqual(self.counter(lead), [
            "2 (lead, before the first ###)", "7 (configuration line, README.md:5)", "9 total"])

    def test_counter_without_a_configuration_line(self):
        long_tail = " ".join(["Settings"] + ["word"] * 70)
        self.assertEqual(self.counter("## Usage\n\n### A\n\nx y\n\n%s\n" % long_tail), [
            "0 (lead, before the first ###)", "73 A", "- (configuration line: none found)", "73 total"])
        self.assertEqual(self.counter("# a\n"), ["NO USAGE: README.md has no ## Usage heading"])

    def test_placeholder_grep(self):
        text = read(self.SPEC)
        block = sh_block_after(text, "- **No angle-bracket placeholders**")
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "README.md"), "w", encoding="utf-8") as f:
                f.write("`/x set <setting> <value>` a<br>b <code>c</code> <https://a.b> <!-- n -->\n")
            out = subprocess.run(["sh", "-c", block], cwd=tmp, capture_output=True, text=True, timeout=30)
        self.assertEqual(out.stdout.split(), ["1:<setting>", "1:<value>"])

    def test_sync_docs_runs_it_and_carries_no_readme_rule(self):
        overlay = read("profiles/wow/sync-docs.md")
        self.assertIn("<root>/commands/wow-readme.md", overlay)
        self.assertIn("**The README part of the sync runs `/dev-copilot:wow-readme`'s procedure**", overlay)
        self.assertIn("with **no commit of its own**", overlay)
        for gone in ("awk '", "Six exceptions", "Five exceptions", "**The README carries no numbered list**",
                     "**`## Reporting a bug` is a MUST with fixed text**",
                     "**The README MUST NOT carry a bundled-library inventory**",
                     "**The standard badge is not a link**", "uniform paragraph and sentence length",
                     "Every entry in the table should appear in the README"):
            self.assertNotIn(gone, overlay)

    def test_pre_release_check_runs_it_as_b16(self):
        text = read("commands/wow-pre-release-check.md")
        self.assertIn("- **releasing-§2.B16 — the README passes `/dev-copilot:wow-readme check`.**", text)
        self.assertIn("`<root>/commands/wow-readme.md` and run its `check` mode for the addon, Steps 0 to 2, **read-only**", text)
        self.assertIn("fix: `/dev-copilot:wow-readme apply`", text)
        self.assertIn("each B16 README finding with its `file:line`", text)
        self.assertIn("Blockers releasing-§2.B1 to B16", text)
        self.assertIn("anti-pattern #148", text)
        self.assertNotIn("an over-budget sub-section, a catch-all or task-phrase heading", text)
        b13 = text[text.index("- **releasing-§2.B13"):text.index("- **releasing-§2.B14")]
        self.assertIn("no doc drift outside the README", b13)
        self.assertNotIn("wow-readme apply", b13)
        self.assertIn("releasing-§2.B16 (the README passes this check)", read(self.SPEC))

    def test_one_part_editors_point_at_it(self):
        for path in ("profiles/wow/bump-version.md", "commands/wow-screenshot-showcase.md",
                     "commands/wow-revendor-libka0s.md", "commands/wow-new-addon.md",
                     "commands/wow-update-curseforge-project.md"):
            self.assertIn("`/dev-copilot:wow-readme`", read(path), path)

    def test_registered(self):
        self.assertIn("| `/dev-copilot:wow-readme [", read("README.md"))
        self.assertIn("`wow-readme`", read("docs/ARCHITECTURE.md"))
        for manifest in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
            self.assertIn("README rules", read(manifest))


if __name__ == "__main__":
    if not shutil.which("sh"):
        sys.exit("sh not found")
    unittest.main(verbosity=1)
