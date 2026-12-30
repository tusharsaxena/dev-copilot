#!/usr/bin/env python3
"""Tests of the WoW skills as a set: six orchestrators over twenty specialists.

Run: python3 scripts/test_wow_skills.py

ORCHESTRATORS, SPECIALISTS and CHAINS below are the registry. A new or renamed skill, or a changed chain,
is changed here and in every file these tests name.
"""

import glob
import os
import re
import subprocess
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)

ORCHESTRATORS = ["wow-new-addon", "wow-update", "wow-pre-release", "wow-release", "wow-health",
                 "wow-curseforge-journal"]
SPECIALISTS = ["wow-scaffold", "wow-revendor-libka0s", "wow-revendor-standards", "wow-bump-interface",
               "wow-standards-audit", "wow-apply-fixes", "wow-validate-seeds", "wow-debug-coverage",
               "wow-test-sim-mode-data",
               "wow-readme", "wow-automated-tests", "wow-perf-analysis", "wow-release-checklist",
               "wow-update-curseforge-project", "wow-tag-release", "wow-settings", "wow-curseforge-releases",
               "wow-curseforge-comments", "wow-screenshot-showcase", "wow-harvest-standards"]

# (step, skill, arguments, runs in), as the `## Chain` table of each orchestrator writes them. An
# argument cell that is prose holds None: its words are free, its place in the chain is not.
CHAINS = {
    "wow-new-addon": [
        ("scaffold", "wow-scaffold", "{name} clients={clients} {retail} {forever} git {description}",
         "subagent, parent folder"),
        ("readme", "wow-readme", "apply commit clients={clients}", "subagent"),
        ("tests", "wow-automated-tests", "clients={clients}", "subagent, exclusive"),
        ("audit", "wow-standards-audit", "clients={clients}", "subagent"),
        ("roster", "wow-scaffold", "roster <Name> clients=<value>", "main"),
    ],
    "wow-update": [
        ("libka0s", "wow-revendor-libka0s", "{path} --tag {tag}", "subagent"),
        ("standard", "wow-revendor-standards", "{path}", "subagent"),
        ("interface", "wow-bump-interface", "{retail} {forever}", "subagent"),
        ("tests", "wow-automated-tests", "trial", "subagent, exclusive"),
    ],
    "wow-pre-release": [
        ("update", "wow-update", None, "subagents"),
        ("audit", "wow-standards-audit", "", "subagent"),
        ("fixes", "wow-apply-fixes", "", "subagent"),
        ("settings", "wow-settings", "review", "subagent"),
        ("seeds", "wow-validate-seeds", "all-flavors", "subagent"),
        ("debug", "wow-debug-coverage", "check", "subagent"),
        ("sim", "wow-test-sim-mode-data", "release", "subagent"),
        ("docs", "sync-docs", "no-readme", "subagent"),
        ("readme", "wow-readme", "apply commit", "subagent"),
        ("version", "wow-release-checklist", "propose", "subagent"),
        ("tests", "wow-automated-tests", "release={version}", "subagent, exclusive"),
        ("checklist", "wow-release-checklist", "commit retail={retail} forever={forever}", "subagent, always"),
    ],
    "wow-release": [
        ("bump", "bump-version", "X.Y.Z commit", "main"),
        ("publish", "finalize", "<repo> no-sync", "main"),
        ("curseforge", "wow-update-curseforge-project", "apply approved=<file> commit", "main (browser)"),
        ("logo", "finalize", None, "main"),
        ("recheck", "wow-release-checklist",
         "commit after-bump curseforge={curseforge} retail={retail} forever={forever}", "subagent"),
        ("record", "finalize", "<repo> no-sync", "main"),
        ("tag", "wow-tag-release", "X.Y.Z [push]", "main"),
    ],
    "wow-health": [
        ("review", "review", "all", "subagent"),
        ("audit", "wow-standards-audit", "", "subagent"),
        ("find", "issue-audit", "plans", "subagent"),
        ("file", "issue-audit", "file=<list>", "main"),
    ],
    "wow-curseforge-journal": [
        ("releases", "wow-curseforge-releases", "{scope}", "subagent, own check"),
        ("comments", "wow-curseforge-comments", None, "main"),
    ],
}

AGENTS = {"review", "wow-standards-audit"}
CALLS_ORCHESTRATOR = {("wow-pre-release", "wow-update"), ("wow-release", "wow-pre-release")}
# Words of the Runs in column (orchestration/CONTRACT.md, section 4).
RUNS_IN = {"subagent", "subagents", "main", "main (browser)", "exclusive", "always", "own check", "parent folder"}
# These ask the owner, push, write to GitHub or drive the browser, so nobody but the main session can.
MAIN_ONLY = {"finalize", "bump-version", "wow-tag-release", "wow-update-curseforge-project",
             "wow-curseforge-comments"}

REMOVED = re.compile(r"(?<![-\w])validate-seeds(?!\.md)|wow-pre-release-check|wow-settings-(?:coverage|rework|review)")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def spec(name):
    return read("commands/%s.md" % name)


def names(pattern):
    return {os.path.basename(p)[:-3] for p in glob.glob(os.path.join(ROOT, pattern))}


def section(text, heading):
    """The text under a `## ` heading, up to the next one."""
    start = text.index("\n%s\n" % heading) + 1
    end = text.find("\n## ", start)
    return text[start:end if end > 0 else len(text)]


def table(text):
    """The body rows of the tables in text, each a list of cells."""
    rows = [[c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            for line in text.splitlines() if line.startswith("|")]
    return [r for r in rows if not set("".join(r)) <= set("-: ")]


def chain(name):
    """[(id, skill, arguments, runs in, stop when, is an agent)] of an orchestrator's table."""
    rows = table(section(spec(name), "## Chain"))
    out = []
    for n, (step, skill, args, runs, stop) in enumerate(rows[1:], 1):
        number, sid = re.fullmatch(r"(\d+) `([a-z0-9]+)`", step).groups()
        assert int(number) == n, "%s: step %s is row %d" % (name, step, n)
        found = re.fullmatch(r"`([\w-]+)`( \(agent\))?", skill)
        out.append((sid, found.group(1), args, runs, stop, bool(found.group(2))))
    return out


class RegistryTest(unittest.TestCase):
    def test_the_registry_is_the_command_files(self):
        self.assertEqual(names("commands/wow-*.md"), set(ORCHESTRATORS) | set(SPECIALISTS))
        self.assertEqual(len(ORCHESTRATORS) + len(SPECIALISTS), 26)
        self.assertEqual(set(CHAINS), set(ORCHESTRATORS))

    def test_each_chain_table_is_the_registry(self):
        for name in ORCHESTRATORS:
            text = spec(name)
            self.assertEqual(text.count("\n## Chain\n"), 1, name)
            self.assertEqual(table(section(text, "## Chain"))[0],
                             ["Step", "Skill", "Arguments", "Runs in", "Stop when"], name)
            got = chain(name)
            self.assertEqual([row[:2] for row in got], [row[:2] for row in CHAINS[name]], name)
            for (sid, skill, args, runs, stop, agent), want in zip(got, CHAINS[name]):
                where = "%s step %s" % (name, sid)
                if want[2] is not None:
                    self.assertEqual(args.strip("`"), want[2], where)
                self.assertEqual(runs, want[3], where)
                self.assertLessEqual(set(runs.split(", ")), RUNS_IN, where)
                self.assertTrue(stop, where)
                self.assertEqual(agent, skill in AGENTS, where)

    def test_every_skill_a_chain_names_exists(self):
        for name in ORCHESTRATORS:
            for sid, skill, *_ in chain(name):
                self.assertTrue(os.path.isfile(os.path.join(ROOT, "commands", skill + ".md")), skill)
                if skill in AGENTS:
                    self.assertTrue(os.path.isfile(os.path.join(ROOT, "agents", skill + ".md")), skill)
            for named in re.findall(r"/dev-copilot:([\w-]+)", spec(name)):
                self.assertIn(named, names("commands/*.md"), name)

    def test_orchestrators_call_only_specialists_and_shared_commands(self):
        for name in ORCHESTRATORS:
            for sid, skill, *_ in chain(name):
                if skill in ORCHESTRATORS:
                    self.assertIn((name, skill), CALLS_ORCHESTRATOR)
        # wow-release runs wow-pre-release before its question, so that call is prose and not a row.
        self.assertIn("it runs `wow-pre-release` first", spec("wow-release"))
        # No loops: every allowed call goes to an orchestrator that calls nobody back.
        calls = dict(CALLS_ORCHESTRATOR)
        for start in calls:
            seen, at = {start}, calls[start]
            while at in calls:
                self.assertNotIn(at, seen)
                seen.add(at)
                at = calls[at]
            self.assertNotIn(at, seen)


class OrchestratorFileTest(unittest.TestCase):
    """What an orchestrator file may hold (design 4.1). Work belongs to a specialist."""

    FORBIDDEN = {
        "a citation of the standard": r"§|anti-pattern #",
        "a rule word of the standard": r"\bMUST\b|\bSHOULD\b",
        "a fetch": r"raw\.githubusercontent|\bcurl\b|WebFetch|git fetch",
        "a test or lint command": r"\blua tests/|\bluacheck\b|ka0s-bounded|run-automated-tests\.sh|\blizard\b",
        "a GitHub command": r"\bgh (?:issue|api|pr|repo|release)\b",
        "a git write": r"\bgit (?:commit|merge|push|tag|add|switch|reset|stash|clean)\b|\bgit checkout -",
        "a browser tool": r"mcp__|browser_\w+",
        "a file edit": r"\b(?:Edit|Write) tool\b|\bsed -i\b",
        "a code block": r"^```",
    }

    def test_short_and_free_of_work(self):
        for name in ORCHESTRATORS:
            text = spec(name)
            self.assertLessEqual(len(text.splitlines()), 150, name)
            for what, pattern in self.FORBIDDEN.items():
                hit = re.search(pattern, text, re.M)
                self.assertIsNone(hit, "%s holds %s: %s" % (name, what, hit and hit.group(0)))

    def test_no_tool_list_hides_the_workflow_tool_or_grants_an_edit(self):
        for name in ORCHESTRATORS:
            front = spec(name).split("---")[1]
            self.assertNotIn("allowed-tools", front, name)

    def test_the_parts_in_order(self):
        for name in ORCHESTRATORS:
            text = spec(name)
            parts = re.findall(r"^## (.+)$", text, re.M)
            self.assertRegex(parts[0], r"^Before anything — ", name)
            self.assertEqual(parts[1:], ["Chain", "Questions", "Ends"], name)
            line = "Read `<root>/orchestration/CONTRACT.md` and follow it."
            self.assertEqual(text.count(line), 1, name)
            self.assertLess(text.index(line), text.index("## Chain"), name)
            self.assertIn("An orchestrator", text.split("---")[1], name)

    def test_what_needs_the_owner_runs_in_the_main_session(self):
        for name in ORCHESTRATORS:
            for sid, skill, args, runs, *_ in chain(name):
                where = "%s step %s" % (name, sid)
                if skill in MAIN_ONLY or "file=<list>" in args or args.startswith("`roster"):
                    self.assertTrue(runs.startswith("main"), where)
                if skill == "finalize":
                    self.assertTrue(args.startswith("`<repo> no-sync`"), where + ": one repo per call")
                if skill == "wow-automated-tests":
                    self.assertIn("exclusive", runs, where)

    def test_release_asks_once_and_names_everything(self):
        questions = section(spec("wow-release"), "## Questions")
        self.assertEqual(questions.count("**One confirmation**"), 1)
        for said in ("the version, and why that number", "the release notes", "the warnings", "CurseForge rows",
                     "- the steps: bump and commit; merge", "**create the tag `X.Y.Z-release`**", "**push the tag",
                     "*Yes, but do not push the tag.*", "*No.*"):
            self.assertIn(said, questions)
        self.assertIn("Nothing in the chain runs before the yes.", spec("wow-release"))
        self.assertIn("**A yes covers one run.**", read("orchestration/CONTRACT.md"))

    def test_pre_release_stops_once_and_marks_no_smoke_check(self):
        text = spec("wow-pre-release")
        self.assertIn("**One stop per run**", text)
        self.assertIn("Smoke checks are never marked passed here", text)
        self.assertIn("**No second stop.**", read("orchestration/CONTRACT.md"))


class SpecialistTest(unittest.TestCase):
    def home(self, skill):
        """Where a chain's skill keeps its orchestrated mode, and the heading it uses there."""
        if skill == "review":
            return "profiles/wow/agent-review.md", "### Orchestrated mode"
        if skill == "wow-standards-audit":
            return "agents/wow-standards-audit.md", "## Orchestrated mode"
        if skill.startswith("wow-"):
            return "commands/%s.md" % skill, "## Orchestrated mode"
        return "profiles/wow/%s.md" % skill, "### Orchestrated mode"

    def test_every_specialist_in_a_chain_has_an_orchestrated_mode(self):
        for name in ORCHESTRATORS:
            for sid, skill, *_ in chain(name):
                if skill in ORCHESTRATORS:
                    continue
                path, heading = self.home(skill)
                text = read(path)
                self.assertEqual(text.count("\n%s\n" % heading), 1, path)
                self.assertIn("orchestration/CONTRACT.md", text[text.index("\n%s\n" % heading):], path)

    def test_a_shared_command_keeps_the_mode_out_of_its_generic_spec(self):
        for skill in names("commands/*.md") - set(ORCHESTRATORS) - set(SPECIALISTS):
            self.assertNotIn("orchestrated", spec(skill), skill)

    def test_every_spec_that_adds_smoke_rows_never_marks_one(self):
        for path in ["orchestration/CONTRACT.md", "orchestration/wow-chain.js"] + \
                ["commands/%s.md" % s for s in ("wow-apply-fixes", "wow-test-sim-mode-data", "wow-debug-coverage", "wow-settings",
                                                "wow-revendor-libka0s", "wow-validate-seeds", "wow-scaffold",
                                                "wow-release-checklist")]:
            self.assertRegex(read(path), r"(?is)never[^.]{0,60}\bmark|Results?\*{0,2}[^.]{0,20}\bblank|blank Result"
                             r"|blank `?Result", path)

    def test_the_helper_knows_every_step_and_flag_the_specs_use(self):
        """Specs, contract and script call prerelease.py; its own parser is the judge of the names."""
        helper = os.path.join(HERE, "prerelease.py")

        def text_of(*args):
            return subprocess.run(["python3", helper, *args, "--help"], capture_output=True, text=True,
                                  timeout=60).stdout
        commands = ("ready", "holds", "state", "readme-after-bump", "smoke-dirt", "questions", "waive",
                    "set-version", "set-interface")
        help_of = {c: text_of(c) for c in commands}
        for c, said in help_of.items():
            self.assertIn("prerelease.py " + c, said)
        paths = glob.glob(os.path.join(ROOT, "commands", "*.md")) + \
            glob.glob(os.path.join(ROOT, "profiles", "wow", "*.md")) + \
            glob.glob(os.path.join(ROOT, "agents", "*.md")) + glob.glob(os.path.join(ROOT, "orchestration", "*"))
        used = set()
        for path in paths:
            text = read(os.path.relpath(path, ROOT))
            for call in re.findall(r"prerelease\.py\"?,?\s+([^`\n)]+)", text):
                words = call.split()
                name = words[0].strip("\"'.,;:)")
                if name not in help_of:
                    continue
                used.add(name)
                for flag in re.findall(r"(?<!\S)--[a-z][a-z-]+", call):
                    self.assertIn(flag, help_of[name], "%s: %s" % (path, call))
            for step in re.findall(r"holds[^`\n]*--step ([a-z0-9]+)", text):
                self.assertRegex(help_of["holds"], r"[{,]%s[,}]" % step, path)
        self.assertLessEqual({"ready", "holds", "questions", "readme-after-bump"}, used)
        kinds = re.search(r'"kind": "([^"]+)"', help_of["questions"]).group(1).split(" | ")
        script = read("orchestration/wow-chain.js")
        self.assertEqual(kinds, re.findall(r"'([\w-]+)'", re.search(r"kind: \{[^}]*enum: \[([^\]]+)", script).group(1)))
        asked = re.findall(r"'(\w+)'", re.search(r"const HOLDS = \[([^\]]+)", script).group(1))
        self.assertIn("debug", asked)
        self.assertIn("settings", asked)
        listed = re.search(r"--step\s+\{([^}]+)\}", help_of["holds"]).group(1).split(",")
        self.assertEqual({s for c in ("wow-update", "wow-pre-release") for s, *_ in CHAINS[c]} - {"update"},
                         set(listed))


class DocsTest(unittest.TestCase):
    def test_readme_shows_the_orchestrators_and_points_at_the_rest(self):
        readme = read("README.md")
        rows = [r[0] for r in table(section(readme, "## WoW skills"))[1:]]
        self.assertEqual([re.search(r"`/dev-copilot:([\w-]+)", r).group(1) for r in rows], ORCHESTRATORS)
        self.assertIn("docs/wow-skills.md", section(readme, "## WoW skills"))
        self.assertIn("docs/wow-skills.md", section(readme, "## Documentation"))
        self.assertLess(readme.index("\n## WoW skills\n"), readme.index("\n## Subagents\n"))
        rest = readme.replace(section(readme, "## Renamed in 3.0.0"), "")
        for name in SPECIALISTS:
            self.assertNotIn("| `/dev-copilot:%s" % name, rest, "its row belongs in docs/wow-skills.md")

    def test_every_skill_is_in_the_guide_once(self):
        guide = read("docs/wow-skills.md")
        listed = [m.group(1) for r in table(section(guide, "## Every specialist"))
                  for m in [re.match(r"`(wow-[\w-]+)", r[0])] if m]
        self.assertEqual(sorted(listed), sorted(SPECIALISTS))
        chains = re.findall(r"^### `(wow-[\w-]+)", section(guide, "## The six chains"), re.M)
        self.assertEqual(chains, ORCHESTRATORS)

    def test_the_guide_has_each_chain_in_order(self):
        guide = section(read("docs/wow-skills.md"), "## The six chains")
        for name in ORCHESTRATORS:
            part = guide[guide.index("### `%s" % name):]
            part = part[:part.find("\n### ", 4) if "\n### " in part[4:] else len(part)]
            steps = re.findall(r"^\d+\. .*?`([\w-]+)`", part, re.M)
            self.assertEqual(steps, [row[1] for row in CHAINS[name]], name)

    def test_the_guide_says_which_chains_use_a_specialist(self):
        users = {s: [] for s in SPECIALISTS}
        for name in ORCHESTRATORS:
            for _, skill, *_ in CHAINS[name]:
                # pre-release runs wow-update's rows in place, so those specialists are its own too
                for used in [row[1] for row in CHAINS[skill]] if skill in CHAINS else [skill]:
                    if used in users and name not in users[used]:
                        users[used].append(name)
        for row in table(section(read("docs/wow-skills.md"), "## Every specialist")):
            found = re.match(r"`(wow-[\w-]+)", row[0])
            if found:
                self.assertEqual(set(re.findall(r"`(wow-[\w-]+)`", row[-1])), set(users[found.group(1)]), row[0])

    def test_every_argument_in_the_guide_is_in_the_spec(self):
        for row in table(section(read("docs/wow-skills.md"), "## Every specialist")):
            found = re.match(r"`(wow-[\w-]+)([^`]*)`", row[0])
            if found:
                hint = re.search(r"^argument-hint: (.*)$", spec(found.group(1)), re.M)
                for word in re.findall(r"[a-z-]{4,}", found.group(2)):
                    self.assertIn(word, hint.group(1) if hint else "", row[0])

    def test_the_counts(self):
        text = read("docs/ARCHITECTURE.md")
        total = len(names("commands/*.md"))
        self.assertEqual(total, 40)
        for said in ("40 commands", "14 shared", "26 WoW-only", "6 orchestrators", "20 specialists", "13 overlays"):
            self.assertIn(said, text)
        self.assertEqual(len(names("profiles/wow/*.md")), 13)
        for name in ORCHESTRATORS + SPECIALISTS:
            self.assertIn("`%s`" % name, text)

    def test_no_live_file_names_a_removed_skill(self):
        dated = ("docs/superpowers/", "docs/audits/", "docs/reviews/", "harvests/", "scripts/test_")
        files = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, text=True,
                               check=True).stdout.split("\0")
        for path in filter(None, files):
            if path.startswith(dated) or not path.endswith((".md", ".py", ".js", ".json", ".sh")):
                continue
            text = read(path)
            if path == "README.md":
                text = text.replace(section(text, "## Renamed in 3.0.0"), "")
            if path == "commands/wow-revendor-standards.md":   # its sweep replaces the old names in addons
                start = text.index("### 3h")
                text = text[:start] + text[re.search(r"\n#{2,3} ", text[start + 4:]).start() + start + 4:]
            if path == "CLAUDE.md":                            # the version line is dated history
                text = "\n".join(l for l in text.splitlines() if not l.startswith("Current version: "))
            hit = REMOVED.search(text)
            self.assertIsNone(hit, "%s names %s" % (path, hit and hit.group(0)))

    def test_the_rename_table_covers_every_removed_skill(self):
        table_text = section(read("README.md"), "## Renamed in 3.0.0")
        for old in ("validate-seeds", "wow-pre-release-check", "wow-settings-coverage", "wow-settings-rework",
                    "wow-settings-review"):
            self.assertIn("| `/dev-copilot:%s` |" % old, table_text)
            self.assertFalse(os.path.exists(os.path.join(ROOT, "commands", old + ".md")), old)


if __name__ == "__main__":
    unittest.main(verbosity=1)
