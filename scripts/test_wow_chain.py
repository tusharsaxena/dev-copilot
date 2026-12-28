#!/usr/bin/env python3
"""Tests of orchestration/wow-chain.js, run in node with stand-in agents.

Run: python3 scripts/test_wow_chain.py

The Workflow tool gets a copy of the script, or its text inline, and runs it as the body of an async function, with
`agent`, `parallel`, `log` and `args` in scope. The harness here does the same, so what passes here is
the text the main session sends.
"""

import json
import os
import re
import shutil
import subprocess
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "orchestration", "wow-chain.js")
NODE = shutil.which("node")

# The stand-in agent answers from `plan["<repo>: <step>"]`: a result to merge in, "nothing" (null),
# or "crash". It records when each call starts and ends, so a test can see what ran beside what.
HARNESS = r"""
const fs = require('fs')
const { script, args, plan } = JSON.parse(fs.readFileSync(0, 'utf8'))
const body = script.replace(/^export const meta/, 'const meta')
const calls = [], events = [], logs = []
const base = { status: 'done', summary: 'ok', changes: [], commits: [], head: 'abc', needs_ruling: [], owner_only: [], evidence: [] }
const agent = async (prompt, opts) => {
  calls.push({ prompt, ...opts })
  events.push(['start', opts.label])
  await new Promise(done => setTimeout(done, 2 + (calls.length % 3) * 3))
  events.push(['end', opts.label])
  const answer = plan[opts.label]
  if (answer === 'crash') throw new Error('boom')
  if (answer === 'nothing') return null
  return { ...base, ...answer }
}
const parallel = thunks => Promise.all(thunks.map(t => t().catch(() => null)))
const AsyncFunction = (async () => {}).constructor
new AsyncFunction('agent', 'parallel', 'log', 'args', body)(agent, parallel, m => logs.push(m), args)
  .then(result => ({ result }), error => ({ error: error.message }))
  .then(out => process.stdout.write(JSON.stringify({ ...out, calls, events, logs })))
"""

STEPS = [
    {"id": "libka0s", "skill": "wow-revendor-libka0s", "args": "{path} --tag {tag}"},
    {"id": "interface", "skill": "wow-bump-interface", "args": "{retail} {forever}"},
    {"id": "audit", "skill": "wow-standards-audit", "agent": "dev-copilot:wow-standards-audit"},
    {"id": "version", "skill": "wow-release-checklist", "args": "propose"},
    {"id": "tests", "skill": "wow-automated-tests", "args": "release={version}", "exclusive": True},
    {"id": "checklist", "skill": "wow-release-checklist", "always": True,
     "args": "commit retail={retail} forever={forever}"},
]


def read_script():
    with open(SCRIPT, encoding="utf-8") as f:
        return f.read()


def chain_args(names=("KickCD",), **over):
    out = {
        "chain": "wow-pre-release", "root": "/plugin", "date": "2026-12-28", "rulings": True,
        "repos": [{"name": n, "path": f"/git/{n}"} for n in names],
        "steps": STEPS, "vars": {"tag": "v9.9.9", "retail": "120107", "forever": "16001"},
        "attribution": ["Co-Authored-By: Someone <s@example.com>"],
    }
    out.update(over)
    return out


@unittest.skipUnless(NODE, "node is not installed, so the chain script was not run")
class ChainTest(unittest.TestCase):
    def go(self, args=None, plan=None):
        done = subprocess.run([NODE, "-e", HARNESS], capture_output=True, text=True, timeout=60,
                              input=json.dumps({"script": read_script(), "args": args or chain_args(),
                                                "plan": plan or {}}))
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def ran(self, out, name):
        return [c["label"].split(": ")[1] for c in out["calls"] if c["label"].startswith(name + ":")]

    def prompt(self, out, label):
        return next(c["prompt"] for c in out["calls"] if c["label"] == label)

    ALL = [s["id"] for s in STEPS]

    def test_steps_run_in_order_one_at_a_time_inside_an_addon(self):
        out = self.go(chain_args(("A", "B", "C")))
        for name in "ABC":
            self.assertEqual(self.ran(out, name), self.ALL)
            mine = [e for e in out["events"] if e[1].startswith(name + ":")]
            self.assertEqual([kind for kind, _ in mine], ["start", "end"] * len(STEPS))
        self.assertEqual([r["repo"] for r in out["result"]], ["A", "B", "C"])
        self.assertIsNone(out["result"][0]["stopped"])

    def test_addons_run_side_by_side(self):
        out = self.go(chain_args(("A", "B")))
        self.assertEqual([k for k, _ in out["events"][:2]], ["start", "start"])

    def test_a_failure_skips_to_the_always_step(self):
        # The failed step says it left edits behind: the checklist runs all the same.
        out = self.go(plan={"KickCD: interface": {"status": "failed", "summary": "red gate",
                                                  "changes": ["KickCD.toc left edited"]}})
        self.assertEqual(self.ran(out, "KickCD"), ["libka0s", "interface", "checklist"])
        row = out["result"][0]
        self.assertEqual(row["stopped"], "interface")
        self.assertEqual(row["skipped"], ["audit", "version", "tests"])
        prompt = self.prompt(out, "KickCD: checklist")
        self.assertIn("The chain stopped at step interface", prompt)
        self.assertIn("The tree may be dirty", prompt)
        self.assertNotIn("return `failed` and touch nothing", prompt)
        self.assertIn("KickCD.toc left edited", prompt)
        self.assertIn("release", self.prompt(self.go(), "KickCD: tests"))

    def test_the_first_failure_is_the_one_reported(self):
        out = self.go(plan={"KickCD: libka0s": {"status": "failed"},
                            "KickCD: checklist": {"status": "failed"}})
        self.assertEqual(out["result"][0]["stopped"], "libka0s")

    def test_one_addon_failing_does_not_stop_another(self):
        out = self.go(chain_args(("A", "B")), {"A: libka0s": {"status": "failed"}, "A: checklist": "crash"})
        self.assertEqual(self.ran(out, "A"), ["libka0s", "checklist"])
        self.assertEqual(self.ran(out, "B"), self.ALL)
        self.assertIsNone(out["result"][1]["stopped"])

    def test_nothing_runs_beside_an_exclusive_step(self):
        out = self.go(chain_args(("A", "B", "C")), {"B: tests": "crash"})
        running = set()
        for kind, label in out["events"]:
            (running.add if kind == "start" else running.discard)(label)
            if any(label.endswith(": tests") for label in running):
                self.assertEqual(len(running), 1, running)
        starts = [label for kind, label in out["events"] if kind == "start"]
        first = min(i for i, label in enumerate(starts) if label.endswith(": tests"))
        self.assertFalse([s for s in starts[first:] if s.split(": ")[1] in self.ALL[:4]])
        self.assertEqual(sum(label.endswith(": tests") for label in starts), 3)

    def test_arguments_are_filled_in(self):
        out = self.go(chain_args(("A", "B")), {"A: version": {"version": "2.3.0", "notes": "n"},
                                               "B: version": {"version": "4.0.0"}})
        self.assertIn("Arguments: /git/A --tag v9.9.9 orchestrated rulings=", self.prompt(out, "A: libka0s"))
        self.assertIn("Arguments: 120107 16001 orchestrated", self.prompt(out, "A: interface"))
        self.assertIn("Arguments: release=2.3.0 orchestrated", self.prompt(out, "A: tests"))
        self.assertIn("Arguments: release=4.0.0 orchestrated", self.prompt(out, "B: tests"))
        self.assertIn("Arguments: commit retail=120107 forever=16001", self.prompt(out, "A: checklist"))
        self.assertEqual(out["result"][0]["version"], "2.3.0")

    def test_only_the_version_step_sets_the_version(self):
        out = self.go(plan={"KickCD: libka0s": {"version": "1.147.0"}, "KickCD: version": {"version": "soon"}})
        self.assertIn("release=none", self.prompt(out, "KickCD: tests"))
        self.assertIsNone(out["result"][0]["version"])

    def test_a_repo_may_carry_its_own_values(self):
        repos = [{"name": "A", "path": "/git/A", "vars": {"retail": "unsure"}, "notes": "base mismatch"},
                 {"name": "B", "path": "/git/B"}]
        out = self.go(chain_args(repos=repos))
        self.assertIn("Arguments: unsure 16001", self.prompt(out, "A: interface"))
        self.assertIn("Arguments: 120107 16001", self.prompt(out, "B: interface"))
        self.assertIn("base mismatch", self.prompt(out, "A: libka0s"))

    def test_a_value_with_special_text_is_passed_as_it_is(self):
        repos = [{"name": "A", "path": "/git/A", "vars": {"description": "costs $& and {retail}"}}]
        steps = [{"id": "scaffold", "skill": "wow-scaffold", "args": "{name} {description}", "parent": True}]
        out = self.go(chain_args(repos=repos, steps=steps))
        self.assertIn("Arguments: A costs $& and {retail} orchestrated", self.prompt(out, "A: scaffold"))

    def test_rulings_reach_every_step(self):
        out = self.go()
        self.assertEqual(len(out["calls"]), len(STEPS))
        for call in out["calls"]:
            self.assertIn("rulings=/git/KickCD/docs/pre-release-checklist/attempt.json", call["prompt"])
        for call in self.go(chain_args(rulings=False))["calls"]:
            self.assertNotIn("rulings=", call["prompt"])
            self.assertNotIn("attempt.json", call["prompt"])

    def test_a_release_reads_the_attempt_file_and_never_writes_it(self):
        steps = [{"id": "recheck", "skill": "wow-release-checklist", "args": "commit after-bump"}]
        prompt = self.prompt(self.go(chain_args(rulings="read", steps=steps)), "KickCD: recheck")
        self.assertIn("The attempt file /git/KickCD/docs/pre-release-checklist/attempt.json holds the owner's version", prompt)
        self.assertIn("waivers", prompt)
        self.assertIn("you only read that file", prompt)
        for wrong in ("There is no attempt file", "questions add", "questions applied", "rulings="):
            self.assertNotIn(wrong, prompt)

    def test_a_refused_git_reaches_the_agent(self):
        step = {"id": "scaffold", "skill": "wow-scaffold", "args": "{name}", "parent": True}
        said = ("Commit your own files", "Permission to commit", "their ask for local commits",
                "declines to commit", "Wow-Chain:")
        prompt = self.prompt(self.go(chain_args(steps=[step], rulings=False)), "KickCD: scaffold")
        for text in said:
            self.assertIn(text, prompt)
        prompt = self.prompt(self.go(chain_args(steps=[dict(step, no_commit=True)], rulings=False)),
                             "KickCD: scaffold")
        for text in said:
            self.assertNotIn(text, prompt)
        self.assertIn("The owner refused git for this addon. Run no `git init` and make no commit", prompt)
        self.assertNotIn("undefined", prompt)

    def test_an_agent_returning_nothing_or_crashing_counts_as_failed(self):
        for how, said in (("nothing", "returned nothing"), ("crash", "crashed: boom")):
            out = self.go(plan={"KickCD: audit": how})
            row = out["result"][0]
            self.assertEqual(row["stopped"], "audit")
            self.assertIn(said, row["results"][2]["summary"])
            self.assertEqual(self.ran(out, "KickCD")[-1], "checklist")
            self.assertIn("audit", out["logs"][0])

    def test_questions_do_not_stop_the_chain(self):
        q = {"id": "LIB-02", "kind": "library-feature", "question": "?", "evidence": "a:1",
             "recommendation": "yes", "changes_files": True, "blocks_release": False}
        out = self.go(plan={"KickCD: libka0s": {"needs_ruling": [q]}})
        self.assertEqual(self.ran(out, "KickCD"), self.ALL)
        self.assertEqual(out["result"][0]["results"][0]["needs_ruling"], [q])

    def test_every_orchestrated_rule_is_in_the_prompt(self):
        prompt = self.prompt(self.go(), "KickCD: libka0s")
        for said in ("Never ask", "Silence is never a yes", "return `failed` and touch nothing",
                     "A new question counts as a change", "Never discard, reset, stash or clean",
                     "Never push, merge, tag, bump a version or write to GitHub",
                     "prerelease.py holds --repo /git/KickCD --step libka0s", "Never mark a smoke check",
                     "scratchpad", "ka0s-bounded", "searching for its command line",
                     "never an ask to push", "the main session commits", "/git/KickCD/CLAUDE.md",
                     "/plugin/commands/wow-revendor-libka0s.md", "Today is 2026-12-28",
                     "Wow-Chain: wow-pre-release/libka0s\nCo-Authored-By: Someone"):
            self.assertIn(said, prompt)
        for n in range(1, 11):
            self.assertRegex(prompt, rf"(?m)^{n}\. ")
        self.assertNotIn("undefined", prompt)
        self.assertNotIn("--step version", self.prompt(self.go(), "KickCD: version"))

    def test_holds_gets_the_numbers_and_the_version_this_run_knows(self):
        repos = [{"name": "A", "path": "/git/A", "vars": {"retail": "unsure"}}, {"name": "B", "path": "/git/B"}]
        out = self.go(chain_args(repos=repos), {"B: version": {"version": "2.3.0"}})
        self.assertIn("--step interface --forever 16001`", self.prompt(out, "A: interface"))
        self.assertIn("--step interface --retail 120107 --forever 16001`", self.prompt(out, "B: interface"))
        self.assertIn("--step tests`", self.prompt(out, "A: tests"))
        self.assertIn("--step tests --version 2.3.0`", self.prompt(out, "B: tests"))
        self.assertIn("--step libka0s`", self.prompt(out, "A: libka0s"))

    def test_every_result_carries_the_head_it_ended_at(self):
        # The release record keeps it, and `prerelease.py holds --step docs` measures from it.
        out = self.go(plan={"KickCD: libka0s": "nothing"})
        self.assertIn("head", out["calls"][0]["schema"]["required"])
        self.assertEqual([r["head"] for r in out["result"][0]["results"]], ["", "abc"])

    def test_an_agent_step_uses_that_agent_and_the_wrapper_duties(self):
        out = self.go()
        call = next(c for c in out["calls"] if c["label"] == "KickCD: audit")
        self.assertEqual(call["agentType"], "dev-copilot:wow-standards-audit")
        for said in ("`kind`", "degradation stub", "disabled-state", "Do not start another agent"):
            self.assertIn(said, call["prompt"])
        self.assertNotIn("/plugin/commands/", call["prompt"])
        self.assertFalse([c for c in out["calls"] if "agentType" in c and c is not call])

    def test_the_scaffold_step_works_in_the_parent_folder(self):
        steps = [{"id": "scaffold", "skill": "wow-scaffold", "args": "{name}", "parent": True}, STEPS[4]]
        prompt = self.prompt(self.go(chain_args(steps=steps, rulings=False)), "KickCD: scaffold")
        self.assertIn("Work in the parent folder /git:", prompt)
        self.assertNotIn("/git/KickCD/CLAUDE.md", prompt)
        self.assertNotIn("return `failed` and touch nothing", prompt)

    def test_a_step_with_its_own_check_may_start_on_a_dirty_tree(self):
        steps = [{"id": "releases", "skill": "wow-curseforge-releases", "own_check": True}]
        prompt = self.prompt(self.go(chain_args(steps=steps, rulings=False)), "KickCD: releases")
        self.assertNotIn("return `failed` and touch nothing", prompt)

    def test_the_schema_is_valid(self):
        schema = self.go()["calls"][0]["schema"]

        def check(node):
            self.assertIn(node["type"], ("object", "array", "string", "boolean"))
            if node["type"] == "object":
                self.assertLessEqual(set(node["required"]), set(node["properties"]))
                for child in node["properties"].values():
                    check(child)
            if node["type"] == "array":
                check(node["items"])
        self.assertEqual(schema["type"], "object")
        check(schema)
        self.assertEqual(schema["properties"]["status"]["enum"], ["done", "unchanged", "n/a", "failed"])
        self.assertNotIn("version", schema["required"])

    def test_args_sent_as_a_string_still_work(self):
        self.assertEqual(self.ran(self.go(json.dumps(chain_args())), "KickCD"), self.ALL)

    def test_a_bad_launch_starts_no_agent(self):
        twice = [{"name": "A", "path": "/git/A"}, {"name": "B", "path": "/git/A"}]
        for args, said in ((chain_args(vars={"tag": "v1"}), "needs {retail}"),
                           (chain_args(repos=twice), "listed twice"),
                           (chain_args(repos=[{"name": "A", "path": "../A"}]), "absolute path"),
                           (chain_args(repos=[]), "no repos"), (chain_args(steps=[]), "no steps"),
                           (chain_args(date=""), "date"), (chain_args(rulings="yes"), "rulings is")):
            out = self.go(args)
            self.assertIn(said, out["error"])
            self.assertEqual(out["calls"], [])


class ScriptTextTest(unittest.TestCase):
    """What the Workflow tool needs of a script, from a file or inline."""

    def test_the_tool_can_run_it(self):
        text = read_script()
        self.assertTrue(text.startswith("export const meta = {"))
        self.assertEqual(text.count("export "), 1)
        meta = text[:text.index("\n}\n")]
        self.assertNotRegex(meta, r"\$\{|\.\.\.|\(")
        for banned in (r"\bDate\b", r"Math\.random", r"\brequire\(", r"^\s*import\b", r"\bprocess\b\."):
            self.assertIsNone(re.search(banned, text, re.M), banned)
        self.assertNotIn("\r", text)

    def test_the_contract_launches_a_copy(self):
        with open(os.path.join(ROOT, "orchestration", "CONTRACT.md"), encoding="utf-8") as f:
            launch = f.read().split("## 4. The launch", 1)[1].split("\n## 5.", 1)[0]
        self.assertIn("scriptPath", launch)
        self.assertIn("scratchpad", launch)


if __name__ == "__main__":
    if not NODE:
        print("node is not installed: the chain script itself was not run")
    unittest.main(verbosity=1)
