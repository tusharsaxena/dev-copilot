# WoW overlay — issue-audit

Applied by `/dev-copilot:issue-audit` to every repo in scope for which `dev-copilot-profile` reports `profile=wow`, and to the scope step when the cwd (or a checkout under an orchestration folder) is WoW. The base spec's label vocabulary, stray repair, discovery record (ID, location, verbatim evidence, evidence hash, age), git and memory sweeps, reconciliation, filing rules, report and hard rules apply unchanged. This overlay carries what the Ka0s collection adds: the retired ledger, the WoW severity ladder, the collection roster as the `all` scope, the addon check, Lua as the code to sweep, and the `docs/audits/` + `docs/reviews/` bundles as the plan items to check.

## store-intro — adds

The heading reads **The store: GitHub issues on the addon's own repo**. `docs/pending/LEDGER.md` is **retired** — the durable record is the set of GitHub issues on the addon's repo, and no run may create, recreate or mirror that ledger.

## severity-ladder — replaces

| Severity | Label | Color | Meaning |
|---|---|---|---|
| Critical | `severity:critical` | red `110000` | Taint, combat-lockdown breakage, saved-variable corruption or data loss, an error on a common path |
| High | `severity:high` | orange `110800` | A user-visible defect, or a Ka0s standard deviation carried from an audit bundle |
| Medium | `severity:medium` | yellow `111100` | Maintainability: a stub callers depend on, code/doc drift, a dead path |
| Low | `severity:low` | green `001100` | Polish, naming, cosmetic, speculative-future notes |

## scope — replaces

Replaces only the `all` and repo-name bullets; the base's `absent, or here` default stands. The paragraphs after them apply alongside the base's.

- **`all`** → every row of `WowAddonStandards/standards/ADDONS.md`, read rather than hardcoded (folder + repository per row): the *In-scope addons* table, then the *Ka0s-owned library repos* table (`LibKa0s`), then the *Documentation-and-tooling repos* table (`WowAddonStandards`, `dev-copilot`), each in its table's row order. Tag every repo with its kind — `addon` for an addon-table row, `library` for a library-table row, `standards` for `WowAddonStandards` and `tooling` for any other documentation-and-tooling row, the same `kind` `dev-copilot-profile` reports for it. If `ADDONS.md` is unreachable, fall back to the sibling directories next to the cwd that contain a `.toc` (`addon`, except `LibKa0s`) plus the three known upstreams `LibKa0s` (`library`), `WowAddonStandards` (`standards`) and `dev-copilot` (`tooling`), and **say in the report that the roster was inferred** — an inferred roster can silently omit a repo, and a missing repo reads as "nothing here" rather than "not checked".
- **a repo name** → that repo alone, with its kind tag, matched case-insensitively against the same roster (every row, upstreams included). If it matches nothing, say so, list the valid names, and stop. Don't guess at a near-miss.

**What each row gets depends on its kind.** Upstream rows (`library`, `standards`, `tooling`) get the base sweep only: on them `repo-check`'s addon check and `code-scope`'s Lua sweep do not run, and the base's generic text for those two steps applies instead. The addon-specific checks run on `addon` rows only. The collection label set, the severity ladder, the plan-bundle sweep and the hard rules apply to every row.

**`plans` is one more source to narrow to**, beside `code`, `docs`, `issues` and `memory`: the sweep runs `plan-bundles`' first paragraph and nothing else. That is the newest audit plan and the newest review plan, with every row checked against the code. No markers, docs, git or memory sweep. Everything after the sweep runs as usual.

**`file=<list>[,<list>…]`** skips the sweep and files lists that an earlier `plans orchestrated` run wrote. `orchestrated` and `file=` are described in *Orchestrated mode*, in the last section.

If the cwd is not an addon repo and no scope was given, **ask** which scope to use rather than guessing — sweeping the wrong repo wastes a run, and sweeping `all` when the user meant one repo files issues on ten repos they weren't thinking about.

The roster is the confirmation: the base's "show the resolved list and confirm it" step is not run separately for a roster read from `ADDONS.md` — the per-repo approval in Step 4 stands. An *inferred* roster is shown with the warning that it was inferred.

## repo-check — replaces

For each `addon` row in scope, confirm it is a WoW addon (at least one `.toc`, or a `docs/`+`.lua` layout), then preflight with the base's two `gh` checks and the same stop-and-say-so rule. An addon row that fails the addon check is a roster/disk mismatch: say so and skip that row rather than sweeping it as something else.

Upstream rows (`library`, `standards`, `tooling`) skip the addon check — the roster's kind tag is what admits them — and take the base's git-checkout confirmation and `gh` preflight as written. They are swept with the base's generic code-marker scope (their own files, excluding vendored trees) and this overlay's plan-bundle sweep. A cwd repo that is on no roster row (run with the default `here`) uses the `kind` `dev-copilot-profile` reports for it in the same way.

## label-set — replaces

Run the base block with one line changed — these are the eight **collection labels**, identical on every Ka0s repo:

```
gh label create "severity:critical" --color 110000 --description "Taint, lockdown, data loss, common-path error"  --force
```

Every other line, and the read-`gh label list`-first rule, stand.

## code-scope — replaces

Grep the addon's own `.lua` and `.xml` files — **exclude `libs/`, `Libs/` and any vendored library directory**. The marker list and the deferral vocabulary are the base's; for an addon read them as Lua:

- **stub functions** — a body that is empty, only a comment, or only `return` / `return nil`
- **commented-out blocks** — three or more consecutive commented lines that parse as Lua rather than prose

A bare `-- TODO` with no context is itself a finding ("marker with no stated intent").

In the Step 4 filing example, the record reads like a Lua find: `**Location:** modules/Aura.lua:212`, evidence `> -- TODO: handle the pet-swap case before 11.2`.

## plan-bundles — replaces

Then the high-value one: **unexecuted plan items.** Find the newest `docs/audits/<YYYY-MM-DD>/05_EXECUTION_PLAN.md` (written by `/dev-copilot:wow-standards-audit`) and the newest `docs/reviews/<YYYY-MM-DD>/04_EXECUTION_PLAN.md` (written by `/dev-copilot:review` in a WoW repo). A second run on one day has a `-2` folder, then `-3`, so take the newest with `sort -V`, not by plain name order. For each step or deviation ID, check the current code to see whether it was carried out. Report executed / not executed / partially executed **with the evidence you used to decide** — a plan row is a pending item only if the code still shows the pre-remediation state. Carry the original deviation ID into the evidence so it stays traceable to the frozen bundle.

The `docs/` sweep's Known Limitations live in **`docs/ARCHITECTURE.md`** in a Ka0s repo.

`docs/revendor/<date>-v<tag>/` bundles are **not** swept for pending items: `/dev-copilot:wow-revendor-libka0s` already files every decline its interview records as a GitHub issue, so its bundle is a record of filed work, not a source of new work.

## hard-rules — adds

- **Don't touch `libs/`** (or `Libs/`, or `tests/_kit/`) — vendored copies are re-vendored from their source, never edited in place.
- **Don't edit frozen artifacts.** `docs/audits/<date>/` and `docs/reviews/<date>/` are history — and so are `docs/revendor/` and `docs/automated-tests/` bundles. This command reads the audit and review execution plans to find unexecuted rows but never edits them.

## extra — adds

### Orchestrated mode

`/dev-copilot:wow-health` runs this command twice: once in a subagent to find, once in the main session to file. Read *Orchestrated mode* in `<root>/orchestration/CONTRACT.md` (`<root>` is the detector's `root=`) and follow it; this section says what it means here. Without `orchestrated` or `file=`, nothing in this section applies.

**`plans orchestrated`: find, and write nothing.** Run Steps 1 to 3 for the repo at the cwd, reading GitHub only.

- **Make no GitHub write.** The base creates labels and repairs stray issues before it asks. Here list those writes instead: each label that is missing or drifted, and each stray issue with the labels it would gain and the title it would lose.
- In a repo that has never used these labels, do not ask about its old issues. Record `"adopting": true` with the open and closed counts. The strays are then left alone unless the owner asks for them.
- If `gh` cannot read the store, return `failed`. An unreconciled list would file duplicates.
- Reconcile by evidence hash as Step 3 says. Count what is already tracked and what was dropped as terminal.
- **The `bug` label decides whether an issue blocks a release** (releasing-§2.B9 reads `bug` with critical or high). Set `"bug": true` for a review finding that is wrong behavior. A standard deviation from an audit never gets it, whatever its severity.
- Write one JSON list to the scratchpad, never into the repo, and return its absolute path in `evidence`:

```json
{
  "repo": "<owner/name>", "path": "<checkout>", "adopting": false,
  "items": [{"id": "PLAN-01", "hash": "1a2b3c4d", "source": "<deviation or finding id>", "title": "...",
             "severity": "high", "rationale": "...", "bug": false, "location": "<file:line>", "evidence": "<verbatim>"}],
  "labels": ["severity:high"],
  "strays": [{"number": 12, "add": ["state:untriaged"], "title": null}],
  "tracked": 3, "terminal": 1
}
```

- There is nothing to commit. Give the counts per severity in `summary`. With no new item, return `unchanged`; list any label or stray writes in `summary`.

**`file=<list>[,<list>…]`: ask once, then file.** This runs in the main session, because it asks and it writes to GitHub. It may also be run by hand.

- Show every list together, grouped by addon and then by severity: the count, the titles, which carry `bug`, the labels it would create and the stray issues it would repair. Then ask one question: "File these N issues?" That yes covers exactly what was shown. No, or no answer, files nothing. When `wow-health` has just put this same question over these same lists in this session, the owner's yes there is the ask: do not ask twice, and file only the items they accepted.
- After the yes, one repo at a time: the labels, the stray repairs that were shown, then the issues, as Step 4 writes them. Every one is `state:untriaged` with its severity, plus `bug` where the list says so.
- **Read the store again just before filing** and match each hash. An item filed since then is skipped and reported as already tracked.
- Space the writes out, as the base says. Then report as Step 5 does.
